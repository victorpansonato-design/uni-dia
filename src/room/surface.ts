import {
  BackSide, BoxGeometry, CubeCamera, HalfFloatType, LinearMipmapLinearFilter, Mesh, MeshBasicMaterial,
  MeshPhysicalMaterial, NoBlending, Scene, ShaderMaterial, Vector3, WebGLCubeRenderTarget, type MeshStandardMaterial,
  type Texture, type WebGLRenderer,
} from 'three'
import type { Planar } from './planar'

export interface BoxProbe {
  center: number[]
  boxMin: number[]
  boxMax: number[]
}

const CUBE = 128
const SATIN = 0.5 // rougher than this, a reflection has no shape left
/** The room as every glossy surface sees it. Rougher surfaces read a smaller mip. */
export const environment = {
  roomCube: { value: null as Texture | null },
  roomCenter: { value: new Vector3() },
  roomMin: { value: new Vector3() },
  roomMax: { value: new Vector3() },
}

export function setProbe({ center, boxMin, boxMax }: BoxProbe) {
  environment.roomCenter.value.fromArray(center)
  environment.roomMin.value.fromArray(boxMin)
  environment.roomMax.value.fromArray(boxMax)
}

/** Turn the equirectangular probe into a mipmapped cube, cheaper to read than three's PMREM atlas. */
export function cubeFrom(renderer: WebGLRenderer, probe: Texture) {
  const target = new WebGLCubeRenderTarget(CUBE, {
    type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter,
  })
  const material = new ShaderMaterial({
    uniforms: { probe: { value: probe } }, side: BackSide, blending: NoBlending, depthTest: false, toneMapped: false,
    vertexShader: 'varying vec3 way; void main() { way = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `#include <common>
      uniform sampler2D probe; varying vec3 way;
      void main() { gl_FragColor = vec4(textureLod(probe, equirectUv(normalize(way)), 0.0).rgb, 1.0); }`,
  })
  const box = new Mesh(new BoxGeometry(2, 2, 2), material)
  const scene = new Scene().add(box)
  new CubeCamera(0.1, 10, target).update(renderer, scene)
  box.geometry.dispose()
  material.dispose()
  environment.roomCube.value = target.texture
}

const vertex = `
  roomPosition = (modelMatrix * vec4(transformed, 1.0)).xyz;
  roomNormal = mat3(modelMatrix) * normal;
  roomUv = uv;
  floorScreen = gl_Position;
`
const varyings = 'varying vec3 roomPosition, roomNormal; varying vec2 roomUv; varying vec4 floorScreen;\n'

const functions = `
  uniform samplerCube roomCube;
  uniform vec3 roomCenter, roomMin, roomMax, glow;
  uniform float gloss, metal, coat, coatGloss, specularScale;
  uniform sampler2D ormMap, coatMap, bumpMap, glowMap;
  uniform vec2 bumpScale;
  uniform float glowEncoded;
  // Fit of the split-sum BRDF (Karis, "Physically Based Shading on Mobile"): x scales F0, y adds.
  vec2 brdf(float rough, float nv) {
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    return vec2(-1.04, 1.04) * a + r.zw;
  }
  // Mip whose texel matches the width of the GGX lobe: ${CUBE} texels span 90 degrees.
  float mip(float rough) { return max(0.0, log2(rough * rough * ${(CUBE * 4 / Math.PI).toFixed(1)})); }
  // Where a ray leaves the room, seen from the probe.
  vec3 boxed(vec3 dir) {
    if (any(lessThan(roomPosition, roomMin - 0.01)) || any(greaterThan(roomPosition, roomMax + 0.01))) return dir;
    vec3 exits = (mix(roomMin, roomMax, step(vec3(0.0), dir)) - roomPosition) / (sign(dir) * max(abs(dir), vec3(1e-5)));
    return roomPosition + max(0.0, min(min(exits.x, exits.y), exits.z)) * dir - roomCenter;
  }
`

const shade = `
  vec3 n = normalize(roomNormal) * (gl_FrontFacing ? 1.0 : -1.0);
  vec3 v = normalize(cameraPosition - roomPosition);
  float nv = clamp(dot(n, v), 0.0, 1.0);
  #ifdef WEAVE
    // Seen from the side the threads cover the holes of the weave.
    diffuseColor.a = mix(diffuseColor.a, 1.0, 1.0 - nv);
  #endif
  #ifndef USE_LIGHTMAP
    outgoingLight *= textureLod(roomCube, n, 16.0).rgb;
  #endif
  #ifndef MATTE
    #ifdef BUMP
      vec3 dx = dFdx(roomPosition), dy = dFdy(roomPosition);
      vec2 tx = dFdx(roomUv), ty = dFdy(roomUv);
      vec3 px = cross(dy, n), py = cross(n, dx);
      vec3 t = px * tx.x + py * ty.x, b = px * tx.y + py * ty.y;
      vec3 bump = texture2D(bumpMap, roomUv).xyz * 2.0 - 1.0;
      vec3 bent = normalize(mat3(t, b, n * sqrt(max(dot(t, t), dot(b, b)))) * vec3(bump.xy * bumpScale, bump.z));
    #else
      vec3 bent = n;
    #endif
    float rough = gloss, metallic = metal;
    #ifdef ORM
      vec4 orm = texture2D(ormMap, roomUv);
      rough *= orm.g;
      metallic *= orm.b;
    #endif
    rough = clamp(rough, 0.03, 1.0);
    vec3 f0 = mix(vec3(0.04 * specularScale), diffuseColor.rgb, metallic);
    vec2 split = brdf(rough, nv);
    vec3 mirrored = f0 * split.x + split.y * specularScale;
    outgoingLight *= (1.0 - metallic) * (1.0 - mirrored);
    #ifndef SATIN
      vec3 away = boxed(reflect(-v, bent));
    #endif
    #ifdef SATIN
      // A lobe this wide sees about what the surface itself receives.
      vec3 radiance = reflectedLight.indirectDiffuse / max(diffuseColor.rgb, vec3(1e-3));
    #elif defined(FLOOR)
      // Written by Planar in screen space, weighted by alpha: the share of the lobe it could see. The probe is coarse,
      // so it only steps in where the mirrored image saw less than half.
      vec3 radiance;
      vec4 image = floorReady > 0.0 ? texture2D(floorImage, floorScreen.xy / floorScreen.w * 0.5 + 0.5) : vec4(0.0);
      float known = smoothstep(0.0, 0.5, image.a);
      radiance = known < 1.0 ? textureLod(roomCube, away, mip(rough)).rgb : vec3(0.0);
      radiance = mix(radiance, image.rgb / max(image.a, 1e-3), known);
    #else
      vec3 radiance = textureLod(roomCube, away, mip(rough)).rgb;
    #endif
    outgoingLight += radiance * mirrored;
    #ifdef COAT
      vec2 film = brdf(coatGloss, nv);
      float cover = coat * texture2D(coatMap, roomUv).r * (0.04 * film.x + film.y);
      outgoingLight = outgoingLight * (1.0 - cover) + cover * textureLod(roomCube, away, mip(coatGloss)).rgb;
    #endif
  #endif
  #ifdef GLOW
    vec4 lit = texture2D(glowMap, roomUv);
    // Video arrives still encoded: the browser cannot upload it as sRGB.
    outgoingLight += glow * (glowEncoded > 0.0 ? sRGBTransferEOTF(lit).rgb : lit.rgb);
  #else
    outgoingLight += glow;
  #endif
`

/**
 * The light is already in the lightmap, so a full PBR material pays for a lot that never changes.
 * This one is albedo times lightmap plus one reflection read, with the same inputs as the glTF material.
 */
export function surface(source: MeshStandardMaterial, lightMap?: Texture, intensity = 1,
  { floor, blind = false }: { floor?: Planar, blind?: boolean } = {}) {
  const { name, map, color, opacity, transparent, side, alphaTest, depthWrite, normalMap, roughnessMap, emissiveMap } = source
  const glow = source.emissive.clone().multiplyScalar(source.emissiveIntensity)
  const glowing = glow.r + glow.g + glow.b > 0
  const black = color.r + color.g + color.b === 0
  const coat = source instanceof MeshPhysicalMaterial ? source.clearcoat : 0
  const specularScale = source instanceof MeshPhysicalMaterial ? source.specularIntensity : 1
  const satin = !!lightMap && !floor && !coat && !roughnessMap && source.metalness === 0 && source.roughness > SATIN
  const material = new MeshBasicMaterial({
    name, map, color, opacity, transparent, side, alphaTest, depthWrite, forceSinglePass: true,
    lightMap: lightMap ?? null, lightMapIntensity: intensity,
  })
  const flags = {
    MATTE: !specularScale || (glowing && black), WEAVE: blind, FLOOR: !!floor, ORM: !!roughnessMap,
    BUMP: !!normalMap && !floor && !satin,
    SATIN: satin, COAT: coat > 0, GLOW: glowing && !!emissiveMap,
  }
  material.defines = Object.fromEntries(Object.entries(flags).filter(([, on]) => on).map(([key]) => [key, '']))
  const own = {
    glow: { value: glow }, gloss: { value: source.roughness }, metal: { value: source.metalness },
    coat: { value: coat }, coatGloss: { value: source instanceof MeshPhysicalMaterial ? source.clearcoatRoughness : 0 },
    specularScale: { value: specularScale }, bumpScale: { value: source.normalScale },
    ormMap: { value: roughnessMap }, bumpMap: { value: normalMap }, glowMap: { value: emissiveMap }, glowEncoded: { value: 0 },
    coatMap: { value: source instanceof MeshPhysicalMaterial ? source.clearcoatMap : null },
  }
  // For the loader, which uploads them before entering, and for live screens.
  material.userData.maps = own
  material.userData.roughness = {
    map: roughnessMap, factor: source.roughness, mean: source.userData.roughnessMean ?? source.roughness,
  }
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, environment, own, floor?.uniforms)
    shader.vertexShader = varyings + shader.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>' + vertex)
    shader.fragmentShader = varyings +
      (floor ? 'uniform sampler2D floorImage; uniform float floorReady;\n' : '') +
      shader.fragmentShader.replace('void main() {', functions + 'void main() {')
        .replace('#include <opaque_fragment>', shade + '#include <opaque_fragment>')
  }
  material.customProgramCacheKey = () => 'room-' + !!floor
  return material
}

