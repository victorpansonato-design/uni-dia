// Shrink the exported GLB for the web. Usage: node model.mjs in.glb out.glb [max colour px] [max data px]
// Packages live in tools/node-gltf, outside the application.
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { statSync } from 'node:fs'

const require = createRequire(fileURLToPath(new URL('../../tools/node-gltf/package.json', import.meta.url)))
const load = async name => { const m = await import('file:///' + require.resolve(name).replaceAll('\\', '/')); return m.default?.NodeIO || !m.default ? m : { ...m, ...m.default } }
const { NodeIO } = await load('@gltf-transform/core')
const { ALL_EXTENSIONS } = await load('@gltf-transform/extensions')
const { dedup, prune, weld, meshopt, textureCompress, listTextureSlots } = await load('@gltf-transform/functions')
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer')
const sharp = require('sharp')
sharp.concurrency(6)

const [source, target, colour = '4096', data = '2048'] = process.argv.slice(2)
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(source)
const area = t => (t.getSize() ?? [0, 0]).reduce((a, b) => a * b)
await doc.transform(dedup(), prune({ keepExtras: true, keepAttributes: true }), weld())
const isColour = /^(baseColor|emissive|sheenColor|specularColor)/
const resize = max => [Number(max), Number(max)]
await doc.transform(
  textureCompress({ encoder: sharp, targetFormat: 'webp', slots: isColour, quality: 88, resize: resize(colour), limitInputPixels: false }),
  textureCompress({ encoder: sharp, targetFormat: 'webp', slots: /^(normal|metallicRoughness|occlusion|clearcoat|transmission)/, quality: 84, resize: resize(data), limitInputPixels: false }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16 }),
)
await io.write(target, doc)
const rows = doc.getRoot().listTextures().map(t => [t.getName() || t.getURI(), listTextureSlots(t).join('+'), t.getSize()?.join('x'), (t.getImage()?.byteLength / 1024).toFixed(0) + ' KiB'])
for (const row of rows.sort((a, b) => parseInt(b[3]) - parseInt(a[3]))) console.log(row.join('  '))
console.log('pixels', (doc.getRoot().listTextures().reduce((n, t) => n + area(t), 0) / 1e6).toFixed(1), 'MP')
console.log((statSync(source).size / 2 ** 20).toFixed(1), '->', (statSync(target).size / 2 ** 20).toFixed(1), 'MiB')
