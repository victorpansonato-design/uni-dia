// Shared by every screen page. A page defines `frame(t)` with t from 0 to 1 and calls `serve(frame)`; frame(1) must equal frame(0).
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const mix = (a, b, t) => a + (b - a) * t
const span = (t, a, b) => clamp((t - a) / (b - a))
const smooth = t => t * t * (3 - 2 * t)
const ease = {
  in: t => t * t * t,
  out: t => 1 - (1 - t) ** 5,
  both: t => t < .5 ? 16 * t ** 5 : 1 - (-2 * t + 2) ** 5 / 2,
  soft: t => t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2,
}
const TAU = Math.PI * 2
/** Same small generator as the still art, so the same seed lays out the same picture. */
const generator = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647
const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16))
const blend = (a, b, t) => { const p = rgb(a), q = rgb(b); return `rgb(${p.map((v, i) => Math.round(mix(v, q[i], t)))})` }
async function serve(frame, ...assets) {
  await Promise.all([...['400', '600', '700'].flatMap(w => [document.fonts.load(w + ' 40px Sora'), document.fonts.load(w + ' 40px Inter')]), ...assets])
  await Promise.all([...document.images].map(i => i.decode()))
  window.draw = frame
  frame(0)
  document.body.dataset.ready = '1'
}
