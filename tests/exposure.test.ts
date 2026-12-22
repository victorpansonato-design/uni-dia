import { expect, it } from 'vitest'
import { approach, LIMITS, meter } from '../src/core/exposure'

const plain = (light: number) => new Float32Array(8 * 4 * 4).fill(light)

it('opens for a dark view and closes for a bright one, within limits', () => {
  expect(meter(plain(0.001), 8, 4)).toBe(LIMITS[1])
  expect(meter(plain(100), 8, 4)).toBe(LIMITS[0])
  expect(meter(plain(0.001), 8, 4, [0.9, 1.15])).toBe(1.15)
  expect(meter(plain(0.33), 8, 4)).toBeGreaterThan(meter(plain(0.36), 8, 4))
})

it('gives the centre more weight than the border', () => {
  const centre = plain(0.4), border = plain(0.4)
  const at = (x: number, y: number) => (x + y * 8) * 4
  centre.fill(0.6, at(3, 1), at(5, 1))
  border.fill(0.6, at(0, 0), at(2, 0))
  expect(meter(centre, 8, 4)).toBeLessThan(meter(border, 8, 4))
})

it('settles in about 0.8 s whatever the frame rate', () => {
  for (const fps of [30, 60, 144]) {
    let value = 1
    for (let i = 0; i < fps * 0.8; i++) value = approach(value, 1.5, 1 / fps)
    expect(value).toBeGreaterThan(1.46)
    expect(value).toBeLessThanOrEqual(1.5)
  }
  expect(approach(1.4999, 1.5, 1 / 60)).toBe(1.5)
})
