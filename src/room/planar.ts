import {
  Camera, HalfFloatType, LinearMipmapLinearFilter, MathUtils, Matrix4, Mesh, NoBlending, PerspectiveCamera, Plane, PlaneGeometry,
  Scene, ShaderMaterial, Vector2, Vector3, Vector4, WebGLRenderTarget, type Material, type Texture,
  type WebGLRenderer,
} from 'three'
import { MIRRORED } from './materials'
import type { BoxProbe } from './surface'

const TAPS = 16
// The mirrored view is wider than the screen so rough lobes near the border still find something to hit.
const MARGIN = 1.35
const MIRROR_SCALE = 0.25
const RESOLVE_SCALE = 1 / 5

// Hammersley set in polar form, shared by every pixel: no noise, the prefiltered mips hide the pattern.
const taps = Array.from({ length: TAPS }, (_, i) => {
  let bits = 0
  for (let b = 1, n = i; n; b++, n >>= 1) bits += (n & 1) / 2 ** b
  return new Vector2(Math.sqrt((i + 0.5) / TAPS), bits * 2 * Math.PI)
})

// Rough mirror. For each floor point, sample the visible GGX lobe, find where each ray leaves the room and
// read that point in the mirrored image. Blur therefore grows with the distance from object to floor and stretches
// at grazing angles by itself. alpha is how much of the lobe the image covers; the probe supplies the rest.
const resolve = `
  uniform sampler2D image, roughnessMap;
  uniform bool hasRoughnessMap;
  uniform float roughnessFactor, texel;
  uniform mat4 unproject, projection;
  uniform vec3 eye, roomMin, roomMax;
  uniform vec2 taps[${TAPS}];
  varying vec2 at;
  void main() {
    gl_FragColor = vec4(0.0);
    vec4 far = unproject * vec4(at, 1.0, 1.0);
    vec3 ray = normalize(far.xyz / far.w - eye);
    if (ray.y > -1e-3) return;
    vec3 origin = eye - ray * eye.y / ray.y;
    vec3 inside = clamp(origin, roomMin, roomMax);
    float rough = roughnessFactor * (hasRoughnessMap ? textureLod(roughnessMap, vec2(0.5), 16.0).g : 1.0);
    float a = max(rough * rough, 1e-3), a2 = a * a;
    vec3 v = -ray.xzy;
    vec3 stretched = normalize(vec3(a * v.xy, v.z));
    vec3 side = normalize(vec3(-stretched.y, stretched.x + 1e-6, 0.0));
    vec3 up = cross(stretched, side);
    float maskV = 2.0 / (1.0 + sqrt(1.0 + a2 * (1.0 / (v.z * v.z) - 1.0)));
    vec3 sum = vec3(0.0);
    float covered = 0.0, total = 0.0;
    for (int i = 0; i < ${TAPS}; i++) {
      float x = taps[i].x * cos(taps[i].y), y = taps[i].x * sin(taps[i].y);
      y = mix(sqrt(1.0 - x * x), y, 0.5 * (1.0 + stretched.z));
      vec3 h = x * side + y * up + sqrt(max(0.0, 1.0 - x * x - y * y)) * stretched;
      h = normalize(vec3(a * h.xy, max(1e-4, h.z)));
      vec3 l = reflect(-v, h);
      if (l.z <= 1e-3) continue;
      float weight = 2.0 / (1.0 + sqrt(1.0 + a2 * (1.0 / (l.z * l.z) - 1.0)));
      total += weight;
      vec3 dir = l.xzy;
      vec3 exits = (mix(roomMin, roomMax, step(vec3(0.0), dir)) - inside) / (sign(dir) * max(abs(dir), vec3(1e-5)));
      float travel = max(0.02, min(min(exits.x, exits.y), exits.z));
      vec4 hit = projection * vec4(origin + dir * travel, 1.0);
      if (hit.w <= 0.0) continue;
      vec2 uv = hit.xy / hit.w * 0.5 + 0.5;
      vec2 border = min(uv, 1.0 - uv);
      weight *= smoothstep(0.0, 0.08, min(border.x, border.y));
      if (weight <= 0.0) continue;
      // Compare the footprint of this ray with one texel, both measured at the hit.
      float d = h.z * h.z * (a2 - 1.0) + 1.0;
      float pdf = a2 / (PI * d * d) * maskV / (4.0 * v.z);
      vec3 seen = origin + dir * travel - vec3(eye.x, -eye.y, eye.z);
      float cosine = hit.w / length(seen);
      float area = travel * travel / (float(${TAPS}) * pdf);
      float pixel = texel * texel * cosine * cosine * cosine * dot(seen, seen);
      float lod = max(0.0, 0.5 * log2(area / pixel) + 1.0);
      sum += weight * textureLod(image, uv, lod).rgb;
      covered += weight;
    }
    gl_FragColor = vec4(sum, covered) / max(total, 1e-4);
  }
`

export class Planar {
  private mirror = new PerspectiveCamera()
  private plane = new Plane()
  private clip = new Vector4()
  private corner = new Vector4()
  private forward = new Vector3()
  private projection = new Matrix4()
  private view = new Matrix4()
  private drawn = new Matrix4()
  private size = new Vector2()
  private target = new WebGLRenderTarget(1, 1, {
    type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter,
  })
  private resolved = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false })
  private material = new ShaderMaterial({
    uniforms: {
      image: { value: this.target.texture }, roughnessMap: { value: null as Texture | null },
      hasRoughnessMap: { value: false }, roughnessFactor: { value: 1 }, texel: { value: 0 },
      unproject: { value: new Matrix4() }, projection: { value: new Matrix4() }, eye: { value: new Vector3() },
      roomMin: { value: new Vector3() }, roomMax: { value: new Vector3() }, taps: { value: taps },
    },
    vertexShader: 'varying vec2 at; void main() { at = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: '#include <common>\n' + resolve,
    depthTest: false, depthWrite: false, blending: NoBlending, toneMapped: false,
  })
  private pass = new Scene()
  private screen = new Camera()
  private dirty = true
  readonly floors: Mesh[] = []
  readonly uniforms = {
    floorImage: { value: this.resolved.texture },
    floorReady: { value: 0 },
  }

  constructor() {
    const quad = new Mesh(new PlaneGeometry(2, 2), this.material)
    quad.frustumCulled = false
    this.pass.add(quad)
  }

  add(floor: Mesh) {
    this.floors.push(floor)
    this.refresh()
  }

  bounds(probe: BoxProbe) {
    this.material.uniforms.roomMin.value.fromArray(probe.boxMin)
    this.material.uniforms.roomMax.value.fromArray(probe.boxMax)
  }

  /** Something in the room changed, so the last mirrored image no longer holds. */
  refresh() { this.dirty = true }

  dispose() {
    this.target.dispose()
    this.resolved.dispose()
  }

  draw(renderer: WebGLRenderer, scene: Scene, camera: PerspectiveCamera, high: boolean) {
    const { mirror, target, resolved, uniforms, clip, corner, view, size } = this
    if (!high || !this.floors.length || camera.position.y <= 0) {
      uniforms.floorReady.value = 0
      this.dirty = true
      return
    }
    camera.updateMatrixWorld()
    view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    renderer.getDrawingBufferSize(size)
    const width = Math.ceil(size.x * MIRROR_SCALE), height = Math.ceil(size.y * MIRROR_SCALE)
    if (!this.dirty && view.equals(this.drawn) && target.width === width && target.height === height) return
    target.setSize(width, height)
    resolved.setSize(Math.ceil(size.x * RESOLVE_SCALE), Math.ceil(size.y * RESOLVE_SCALE))

    mirror.copy(camera, false)
    mirror.layers.set(MIRRORED)
    const tangent = Math.tan(MathUtils.degToRad(camera.fov / 2)) * MARGIN
    mirror.fov = 2 * MathUtils.radToDeg(Math.atan(tangent))
    mirror.updateProjectionMatrix()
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
    if (denominator <= 1e-6) {
      uniforms.floorReady.value = 0
      return
    }
    clip.multiplyScalar(2 / denominator)
    const m = mirror.projectionMatrix.elements
    m[2] = clip.x
    m[6] = clip.y
    m[10] = clip.z + 1
    m[14] = clip.w
    mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert()

    const inputs = this.material.uniforms
    const gloss = this.floors.map(f => (f.material as Material).userData.roughness).sort((a, b) => +!!b.map - +!!a.map)[0]
    inputs.roughnessMap.value = gloss.map
    inputs.hasRoughnessMap.value = !!gloss.map
    inputs.roughnessFactor.value = gloss.factor
    inputs.texel.value = 2 * tangent / height
    inputs.projection.value.multiplyMatrices(mirror.projectionMatrix, mirror.matrixWorldInverse)
    inputs.unproject.value.copy(view).invert()
    inputs.eye.value.setFromMatrixPosition(camera.matrixWorld)

    const previous = renderer.getRenderTarget()
    for (const floor of this.floors) floor.visible = false
    try {
      renderer.setRenderTarget(target)
      renderer.render(scene, mirror)
      renderer.setRenderTarget(resolved)
      renderer.render(this.pass, this.screen)
    } finally {
      renderer.setRenderTarget(previous)
      for (const floor of this.floors) floor.visible = true
    }
    uniforms.floorReady.value = 1
    this.drawn.copy(view)
    this.dirty = false
  }
}
