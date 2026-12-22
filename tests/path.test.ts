import { describe, expect, it } from 'vitest'
import { closest, distance, edges, inside, type Point } from '../src/nav/geometry'
import { navigation } from '../src/nav/path'
import { Travel } from '../src/nav/travel'
import { nav } from '../src/room/spec'

const area: Point[] = [[0, 0], [10, 0], [10, 10], [0, 10]]
const hole = { min: [4, 4], max: [6, 6] } as const
const square = navigation(area, [hole])
const room = navigation(nav.area, nav.obstacles)

describe('2D geometry', () => {
  it('accepts either winding, edges and vertices', () => {
    for (const shape of [area, area.slice().reverse()]) {
      expect(inside([0, 0], edges(shape))).toBe(true)
      expect(inside([1, 0], edges(shape))).toBe(true)
      expect(inside([-1, 0], edges(shape))).toBe(false)
    }
  })
  it('projects to the segment, even if degenerate', () => {
    expect(closest([3, 1], [[0, 0], [1, 1]])).toEqual([1, 1])
    expect(closest([0, 0], [[1, 1], [1, 1]])).toEqual([1, 1])
  })
})

describe('paths and contacts', () => {
  it('walks around an internal rectangle by its visible corners', () => {
    const route = square.path([1, 5], [9, 5])
    expect(route).toHaveLength(4)
    expect(route.slice(1).reduce((d, q, i) => d + distance(q, route[i]), 0)).toBeCloseTo(2 + 2 * Math.sqrt(10))
    expect(distance(square.nearest([5, 5]), [5, 5])).toBeCloseTo(1)
  })
  it('slides along walls and does not tunnel through obstacles', () => {
    expect(square.slide([2, 9], [3, 12])).toEqual([3, 10])
    expect(square.slide([2, 5], [9, 5])).toEqual([4, 5])
    expect(square.slide([4, 5], [5, 6])).toEqual([4, 6])
  })
  it('clips obstacle edges against the outer boundary', () => {
    const clipped = navigation(area, [{ min: [9, 3], max: [11, 6] }])
    expect(clipped.nearest([10, 4.5])).toEqual([9, 4.5])
    expect(clipped.nearest([11, 4.5])).toEqual([10, 3])
    expect(clipped.slide([10, 1], [10, 8])).toEqual([10, 3])
    expect(clipped.path([10, 1], [10, 8])).toHaveLength(4)
  })
  it('stays in the connected component', () => {
    const split = navigation(area, [{ min: [4, -1], max: [5, 11] }])
    expect(split.path([2, 2], [8, 2])).toEqual([[2, 2]])
  })
  it('uses the doorway and stays clear on every segment', () => {
    const a: Point = [-3, 1], b: Point = [-6, -6]
    expect(room.fraction(a, b)).toBeLessThan(1)
    const route = room.path(a, b)
    expect(route.length).toBeGreaterThan(2)
    for (let i = 1; i < route.length; i++) expect(room.fraction(route[i - 1], route[i])).toBe(1)
    expect(route.at(-1)).toEqual(b)
  })
  it('terminates the multi-segment walk even with floating-point residue', () => {
    const trip = new Travel(room)
    const target: Point = [-3, -6]
    trip.start(nav.start.position, target, false)
    expect(trip.step(nav.start.position, 3)).toEqual(target)
    expect(trip.active).toBe(false)
  })
  it('redirects without teleporting and finishes at the new target', () => {
    let p: Point = [1, 5]
    const trip = new Travel(square)
    trip.start(p, [9, 5], false)
    p = trip.step(p, 0.45)
    trip.start(p, [1, 9], false)
    for (let i = 0; i < 200 && trip.active; i++) {
      const next = trip.step(p, 0.02)
      expect(distance(next, p)).toBeLessThan(0.2)
      expect(square.free(next)).toBe(true)
      p = next
    }
    expect(p).toEqual([1, 9])
    expect(trip.active).toBe(false)
  })
  it('cuts at minimum opacity when motion is reduced', () => {
    const trip = new Travel(square)
    trip.start([1, 1], [8, 8], true)
    expect(trip.step([1, 1], 0.12)).toEqual([8, 8])
    expect(trip.opacity).toBe(0)
    trip.step([8, 8], 0.12)
    expect(trip.active).toBe(false)
  })
})
