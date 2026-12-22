import { closest, cuts, distance, dot, edges, epsilon, inside, lerp, sub } from './geometry'
import type { Bounds, Edge, Point } from './geometry'

export function navigation(area: Point[], obstacles: Bounds[]) {
  const polygon = edges(area)
  const boundaries = polygon.concat(obstacles.flatMap(({ min: a, max: b }) =>
    edges([a, [a[0], b[1]], b, [b[0], a[1]]])))
  const free = (p: Point) => inside(p, polygon) && !obstacles.some(({ min, max }) =>
    p[0] > min[0] + epsilon && p[0] < max[0] - epsilon &&
    p[1] > min[1] + epsilon && p[1] < max[1] - epsilon)

  // Keep only exposed boundary segments, including corners cut by a wall.
  const border: Edge[] = []
  const vertices: Point[] = []
  for (const edge of boundaries) {
    const [a, b] = edge
    const split = cuts(edge, boundaries)
    for (let i = 1; i < split.length; i++) {
      const p = lerp(a, b, split[i - 1]), q = lerp(a, b, split[i])
      if (distance(p, q) <= epsilon || !free(lerp(p, q, 0.5))) continue
      border.push([p, q])
      for (const v of [p, q]) if (!vertices.some(w => distance(v, w) <= epsilon)) vertices.push(v)
    }
  }
  if (!border.length) throw new Error('Empty navigation area')

  function nearest(p: Point, normal?: Point) {
    if (free(p)) return p
    const points = border.map(e => closest(p, e))
    const front = normal ? points.filter(q => dot(normal, sub(q, p)) >= -epsilon) : points
    return (front.length ? front : points).reduce((a, b) => distance(p, b) < distance(p, a) ? b : a)
  }

  // Endpoints alone cannot detect a crossing through the facade or a thin obstacle.
  function fraction(a: Point, b: Point) {
    const split = cuts([a, b], boundaries)
    for (let i = 1; i < split.length; i++) {
      if (!free(lerp(a, b, (split[i - 1] + split[i]) / 2))) return split[i - 1]
    }
    return 1
  }

  function slide(a: Point, b: Point): Point {
    const t = fraction(a, b)
    if (t === 1) return b
    const contact = lerp(a, b, t)
    let best = contact
    for (const edge of border) {
      if (distance(closest(contact, edge), contact) > epsilon) continue
      const dir = sub(edge[1], edge[0])
      const projected = lerp(contact, [contact[0] + dir[0], contact[1] + dir[1]],
        dot(dir, sub(b, contact)) / dot(dir, dir))
      const end = lerp(contact, projected, fraction(contact, projected))
      if (distance(end, b) < distance(best, b)) best = end
    }
    return best
  }

  // Dijkstra on the visibility graph of a small static polygon with holes.
  const cost = (a: Point, b: Point) => fraction(a, b) === 1 ? distance(a, b) : Infinity
  const graph = vertices.map(a => vertices.map(b => cost(a, b)))
  function path(start: Point, destination: Point): Point[] {
    const a = nearest(start), b = nearest(destination)
    if (fraction(a, b) === 1) return [a, b]
    const nodes = [...vertices, b]
    const dist = nodes.map(v => cost(a, v))
    const prev = nodes.map(() => -1)
    const seen = new Set<number>()
    while (true) {
      let i = -1
      for (let j = 0; j < nodes.length; j++) {
        if (!seen.has(j) && dist[j] < (dist[i] ?? Infinity)) i = j
      }
      if (i === -1) return [a]
      if (i === vertices.length) {
        const route = []
        for (; i !== -1; i = prev[i]) route.push(nodes[i])
        return [a, ...route.reverse()]
      }
      seen.add(i)
      nodes.forEach((v, j) => {
        const next = dist[i] + (graph[i][j] ?? cost(nodes[i], v))
        if (next < dist[j]) { dist[j] = next; prev[j] = i }
      })
    }
  }
  return { free, nearest, fraction, slide, path }
}
export type Navigation = ReturnType<typeof navigation>
