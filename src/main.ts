import { Scene } from 'three'
import { createRenderer } from './core/render'
import { Exposure } from './core/exposure'
import { Frame } from './core/frame'
import { breathe, Loading } from './core/loading'
import { Quality } from './core/quality'
import { loop } from './core/loop'
import { Viewer } from './nav/camera'
import { input } from './nav/input'
import { Marker } from './nav/marker'
import { Planar } from './room/planar'
import { loadRoom, openRoom } from './room/load'

async function start() {
  const audit = new URLSearchParams(location.search).get('audit') === '1'
  const loading = new Loading()
  loading.set('code', 1)
  const found = await openRoom()
  const renderer = createRenderer()
  const canvas = renderer.domElement
  const quality = new Quality(renderer)
  const scene = new Scene()
  const planar = new Planar()
  const frame = new Frame(renderer)
  const viewer = new Viewer(audit)
  const { camera } = viewer
  const room = await loadRoom(found, renderer, scene, planar, loading, () => scheduler.wake())
  const marker = new Marker(viewer, room.targets, canvas)
  frame.overlay.add(marker.ring)
  const exposure = new Exposure(renderer, room.exposure, () => scheduler.wake())
  let ready = false, lost = false

  function resize() {
    canvas.style.width = canvas.style.height = ''
    renderer.setDrawingBufferSize(innerWidth, innerHeight, audit ? 1 : quality.ratio(innerWidth, innerHeight))
    viewer.resize(innerWidth, innerHeight)
  }
  /** One frame on the way. Returns whether the picture still changes. */
  function draw(dt: number, now: number, moving: boolean) {
    renderer.info.reset()
    if (room.screens?.update(camera)) {
      frame.refresh()
      planar.refresh()
    }
    planar.draw(renderer, scene, camera, quality.high)
    const adapting = exposure.update(scene, camera, dt, now, moving)
    // With a video in view each picture lasts one frame, too short to gather samples: smooth its edges instead.
    const live = !!room.screens?.live
    frame.draw(scene, camera, moving ? quality.scale : 1, moving || adapting || live)
    canvas.style.opacity = viewer.travel.opacity < 1 ? String(viewer.travel.opacity) : ''
    return adapting || (!live && !frame.done)
  }
  /** The finished picture at once: exposure settled and every sample in. */
  function settle() {
    renderer.info.reset()
    planar.draw(renderer, scene, camera, quality.high)
    exposure.settle(scene, camera)
    do frame.draw(scene, camera, 1, false)
    while (!frame.done)
  }
  const scheduler = loop((dt, ms) => {
    if (!ready) return false
    const moving = controls.update(dt)
    quality.record(ms, moving)
    return draw(dt, performance.now(), moving) || moving
  })
  const controls = input(canvas, viewer, marker, scheduler.wake)
  function suspend() {
    controls.reset()
    room.screens?.sleep(lost || document.hidden)
    scheduler.pause(lost || document.hidden)
  }
  document.addEventListener('visibilitychange', suspend)
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault()
    lost = true
    suspend()
  })
  canvas.addEventListener('webglcontextrestored', () => {
    lost = false
    room.restore()
    planar.refresh()
    exposure.reset()
    frame.refresh()
    suspend()
  })
  window.addEventListener('resize', () => {
    resize()
    controls.reset()
  })
  resize()

  // Programs depend on the target they draw to, so compile for the offscreen buffer.
  renderer.setRenderTarget(frame.color)
  const compiled = renderer.compileAsync(scene, camera)
  renderer.setRenderTarget(null)
  await compiled
  loading.set('compile', 1)
  // Look around once: geometry reaches the GPU and every pass has run before anybody sees the room.
  const pixel = new Uint8Array(4), gl = renderer.getContext()
  let cost = 0
  for (let i = 0; i < 8; i++) {
    const began = performance.now()
    camera.rotation.y += Math.PI / 2
    draw(0, began, true)
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel)
    // The first turn uploads and links, the second one measures.
    if (i >= 4) cost += (performance.now() - began) / 4
    loading.set('warm', (i + 1) / 8)
    await breathe()
  }
  quality.start(cost)
  settle()
  ready = true
  await loading.leave()
  if (audit) {
    const { install } = await import('./audit')
    install(viewer, marker, quality, canvas, controls.reset, exposure, frame, (width, height) => {
      renderer.setDrawingBufferSize(width, height, 1)
      canvas.style.width = width + 'px'
      canvas.style.height = height + 'px'
      settle()
    }, scheduler.wake, () => { draw(1 / 60, performance.now(), true) }, { renderer, scene, planar, exposure, quality, camera, frame })
  }
}

start().catch(error => {
  console.error(error)
  document.body.textContent = 'Não foi possível carregar a sala.'
})
