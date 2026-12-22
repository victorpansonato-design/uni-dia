import type { Viewer } from '../nav/camera'
import type { Exposure } from '../core/exposure'
import type { Frame } from '../core/frame'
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
  reset: () => void, exposure: Exposure, frame: Frame, draw: (width: number, height: number) => void, wake: () => void,
  step: () => void, internals: object) {
  const { camera } = viewer
  const state = () => ({
    position: camera.position.toArray(), quaternion: camera.quaternion.toArray(),
    vfov: camera.fov, width: canvas.width, height: canvas.height, moving: viewer.travel.active, adapting: exposure.adapting || !frame.done,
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
  /**
   * Turn around for some frames. `gpu` comes from timer queries, so other programs on the machine disturb it less than
   * `total`, which has CPU and GPU in series.
   */
  async function bench(frames = 60, turn = 0.03) {
    const gl = canvas.getContext('webgl2')!
    const timer = gl.getExtension('EXT_disjoint_timer_query_webgl2')
    const pixel = new Uint8Array(4)
    const total: number[] = [], submit: number[] = [], gpu: number[] = []
    const queries: WebGLQuery[] = []
    for (let i = 0; i < frames + 5; i++) {
      const query = timer && gl.createQuery()
      const start = performance.now()
      if (query) gl.beginQuery(timer.TIME_ELAPSED_EXT, query)
      camera.rotation.y += turn
      step()
      if (query) gl.endQuery(timer.TIME_ELAPSED_EXT)
      const sent = performance.now()
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel)
      if (i < 5) continue
      submit.push(sent - start)
      total.push(performance.now() - start)
      if (query) queries.push(query)
    }
    for (const query of queries) {
      while (!gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE)) await new Promise(resolve => setTimeout(resolve, 2))
      gpu.push(gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6)
      gl.deleteQuery(query)
    }
    const summary = (list: number[]) => {
      list.sort((a, b) => a - b)
      return { median: list[list.length >> 1], p95: list[Math.ceil(list.length * 0.95) - 1] }
    }
    return { total: summary(total), submit: summary(submit), gpu: summary(gpu) }
  }
  return {
    bench, internals,
    ready: true, setView, shot, state, stats: () => ({ ...quality.stats(), ...exposure.stats() }),
    goTo(x: number, z: number) { viewer.goTo([x, z]); wake() },
  }
}

export function install(...args: Parameters<typeof api>) { window.__sala = api(...args) }
