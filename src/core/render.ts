import { AgXToneMapping, SRGBColorSpace, WebGLRenderer } from 'three'

export function createRenderer() {
  const renderer = new WebGLRenderer({ antialias: true })
  renderer.toneMapping = AgXToneMapping
  renderer.outputColorSpace = SRGBColorSpace
  renderer.info.autoReset = false
  document.body.append(renderer.domElement)
  return renderer
}
