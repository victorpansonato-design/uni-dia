/** The opening screen: an icon and a bar, both in index.html. Each stage owns a share of the bar and only moves forward. */
const shares = { code: 0.03, bytes: 0.62, transcode: 0.15, upload: 0.1, compile: 0.05, warm: 0.05 }
type Stage = keyof typeof shares

export class Loading {
  private done: Record<Stage, number> = { code: 0, bytes: 0, transcode: 0, upload: 0, compile: 0, warm: 0 }
  private root = document.getElementById('loading')
  value = 0

  set(stage: Stage, part: number) {
    this.done[stage] = Math.max(this.done[stage], Math.min(1, part))
    this.value = Object.entries(shares).reduce((sum, [key, share]) => sum + share * this.done[key as Stage], 0)
    this.root?.style.setProperty('--done', String(this.value))
    this.root?.setAttribute('aria-valuenow', String(Math.round(this.value * 100)))
  }

  /** Fade out and leave nothing behind. */
  async leave() {
    const { root } = this
    if (!root) return
    // Let the full bar be seen before it goes.
    await new Promise(resolve => setTimeout(resolve, 180))
    root.classList.add('gone')
    await Promise.race([
      new Promise(resolve => root.addEventListener('transitionend', event => { if (event.target === root) resolve(0) })),
      new Promise(resolve => setTimeout(resolve, 700)),
    ])
    root.remove()
  }
}

/** Give the browser a chance to paint the bar. */
export const breathe = () => new Promise<void>(resolve => {
  const channel = new MessageChannel()
  channel.port1.onmessage = () => { channel.port1.close(); resolve() }
  if (document.hidden) channel.port2.postMessage(0)
  else requestAnimationFrame(() => channel.port2.postMessage(0))
})
