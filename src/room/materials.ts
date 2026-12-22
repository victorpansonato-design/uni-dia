import { ClampToEdgeWrapping, Light, LinearSRGBColorSpace, Mesh, MeshStandardMaterial, type Material, type Object3D, type Texture } from 'three'
import { setProbe, surface, type BoxProbe } from './surface'
import type { Planar } from './planar'

/** Layer of what the floor reflection and the light meter look at: shell, blinds and lamps. */
export const MIRRORED = 3

export interface Atlas { texture: Texture, intensity: number }

export function lightmap(texture: Texture, intensity: number): Atlas {
  texture.channel = 1
  // Avoid wrapping a lightmap island at the edge onto the opposite atlas edge.
  texture.wrapS = texture.wrapT = ClampToEdgeWrapping
  texture.flipY = false
  texture.colorSpace = LinearSRGBColorSpace
  return { texture, intensity }
}

export function prepare(root: Object3D, maps: Map<string, Atlas>, probe: BoxProbe, planar: Planar) {
  const targets: Mesh[] = []
  const screens = new Map<string, Mesh[]>()
  planar.bounds(probe)
  setProbe(probe)
  root.updateMatrixWorld(true)
  root.traverse(object => {
    object.matrixAutoUpdate = false
    if (object instanceof Light) object.visible = false
    if (!(object instanceof Mesh)) return
    // GLTFLoader may place node extras on a parent of separate primitives.
    const meta = { ...object.parent?.userData, ...object.userData }
    const floor = meta.surface === 'floor'
    if (floor) planar.add(object)
    if (meta.surface !== 'ceiling' && !meta.emissive) targets.push(object)
    const atlas = maps.get(meta.lightmap)
    if (meta.lightmap && (!atlas || !object.geometry.hasAttribute('uv1'))) {
      throw new Error('Missing atlas or TEXCOORD_1: ' + object.name)
    }
    const blind = meta.surface === 'blind'
    if (floor || meta.emissive || meta.screen || blind || (meta.surface === 'glass' ? atlas : ['wall', 'ceiling'].includes(meta.surface))) {
      if (meta.reflect !== false) object.layers.enable(MIRRORED)
    }
    function configure(source: Material) {
      if (!(source instanceof MeshStandardMaterial)) throw new Error('PBR material expected: ' + object.name)
      return surface(source, atlas?.texture, atlas?.intensity, { floor: floor ? planar : undefined, blind })
    }
    object.material = Array.isArray(object.material) ? object.material.map(configure) : configure(object.material)
    if (meta.screen) screens.set(meta.screen, [...screens.get(meta.screen) ?? [], object])
  })
  return { targets, screens }
}
