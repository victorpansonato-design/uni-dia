import { distance, lerp, type Point } from './geometry'
import type { Navigation } from './path'

function journey(route: Point[]) {
  const lengths = route.slice(1).map((v, i) => distance(route[i], v))
  const total = lengths.reduce((s, v) => s + v, 0)
  const duration = Math.min(2.6, 0.32 + total / 4.5)
  let elapsed = 0
  return (dt: number) => {
    elapsed += dt
    const t = Math.min(1, elapsed / duration)
    if (t === 1) return { position: route[route.length - 1], done: true }
    let remaining = total * t * t * (3 - 2 * t)
    for (let i = 0; i < lengths.length; i++) {
      if (remaining < lengths[i]) {
        return { position: lerp(route[i], route[i + 1], remaining / lengths[i]), done: false }
      }
      remaining -= lengths[i]
    }
    return { position: route[route.length - 1], done: true }
  }
}

export class Travel {
  private trip?: ReturnType<typeof journey>
  private redirect?: Point
  private brake = 0
  private cut?: Point
  private fade = 0
  opacity = 1
  get active() { return !!this.trip || !!this.cut || this.fade > 0 }

  constructor(private nav: Navigation) {}

  stop() {
    this.trip = this.redirect = this.cut = undefined
    this.fade = 0
    this.opacity = 1
  }

  start(from: Point, to: Point, reduced: boolean) {
    if (reduced) {
      this.stop()
      this.cut = this.nav.path(from, to).at(-1)
      return
    }
    if (this.trip) {
      this.redirect = to
      this.brake = 0.1
    } else this.trip = journey(this.nav.path(from, to))
  }

  step(p: Point, dt: number) {
    if (this.cut || this.fade > 0) {
      this.fade += dt
      if (this.fade >= 0.12 && this.cut) {
        p = this.cut
        this.cut = undefined
      }
      this.opacity = Math.min(1, Math.abs(this.fade / 0.12 - 1))
      if (this.fade >= 0.24) this.fade = 0
      return p
    }
    if (!this.trip) return p
    const { position, done } = this.trip(dt * (this.redirect ? this.brake / 0.1 : 1))
    if (this.redirect && ((this.brake -= dt) <= 0 || done)) {
      this.trip = journey(this.nav.path(position, this.redirect))
      this.redirect = undefined
    } else if (done) this.trip = undefined
    return position
  }
}
