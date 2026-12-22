import spec from '../../data/room.spec.json'
import type { Bounds, Point } from '../nav/geometry'

export const { room } = spec
function point(pair: number[]): Point {
  if (pair.length !== 2) throw new Error('Expected [x,z]')
  return [pair[0], pair[1]]
}
const { area, obstacles, start, eyeHeight } = spec.nav
export const nav = {
  eyeHeight,
  area: area.map(point),
  obstacles: obstacles.map(({ min, max, id }) => ({
    min: point(min), max: point(max), id,
  } satisfies Bounds & { id: string })),
  start: { position: point(start.position), lookAt: start.lookAt as [number, number, number] },
}
export const far = 2 * Math.hypot(room.length, room.width, room.height)
export const near = nav.eyeHeight / 40
