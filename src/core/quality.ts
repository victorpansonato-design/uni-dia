import type { WebGLRenderer } from 'three'

const BUDGET = 1000 / 60
const WINDOW = 20
const MIN = 0.5
const MAX_PIXELS = 4e6

/** Holds 60 frames per second by changing how many pixels a moving frame has. The still image is always complete. */
export class Quality {
  private intervals: number[] = []
  private sum = 0
  private count = 0
  private fast = 0
  private hold = 0
  private first?: number
  private ceiling = 1
  private patience = 0
  private hdr: boolean
  scale = 0.8
  frames = 0

  constructor(private renderer: WebGLRenderer) {
    const { extensions } = renderer
    this.hdr = extensions.has('EXT_color_buffer_float') || extensions.has('EXT_color_buffer_half_float')
  }

  /** Floor reflection. It costs little and its absence shows, so speed never turns it off. */
  get high() { return this.hdr }

  /** Device pixels per CSS pixel of the canvas, reached in full when the camera rests. */
  ratio(width: number, height: number) {
    return Math.min(devicePixelRatio, 2, Math.sqrt(MAX_PIXELS / (width * height)))
  }

  /** First guess from the warm-up, where CPU and GPU ran in series: `ms` at the present scale. */
  start(ms: number) {
    this.scale = Math.min(1, Math.max(MIN, this.scale * Math.sqrt(BUDGET / ms)))
  }

  record(ms: number, moving: boolean) {
    this.frames++
    if (!moving || ms <= 0) {
      this.sum = this.count = 0
      return
    }
    this.intervals.push(ms)
    if (this.intervals.length > 600) this.intervals.shift()
    this.sum += ms
    if (++this.count < WINDOW) return
    const mean = this.sum / this.count
    this.sum = this.count = 0
    if (this.patience && !--this.patience) this.ceiling = 1
    if (mean > BUDGET * 1.12) {
      this.fast = 0
      if (this.hold) {
        this.hold--
        return
      }
      this.first ??= mean
      if (this.scale <= MIN && mean > this.first * 0.9) {
        // Fewer pixels did not help, so something else holds the machine back. Give them back and wait.
        this.scale = 0.75
        this.hold = 30
        this.first = undefined
        return
      }
      // Do not climb straight back to a size that has just failed.
      this.ceiling = Math.max(MIN, this.scale - 0.05)
      this.patience = 40
      this.scale = Math.max(MIN, this.scale * Math.max(0.75, Math.sqrt(BUDGET / mean)))
    } else {
      this.hold = 0
      this.first = undefined
      if (++this.fast >= 3 && this.scale < this.ceiling) {
        this.scale = Math.min(this.ceiling, this.scale + 0.05)
        this.fast = 0
      }
    }
  }

  stats() {
    const { memory, render, programs } = this.renderer.info
    const sorted = this.intervals.slice().sort((a, b) => a - b)
    const samples = sorted.length
    return {
      frames: this.frames, samples, frameMs: sorted.reduce((s, t) => s + t, 0) / samples || 0,
      p95Ms: sorted[Math.ceil(samples * 0.95) - 1] ?? 0,
      calls: render.calls, triangles: render.triangles, programs: programs?.length, ...memory,
      scale: this.scale, planar: this.high,
    }
  }
}
