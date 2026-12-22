import {
  AddEquation, Camera, CustomBlending, HalfFloatType, LinearSRGBColorSpace, Matrix4, Mesh, NearestFilter, NoBlending, OneFactor,
  PlaneGeometry, RGBAFormat, RGBFormat, Scene, ShaderMaterial, UnsignedByteType, UnsignedInt101111Type, Vector2, WebGLRenderTarget,
  type PerspectiveCamera, type WebGLRenderer,
} from 'three'

/** Sub-pixel positions of a still image, averaged one per frame: costs a frame each, not a multisampled buffer. */
const SAMPLES = 8
const jitter = Array.from({ length: SAMPLES }, (_, i) => {
  const halton = (base: number) => {
    let f = 1, r = 0
    for (let n = i; n; n = Math.floor(n / base)) r += (f /= base) * (n % base)
    return r
  }
  return [i ? halton(2) - 0.5 : 0, i ? halton(3) - 0.5 : 0]
})

const vertexShader = 'varying vec2 at; void main() { at = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }'
const common = `
  #include <common>
  #include <tonemapping_pars_fragment>
  varying vec2 at;
  uniform sampler2D image;
  uniform vec2 texel, region;
  vec3 tone(vec2 uv) { return clamp(NeutralToneMapping(texture2D(image, min(uv, region - 0.5 * texel)).rgb), 0.0, 1.0); }
  vec3 encode(vec3 color) {
    // Half a step of noise hides the bands of a plain wall in 8 bits.
    return sRGBTransferOETF(vec4(color, 1.0)).rgb + (rand(gl_FragCoord.xy) - 0.5) / 255.0;
  }
`
// Edge smoothing of the moving picture, after FXAA (Lottes): find the edge direction from luma, blend along it.
const moving = common + `
  // Detecting an edge needs only a rough brightness; the exact tone curve runs once, or on the few pixels of an edge.
  float luma(vec3 c) { float l = dot(c, vec3(0.299, 0.587, 0.114)); return sqrt(min(1.0, l)); }
  float look(vec2 offset) {
    return luma(texture2D(image, min(at * region + offset * texel, region - 0.5 * texel)).rgb * toneMappingExposure);
  }
  void main() {
    vec2 uv = at * region;
    vec3 middle = tone(uv);
    float m = luma(middle);
    float nw = look(vec2(-0.5)), ne = look(vec2(0.5, -0.5)), sw = look(vec2(-0.5, 0.5)), se = look(vec2(0.5));
    float low = min(m, min(min(nw, ne), min(sw, se))), high = max(m, max(max(nw, ne), max(sw, se)));
    if (high - low > max(0.03, high * 0.08)) {
      vec2 way = vec2(sw + se - nw - ne, nw + sw - ne - se);
      way *= min(4.0, 1.0 / (min(abs(way.x), abs(way.y)) + 0.01));
      way = clamp(way, -4.0, 4.0) * texel;
      vec3 near = 0.5 * (tone(uv - way / 6.0) + tone(uv + way / 6.0));
      vec3 wide = 0.5 * near + 0.25 * (tone(uv - way * 0.5) + tone(uv + way * 0.5));
      float l = luma(wide);
      middle = l < low || l > high ? near : wide;
    }
    gl_FragColor = vec4(encode(middle), 1.0);
  }
`
const add = common + 'void main() { gl_FragColor = vec4(tone(at), 1.0); }'
const still = common + 'void main() { vec4 sum = texture2D(image, at); gl_FragColor = vec4(encode(sum.rgb / sum.a), 1.0); }'

/**
 * Draws the scene in linear light into an offscreen buffer and tone maps it to the canvas. While moving, the buffer is
 * used only in part (`scale`), so resolution can follow the GPU without reallocating anything. At rest, frames accumulate.
 */
export class Frame {
  readonly color: WebGLRenderTarget
  private sum: WebGLRenderTarget
  private scene = new Scene()
  private screen = new Camera()
  private quad = new Mesh(new PlaneGeometry(2, 2))
  private uniforms = {
    image: { value: null as unknown }, texel: { value: new Vector2() }, region: { value: new Vector2() },
    toneMappingExposure: { value: 1 },
  }
  private passes: Record<'moving' | 'add' | 'still', ShaderMaterial>
  private count = 0
  private scale = 0
  private size = new Vector2()
  private drawn = new Matrix4()
  private view = new Matrix4()
  /** Drawn over the picture, straight on the canvas. */
  readonly overlay = new Scene()

  constructor(private renderer: WebGLRenderer) {
    const { extensions } = renderer
    const float = extensions.has('EXT_color_buffer_float')
    const half = float || extensions.has('EXT_color_buffer_half_float')
    // 32 bits of high dynamic range per pixel; the blending only needs source alpha.
    this.color = new WebGLRenderTarget(1, 1, float ? { format: RGBFormat, type: UnsignedInt101111Type }
      : { format: RGBAFormat, type: half ? HalfFloatType : UnsignedByteType })
    this.sum = new WebGLRenderTarget(1, 1, {
      type: half ? HalfFloatType : UnsignedByteType, depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter,
    })
    this.color.texture.colorSpace = this.sum.texture.colorSpace = LinearSRGBColorSpace
    const pass = (fragmentShader: string) => new ShaderMaterial({
      uniforms: this.uniforms, vertexShader, fragmentShader, depthTest: false, depthWrite: false, blending: NoBlending, toneMapped: false,
    })
    this.passes = { moving: pass(moving), add: pass(add), still: pass(still) }
    Object.assign(this.passes.add, {
      blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneFactor, transparent: true,
    })
    this.quad.frustumCulled = false
    this.scene.add(this.quad)
  }

  /** The picture is final: nothing left to accumulate. */
  get done() { return this.count >= SAMPLES }

  /** Something other than the camera changed. */
  refresh() { this.count = 0; this.drawn.elements[0] = NaN }

  private run(name: keyof Frame['passes'], target: WebGLRenderTarget | null, image: WebGLRenderTarget) {
    this.quad.material = this.passes[name]
    this.uniforms.image.value = image.texture
    this.renderer.setRenderTarget(target)
    this.renderer.autoClear = false
    this.renderer.render(this.scene, this.screen)
    this.renderer.autoClear = true
  }

  private paint(scene: Scene, camera: PerspectiveCamera, scale: number) {
    const { color, size, renderer } = this
    this.scale = scale
    const width = Math.max(1, Math.round(size.x * scale)), height = Math.max(1, Math.round(size.y * scale))
    color.viewport.set(0, 0, width, height)
    color.scissor.set(0, 0, width, height)
    color.scissorTest = true
    this.uniforms.region.value.set(width / size.x, height / size.y)
    renderer.setRenderTarget(color)
    renderer.render(scene, camera)
  }

  /** `busy` while the camera or the exposure changes: one sample, `scale` of the pixels, and no accumulation. */
  draw(scene: Scene, camera: PerspectiveCamera, scale: number, busy: boolean) {
    const { renderer, color, sum, size, uniforms, view } = this
    const { x, y } = size
    renderer.getDrawingBufferSize(size)
    if (x !== size.x || y !== size.y || color.width !== size.x) {
      color.setSize(size.x, size.y)
      sum.setSize(size.x, size.y)
      uniforms.texel.value.set(1 / size.x, 1 / size.y)
      this.count = 0
    }
    uniforms.toneMappingExposure.value = renderer.toneMappingExposure
    camera.updateMatrixWorld()
    view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    if (!view.equals(this.drawn) || busy) this.count = 0
    if (busy) {
      if (!view.equals(this.drawn) || scale !== this.scale) this.paint(scene, camera, scale)
      this.drawn.copy(view)
      this.run('moving', null, color)
    } else {
      if (!this.done) {
        const [dx, dy] = jitter[this.count]
        camera.setViewOffset(size.x, size.y, dx, dy, size.x, size.y)
        this.paint(scene, camera, 1)
        camera.clearViewOffset()
        this.drawn.copy(view)
        if (!this.count) {
          renderer.setRenderTarget(sum)
          renderer.setClearColor(0, 0)
          renderer.clear()
          renderer.setClearColor(0, 1)
        }
        this.run('add', sum, color)
        this.count++
      }
      this.run('still', null, sum)
    }
    if (this.overlay.children.some(o => o.visible)) {
      renderer.autoClear = false
      renderer.render(this.overlay, camera)
      renderer.autoClear = true
    }
  }
}
