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
export const EYES = [0.3597, 0.708, 0.4703, 0.6992], BOX = [0.29911, 0.65071, 0.23214, 0.12], SIZE = [1568, 1400];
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
        vec2 mid=(E.xy+E.zw)*.5; float dep=exp(-dot((c-mid+vec2(0.,.10))*vec2(A,1.),(c-mid+vec2(0.,.10))*vec2(A,1.))*9.);
        c.y+=.0034*sin(T*1.25)*(1.-smoothstep(.10,.55,c.y)); c.x+=(.0042*sin(T*.31)+G.x*.0014)*dep; c.y+=.0022*sin(T*.23)*dep;      // breath in the shoulders, a slow turn of the head
        // the brow comes down and the jaw sets, now and then
        vec2 bd=(c-mid-vec2(0.,.040))*vec2(A,1.)/vec2(.15,.032); c.y+=.0042*M*exp(-dot(bd,bd)); vec2 jd=(c-mid+vec2(.01,.25))*vec2(A,1.)/vec2(.16,.07); c.y-=.0026*M*exp(-dot(jd,jd));
        vec2 e1=(c-E.xy)*vec2(A,1.)/vec2(.030,.017),e2=(c-E.zw)*vec2(A,1.)/vec2(.030,.017); float ew=exp(-dot(e1,e1)*1.2)+exp(-dot(e2,e2)*1.2); vec2 g=c-G*vec2(.0030,.0016)*ew;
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
/** How each element moves in the air behind a fighter. */
const KIND: Record<string, number> = { fire: 0, ice: 1, shock: 2, bolt: 3, stone: 4, shadow: 5, metal: 6, wind: 7, gravity: 8, sand: 9, gold: 10 };
export interface Side { element: string; color: string }
/** Behind the two chosen fighters: a dark hall that takes the colour and the element of whoever stands on each side. */
export class AuraStage extends Stage {
  private cur = [[.1, .3, .5], [.5, .08, .1]]; private want = [[.1, .3, .5], [.5, .08, .1]]; private kind = [1, 0]; private next = [1, 0]; private k = [0, 0]; private on = [1, 1]; /** Seconds since both were chosen; -1 before that. */ clash = -1; private pop = [0, 0];
  constructor(cv: HTMLCanvasElement) {
    super(cv, `uniform vec2 R,K,P;uniform float T,X,E0,E1;uniform vec3 C0,C1;
      float el(float e,vec2 p,float t){ // p: metres from the fighter's middle, feet at y=-1
        float body=exp(-p.x*p.x*2.2)*smoothstep(1.35,.1,abs(p.y+.05)); float r=length(p*vec2(1.,.72)),a=atan(p.y,p.x);
        if(e<.5){vec2 q=vec2(p.x*2.6,p.y*1.5-t*1.5);float f=fb(q+vec2(fb(q*1.7+t*.3)*1.1,0.));return pow(f,2.2)*body*(1.5-p.y*.6)*2.7;}
        if(e<1.5){float f=fb(p*2.+vec2(t*.12,-t*.05));float st=pow(max(0.,1.-abs(fract(a*2.865+n(vec2(a*3.,1.))*.6)-.5)*9.),3.)*smoothstep(1.3,.4,r);return pow(f,1.8)*body*1.7+st*.30*(.7+.3*sin(t+a*5.));}
        if(e<2.5){float w=0.;for(int i=0;i<3;i++){float q=fract(t*.32+float(i)/3.);w+=smoothstep(.05,0.,abs(r-q*1.7))*(1.-q);}return w*.85+body*.5*fb(p*2.+t*.2);}
        if(e<3.5){float s=0.;for(int i=0;i<4;i++){float k=float(i),se=floor(t*(3.+k)+k*7.);float x=(h(vec2(se,k))-.5)*2.2;float d=abs(p.x-x*(.4+.6*(p.y+1.)*.5)-(fb(vec2(p.y*3.2+se*5.,k))-.5)*.8);s+=.010/(d+.004)*step(.35,h(vec2(se,k+9.)))*(1.-fract(t*(3.+k)+k*7.))*.55;}return s*smoothstep(1.4,.6,r)+body*.42*fb(p*2.4-t*.2);}
        if(e<4.5){float f=fb(p*1.8+vec2(0.,-t*.10));vec2 g=p*7.+vec2(0.,-t*.35);float pb=step(.86,h(floor(g)))*smoothstep(.34,.12,length(fract(g)-.5));return f*f*body*1.5+pb*body*.9;}
        if(e<5.5){float f=fb(vec2(p.x*2.1+sin(p.y*2.+t*.6)*.35,p.y*1.4-t*.45));return smoothstep(.42,.62,f)*body*1.15+pow(max(0.,1.-abs(f-.5)*14.),2.)*body*.7;}
        if(e<6.5){float s=0.;for(int i=0;i<3;i++){float k=float(i),q=t*(.7+k*.2)+k*2.1;vec2 c=vec2(cos(q)*1.05,sin(q)*.34+(k-1.)*.45);s+=.012/(length(p-c)+.01)+.004/(abs(length((p-vec2(0.,(k-1.)*.45))*vec2(.95,2.9))-1.)+.012);}return s*.62+body*.38;}
        if(e<7.5){float f=fb(vec2(p.x*1.1-t*1.4,p.y*4.6+sin(p.x*2.2+t)*.5));return pow(f,2.4)*smoothstep(1.7,.2,r)*2.8;}
        if(e<8.5){float w=sin(r*17.-t*2.2)*.5+.5;float ri=pow(w,7.)*smoothstep(1.55,.35,r);vec2 g=vec2(p.x*6.,p.y*5.-t*.4);float m=step(.88,h(floor(g)))*smoothstep(.3,.05,length(fract(g)-.5));return ri*.55+m*body+body*.35;}
        if(e<9.5){float f=fb(vec2(p.x*2.-t*1.9,p.y*2.7+fb(p*2.+t*.4)));return pow(f,1.8)*smoothstep(1.7,.1,r)*2.0;}
        float ry=pow(max(0.,sin(a*11.+t*.25)*.5+.5),6.)*smoothstep(1.7,.25,r);float se=floor(t*5.);float d=abs(p.x-(h(vec2(se,2.))-.5)*1.6-(fb(vec2(p.y*3.+se,3.))-.5)*.7);return ry*.5+body*.55+.008/(d+.006)*step(.55,h(vec2(se,5.)))*(1.-fract(t*5.));}
      void main(){vec2 q=v;float asp=R.x/R.y;float cx=.255;vec2 a=vec2((q.x-cx)*asp*1.62,(q.y-.60)*2.15),b=vec2((q.x-(1.-cx))*asp*1.62,(q.y-.60)*2.15);
        float mid=smoothstep(.40,.60,q.x+(q.y-.5)*.10); vec3 o=vec3(.007,.009,.014);
        float wall=fb(vec2(q.x*5.,q.y*9.)); float gl=exp(-dot(a,a)*.33),gr=exp(-dot(b,b)*.33); o+=C0*gl*(.018+.075*wall*wall)*K.x+C1*gr*(.018+.075*wall*wall)*K.y;
        // light coming down through the dust of a hall
        float s0=smoothstep(.55,.0,abs(a.x*.9-(1.-q.y)*.32))*q.y,s1=smoothstep(.55,.0,abs(b.x*.9+(1.-q.y)*.32))*q.y;o+=(C0*s0*K.x+C1*s1*K.y)*.030*(.4+1.*fb(vec2(q.x*3.,q.y*2.-T*.05)));
        float ea=el(E0,a*vec2(1.,1.)*(1.-P.x*.25),T)*K.x*(1.+P.x*2.2),eb=el(E1,b*(1.-P.y*.25),T+4.)*K.y*(1.+P.y*2.2); o+=C0*pow(ea,1.35)*.34+vec3(1.)*pow(ea,3.)*.03; o+=C1*pow(eb,1.35)*.34+vec3(1.)*pow(eb,3.)*.03;
        // wet floor
        if(q.y<.30){float f=(.30-q.y)/.30;float rp=fb(vec2(q.x*26.,1./(f+.08)*2.4));o=o*(.55+.5*rp)+(C0*gl*K.x+C1*gr*K.y)*.10*rp*(1.-f);}
        // the line between them
        float ln=abs(q.x-.5+(q.y-.5)*.06);o+=mix(vec3(.12,.45,.9),vec3(.9,.06,.12),smoothstep(-.004,.004,q.x-.5+(q.y-.5)*.06))*.0011/(ln+.0012)*(.25+.35*fb(vec2(q.y*5.-T*.8,T*.2)))*smoothstep(.22,.45,q.y);
        if(X>0.){float w=smoothstep(.0,.34,X);float band=.02/(abs(ln-w*.7)+.012);o+=mix(vec3(.3,.8,1.4),vec3(1.4,.2,.25),step(.5,q.x))*band*(1.-w)*1.8;o+=vec3(1.)*exp(-X*7.)*.9;o*=1.-smoothstep(.62,1.02,X);}
        vec2 vg=q-.5;o*=1.-dot(vg,vg)*1.25;o=o/(1.+o*.35);o=pow(max(o,0.),vec3(.4545));o+=(h(q*R+T)-.5)/170.;gl_FragColor=vec4(o,1.);}`, .75);
  }
  set(i: 0 | 1, s: Side | null) { if (!s) { this.on[i] = .0; return; } this.on[i] = 1; const c = parseInt(s.color.slice(1), 16), l = [c >> 16 & 255, c >> 8 & 255, c & 255].map(x => (x / 255) ** 2.2), m = Math.max(...l); this.want[i] = l.map(x => Math.pow(x / m, 1.25)); this.next[i] = KIND[s.element] ?? 1; }
  burst(i: 0 | 1) { this.pop[i] = 1; }
  protected frame(dt: number) {
    const gl = this.gl; if (!gl || this.cv.clientWidth < 2) return; for (const i of [0, 1]) { const change = this.kind[i] !== this.next[i]; this.k[i] += ((change ? 0 : this.on[i]) - this.k[i]) * Math.min(1, dt * (change ? 14 : 5)); if (change && this.k[i] < .12) { this.kind[i] = this.next[i]; this.cur[i] = [...this.want[i]]; } this.cur[i] = this.cur[i].map((v, j) => v + (this.want[i][j] - v) * Math.min(1, dt * 6)); this.pop[i] *= Math.exp(-dt * 3.2); } if (this.clash >= 0) this.clash += dt;
    this.fit(); gl.uniform1f(this.loc('E0'), this.kind[0]); gl.uniform1f(this.loc('E1'), this.kind[1]); gl.uniform3f(this.loc('C0'), this.cur[0][0], this.cur[0][1], this.cur[0][2]); gl.uniform3f(this.loc('C1'), this.cur[1][0], this.cur[1][1], this.cur[1][2]); gl.uniform2f(this.loc('K'), this.k[0], this.k[1]); gl.uniform2f(this.loc('P'), this.pop[0], this.pop[1]); gl.uniform1f(this.loc('X'), this.clash); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
