// Photograph the event room: entrance, aisle and each stand. node pipeline/audit/event.mjs [out] [names...]
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { chromium } from 'playwright'
const [out = '.work/web/event', ...names] = process.argv.slice(2)
const url = process.env.APP_URL || 'http://127.0.0.1:5199/'
const plan = JSON.parse(await readFile('data/event.plan.json', 'utf8'))
const look = (p, t) => {
  const d = [t[0] - p[0], t[1] - p[1], t[2] - p[2]], yaw = Math.atan2(-d[0], -d[2]), pitch = Math.atan2(d[1], Math.hypot(d[0], d[2]))
  const [cy, sy, cx, sx] = [Math.cos(yaw / 2), Math.sin(yaw / 2), Math.cos(pitch / 2), Math.sin(pitch / 2)]
  return { position: p, quaternion: [cy * sx, sy * cx, -sy * sx, cy * cx], vfov: 60, width: 1280, height: 800 }
}
const views = {
  bola: look([-4.6, 1.2, -11.6], [-6.4, 0.4, -11.6]),
  porta: look([-0.54, 1.6, 1.6], [-2.2, 1.4, -6]), entrada: look([-3.46, 1.6, -0.6], [-3.46, 1.5, -14.86]),
  meio: look([-3.46, 1.6, -6], [-3.46, 1.5, -14.86]), volta: look([-3.46, 1.6, -13.5], [-3.46, 1.4, 0]),
}
for (const s of plan.stands) {
  const z = s.start - plan.stand.width / 2, side = s.side === 'left' ? -6.921 : 0, dir = s.side === 'left' ? 1 : -1
  views[s.id] = look([side + dir * 3.2, 1.55, z], [side, 1.3, z])
}
await mkdir(out, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome' })
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 400)) })
  page.on('pageerror', e => console.log('pageerror', e.message))
  const start = Date.now()
  await page.goto(url + '?audit=1', { waitUntil: 'commit' })
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 100000 })
  console.log('ready in', Date.now() - start, 'ms')
  for (const name of names.length ? names : Object.keys(views)) {
    // Read the canvas in the same task that draws it: a page screenshot waits for the playing videos.
    await page.evaluate(v => __sala.setView(v), views[name])
    await page.waitForTimeout(900)
    const image = await page.evaluate(v => (__sala.internals.quality.scale = 1, __sala.setView(v), document.querySelector('canvas').toDataURL('image/png')), views[name])
    await writeFile(`${out}/${name}.png`, Buffer.from(image.split(',')[1], 'base64'))
  }
  console.log(JSON.stringify(await page.evaluate(() => __sala.stats())))
} finally { await browser.close() }
