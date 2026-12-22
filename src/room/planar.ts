import {
  HalfFloatType, LinearMipmapLinearFilter, Matrix4, PerspectiveCamera, Plane, Vector3, Vector4,
  WebGLRenderTarget, type Object3D, type Scene, type WebGLRenderer,
} from 'three'

export class Planar {
  private mirror = new PerspectiveCamera()
  private plane = new Plane()
  private clip = new Vector4()
  private corner = new Vector4()
  private forward = new Vector3()
  private target = new WebGLRenderTarget(1, 1, {
    type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter,
  })
  readonly floors: Object3D[] = []
  readonly uniforms = {
    floorImage: { value: this.target.texture },
    floorProjection: { value: new Matrix4() },
    floorLod: { value: 0 },
  }

  draw(renderer: WebGLRenderer, scene: Scene, camera: PerspectiveCamera, high: boolean) {
    const { mirror, target, uniforms, clip, corner } = this
    uniforms.floorLod.value = 0
    if (!high || !this.floors.length || camera.position.y <= 0) return
    const { width, height } = renderer.domElement
    target.setSize(Math.max(1, width >> 1), Math.max(1, height >> 1))
    mirror.copy(camera, false)
    mirror.layers.set(0)
    mirror.position.y *= -1
    mirror.up.set(0, 1, 0).applyQuaternion(camera.quaternion)
    mirror.up.y *= -1
    camera.getWorldDirection(this.forward)
    this.forward.y *= -1
    mirror.lookAt(this.forward.add(mirror.position))
    mirror.updateMatrixWorld()

    // Oblique near plane through y=0, following three's Reflector (WebGL clip space).
    const plane = this.plane.setComponents(0, 1, 0, 0).applyMatrix4(mirror.matrixWorldInverse)
    clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant)
    corner.set(Math.sign(clip.x), Math.sign(clip.y), 1, 1).applyMatrix4(mirror.projectionMatrixInverse)
    const denominator = clip.dot(corner)
    if (denominator <= 1e-6) return
    clip.multiplyScalar(2 / denominator)
    const m = mirror.projectionMatrix.elements
    m[2] = clip.x
    m[6] = clip.y
    m[10] = clip.z + 1
    m[14] = clip.w
    mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert()
    uniforms.floorProjection.value.multiplyMatrices(mirror.projectionMatrix, mirror.matrixWorldInverse)
    uniforms.floorLod.value = Math.log2(Math.max(target.width, target.height))
    const previous = renderer.getRenderTarget()
    for (const floor of this.floors) floor.visible = false
    try {
      renderer.setRenderTarget(target)
      renderer.render(scene, mirror)
    } finally {
      renderer.setRenderTarget(previous)
      for (const floor of this.floors) floor.visible = true
    }
  }
}
