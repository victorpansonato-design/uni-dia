// Films the screen pages frame by frame and packs them in MP4. Time is a parameter, so every run gives the same film.
//   node pipeline/event-art/screens/render.mjs telao s11-ceo ...      film
//   node pipeline/event-art/screens/render.mjs --stills 0,.25,.5 id    only these instants, side by side in .work/event/screens/
import { spawnSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, rmSync, statSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { chromium } from 'playwright'

const root = resolve(import.meta.dirname, '../../..')
const work = resolve(root, '.work/event/screens')
const films = JSON.parse(readFileSync(resolve(import.meta.dirname, 'screens.json'), 'utf8'))
const stands = JSON.parse(readFileSync(resolve(root, 'data/event.plan.json'), 'utf8')).stands
const argv = process.argv.slice(2)
const at = argv.indexOf('--stills')
const stills = at < 0 ? null : argv.splice(at, 2)[1].split(',').map(Number)
const FPS = 24, WORKERS = 2

function ffmpeg(args) {
  const run = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], { encoding: 'utf8' })
  if (run.status) throw new Error(run.error?.message ?? run.stderr)
}

const browsers = await Promise.all(Array.from({ length: WORKERS }, () =>
  chromium.launch({ channel: 'msedge', args: ['--allow-file-access-from-files', '--force-color-profile=srgb'] })))
try {
  for (const id of argv) {
    const film = films[id], start = Date.now()
    const [width, height] = film.page, [w, h] = film.size
    const query = new URLSearchParams({ ...film.query, stands: JSON.stringify(stands.map(s => [s.number, s.name, s.accent])) })
    const url = pathToFileURL(resolve(import.meta.dirname, film.html)).href + '?' + query
    const total = stills ? stills.length : film.seconds * FPS
    const folder = resolve(work, id)
    rmSync(folder, { recursive: true, force: true })
    mkdirSync(folder, { recursive: true })
    await Promise.all(browsers.map(async (browser, k) => {
      const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: w / width })
      page.on('pageerror', e => console.log('ERROR', id, e.message))
      page.on('console', m => m.type() === 'error' && console.log(id, m.text()))
      await page.goto(url)
      await page.waitForSelector('body[data-ready]', { timeout: 30000 })
      for (let i = k; i < total; i += WORKERS) {
        await page.evaluate(t => draw(t), stills ? stills[i] : i / (total - 1))
        await page.screenshot({ path: resolve(folder, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 100 })
      }
      await page.close()
    }))
    const input = ['-framerate', String(FPS), '-i', resolve(folder, '%04d.jpg')]
    if (stills) {
      const cols = film.cols ?? 2
      ffmpeg([...input, '-vf', `scale=${w}:${h},tile=${cols}x${Math.ceil(total / cols)}`, '-frames:v', '1', resolve(work, id + '.png')])
      console.log(id, 'stills', Date.now() - start, 'ms')
      continue
    }
    mkdirSync(resolve(root, 'assets/event/screens'), { recursive: true })
    const out = resolve(work, id + '.mp4'), limit = film.maxKB * 1024
    const pack = (rate, target = out) => ffmpeg([...input, '-vf',
      `scale=${w}:${h}:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709`,
      '-c:v', 'libx264', '-preset', 'medium', '-profile:v', 'high', ...rate, '-aq-mode', '3', '-colorspace', 'bt709', '-color_primaries', 'bt709',
      '-color_trc', 'bt709', '-color_range', 'tv', '-threads', '4', '-an', ...target === out ? ['-movflags', '+faststart', out] : ['-f', 'null', target]])
    // Constant quality when it fits the budget, otherwise two passes that spend the budget where the motion is.
    let how = 'crf ' + (film.crf ?? 21)
    if (!film.twoPass) pack(['-crf', String(film.crf ?? 21)])
    if (film.twoPass || statSync(out).size > limit) {
      const kbps = Math.floor(film.maxKB * 8 / film.seconds * .976), log = resolve(work, id + '-pass')
      const rate = ['-b:v', kbps + 'k', '-maxrate', Math.round(kbps * 2.1) + 'k', '-bufsize', Math.round(kbps * 2.9) + 'k', '-passlogfile', log]
      pack([...rate, '-pass', '1'], process.platform === 'win32' ? 'NUL' : '/dev/null')
      pack([...rate, '-pass', '2'])
      how = 'two passes, ' + kbps + ' kbps'
    }
    copyFileSync(out, resolve(root, 'assets/event/screens', id + '.mp4'))     // whole files only: others read this folder
    console.log(id, total, 'frames', (statSync(out).size / 1024).toFixed(0), 'KB,', how, ((Date.now() - start) / 1000).toFixed(0), 's')
  }
} finally {
  // A busy machine may take half a minute to close them; leaving the process ends them too.
  await Promise.race([Promise.all(browsers.map(b => b.close())), new Promise(r => setTimeout(r, 2000))])
  process.exit(process.exitCode)
}
