// Cost of each part of a frame on the real GPU: node tests/bench.mjs [url]. Prints median/p95 in ms.
import { chromium } from 'playwright'
import { createServer } from 'vite'

let url = process.argv[2], server
if (!url) {
  server = await createServer({ server: { host: '127.0.0.1', port: 5241 }, logLevel: 'warn' })
  await server.listen()
  url = server.resolvedUrls.local[0]
}
// Never leave a browser behind using the GPU.
setTimeout(async () => { console.log('gave up after 75 s'); await browser.close(); process.exit(1) }, 75000).unref()
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', args: ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist'] })
const viewport = { width: 1920, height: 1080 }
const view = { ...viewport, position: [-3.4, 1.6, -4], quaternion: [0, 0, 0, 1], vfov: 60 }
async function open() {
  const page = await browser.newPage({ viewport })
  page.on('console', m => { if (m.type() !== 'debug') console.log(m.text().slice(0, 400)) })
  page.on('pageerror', e => console.log('pageerror', e.message))
  await page.goto(url + '?sala=atual&audit=1', { waitUntil: 'commit' })
  await page.waitForFunction(() => window.__sala?.ready, null, { timeout: 90000 })
  return page
}
// Each variant changes the scene and returns how to put it back.
const variants = () => {
  const { planar, scene } = __sala.internals
  const all = []
  scene.traverse(o => { if (o.isMesh) all.push(o) })
  const hide = test => () => { const list = all.filter(o => o.visible && test(o)); list.forEach(o => { o.visible = false }); return () => list.forEach(o => { o.visible = true }) }
  const still = () => { const { draw } = planar; planar.draw = () => { planar.uniforms.floorReady.value = 0 }; return () => { delete planar.draw; planar.refresh() } }
  const both = (a, b) => () => { const x = a(), y = b(); return () => { y(); x() } }
  const define = key => () => {
    const list = [...new Set(all.map(o => o.material))].filter(m => m.defines && !(key in m.defines))
    list.forEach(m => { m.defines[key] = ''; m.needsUpdate = true })
    return () => list.forEach(m => { delete m.defines[key]; m.needsUpdate = true })
  }
  const named = (...names) => o => names.includes(o.material.name)
  return {
    full: () => () => {},
    'mirror without resolve': () => { planar.pass.visible = false; return () => { planar.pass.visible = true } },
    'no reflection': still,
    '  no blinds': both(still, hide(named('blind', 'shade'))),
    '  no glass': both(still, hide(named('glass'))),
    '  no ceiling fittings': both(still, hide(o => /Fittings/.test(o.name + o.parent?.name))),
    '  no joinery': both(still, hide(o => /Joinery/.test(o.name + o.parent?.name))),
    '  no reflections at all': both(still, define('MATTE')),
    '  no textures': both(still, () => {
      const list = [...new Set(all.map(o => o.material))].map(m => [m, m.map, m.lightMap])
      list.forEach(([m]) => { m.map = m.lightMap = null; m.needsUpdate = true })
      return () => list.forEach(([m, map, light]) => { m.map = map; m.lightMap = light; m.needsUpdate = true })
    }),
    '  scale 0.75': both(still, () => { __sala.internals.quality.scale = 0.75; return () => { __sala.internals.quality.scale = 1 } }),
    '  empty scene': both(still, hide(() => true)),
  }
}
try {
  const page = await open()
  console.log(await page.evaluate(() => {
    const gl = document.querySelector('canvas').getContext('webgl2')
    return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER)
  }))
  const rows = await page.evaluate(`(async () => {
    const { quality } = __sala.internals
    console.log('scale after warm-up', quality.scale)
    quality.scale = 1
    const rows = []
    for (const [name, change] of Object.entries((${variants})())) {
      __sala.setView(${JSON.stringify(view)})
      const undo = change()
      const result = await __sala.bench(20)
      const { calls, triangles } = __sala.stats()
      undo()
      rows.push([name, result, calls, triangles])
    }
    return rows
  })()`)
  for (const [name, r, calls, triangles] of rows) {
    const cell = key => `${key} ${(r[key].median ?? NaN).toFixed(1)}/${(r[key].p95 ?? NaN).toFixed(1)}`
    console.log(name.padEnd(26), cell('gpu').padEnd(16), cell('submit').padEnd(18), cell('total').padEnd(18), calls, triangles)
  }
} finally {
  await browser.close()
  await server?.close()
}
