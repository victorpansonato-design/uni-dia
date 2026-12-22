// Turn the exported GLB into what the application downloads: KTX2 textures sized by texels per metre, meshopt geometry.
// node pipeline/encode/model.mjs <in.glb> <folder>/room.glb
// If <folder> has a manifest.json, writes the size of each file there (the loading bar needs it) and declares nav.json.
// Packages live in tools/node-gltf, outside the application. Encoded textures are kept in .work/ktx by content.
import { createHash } from 'node:crypto'
import { execFile } from 'node:child_process'
import { existsSync, statSync } from 'node:fs'
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { basename, dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const root = fileURLToPath(new URL('../../', import.meta.url))
const require = createRequire(join(root, 'tools/node-gltf/package.json'))
const load = async name => { const m = await import('file:///' + require.resolve(name).replaceAll('\\', '/')); return m.default?.NodeIO || !m.default ? m : { ...m, ...m.default } }
const { NodeIO } = await load('@gltf-transform/core')
const { ALL_EXTENSIONS, KHRTextureBasisu } = await load('@gltf-transform/extensions')
const { dedup, prune, weld, meshopt, listTextureSlots } = await load('@gltf-transform/functions')
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer')
const sharp = require('sharp')
const THREADS = 4
sharp.concurrency(THREADS)

// A visitor stops 0.35 m from a wall, where a screen of 1080 lines shows about 2700 pixels per metre.
const DENSITY = 3000 // texels per metre, the most that can be seen
const OUTSIDE = 90 // the street is behind the blinds, metres away
const DATA = 0.5 // normal and roughness against colour
const SATIN = 0.4 // mean roughness above which a normal map cannot be seen in baked light

const [source, target] = process.argv.slice(2)
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(source)
await doc.transform(dedup(), weld())

// Light is baked, so roughness and normals only matter where a reflection has a shape.
const floors = new Set()
const metres = new Map() // material -> metres covered by one unit of UV
for (const node of doc.getRoot().listNodes()) {
  const scale = node.getWorldScale()
  for (const prim of node.getMesh()?.listPrimitives() ?? []) {
    const material = prim.getMaterial()
    if (node.getExtras().surface === 'floor') floors.add(material)
    const uv = prim.getAttribute('TEXCOORD_0'), position = prim.getAttribute('POSITION'), index = prim.getIndices()
    if (!uv || !material) continue
    let world = 0, flat = 0
    const p = [[], [], []], t = [[], [], []]
    for (let i = 0; i + 2 < index.getCount(); i += 3) {
      for (let k = 0; k < 3; k++) { position.getElement(index.getScalar(i + k), p[k]); uv.getElement(index.getScalar(i + k), t[k]) }
      const [a, b] = [1, 2].map(k => p[k].map((v, j) => (v - p[0][j]) * scale[j]))
      world += Math.hypot(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
      flat += Math.abs((t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]))
    }
    if (flat > 1e-9) metres.set(material, Math.max(metres.get(material) ?? 0, Math.sqrt(world / flat)))
  }
}
for (const material of doc.getRoot().listMaterials()) {
  const coated = (material.getExtension('KHR_materials_clearcoat')?.getClearcoatFactor() ?? 0) > 0
  const rough = material.getMetallicRoughnessTexture()
  let mean = material.getRoughnessFactor()
  if (rough) mean *= (await sharp(rough.getImage(), { limitInputPixels: false }).stats()).channels[1].mean / 255
  // The floor reflection sizes its buffers by this.
  if (rough && floors.has(material)) material.setExtras({ ...material.getExtras(), roughnessMean: mean })
  if (!coated && (floors.has(material) || mean > SATIN)) material.setNormalTexture(null)
  if (rough && !coated && !floors.has(material) && material.getMetallicFactor() === 0) {
    material.setMetallicRoughnessTexture(null).setRoughnessFactor(mean)
  }
}
await doc.transform(prune({ keepExtras: true, keepAttributes: true }))

const cache = join(root, '.work/ktx')
await mkdir(cache, { recursive: true })
const run = promisify(execFile)
const four = n => Math.max(4, Math.round(n / 4) * 4)

async function encode(texture) {
  const slots = listTextureSlots(texture)
  const colour = slots.some(s => /baseColor|emissive/.test(s))
  const normal = slots.includes('normalTexture')
  const users = texture.listParents().filter(p => p.propertyType === 'Material' || p.propertyType === 'Clearcoat')
    .map(p => p.propertyType === 'Material' ? p : p.listParents().find(q => q.propertyType === 'Material'))
  const names = users.map(m => m.getName())
  const image = sharp(texture.getImage(), { limitInputPixels: false })
  const { width, height, hasAlpha } = await image.metadata()
  const alpha = hasAlpha && colour && !(await image.stats()).isOpaque
  const size = Math.max(...users.map(m => metres.get(m) ?? 0))
  const outside = names.every(n => /^outside/.test(n))
  const density = outside ? OUTSIDE : colour ? DENSITY : DENSITY * DATA
  // UV area gives the geometric mean of both sides, and so does the image.
  const factor = size ? Math.min(1, density * size / Math.sqrt(width * height)) : 1
  const w = four(width * factor), h = four(height * factor)
  // UASTC where block artefacts show: letters, cut-outs, normals, and the street, whose light is multiplied by 25. ETC1S for large plain surfaces.
  const fine = normal || alpha || outside || w * h < 3e5
  const flags = [...(fine ? ['-uastc', '-uastc_level', '2', ...(normal || outside ? ['-uastc_rdo_l', '1'] : [])] : ['-q', '255']),
    ...(colour ? [] : ['-linear']), ...(normal ? ['-mip_renorm'] : [])]
  const key = createHash('sha256').update(texture.getImage()).update([w, h, alpha, ...flags].join()).digest('hex').slice(0, 24)
  const file = join(cache, key + '.ktx2')
  if (!existsSync(file)) {
    const png = join(cache, key + '.png')
    let pipe = image.clone().resize(w, h, { fit: 'fill', kernel: 'lanczos3' })
    pipe = alpha ? pipe.ensureAlpha() : pipe.removeAlpha()
    await pipe.png({ compressionLevel: 1 }).toFile(png)
    await run(join(root, 'tools/basisu/bin/basisu.exe'), ['-file', png, '-ktx2', '-mipmap', '-no_stats', '-max_threads', String(THREADS),
      '-ktx2_zstandard_level', '18', ...flags, '-output_file', file + '.part.ktx2'], { maxBuffer: 1 << 26 })
    await rename(file + '.part.ktx2', file)
  }
  texture.setImage(await readFile(file)).setMimeType('image/ktx2').setURI('')
  return {
    name: names.join('+'), slots: slots.join('+'), size: `${width}x${height} -> ${w}x${h}`,
    density: size ? Math.round(Math.sqrt(w * h) / size) : NaN, codec: fine ? 'UASTC' : 'ETC1S',
    // Desktop GPUs receive BC7 from both codecs: one byte per texel, plus a third for the mips.
    kib: texture.getImage().byteLength / 1024, video: w * h * 4 / 3 / 2 ** 20,
  }
}
const rows = []
for (const texture of doc.getRoot().listTextures()) rows.push(await encode(texture))
doc.createExtension(KHRTextureBasisu).setRequired(true)
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16 }))
await io.write(target, doc)

rows.sort((a, b) => b.kib - a.kib)
for (const r of rows) console.log(r.name.padEnd(28), r.slots.padEnd(26), r.size.padEnd(24), String(r.density).padStart(5), 'tx/m', r.codec, r.kib.toFixed(0).padStart(5), 'KiB', r.video.toFixed(1).padStart(5), 'MiB of video memory')
const total = key => rows.reduce((sum, r) => sum + r[key], 0)
console.log('textures', (total('kib') / 1024).toFixed(2), 'MiB, video memory', total('video').toFixed(1), 'MiB')
console.log((statSync(source).size / 2 ** 20).toFixed(1), '->', (statSync(target).size / 2 ** 20).toFixed(2), 'MiB')

const folder = dirname(target), manifest = join(folder, 'manifest.json')
if (existsSync(manifest)) {
  const data = JSON.parse(await readFile(manifest, 'utf8'))
  data.model = basename(target)
  if (existsSync(join(folder, 'nav.json'))) data.nav = 'nav.json'
  data.bytes = Object.fromEntries([data.model, data.probe.url, ...data.lightmaps.map(l => l.high)].map(f => [f, statSync(join(folder, f)).size]))
  await writeFile(manifest, JSON.stringify(data, null, 2) + '\n')
  console.log('download', (Object.values(data.bytes).reduce((a, b) => a + b) / 2 ** 20).toFixed(2), 'MiB without code')
}
