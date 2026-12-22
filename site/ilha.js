/* A ilha do Jarvis no navegador, com as medidas, os ícones e os textos do ilha.py (1em = 10 px da ilha de verdade).
   Os cartões de clipe são gravações da ilha de verdade (site/ilha/*.webp). */
const ILHA=(()=>{
const C={BRANCO:'#f5f5f7',CINZA:'#8e8e93',CIANO:'#22d3ee',VERDE:'#30d158',VERMELHO:'#ff453a',AMARELO:'#ffd60a',AMBAR:'#ffb547',GELO:'#7fe3ff',NUVEM:'#c9d6e2',SOL:'#ffc24a',REC:'#ff4d5e'},PI=Math.PI;
const n=v=>+v.toFixed(2),L=(a,b,c,d,cor,e=2.1)=>`<path d="M${n(a)} ${n(b)}L${n(c)} ${n(d)}" stroke="${cor}" stroke-width="${n(e)}"/>`,O=(x,y,r,cor)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${cor}"/>`,Q=(a,b,c,d,r,cor)=>`<rect x="${a}" y="${b}" width="${n(c-a)}" height="${n(d-b)}" rx="${r}" fill="${cor}"/>`;
const R=(x,y,r,cor,a0,a1,e=2.1)=>{if(a0==null)return `<circle cx="${x}" cy="${y}" r="${r}" stroke="${cor}" stroke-width="${e}"/>`;const s=((a1-a0)%(2*PI)+2*PI)%(2*PI);return `<path d="M${n(x+r*Math.cos(a0))} ${n(y+r*Math.sin(a0))}A${r} ${r} 0 ${s>PI?1:0} 1 ${n(x+r*Math.cos(a0+s))} ${n(y+r*Math.sin(a0+s))}" stroke="${cor}" stroke-width="${e}" stroke-linecap="butt"/>`};
const nuvem=(d=0)=>O(8.5,14+d,4.2,C.NUVEM)+O(13.5,11.5+d,5.3,C.NUVEM)+O(17.5,14.5+d,3.6,C.NUVEM)+Q(6,14+d,20,18.2+d,2.1,C.NUVEM),volta=(q,f)=>Array.from({length:q},(_,i)=>f(i)).join('');
const D={check:()=>L(5,12.5,10,17.5,C.VERDE,2.6)+L(10,17.5,19,7,C.VERDE,2.6),
 sol:()=>O(12,12,4.6,C.SOL)+volta(8,i=>{const a=i*PI/4,c=Math.cos(a),s=Math.sin(a);return L(12+7.2*c,12+7.2*s,12+9.6*c,12+9.6*s,C.SOL)}),
 sol_nuvem:()=>O(8.5,8.5,3.6,C.SOL)+volta(6,i=>{const a=PI*(.75+i*.3),c=Math.cos(a),s=Math.sin(a);return L(8.5+5.6*c,8.5+5.6*s,8.5+7.4*c,8.5+7.4*s,C.SOL)})+nuvem(2),nuvem:()=>nuvem(),
 chuva:()=>nuvem(-3)+[8,12,16].map(x=>L(x,18.5,x-1.2,21.5,C.GELO)).join(''),tempestade:()=>nuvem(-3)+L(13,15.5,10.5,19.5,C.AMARELO)+L(10.5,19.5,13.5,19.5,C.AMARELO)+L(13.5,19.5,11,23,C.AMARELO),
 floco:()=>L(12,2.5,12,21.5,C.GELO)+L(3.8,7.3,20.2,16.7,C.GELO)+L(20.2,7.3,3.8,16.7,C.GELO)+volta(6,i=>{const t=i*PI/3-PI/2,x=12+6.5*Math.cos(t),y=12+6.5*Math.sin(t);return[-.6,.6].map(d=>L(x,y,x+2.6*Math.cos(t+PI+d),y+2.6*Math.sin(t+PI+d),C.GELO,1.6)).join('')}),
 vento:()=>L(3,8,15,8,C.GELO)+L(3,12,19,12,C.GELO)+L(3,16,12,16,C.GELO)+R(15,5.5,2.5,C.GELO,-PI/2,PI/2)+R(19,9.5,2.5,C.GELO,-PI/2,PI/2),power:()=>R(12,13,7.5,C.GELO,-PI/2+.75,-PI/2-.75)+L(12,3,12,11,C.GELO),
 nota:()=>O(8,17.5,3.4,C.VERDE)+L(11,17.5,11,4.5,C.VERDE)+L(11,4.5,18,6.5,C.VERDE)+L(18,6.5,18,9.5,C.VERDE),
 falante:()=>Q(3.5,9,8,15,1,C.BRANCO)+L(8,9.5,13,5,C.BRANCO)+L(13,5,13,19,C.BRANCO)+L(13,19,8,14.5,C.BRANCO)+Q(7,8.5,12.5,15.5,.5,C.BRANCO)+R(13,12,4.5,C.BRANCO,-.8,.8)+R(13,12,8,C.BRANCO,-.8,.8),
 relogio:()=>R(12,12,8.8,C.AMBAR)+L(12,12,12,7,C.AMBAR)+L(12,12,15.5,14,C.AMBAR),gravar:()=>R(12,12,9,'#6e1e28')+O(12,12,5.5,C.REC),
 teclado:()=>Q(2.5,6,21.5,18,2.5,C.BRANCO)+Q(4.3,7.8,19.7,16.2,1.2,'#000')+[10,13].map(y=>[6.5,9.5,12.5,15.5,18].map(x=>O(x,y,.9,C.BRANCO)).join('')).join('')+L(8,15.6,16,15.6,C.BRANCO,1.4),
 camera:()=>Q(2.5,7,21.5,19,2.5,C.BRANCO)+Q(8,4.5,16,8,1,C.BRANCO)+Q(4.3,8.8,19.7,17.2,1.2,'#000')+R(12,13,3.6,C.BRANCO),globo:()=>R(12,12,9,C.GELO)+L(3.5,12,20.5,12,C.GELO,1.6)+L(12,3,12,21,C.GELO,1.6)+R(12,12,4.5,C.GELO,null,null,1.6),
 play:()=>Q(2.5,5.5,21.5,18.5,5,C.REC)+`<path d="M10 8.800L15.500 12L10 15.200Z" fill="${C.BRANCO}" stroke="${C.BRANCO}" stroke-width="2.4"/>`,janela:()=>Q(3,4.5,21,19.5,2.5,C.BRANCO)+Q(4.8,8.6,19.2,17.7,1,'#000'),
 x:()=>L(6,6,18,18,C.CINZA,2.6)+L(18,6,6,18,C.CINZA,2.6),alerta:()=>L(12,3.5,21,19.5,C.VERMELHO)+L(21,19.5,3,19.5,C.VERMELHO)+L(3,19.5,12,3.5,C.VERMELHO)+L(12,9.5,12,14,C.VERMELHO)+O(12,16.8,1.3,C.VERMELHO),
 estrela:()=>L(12,3,12,21,C.AMBAR,2.4)+L(3,12,21,12,C.AMBAR,2.4)+O(12,12,3.2,C.AMBAR)+L(6.5,6.5,17.5,17.5,C.AMBAR,1.2)+L(17.5,6.5,6.5,17.5,C.AMBAR,1.2),lua:()=>O(12,12,8.5,C.GELO)+O(16,8.5,7.5,'#000')};
const icone=(q,lado=20)=>`<svg class="ico" viewBox="0 0 24 24" style="width:${lado/10}em;height:${lado/10}em" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${(D[q]||D.check)()}</svg>`;
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
/* o número grande já está na ilha: sai do texto (texto_da_ilha do jarvis.py) */
function semNumero(t,g){const m=g&&String(g).match(/^\d+(?:[.,]\d+)?/);if(!m)return t;const v=m[0].replace(',','.'),q=v%1?`${Math.floor(v)}(?:[.,]5| e meio)`:String(+v);
 let s=t.replace(new RegExp(`^Agora(?: em [^,]+?)? faz ${q} graus, (.)`,'u'),(_,c)=>c.toUpperCase());if(s===t)s=t.replace(new RegExp(`(?:,\\s*|\\s+)(?:e\\s+)?(?:deixei\\s+|fica\\s+|ficou\\s+|est[aá]\\s+)?(?:em|a|com|no|pra)\\s+${q}(?:\\s*graus|\\s*%|\\s+por cento)?(?=[\\s.,!?]|$)`,'u'),'');
 s=s.replace(/\s+([.,!?])/g,'$1').trim().replace(/^,\s*/,'');return s.replace(/\.$/,'').split(/\s+/).length===1?s.replace(/\.$/,''):s||t}
const blobs={},video=async q=>{if(!blobs[q])blobs[q]=fetch(`${ILHA.pasta}${q}.webp`).then(r=>{if(!r.ok)throw r.status;return r.blob()}).catch(e=>{delete blobs[q];throw e});return blobs[q]};
function em(el){el.classList.add('ilhad');el.innerHTML='<div class="il"></div>';const il=el.firstChild;let vez=0,url;
 const poe=(html,{h=38,min=150,max=450,w,classe='',folga=40}={})=>{vez++;limpa();il.className='il '+classe;il.innerHTML=html;il.style.cssText=`width:max-content;max-width:${max/10}em;padding:0 ${folga/20}em;height:auto`;const f=parseFloat(getComputedStyle(el).fontSize),r=il.getBoundingClientRect();
  const W=w||Math.max(min,r.width/f*10+.6),H=typeof h==='function'?h(r.height/f*10):h;il.style.cssText='';el.style.setProperty('--w',(W/10).toFixed(2)+'em');el.style.setProperty('--h',(H/10).toFixed(2)+'em');el.dataset.aberta=1;mede(W*f/10);il.style.animation='none';void il.offsetWidth;il.style.animation=''};
 const mede=px=>el.dispatchEvent(new CustomEvent('largura',{detail:px}));
 const limpa=()=>{const v=el.querySelector('.gravada');if(v)v.remove();if(url){URL.revokeObjectURL(url);url=null}};
 return{el,poe,fecha(){vez++;limpa();mede(0);delete el.dataset.aberta;el.style.setProperty('--w','0em');el.style.setProperty('--h','0em')},
  ouvindo(){poe('<i class="orbe"></i><b>Ouvindo</b><span class="som5"><i></i><i></i><i></i><i></i><i></i></span>',{w:240,h:36,classe:'ouv'})},
  disse(t){poe(`<div><small>Você disse</small><span>${esc(t)}</span></div>`,{h:r=>Math.max(56,r+19),classe:'dis'})},
  pensando(){poe('<svg class="gira" viewBox="0 0 16 16" fill="none" stroke-width="2.2" aria-hidden="true"><circle cx="8" cy="8" r="6.500" stroke="#3c2a0c"/><path d="M14.500 8A6.500 6.500 0 0 1 5.900 14.150" stroke="#ffb547"/></svg><b class="pens">Pensando</b>',{h:36,min:0})},
  diz(x){const g=x.grande,G=g?30:x.img?24:20;poe((x.img?`<span class="ico" style="width:${G/10}em;height:${G/10}em">${x.img}</span>`:icone(x.icone,G))+(g?`<b class="grande">${esc(g)}</b>`:'')+`<span class="txt">${esc(semNumero(x.texto,g))}</span>`,{h:r=>Math.max(g?54:x.img?44:38,r>26?r+22:0)})},
  cartao(html,h,w=440){poe(html,{w,h,folga:0,classe:'car'})},
  async clipe(q){const v=++vez;const b=await video(q);if(v!==vez)return;limpa();el.style.setProperty('--w','0em');el.style.setProperty('--h','0em');delete el.dataset.aberta;mede(parseFloat(getComputedStyle(el).fontSize)*39.2);url=URL.createObjectURL(b);const i=new Image;i.className='gravada';i.alt='';i.src=url;el.append(i)}}}
return{em,icone,semNumero,esc,C,adianta:q=>video(q).catch(()=>{}),pasta:'/ilha/'}})();
