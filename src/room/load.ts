import {
  CubeReflectionMapping, EquirectangularReflectionMapping, LinearSRGBColorSpace,
  type Scene, type WebGLRenderer,
} from 'three'
import { lightmap, prepare, type Atlas } from './materials'
import type { BoxProbe } from './reflections'
import type { Planar } from './planar'

interface Manifest {
  version: 1
  model: string
  lightmaps: { id: string, high: string, low: string, intensity: number }[]
  probe: BoxProbe & { url: string }
  exposure: number
}

export async function loadRoom(renderer: WebGLRenderer, scene: Scene, planar: Planar, high: boolean) {
  const base = new URL('assets/room/', document.baseURI)
  const response = await fetch(new URL('manifest.json', base), { headers: { Accept: 'application/json' } })
  if (response.status === 404 || response.status === 204) {
    return (await import('./provisional')).provisional(renderer, scene, planar)
  }
  if (!response.ok) throw new Error('Manifest HTTP ' + response.status)
  const data: Manifest = await response.json()
  if (data.version !== 1) throw new Error('Unsupported room version')
  const [{ GLTFLoader }, { KTX2Loader }, { MeshoptDecoder }] = await Promise.all([
    import('three/addons/loaders/GLTFLoader.js'),
    import('three/addons/loaders/KTX2Loader.js'),
    import('three/addons/libs/meshopt_decoder.module.js'),
  ])
  const ktx = new KTX2Loader().setTranscoderPath('./decoders/').setWorkerLimit(2).detectSupport(renderer)
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(ktx)
  const asset = (file: string) => new URL(file, base).href
  const maps = new Map<string, Atlas>()
  try {
    const [model, env] = await Promise.all([
      loader.loadAsync(asset(data.model)),
      ktx.loadAsync(asset(data.probe.url)),
      ...data.lightmaps.map(async entry => {
        const texture = await ktx.loadAsync(asset(high ? entry.high : entry.low))
        maps.set(entry.id, lightmap(texture, entry.intensity))
      }),
    ])
    env.colorSpace = LinearSRGBColorSpace
    env.mapping = Array.isArray(env.image) ? CubeReflectionMapping : EquirectangularReflectionMapping
    scene.environment = env
    renderer.toneMappingExposure = data.exposure
    scene.add(model.scene)
    return { targets: prepare(model.scene, maps, data.probe, planar), restore() {} }
  } finally {
    ktx.dispose()
  }
}
