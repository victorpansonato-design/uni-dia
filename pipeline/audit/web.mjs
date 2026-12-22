// Photograph the running application through the recovered cameras and place each frame beside its photo.
// node pipeline/audit/web.mjs [--url http://127.0.0.1:5199/] [--out .work/web] p05 p23 ...
import { mkdir, readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { chromium } from 'playwright'
import { createServer } from 'vite'

const argv = process.argv.slice(2)
const option = (name, fallback) => { const i = argv.indexOf('--' + name); return i < 0 ? fallback : argv.splice(i, 2)[1] }
const out = option('out', '.work/web')
let url = option('url')
const ids = argv.length ? argv : ['p05', 'p23', 'p24', 'p28', 'p36', 'p16']
const sharp = createRequire(new URL('../../tools/node-gltf/package.json', import.meta.url))('sharp')
await mkdir(out, { recursive: true })
let server
if (!url) {
  server = await createServer({ server: { host: '127.0.0.1', port: 5199 }, logLevel: 'warn' })
  await server.listen()
  url = server.resolvedUrls.local[0]
}
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' })
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 1280 } })
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log(m.type(), m.text().slice(0, 600)) })
  page.on('pageerror', e => console.log('pageerror', e.message))
  const start = Date.now()
  await page.goto(url + '?sala=atual&audit=1', { waitUntil: 'commit' })
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 90000 })
  console.log('ready in', Date.now() - start, 'ms')
  for (const id of ids) {
    await page.evaluate(id => __sala.shot(id), id)
    const png = await page.screenshot({ path: `${out}/${id}.png` })
    const photo = await sharp(await readFile(`reference/photos-hd/${id}.jpg`)).resize(960, 1280).toBuffer()
    await sharp({ create: { width: 1930, height: 1280, channels: 3, background: '#000' } })
      .composite([{ input: photo, left: 0, top: 0 }, { input: png, left: 970, top: 0 }]).jpeg({ quality: 88 }).toFile(`${out}/${id}-side.jpg`)
  }
  console.log(JSON.stringify(await page.evaluate(() => __sala.stats())))
} finally {
  await browser.close()
  await server?.close()
}
