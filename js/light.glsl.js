// Shared shader pieces: the six faces of the room, the sky, the shape of a lamp's light.
export const FACE_GLSL = /* glsl */`
uniform vec3 uDim;
// 0 floor, 1 ceiling, 2 far wall (-z), 3 near wall (+z), 4 right wall (+x), 5 left wall (-x). uv runs 0..1 along (x,z), (x,z), (x,y), (x,y), (z,y), (z,y)
vec3 facePos(int f,vec2 u){vec2 a=u-.5;if(f==0)return vec3(a.x*uDim.x,0.,a.y*uDim.z);if(f==1)return vec3(a.x*uDim.x,uDim.y,a.y*uDim.z);if(f==2)return vec3(a.x*uDim.x,u.y*uDim.y,-.5*uDim.z);if(f==3)return vec3(a.x*uDim.x,u.y*uDim.y,.5*uDim.z);if(f==4)return vec3(.5*uDim.x,u.y*uDim.y,a.x*uDim.z);return vec3(-.5*uDim.x,u.y*uDim.y,a.x*uDim.z);}
vec3 faceN(int f){return f==0?vec3(0.,1.,0.):f==1?vec3(0.,-1.,0.):f==2?vec3(0.,0.,1.):f==3?vec3(0.,0.,-1.):f==4?vec3(-1.,0.,0.):vec3(1.,0.,0.);}
vec2 faceSize(int f){return f<2?uDim.xz:f<4?uDim.xy:uDim.zy;}
vec2 atlas(int f,vec2 uv,float ts){vec2 c=vec2(float(f%3),float(f/3)),q=clamp(uv,.5/ts,1.-.5/ts);return (c+q)/vec2(3.,2.);}
float wall(vec3 o,vec3 d,out int f,out vec2 uv){vec3 r=mix(d,vec3(1e-6),lessThan(abs(d),vec3(1e-6)));vec3 lo=vec3(-.5*uDim.x,0.,-.5*uDim.z),hi=vec3(.5*uDim.x,uDim.y,.5*uDim.z);vec3 t=(mix(lo,hi,step(0.,r))-o)/r;float m=min(t.x,min(t.y,t.z));vec3 p=o+d*m;if(m==t.y){f=r.y<0.?0:1;uv=p.xz/uDim.xz+.5;}else if(m==t.z){f=r.z<0.?2:3;uv=vec2(p.x/uDim.x+.5,p.y/uDim.y);}else{f=r.x>0.?4:5;uv=vec2(p.z/uDim.z+.5,p.y/uDim.y);}return m;}
// how a lamp gives its light: 0 fabric shade (up, down, and a glow sideways), 1 a reading lamp (down), 2 candles, 3 an open woven pendant
float lampShape(float k,vec3 d){float y=d.y;if(k<.5)return .42+1.05*smoothstep(.55,.92,abs(y));if(k<1.5)return .10+2.2*smoothstep(.15,.75,-y);if(k<2.5)return 1.;return .55+1.1*smoothstep(.2,.8,-y);}
`;
export const SKY_GLSL = /* glsl */`
uniform vec3 uSun,uSkyA,uSkyB,uGnd;
vec3 skyL(vec3 d){float g=smoothstep(-.06,.02,d.y);float s=max(dot(d,uSun),0.);return mix(uGnd,mix(uSkyB,uSkyA,smoothstep(0.,.55,d.y))*(1.+.5*pow(s,6.)),g);}
`;
