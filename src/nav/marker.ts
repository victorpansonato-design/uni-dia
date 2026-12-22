import {
  DoubleSide, Matrix3, Mesh, MeshBasicMaterial, Raycaster, RingGeometry, Vector2, Vector3,
} from 'three'
import type { Viewer } from './camera'
import type { Point } from './geometry'

export class Marker {
  private ray = new Raycaster()
  private ndc = new Vector2()
  private normal = new Vector3()
  private normalMatrix = new Matrix3()
  private axis = new Vector3(0, 0, 1)
  readonly ring = new Mesh(new RingGeometry(0.87, 1, 64), new MeshBasicMaterial({
    side: DoubleSide, forceSinglePass: true, transparent: true, opacity: 0.6, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false,
  }))

  constructor(private viewer: Viewer, private targets: Mesh[], private canvas: HTMLCanvasElement) {
    this.ring.layers.set(1)
    viewer.camera.layers.enable(1)
    this.ring.visible = false
  }

  pick(client: Point, show: boolean): Point | undefined {
    const { camera, area } = this.viewer
    const rect = this.canvas.getBoundingClientRect()
    this.ndc.set((client[0] - rect.left) * 2 / rect.width - 1, 1 - (client[1] - rect.top) * 2 / rect.height)
    camera.updateMatrixWorld()
    this.ray.setFromCamera(this.ndc, camera)
    const hit = this.ray.intersectObjects(this.targets, false)[0]
    this.ring.visible = false
    if (!hit?.face) return
    const n = this.normal.copy(hit.face.normal).applyNormalMatrix(this.normalMatrix.getNormalMatrix(hit.object.matrixWorld))
    if (n.dot(this.ray.ray.direction) > 0) n.negate()
    if (n.y < -0.8) return
    // Project onto the camera side even if the corridor has a smaller setback.
    const p = hit.point.addScaledVector(n, camera.near * 0.025)
    const goal = area.nearest([p.x, p.z], [n.x, n.z])
    if (show) {
      this.ring.visible = true
      this.ring.position.copy(p)
      if (n.y > 0.95) {
        this.ring.position.x = goal[0]
        this.ring.position.z = goal[1]
      }
      this.ring.quaternion.setFromUnitVectors(this.axis, n)
      const radius = hit.distance * Math.tan(camera.fov * Math.PI / 360) * 0.058
      this.ring.scale.setScalar(Math.min(camera.position.y / 6, radius))
    }
    return goal
  }
}
