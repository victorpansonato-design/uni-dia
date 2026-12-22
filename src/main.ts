import { Scene } from 'three'
import { createRenderer } from './core/render'
import { Quality } from './core/quality'
import { loop } from './core/loop'
import { Viewer } from './nav/camera'
import { input } from './nav/input'
import { Marker } from './nav/marker'
import { Planar } from './room/planar'
import { loadRoom } from './room/load'

async function start() {
  const audit = new URLSearchParams(location.search).get('audit') === '1'
  const renderer = createRenderer()
  const canvas = renderer.domElement
  const quality = new Quality(renderer, audit)
  const scene = new Scene()
  const planar = new Planar()
  const viewer = new Viewer(audit)
  const { camera } = viewer
  const room = await loadRoom(renderer, scene, planar, quality.high)
  const marker = new Marker(viewer, room.targets, canvas)
  scene.add(marker.ring)

  function resize() {
    canvas.style.width = canvas.style.height = ''
    renderer.setDrawingBufferSize(innerWidth, innerHeight, quality.ratio)
    viewer.resize(innerWidth, innerHeight)
  }
  function draw() {
    renderer.info.reset()
    planar.draw(renderer, scene, camera, quality.high)
    renderer.render(scene, camera)
    canvas.style.opacity = viewer.travel.opacity < 1 ? String(viewer.travel.opacity) : ''
  }
  const scheduler = loop((dt, ms) => {
    if (quality.record(ms)) resize()
    const moving = controls.update(dt)
    draw()
    return moving
  })
  const controls = input(canvas, viewer, marker, scheduler.wake)
  let lost = false
  function suspend() {
    controls.reset()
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
    suspend()
  })
  window.addEventListener('resize', () => {
    resize()
    controls.reset()
  })
  resize()
  await renderer.compileAsync(scene, camera)
  draw()
  if (audit) {
    canvas.style.transition = 'none'
    const { install } = await import('./audit')
    install(viewer, marker, quality, canvas, controls.reset, (width, height) => {
      renderer.setDrawingBufferSize(width, height, 1)
      canvas.style.width = width + 'px'
      canvas.style.height = height + 'px'
      draw()
    }, scheduler.wake)
  }
  canvas.classList.add('visible')
}

start().catch(error => {
  console.error(error)
  document.body.textContent = 'Não foi possível carregar a sala.'
})
