import spec from '../../data/room.spec.json'
import type { Bounds, Point } from '../nav/geometry'

export const { room } = spec
function point(pair: number[]): Point {
  if (pair.length !== 2) throw new Error('Expected [x,z]')
  return [pair[0], pair[1]]
}
/** What a folder may bring in nav.json, with the shape of `nav` in data/room.spec.json. */
export type RawNav = Omit<typeof spec.nav, 'start'> & {
  /** `wide` opens fully zoomed out. */
  start: typeof spec.nav.start & { wide?: boolean }
}
function parse({ area, obstacles, start, eyeHeight }: RawNav) {
  return {
    eyeHeight,
    area: area.map(point),
    obstacles: obstacles.map(({ min, max, id }) => ({
      min: point(min), max: point(max), id,
    } satisfies Bounds & { id: string })),
    start: { position: point(start.position), lookAt: start.lookAt as [number, number, number], wide: start.wide ?? false },
  }
}
export const nav = parse(spec.nav)
/** Replace the navigation. Call before creating the viewer. */
export function setNav(raw: RawNav) { Object.assign(nav, parse(raw)) }
export const far = 2 * Math.hypot(room.length, room.width, room.height)
export const near = nav.eyeHeight / 40
