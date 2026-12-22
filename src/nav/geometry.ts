export type Point = readonly [number, number]
export type Edge = readonly [Point, Point]
export type Bounds = { min: Point, max: Point }
export const epsilon = 1e-8
export const sub = (a: Point, b: Point): Point => [a[0] - b[0], a[1] - b[1]]
export const dot = (a: Point, b: Point) => a[0] * b[0] + a[1] * b[1]
const cross = (a: Point, b: Point) => a[0] * b[1] - a[1] * b[0]
export const distance = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1])
export const lerp = (a: Point, b: Point, t: number): Point =>
  [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]

export function closest(p: Point, [a, b]: Edge): Point {
  const d = sub(b, a)
  const t = dot(sub(p, a), d) / (dot(d, d) || 1)
  return lerp(a, b, Math.max(0, Math.min(1, t)))
}

export function edges(points: readonly Point[]): Edge[] {
  return points.map((a, i) => [a, points[(i + 1) % points.length]])
}

export function inside(p: Point, polygon: Edge[]) {
  let odd = false
  for (const edge of polygon) {
    if (distance(closest(p, edge), p) <= epsilon) return true
    const [a, b] = edge
    if ((a[1] > p[1]) !== (b[1] > p[1]) &&
        p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])) odd = !odd
  }
  return odd
}

// Split at every crossing. Collinear runs are split by the adjacent polygon edges.
export function cuts([a, b]: Edge, boundaries: Edge[]) {
  const axis = sub(b, a)
  const result = [0, 1]
  for (const [c, d] of boundaries) {
    const side = sub(d, c)
    const det = cross(axis, side)
    if (Math.abs(det) < epsilon * epsilon) continue
    const t = cross(sub(c, a), side) / det
    const u = cross(sub(c, a), axis) / det
    if (t > 0 && t < 1 && u >= -epsilon && u <= 1 + epsilon) result.push(t)
  }
  return result.sort((x, y) => x - y)
}
