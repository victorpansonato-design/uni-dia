import type { Viewer } from '../nav/camera'
import type { Quality } from '../core/quality'
import type { Marker } from '../nav/marker'

interface View {
  position: [number, number, number]
  quaternion: [number, number, number, number]
  vfov: number
  width: number
  height: number
}
type Cameras = Record<string, View> | (View & { id: string })[]

declare global {
  interface Window { __sala?: ReturnType<typeof api> }
}

function api(viewer: Viewer, marker: Marker, quality: Quality, canvas: HTMLCanvasElement,
  reset: () => void, draw: (width: number, height: number) => void, wake: () => void) {
  const { camera } = viewer
  const state = () => ({
    position: camera.position.toArray(), quaternion: camera.quaternion.toArray(),
    vfov: camera.fov, width: canvas.width, height: canvas.height, moving: viewer.travel.active,
    marker: marker.ring.visible ? marker.ring.position.toArray() : null,
  })
  function setView(view: View) {
    const { position, quaternion, width, height, vfov } = view
    if (position?.length !== 3 || quaternion?.length !== 4 ||
        ![...position, ...quaternion, width, height, vfov].every(Number.isFinite) ||
        width <= 0 || height <= 0 || vfov <= 0 || vfov >= 180) throw new Error('Invalid camera')
    reset()
    viewer.travel.stop()
    camera.position.fromArray(position)
    camera.quaternion.fromArray(quaternion).normalize()
    viewer.resize(width, height, vfov)
    draw(width, height)
    return state()
  }
  async function shot(id: string) {
    const files = import.meta.glob<{ default: Cameras | { cameras: Cameras } }>('../../data/cameras.json')
    const read = files['../../data/cameras.json']
    if (!read) throw new Error('data/cameras.json unavailable')
    const { default: data } = await read()
    const cameras = ('cameras' in data ? data.cameras : data) as Cameras
    const view = Array.isArray(cameras) ? cameras.find(c => c.id === id) : cameras[id]
    if (!view) throw new Error('Unknown camera ' + id)
    return setView(view)
  }
  return {
    ready: true, setView, shot, state, stats: () => quality.stats(),
    goTo(x: number, z: number) { viewer.goTo([x, z]); wake() },
  }
}

export function install(...args: Parameters<typeof api>) { window.__sala = api(...args) }
