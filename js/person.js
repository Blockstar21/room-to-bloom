// Marian. Skin with light under it, real eyes that look at you, brushed hair, and a face that moves.
import { T } from './geo.js'; import { LIB, G, Q, surface, tex } from './mats.js';
let D = null; const cache = {};
export async function loadPerson() { const j = await (await fetch('assets/marian.json?v=220')).json(); const s = atob(j.data), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); D = { ...j, B: u.buffer } }
function geo(k) { if (cache[k]) return cache[k]; const q = D.parts[k], B = D.B, n = q.n, g = new T.BufferGeometry(), P = new Uint16Array(B, q.p, n * 3), U = new Uint16Array(B, q.u, n * 2), f = new Float32Array(n * 3), uv = new Float32Array(n * 2); for (let i = 0; i < n; i++) { for (let a = 0; a < 3; a++) f[i * 3 + a] = q.lo[a] + P[i * 3 + a] / 65535 * q.d[a]; for (let a = 0; a < 2; a++) uv[i * 2 + a] = q.ul[a] + U[i * 2 + a] / 65535 * q.ud[a] } g.setAttribute('position', new T.BufferAttribute(f, 3)); g.setAttribute('uv', new T.BufferAttribute(uv, 2)); const nb = new T.InterleavedBuffer(new Int8Array(B, q.a, n * 4), 4); g.setAttribute('normal', new T.InterleavedBufferAttribute(nb, 3, 0, true)); g.setAttribute('ao', new T.InterleavedBufferAttribute(nb, 1, 3, true)); const add = (nm, at) => g.setAttribute(nm, new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new Int8Array(B, at, n * 4), 4), 4, 0, true)); for (const e in q.x) add('x_' + e, q.x[e]); const sc = {}; for (const m in q.morph || {}) { add('m_' + m, q.morph[m][0]); sc[m] = q.morph[m][1] } g.userData.sc = sc; g.setIndex(new T.BufferAttribute(q.w === 2 ? new Uint16Array(B, q.i, q.m) : new Uint32Array(B, q.i, q.m), 1)); g.computeBoundingSphere(); return cache[k] = g }
const VS = /* glsl */`
attribute float ao;varying vec3 vW,vN;varying vec2 vU;varying float vA;uniform vec4 uF;/* blink smile open brow */uniform float uThink,uBreath;uniform vec4 uNeck;uniform mat3 uHead;uniform vec3 uSway;uniform float uGest;
#ifdef BODY
attribute vec4 m_g;uniform float sg;
#endif
#ifdef HAIR
uniform mat4 uPM;
#endif
#ifdef FACE
attribute vec4 x_w,x_ns,x_no,m_blink,m_smile,m_open,m_brow,m_think;uniform float s0,s1,s2,s3,s4;varying float vH;
#endif
#ifdef HAIR
attribute vec4 x_t;varying vec4 vT;
#endif
#ifdef TEETH
attribute vec4 m_open;uniform float s2;
#endif
#ifdef LASH
attribute vec4 m_blink;uniform float s0;
#endif
void main(){vec3 p=position,n=normal;float w=1.;
#ifdef HAIR
 p=(uPM*vec4(p,1.)).xyz;n=mat3(uPM)*n;
#endif
#ifdef FACE
 p+=m_blink.xyz*(s0*uF.x)+m_smile.xyz*(s1*uF.y)+m_open.xyz*(s2*uF.z)+m_brow.xyz*(s3*uF.w)+m_think.xyz*(s4*uThink);n+=x_ns.xyz*uF.y+x_no.xyz*uF.z;w=clamp(x_w.x,0.,1.);vH=x_w.y;
#endif
#ifdef TEETH
 p+=m_open.xyz*(s2*uF.z);
#endif
#ifdef LASH
 p+=m_blink.xyz*(s0*uF.x);
#endif
#ifdef BODY
 w=0.;p+=m_g.xyz*(sg*uGest);p+=normal*(uBreath*.0032*smoothstep(.95,1.15,p.y)*smoothstep(1.42,1.25,p.y));p.y+=uBreath*.0016*smoothstep(1.0,1.3,p.y);
#endif
 vec3 q=uHead*(p-uNeck.xyz)+uNeck.xyz;q.y+=uBreath*.0016;p=mix(p,q,w);n=mix(n,uHead*n,w);{float h=clamp(p.y/.95,0.,1.);h=h*h*(3.-2.*h);p+=uSway*vec3(h,0.,mix(h,clamp(p.y/1.4,0.,1.),.5));}
#ifdef HAIR
 vT=vec4(mat3(modelMatrix)*(uHead*(mat3(uPM)*x_t.xyz)),x_t.w);
#endif
 vec4 W=modelMatrix*vec4(p,1.);vW=W.xyz;vN=normalize(mat3(modelMatrix)*n);vU=uv;vA=ao*.5+.5;
#ifdef BODY
 vA=mix(vA,max(vA,.86),clamp(uGest*1.2,0.,1.)*clamp(length(m_g.xyz)*sg/.03,0.,1.)); // hands that part are no longer in each other's shade
#endif
 gl_Position=projectionMatrix*viewMatrix*W;}`;
const LIGHT = /* glsl */`uniform vec3 uFill;
// red light travels further under skin than green or blue, so shade turns warm at its edge
vec3 under(float c,float k){vec3 w=vec3(.42,.20,.13)*k;return clamp((vec3(c)+w)/(1.+w),0.,1.)*mix(vec3(1.),smoothstep(vec3(-.1),vec3(.4),vec3(c)+w),.5);}
void gatherSkin(vec3 N,vec3 V,float ro,float ao,float k,out vec3 D,out vec3 S){vec3 g=airG(vW+normalize(vN)*.10);D=airE(g,N)*mix(vec3(ao),vec3(1.),vec3(.22,.11,.08)*(1.-ao)*k);S=vec3(0.);
#ifndef PALM
D+=uFill*(.35+.65*clamp(dot(N,V),0.,1.))*mix(ao,1.,.3);
#else
D+=uFill*.18*ao;
#endif
if(uSunC.x>0.){float c=dot(N,uSun),s=sunlit(vW,normalize(vN)*(c<0.?-.4:1.));D+=uSunC*s*under(c,k);S+=uSunC*s*max(c,0.)*(spec(N,V,uSun,ro)*.7+spec(N,V,uSun,ro*1.6)*.3)*.18;}vec4 v0=airF(6.,g),v1=uNL>4?airF(7.,g):vec4(0.);for(int i=0;i<uNL;i++){vec3 d=uLampP[i].xyz-vW;float l2=dot(d,d);d*=inversesqrt(l2);float vis=i<4?v0[i]:v1[i-4],s=uLampP[i].w;vec3 L=uLampC[i].rgb*lampShape(uLampC[i].w,-d)*vis*mix(1.,ao,.7)/(l2+s*s*.8+.02);float c=dot(N,d);D+=L*under(c,k);S+=L*max(c,0.)*min(spec(N,V,d,ro),5.)*.10;}}`;
const SKIN = LIB + LIGHT + /* glsl */`uniform sampler2D tS,tN;uniform vec3 uHairC;varying float vH;void main(){vec3 V=normalize(cameraPosition-vW),n0=normalize(vN);if(!gl_FrontFacing)n0=-n0;vec3 A=texture2D(tS,vU).rgb;A*=A*(.92+.08*A);vec3 q=texture2D(tN,vU).rgb;vec2 b=(q.gb*2.-1.)*uHi;vec3 N=normalize(tbn(n0,vW,vU)*vec3(-b.x,-b.y,1.));float ro=q.r,ao=vA;A=mix(A,uHairC*.55,smoothstep(.15,.75,vH));vec3 D,S;gatherSkin(N,V,ro,ao,1.-.8*vH,D,S);float nv=clamp(dot(N,V),.02,1.);vec3 C=D*A+S*(1.-vH);vec2 eb=envB(ro,nv);C+=envAt(vW,reflect(-V,N),ro+.1)*(.028*eb.x+eb.y*.8)*ao*ao*(1.-vH);float inn=smoothstep(.20,.02,ao);C*=mix(vec3(1.),vec3(.55,.30,.26),inn);gl_FragColor=finish(C,1.);}`;
const HAND = LIB + LIGHT + /* glsl */`uniform vec3 uSkin;uniform sampler2D tS,tN;
#ifdef PALM
varying float vP;
#endif
void main(){vec3 V=normalize(cameraPosition-vW),n0=normalize(vN);if(!gl_FrontFacing)n0=-n0;vec3 t=texture2D(tS,vU).rgb,q=texture2D(tN,vU).rgb;vec2 b=(q.gb*2.-1.)*.9;vec3 N=normalize(tbn(n0,vW,vU)*vec3(-b.x,-b.y,1.));vec3 sk=uSkin;
#ifdef PALM
 sk=mix(sk,max(sk,mix(sk*2.2,vec3(.50,.30,.21),.35)),vP*.62);
#endif
 vec3 A=sk*(.35+1.3*t.r);float rd=t.g-.25;A*=mix(vec3(1.),vec3(1.06,.74,.68),clamp(rd*1.25,-.25,1.));A=mix(A,A*.72+vec3(.20,.10,.085)*clamp(uSkin.g*2.2+.1,0.,1.),t.b*.75);float ao=vA;vec3 D,S;gatherSkin(N,V,q.r,ao,1.-t.b*.5,D,S);vec2 eb=envB(q.r,clamp(dot(N,V),.02,1.));vec3 C=D*A+S*(1.+t.b*.6)+envAt(vW,reflect(-V,N),q.r)*(.028*eb.x+eb.y*.7)*ao*ao;gl_FragColor=finish(C,1.);}`;
const HAIRF = LIB + /* glsl */`uniform vec3 uFill,uHairC,uHairD;varying vec4 vT;float shaft(vec3 T,vec3 V,vec3 L,float s,float p){vec3 H=normalize(L+V);float d=dot(T,H)+s;return smoothstep(-1.,0.,d)*pow(max(1.-d*d,0.),p*.5);}
void main(){float x=abs(fract(vU.x)*2.-1.),t=vU.y;float st=fract(sin(floor(fract(vU.x)*7.)*31.7+floor(vU.x/1.7)*7.3)*917.);if(x>1.-t*t*t*.55*st-.02)discard;vec3 V=normalize(cameraPosition-vW),N=normalize(vN),Tn=normalize(vT.xyz);if(dot(N,V)<0.)N=normalize(N-2.*dot(N,V)*V);float v=vT.w*.5+.5;vec3 A=mix(uHairD,uHairC,clamp(v+(st-.5)*.35,0.,1.));A*=mix(.70,1.,smoothstep(0.,.25,t));float ao=mix(vA,1.,.35);vec3 g=airG(vW+N*.10),D=airE(g,N)*ao*A+uFill*A*ao*(.4+.6*clamp(dot(N,V),0.,1.)),S=vec3(0.);vec3 g1=vec3(0.);if(uSunC.x>0.){float c=dot(N,uSun),s=sunlit(vW,N);float w=clamp((c+.35)/1.35,0.,1.);D+=uSunC*s*w*A*.75;S+=uSunC*s*w*(shaft(Tn,V,uSun,.06+(st-.5)*.1,90.)*.10+shaft(Tn,V,uSun,-.10+(st-.5)*.1,24.)*.16*A);}vec4 v0=airF(6.,g);for(int i=0;i<min(uNL,4);i++){vec3 d=uLampP[i].xyz-vW;float l2=dot(d,d);d*=inversesqrt(l2);vec3 L=uLampC[i].rgb*lampShape(uLampC[i].w,-d)*v0[i]/(l2+.05);float w=clamp((dot(N,d)+.35)/1.35,0.,1.);D+=L*w*A*ao;S+=L*w*(shaft(Tn,V,d,.06+(st-.5)*.1,80.)*.08+shaft(Tn,V,d,-.10,22.)*.14*A);}vec3 up=normalize(V+vec3(0.,1.2,0.));S+=airE(g,vec3(0.,1.,0.))*shaft(Tn,V,up,.02+(st-.5)*.16,34.)*.16*(A+.10)*ao;gl_FragColor=finish(D+S*ao,1.);}`;
const EYE = LIB + LIGHT + /* glsl */`varying vec3 vO;uniform vec3 uIris;float h1(float x){return fract(sin(x*127.1)*4375.5);}void main(){vec3 V=normalize(cameraPosition-vW),N=normalize(vN),o=normalize(vO);float r=length(o.xy)/.52,a=atan(o.y,o.x);float up=smoothstep(.18,.75,o.y+.12);vec3 w=vec3(.74,.70,.665);w=mix(w,vec3(.70,.45,.40),smoothstep(.45,1.,length(o.xy))*.45);float f=.5+.5*sin(a*46.+sin(a*13.)*2.);float g=.5+.5*sin(a*90.+3.*sin(a*7.));vec3 ir=uIris*(.55+.55*f*smoothstep(.25,.9,r)+.25*g)+vec3(.20,.13,.05)*smoothstep(.62,.34,r);ir*=mix(1.,.30,smoothstep(.80,1.,r));float pu=smoothstep(.40,.34,r);ir=mix(ir,vec3(.006),pu);vec3 A=mix(w,ir,smoothstep(1.03,.95,r));vec3 D,S;gatherSkin(N,V,.2,1.,.5,D,S);float sh=mix(1.,.34,up);vec3 C=D*A*sh*.92;vec3 R=reflect(-V,normalize(N+vec3(0.,.04,0.)));float fr=.03+.5*pow(1.-max(dot(N,V),0.),5.);C+=envAt(vW,R,.04)*fr*1.5*sh;C+=S*2.*sh;if(uSunC.x>0.)C+=vec3(.5)*pow(max(dot(R,normalize(vec3(-.5,.45,.75))),0.),420.);gl_FragColor=finish(C,1.);}`;
const TEETH = LIB + `uniform vec3 uFill;void main(){vec3 N=normalize(vN);float a=floor(vU.x),t=fract(vU.x),h=a<.5?1.-vU.y:vU.y,k=abs(fract(t*17.)-.5);vec3 A=vec3(.90,.84,.74)*mix(.72,1.,smoothstep(.5,.40,k));A=mix(vec3(.62,.27,.25),A,smoothstep(.12,.34,h));if(a>1.5)A=vec3(.45,.17,.16);float deep=mix(.30,1.,smoothstep(.95,.35,abs(t-.5)*2.))*(a>1.5?.35:1.);vec3 g=airG(vW+vec3(0.,0.,.06));gl_FragColor=finish((airE(g,N)*.5+airE(g,vec3(0.,0.,1.))*.5+uFill*.8)*A*deep,1.);}`;
const LASHF = LIB + `void main(){float t=vU.y,lo=step(1.5,vU.x),x=vU.x*mix(30.,22.,lo)+t*mix(.9,-.6,lo)+.35*sin(vU.x*61.),w=max(fwidth(x),.02),k=abs(fract(x)-.5),h=.17*pow(max(1.-t,0.),.7)+.015;float a=w>.6?h*2.:smoothstep(h+w*.5,h-w*.5,k);a*=mix(smoothstep(.95,.55,t),smoothstep(.50,.10,t)*.26,lo);a=max(a,(1.-lo)*smoothstep(.13,.02,t)*.8);if(a<.01)discard;gl_FragColor=finish(airE(airG(vW),vec3(0.,1.,0.))*vec3(.13,.10,.085),a);}`;
const lnc = h => { const c = new T.Color(h); return { value: new T.Vector3(c.r, c.g, c.b) } };
export const HANDT = () => ({ tS: { value: tex('hand_skin', { clamp: 0 }) }, tN: { value: tex('hand_skin_n') } }), HANDF = HAND;
export class Person {
  constructor() { const low = Q.lite; this.group = new T.Group(); this.group.visible = false; this.poses = {}; this.F = { value: new T.Vector4(0, .42, 0, .1) }; this.think = { value: 0 }; this.breath = { value: 0 }; this.sway = { value: new T.Vector3() }; this.gest = { value: 0 }; this.low = !!low; this.goal = { smile: .42, open: 0, brow: .1, think: 0 }; this.time = 0; this.blinkAt = 2; this.talk = 0; this.look = new T.Vector3(0, 1.5, 3); this.yaw = 0; this.pitch = 0; const base = { ...G, uF: this.F, uThink: this.think, uBreath: this.breath, uSway: this.sway, uGest: this.gest, uHi: { value: .42 }, uHairC: lnc('#ddd6cb'), uHairD: lnc('#a59b8f'), uSkin: lnc('#d9b093'), uIris: lnc('#5f7d86'), tMap: { value: tex('leather') } };
    for (const nm of ['stand', 'joy']) { const info = D.info[nm], g = new T.Group(); g.visible = false; const neck = { value: new T.Vector4(...info.neck, 0) }, head = { value: new T.Matrix3() }; const mk = (slot, fs, def, o = {}, extra = {}) => { const gg = geo(slot === 'hair' ? (low ? 'hairlo' : 'hair') : nm + '/' + slot), s = gg.userData.sc; const m = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, defines: def, uniforms: { ...base, uNeck: neck, uHead: head, s0: { value: s.blink || 0 }, s1: { value: s.smile || 0 }, s2: { value: s.open || 0 }, s3: { value: s.brow || 0 }, s4: { value: s.think || 0 }, sg: { value: s.g || 0 }, ...extra }, ...o }); const me = new T.Mesh(gg, m); me.frustumCulled = false; g.add(me); return me };
      mk('head', SKIN, { FACE: 1 }, { side: T.DoubleSide }, { tS: { value: tex('marian_skin', { clamp: 0 }) }, tN: { value: tex('marian_skin_n') } }); mk('hand', HAND, { BODY: 1 }, { side: T.DoubleSide }, HANDT()); { const h = info.hm; (this.hair ||= []).push(mk('hair', HAIRF, { HAIR: 1 }, { side: T.DoubleSide }, { uPM: { value: new T.Matrix4().set(...h[0], ...h[1], ...h[2], 0, 0, 0, 1) } })) } mk('teeth', TEETH, { TEETH: 1 }, { side: T.DoubleSide }); mk('lash', LASHF, { LASH: 1 }, { side: T.DoubleSide, transparent: true, depthWrite: false });
      const cloth = (slot, o) => { const m = surface(o); m.vertexShader = VS; m.defines.OWNVS = m.defines.BODY = 1; Object.assign(m.uniforms, { uNeck: neck, uHead: head, uF: this.F, uThink: this.think, uBreath: this.breath, uSway: this.sway, uGest: this.gest, sg: { value: geo(nm + '/' + slot).userData.sc.g || 0 } }); const me = new T.Mesh(geo(nm + '/' + slot), m); me.frustumCulled = false; g.add(me) }; cloth('shirt', { map: 'linen', rep: .16, base: '#8fa9b4', bump: .7, rough: .95, shine: .3, fuzz: .5, two: 1 }); cloth('pants', { map: 'canvas', rep: .12, base: '#ddd3c0', bump: .6, rough: .95, shine: .3, fuzz: .4, two: 1 }); cloth('shoe', { map: 'leather', rep: .22, base: '#7d5438', bump: .6, rough: .5, shine: .9, two: 1 }); const sp = surface({ map: 'velvet', rep: .05, lo: '#3a1d0e', hi: '#a8632c', bump: 0, rough: .22, shine: 1 }); sp.vertexShader = VS; sp.defines.OWNVS = 1; Object.assign(sp.uniforms, { uNeck: neck, uHead: head, uF: this.F, uThink: this.think, uBreath: this.breath, uSway: this.sway, uGest: this.gest }); const spm = new T.Mesh(geo(nm + '/specs'), sp); spm.frustumCulled = false; g.add(spm);
      const lens = mk('lens', LIB + 'void main(){vec3 V=normalize(cameraPosition-vW),N=normalize(vN);if(dot(N,V)<0.)N=-N;float f=pow(1.-max(dot(N,V),0.),4.);gl_FragColor=finish(envAt(vW,reflect(-V,N),.05)*(.035+.5*f),0.);}', {}, { side: T.DoubleSide, transparent: true, depthWrite: false, blending: T.AdditiveBlending }); lens.renderOrder = 5; const eyes = info.eyes.map(e => { const m = new T.ShaderMaterial({ vertexShader: 'varying vec3 vW,vN,vO;varying vec2 vU;varying float vA;void main(){vO=position;vec4 w=modelMatrix*vec4(position*(1.+.055*smoothstep(.80,.97,position.z)),1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*position);vU=uv;vA=1.;gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: EYE, uniforms: base }); const o = new T.Mesh(new T.SphereGeometry(1, 28, 20), m); o.position.set(e[0], e[1], e[2]); o.scale.setScalar(e[3] * .985); o.frustumCulled = false; g.add(o); return { o, home: new T.Vector3(e[0], e[1], e[2]) } });
      this.poses[nm] = { g, info, head, neck: new T.Vector3(...info.neck), fwd: new T.Vector3(...info.fwd), eyes }; this.group.add(g) } this.pose('stand') }
  pose(n) { this.now = n; this.hair && this.hair.forEach(h => { h.geometry = geo(Q.lite ? 'hairlo' : 'hair') }); for (const k in this.poses) this.poses[k].g.visible = k === n } show(v, x, z, r) { this.group.visible = v; if (v) { this.group.position.set(x, 0, z); this.group.rotation.y = r; this.group.updateMatrixWorld(true) } }
  mood(m) { Object.assign(this.goal, { smile: .42, brow: .1, think: 0 }, { warm: { smile: .74, brow: .15 }, glad: { smile: .88, brow: .3 }, joy: { smile: 1, brow: .55 }, think: { smile: .34, think: .55, brow: .25 }, calm: { smile: .55, brow: .1 } }[m] || {}) }
  say(sec) { this.talk = sec }
  update(dt, eye) { if (!this.group.visible) return; this.time += dt; const t = this.time, F = this.F.value, k = 1 - Math.exp(-dt * 5); this.breath.value = Math.sin(t * 1.5) * .5 + .5; if (t > this.blinkAt) { const u = (t - this.blinkAt) / .17; F.x = u < 1 ? Math.sin(u * Math.PI) : 0; if (u >= 1) this.blinkAt = t + 1.8 + Math.random() * 3.6 } if (this.talk > 0) { this.talk -= dt; const v = Math.max(0, Math.sin(t * 13.3) * .5 + Math.sin(t * 8.1 + 1) * .45 + Math.sin(t * 21.7) * .2); F.z += (Math.min(.62, v * .7) - F.z) * (1 - Math.exp(-dt * 22)) } else F.z += (0 - F.z) * k; F.y += (this.goal.smile - F.y) * k; F.w += (this.goal.brow + (this.talk > 0 ? .18 * Math.max(0, Math.sin(t * 2.1)) : 0) - F.w) * k; this.think.value += (this.goal.think - this.think.value) * k;
    { const s = this.sway.value, tk = this.talk > 0 ? 1 : 0; this.tk = (this.tk || 0) + (tk - (this.tk || 0)) * (1 - Math.exp(-dt * 2)); s.set(Math.sin(t * .43) * .011 + Math.sin(t * .17 + 1) * .008, 0, Math.sin(t * .31 + 2) * .007); const w = Math.max(0, Math.sin(t * 1.9)) * .55 + Math.max(0, Math.sin(t * 1.13 + 1.2)) * .5; this.gest.value += (this.tk * w * (this.now === 'joy' ? .75 : 1) + .06 * (1 + Math.sin(t * .7)) - this.gest.value) * (1 - Math.exp(-dt * 3.2)) }
    const P = this.poses[this.now]; if (eye) { const q = this.group.worldToLocal(eye.clone()).sub(P.neck); q.y -= .13; const yaw = Math.atan2(q.x, q.z), pit = Math.atan2(q.y, Math.hypot(q.x, q.z)), b = Math.atan2(P.fwd.x, P.fwd.z), bp = Math.asin(P.fwd.y); const dy = Math.max(-.75, Math.min(.75, yaw - b)), dp = Math.max(-.3, Math.min(.3, pit - bp)); this.yaw += (dy * .72 + Math.sin(t * .47) * .03 - this.yaw) * (1 - Math.exp(-dt * 2.4)); this.pitch += (dp * .6 + Math.sin(t * .61) * .018 + (this.talk > 0 ? Math.sin(t * 3.1) * .035 + Math.max(0, Math.sin(t * 1.3)) * .03 : 0) - this.pitch) * (1 - Math.exp(-dt * 2.4)) } const m = new T.Matrix4().makeRotationFromEuler(new T.Euler(-this.pitch, this.yaw, Math.sin(t * .39) * .015, 'YXZ')); P.head.value.setFromMatrix4(m); for (const e of P.eyes) { const p = e.home.clone().sub(P.neck).applyMatrix4(m).add(P.neck); p.y += this.breath.value * .0016; p.x += this.sway.value.x; p.z += this.sway.value.z; e.o.position.copy(p); if (eye) { const l = this.group.worldToLocal(eye.clone()); e.o.lookAt(this.group.localToWorld(l)) } } this.group.updateMatrixWorld(true) }
}
