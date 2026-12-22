// Photographs the art of s04, s05 and s06 into assets/event/. Run from the repository root: node pipeline/event-art/s04/shoot.mjs
import { chromium } from 'playwright'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
const size = { wall: [1660, 2048], screen: [1280, 720], vu: [200, 1280] }
const jobs = [['s04', 'wall'], ['s04', 'screen'], ['s05', 'wall'], ['s05', 'screen'], ['s06', 'wall'], ['s06', 'screen'], ['s06', 'vu']]
const browser = await chromium.launch({ channel: 'chrome' })
await Promise.all(jobs.map(async ([id, name]) => {
  const page = await browser.newPage({ viewport: { width: size[name][0], height: size[name][1] } })
  await page.goto(pathToFileURL(resolve(`pipeline/event-art/${id}/${name}.html`)).href)
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({ path: `assets/event/${id}/${name}.png` })
}))
await Promise.race([browser.close(), new Promise(done => setTimeout(done, 3000))])
process.exit(0)
