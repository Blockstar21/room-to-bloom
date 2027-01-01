// One surface shader for the whole house. Light comes from the bounced light in gi.js, the sun through the windows, and the lamps; the shine comes from a small picture of the room itself.
import { T, lin } from './geo.js'; import { FACE_GLSL } from './light.glsl.js';
const L = new T.TextureLoader(), tx = {}; export const pending = [];
// The light picture, for a headset with a small graphics chip: the same rooms and shapes, with plainer light on them. A word in every shader switches it.
export const Q = { lite: false }; T.ShaderChunk.lite = ''; T.ShaderMaterial.prototype.customProgramCacheKey = function () { return Q.lite ? 'lite' : '' };
export function setLite(v, root) { v = !!v; if (Q.lite === v) return false; Q.lite = v; T.ShaderChunk.lite = v ? '#define LITE 1' : ''; root && root.traverse(o => { const m = o.material; if (m) (Array.isArray(m) ? m : [m]).forEach(q => { q.needsUpdate = true }) }); return true }
 let aniso = 4; export const setAniso = n => { aniso = n };
export function tex(name, o = {}) { const f = name.includes('.') ? name : name + '.jpg'; if (tx[f]) return tx[f]; const t = new T.Texture(); t.wrapS = t.wrapT = o.clamp ? T.ClampToEdgeWrapping : T.RepeatWrapping; t.anisotropy = aniso; t.colorSpace = T.NoColorSpace; t.name = f; pending.push(new Promise(r => { const im = new Image(); im.onload = () => { t.image = Q.lite && im.width > 512 && !/marian|^art_|hand_/.test(f) ? half(im) : im; t.needsUpdate = true; r() }; im.onerror = () => { console.warn('missing picture', f); r() }; im.src = 'assets/' + f })); return tx[f] = t }
const half = im => { const c = document.createElement('canvas'), k = 512 / Math.max(im.width, im.height); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, c.width, c.height); return c };
export const G = { // shared by every surface
  uFill: { value: new T.Vector3() },
  gL: { value: null }, gV: { value: null }, uDim: { value: new T.Vector3(5, 2.6, 5) }, uTS: { value: 128 }, uG: { value: new T.Vector3() }, uLampP: { value: [] }, uLampC: { value: [] }, uNL: { value: 0 }, uSun: { value: new T.Vector3(0, 1, 0) }, uSunC: { value: new T.Vector3() }, tSun: { value: null }, uSunM: { value: new T.Matrix4() }, uSunB: { value: 1.6 }, tEnv: { value: null }, uEnvP: { value: new T.Vector3(0, 1.3, 0) }, uExp: { value: new T.Vector3(1, 1, 1) }, uOut: { value: 1 }, uTime: { value: 0 }, uFold: { value: null }, uLit: { value: 1 }, uSkyA: { value: new T.Vector3() }, uSkyB: { value: new T.Vector3() }, uGnd: { value: new T.Vector3() } };
const AIR = /* glsl */`
vec4 airF(float bl,vec3 g){float y0=floor(g.y),fy=g.y-y0;vec4 o=vec4(0.);for(int k=0;k<2;k++){float yy=min(y0+float(k),uG.y-1.);o+=AIRTEX(gV,vec2((yy*uG.x+clamp(g.x+.5,.5,uG.x-.5))/(uG.x*uG.y),(bl*uG.z+clamp(g.z+.5,.5,uG.z-.5))/(uG.z*8.)))*(k==0?1.-fy:fy);}return o;}
vec3 airG(vec3 p){vec3 g=clamp(p/uDim+vec3(.5,0.,.5),0.,1.)*uG-.5;return clamp(g,vec3(0.),uG-1.);}
vec3 airE(vec3 g,vec3 n){vec3 q=n*n;return airF(n.x>0.?0.:1.,g).rgb*q.x+airF(n.y>0.?2.:3.,g).rgb*q.y+airF(n.z>0.?4.:5.,g).rgb*q.z;}`;
const VERT = /* glsl */`
#include <common>
#include <lite>
#if defined(LITE)&&!defined(WALL)&&!defined(OWNVS)
#define VLIT
#endif
attribute float ao;
#ifdef VLIT
uniform sampler2D gV;uniform vec3 uDim,uG;uniform int uNL;varying vec3 vE;varying vec4 vV;
#define AIRTEX(t,u) textureLod(t,u,0.)
${AIR}
#endif
#ifdef TINT
attribute vec3 tint;varying vec3 vTint;
#endif
varying vec3 vW,vN;varying vec2 vU;varying float vA;
#ifdef SWAY
uniform float uTime;
#endif
void main(){vec3 p=position;
#ifdef SWAY
 {float k=smoothstep(.3,1.6,length(p));p.x+=sin(uTime*.8+p.y*3.)*.0035*k;p.z+=cos(uTime*.63+p.x*4.)*.003*k;}
#endif
 vec4 w=modelMatrix*vec4(p,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*(normal/vec3(dot(modelMatrix[0].xyz,modelMatrix[0].xyz),dot(modelMatrix[1].xyz,modelMatrix[1].xyz),dot(modelMatrix[2].xyz,modelMatrix[2].xyz))));vU=uv;vA=ao*.5+.5;
#ifdef VLIT
 {vec3 n=vN;
 #ifdef TWOSIDED
 if(dot(n,cameraPosition-vW)<0.)n=-n;
 #endif
 vec3 g=airG(vW+n*.10);vE=airE(g,n);vV=uNL>0?airF(6.,g):vec4(0.);}
#endif
#ifdef TINT
 vTint=tint;
#endif
 gl_Position=projectionMatrix*viewMatrix*w;}`;
export const OUT = /* glsl */`uniform vec3 uExp;uniform float uOut;
// the film: keeps paint colors true and rolls off only the brightest light (after the Khronos neutral curve)
vec3 film(vec3 c){float s=.8-.04,x=min(c.r,min(c.g,c.b)),o=x<.08?x-6.25*x*x:.04;c-=o;float p=max(c.r,max(c.g,c.b));if(p<s)return c;float d=1.-s,n=1.-d*d/(p+d-s);c*=n/p;float g=1.-1./(.15*(p-n)+1.);return mix(c,vec3(n),g);}
vec4 finish(vec3 c,float a){if(uOut<.5)return vec4(min(c,vec3(60.)),a);c=film(max(c,0.)*uExp);c=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(.41666))-.055,step(.0031308,c));return vec4(c,a);}
`;
export const LIB = FACE_GLSL + /* glsl */`
precision highp sampler2D;
#include <common>
#include <lite>
#if defined(LITE)&&!defined(WALL)&&!defined(OWNVS)
#define VLIT
#endif
${OUT}
varying vec3 vW,vN;varying vec2 vU;varying float vA;
#ifdef TINT
varying vec3 vTint;
#endif
uniform sampler2D gL,gV,tMap,uFold,tMask,tPic;uniform highp sampler2DShadow tSun;uniform samplerCube tEnv;
uniform float uTS,uTime,uSunB,uLit;uniform vec3 uG,uSun,uSunC,uEnvP,uSkyA,uSkyB,uGnd;uniform mat4 uSunM;uniform int uNL;uniform vec4 uLampP[8],uLampC[8];
uniform vec3 c0,c1,c2,c3,c4;uniform vec2 uRep;uniform vec4 uS;/* bump, roughness, shine, metal */uniform vec4 uQ;/* fuzz, see-through, folds, alpha */uniform vec4 uGlow;uniform float uHi;
#ifdef WALL
uniform float uFace;uniform vec4 uWipe;uniform vec3 w0,w1;
#endif
#define AIRTEX(t,u) texture2D(t,u)
${AIR}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
float sunlit(vec3 p,vec3 n){vec4 q=uSunM*vec4(p+n*.012,1.);if(q.x<0.||q.x>1.||q.y<0.||q.y>1.)return 1.;
#ifdef LITE
 vec2 k=uSunB*.42/vec2(textureSize(tSun,0));float z=q.z-.0009;return .25*(texture(tSun,vec3(q.xy+k*vec2(.5,1.),z))+texture(tSun,vec3(q.xy+k*vec2(-1.,.5),z))+texture(tSun,vec3(q.xy+k*vec2(-.5,-1.),z))+texture(tSun,vec3(q.xy+k*vec2(1.,-.5),z)));
#else
 float a=ign(gl_FragCoord.xy)*6.2832,s=0.;vec2 tx=uSunB/vec2(textureSize(tSun,0));for(int i=0;i<8;i++){float r=sqrt((float(i)+.5)/8.),t=float(i)*2.39996+a;s+=texture(tSun,vec3(q.xy+vec2(cos(t),sin(t))*r*tx,q.z-.0006));}return s*.125;
#endif
}
vec3 envAt(vec3 p,vec3 r,float ro){vec3 lo=vec3(-.5*uDim.x,0.,-.5*uDim.z),hi=vec3(.5*uDim.x,uDim.y,.5*uDim.z);r=mix(r,vec3(1e-5),lessThan(abs(r),vec3(1e-5)));vec3 t=(mix(lo,hi,step(0.,r))-p)/r;float m=max(min(t.x,min(t.y,t.z)),0.);vec3 q=p+r*m-uEnvP;return textureLod(tEnv,q,ro*6.2).rgb;}
vec2 envB(float ro,float nv){vec4 r=ro*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;return vec2(-1.04,1.04)*a+r.zw;}
mat3 tbn(vec3 N,vec3 p,vec2 u){vec3 a=dFdx(p),b=dFdy(p);vec2 s=dFdx(u),t=dFdy(u);vec3 x=cross(b,N),y=cross(N,a),Q=x*s.x+y*t.x,B=x*s.y+y*t.y;float m=inversesqrt(max(max(dot(Q,Q),dot(B,B)),1e-20));return mat3(Q*m,B*m,N);}
float spec(vec3 N,vec3 V,vec3 l,float ro){vec3 h=normalize(V+l);float a=ro*ro,a2=a*a,n=max(dot(N,h),0.),d=n*n*(a2-1.)+1.;return a2/(d*d)*.25/max(.08,max(dot(N,l),dot(N,V)));}`;
const FRAG = LIB + /* glsl */`
#ifdef VLIT
varying vec3 vE;varying vec4 vV;
#endif
void main(){vec3 V=normalize(cameraPosition-vW),N=normalize(vN);
#ifdef TWOSIDED
 if(!gl_FrontFacing)N=-N;
#endif
 vec2 u=vU*uRep;vec3 t=vec3(.5);
#ifdef MAP
 t=texture2D(tMap,u).rgb;
 #if defined(BREAKUP)&&!defined(LITE)
 {vec3 q=texture2D(tMap,u.yx*.37+.31).rgb;t.r=mix(t.r,clamp(t.r+q.r-.5,0.,1.),.5);}
 #endif
#endif
 vec2 b=(t.gb*2.-1.)*vec2(1.,-1.)*uS.x;float sh=t.r;
#ifdef FOLDS
 {vec3 f=texture2D(uFold,vU*vec2(1.7,1.55)).rgb;
 #ifdef LITE
 vec3 f2=vec3(.5);
 #else
 vec3 f2=texture2D(uFold,vU*vec2(3.9,3.1)+.37).rgb;
 #endif
 b+=((f.gb*2.-1.)*.75+(f2.gb*2.-1.)*.4)*vec2(1.,-1.)*uQ.z;sh+=((f.r-.5)*.9+(f2.r-.5)*.5)*uQ.z;}
#endif
 vec3 A=mix(c0,c1,sh);
#ifdef TINT
 A*=vTint*vTint;
#endif
#ifdef MASK
 {vec3 m=texture2D(tMask,vU*uRep*float(MASK)).rgb;
 #ifdef MASK3
 A=mix(A,c2*sh*2.,m.r);A=mix(A,c3*sh*2.,m.g);A=mix(A,c4*sh*2.,m.b);
 #else
 A=mix(A,c2*sh*2.,m.r);
 #endif
 }
#endif
#ifdef PAPER
 {vec3 m=texture2D(tMask,vU*uRep).rgb;A=mix(A*(.8+.4*m.r),c2,m.g*.8);A=mix(A,c3,m.b*.85);}
#endif
#ifdef GROUT
 {float g=smoothstep(.02,.16,t.r);A=mix(c3,A,g);}
#endif
#ifdef PIC
 A=texture2D(tPic,vU).rgb;A*=A;A*=c1;
#endif
#ifdef RUGPIC
 {vec3 m=texture2D(tPic,vU).rgb;A=mix(c1,c2,m.r);A=mix(A,c3,m.g);A=mix(A,c4,m.b);A*=.45+sh*1.1;}
#endif
#ifdef BOARDS
 {float x=fract((vW.x+3.)/.142),e=min(x,1.-x)*.142;float g=smoothstep(.0,.0045,e);b.x+=(x<.5?-1.:1.)*(1.-smoothstep(.001,.006,e))*.9;A*=.55+.45*g;}
#endif
#ifdef SIDE
 {vec2 q=vU;
 #if SIDE==1
 float f=fract(q.y/.165),e=min(f,1.-f)*.165;b.y+=(f<.5?-1.:1.)*(1.-smoothstep(.0008,.005,e))*.9;A*=.42+.58*smoothstep(0.,.003,e);
 #elif SIDE==2
 float f=fract(q.x/.052),e=min(f,1.-f)*.052;b.x+=(f<.5?-1.:1.)*(1.-smoothstep(.0008,.0045,e))*.85;A*=.55+.45*smoothstep(0.,.0028,e);
 #elif SIDE==3
 float f=(fract(q.x/.40)-.5)*.40,e=abs(f);b.x+=sign(f)*smoothstep(.019,.021,e)*(1.-smoothstep(.0235,.0255,e))*1.1;A*=1.-.30*step(.0245,e)*exp(-(e-.0245)/.010);
 #else
 float f=fract(q.y/.118);b.y+=-.10-.9*(1.-smoothstep(.0,.03,f));A*=1.-.55*smoothstep(.90,1.,f);
 #endif
 }
#endif
#ifdef WALL
 if(uWipe.w<9.){float d=distance(vW,uWipe.xyz)+sin(vW.x*9.+vW.y*7.)*.05+sin(vW.z*11.-vW.y*13.)*.04;float k=smoothstep(uWipe.w,uWipe.w-.16,d);A=mix(mix(w0,w1,sh),A,k);}
#endif
 float ro=uS.y,me=uS.w;
#if defined(MAP)||defined(FOLDS)||defined(BOARDS)||defined(SIDE)
 {float fade=smoothstep(9.,2.5,length(cameraPosition-vW));N=normalize(tbn(N,vW,vU)*vec3(-b*(.35+.65*fade)*-1.,1.));}
#endif
 float ao=vA,nv=clamp(dot(N,V),.02,1.);vec3 P=vW;

 vec3 E;
#ifndef VLIT
 vec3 g=airG(P+normalize(vN)*.10);
#endif
#ifdef WALL
 int fc=int(uFace+.5);vec2 fuv=fc<2?P.xz/uDim.xz+.5:fc<4?vec2(P.x/uDim.x+.5,P.y/uDim.y):vec2(P.z/uDim.z+.5,P.y/uDim.y);E=texture2D(gL,atlas(fc,fuv,uTS)).rgb;{vec3 gn=normalize(vN);E*=1.+dot(N-gn,vec3(.35,.5,.25))*.9;}ao=1.;
#elif defined(VLIT)
 E=vE*max(.3,1.+dot(N-normalize(vN),vec3(.35,.5,.25))*.9);
#else
 E=airE(g,N);
#endif
 float occ=mix(1.,ao,.92);vec3 mb=max(vec3(occ),((occ*2.0404*A-.3324*A)*occ-4.7951*A*occ+.6417*A*occ+2.7552*A*occ+.6903*occ)*0.+vec3(occ));vec3 D=E*mix(vec3(occ),vec3(1.),A*.35*(1.-occ));
 float fz=uQ.x,rim=pow(1.-nv,3.);vec3 S=vec3(0.),sunA=vec3(0.);
 if(uSunC.x>0.){float c=dot(N,uSun);
#ifdef THIN
 float w=mix(max(c,0.),.55*abs(c)+.25,.8);
#else
 float w=max(c,0.);w=mix(w,clamp((c+.25)/1.25,0.,1.),fz*.35);
#endif
 if(w>0.){float s=sunlit(P,normalize(vN)*(c<0.?-1.:1.));sunA=uSunC*s;D+=sunA*w;
 #ifndef WALL
 S+=sunA*max(c,0.)*spec(N,V,uSun,max(ro,.12))*uS.z*.32;
 #endif
 }}
#ifndef WALL
#ifdef LITE
 #ifdef VLIT
 vec4 v0=vV;
 #else
 vec4 v0=airF(6.,g);
 #endif
 for(int i=0;i<min(uNL,4);i++){vec3 d=uLampP[i].xyz-P;float l2=dot(d,d);d*=inversesqrt(l2);float c=dot(N,d),s=uLampP[i].w;
 #ifdef THIN
 float w=.5*abs(c)+.25;
 #else
 float w=mix(max(c,0.),clamp((c+.25)/1.25,0.,1.),.25+fz*.3);
 #endif
 D+=uLampC[i].rgb*lampShape(uLampC[i].w,-d)*v0[i]*mix(1.,ao,.7)*w/(l2+s*s*.8+.02);}
#else
 {vec4 v0=airF(6.,g),v1=uNL>4?airF(7.,g):vec4(0.);for(int i=0;i<uNL;i++){vec3 d=uLampP[i].xyz-P;float l2=dot(d,d);d*=inversesqrt(l2);float vis=i<4?v0[i]:v1[i-4],c=dot(N,d);float s=uLampP[i].w;vec3 Lc=uLampC[i].rgb*lampShape(uLampC[i].w,-d)*vis*mix(1.,ao,.7);
 #ifdef THIN
 float w=.5*abs(c)+.25;
 #else
 float w=mix(max(c,0.),clamp((c+.25)/1.25,0.,1.),.25+fz*.3);
 #endif
 D+=Lc*w/(l2+s*s*.8+.02);S+=Lc*max(c,0.)/(l2+s*s+.02)*min(spec(N,V,d,max(ro,.16)),6.)*uS.z*.10;}}
#endif
#endif
 vec3 f0=mix(vec3(.04*uS.z),A,me);vec2 eb=envB(ro,nv);vec3 R=reflect(-V,N);vec3 en=envAt(P,R,ro);float so=mix(1.,clamp(ao*ao*1.1,0.,1.),.85);
 #ifdef WALL
 so*=clamp(dot(E,vec3(.4))*2.2,.25,1.);
 #endif
 S+=en*(f0*eb.x+uS.z*eb.y)*so;
 vec3 C=D*A*(1.-me);
 C+=fz*rim*(E*.9+sunA*.25)*(A*.6+.12)*occ; // the soft edge of cloth
#ifdef THIN
 #ifdef VLIT
 C+=vE*A*uQ.y;
 #else
 {vec3 E2=airE(g,-N);C+=E2*A*uQ.y;}
 #endif
#endif
 C+=S+uGlow.rgb*uGlow.w;
#ifdef SHADE
 {float h=smoothstep(0.,1.,abs(vU.y-.5)*2.);C+=c2*uGlow.w*(1.-.30*h)*(sh*.9+.55)*(.70+.30*nv);}
#endif
#ifdef FLAME
 C=mix(vec3(1.,.42,.10),vec3(1.,.86,.55),smoothstep(0.,.6,nv))*uGlow.w*(1.+.18*sin(uTime*9.+vW.x*50.)+.1*sin(uTime*23.+vW.z*70.));
#endif
 C=mix(C,C*1.06+vec3(.035,.05,.05),uHi);
 float al=uQ.w;
#ifdef CANE
 al*=texture2D(tMask,vU*uRep).a;if(al<.45)discard;al=1.;
#endif
 gl_FragColor=finish(C,al);
 gl_FragColor.rgb+=uOut*(ign(gl_FragCoord.xy+3.)-.5)/255.;
}`;
const v3 = c => { const q = c && c.isColor ? c : lin(c || '#808080'); return new T.Vector3(q.r, q.g, q.b) };
// o: map, rep (metres one picture covers), base color or lo/hi pair, bump, rough, shine, metal, fuzz, thin, folds, ...
export function surface(o) { const d = {}; const U = { ...G }; const def = k => d[k] = ''; if (o.map) { def('MAP'); U.tMap = { value: tex(o.map) } } if (o.breakup) def('BREAKUP'); if (o.folds) def('FOLDS'); if (o.tint) def('TINT'); if (o.two || o.thin) def('TWOSIDED'); if (o.thin) def('THIN'); if (o.wall !== undefined) { def('WALL'); U.uFace = { value: o.wall }; U.uWipe = { value: new T.Vector4(0, 0, 0, 99) }; U.w0 = { value: v3('#000') }; U.w1 = { value: v3('#000') } } for (const k of ['boards', 'grout', 'shade', 'flame', 'cane', 'paper', 'sway']) if (o[k]) def(k.toUpperCase()); if (o.side) d.SIDE = o.side; if (o.mask) { d.MASK = o.maskRep || '1.'; U.tMask = { value: tex(o.mask) }; if (o.mask3) def('MASK3') } if (o.paper) U.tMask = { value: tex(o.paper) }; if (o.cane) U.tMask = { value: tex(o.cane) }; if (o.pic) { def('PIC'); U.tPic = { value: o.pic.isTexture ? o.pic : tex(o.pic, { clamp: true }) } } if (o.rug) { def('RUGPIC'); U.tPic = { value: tex(o.rug, { clamp: true }) } }
  U.uFold = G.uFold; for (const k of ['c0', 'c1', 'c2', 'c3', 'c4']) U[k] = { value: v3('#000') }; U.uRep = { value: new T.Vector2(1, 1) }; U.uS = { value: new T.Vector4(o.bump ?? 1, o.rough ?? .8, o.shine ?? 1, o.metal ?? 0) }; U.uQ = { value: new T.Vector4(o.fuzz ?? 0, o.thin ?? 0, o.folds ?? 0, o.alpha ?? 1) }; U.uGlow = { value: new T.Vector4(0, 0, 0, 0) }; U.uHi = { value: 0 };
  const m = new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: U, defines: d, side: o.two || o.thin ? T.DoubleSide : T.FrontSide, transparent: !!o.clear, depthWrite: !o.clear }); m.extensions = {}; m.o = o; recolor(m, o); return m }
export function recolor(m, o) { const U = m.uniforms; if (o.rep) { const r = Array.isArray(o.rep) ? o.rep : [o.rep, o.rep]; U.uRep.value.set(1 / r[0], 1 / r[1]) } if (o.lo) { U.c0.value.copy(v3(o.lo)); U.c1.value.copy(v3(o.hi)) } else if (o.hi) U.c1.value.copy(v3(o.hi)); else if (o.base) { const b = v3(o.base); U.c0.value.set(0, 0, 0); U.c1.value.copy(b).multiplyScalar(2) } ['c2', 'c3', 'c4'].forEach(k => { if (o[k]) U[k].value.copy(v3(o[k])) }) }
