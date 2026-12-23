// Opens the refurbished student office, photographs the approved corners, walks every part of it and measures a frame.
// DIST=<folder of a build> node tests/office.mjs [pictures|walk]     Without an argument it runs both.
import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
import { chromium } from 'playwright'
import { preview } from 'vite'

const folder = '.work/office/web', only = process.argv[2]
await mkdir(folder, { recursive: true })
const server = await preview({ build: { outDir: process.env.DIST || 'dist' }, preview: { host: '127.0.0.1', port: 5240, strictPort: false } })
// Eye, target, horizontal field of view. The first four are the pictures the client approved.
const VIEWS = {
  '1-chegada': [[-3.55, 1.6, .45], [5, 1.35, .55], 84], '2-canto-tv': [[-3, 2.05, -2.6], [3.2, 1, 1.9], 86],
  '3-canto-guiches': [[5.2, 2.05, -2.1], [-1.4, 1, 1.5], 86], '4-canto-diplomas': [[4.75, 1.65, 2.95], [-2.6, 1.3, -.75], 86],
  'cafe': [[1.6, 1.6, 1.9], [.35, 1.05, 3.19], 72], 'espera': [[-.9, 1.6, 1.8], [-3.8, 1.1, 2.6], 84],
  'assentos': [[1.7, 1.75, .3], [3.6, .5, 2.4], 80], 'fileiras': [[-.9, 1.75, .4], [-2.6, .5, 2.4], 80],
  'entrada': [[-1, 1.6, .1], [-3.85, 1.5, .2], 96], 'guiche': [[2.6, 1.6, .6], [3.2, .8, -1.4], 70],
}
// Where the visitor must be able to stand: arrival, counters, old store room, waiting room, sideboard.
const STOPS = [[-3, -.4], [.2, .2], [4.9, .4], [3.4, 1.2], [1.65, 2.3], [-.86, 2.3], [-2.4, 1.3], [-.4, -1.2], [-3.4, .3]]
let browser
try {
  browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', args: ['--renderer-process-limit=2', '--num-raster-threads=2'] })
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 } })
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => m.type() === 'error' && errors.push(m.text()))
  const began = Date.now()
  await page.goto(server.resolvedUrls.local[0] + '?sala=secretaria&audit=1')
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 60000 })
  console.log('ready in', Date.now() - began, 'ms')
  assert.equal(await page.title(), 'Central de Atendimento ao Aluno')
  assert.deepEqual(await page.evaluate(() => [...document.body.querySelectorAll('*')].map(el => el.tagName)), ['CANVAS'])
  // Opens at the widest view, as if already scrolled all the way out.
  assert.equal(await page.evaluate(() => __sala.state().vfov), 98)
  await page.screenshot({ path: `${folder}/0-abertura.png` })
  if (only !== 'walk') {
    for (const [name, [eye, to, wide]] of Object.entries(VIEWS)) {
      await page.evaluate(([eye, to, wide]) => {
        const { camera } = __sala.internals
        const aim = camera.clone()
        aim.position.set(...eye)
        aim.lookAt(...to)
        __sala.setView({ width: 1200, height: 800, position: eye, quaternion: aim.quaternion.toArray(),
          vfov: 2 * Math.atan(Math.tan(wide * Math.PI / 360) * 2 / 3) * 180 / Math.PI })
      }, [eye, to, wide])
      await page.waitForFunction(() => !__sala.state().adapting)
      await page.screenshot({ path: `${folder}/${name}.png` })
      console.log(name, (await page.evaluate(() => __sala.stats())).exposure?.toFixed(2))
    }
  }
  if (only !== 'pictures') {
    for (const [x, z] of STOPS) {
      await page.evaluate(([x, z]) => __sala.goTo(x, z), [x, z])
      await page.waitForFunction(() => !__sala.state().moving, null, { timeout: 15000 })
      const [px, , pz] = await page.evaluate(() => __sala.state().position)
      assert.ok(Math.hypot(px - x, pz - z) < .02, `cannot reach ${x},${z}: stopped at ${px.toFixed(2)},${pz.toFixed(2)}`)
    }
    // Behind the counters nobody goes: the visitor stops on the public side.
    await page.evaluate(() => __sala.goTo(3, -2))
    await page.waitForFunction(() => !__sala.state().moving)
    assert.ok((await page.evaluate(() => __sala.state().position[2])) > -.2)
    console.log('walk ok', STOPS.length, 'stops')
    console.log('bench', JSON.stringify(await page.evaluate(() => __sala.bench(40))), JSON.stringify(await page.evaluate(() => __sala.stats())))
  }
  assert.deepEqual(errors, [])
  console.log('no console or page errors')
} finally {
  await browser?.close()
  await server.close()
}
