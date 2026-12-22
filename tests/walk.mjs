// Real frame pacing while walking and turning at 1920x1080: node tests/walk.mjs [url] [--empty]
import { chromium } from 'playwright'
import { createServer } from 'vite'

const empty = process.argv.includes('--empty') // pacing of the machine itself: same walk, nothing to draw
let [url] = process.argv.slice(2).filter(a => !a.startsWith('--')), server
if (!url) {
  server = await createServer({ server: { host: '127.0.0.1', port: 5242 }, logLevel: 'warn' })
  await server.listen()
  url = server.resolvedUrls.local[0]
}
// Never leave a browser behind using the GPU.
setTimeout(async () => { console.log('gave up after 75 s'); await browser.close(); process.exit(1) }, 75000).unref()
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist'] })
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } })
  page.on('pageerror', e => console.log('pageerror', e.message))
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) console.log(m.text().slice(0, 600)) })
  const start = Date.now()
  await page.goto(url + '?audit=1' + (process.argv.includes('--atual') ? '&sala=atual' : '') + '', { waitUntil: 'commit' })
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 90000 })
  console.log('ready', Date.now() - start, 'ms')
  const times = await page.evaluate(async empty => {
    if (empty) __sala.internals.scene.traverse(o => { if (o.isMesh) o.visible = false })
    const times = []
    const goals = [[-3, -6], [-5.5, -12], [-1, -13], [-3, -4]]
    let last = await new Promise(requestAnimationFrame)
    for (const goal of goals) {
      __sala.goTo(...goal)
      do {
        __sala.internals.camera.rotation.y += 0.012
        const now = await new Promise(requestAnimationFrame)
        times.push(now - last)
        last = now
      } while (__sala.state().moving)
    }
    return times.slice(3)
  }, empty)
  times.sort((a, b) => a - b)
  const at = q => times[Math.ceil(times.length * q) - 1].toFixed(1)
  console.log(times.length, 'frames, mean', (times.reduce((a, b) => a + b) / times.length).toFixed(1), 'median', at(0.5), 'p95', at(0.95), 'max', at(1))
  console.log(JSON.stringify(await page.evaluate(() => __sala.stats())))
} finally {
  await browser.close()
  await server?.close()
}
