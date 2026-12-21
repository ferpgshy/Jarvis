/* "Você fala, a gente conserta": o que a pessoa escreve aqui vira um relato pra quem faz o Jarvis (api/telemetria).
   E se a própria página quebrar ou demorar demais, ela avisa sozinha: só o erro, a versão da página e o navegador. */
(()=>{
const URL_API='/api/telemetria',hex=n=>[...crypto.getRandomValues(new Uint8Array(n))].map(b=>b.toString(16).padStart(2,'0')).join('');
let id;try{id=localStorage.getItem('jarvis-id')}catch{}if(!/^[0-9a-f]{32}$/.test(id||'')){id=hex(16);try{localStorage.setItem('jarvis-id',id)}catch{}}
const nav=()=>{const u=navigator.userAgent,b=(u.match(/(Edg|OPR|Firefox|Chrome|Version)\/(\d+)/)||[])[0]||'?';return `site · ${b.replace('Edg','Edge').replace('Version','Safari')} · ${/Android/.test(u)?'Android':/iPhone|iPad/.test(u)?'iOS':/Windows/.test(u)?'Windows':/Mac/.test(u)?'Mac':'outro'}`};
const sig=t=>{let a=0x811c9dc5,b=0x1234567;for(const c of t){const k=c.codePointAt(0);a=Math.imul(a^k,16777619)>>>0;b=Math.imul(b^k,2654435761)>>>0}return(a.toString(16).padStart(8,'0')+b.toString(16).padStart(8,'0')).slice(0,10)};
const manda=(ev,site2='')=>fetch(URL_API,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id,versao:'0',windows:nav(),eventos:[ev],site2}),keepalive:true});
const f=document.getElementById('contar');
if(f)f.addEventListener('submit',async e=>{e.preventDefault();const t=f.texto.value.trim(),r=f.querySelector('.volta'),b=f.querySelector('button[type=submit]');r.className='volta';
 if(t.length<8){r.textContent='Conta um pouquinho mais, pra dar pra entender.';f.texto.focus();return}
 b.disabled=true;r.textContent='Mandando…';
 try{const x=await manda({tipo:'relato',sig:sig(id+t),texto:t.slice(0,1500),classe:f.classe.value,origem:'site'},f.site2.value);
  if(x.status===429)throw 0;if(!x.ok)throw 1;f.texto.value='';r.classList.add('ok');r.textContent='Chegou. Obrigado por contar, isso melhora o Jarvis pra todo mundo.'}
 catch(q){r.classList.add('ruim');r.textContent=q===0?'Hoje já chegou bastante coisa sua. Amanhã tem mais espaço.':'Não deu pra mandar agora. O texto continua aí: tenta de novo daqui a pouco.'}
 b.disabled=false});
/* a página percebe sozinha */
if(!/^(localhost|127\.)/.test(location.hostname)||window.JARVIS_TESTE){
 const ja=new Set(),avisa=(tipo,ev)=>{const s=sig(tipo+JSON.stringify([ev.nome,ev.detalhe]).replace(/\d+/g,'#'));if(ja.has(s)||ja.size>=3)return;ja.add(s);manda({tipo,sig:s,...ev}).catch(()=>{})};
 const nosso=u=>!u||u.startsWith(location.origin);  // extensão do navegador quebrando não é problema do site
 addEventListener('error',e=>{if(e.message&&e.filename&&nosso(e.filename))avisa('erro',{onde:'site '+e.filename.split('/').pop().split('?')[0]+':'+e.lineno,detalhe:String(e.message).slice(0,300)})});
 addEventListener('unhandledrejection',e=>{const m=e.reason&&(e.reason.stack||e.reason.message);if(m&&m.includes(location.host))avisa('erro',{onde:'site (promessa)',detalhe:String(e.reason.message||m).slice(0,300)})});
 addEventListener('load',()=>setTimeout(()=>{const n=performance.getEntriesByType('navigation')[0];if(n&&n.loadEventEnd>15000)avisa('sinal',{nome:'site lento',detalhe:'mais de 15 s pra abrir'})},500));
 try{let t=0;const o=new PerformanceObserver(l=>{for(const e of l.getEntries())t+=Math.max(0,e.duration-50);if(t>6000){o.disconnect();avisa('sinal',{nome:'site travando',detalhe:'mais de 6 s travado'})}});o.observe({type:'longtask',buffered:true})}catch{}
}})();
