// A new burst starts with dt=0 so idle and background time never count as movement.
export function loop(frame: (dt: number, intervalMs: number) => boolean) {
  let pending = 0, previous = 0, paused = false
  function wake() {
    if (!paused && !pending && !document.hidden) pending = requestAnimationFrame(tick)
  }
  function tick(now: number) {
    pending = 0
    const ms = previous ? now - previous : 0
    const moving = frame(Math.min(ms / 1000, 0.08), ms)
    previous = moving ? now : 0
    if (moving) wake()
  }
  function pause(value: boolean) {
    paused = value
    cancelAnimationFrame(pending)
    previous = pending = 0
    if (!value) wake()
  }
  return { wake, pause }
}
