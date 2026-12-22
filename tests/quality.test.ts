import { expect, it, vi } from 'vitest'
import type { WebGLRenderer } from 'three'
import { Quality } from '../src/core/quality'

function simulate(audit: boolean, hdr: boolean) {
  const renderer = { extensions: { has: () => hdr } } as unknown as WebGLRenderer
  const quality = new Quality(renderer, audit)
  const sample = (ms: number, count: number) => {
    for (let i = 0; i < count; i++) quality.record(ms)
  }
  return { quality, sample }
}

it('reduces DPR in stages and recovers only after sustained fast frames', () => {
  vi.stubGlobal('devicePixelRatio', 3)
  try {
    const { quality, sample } = simulate(false, true)
    expect(quality.ratio).toBe(1.5)
    sample(45, 30)
    expect(quality.ratio).toBe(1.5)
    sample(45, 30)
    expect(quality.ratio).toBe(1.25)
    sample(45, 60)
    expect(quality.high).toBe(false)
    sample(16, 210)
    expect(quality.ratio).toBe(1)
    sample(16, 30)
    expect(quality.ratio).toBe(1.25)
    expect(quality.high).toBe(true)
  } finally {
    vi.unstubAllGlobals()
  }
})

it('keeps audit stable and the planar pass off for incompatible hardware', () => {
  const fixed = simulate(true, true)
  fixed.sample(60, 300)
  expect(fixed.quality.high).toBe(true)
  expect(fixed.quality.ratio).toBe(1)
  const limited = simulate(false, false)
  limited.sample(12, 600)
  expect(limited.quality.high).toBe(false)
})
