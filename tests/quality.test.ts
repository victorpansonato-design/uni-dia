import { expect, it, vi } from 'vitest'
import type { WebGLRenderer } from 'three'
import { Quality } from '../src/core/quality'

function simulate(hdr = true) {
  const renderer = { extensions: { has: () => hdr } } as unknown as WebGLRenderer
  const quality = new Quality(renderer)
  const sample = (ms: number, count: number, moving = true) => {
    for (let i = 0; i < count; i++) quality.record(ms, moving)
  }
  return { quality, sample }
}

it('gives up pixels within a third of a second of slow frames, never below half', () => {
  const { quality, sample } = simulate()
  sample(25, 20)
  expect(quality.scale).toBeLessThan(0.7)
  sample(20, 60)
  expect(quality.scale).toBe(0.5)
  expect(quality.high).toBe(true)
})

it('gives the pixels back when fewer of them made no difference', () => {
  const { quality, sample } = simulate()
  sample(27, 40)
  expect(quality.scale).toBe(0.5)
  sample(27, 20)
  expect(quality.scale).toBe(0.75)
  sample(27, 20 * 30)
  expect(quality.scale).toBe(0.75)
})

it('recovers with sustained fast frames, without returning at once to the size that failed', () => {
  const { quality, sample } = simulate()
  quality.scale = 1
  sample(20, 20)
  expect(quality.scale).toBeLessThan(0.95)
  sample(16.7, 700)
  expect(quality.scale).toBeCloseTo(0.95)
  sample(16.7, 200)
  expect(quality.scale).toBe(1)
})

it('ignores still frames', () => {
  const { quality, sample } = simulate()
  sample(90, 100, false)
  expect(quality.scale).toBe(0.8)
  expect(quality.frames).toBe(100)
})

it('sizes the canvas by the device, up to four megapixels', () => {
  vi.stubGlobal('devicePixelRatio', 3)
  try {
    const { quality } = simulate()
    expect(quality.ratio(390, 844)).toBe(2)
    expect(quality.ratio(2560, 1440) ** 2 * 2560 * 1440).toBeCloseTo(4e6)
  } finally {
    vi.unstubAllGlobals()
  }
})

it('keeps the floor reflection off without a high dynamic range target', () => {
  expect(simulate(false).quality.high).toBe(false)
})

it('starts from the measured cost', () => {
  const { quality } = simulate()
  quality.start(1000 / 60)
  expect(quality.scale).toBeCloseTo(0.8)
  quality.start(100)
  expect(quality.scale).toBe(0.5)
})
