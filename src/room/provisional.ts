import {
  Color, CubeCamera, DataTexture, DoubleSide, Group, LinearFilter, Mesh, MeshStandardMaterial,
  PlaneGeometry, WebGLCubeRenderTarget, type Scene, type WebGLRenderer,
} from 'three'
import { nav, room, near, far } from './spec'
import { lightmap, prepare } from './materials'
import { environment } from './surface'
import type { Planar } from './planar'

// Placeholder only. Soft edge shading is synthetic, colors sampled in inventory.json.
// No vertical measurements for furniture or frames yet, so leave them out.
function shading() {
  const size = 128
  const data = new Uint8Array(size * size * 4)
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = (x + 0.5) / size, v = (y + 0.5) / size
    const d = Math.min(u, 1 - u, v, 1 - v)
    const value = 250 - 100 * Math.exp(-d * 28) - u * 45
    data.set([value, value, value, 255], (x + y * size) * 4)
  }
  const texture = new DataTexture(data, size, size)
  texture.magFilter = LinearFilter
  texture.needsUpdate = true
  return lightmap(texture, Math.PI)
}

export function provisional(renderer: WebGLRenderer, scene: Scene, planar: Planar) {
  const { width: w, height: h, length: l } = room
  const corridor = Math.max(...nav.area.map(p => p[1]))
  const opening = nav.area.filter(([, z], i) => {
    const next = nav.area[(i + 1) % nav.area.length]
    return z * next[1] < 0
  }).map(([x]) => x)
  if (opening.length !== 2) throw new Error('Missing doorway in nav.area')
  // Assume the same clearance on both sides until the door is measured.
  const jamb = Math.min(...opening) + Math.max(...opening)
  const root = new Group()
  const right = Math.PI / 2
  function panel(surface: string, color: number, width: number, height: number,
    x: number, y: number, z: number, tilt = 0, turn = 0) {
    const geometry = new PlaneGeometry(width, height)
    geometry.setAttribute('uv1', geometry.getAttribute('uv'))
    const glass = surface === 'glass'
    const material = new MeshStandardMaterial({
      color, side: DoubleSide, roughness: glass ? 0.1 : surface === 'floor' ? 0.44 : 0.94,
      transparent: glass, opacity: glass ? 0.28 : 1, depthWrite: !glass,
    })
    const mesh = new Mesh(geometry, material)
    mesh.position.set(x, y, z)
    mesh.rotation.set(tilt, turn, 0)
    mesh.userData = { surface, lightmap: 'draft' }
    root.add(mesh)
  }
  panel('floor', 0x56564e, w, l, -w / 2, 0, -l / 2, -right)
  panel('floor', 0x6f6a64, w, corridor, -w / 2, 0, corridor / 2, -right) // p01 (250,1100)
  panel('ceiling', 0xa8a7a2, w, l + corridor, -w / 2, h, (corridor - l) / 2, right)
  panel('wall', 0xea9667, w, h, -w / 2, h / 2, -l)
  panel('wall', 0xe1ddd2, l + corridor, h, 0, h / 2, (corridor - l) / 2, 0, -right)
  panel('blind', 0xe4e5e0, l, h, -w, h / 2, -l / 2, 0, right)
  panel('glass', 0x9ba59a, w + jamb, h, (jamb - w) / 2, h / 2, 0)
  const probe = { center: [-w / 2, h / 2, -l / 2], boxMin: [-w, 0, -l], boxMax: [0, h, 0] }
  scene.add(root)
  scene.background = new Color(0xb8b89c)
  const { targets } = prepare(root, new Map([['draft', shading()]]), probe, planar)
  const cube = new CubeCamera(near, far, new WebGLCubeRenderTarget(128))
  cube.position.fromArray(probe.center)
  function restore() {
    environment.roomCube.value = null
    cube.update(renderer, scene)
    environment.roomCube.value = cube.renderTarget.texture
  }
  restore()
  return { targets, root, exposure: 1, restore, screens: undefined }
}
