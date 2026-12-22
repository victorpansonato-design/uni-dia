import { distance, type Point } from './geometry'
import { keys, type Viewer } from './camera'
import type { Marker } from './marker'

type Contact = { start: Point, last: Point, began: number, time: number, moved: boolean }

export function input(canvas: HTMLCanvasElement, viewer: Viewer, marker: Marker, wake: () => void) {
  const contacts = new Map<number, Contact>()
  const client = (e: PointerEvent): Point => [e.clientX, e.clientY]
  let hover: Point | undefined
  function reset() {
    hover = undefined
    contacts.clear()
    viewer.held.clear()
    viewer.stopSpin()
    marker.ring.visible = false
    wake()
  }

  canvas.addEventListener('pointerdown', e => {
    if (e.button !== 0) return
    viewer.stopSpin()
    hover = undefined
    contacts.set(e.pointerId, {
      start: client(e), last: client(e), began: e.timeStamp, time: e.timeStamp, moved: false,
    })
    if (contacts.size > 1) contacts.forEach(c => { c.moved = true })
    wake()
  })

  window.addEventListener('pointermove', e => {
    const c = contacts.get(e.pointerId)
    const p = client(e)
    if (!c) {
      if (!contacts.size && e.pointerType === 'mouse') {
        hover = e.target === canvas ? p : undefined
        wake()
      }
      return
    }
    if (contacts.size > 1) {
      const other = [...contacts.values()].find(v => v !== c)!
      const before = distance(other.last, c.last), after = distance(other.last, p)
      if (Math.min(before, after) > 2) viewer.zoom(before / after)
    } else {
      if (!c.moved && distance(c.start, p) < (e.pointerType === 'touch' ? 8 : 4)) return
      c.moved = true
      viewer.drag(p[0] - c.last[0], p[1] - c.last[1], canvas.clientHeight, (e.timeStamp - c.time) / 1000)
    }
    c.last = p
    c.time = e.timeStamp
    wake()
  })

  window.addEventListener('pointerup', e => {
    const c = contacts.get(e.pointerId)
    if (!c) return
    contacts.delete(e.pointerId)
    const p = client(e)
    if (!c.moved && e.timeStamp - c.began <= 360 && distance(c.start, p) <= 8) {
      const goal = marker.pick(p, false)
      if (goal) viewer.goTo(goal)
    }
    if (e.timeStamp - c.time > 70 || contacts.size) viewer.stopSpin()
    if (e.pointerType === 'mouse' && e.target === canvas) hover = p
    wake()
  })

  canvas.addEventListener('pointerleave', e => {
    if (e.pointerType !== 'mouse') return
    hover = undefined
    if (contacts.has(e.pointerId)) reset()
    else wake()
  })
  window.addEventListener('pointercancel', reset)
  window.addEventListener('blur', reset)
  canvas.addEventListener('wheel', e => {
    e.preventDefault()
    const scale = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1
    viewer.zoom(Math.exp(e.deltaY * scale * 0.001))
    wake()
  }, { passive: false })
  window.addEventListener('keydown', e => {
    if (!keys.includes(e.code) || e.altKey || e.ctrlKey || e.metaKey) return
    e.preventDefault()
    viewer.held.add(e.code)
    wake()
  })
  window.addEventListener('keyup', e => viewer.held.delete(e.code))

  return {
    reset,
    update(dt: number) {
      const active = viewer.step(dt, contacts.size > 0)
      if (hover && !contacts.size) marker.pick(hover, true)
      else marker.ring.visible = false
      return active
    },
  }
}
