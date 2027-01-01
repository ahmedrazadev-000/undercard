import * as T from 'three';
/** One sun for a whole place. Two shadow maps share it: a fine one that follows the fighters and is drawn every frame, and a wide one of everything that stands still (houses, trees, lamps, parapets, people), drawn once. Both are read by the same light, so a fighter who walks into the shade of a tree is in the shade.
 *  three has no light that reads two maps. The second map hangs on a second, black light that is skipped when surfaces are lit. */
const line = /directLight\.color \*= \( directLight\.visible && receiveShadow \) \? (getShadow\( directionalShadowMap[^;]*?\)) : 1\.0;/;
let taught = false;
function teach() {
  if (taught) return; taught = true; const c = T.ShaderChunk as Record<string, string>; let s = c.lights_fragment_begin; if (!line.test(s)) throw new Error('shadow code of three has changed');
  const wide = `sunWide( vDirectionalShadowCoord[ 1 ], directionalLightShadows[ 1 ].shadowBias, directionalLightShadows[ 1 ].shadowIntensity )`;
  c.shadowmap_pars_fragment += `\n#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1\nfloat sunWide(vec4 q,float bias,float k){vec3 s=q.xyz/q.w;s.z+=bias;if(any(lessThan(s.xy,vec2(0.)))||any(greaterThan(s.xy,vec2(1.)))||s.z>1.)return 1.;vec2 t=.55/vec2(textureSize(directionalShadowMap[1],0));return mix(1.,(texture(directionalShadowMap[1],vec3(s.xy+vec2(t.x,t.y),s.z))+texture(directionalShadowMap[1],vec3(s.xy+vec2(-t.x,t.y),s.z))+texture(directionalShadowMap[1],vec3(s.xy+vec2(0.,-1.4*t.y),s.z)))/3.,k);}\n#endif`;
  s = s.replace(line, (_, near) => `\n#if NUM_DIR_LIGHT_SHADOWS > 1 && UNROLLED_LOOP_INDEX == 0\ndirectLight.color *= ( directLight.visible && receiveShadow ) ? ${near} * ${wide} : 1.0;\n#elif NUM_DIR_LIGHT_SHADOWS < 2\ndirectLight.color *= ( directLight.visible && receiveShadow ) ? ${near} : 1.0;\n#endif`);
  const a = s.indexOf('getDirectionalLightInfo( directionalLight, directLight );'), b = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );', i = s.indexOf(b, a); c.lights_fragment_begin = s.slice(0, i) + '#if !( defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1 && UNROLLED_LOOP_INDEX == 1 )\n' + b + '\n#endif' + s.slice(i + b.length);
}
teach();
export class Sun {
  /** The black light that carries the wide map. */ wide = new T.DirectionalLight(0x000000, 1); dir = new T.Vector3(.5, .7, .5).normalize(); private cast = new T.Vector3();
  constructor() { const L = this.wide; L.castShadow = true; L.shadow.autoUpdate = false; L.shadow.bias = -.0012; L.shadow.normalBias = .10; L.shadow.radius = 2.2; const c = L.shadow.camera; c.near = 1; c.far = 130; }
  /** az: degrees round the sky picture, el: degrees above the horizon. */
  aim(az: number, el: number) { const a = az * Math.PI / 180, e = el * Math.PI / 180; this.dir.set(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)); }
  /** Draws the wide map: call once for a place. Everything in `group` throws a shadow for this one picture and none in the fine map. */
  bake(r: T.WebGLRenderer, scene: T.Scene, cam: T.Camera, group: T.Object3D, hide: T.Object3D[], size: number, reach = 24) {
    const L = this.wide, c = L.shadow.camera; if (L.shadow.mapSize.x !== size) { L.shadow.mapSize.set(size, size); L.shadow.map?.dispose(); (L.shadow as any).map = null; } c.left = c.bottom = -reach; c.right = c.top = reach; c.updateProjectionMatrix(); L.target.position.set(0, 0, 0); L.position.copy(this.dir).multiplyScalar(70); L.updateMatrixWorld(); L.target.updateMatrixWorld();
    const on: T.Object3D[] = [], box = new T.Box3(); group.updateMatrixWorld(true); group.traverse(o => { const m = o as T.Mesh, k = m.material as T.Material; if (!m.isMesh || m.castShadow || m.name === 'sky' || !k || Array.isArray(k) || (k.transparent && !m.customDepthMaterial) || (k as T.ShaderMaterial).isShaderMaterial || k.depthWrite === false || m.userData.noCast) return; box.setFromObject(m); if (box.min.y > 40 || box.max.y < .08) return; m.castShadow = true; on.push(m); });
    const was = hide.map(h => h.visible); hide.forEach(h => { h.visible = false; }); L.shadow.needsUpdate = true; const auto = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = true; const rt = new T.WebGLRenderTarget(4, 4), old = r.getRenderTarget(); /* only the shadow map of this picture is used: one plain material for everything else, so no other shader has to be built for it now */ const plain = new T.MeshBasicMaterial({ colorWrite: false }), over = scene.overrideMaterial; scene.overrideMaterial = plain; r.setRenderTarget(rt); r.render(scene, cam); r.setRenderTarget(old); scene.overrideMaterial = over; plain.dispose(); rt.dispose(); r.shadowMap.autoUpdate = auto; on.forEach(o => { o.castShadow = false; }); hide.forEach((h, i) => { h.visible = was[i]; }); return on.length;
  }
  get casting() { return this.cast; }
}
