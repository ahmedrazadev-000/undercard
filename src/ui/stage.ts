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
/** The champion's face, painted once per light so the lights can move: cool from the left, crimson from the right. */
export class FaceStage extends Stage {
  private ready = 0; private x = 0; private look = [0, 0]; private goal = [0, 0]; private lookT = 1; private blinkT = 3; private blink = 0; /** 0 on the title (face to the left, name on the right), 1 on the menu (face to the right). */ side = 0; dim = 1; fade = 0;
  static BOX = [.36, .50, .32, .18];
  constructor(cv: HTMLCanvasElement, src: { blue: string; red: string; shut: string }, private onReady?: () => void) {
    super(cv, `uniform vec2 R;uniform float T,S,B,D,F,A;uniform vec2 G;uniform sampler2D blue,red,shut;
      const vec4 BX=vec4(.36,.50,.32,.18);
      vec3 lin(vec3 c){return c*c;}
      void main(){vec2 q=v;float asp=R.x/R.y;
        // the painting is 2240 x 1050; it always covers the window, with room at both sides to slide
        float z=max(asp/A,1.)*1.05; float push=1.+.018*sin(T*.11); vec2 c=vec2((q.x-.5)*asp/A/z/push+.5,(q.y-.5)/z/push+.518);
        c.x+=mix(.205,-.205,S)*min(1.,asp/1.6)+.004*sin(T*.17); c.y+=.004*sin(T*.13+1.);
        // breathing lifts the shoulders and jaw a little more than the brow; a slow turn moves the near parts further than the far ones
        float dep=1.-smoothstep(.0,.30,length((c-vec2(.497,.47))*vec2(1.35,1.))); c.y+=.0028*sin(T*1.25)*(1.-smoothstep(.2,.75,c.y)); c.x+=(.0050*sin(T*.31)+G.x*.0016)*dep; c.y+=.0024*sin(T*.23)*dep;
        // the eyes move on their own
        vec2 e1=(c-vec2(.430,.602))*vec2(A,1.)/vec2(.050,.030),e2=(c-vec2(.603,.606))*vec2(A,1.)/vec2(.050,.030);float ew=exp(-dot(e1,e1)*1.3)+exp(-dot(e2,e2)*1.3); vec2 g=c-G*vec2(.0042,.0026)*ew*1.6;
        vec3 b=lin(texture2D(blue,g).rgb),r=lin(texture2D(red,g).rgb); vec2 bq=(c-BX.xy)/BX.zw; if(B>.001&&bq.x>0.&&bq.x<1.&&bq.y>0.&&bq.y<1.){vec2 ed=smoothstep(0.,.12,bq)*smoothstep(0.,.12,1.-bq);float line=smoothstep(B*1.3-.15,B*1.3-.30,1.-bq.y)*0.+B,k=ed.x*ed.y*line;b=mix(b,lin(texture2D(shut,vec2(bq.x,.5+bq.y*.5)).rgb),k);r=mix(r,lin(texture2D(shut,vec2(bq.x,bq.y*.5)).rgb),k);}
        float fl=.92+.08*sin(T*.7)+.05*sin(T*1.9+2.),fr=.90+.12*sin(T*.53+1.3)+.10*pow(max(0.,sin(T*.41)),12.);
        vec3 o=b*vec3(1.02,1.06,1.10)*fl*1.15+r*fr*1.25;
        // light hanging in the air: cold haze on the left of the head, red on the right
        vec2 w=vec2((c.x-.5)*A,c.y-.5); float sm=fb(vec2(w.x*2.2-T*.035,w.y*2.6+T*.05)),sm2=fb(vec2(w.x*1.7+T*.03,w.y*2.1+T*.06+9.)); float off=1.-smoothstep(.0,.55,length(b)+length(r)*1.2);
        o+=off*vec3(.010,.050,.12)*pow(sm,2.1)*1.9*smoothstep(.95,-.05,abs(w.x+.62))*1.2; o+=off*vec3(.15,.005,.016)*pow(sm2,2.1)*1.9*smoothstep(1.05,-.05,abs(w.x-.72));
        // dust: three depths, the near ones larger and out of focus
        for(int i=0;i<3;i++){float d=float(i),sc=7.+d*9.;vec2 p=vec2(w.x+T*(.016-.004*d),w.y-T*(.022-.005*d))*sc;vec2 id=floor(p),f=fract(p)-.5;float k=h(id+d*31.);vec2 j=(vec2(h(id+3.1),h(id+7.7))-.5)*.7;float s=mix(.085,.03,d*.5)*(.5+k);float m=smoothstep(s,s*.2,length(f-j))*step(.80,k)*(.45+.55*sin(T*(.6+k)+k*40.));vec3 col=mix(vec3(.35,.75,1.1),vec3(1.2,.16,.14),smoothstep(-.15,.35,w.x));o+=col*max(0.,m)*(.16+.14*d);}
        o*=D; vec2 vg=q-.5; o*=1.-dot(vg,vg)*.75; o=o/(1.+o*.18); o=pow(max(o,0.),vec3(.5)); o+=(h(q*R+T)-.5)/200.; gl_FragColor=vec4(o*F,1.);}`, 1.5);
    const gl = this.gl; if (!gl) { onReady?.(); return; } [src.blue, src.red, src.shut].forEach((s, i) => { const im = new Image(); im.onload = () => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im); for (const [k, q] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]] as const) gl.texParameteri(gl.TEXTURE_2D, k, q); if (++this.ready === 3) this.onReady?.(); }; im.src = s; gl.uniform1i(this.loc(['blue', 'red', 'shut'][i]), i); });
  }
  protected frame(dt: number) {
    const gl = this.gl; if (!gl || this.ready < 3 || this.cv.clientWidth < 2) return; this.fade = Math.min(1, this.fade + dt * .9); this.x += (this.side - this.x) * Math.min(1, dt * 2.6);
    if ((this.lookT -= dt) < 0) { this.lookT = .7 + Math.random() * 2.6; this.goal = Math.random() < .55 ? [0, 0] : [(Math.random() - .5) * 2, (Math.random() - .5)]; } this.look = this.look.map((v, i) => v + (this.goal[i] - v) * Math.min(1, dt * 16)); if ((this.blinkT -= dt) < -.17) this.blinkT = 2.6 + Math.random() * 4.5; this.blink = this.blinkT < 0 ? Math.sin(-this.blinkT / .17 * Math.PI) : 0;
    this.fit(); gl.uniform1f(this.loc('S'), this.x); gl.uniform1f(this.loc('B'), Math.min(1, this.blink * 1.5)); gl.uniform1f(this.loc('D'), this.dim); gl.uniform1f(this.loc('F'), this.fade * this.fade); gl.uniform1f(this.loc('A'), 2240 / 1050); gl.uniform2f(this.loc('G'), this.look[0], this.look[1]); gl.drawArrays(gl.TRIANGLES, 0, 3);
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
