/* Partes que só algumas páginas têm: o jogo, um dia com o Jarvis, os clipes, o núcleo, a busca dos comandos, os gráficos e as telas do launcher. */
/* ===== o jogo (inventado, renderizado pra cá): só toca quando aparece na tela ===== */
const JOGO={hud:'<svg class="mapa" viewBox="0 0 60 60" aria-hidden="true"><circle cx="30" cy="30" r="29" fill="#0d1116c8" stroke="#ffffff30"/><path d="M14 12h10v36H14zM37 18h9v26h-9zM24 12h22v6H24z" fill="#ffffff38"/><path d="M30 25l5 11-5-3-5 3z" fill="#fff"/><circle cx="33" cy="14" r="2.500" fill="#ff4b4b"/></svg><i class="mira"></i><span class="vida"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z" fill="currentColor"/></svg><b>100</b></span><span class="bala"><b>25</b><small>75</small></span>',
 liga(v){if(!v.src){v.src=v.dataset.src}if(!MUNDO.calmo)v.play().catch(()=>{})}};
const ioJogo=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting?JOGO.liga(e.target):e.target.pause()),{rootMargin:'120px'});
document.querySelectorAll('.vitrine.emjogo').forEach(v=>v.insertAdjacentHTML('afterbegin','<video class="jogo-v" muted loop playsinline preload="none" poster="/jogo-p.webp" data-src="/jogo-p.mp4" aria-hidden="true"></video><div class="hudj">'+JOGO.hud+'</div>'));
document.querySelectorAll('.arena .hudj,.peca .hudj').forEach(e=>e.innerHTML=JOGO.hud);document.querySelectorAll('.jogo-v').forEach(v=>ioJogo.observe(v));

/* ===== um dia com o Jarvis: a tela do PC muda conforme a rolagem ===== */
(function(){const tela=document.getElementById('tela');if(!tela)return;const il2=ILHA.em(document.getElementById('ilha2')),jan=document.getElementById('tela-jan');
 const bt='<span class="ctl"><span><svg viewBox="0 0 10 10"><path d="M0 5h10"/></svg></span><span><svg viewBox="0 0 10 10"><path d="M2.500 2.500V.5h7v7h-2M.5 2.500h7v7h-7z"/></svg></span><span><svg viewBox="0 0 10 10"><path d="M0 0l10 10M10 0L0 10"/></svg></span></span>';
 const PST='<path d="M2 5.500A1.500 1.500 0 0 1 3.500 4H9l2 2.500h9.500A1.500 1.500 0 0 1 22 8v11a1.500 1.500 0 0 1-1.500 1.500h-17A1.500 1.500 0 0 1 2 19z" fill="#f8c34a"/><path d="M2 10h20v9a1.500 1.500 0 0 1-1.500 1.500h-17A1.500 1.500 0 0 1 2 19z" fill="#ffd977"/>';
 const pasta=(n,q)=>`<li><svg viewBox="0 0 24 24">${PST}</svg>${n}<small>${q}</small></li>`,arq=(n,c,q)=>`<li><svg viewBox="0 0 24 24"><path d="M5 2h10l5 5v15H5z" fill="#e8eaee"/><path d="M15 2l5 5h-5z" fill="#b9bfc9"/><rect x="7.500" y="13" width="10" height="5.500" rx="1" fill="${c}"/></svg>${n}<small>${q}</small></li>`;
 const BAGUNCA=[['boleto_dezembro.pdf','#e5484d','182 KB'],['foto praia (3).jpg','#3b9eff','4,1 MB'],['setup_driver.exe','#7b8794','612 MB'],['trabalho final v2 FINAL.docx','#2b6cd4','1,3 MB'],['musica nova.mp3','#b45cff','8,7 MB'],['print_1207.png','#3b9eff','940 KB'],['planilha gastos.xlsx','#1f9d55','77 KB'],['IMG_4471.mov','#ff8a3c','238 MB'],['contrato.pdf','#e5484d','504 KB'],['mod_pack.zip','#c79a2b','1,8 GB']].map(a=>arq(...a)).join(''),ARRUMADO=[['Documentos','11 itens'],['Imagens','14 itens'],['Instaladores','5 itens'],['Músicas','4 itens'],['Planilhas','3 itens'],['Vídeos','5 itens']].map(a=>pasta(...a)).join('');
 const faixas=HUD.M.concat([{t:'Quintal',a:'Norte Livre',d:198},{t:'Sinal Aberto',a:'Duo Farol',d:225},{t:'Café das Seis',a:'Caio Rey',d:176}]),mm=s=>Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
 const TELAS=[
  `<div class="jn nav-b"><header><img src="/ilha/app-brave.webp" alt=""><span class="aba">Nova guia</span><span class="mais">+</span>${bt}</header><div class="end"><svg viewBox="0 0 16 16"><path d="M13 8H3m4-4L3 8l4 4"/></svg><svg viewBox="0 0 16 16"><path d="M13 5a5.500 5.500 0 1 0 .5 4M13 2v3.500H9.500"/></svg><i>Pesquise ou digite um endereço</i></div><div class="pag"><b>08:00</b><i class="bsc">Pesquisar na web</i><div class="fav"><i style="--c:#ff4e45"></i><i style="--c:#5865f2"></i><i style="--c:#25d366"></i><i style="--c:#4285f4"></i><i style="--c:#b0b6c0"></i></div></div></div>`,
  `<div class="jn spo"><header><img src="/ilha/app-spotify.webp" alt="">Spotify${bt}</header><div class="cp"><aside><b>Sua biblioteca</b><span><i style="--c:#7048e8"></i>Músicas curtidas</span><span><i style="--c:#d9480f"></i>Estrada</span><span><i style="--c:#1971c2"></i>Foco</span><span><i style="--c:#0f9d74"></i>Treino</span></aside><main><h5>Foco</h5><ol>${faixas.map((f,i)=>`<li><em>${i+1}</em><b>${f.t}</b><span>${f.a}</span><u>${mm(f.d)}</u></li>`).join('')}</ol></main></div><footer><span class="ag"></span><svg viewBox="0 0 60 16"><path d="M14 3L6 8l8 5zM4 3v10M46 3l8 5-8 5zM56 3v10" fill="#fff" stroke="#fff"/><circle cx="30" cy="8" r="8" fill="#fff"/><path d="M27.500 4.500v7M32.500 4.500v7" stroke="#000" stroke-width="2"/></svg><i></i></footer></div>`,
  `<div class="jn cheia"><video class="jogo-v" muted loop playsinline preload="none" poster="/jogo.webp" data-src="/jogo.mp4" aria-hidden="true"></video><div class="hudj">${JOGO.hud}</div><i class="pisca"></i></div>`,
  `<div class="jn exp"><header><svg class="px" viewBox="0 0 24 24">${PST}</svg>Downloads${bt}</header><div class="end"><i>Este computador  ›  Downloads</i></div><ul>${BAGUNCA}</ul></div>`,
  `<div class="jn dcj"><header><img src="/ilha/app-discord.webp" alt="">Discord${bt}</header><div class="cp"><aside><b>Meu servidor</b><span># geral</span><span># clipes</span><span class="vz">casa</span><em>Ana</em><em>Léo</em></aside><main><p><i style="--c:#7c3aed">A</i><b>Ana</b> bora mais uma?</p><p><i style="--c:#c2410c">L</i><b>Léo</b> tá um calor aqui, meu quarto tá derretendo</p><p><i style="--c:#be185d">B</i><b>Bia</b> eu topo, 5 minutinhos</p></main></div></div>`];
 const APP=['brave','spotify','','','discord'];
 const DIA=[{h:'08:00',frase:'Bom dia Jarvis, como tá o tempo?'},{h:'10:30',frase:'Toca Numb'},{h:'15:00',frase:'Clipa isso'},{h:'18:00',frase:'Pede pro Claude organizar os Downloads'},{h:'22:00',frase:'Deixa o ar em 23'}];
 let tok=0,atual=-1;
 async function cena(i,falar){const d=DIA[i],t=++tok,vale=()=>t===tok;tela.dataset.m=i;document.getElementById('tela-hora').textContent=d.h;jan.querySelectorAll('video').forEach(v=>ioJogo.unobserve(v));jan.innerHTML=TELAS[i];jan.querySelectorAll('video').forEach(v=>ioJogo.observe(v));
  tela.querySelectorAll('.task [data-app]').forEach(a=>a.classList.toggle('foco',a.dataset.app===APP[i]));document.querySelectorAll('.momento').forEach(m=>m.classList.toggle('on',+m.dataset.m===i));
  const x=i===2?{clipe:'medal-fica'}:entender(i===0?'como tá o tempo hoje':d.frase);if(x.clipe)ILHA.adianta(x.clipe);il2.el.style.removeProperty('--fundo');
  il2.ouvindo();await espera(800);if(!vale())return;il2.disse(d.frase);await espera(1150);if(!vale())return;
  if(i===3){const u=jan.querySelector('ul'),pf=()=>{if(vale()){u.classList.add('ok');setTimeout(()=>{if(vale()){u.innerHTML=ARRUMADO;u.classList.remove('ok')}},300)}};document.addEventListener('claude-feito',()=>setTimeout(pf,1400),{once:true});await passos(x.passos,il2,vale,falar);return}
  if(i===2)jan.querySelector('.pisca').classList.add('vai');
  if(i===1)jan.querySelector('.ag').innerHTML='<i></i><b>Numb</b><small>Linkin Park</small>';
  naIlha(x,il2);if(falar&&x.texto&&!x.mudo)tocaVoz(x.texto,true)}
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){const i=+e.target.dataset.m;if(i!==atual){atual=i;cena(i,false)}}}),{rootMargin:'-45% 0px -45% 0px'});
 document.querySelectorAll('.momento').forEach(m=>{io.observe(m);m.querySelector('.ouvir').addEventListener('click',()=>{atual=+m.dataset.m;cena(atual,true)})});
 jan.innerHTML=TELAS[0]})();

/* ===== clipes: escolhe o programa, fala ou aperta a tecla, e a ilha reage ===== */
(function(){const ar=document.getElementById('arena');if(!ar)return;const il=ILHA.em(document.getElementById('ilha-clipe')),ctl=document.getElementById('clip-ctl'),lista=document.getElementById('clip-lista'),mini=document.getElementById('clip-mini'),vid=ar.querySelector('video'),pisca=ar.querySelector('.pisca'),sem=ar.querySelector('.sem-jogo');
 const A={medal:{n:'Medal',o:'o',k:{clipar:'Alt+F8',marcar:'F8',gravar:'Alt+F7'}},nvidia:{n:'NVIDIA App',o:'o',k:{clipar:'Alt+F10',gravar:'Alt+F9'}},amd:{n:'AMD Software',o:'o',k:{clipar:'Ctrl+Shift+S',gravar:'a que você marcar'}},xbox:{n:'Xbox Game Bar',o:'o',k:{clipar:'Win+Alt+G',gravar:'Win+Alt+R'}},steam:{n:'Steam',o:'a',k:{marcar:'Ctrl+F12',gravar:'Ctrl+F11'}}};
 const FALAS={clipar:['clipa isso','salva essa jogada','essa merece clipe'],marcar:['marca esse momento','coloca um marcador aqui'],gravar:['começa a gravar','grava a partida'],parar:['encerra a gravação','para de gravar']};let app='medal',desde=0,jogo=true,vez=0,tic;const n={};
 const dita=q=>FALAS[q][(n[q]||0)%FALAS[q].length];
 const pinta=()=>{const a=A[app],q=['clipar','marcar',desde?'parar':'gravar'];ctl.innerHTML=q.map(x=>{const k=a.k[x==='parar'?'gravar':x];return `<button type="button" data-a="${x}"><span>“${dita(x)}”</span>${k?`<kbd>${k}</kbd>`:'<em>sem tecla</em>'}</button>`}).join('')+(app==='medal'?`<button type="button" class="op" data-a="jogo">${jogo?'Fechar o jogo':'Abrir o jogo'}</button>`:'')};
 const foto=()=>{if(vid.readyState<2)return'/jogo-p.webp';try{const c=document.createElement('canvas');c.width=320;c.height=180;c.getContext('2d').drawImage(vid,0,0,320,180);return c.toDataURL('image/webp',.8)}catch(e){return'/jogo-p.webp'}};
 const guarda=(img,tt)=>{lista.querySelector('.vazio')?.remove();const li=document.createElement('li');li.innerHTML=`<img src="${img}" width="320" height="180" alt=""><span><img src="/ilha/clipe-${app}.webp" width="18" height="18" alt=""><b>${tt}</b></span><small>Arena · ${new Date().toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',second:'2-digit'})}</small>`;lista.prepend(li);while(lista.children.length>6)lista.lastChild.remove()};
 const relogio=()=>{const s=Math.floor((Date.now()-desde)/1000);mini.lastChild.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0')};
 const pilula=on=>{clearInterval(tic);mini.hidden=!on;if(on){mini.dataset.app=app;mini.innerHTML='<i></i><b></b>';relogio();tic=setInterval(relogio,500)}};
 async function volta(){if(MUNDO.calmo||vid.readyState<2)return;vid.pause();ar.classList.add('reb');const t=vid.currentTime,d=vid.duration||4;for(let i=1;i<=9;i++){vid.currentTime=(t-i*.12+d)%d;await espera(45)}ar.classList.remove('reb');if(jogo)vid.play().catch(()=>{})}
 async function faz(q,fala,sozinho){const v=++vez,a=A[app],O=a.o.toUpperCase(),base=q==='parar'?'gravar':q;n[q]=(n[q]||0)+1;mini.hidden=true;if(!sozinho&&ar.getBoundingClientRect().top<58)ar.scrollIntoView({behavior:MUNDO.calmo?'auto':'smooth'});
  if(fala){il.ouvindo();await espera(650);if(v!==vez)return;il.disse(fala);await espera(900);if(v!==vez)return}
  const fim=ms=>setTimeout(()=>{if(v===vez&&desde)pilula(1)},ms);
  if(!a.k[base]){il.diz({icone:'gravar',texto:`${O} ${a.n} não tem tecla de ${base}. `+(app==='steam'?'Marca o momento e corta o clipe depois.':'Dá pra trocar o programa no launcher, em Clipes.')});pinta();await espera(4600);if(v===vez)il.fecha();fim(0);return}
  if(!jogo&&app==='medal'&&q!=='parar'){il.clipe('medal-semjogo');return}
  pisca.classList.remove('vai');void pisca.offsetWidth;pisca.classList.add('vai');const img=foto();
  if(q==='clipar'){il.clipe(app+'-clipar');volta();setTimeout(()=>guarda(img,'Clipe de '+(app==='nvidia'?'1 min':'30 s')),app==='medal'?250:1600);fim(5000)}
  else if(q==='marcar'){il.clipe(app+'-marcar');fim(3400)}
  else if(q==='gravar'){desde=Date.now();il.clipe(app+'-gravar');fim(3300)}
  else{const s=Math.max(1,Math.round((Date.now()-desde)/1000));desde=0;pilula(0);il.clipe(app+'-parar');setTimeout(()=>guarda(img,`Gravação de ${s>59?Math.floor(s/60)+' min ':''}${s%60} s`),app==='steam'?300:1500)}
  pinta()}
 ctl.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const q=b.dataset.a;if(q==='jogo'){jogo=!jogo;sem.hidden=jogo;jogo?JOGO.liga(vid):vid.pause();if(!jogo){desde=0;pilula(0)}vez++;il.fecha();pinta();return}if(q==='gravar'&&desde)return;faz(q,e.target.closest('kbd')?'':dita(q))});
 document.getElementById('clip-apps').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.dataset.app===app)return;app=b.dataset.app;vez++;desde=0;jogo=true;sem.hidden=true;pilula(0);JOGO.liga(vid);il.fecha();[...b.parentNode.children].forEach(x=>x.setAttribute('aria-pressed',x===b));pinta();Object.keys(A[app].k).forEach(k=>ILHA.adianta(app+'-'+k));setTimeout(()=>{if(app===b.dataset.app)faz(app==='steam'?'marcar':'clipar','')},250)});
 /* sozinho, só pra quem parou aqui, e nunca rola a página: quem passava direto pra um tutorial era puxado de volta pra cá */
 let espia;pinta();new IntersectionObserver((es,o)=>{clearTimeout(espia);if(es[0].isIntersecting){ILHA.adianta('medal-clipar');espia=setTimeout(()=>{o.disconnect();if(!vez)faz('clipar','clipa isso',true)},900)}},{threshold:.6}).observe(ar)})();

/* ===== núcleo ao vivo (canvas), reage ao microfone e à demonstração ===== */
NUC=(function(){
 const cv=document.getElementById('cv-nucleo');if(!cv)return null;const ctx=cv.getContext('2d');
 const E={parado:[63,215,255,.15,.02,.55,.86,0,0],ouvindo:[63,215,255,.35,.05,.75,.86,.25,0],pensando:[255,181,71,1.6,.05,.9,.8,1,0],falando:[120,230,255,.45,.03,.8,.9,.35,0],erro:[255,90,95,.25,.02,.6,.84,0,1]};
 const Np=520,g=Math.PI*(3-Math.sqrt(5)),P=[];for(let i=0;i<Np;i++){const y=1-i/(Np-1)*2,r=Math.sqrt(1-y*y),a=g*i;P.push([Math.cos(a)*r,y,Math.sin(a)*r])}
 let V=null;const liga=()=>P.map((p,i)=>P.map((q,j)=>[j,(p[0]-q[0])**2+(p[1]-q[1])**2+(p[2]-q[2])**2]).filter(([j])=>j>i).sort((a,b)=>a[1]-b[1]).slice(0,2).map(([j])=>j));
 let giro=0,incl=.35,est='parado',cur=E.parado.slice(),ang=0,t0=performance.now(),mic=0,micAlvo=0,fala=0,visivel=false;
 const rm=matchMedia('(prefers-reduced-motion: reduce)').matches;
 {const el=document.getElementById('chama'),jeitos=['Ei Jarvis','Eaê Jarvis','Olá Jarvis','Fala Jarvis','Oi Jarvis','E aí, Jarvis'];let i=0;  // as formas de chamar: ele atende "Jarvis" em qualquer frase
  if(el)setInterval(()=>{i=(i+1)%jeitos.length;if(rm){el.textContent=jeitos[i];return}
   el.classList.add('sai');setTimeout(()=>{el.textContent=jeitos[i];el.classList.remove('sai');el.classList.add('entra');void el.offsetWidth;el.classList.remove('entra')},320)},2400)}
 new IntersectionObserver(es=>{visivel=es[0].isIntersecting}).observe(cv);
 cv.addEventListener('pointerdown',e=>cv.setPointerCapture(e.pointerId));cv.addEventListener('pointermove',e=>{if(!e.buttons)return;giro=e.movementX*.012;incl=Math.max(-1.2,Math.min(1.2,incl+e.movementY*.006))});
 function tam(){const d=Math.min(devicePixelRatio||1,2),r=cv.getBoundingClientRect();cv.width=r.width*d;cv.height=r.height*d}addEventListener('resize',tam);tam();
 const barras=new Array(72).fill(0),fase=P.map(()=>Math.random()*6.283);let raios=[],ondas=[],ultS=0;
 const voz=t=>{const v=Math.max(0,Math.sin(t*9.3)*.6+Math.sin(t*3.1)*.5+Math.sin(t*17)*.2);return Math.min(1,v*(.6+.4*Math.sin(t*.7)**2))};
 const GIRO={parado:.12,ouvindo:.22,pensando:.9,falando:.3,erro:.05};
 function quadro(agora){requestAnimationFrame(quadro);if(!visivel||agora-t0<(est==='parado'?31:15))return;V=V||liga();const dt=Math.min(.05,(agora-t0)/1000);t0=agora;const t=agora/1000,q=dt*60;
  const A=E[est];for(let i=0;i<3;i++)cur[i]+=(A[i]-cur[i])*(1-Math.pow(.0005,dt));const[cr,cg,cb]=cur;mic+=(micAlvo-mic)*.3;
  const rgb=(a,m=1)=>`rgba(${Math.min(255,cr*m)|0},${Math.min(255,cg*m)|0},${Math.min(255,cb*m)|0},${a})`;
  const nv=est==='ouvindo'?(micAlvo>0?Math.min(1,mic*1.6):voz(t)):est==='falando'?voz(t):est==='pensando'?.35:.08+.06*Math.sin(t*1.3);  // ouvindo: o seu microfone de verdade, se ligado
  ang+=(rm?.1:GIRO[est])*dt+giro;giro*=Math.pow(.04,dt);
  const W=cv.width,H=cv.height,sc=Math.min(W,H)/600,jit=est==='erro'&&Math.sin(t*23)>.6?(Math.random()-.5)*14*sc:0,C=W/2+jit,Cy=H/2;
  const R=170*sc*(1+(est==='parado'?.025*Math.sin(t*1.4):.05*nv));
  ctx.globalCompositeOperation='source-over';ctx.fillStyle='rgba(5,6,8,.55)';ctx.fillRect(0,0,W,H);ctx.globalCompositeOperation='lighter';
  let g=ctx.createRadialGradient(C,Cy,0,C,Cy,290*sc);g.addColorStop(0,rgb(.2+.25*nv));g.addColorStop(.45,rgb(.05));g.addColorStop(1,rgb(0));ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
  ctx.lineCap='round';ctx.lineWidth=3*sc;  // anel de 72 barras que reage ao som
  for(let i=0;i<72;i++){barras[i]+=(nv*(.35+.65*Math.abs(Math.sin(i*.7+t*4+Math.sin(i)*3)))-barras[i])*Math.min(1,.25*q);const a=i/72*6.283+t*.15,r0=R+46*sc,r1=r0+(6+barras[i]*46)*sc;
   ctx.strokeStyle=rgb(.16+barras[i]*.7);ctx.beginPath();ctx.moveTo(C+Math.cos(a)*r0,Cy+Math.sin(a)*r0);ctx.lineTo(C+Math.cos(a)*r1,Cy+Math.sin(a)*r1);ctx.stroke()}
  const ca=Math.cos(ang),sa=Math.sin(ang),c2=Math.cos(incl),s2=Math.sin(incl),onda=est==='ouvindo'||est==='falando';
  const Q=P.map((p,i)=>{const o=1+(onda?.09*nv*Math.sin(p[1]*9+t*7+fase[i]):0)+(est==='pensando'?.03*Math.sin(fase[i]+t*5):0);
   const x=p[0]*o,y=p[1]*o,z=p[2]*o,x1=x*ca+z*sa,z1=-x*sa+z*ca,y1=y*c2-z1*s2,z2=y*s2+z1*c2,f=1/(1.9-z2*.55);return[C+x1*R*f*1.25,Cy+y1*R*f*1.25,z2]});
  ctx.lineWidth=Math.max(1,sc*1.3);  // casca de neurônios ligados, com profundidade
  for(let i=0;i<Q.length;i++)for(const j of V[i]){const a=Q[i],b=Q[j];ctx.strokeStyle=rgb(.06+.36*((a[2]+b[2])/2+1)/2);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke()}
  for(const[x,y,z]of Q){const f=(z+1)/2;ctx.fillStyle=rgb(.25+.75*f,1+f*.4);ctx.beginPath();ctx.arc(x,y,Math.max(.6,(.35+1.15*f)*sc*1.5),0,6.283);ctx.fill()}
  for(let k=0;k<2;k++){const rr=R*(k?.92:1.12),vel=(k?1.4:-.9)*(1+GIRO[est]),rot=(k?1.1:-.55)+t*.05;  // órbitas com faísca
   ctx.save();ctx.translate(C,Cy);ctx.rotate(rot);ctx.scale(1,.32);ctx.strokeStyle=rgb(.22);ctx.lineWidth=1.4*sc;ctx.beginPath();ctx.arc(0,0,rr,0,6.283);ctx.stroke();
   const fx=Math.cos(t*vel)*rr,fy=Math.sin(t*vel)*rr;g=ctx.createRadialGradient(fx,fy,0,fx,fy,16*sc);g.addColorStop(0,rgb(1,1.6));g.addColorStop(1,rgb(0));ctx.fillStyle=g;ctx.beginPath();ctx.arc(fx,fy,16*sc,0,6.283);ctx.fill();ctx.restore()}
  if(est==='pensando'&&Math.random()<.18*q)raios.push({a:(Math.random()*Q.length)|0,v:1});raios=raios.filter(r=>(r.v-=.06*q)>0);  // raios do centro até a casca
  for(const r of raios){const p=Q[r.a];ctx.strokeStyle=rgb(r.v,1.5);ctx.lineWidth=1.6*sc;ctx.beginPath();ctx.moveTo(C,Cy);for(let k=1;k<=6;k++){const u=k/6;ctx.lineTo(C+(p[0]-C)*u+(Math.random()-.5)*14*sc*(1-u),Cy+(p[1]-Cy)*u+(Math.random()-.5)*14*sc*(1-u))}ctx.stroke()}
  if(est==='falando'&&nv>.55&&t-ultS>.22){ondas.push(0);ultS=t}ondas=ondas.map(o=>o+.018*q).filter(o=>o<1);  // ondas de choque a cada sílaba
  for(const o of ondas){ctx.strokeStyle=rgb((1-o)*.7);ctx.lineWidth=(2.5*(1-o)+.5)*sc*1.4;ctx.beginPath();ctx.arc(C,Cy,R*(.4+o*1.3),0,6.283);ctx.stroke()}
  const rn=(34+nv*26+(est==='parado'?4*Math.sin(t*1.4):0))*sc;g=ctx.createRadialGradient(C,Cy,0,C,Cy,rn*2.6);g.addColorStop(0,'rgba(255,255,255,.95)');g.addColorStop(.18,rgb(.9,1.5));g.addColorStop(.5,rgb(.28));g.addColorStop(1,rgb(0));
  ctx.fillStyle=g;ctx.beginPath();ctx.arc(C,Cy,rn*2.6,0,6.283);ctx.fill();ctx.globalCompositeOperation='source-over';
  if(jit){ctx.fillStyle='rgba(255,90,90,.12)';ctx.fillRect(0,(Math.random()*H)|0,W,6+Math.random()*18)}}
 requestAnimationFrame(quadro);
 return{estado(e){if(!E[e])return;est=e;document.getElementById('est-nuc').textContent=e;document.querySelectorAll('#botoes-nuc [data-e]').forEach(b=>b.classList.toggle('on',b.dataset.e===e))},nivel(v){micAlvo=v}}})();
let micStream=null,micCtx=null;
document.getElementById('botoes-nuc')?.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b||!NUC)return;
 if(b.dataset.e){NUC.estado(b.dataset.e);return}
 if(micLigado){micStream.getTracks().forEach(t=>t.stop());micCtx.close();micLigado=false;NUC.nivel(0);NUC.estado('parado');b.textContent='Ligar o microfone';b.classList.remove('on');return}
 try{micStream=await navigator.mediaDevices.getUserMedia({audio:true});micCtx=new AudioContext();const an=micCtx.createAnalyser();an.fftSize=1024;micCtx.createMediaStreamSource(micStream).connect(an);
  const buf=new Float32Array(an.fftSize);micLigado=true;b.textContent='Desligar o microfone';b.classList.add('on');let falando=0;
  (function loop(){if(!micLigado)return;an.getFloatTimeDomainData(buf);let s=0;for(const v of buf)s+=v*v;const rms=Math.sqrt(s/buf.length),nv=Math.min(1,rms*18);
   NUC.nivel(nv);if(nv>.12)falando=performance.now();NUC.estado(performance.now()-falando<700?'ouvindo':'parado');requestAnimationFrame(loop)})()}
 catch(err){b.textContent='Sem acesso ao microfone';setTimeout(()=>b.textContent='Ligar o microfone',2500)}});

const PERF={apps:['Jarvis','WhatsApp','Steam','Discord','Spotify','Brave'],
 ram:[56,69,307,417,650,1740],vram:[0,37,60,49,106,534],cpu:[0.10,0.08,0.04,0.42,0.21,0.94]};
(function(){const el=document.getElementById('perf'),dica=document.getElementById('dica');if(!el)return;
 const fmt=(v,u)=>u==='%'?v.toLocaleString('pt-BR',{minimumFractionDigits:2})+'%':v.toLocaleString('pt-BR')+' MB';
 const so=el.dataset.so;[['ram','Memória','MB, menor é melhor','MB'],['vram','Placa de vídeo','MB de memória dedicada, menor é melhor','MB'],['cpu','Processador','% do processador inteiro, menor é melhor','%']].filter(x=>!so||x[0]===so).forEach(([k,t,u,un])=>{
  const max=Math.max(...PERF[k]);const g=document.createElement('div');g.className='graf';
  g.innerHTML=`<h3>${t}</h3><div class="un">${u}</div>`+PERF.apps.map((a,i)=>`<div class="lin${i?'':' eu'}" data-i="${i}"><span class="nm">${a}</span><span class="trilho"><span class="barra-g" style="width:${PERF[k][i]/max*70}%"></span><span class="val">${fmt(PERF[k][i],un)}</span></span></div>`).join('');
  el.appendChild(g)});
 el.addEventListener('mousemove',e=>{const l=e.target.closest('.lin');if(!l){dica.style.opacity=0;return}const i=+l.dataset.i;
  dica.innerHTML=`<b>${PERF.apps[i]}</b><br>Memória: ${fmt(PERF.ram[i],'MB')}<br>Placa de vídeo: ${fmt(PERF.vram[i],'MB')}<br>Processador: ${fmt(PERF.cpu[i],'%')}`;
  dica.style.left=(e.clientX+14)+'px';dica.style.top=(e.clientY+14)+'px';dica.style.opacity=1});
 el.addEventListener('mouseleave',()=>dica.style.opacity=0)})();
const VEL={nomes:['Processador · 4b','Placa · 4b','Placa · 9b (mais esperta)'],eu:[false,true,true],prim:[1.66,0.20,0.23],esc:[15,68,42]};
(function(){const el=document.getElementById('perf2'),dica=document.getElementById('dica');if(!el)return;
 const s=v=>v.toLocaleString('pt-BR',{minimumFractionDigits:2})+' s';
 [['prim','Primeira palavra','segundos até começar a responder, menor é melhor',s],['esc','Velocidade de escrita','pedaços de palavra por segundo, maior é melhor',v=>v+'/s']].forEach(([k,t,u,f])=>{
  const max=Math.max(...VEL[k]);const g=document.createElement('div');g.className='graf';
  g.innerHTML=`<h3>${t}</h3><div class="un">${u}</div>`+VEL.nomes.map((a,i)=>`<div class="lin${VEL.eu[i]?' eu':''}" data-i="${i}"><span class="nm">${a}</span><span class="trilho"><span class="barra-g" style="width:${VEL[k][i]/max*70}%"></span><span class="val">${f(VEL[k][i])}</span></span></div>`).join('');
  el.appendChild(g)});
 el.addEventListener('mousemove',e=>{const l=e.target.closest('.lin');if(!l){dica.style.opacity=0;return}const i=+l.dataset.i;
  dica.innerHTML=`<b>${VEL.nomes[i]}</b><br>Primeira palavra: ${s(VEL.prim[i])}<br>Escrita: ${VEL.esc[i]} pedaços/s`;
  dica.style.left=(e.clientX+14)+'px';dica.style.top=(e.clientY+14)+'px';dica.style.opacity=1});
 el.addEventListener('mouseleave',()=>dica.style.opacity=0)})();
/* telas do launcher */
(function(){const f=document.getElementById('foto-lan'),bs=[...document.querySelectorAll('.abas button')];bs.forEach(b=>b.addEventListener('click',()=>{bs.forEach(x=>x.setAttribute('aria-pressed',x===b));const k=b.dataset.tela;f.src=k==='inicio'?'/launcher.webp':`/launcher-${k}.webp`;f.alt=`Tela ${b.textContent} do launcher do Jarvis`}))})();
/* ===== busca nos comandos ===== */
(function(){const inp=document.getElementById('busca-cmd');if(!inp)return;const conta=document.getElementById('conta-cmd'),cards=[...document.querySelectorAll('#cats>.cat')],nada=document.getElementById('nada-cmd');
 cards.forEach(c=>c.dataset.txt=N(c.textContent));
 const atual=()=>{const q=N(inp.value).split(' ').filter(Boolean);let n=0;cards.forEach(c=>{const ok=q.every(w=>c.dataset.txt.includes(w));c.classList.toggle('some',!ok);n+=ok});conta.textContent=q.length?`${n} de ${cards.length}`:`${cards.length} tipos de pedido`;nada.hidden=!!n};
 inp.addEventListener('input',atual);inp.form?.addEventListener('submit',e=>e.preventDefault());atual()})();
