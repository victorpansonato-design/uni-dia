import { MathUtils, PerspectiveCamera } from 'three'
import { far, nav, near } from '../room/spec'
import { navigation } from './path'
import { Travel } from './travel'
import type { Point } from './geometry'

const FOV = [30, 98] as const // degrees, closest and widest view
export const keys = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']
export class Viewer {
  camera = new PerspectiveCamera(60, 1, near, far)
  area = navigation(nav.area, nav.obstacles)
  travel = new Travel(this.area)
  held = new Set<string>()
  private speedX = 0
  private speedY = 0
  private targetFov = 60
  private baseFov = 60
  readonly motion = matchMedia('(prefers-reduced-motion: reduce)')

  constructor(readonly audit: boolean) {
    const { start, eyeHeight } = nav
    this.camera.rotation.order = 'YXZ'
    this.camera.position.set(start.position[0], eyeHeight, start.position[1])
    this.camera.lookAt(...start.lookAt)
    if (start.wide) this.targetFov = Infinity // resize() brings it to the widest view
  }

  get position(): Point { return [this.camera.position.x, this.camera.position.z] }
  get inertial() { return !this.audit && !this.motion.matches }

  resize(width: number, height: number, fov?: number) {
    const aspect = width / height
    const zoom = this.targetFov / this.baseFov
    this.baseFov = MathUtils.clamp(70 / Math.sqrt(aspect), 52, 86)
    this.camera.aspect = aspect
    this.camera.fov = this.targetFov = fov ?? MathUtils.clamp(zoom * this.baseFov, ...FOV)
    this.camera.updateProjectionMatrix()
  }

  goTo(target: Point) {
    this.stopSpin()
    this.travel.start(this.position, target, this.motion.matches)
  }

  zoom(factor: number) {
    this.targetFov = MathUtils.clamp(this.targetFov * factor, ...FOV)
  }

  private rotate(x: number, y: number) {
    const rot = this.camera.rotation
    rot.y += x
    rot.x = MathUtils.clamp(rot.x + y, -1.36, 1.36)
  }

  drag(dx: number, dy: number, height: number, seconds: number) {
    const scale = 2 * Math.tan(MathUtils.degToRad(this.camera.fov / 2)) / height
    this.rotate(dx * scale, dy * scale)
    if (this.inertial) {
      const velocity = scale / Math.max(0.012, seconds)
      this.speedX = MathUtils.clamp(dx * velocity, -3, 3)
      this.speedY = MathUtils.clamp(dy * velocity, -3, 3)
    }
  }

  stopSpin() { this.speedX = this.speedY = 0 }

  step(dt: number, down: boolean) {
    const pressed = (...codes: string[]) => Number(codes.some(k => this.held.has(k)))
    const forward = pressed('KeyW', 'ArrowUp') - pressed('KeyS', 'ArrowDown')
    const right = pressed('KeyD') - pressed('KeyA')
    const turn = pressed('ArrowLeft') - pressed('ArrowRight')
    if (turn) this.rotate(turn * dt * 1.5, 0)
    if (!this.inertial) this.stopSpin()
    if (!down && (this.speedX || this.speedY)) {
      const decay = Math.exp(-dt * 13)
      this.rotate(this.speedX * (1 - decay) / 13, this.speedY * (1 - decay) / 13)
      this.speedX *= decay
      this.speedY *= decay
      if (Math.hypot(this.speedX, this.speedY) < 0.009) this.stopSpin()
    }
    const p = this.position
    if (forward || right) {
      this.travel.stop()
      const yaw = this.camera.rotation.y
      const s = Math.sin(yaw), c = Math.cos(yaw)
      const stride = 1.45 * dt / Math.hypot(forward, right)
      const next = this.area.slide(p, [p[0] + (right * c - forward * s) * stride,
        p[1] - (forward * c + right * s) * stride])
      this.camera.position.set(next[0], nav.eyeHeight, next[1])
    } else if (this.travel.active) {
      const next = this.travel.step(p, dt)
      this.camera.position.set(next[0], nav.eyeHeight, next[1])
    }
    if (this.camera.fov !== this.targetFov) {
      this.camera.fov = MathUtils.damp(this.camera.fov, this.targetFov, 16, dt)
      if (Math.abs(this.camera.fov - this.targetFov) < 0.02 || this.motion.matches) this.camera.fov = this.targetFov
      this.camera.updateProjectionMatrix()
    }
    return !!(this.travel.active || turn || forward || right || (!down && (this.speedX || this.speedY))
      || this.camera.fov !== this.targetFov)
  }
}
