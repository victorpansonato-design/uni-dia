// Open a published address as a visitor: node tests/visitor.mjs chromium|firefox|webkit <url> <folder for pictures>
import * as pw from 'playwright'
const [engine, url, out] = process.argv.slice(2)
const options = engine === 'chromium' ? { channel: 'chrome', args: ['--headless=new'] } : engine==='firefox'?{firefoxUserPrefs:{'webgl.force-enabled':true,'webgl.disabled':false}}:{}
const b = await pw[engine].launch(options)
setTimeout(() => { console.log(engine, 'passou de 80 s'); process.exit(1) }, 80000).unref()
const p = await b.newPage({ viewport: { width: 1280, height: 800 } })
p.on('console', m => { if (['error', 'warning'].includes(m.type())) console.log(engine, m.type(), m.text().slice(0, 300)) })
p.on('pageerror', e => console.log(engine, 'ERRO', e.message.slice(0, 300)))
p.on('requestfailed', r => console.log(engine, 'falhou', r.url().slice(-50), r.failure()?.errorText))
const t = Date.now()
await p.goto(url, { waitUntil: 'commit' })
try { await p.waitForFunction(() => document.querySelector('canvas') && !document.getElementById('loading'), null, { timeout: 60000 }) }
catch { console.log(engine, 'não entrou; barra em', await p.evaluate(() => document.getElementById('loading')?.getAttribute('aria-valuenow'))) }
console.log(engine, b.version(), 'entrou em', Date.now() - t, 'ms', await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); return g ? g.getParameter(g.RENDERER) : 'sem webgl2' }),
  'h264', await p.evaluate(() => document.createElement('video').canPlayType('video/mp4; codecs="avc1.42E01E"')))
await p.waitForTimeout(1500)
await p.screenshot({ path: `${out}/${engine}-1.png`, timeout: 15000 }).catch(e => console.log(engine, 'captura', e.message.slice(0, 80)))
await p.mouse.click(640, 640); await p.waitForTimeout(3000)
await p.screenshot({ path: `${out}/${engine}-2.png`, timeout: 15000 }).catch(e => console.log(engine, 'captura', e.message.slice(0, 80)))
await b.close()
