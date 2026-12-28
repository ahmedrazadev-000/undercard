import * as T from 'three'; import type { Quality } from '../game/settings';
/** Fire with a body. Each flame is a small volume that is looked through step by step, so it has depth from every side: a white-yellow heart, orange around it, dark red tips that tear off, and gaps you can see through. One shape serves for the flame in the hand, the ball in flight and the burst. */
const FS = (steps: number) => `varying vec3 o;uniform vec3 uC;uniform float t,k,p,uM,uSeed,uHue;
float h3(vec3 q){q=fract(q*.3183099+vec3(.71,.113,.419));q*=17.;return fract(q.x*q.y*q.z*(q.x+q.y+q.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float den(vec3 q){
  if(uM>1.5){vec3 g=q*1.25+uSeed;q+=(vec3(n3(g),n3(g+17.3),n3(g+31.7))-.5)*(.55+.75*p);q.y*=1.-.18*p;float r=length(q);float e=n3(q*3.1+vec3(uSeed,-t*2.6,0.))*.62+n3(q*7.3+vec3(0.,-t*4.8,uSeed))*.38;float R=.30+.62*p;float shell=1.-abs(r-R*(.62+.25*p))/(.40*(1.-.35*p));return shell*1.05-(1.-e)*(.78+1.15*p)+.14;}
  float b=max(-q.z,0.);float R=q.z>0.?1.:mix(1.,.16,pow(clamp(b/2.7,0.,1.),.72));vec3 c=vec3(q.xy,q.z>0.?q.z*1.12:0.);float sw=b*b*.05;c.xy+=vec2(sin(b*2.1-t*9.+uSeed),cos(b*1.7-t*8.+uSeed))*sw;
  float e=n3(vec3(q.xy*2.3,q.z*1.35+t*6.5)+uSeed)*.60+n3(vec3(q.xy*5.4,q.z*2.6+t*12.)+uSeed)*.40;return (1.-length(c)/R)*1.15-(1.-e)*(.42+.55*clamp(b/1.6,0.,1.))+.06-.30*smoothstep(1.7,2.8,b);}
void main(){vec3 d=normalize(o-uC),B=uM>1.5?vec3(1.15):vec3(1.15,1.15,1.15),lo=uM>1.5?-B:vec3(-1.15,-1.15,-2.85),hi=B;vec3 a=(lo-uC)/d,c=(hi-uC)/d,mn=min(a,c),mx=max(a,c);float s=max(max(mn.x,mn.y),max(mn.z,0.)),e=min(mx.x,min(mx.y,mx.z));if(e<=s)discard;float ds=(e-s)/${steps}.;s+=ds*fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233))+t)*43758.5453);vec3 C=vec3(0.);float A=0.;
for(int i=0;i<${steps};i++){vec3 q=uC+d*s;s+=ds;float v=den(q);if(v<=0.)continue;float core=uM>1.5?0.:smoothstep(.75,.05,length(q*vec3(1.,1.,.8)));float T=clamp(v*1.25+core*.42-(uM>1.5?p*.38:0.),0.,1.);vec3 f=mix(vec3(.30,.022,.004),vec3(1.55,.30,.025),smoothstep(.02,.34,T));f=mix(f,vec3(2.5,1.05,.17),smoothstep(.30,.62,T));f=mix(f,vec3(3.1,2.35,1.15),smoothstep(.60,.98,T));float w=min(1.,v*ds*(uM>1.5?5.2:6.2))*(1.-A);C+=f*w;A+=w;if(A>.97)break;}
C=mix(C,vec3(max(C.r,C.g)*1.15,C.g*.09,C.b*.2+C.g*.13),uHue);gl_FragColor=vec4(C*k,A*k*.80);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`;
export class Flame {
  mesh: T.Mesh; private u: Record<string, T.IUniform>; k = 0; age = 0; private inv = new T.Matrix4();
  constructor(mode: 0 | 2, q: Quality) { const g = mode ? new T.BoxGeometry(2.3, 2.3, 2.3) : new T.BoxGeometry(2.3, 2.3, 4).translate(0, 0, -.85); this.u = { uC: { value: new T.Vector3() }, t: { value: Math.random() * 9 }, k: { value: 0 }, uHue: { value: 0 }, p: { value: 0 }, uM: { value: mode }, uSeed: { value: Math.random() * 20 } }; this.mesh = new T.Mesh(g, new T.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, vertexShader: 'varying vec3 o;void main(){o=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: FS(q === 'low' ? 11 : q === 'medium' ? 16 : 22) })); this.mesh.visible = false; this.mesh.frustumCulled = false; this.mesh.renderOrder = 8; this.mesh.onBeforeRender = (_r, _s, cam) => { this.mesh.updateMatrixWorld(); (this.u.uC.value as T.Vector3).setFromMatrixPosition(cam.matrixWorld).applyMatrix4(this.inv.copy(this.mesh.matrixWorld).invert()); }; }
  /** Place it: the heart at `at`, the tail streaming along `tail`. */
  put(at: T.Vector3, tail: T.Vector3, r: number, long = 1) { this.mesh.position.copy(at); this.mesh.quaternion.setFromUnitVectors(BACK, TMP.copy(tail).normalize()); this.mesh.scale.set(r, r, r * long); }
  step(dt: number, k: number, p = 0) { this.age += dt; this.k = k; this.u.t.value += dt; this.u.k.value = k; this.u.p.value = p; this.mesh.visible = k > .01; }
  /** 0 is fire, 1 is the crimson light of Drakor's blood. */ set hue(v: number) { this.u.uHue.value = v; }
  fresh() { this.age = 0; this.u.uSeed.value = Math.random() * 20; }
  dispose() { this.mesh.geometry.dispose(); (this.mesh.material as T.Material).dispose(); this.mesh.removeFromParent(); }
}
const BACK = new T.Vector3(0, 0, -1), TMP = new T.Vector3();
