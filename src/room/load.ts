import {
  EquirectangularReflectionMapping, LinearSRGBColorSpace, LoadingManager, Mesh, Texture,
  type Material, type Object3D, type Scene, type WebGLRenderer,
} from 'three'
import { breathe, type Loading } from '../core/loading'
import { lightmap, prepare, type Atlas } from './materials'
import { Screens } from './screens'
import { setNav } from './spec'
import { cubeFrom, type BoxProbe } from './surface'
import type { Planar } from './planar'

interface Manifest {
  version: 1
  model: string
  lightmaps: { id: string, high: string, low: string, intensity: number }[]
  probe: BoxProbe & { url: string }
  /** A number is the base the eye adapts around. A pair is the lowest and highest exposure it may reach. */
  exposure?: number | [number, number]
  /** Size of each file, so the bar knows the total from the start. */
  bytes?: Record<string, number>
  nav?: string
  screens?: Record<string, string>
  /** Name of the browser tab, when it is not the event. */
  title?: string
}

const ANISOTROPY = 4 // floor and walls are seen at grazing angles

/** The event is the front door; `?sala=atual` shows the room as it is today, `?sala=secretaria` the refurbished student office. */
const FOLDERS: Record<string, string[]> = { atual: ['room'], secretaria: ['office'] }
async function find() {
  const names = FOLDERS[new URLSearchParams(location.search).get('sala') ?? ''] ?? ['event', 'room']
  for (const name of names) {
    const base = new URL(`assets/${name}/`, document.baseURI)
    const response = await fetch(new URL('manifest.json', base), { headers: { Accept: 'application/json' } })
    const json = response.headers.get('content-type')?.includes('json')
    if (response.status === 404 || response.status === 204 || (response.ok && !json)) continue
    if (!response.ok) throw new Error('Manifest HTTP ' + response.status)
    const data: Manifest = await response.json()
    if (data.version !== 1) throw new Error('Unsupported room version')
    return { base, data }
  }
}

/** Manifest and navigation: all that is needed before creating the viewer. */
export async function openRoom() {
  const room = await find()
  if (room?.data.title) document.title = room.data.title
  if (room?.data.nav) {
    const response = await fetch(new URL(room.data.nav, room.base))
    if (!response.ok) throw new Error('Navigation HTTP ' + response.status)
    setNav(await response.json())
  }
  return room
}

async function download(base: URL, files: string[], sizes: Record<string, number> = {}, progress: (part: number) => void) {
  const totals = files.map(file => sizes[file] ?? 0), got = files.map(() => 0)
  const report = () => {
    const total = totals.reduce((a, b) => a + b, 0)
    if (totals.every(Boolean)) progress(got.reduce((a, b) => a + b, 0) / total)
  }
  return new Map(await Promise.all(files.map(async (file, i) => {
    const response = await fetch(new URL(file, base))
    if (!response.ok || !response.body) throw new Error(file + ' HTTP ' + response.status)
    totals[i] ||= Number(response.headers.get('content-length')) || 1
    const parts: Uint8Array<ArrayBuffer>[] = []
    const reader = response.body.getReader()
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      parts.push(value)
      got[i] = Math.min(totals[i], got[i] + value.length)
      report()
    }
    got[i] = totals[i]
    report()
    return [file, await new Blob(parts).arrayBuffer()] as const
  })))
}

export function texturesOf(root: Object3D) {
  const found = new Set<Texture>()
  root.traverse(object => {
    if (!(object instanceof Mesh)) return
    for (const material of [object.material].flat() as Material[]) {
      const maps = Object.values(material.userData.maps ?? {}) as { value: unknown }[]
      for (const value of [...Object.values(material), ...maps.map(m => m.value)]) if (value instanceof Texture) found.add(value)
    }
  })
  return [...found]
}

export async function loadRoom(found: Awaited<ReturnType<typeof openRoom>>, renderer: WebGLRenderer, scene: Scene,
  planar: Planar, loading: Loading, wake: () => void) {
  const libraries = Promise.all([
    import('three/addons/loaders/GLTFLoader.js'),
    import('three/addons/loaders/KTX2Loader.js'),
    import('three/addons/libs/meshopt_decoder.module.js'),
  ])
  if (!found) {
    const { provisional } = await import('./provisional')
    return provisional(renderer, scene, planar)
  }
  const { base, data } = found
  const files = [...new Set([data.model, data.probe.url, ...data.lightmaps.map(l => l.high)])]
  const buffers = await download(base, files, data.bytes, part => loading.set('bytes', part))
  const [{ GLTFLoader }, { KTX2Loader }, { MeshoptDecoder }] = await libraries

  // The model's own textures go through this manager; lightmaps and probe are counted by hand.
  const manager = new LoadingManager()
  let extra = 0, items = 0, total = 1
  const report = () => loading.set('transcode', (items + extra) / (Math.max(total, 1) + data.lightmaps.length + 1))
  manager.onProgress = (_, loaded, all) => { items = loaded; total = all; report() }
  const ktx = new KTX2Loader(manager).setTranscoderPath('./decoders/').setWorkerLimit(3).detectSupport(renderer)
  const loader = new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(ktx)
  const texture = (file: string) => new Promise<Texture>((resolve, reject) => {
    ktx.parse(buffers.get(file)!, result => { extra++; report(); resolve(result) }, reject)
  })
  const maps = new Map<string, Atlas>()
  const [model, env] = await Promise.all([
    loader.parseAsync(buffers.get(data.model)!, base.href),
    texture(data.probe.url),
    ...data.lightmaps.map(async entry => { maps.set(entry.id, lightmap(await texture(entry.high), entry.intensity)) }),
  ])
  ktx.dispose()
  loading.set('transcode', 1)

  env.colorSpace = LinearSRGBColorSpace
  env.mapping = EquirectangularReflectionMapping
  const restore = () => cubeFrom(renderer, env)
  restore()
  scene.add(model.scene)
  const { targets, screens } = prepare(model.scene, maps, data.probe, planar)
  const anisotropy = Math.min(ANISOTROPY, renderer.capabilities.getMaxAnisotropy())
  const textures = texturesOf(model.scene)
  for (const [i, value] of textures.entries()) {
    value.anisotropy = anisotropy // the light too: its coarse levels mix neighbouring surfaces
    renderer.initTexture(value)
    loading.set('upload', (i + 1) / textures.length)
    await breathe()
  }
  const videos = Object.fromEntries(Object.entries(data.screens ?? {}).map(([id, file]) => [id, new URL(file, base).href]))
  return {
    targets, root: model.scene, exposure: data.exposure ?? 1, restore, screens: new Screens(screens, videos, wake),
  }
}
