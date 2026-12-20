/* O topo do site: um mundo que obedece. Céu, mar e as letras em pé na água, num shader só; o que você pede muda ele.
   Leve de propósito: a página abre com uma foto da cena (mar.webp) e o mundo só entra depois, compilado sem travar nada.
   Ele se mede na hora e escolhe o tamanho que a placa aguenta; se ela não aguentar, fica a foto com o título por cima. */
const MUNDO=(()=>{
const FS=`precision highp float;uniform vec2 R;uniform float T,subA,subB,noite,chuva,gelo,mus,bat,raio,spike,rew,onda,flash,dia;uniform vec3 cor;uniform sampler2D tA,tB,tG,tN;uniform vec2 rat,aspA,aspB,bas;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return texture2D(tN,(i+f+.5)/256.).r;}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s+a*.5;}
vec3 SOL(){return normalize(vec3(-.055,mix(.085,.19,dia),1.));}
vec3 ceu(vec3 d){float y=max(d.y,0.);vec3 s=SOL();float m=max(dot(d,s),0.);
 vec3 hz=mix(vec3(1.,.60,.36),vec3(.98,.80,.62),dia),mt=mix(vec3(.62,.36,.46),vec3(.42,.62,.84),dia),zn=mix(vec3(.10,.15,.36),vec3(.09,.28,.60),dia);
 vec3 c=mix(hz,mt,smoothstep(0.,.20,y));c=mix(c,zn,smoothstep(.12,.62,y));
 vec2 gx=d.xy/max(d.z,.12);vec3 nc=mix(vec3(.012,.012,.036),vec3(.0015,.0015,.008),smoothstep(0.,.5,y));if(noite>.01){vec3 ga=texture2D(tG,vec2(gx.x*.5+.5,gx.y)).rgb;nc+=ga*ga*1.45*smoothstep(-.01,.10,y)*(1.-.85*chuva);}c=mix(c,nc,noite);
 c+=pow((1.-noite)*(1.-chuva)*(1.-.8*mus)*(1.-spike),4.)*(vec3(1.,.55,.25)*pow(m,9.)*.55+vec3(1.,.82,.58)*pow(m,220.)*1.2+vec3(1.,.93,.8)*smoothstep(.99945,.9996,m)*5.);
 c=mix(c,mix(vec3(.20,.24,.30),vec3(.09,.11,.15),smoothstep(0.,.4,y))*(1.-.6*noite),chuva*.92);c=mix(c,vec3(.80,.88,.95)*mix(1.,.6,smoothstep(0.,.6,y))*(1.-.82*noite),gelo*.72);
 vec3 mc=cor*(.16+.95*exp(-y*4.2))*(.75+.45*bat);c=mix(c,mc,mus*.88);vec3 sp=vec3(.85,.03,.02)*(.10+.9*exp(-y*4.))*(.45+.75*bat);c=mix(c,sp,spike*.92);return c+raio*.12*vec3(.7,.8,1.);}
vec3 estrelas(vec3 d){vec3 c=vec3(0);float y=max(d.y,0.);vec2 gx=d.xy/max(d.z,.12);
 if(noite>.01){float e=noite*(1.-chuva);vec2 g=gx*46.;vec2 i=floor(g);float q=h(i);vec2 o=fract(g)-.5-.6*(vec2(h(i+7.),h(i+9.))-.5);float r=length(o),pq=.55+.45*sin(T*(1.5+3.*h(i+3.))+q*60.);c+=e*step(.972,q)*pq*(smoothstep(.055,.0,r)+.30*smoothstep(.22,.0,r)*smoothstep(.012,.0,min(abs(o.x),abs(o.y))))*mix(vec3(.65,.80,1.),vec3(1.,.82,.62),h(i+5.))*smoothstep(.02,.2,y)*1.5;
  float ci=floor(T/6.5),cf=fract(T/6.5)*9.;if(cf<1.){vec2 a=vec2(h(vec2(ci,1.))*1.1-.65,.40+.14*h(vec2(ci,2.))),v=normalize(vec2(.9,-.34-.2*h(vec2(ci,3.)))),w=gx-a-v*cf*.55;float l=dot(w,-v);c+=e*smoothstep(.0035,.0,abs(dot(w,vec2(-v.y,v.x))))*smoothstep(.0,.004,l)*smoothstep(.20,.0,l)*sin(cf*3.14)*vec3(.85,.93,1.)*1.6;}}return c*(1.-gelo*.72);}
vec3 nuvens(vec3 c,vec3 d){float y=max(d.y,0.),m=max(dot(d,SOL()),0.);if(mus+spike>1.2)return c;
 if(y>.004){vec2 u=d.xz/(y+.10)*.62+vec2(T*.012,0.);float f=fbm(u+.6*ns(u*1.7+T*.01));float k=smoothstep(mix(.50,.22,chuva),mix(.80,.75,chuva),f)*smoothstep(.0,.12,y)*(1.-.75*noite*(1.-chuva));vec3 cn=mix(mix(vec3(1.,.72,.55),vec3(1.,.97,.93),dia)*(.72+.5*pow(m,4.)),vec3(.035,.035,.07),noite);cn=mix(cn,vec3(.12,.14,.18)*(1.-.5*noite),chuva);cn=mix(cn,vec3(.92,.95,1.)*(1.-.85*noite),gelo*.6);c=mix(c,cn,k*.82);c+=raio*k*vec3(.75,.82,1.)*1.6;}return c;}
const float ZL=9.;const float ALT=2.45;
float txt(vec2 p,float qual){float sb=qual<.5?subA:subB;vec2 as=qual<.5?aspA:aspB;float base=qual<.5?bas.x:bas.y;p.y-=(sb-1.)*as.y*1.14-as.y*base;vec2 u=vec2(p.x/as.x+.5,p.y/as.y);if(u.x<.003||u.x>.997||u.y<.01||u.y>.99)return 0.;return qual<.5?texture2D(tA,u).a:texture2D(tB,u).a;}
float let(vec2 p){if(p.y+0.<0.)return 0.;return max(txt(p,0.),txt(p,1.));}
vec4 letras(vec3 ro,vec3 rd,vec3 amb){if(rd.z<=.001)return vec4(0);vec3 c=vec3(0);float a=0.,y0=ro.y+rd.y*(ZL-ro.z)/rd.z;if(y0<-.3||y0>ALT*2.2)return vec4(0);for(int i=0;i<6;i++){float z=ZL+float(i)*.0352,t=(z-ro.z)/rd.z;if(t<0.)continue;vec3 p=ro+rd*t;float k=let(p.xy);if(k>.01){float f=float(i)/5.;
   vec3 b=i==0?vec3(.010,.011,.015):vec3(.028,.030,.040)*(1.-.4*f);b+=amb*(i==0?.020:.085)*(1.-f*.4);b+=(i==0?.0:.22)*vec3(1.,.66,.38)*(1.-noite)*(1.-chuva)*smoothstep(0.,2.,p.y)*(1.-gelo);
   float lz=max(noite,max(mus,spike));vec3 em=mix(mix(vec3(.90,.94,1.),cor*1.5+.45,mus),vec3(1.,.20,.14),spike);b=mix(b,em*(i==0?1.05:.20)*(1.+.25*bat*max(mus,spike)),lz*.96);b=mix(b,vec3(.82,.91,.98)*(i==0?.95:.7),gelo*smoothstep(.35,.8,.75*ns(p.xy*2.3)+.25*ns(p.xy*7.)+.32*p.y/ALT)*(1.-lz));
   c+=(1.-a)*k*b;a+=(1.-a)*k;if(a>.98)break;}}return vec4(c,a);}
vec4 espelho(vec3 ro,vec3 rd,vec3 amb){if(rd.z<=.001)return vec4(0);vec3 p=ro+rd*(ZL-ro.z)/rd.z;float k=p.y>ALT*2.2?0.:let(p.xy);if(k<.01)return vec4(0);float lz=max(noite,max(mus,spike));vec3 b=vec3(.010,.011,.015)+amb*.02;
 b=mix(b,mix(mix(vec3(.90,.94,1.),cor*1.5+.45,mus),vec3(1.,.20,.14),spike)*1.05*(1.+.25*bat*max(mus,spike)),lz*.96);b=mix(b,vec3(.78,.86,.93),gelo*.7*(1.-lz));return vec4(b*k,k);}
vec3 barras(vec3 ro,vec3 rd){if(mus<.01||rd.z<.01)return vec3(0);float z=ZL+2.6,t=(z-ro.z)/rd.z;if(t<0.)return vec3(0);vec3 p=ro+rd*t;if(p.y<0.)return vec3(0);float w=.42,i=floor(p.x/w),f=abs(fract(p.x/w)-.5);float e=abs(i)*.05;float q=.35+.65*h(vec2(i,floor(T*3.4)));float q2=.35+.65*h(vec2(i,floor(T*3.4)+1.));float al=mix(q,q2,smoothstep(0.,1.,fract(T*3.4)))*(1.+1.1*bat)*(1.6+1.5*exp(-e*e*3.));float m=smoothstep(.36,.30,f)*smoothstep(al,al-.05,p.y);return cor*m*(.30+.9*p.y/al)*mus;}
vec3 ondas(vec2 p,float ds){float w=1.,s=0.,v=0.,a=0.,fr=.62,ti=T*1.15;vec2 g=vec2(0);for(int i=0;i<10;i++){vec2 d=vec2(sin(a),cos(a));float x=dot(d,p)*fr+ti,e=exp(sin(x)-1.),k=e*cos(x)*w;p-=d*k*.34;s+=e*w;g+=d*k*fr/(1.+ds*fr*fr*.012);v+=w;w*=.80;fr*=1.19;ti*=1.07;a+=1232.399;}return vec3(s,g)/v;}
float aneis(vec2 p){float s=0.;for(int k=0;k<2;k++){vec2 q=p*(1.6+float(k)*.9)+float(k)*5.3,i=floor(q);float t=T*1.5+h(i)*9.,c=floor(t);vec2 o=vec2(h(i+c),h(i+c+3.7))*.5+.25;float d=length(fract(q)-o),r=fract(t)*.42;s+=smoothstep(.05,0.,abs(d-r))*(1.-fract(t));}return s;}
float trinca(vec2 p){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=vec2(h(i+g),h(i+g+17.))-f+g;float d=dot(o,o);if(d<a){b=a;a=d;}else if(d<b)b=d;}return sqrt(b)-sqrt(a);}
vec3 cena(vec2 u){vec3 ro=vec3(rat.x*.35,mix(.62,.70,dia)+rat.y*.10,0.);vec3 rd=normalize(vec3(u.x,u.y-.015,1.25));rd.xz+=vec2(-rat.x*.030,0.);rd=normalize(rd);
 vec3 amb=ceu(vec3(0.,.78,-.62));vec4 l=letras(ro,rd,amb);vec3 c;if(l.a>.98)return l.rgb;if(rd.y>=-.0005){c=nuvens(ceu(rd)+estrelas(rd),rd);c+=barras(ro,rd);return mix(c,l.rgb/max(l.a,.001),l.a);}
 float t=ro.y/-rd.y;vec3 P=ro+rd*t;float dist=length(P.xz);float am=onda*(1.-gelo*.97)*(1.+chuva*.55);vec2 q=P.xz;
 vec3 on=ondas(q,dist);float w0=on.x;vec2 g=on.yz*am*.36/(1.+dist*.075);
 float lt=length(P.xz-vec2(0.,ZL));g+=mus*.16*bat*sin(lt*4.-T*9.)*exp(-lt*.16)*normalize(P.xz-vec2(0.,ZL)+.001);
 float an=chuva*aneis(P.xz)*exp(-dist*.16);g+=an*.30*vec2(h(floor(P.xz*9.))-.5,.5);
 float tr=0.;if(gelo>.01){float v=trinca(P.xz*.75+fbm(P.xz*.8)*.7);tr=smoothstep(.055,.0,v)+.45*smoothstep(.03,.0,trinca(P.xz*2.1+3.));g+=gelo*.030*(vec2(ns(P.xz*5.),ns(P.xz*5.+9.))-.5);}
 vec3 N=normalize(vec3(-g.x,1.,-g.y));vec3 r=reflect(rd,N);r.y=abs(r.y)+.002;float fr=.02+.98*pow(1.-max(dot(N,-rd),0.),5.);fr=mix(fr,1.,.10);
 vec3 rc=nuvens(ceu(r),r);rc+=barras(P,r);vec4 rl=P.z<ZL?espelho(P,r,amb):vec4(0);rc=mix(rc,rl.rgb/max(rl.a,.001),rl.a);
 vec3 ag=mix(vec3(.012,.060,.085),vec3(.015,.10,.135),dia)*(1.-.75*noite);ag=mix(ag,vec3(.02,.035,.045),chuva);ag=mix(ag,cor*.05,mus);ag=mix(ag,vec3(.05,.003,.002),spike);ag+=.10*max(w0-.45,0.)*ag*8.;
 c=mix(ag,rc,fr);vec3 ge=mix(vec3(.36,.56,.68),vec3(.80,.89,.95),smoothstep(.42,.72,fbm(P.xz*.55+2.)))*(1.-.86*noite);c=mix(c,mix(ge,rc,.34+.3*fr),gelo*.86);c+=gelo*tr*vec3(.75,.88,.95)*.34*exp(-dist*.05)*(1.-.8*noite);c+=an*.10*vec3(.7,.8,.9)*(1.-.6*noite);
 vec3 hz=ceu(normalize(vec3(rd.x,.004,rd.z)));c=mix(c,hz,smoothstep(16.,90.,dist)*.75);return mix(c,l.rgb/max(l.a,.001),l.a);}
void main(){vec2 u=(gl_FragCoord.xy-.5*R)/R.y;u.y+=.02;float ar=R.x/R.y;u*=max(1.,1.55/ar)*1.02;vec2 s=gl_FragCoord.xy/R;
 if(rew>.01){float f=floor(s.y*90.);u.x+=rew*.035*(h(vec2(f,floor(T*31.)))-.5);}
 vec3 c=cena(u);if(rew>.01){c*=vec3(1.+.25*rew,1.,1.+.10*rew);c*=1.-.22*rew*step(.5,fract(s.y*R.y/4.));c+=rew*.06;}
 if(chuva>.01){for(int k=0;k<3;k++){float z=1.+float(k)*.8;vec2 q=u*vec2(34.,2.1)*z;q.x+=q.y*.55;q.y+=T*(7.+float(k)*2.);vec2 i=floor(q);float a=h(i+float(k)*31.);float d=smoothstep(.10,.0,abs(fract(q.x)-.5-.3*(a-.5)))*smoothstep(0.,.5,fract(q.y))*smoothstep(1.,.6,fract(q.y));c+=chuva*step(.72,a)*d*vec3(.55,.66,.78)*.30/z;}}
 if(gelo>.01){for(int k=0;k<4;k++){float z=5.+float(k)*4.;vec2 q=u*z+vec2(sin(T*.4+float(k))*.6,T*(.9+.25*float(k)));vec2 i=floor(q);vec2 o=vec2(h(i+float(k)),h(i+3.+float(k)))*.6+.2;c+=gelo*step(.55,h(i+8.))*smoothstep(.09,.02,length(fract(q)-o))*(.75-.12*float(k));}
  vec2 b=abs(s-.5)*2.;float bd=max(b.x,b.y);float fz=fbm(s*vec2(ar,1.)*5.)*.8+.35*fbm(s*vec2(ar,1.)*22.);float gg=smoothstep(.98,1.32,bd*.86+fz*.56*gelo);c=mix(c,vec3(.86,.94,1.)*(.75+.35*fbm(s*60.)),gg*gelo*.9);}
 c+=flash*vec3(1.);c=mix(c,vec3(.0034,.0034,.0040),smoothstep(.47,.04,s.y)*.88);c=mix(c,vec3(.0034,.0034,.0040),smoothstep(.05,.0,s.y));c*=1.-.16*dot(s-.5,s-.5);
 c=c/(1.+.22*c);c=pow(max(c,0.),vec3(.4545));c=mix(c,c*c*(3.-2.*c),.22);c+=(h(gl_FragCoord.xy+T)-.5)/200.;gl_FragColor=vec4(c,1.);}`;
const topo=document.getElementById('topo'),cv=document.getElementById('mundo'),$=s=>document.querySelector(s),calmo=matchMedia('(prefers-reduced-motion:reduce)').matches;
/* o mundo: cada valor anda sozinho até o alvo */
const E={noite:0,chuva:0,gelo:0,mus:0,spike:0,onda:1,dia:.35,rew:0,subA:0,subB:0},A={...E};let cor=[.2,.5,1],raio=0,flash=0,T=40,vel=1,rat=[0,0],ra=[0,0];
Object.assign(A,{noite:1});  // abre sempre na galáxia; "bom dia" traz o sol
const CASA={noite:A.noite,dia:A.dia};Object.assign(E,CASA);
let g,prog,U={},texs=[],FR=1,TETO=1.0e6,ativo=true;
const espera=ms=>new Promise(r=>setTimeout(r,ms));
/* compila sem travar: entrega pro navegador e só pergunta quando ele disser que acabou */
async function monta(fs){const px=g.getExtension('KHR_parallel_shader_compile'),p=g.createProgram(),xs=[];for(const[t,s]of[[g.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'],[g.FRAGMENT_SHADER,fs]]){const x=g.createShader(t);g.shaderSource(x,s);g.compileShader(x);g.attachShader(p,x);xs.push(x)}g.bindAttribLocation(p,0,'a');g.linkProgram(p);
 if(px)for(let i=0;i<300&&!g.getProgramParameter(p,px.COMPLETION_STATUS_KHR);i++)await espera(40);if(!g.getProgramParameter(p,g.LINK_STATUS))throw g.getShaderInfoLog(xs[1])||g.getProgramInfoLog(p);return p}
function textura(i,rep){const t=g.createTexture();g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,t);for(const k of[g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,rep);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);return t}
async function liga(){g=cv.getContext('webgl',{antialias:false,alpha:false,failIfMajorPerformanceCaveat:true});if(!g)throw'sem placa de vídeo pro WebGL';
 const d=g.getExtension('WEBGL_debug_renderer_info');if(d&&/swiftshader|llvmpipe|basic render|software/i.test(g.getParameter(d.UNMASKED_RENDERER_WEBGL)))throw'placa simulada';
 const im=new Image;im.src=innerWidth<900?'galaxia-p.webp':'galaxia.webp';const[pr]=await Promise.all([monta(FS),im.decode()]);prog=pr;g.useProgram(prog);const b=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
 textura(2,g.MIRRORED_REPEAT);g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,true);g.texImage2D(g.TEXTURE_2D,0,g.RGB,g.RGB,g.UNSIGNED_BYTE,im);
 textura(3,g.REPEAT);const n=new Uint8Array(65536);let q=7;for(let i=0;i<65536;i++){q=(q*1103515245+12345)%2147483648;n[i]=q>>>16&255}g.texImage2D(g.TEXTURE_2D,0,g.LUMINANCE,256,256,0,g.LUMINANCE,g.UNSIGNED_BYTE,n);
 texs=[0,1].map(i=>({t:textura(i,g.CLAMP_TO_EDGE),q:1}));for(const i of[0,1]){g.activeTexture(g.TEXTURE0+i);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,1,1,0,g.RGBA,g.UNSIGNED_BYTE,null)}}
/* quantos pixels essa placa desenha em 7 ms? (mede 3 quadros pequenos uma vez só) */
function teste(){cv.width=640;cv.height=360;g.viewport(0,0,640,360);const px=new Uint8Array(4);let m=1e9;for(let i=0;i<4;i++){const t=performance.now();desenha();g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,px);if(i)m=Math.min(m,performance.now()-t)}return m}
const un=n=>U[n]??(U[n]=g.getUniformLocation(prog,n));
const FT={n:'Outfit,"Segoe UI Variable Display","Segoe UI",system-ui,sans-serif',p:300,t:.76,e:24};  // fina, maiúscula e espaçada
function letreiro(i,texto){texto=texto.toUpperCase();const c=document.createElement('canvas'),x=c.getContext('2d'),H=300,ls=texto.split('\n'),LH=H*.76,ft=`${FT.p} ${H*FT.t}px ${FT.n}`,arr=y=>{y.font=ft;if('letterSpacing' in y)y.letterSpacing=FT.e+'px'};arr(x);const w=Math.ceil(Math.max(...ls.map(l=>x.measureText(l).width))+40);c.width=Math.min(2048,w);c.height=H+LH*(ls.length-1);arr(x);x.fillStyle='#fff';x.textAlign='center';x.textBaseline='alphabetic';ls.forEach((l,k)=>x.fillText(l,(c.width+FT.e)/2,H*.80+k*LH,c.width-10));
 const t=texs[i];g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,t.t);g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,true);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,c);t.q=c.width/c.height;t.b=H*.222/c.height;t.n=ls.length}
let lado=0,tam=0;const TITULO='O seu PC\nobedece';
let naAgua=TITULO;
function ergue(p){naAgua=p;if(!g){topo.querySelector('h1').textContent=p.replace('\n',' ');return}if(!texs[1])return;const n=1-lado;letreiro(n,p);E[n?'subB':'subA']=0;A[n?'subB':'subA']=1;A[lado?'subB':'subA']=-.12;lado=n}
function mede(){const r=topo.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,1.5),m=Math.min(1,Math.sqrt(TETO/(r.width*r.height*d*d)))*FR;cv.width=Math.max(2,r.width*d*m|0);cv.height=Math.max(2,r.height*d*m|0);if(g)g.viewport(0,0,cv.width,cv.height)}
let ant=0,lento=0,bt=0,mexe=0;
function quadro(t){requestAnimationFrame(quadro);if(!ativo||document.hidden||!g){ant=t;return}if(t-ant<(t<mexe&&TETO>=1.0e6?14:31))return;const dt=Math.min(.25,(t-ant)/1000||.016);const real=(t-ant)/1000;ant=t;if(real>.045&&real<.5)lento++;else lento=Math.max(0,lento-.5);if(lento>14){lento=0;if(FR>.5){FR*=.78;mede()}else return foto('placa lenta')}
 T+=dt*vel;const k={noite:1.6,chuva:1.8,gelo:1.1,mus:3,spike:4,onda:2.4,dia:1.4,rew:12,subA:3.4,subB:3.4};for(const n in A)E[n]+=(A[n]-E[n])*(1-Math.exp(-dt*k[n]));flash*=Math.exp(-dt*6);raio*=Math.exp(-dt*7);if(A.chuva>.5&&E.chuva>.6&&Math.random()<dt*.22&&!calmo)raio=1;
 const bpm=A.spike>.5?.5:.545;bt=(bt+dt/bpm)%1;const bat=Math.exp(-bt*4.2);ra[0]+=(rat[0]-ra[0])*dt*2.5;ra[1]+=(rat[1]-ra[1])*dt*2.5;
 E.bat=bat;desenha()}
function desenha(){const bat=E.bat||0;g.uniform2f(un('R'),cv.width,cv.height);g.uniform1f(un('T'),T);for(const n of['noite','chuva','gelo','mus','spike','onda','dia','rew'])g.uniform1f(un(n),E[n]);g.uniform1f(un('subA'),E.subA);g.uniform1f(un('subB'),E.subB);g.uniform1f(un('bat'),bat);g.uniform1f(un('raio'),raio);g.uniform1f(un('flash'),flash);g.uniform3fv(un('cor'),cor);g.uniform2f(un('rat'),ra[0],ra[1]);g.uniform1i(un('tA'),0);g.uniform1i(un('tB'),1);g.uniform1i(un('tG'),2);g.uniform1i(un('tN'),3);
 const ar=cv.width/cv.height,larg=Math.max(ar,1.55)*1.02/1.25*9*.86;for(const[i,n]of[[0,'aspA'],[1,'aspB']]){const q=texs[i].q,al=Math.min(texs[i].n>1?4.4:4.0,larg/q);g.uniform2f(un(n),al*q,al)}g.uniform2f(un('bas'),texs[0].b||.222,texs[1].b||.222);g.drawArrays(g.TRIANGLES,0,3)}
/* sem placa pra isso: fica a foto do mar, com o título (e as respostas) em texto por cima */
function foto(por){g=null;topo.classList.add('semgl');console.info('intro em foto:',por)}
(async()=>{if(document.readyState!=='complete')await new Promise(r=>addEventListener('load',r,{once:true}));await espera(60);
 const eco=navigator.connection?.saveData||(navigator.hardwareConcurrency||8)<=2;if(eco&&!/[?&]mundo/.test(location.search))throw'aparelho econômico';
 await Promise.all([liga(),Promise.race([document.fonts.load('300 80px Outfit','O seu PC ã'),espera(1800)]).catch(()=>{})]);
 const ms=teste();TETO=Math.min(1.0e6,230400*7/Math.max(ms,.2));if(TETO<1.6e5)throw'placa lenta: '+ms.toFixed(1)+' ms';
 mede();if(!A.subA&&!A.subB){letreiro(0,naAgua);A.subA=1}ant=performance.now();addEventListener('resize',mede);new IntersectionObserver(e=>ativo=e[0].intersectionRatio>.12,{threshold:[0,.12,.2]}).observe(topo);cv.addEventListener('webglcontextlost',()=>foto('a placa reiniciou'));
 if(!calmo)topo.addEventListener('pointermove',e=>{mexe=performance.now()+1500;const r=topo.getBoundingClientRect();rat=[(e.clientX-r.left)/r.width*2-1,(e.clientY-r.top)/r.height*-2+1]},{passive:true});
 requestAnimationFrame(quadro);topo.classList.add('viva')})().catch(foto);
const normal=()=>{Object.assign(A,{chuva:0,gelo:0,mus:0,spike:0,onda:1,rew:0});vel=1};let tic,volta;
return{tem:()=>!!(g&&prog),calmo,
 /* e: {p: palavra que sobe do mar, mundo: {...}, fica, cor, flash, clipe, spike} */
 vai(e={}){clearInterval(tic);clearTimeout(volta);normal();mexe=performance.now()+9000;if(e.mundo)Object.assign(A,e.mundo);if(e.fica)Object.assign(CASA,e.mundo);if(e.cor){cor=e.cor;A.mus=1}if(e.flash&&!calmo)flash=e.flash;if(e.p)ergue(e.p);else if(!e.spike&&naAgua!==TITULO)ergue(TITULO);
  if(e.clipe&&!calmo){flash=.45;A.rew=1;vel=-7;volta=setTimeout(()=>{vel=1;A.rew=0},1250)}
  if(e.spike){A.spike=1;ergue('45,0');const t0=performance.now();tic=setInterval(()=>{if(!g)topo.querySelector('h1').textContent=Math.max(0,45-(performance.now()-t0)/1000*5).toFixed(1).replace('.',',');else if(texs[1])letreiro(lado,Math.max(0,45-(performance.now()-t0)/1000*5).toFixed(1).replace('.',','))},90)}},
 casa(){clearInterval(tic);clearTimeout(volta);normal();Object.assign(A,CASA);if(naAgua!==TITULO)ergue(TITULO)}}})();
