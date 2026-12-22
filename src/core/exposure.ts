import {
  DataUtils, HalfFloatType, Matrix4, WebGLRenderTarget, type PerspectiveCamera, type Scene, type WebGLRenderer,
} from 'three'
import { MIRRORED } from '../room/materials'

const WIDTH = 48, HEIGHT = 32
const KEY = 0.34 // display-linear mean that puts the white wall near 215 of 255
const LAMP = 3 // brighter pixels are light sources and count only up to here
export type Range = readonly [number, number]
export const LIMITS: Range = [0.6, 1.7] // around the exposure of the manifest, unless it brings its own pair
const SETTLE = 0.8 // seconds to cover 95% of the way
const INTERVAL = 250

/** Exposure factor for a small linear RGBA frame, weighting the centre like a phone does. */
export function meter(pixels: ArrayLike<number>, width: number, height: number, [low, high] = LIMITS) {
  let sum = 0, total = 0
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const i = (x + y * width) * 4
    const u = (x + 0.5) / width * 2 - 1, v = (y + 0.5) / height * 2 - 1
    const weight = Math.exp(-(u * u + v * v))
    const light = 0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]
    sum += weight * Math.min(light, LAMP)
    total += weight
  }
  const mean = sum / total
  return mean > 0 ? Math.min(high, Math.max(low, KEY / mean)) : high
}

export function approach(value: number, goal: number, dt: number) {
  const next = goal * (value / goal) ** Math.exp(-3 * dt / SETTLE)
  return Math.abs(next / goal - 1) < 0.004 ? goal : next
}

/** Eye adaptation: measures a tiny linear frame and moves the renderer exposure slowly towards it. */
export class Exposure {
  private target = new WebGLRenderTarget(WIDTH, HEIGHT, { type: HalfFloatType })
  private raw = new Uint16Array(WIDTH * HEIGHT * 4)
  private view = new Matrix4()
  private seen = new Matrix4()
  private last = -Infinity
  private job = 0
  private pending = false
  private value = 1
  private goal = 1
  private base = 1
  private range = LIMITS
  private enabled: boolean

  constructor(private renderer: WebGLRenderer, setting: number | Range, private wake: () => void) {
    const { extensions } = renderer
    if (typeof setting === 'number') this.base = setting
    else this.range = setting
    this.enabled = extensions.has('EXT_color_buffer_float') || extensions.has('EXT_color_buffer_half_float')
  }

  get adapting() { return this.pending || this.value !== this.goal }

  private render(scene: Scene, camera: PerspectiveCamera) {
    const { renderer } = this
    const layers = camera.layers.mask
    camera.layers.set(MIRRORED)
    const previous = renderer.getRenderTarget()
    renderer.setRenderTarget(this.target)
    renderer.render(scene, camera)
    renderer.setRenderTarget(previous)
    camera.layers.mask = layers
  }

  private read() { return meter(Array.from(this.raw, DataUtils.fromHalfFloat), WIDTH, HEIGHT, this.range) }

  private apply() { this.renderer.toneMappingExposure = this.base * this.value }

  /** Call once per frame, after the floor reflection. Returns whether more frames are needed. */
  update(scene: Scene, camera: PerspectiveCamera, dt: number, now: number, moving: boolean) {
    if (!this.enabled) return false
    this.value = approach(this.value, this.goal, dt)
    this.apply()
    camera.updateMatrixWorld()
    this.view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    if (!this.pending && !this.view.equals(this.seen) && (!moving || now - this.last > INTERVAL)) {
      this.seen.copy(this.view)
      this.last = now
      this.pending = true
      const job = ++this.job
      this.render(scene, camera)
      this.renderer.readRenderTargetPixelsAsync(this.target, 0, 0, WIDTH, HEIGHT, this.raw).then(() => {
        if (job !== this.job) return
        this.goal = this.read()
        this.pending = false
        this.wake()
      }, () => { if (job === this.job) this.pending = false })
    }
    return this.value !== this.goal
  }

  /** Measure and jump to the final value in the same frame. */
  settle(scene: Scene, camera: PerspectiveCamera) {
    if (!this.enabled) return
    this.job++
    this.pending = false
    this.render(scene, camera)
    this.renderer.readRenderTargetPixels(this.target, 0, 0, WIDTH, HEIGHT, this.raw)
    this.value = this.goal = this.read()
    this.seen.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.apply()
  }

  /** The GPU context was lost: forget the reading in flight. */
  reset() {
    this.job++
    this.pending = false
    this.seen.set(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
  }

  stats() { return { exposure: this.base * this.value, exposureGoal: this.base * this.goal } }
}
