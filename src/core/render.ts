import { SRGBColorSpace, WebGLRenderer } from 'three'

// Smoothing and tone mapping happen in core/frame.ts, so the canvas itself needs neither samples nor depth.
export function createRenderer() {
  const renderer = new WebGLRenderer({ antialias: false, depth: false, powerPreference: 'high-performance' })
  renderer.outputColorSpace = SRGBColorSpace
  renderer.info.autoReset = false
  document.body.prepend(renderer.domElement)
  return renderer
}
