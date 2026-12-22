import assert from 'node:assert/strict'
import { mkdir, writeFile } from 'node:fs/promises'
import { chromium } from 'playwright'
import { preview } from 'vite'
import spec from '../data/room.spec.json' with { type: 'json' }

const folder = '.work/realtime'
await mkdir(folder, { recursive: true })
// DIST lets a worker test its own build without touching dist/.
const server = await preview({ build: { outDir: process.env.DIST || 'dist' }, preview: { host: '127.0.0.1', port: 5231 } })
let browser
try {
  browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || 'chrome',
    args: ['--renderer-process-limit=2', '--num-raster-threads=2'],
  })
  const viewport = { width: 1440, height: 900 }
  const page = await browser.newPage({ viewport, hasTouch: true })
  page.setDefaultTimeout(15000)
  const errors = []
  page.on('pageerror', err => errors.push(err.message))
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text())
    if (['warning', 'error'].includes(msg.type())) console.log(msg.type(), msg.text())
  })
  const capture = name => page.screenshot({ path: folder + '/' + name + '.png' })
  const url = server.resolvedUrls.local[0]
  // The bar only moves forward, reaches 100 before anything is shown, and leaves no trace.
  await page.addInitScript(() => {
    window.__bar = []
    new MutationObserver(() => {
      const value = document.getElementById('loading')?.getAttribute('aria-valuenow')
      if (value && value !== window.__bar.at(-1)) window.__bar.push(value)
    }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-valuenow'] })
  })
  await page.goto(url + '?sala=atual&audit=1')
  await page.waitForSelector('#loading svg')
  await capture('loading')
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 60000 })
  const bar = (await page.evaluate(() => window.__bar)).map(Number)
  assert.equal(bar.at(-1), 100)
  assert.ok(bar.length > 5 && bar.every((v, i) => !i || v > bar[i - 1]), bar.join())
  assert.equal(await page.title(), 'Uni por um dia')
  assert.deepEqual(await page.evaluate(() => [...document.body.querySelectorAll('*')].map(el => el.tagName)), ['CANVAS'])
  const state = () => page.evaluate(() => __sala.state())
  const stats = () => page.evaluate(() => __sala.stats())
  const initial = await state()
  const view = (x, z, yaw = 0) => page.evaluate(v => __sala.setView(v), {
    ...viewport, position: [x, spec.nav.eyeHeight, z],
    quaternion: [0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2)], vfov: 60,
  })
  const settled = () => page.waitForFunction(() => !__sala.state().moving)
  const finished = () => page.waitForFunction(() => !__sala.state().moving && !__sala.state().adapting)
  const near = (a, b, tolerance = 0.002) => assert.ok(Math.abs(a - b) < tolerance, a + ' vs ' + b)
  const gpu = await page.evaluate(() => {
    const gl = document.querySelector('canvas').getContext('webgl2')
    const info = gl.getExtension('WEBGL_debug_renderer_info')
    return gl.getParameter(info?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER)
  })
  console.log(gpu, initial)
  await capture('1440x900')
  // Record every displayed step from the corridor, including the threshold.
  const trace = await page.evaluate(async () => {
    const result = []
    __sala.goTo(-3, -6)
    do {
      await new Promise(requestAnimationFrame)
      result.push(__sala.state().position)
    } while (__sala.state().moving && result.length < 1000)
    return result
  })
  assert.equal((await state()).moving, false)
  assert.deepEqual(trace.at(-1), [-3, spec.nav.eyeHeight, -6])
  assert.deepEqual((await state()).quaternion, initial.quaternion)
  const door = spec.nav.area.filter(([x, z], i, arr) => {
    const q = arr[(i + 1) % arr.length]
    return q[0] === x && z * q[1] < 0
  }).map(([x]) => x)
  const crossings = trace.filter(([, , z]) => Math.abs(z) < 0.25)
  assert.ok(crossings.length > 0)
  for (const [x] of crossings) assert.ok(x >= Math.min(...door) - 1e-6 && x <= Math.max(...door) + 1e-6)
  const perf = await stats()
  console.log('door', crossings.length, perf)
  await writeFile(folder + '/walk.json', JSON.stringify({ gpu, viewport, perf, trace }, null, 2))
  // At rest the picture gets its samples and then nothing is drawn.
  await finished()
  const rest = await stats()
  await page.waitForTimeout(200)
  assert.equal((await stats()).frames, rest.frames)
  await capture('interior')

  const front = await view(-3, -3)
  await page.mouse.move(720, 810)
  await page.waitForFunction(() => __sala.state().marker)
  const floor = (await state()).marker
  near(floor[1], 0)
  near(floor[2], -3 - spec.nav.eyeHeight / (0.8 * Math.tan(Math.PI / 6)))
  await capture('marker')
  await page.mouse.click(720, 810)
  await settled()
  near((await state()).position[2], floor[2])
  near((await state()).position[0], floor[0])
  const beforeDrag = await state()
  await page.mouse.down()
  await page.mouse.move(920, 720, { steps: 6 })
  await page.waitForFunction(() => !__sala.state().marker)
  assert.equal((await state()).marker, null)
  await page.mouse.up()
  assert.deepEqual((await state()).position, beforeDrag.position)
  assert.ok((await state()).quaternion[1] > 0)
  console.log('floor, drag', floor, (await state()).quaternion)

  await view(-3, 1)
  await page.mouse.move(720, 450)
  await page.waitForFunction(() => __sala.state().marker)
  near((await state()).marker[2], 0, 0.02) // thickness of the pane
  await page.mouse.click(720, 450)
  await settled()
  const outside = await state()
  assert.ok(outside.position[2] > 0 && outside.position[2] < 1)
  await view(-3, -1, Math.PI)
  await page.mouse.click(720, 450)
  await settled()
  const inside = await state()
  assert.ok(inside.position[2] < 0 && inside.position[2] > -1)
  console.log('glass', outside.position, inside.position)

  await view(-3, -3)
  await page.keyboard.down('w')
  await page.waitForFunction(() => __sala.state().position[2] < -3.2)
  await page.keyboard.up('w')
  await view(-0.7, -3)
  await page.keyboard.down('d')
  await page.waitForTimeout(800)
  await page.keyboard.up('d')
  const wall = (await state()).position
  const edge = spec.nav.area.find(([x, z], i, arr) => {
    const q = arr[(i + 1) % arr.length]
    return x === q[0] && (z + 3) * (q[1] + 3) < 0
  })
  near(wall[0], edge[0])
  await page.keyboard.down('ArrowRight')
  await page.waitForFunction(() => __sala.state().quaternion[1] < -0.08)
  await page.keyboard.up('ArrowRight')
  await page.mouse.wheel(0, -120)
  await page.waitForFunction(() => __sala.state().vfov < 56)
  console.log('keyboard, wheel', wall, (await state()).vfov)

  await view(-3, -3)
  await page.touchscreen.tap(720, 810)
  await settled()
  near((await state()).position[2], floor[2])
  assert.equal((await state()).marker, null)
  const cdp = await page.context().newCDPSession(page)
  const touch = (type, ...xs) => cdp.send('Input.dispatchTouchEvent', {
    type, touchPoints: xs.map((x, id) => ({ x, y: 450, id })),
  })
  await touch('touchStart', 650)
  await touch('touchMove', 820)
  await touch('touchEnd')
  assert.ok((await state()).quaternion[1] > 0)
  await touch('touchStart', 600, 840)
  await touch('touchMove', 500, 940)
  await touch('touchEnd')
  await page.waitForFunction(() => __sala.state().vfov < 50)
  assert.equal((await state()).marker, null)
  console.log('touch, pinch', await state())

  // Exercise the visibility handler even in headless Chrome, where tabs stay visible.
  await page.evaluate(() => {
    Object.defineProperty(document, 'hidden', { value: true, configurable: true })
    document.dispatchEvent(new Event('visibilitychange'))
    __sala.goTo(-2, -5)
  })
  const paused = await stats()
  await page.waitForTimeout(200)
  assert.equal((await stats()).frames, paused.frames)
  await page.evaluate(() => {
    delete document.hidden
    document.dispatchEvent(new Event('visibilitychange'))
  })
  await settled()
  assert.deepEqual((await state()).position, [-2, spec.nav.eyeHeight, -5])

  await page.evaluate(v => __sala.setView(v), front)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.evaluate(() => __sala.goTo(-2, -6))
  await settled()
  assert.deepEqual((await state()).position, [-2, spec.nav.eyeHeight, -6])
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  for (const [width, height] of [[844, 390], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.waitForFunction(w => __sala.state().width === w, width)
    await capture(width + 'x' + height)
    console.log('resize', width, (await state()).vfov)
  }
  await page.setViewportSize({ width: 960, height: 1280 })
  await page.waitForFunction(() => __sala.state().width === 960)
  const photo = await page.evaluate(() => __sala.shot('p01'))
  assert.equal(photo.width, 960)
  assert.equal(photo.height, 1280)
  await capture('p01')
  console.log('shot', photo)
  await page.evaluate(async () => {
    const canvas = document.querySelector('canvas')
    const ext = canvas.getContext('webgl2').getExtension('WEBGL_lose_context')
    await new Promise(resolve => {
      canvas.addEventListener('webglcontextlost', () => setTimeout(() => ext.restoreContext(), 120), { once: true })
      canvas.addEventListener('webglcontextrestored', () => requestAnimationFrame(() => resolve()), { once: true })
      ext.loseContext()
    })
  })
  await capture('restored')
  assert.ok((await stats()).calls > 0)
  await page.goto(url + '?sala=atual')
  await page.waitForSelector('#loading', { state: 'detached', timeout: 60000 })
  assert.deepEqual(await page.evaluate(() => [...document.body.querySelectorAll('*')].map(el => el.tagName)), ['CANVAS'])
  assert.equal(await page.evaluate(() => typeof window.__sala), 'undefined')
  assert.deepEqual(errors, [])
  console.log('context restored, normal mode OK, no console or page errors')
} finally {
  await browser?.close()
  await server.close()
}
