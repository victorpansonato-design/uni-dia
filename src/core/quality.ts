import type { WebGLRenderer } from 'three'

export class Quality {
  private intervals: number[] = []
  private fast = 0
  private slow = 0
  private sampleCount = 0
  private sum = 0
  private level: number
  private maxLevel: number
  frames = 0

  constructor(private renderer: WebGLRenderer, private audit: boolean) {
    const { extensions } = renderer
    const hdr = extensions.has('EXT_color_buffer_float') || extensions.has('EXT_color_buffer_half_float')
    const compact = extensions.has('EXT_texture_compression_bptc') ||
      (extensions.has('WEBGL_compressed_texture_astc') &&
        renderer.getContext().getExtension('WEBGL_compressed_texture_astc')?.getSupportedProfiles().includes('hdr'))
    this.maxLevel = hdr && (audit || compact) ? 2 : 0
    this.level = this.maxLevel
  }

  get high() { return this.level > 0 }
  get ratio() { return this.audit ? 1 : Math.min(devicePixelRatio, 1 + this.level * 0.25) }

  record(ms: number) {
    this.frames++
    if (ms <= 0) return false
    this.intervals.push(ms)
    if (this.intervals.length > 180) this.intervals.shift()
    if (this.audit) return false
    this.sum += ms
    if (++this.sampleCount < 30) return false
    const mean = this.sum / this.sampleCount
    this.sum = this.sampleCount = 0
    this.slow = mean > 29 ? this.slow + 1 : 0
    this.fast = mean < 19 ? this.fast + 1 : 0
    const next = this.slow >= 2 ? Math.max(0, this.level - 1)
      : this.fast >= 8 ? Math.min(this.maxLevel, this.level + 1) : this.level
    if (next === this.level) return false
    this.slow = this.fast = 0
    this.level = next
    return true
  }

  stats() {
    const { memory, render, programs } = this.renderer.info
    const sorted = this.intervals.slice().sort((a, b) => a - b)
    const samples = sorted.length
    return {
      frames: this.frames, samples, frameMs: sorted.reduce((s, t) => s + t, 0) / samples || 0,
      p95Ms: sorted[Math.ceil(samples * 0.95) - 1] ?? 0,
      calls: render.calls, triangles: render.triangles, programs: programs?.length, ...memory,
      dpr: this.ratio, planar: this.high,
    }
  }
}
