import { ShaderChunk, Vector3, type MeshStandardMaterial } from 'three'
import type { Planar } from './planar'

export interface BoxProbe {
  center: number[]
  boxMin: number[]
  boxMax: number[]
}

// Correct the direction before PMREM filtering. Outside the box keep the original ray.
const correction = `
  vec3 extent = mix(roomMin, roomMax, step(vec3(0.0), reflectVec));
  vec3 dist = (extent - roomPosition) / max(abs(reflectVec), vec3(1e-6)) * sign(reflectVec);
  dist = mix(vec3(1e8), dist, step(vec3(1e-6), abs(reflectVec)));
  float travel = min(min(dist.x, dist.y), dist.z);
  if (travel > 0.0 && all(greaterThanEqual(roomPosition, roomMin))
                   && all(lessThanEqual(roomPosition, roomMax))) {
    reflectVec = normalize(roomPosition + travel * reflectVec - roomCenter);
  }
`

const planarSample = `
  if (floorLod > 0.0) {
    vec4 projected = floorProjection * vec4(roomPosition, 1.0);
    vec2 uv = projected.xy / projected.w * 0.5 + 0.5;
    vec2 border = min(uv, 1.0 - uv);
    float fade = smoothstep(0.0, 0.05, min(border.x, border.y));
    float lod = clamp(floorLod + log2(max(0.001, roughness * roughness * 0.15)), 0.0, floorLod);
    envMapColor.rgb = mix(envMapColor.rgb, textureLod(floorImage, uv, lod).rgb, fade);
  }
`

export function reflections(material: MeshStandardMaterial, probe: BoxProbe, floor?: Planar) {
  const baked = !!material.lightMap
  material.customProgramCacheKey = () => 'room-r188-' + baked + '-' + !!floor
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, {
      roomCenter: { value: new Vector3().fromArray(probe.center) },
      roomMin: { value: new Vector3().fromArray(probe.boxMin) },
      roomMax: { value: new Vector3().fromArray(probe.boxMax) },
    }, floor?.uniforms)
    shader.vertexShader = 'varying vec3 roomPosition;\n' + shader.vertexShader.replace(
      '#include <worldpos_vertex>', `#include <worldpos_vertex>
      #ifdef USE_ENVMAP
        roomPosition = worldPosition.xyz;
      #endif`)
    const fragment = ShaderChunk.envmap_physical_pars_fragment.replace(
      /vec4 envMapColor = textureLod\( envMap, envMapRotation \* reflectVec, .*?;/,
      line => correction + line + (floor ? planarSample : ''))
    shader.fragmentShader = `
      varying vec3 roomPosition;
      uniform vec3 roomCenter, roomMin, roomMax;
      ${floor ? 'uniform mat4 floorProjection; uniform sampler2D floorImage; uniform float floorLod;' : ''}
    ` + shader.fragmentShader.replace('#include <envmap_physical_pars_fragment>', fragment)
    if (baked) {
      shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_maps>',
        ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', ''))
    }
  }
}
