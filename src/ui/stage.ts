/** Two small full-window shaders for the painted menus. Neither draws the 3D scene, so they stay smooth on a laptop. */
const VS = 'attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;gl_Position=vec4(p,0.,1.);}';
const N = 'float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<3;i++){s+=a*1.07*n(p);p=p*2.03+17.;a*=.5;}return s;}';
abstract class Stage {
  protected gl: WebGLRenderingContext | null; protected u: Record<string, WebGLUniformLocation | null> = {}; private raf = 0; protected t = 0; private last = 0; private lag = 0; private prog: WebGLProgram | null = null;
  constructor(protected cv: HTMLCanvasElement, fs: string, protected maxScale: number) {
    const gl = this.gl = cv.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!gl) return; const mk = (t: number, s: string) => { const x = gl.createShader(t)!; gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(x)); return x; };
    const p = this.prog = gl.createProgram()!; gl.attachShader(p, mk(gl.VERTEX_SHADER, VS)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, 'precision highp float;varying vec2 v;' + N + fs)); gl.linkProgram(p); gl.useProgram(p); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const l = gl.getAttribLocation(p, 'p'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0); this.raf = requestAnimationFrame(this.loop);
  }
  protected loc(n: string) { return this.u[n] ??= this.gl!.getUniformLocation(this.prog!, n); }
  private loop = (now: number) => { this.raf = requestAnimationFrame(this.loop); const dt = Math.min(.1, (now - (this.last || now)) / 1000); this.last = now; this.t += dt;
    // A slow graphics chip gets a slightly smaller canvas instead of a stutter.
    this.lag = dt > 1 / 34 ? this.lag + dt : Math.max(0, this.lag - dt); if (this.lag > 1.2 && this.maxScale > .7) { this.lag = 0; this.maxScale *= .85; } this.frame(dt); };
  protected fit() { const gl = this.gl!, k = Math.min(this.maxScale, devicePixelRatio || 1), w = Math.round(this.cv.clientWidth * k), h = Math.round(this.cv.clientHeight * k); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; } gl.viewport(0, 0, w, h); gl.uniform2f(this.loc('R'), w, h); gl.uniform1f(this.loc('T'), this.t); }
  protected abstract frame(dt: number): void;
  /** Tests step the picture themselves. */ step(dt: number) { this.t += dt; this.frame(dt); }
  stop() { cancelAnimationFrame(this.raf); this.gl?.getExtension('WEBGL_lose_context')?.loseContext(); }
}
/** The champion, on the left of the title and the menu. He is drawn once per light (cold from the left, crimson from behind on the right), so the lights can move over him, and he breathes, blinks, looks and tenses. EYES and BOX come from tools/title_layers.py. */
export const EYES = [0.3625, 0.5763, 0.5187, 0.5643], BOX = [0.27423, 0.49214, 0.33036, 0.17], SIZE = [1568, 1400];
export class FaceStage extends Stage {
  private ready = 0; private x = 0; private look = [0, 0]; private goal = [0, 0]; private lookT = 1; private blinkT = 6; private blink = 0; private tenseT = 2.5; private tense = 0; /** 0 on the title, 1 on the menu: the camera comes a little closer. */ side = 0; dim = 1; fade = 0;
  constructor(cv: HTMLCanvasElement, src: { blue: string; red: string; shut: string; hall: string }, private onReady?: () => void) {
    super(cv, `uniform vec2 R;uniform float T,S,B,D,F,A,M;uniform vec2 G,O;uniform vec4 E,X;uniform sampler2D blue,red,shut,hall;
      vec3 lin(vec3 c){return c*c;}
      void main(){vec2 q=v;float asp=R.x/R.y,wide=smoothstep(1.55,2.3,asp),slim=1.-smoothstep(.75,1.45,asp);
        // the hall behind him: far away, so it moves least
        vec2 hc=(q-.5)*vec2(min(1.,asp/1.78),min(1.,1.78/asp))*.93+.5+vec2(.006*sin(T*.09)+.010*S,.004*sin(T*.07));float fk=.86+.10*sin(T*.9)*sin(T*2.3)+.10*sin(T*.37);
        vec3 back=lin(texture2D(hall,hc).rgb)*fk*.50;
        // the man: fixed to the left edge and to the floor of the picture
        float z=1.012+.012*sin(T*.10)+.030*S+.20*wide-.10*slim; vec2 c=vec2((q.x-O.x)*asp/A/z+.004+.0026*sin(T*.17)+.075*slim+.008*S,(q.y-.5)/z+.5+O.y+.0024*sin(T*.13+1.)+.035*wide);
        vec2 mid=(E.xy+E.zw)*.5; float dep=exp(-dot((c-mid+vec2(0.,.14))*vec2(A,1.),(c-mid+vec2(0.,.14))*vec2(A,1.))*4.6);
        c.y+=.0034*sin(T*1.25)*(1.-smoothstep(.10,.55,c.y)); c.x+=(.0042*sin(T*.31)+G.x*.0014)*dep; c.y+=.0022*sin(T*.23)*dep;      // breath in the shoulders, a slow turn of the head
        // the brow comes down and the jaw sets, now and then
        vec2 bd=(c-mid-vec2(0.,.057))*vec2(A,1.)/vec2(.21,.045); c.y+=.0060*M*exp(-dot(bd,bd)); vec2 jd=(c-mid+vec2(.01,.355))*vec2(A,1.)/vec2(.23,.10); c.y-=.0037*M*exp(-dot(jd,jd));
        vec2 e1=(c-E.xy)*vec2(A,1.)/vec2(.043,.024),e2=(c-E.zw)*vec2(A,1.)/vec2(.043,.024); float ew=exp(-dot(e1,e1)*1.2)+exp(-dot(e2,e2)*1.2); vec2 g=c-G*vec2(.0043,.0023)*ew;
        vec4 bt=texture2D(blue,g); vec3 b=lin(bt.rgb),r=lin(texture2D(red,g).rgb); float al=bt.a*step(0.,c.x)*step(0.,c.y)*step(c.y,1.); if(c.x>1.||c.y>1.||c.x<0.||c.y<0.){al=0.;b=r=vec3(0.);}
        vec2 bq=(c-X.xy)/X.zw; if(B>.001&&bq.x>0.&&bq.x<1.&&bq.y>0.&&bq.y<1.){vec2 ed=smoothstep(0.,.14,bq)*smoothstep(0.,.14,1.-bq);float k=ed.x*ed.y*B;b=mix(b,lin(texture2D(shut,vec2(bq.x,.5+bq.y*.5)).rgb),k);r=mix(r,lin(texture2D(shut,vec2(bq.x,bq.y*.5)).rgb),k);}
        float fl=.95+.05*sin(T*.7)+.035*sin(T*1.9+2.),fr=.92+.12*sin(T*.53+1.3)+.14*pow(max(0.,sin(T*.41)),12.); float off=1.-smoothstep(.70,.99,c.x);      // his far shoulder sinks into the dark, where the words are
        vec2 w=vec2((q.x-.5)*asp,q.y-.5); float sm=fb(vec2(w.x*1.9-T*.035,w.y*2.5+T*.05)),s2=fb(vec2(w.x*1.5+T*.03,w.y*2.0+T*.06+9.));
        vec3 haze=vec3(.020,.050,.085)*pow(sm,2.2)*1.5*smoothstep(1.0,-.1,abs(w.x+asp*.36))+vec3(.13,.006,.014)*pow(s2,2.4)*1.2*smoothstep(.95,.0,abs(w.x-asp*.20));
        vec3 man=(b*fl+r*fr)*(.25+.75*off); vec3 o=mix(back+haze,man,al*(1.-smoothstep(.86,.985,c.x))); o+=haze*al*.30*(1.-q.y);
        for(int i=0;i<3;i++){float d=float(i),sc=6.+d*8.;vec2 p=vec2(w.x+T*(.016-.004*d),w.y-T*(.022-.005*d))*sc;vec2 id=floor(p),f=fract(p)-.5;float k=h(id+d*31.);vec2 j=(vec2(h(id+3.1),h(id+7.7))-.5)*.7;float s=mix(.080,.028,d*.5)*(.5+k);float m=smoothstep(s,s*.2,length(f-j))*step(.82,k)*(.45+.55*sin(T*(.6+k)+k*40.));o+=mix(vec3(.45,.65,.9),vec3(1.2,.20,.12),smoothstep(-.2,.3,w.x))*max(0.,m)*(.14+.12*d);}
        o*=1.-S*.42*smoothstep(.50,.80,q.x); o*=D; vec2 vg=q-.5; o*=1.-dot(vg,vg)*.60; o=pow(max(o,0.),vec3(.5)); o+=(h(q*R+T)-.5)/170.; gl_FragColor=vec4(o*F,1.);}`, 1.5);
    const gl = this.gl; if (!gl) { onReady?.(); return; } gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); const L = [src.blue, src.red, src.shut, src.hall]; L.forEach((s, i) => { const im = new Image(); im.onload = () => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); const fm = i ? gl.RGB : gl.RGBA; gl.texImage2D(gl.TEXTURE_2D, 0, fm, fm, gl.UNSIGNED_BYTE, im); for (const [k, q] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]] as const) gl.texParameteri(gl.TEXTURE_2D, k, q); if (++this.ready === L.length) this.onReady?.(); }; im.src = s; gl.uniform1i(this.loc(['blue', 'red', 'shut', 'hall'][i]), i); });
  }
  protected frame(dt: number) {
    const gl = this.gl; if (!gl || this.ready < 4 || this.cv.clientWidth < 2) return; this.fade = Math.min(1, this.fade + dt * .9); this.x += (this.side - this.x) * Math.min(1, dt * 2.6);
    if ((this.lookT -= dt) < 0) { this.lookT = .9 + Math.random() * 2.8; this.goal = Math.random() < .6 ? [0, 0] : [(Math.random() - .3) * 1.6, (Math.random() - .5)]; } this.look = this.look.map((v, i) => v + (this.goal[i] - v) * Math.min(1, dt * 16)); if ((this.blinkT -= dt) < -.17) this.blinkT = 3.2 + Math.random() * 5; this.blink = this.blinkT < 0 ? Math.sin(-this.blinkT / .17 * Math.PI) : 0;
    if ((this.tenseT -= dt) < -2.2) this.tenseT = 3 + Math.random() * 4; const want = this.tenseT < 0 ? 1 : 0; this.tense += (want - this.tense) * Math.min(1, dt * (want ? 5 : 1.6));
    this.fit(); gl.uniform1f(this.loc('S'), this.x); gl.uniform1f(this.loc('B'), Math.min(1, this.blink * 1.5)); gl.uniform1f(this.loc('D'), this.dim); gl.uniform1f(this.loc('F'), this.fade * this.fade); gl.uniform1f(this.loc('A'), SIZE[0] / SIZE[1]); gl.uniform1f(this.loc('M'), this.tense); gl.uniform2f(this.loc('O'), 0, 0); gl.uniform2f(this.loc('G'), this.look[0], this.look[1]); gl.uniform4f(this.loc('E'), EYES[0], EYES[1], EYES[2], EYES[3]); gl.uniform4f(this.loc('X'), BOX[0], BOX[1], BOX[2], BOX[3]); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
