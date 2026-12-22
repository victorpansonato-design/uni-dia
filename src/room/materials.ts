import { ClampToEdgeWrapping, Light, LinearSRGBColorSpace, Mesh, MeshStandardMaterial, type Object3D, type Texture } from 'three'
import { reflections, type BoxProbe } from './reflections'
import type { Planar } from './planar'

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
  root.updateMatrixWorld(true)
  root.traverse(object => {
    object.matrixAutoUpdate = false
    if (object instanceof Light) object.visible = false
    if (!(object instanceof Mesh)) return
    // GLTFLoader may place node extras on a parent of separate primitives.
    const meta = { ...object.parent?.userData, ...object.userData }
    const floor = meta.surface === 'floor'
    if (floor) planar.floors.push(object)
    if (meta.surface !== 'ceiling' && !meta.emissive) targets.push(object)
    const atlas = maps.get(meta.lightmap)
    if (meta.lightmap && (!atlas || !object.geometry.hasAttribute('uv1'))) {
      throw new Error('Missing atlas or TEXCOORD_1: ' + object.name)
    }
    function configure(source: MeshStandardMaterial) {
      if (!(source instanceof MeshStandardMaterial)) {
        if (atlas) throw new Error('Lightmap requires a PBR material')
        return source
      }
      const material = source.clone()
      if (atlas) {
        material.lightMap = atlas.texture
        material.lightMapIntensity = atlas.intensity
      }
      reflections(material, probe, floor ? planar : undefined)
      return material
    }
    object.material = Array.isArray(object.material) ? object.material.map(configure) : configure(object.material)
  })
  return targets
}
