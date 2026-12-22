// The event folder, its navigation and its live screens, exercised with the room's own files dressed up as an event.
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright'
import { preview } from 'vite'
import spec from '../data/room.spec.json' with { type: 'json' }

const dist = process.env.DIST || 'dist'
const clip = process.env.CLIP || 'assets/event/screens/s02-video.mp4'
const room = dist + '/assets/room/'
if (!existsSync(clip) || !existsSync(room + 'manifest.json')) {
  console.log('skipped: needs', clip, 'and', room)
  process.exit(0)
}
// Name the street outside as a screen: it is the only emissive picture in the room.
function dress(glb) {
  const length = glb.readUInt32LE(12)
  const json = JSON.parse(glb.subarray(20, 20 + length))
  json.nodes.find(n => n.name === 'Outside').extras = { surface: 'prop', screen: 'street' }
  let text = Buffer.from(JSON.stringify(json))
  text = Buffer.concat([text, Buffer.alloc((4 - text.length % 4) % 4, 32)])
  const head = Buffer.from(glb.subarray(0, 20))
  head.writeUInt32LE(20 + text.length + glb.length - 20 - length, 8)
  head.writeUInt32LE(text.length, 12)
  return Buffer.concat([head, text, glb.subarray(20 + length)])
}
const server = await preview({ build: { outDir: dist }, preview: { host: '127.0.0.1', port: 5233 } })
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || 'chrome', args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist'],
})
setTimeout(async () => { console.log('gave up after 75 s'); await browser.close(); process.exit(1) }, 75000).unref()
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 600 } })
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) errors.push(m.text().slice(0, 500)) })
  await page.route('**/assets/event/**', async route => {
    const name = new URL(route.request().url()).pathname.split('/assets/event/')[1]
    if (name === 'manifest.json') {
      const data = JSON.parse(await readFile(room + name, 'utf8'))
      return route.fulfill({ json: { ...data, nav: 'nav.json', bytes: undefined, screens: { street: 'screens/street.mp4', absent: 'x.mp4' } } })
    }
    if (name === 'nav.json') return route.fulfill({ json: { ...spec.nav, start: { position: [-3, -5], lookAt: [-6.9, 1.6, -5] } } })
    if (name.endsWith('.mp4')) return route.fulfill({ path: clip, contentType: 'video/mp4' })
    const body = await readFile(room + name)
    return route.fulfill({ body: name.endsWith('.glb') ? dress(body) : body })
  })
  await page.goto(server.resolvedUrls.local[0] + '?audit=1')
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 50000 })
  const { position } = await page.evaluate(() => __sala.state())
  assert.deepEqual([position[0], position[2]], [-3, -5])
  const frames = () => page.evaluate(() => __sala.stats().frames)
  const during = async ms => { const before = await frames(); await page.waitForTimeout(ms); return await frames() - before }
  await page.waitForTimeout(1500)
  const facing = await during(1000)
  assert.ok(facing > 10, 'a visible video redraws: ' + facing)
  await page.screenshot({ path: '.work/realtime/event.png' })
  // Turn the back to it: the video pauses and nothing else is drawn.
  await page.evaluate(() => { const { camera } = __sala.internals; camera.rotation.y += Math.PI; __sala.goTo(-3, -5.2) })
  await page.waitForTimeout(2500)
  const away = await during(1000)
  assert.equal(away, 0, 'hidden video still redraws: ' + away)
  assert.deepEqual(errors, [])
  console.log('event OK: nav.json applied,', facing, 'frames per second facing the screen,', away, 'with it out of view')
} finally {
  await browser.close()
  await server.close()
}
