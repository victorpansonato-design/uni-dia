import {
  Box3, Frustum, LinearFilter, Matrix4, Vector3, VideoTexture, type Material, type Mesh, type PerspectiveCamera, type Texture,
} from 'three'

const PLAYING = 2

interface Screen {
  box: Box3
  file: string
  materials: { glowMap: { value: Texture | null }, glowEncoded: { value: number } }[]
  poster: (Texture | null)[]
  video?: HTMLVideoElement
  texture?: VideoTexture
  fresh: boolean
}

/** LED screens: the nearest two in view play their loop, muted. The rest show the picture of their material. */
export class Screens {
  private list: Screen[] = []
  private frustum = new Frustum()
  private matrix = new Matrix4()
  private middle = new Vector3()
  private asleep = false
  /** A video plays in view, so the picture is never final. */
  live = false

  constructor(meshes: Map<string, Mesh[]>, files: Record<string, string>, private wake: () => void) {
    for (const [id, group] of meshes) {
      if (!files[id]) continue
      const box = new Box3()
      group.forEach(mesh => box.expandByObject(mesh))
      const materials = group.flatMap(mesh => [mesh.material].flat() as Material[])
        .filter(m => m.defines && 'GLOW' in m.defines).map(m => m.userData.maps)
      if (!materials.length) continue
      this.list.push({ box, file: files[id], materials, poster: materials.map(m => m.glowMap.value), fresh: false })
    }
  }

  private open(screen: Screen) {
    const video = document.createElement('video')
    Object.assign(video, { src: screen.file, muted: true, loop: true, playsInline: true, preload: 'auto', crossOrigin: 'anonymous' })
    const texture = new VideoTexture(video)
    texture.flipY = false
    texture.minFilter = texture.magFilter = LinearFilter
    texture.generateMipmaps = false
    // A new video frame is the only thing that asks for a new picture.
    const next = () => {
      screen.fresh = true
      this.wake()
      video.requestVideoFrameCallback?.(next)
    }
    if ('requestVideoFrameCallback' in video) video.requestVideoFrameCallback(next)
    else (video as HTMLVideoElement).addEventListener('timeupdate', next)
    video.addEventListener('playing', () => screen.materials.forEach(maps => {
      maps.glowMap.value = texture
      maps.glowEncoded.value = 1
    }), { once: true })
    video.addEventListener('error', () => screen.materials.forEach((maps, i) => {
      maps.glowMap.value = screen.poster[i]
      maps.glowEncoded.value = 0
    }))
    screen.video = video
    screen.texture = texture
  }

  /** Choose who plays. Returns whether a playing screen has a new image to draw. */
  update(camera: PerspectiveCamera) {
    if (!this.list.length || this.asleep) return false
    camera.updateMatrixWorld()
    this.frustum.setFromProjectionMatrix(this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    const near = this.list.filter(s => this.frustum.intersectsBox(s.box))
      .sort((a, b) => a.box.distanceToPoint(camera.position) - b.box.distanceToPoint(camera.position)
        || a.box.getCenter(this.middle).distanceTo(camera.position) - b.box.getCenter(this.middle).distanceTo(camera.position))
      .slice(0, PLAYING)
    let changed = false
    this.live = near.some(s => s.video && s.video.readyState > 1 && !s.video.paused)
    for (const screen of this.list) {
      if (near.includes(screen)) {
        if (!screen.video) this.open(screen)
        if (screen.video!.paused) screen.video!.play().catch(() => {})
        changed ||= screen.fresh
      } else if (screen.video && !screen.video.paused) screen.video.pause()
      screen.fresh = false
    }
    return changed
  }

  /** Hidden tab or lost context: stop decoding. */
  sleep(value: boolean) {
    this.asleep = value
    if (value) for (const { video } of this.list) video?.pause()
  }
}
