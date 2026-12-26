/* Telas da conta: /entrar e /conta. Quem decide tudo é o servidor (api/conta); aqui só mostra e pergunta. */
(()=>{
const $=i=>document.getElementById(i),API='/api/conta/';
const MSG={cancelou:'Você cancelou no meio. Sem problema, é só tentar de novo.',expirou:'Demorou um pouco e a tentativa venceu. Tenta de novo.',muitas:'Foram tentativas demais. Espera uma hora e tenta de novo.',desligado:'Esse jeito de entrar não está funcionando agora.',email:'Esse e-mail tá incompleto. Confere e tenta de novo.',envio:'Não deu pra mandar o e-mail agora. Tenta daqui a pouco.',codigo:'Código errado. Confere os 6 números.',nome:'Escreve um nome.','codigo-pc':'Esse código não vale. Confere no launcher: são 6 letras e números, e ele vence em 10 minutos.','muitos-pcs':'Já são 10 PCs ligados. Desligue um pra ligar outro.',falhou:'Não deu agora. Tenta de novo daqui a pouco.'};
/* só um aviso neste navegador, pra barra das outras páginas dizer "Minha conta"; quem confere de verdade é o servidor */
const lembra=v=>{try{v?localStorage.setItem('jarvis-conta','1'):localStorage.removeItem('jarvis-conta')}catch{}};
/* veio do Acesso remoto só pra entrar: depois volta pra ele. Só esse endereço vale */
const daVolta=()=>{try{const v=sessionStorage.getItem('volta');sessionStorage.removeItem('volta');return v==='/app/'?v:''}catch{return''}};
const diz=e=>MSG[MSG.hasOwnProperty(e)?e:'falhou'];
async function pede(acao,corpo){let r;try{r=await fetch(API+acao,corpo?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(corpo)}:{})}catch{throw{erro:'falhou'}}
 const j=await r.json().catch(()=>({}));if(r.status===401)lembra(false);if(!r.ok)throw{status:r.status,erro:j.erro};if(acao==='eu')lembra(true);return j}
/* um clique por vez: trava o botão e mostra o erro no lugar certo */
async function com(b,onde,f){b.disabled=true;onde.className='volta';onde.textContent='';try{await f()}catch(e){if(e.status===401)return location.replace('/entrar/');onde.textContent=diz(e.erro)}finally{b.disabled=false}}

const liga=()=>{
if($('passo-inicio')){
 const aviso=t=>{$('aviso').textContent=t;$('aviso').hidden=!t},q=new URLSearchParams(location.search).get('erro');
 if(q){aviso(diz(q));history.replaceState(null,'','/entrar/')}
 pede('meios').then(m=>{$('m-discord').hidden=!m.discord;$('m-google').hidden=!m.google;$('f-email').hidden=!m.email;if(!m.discord&&!m.google&&!m.email)aviso('A conta ainda não foi ligada. O Jarvis funciona sem ela.')}).catch(()=>aviso(diz('falhou')));
 pede('eu').then(()=>location.replace(daVolta()||'/conta/')).catch(()=>{});
 let email='';const passo=n=>{for(const p of ['inicio','codigo'])$('passo-'+p).hidden=p!==n;$('voltar').hidden=n!=='codigo'};
 $('voltar').onclick=()=>{passo('inicio');$('email').focus()};
 $('f-email').onsubmit=e=>{e.preventDefault();const f=e.target;email=$('email').value.trim();
  com(f.querySelector('button'),f.querySelector('.volta'),async()=>{await pede('codigo',{email});$('pra-quem').textContent=email;$('codigo').value='';passo('codigo');$('codigo').focus()})};
 $('codigo').oninput=e=>{e.target.value=e.target.value.replace(/\D/g,'').slice(0,6)};
 $('f-codigo').onsubmit=e=>{e.preventDefault();const f=e.target;com(f.querySelector('button'),f.querySelector('.volta'),async()=>{await pede('confere',{email,codigo:$('codigo').value});location.replace(daVolta()||'/conta/')})};
}

/* /conta: sem login, explica; com login, vira o painel. O texto que vem da conta entra sempre como texto, nunca como HTML */
if($('conta')){
 const raiz=document.documentElement.classList,NOME={discord:'Discord',google:'Google',email:'e-mail'},TITULO=$('titulo').textContent;
 const faz=(tag,classe,...dentro)=>{const e=document.createElement(tag);if(classe)e.className=classe;e.append(...dentro);return e};
 const botao=(classe,texto,rotulo,f)=>{const b=faz('button',classe,texto);b.type='button';b.setAttribute('aria-label',rotulo);b.onclick=()=>f(b);return b};
 const bom=(onde,t)=>{onde.className='volta ok';onde.textContent=t};
 const data=t=>new Date(t).toLocaleDateString('pt-BR'),hora=t=>new Date(t).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
 const tempo=t=>{const d=n=>new Date(n.getFullYear(),n.getMonth(),n.getDate()),n=Math.round((d(new Date())-d(new Date(t)))/864e5);return n<1?'hoje':n===1?'ontem':`há ${n} dias`};
 /* veio do launcher com um código: depois de entrar, a tela abre no lugar de digitar */
 const guardaVez=v=>{try{v?sessionStorage.setItem('jarvis-pc','1'):sessionStorage.removeItem('jarvis-pc')}catch{}},temVez=()=>{try{return!!sessionStorage.getItem('jarvis-pc')}catch{return false}};
 const recado=t=>{$('recado').textContent=t;$('recado').hidden=!t};
 const fora=t=>{raiz.remove('abrindo','dentro');$('titulo').textContent=TITULO;recado(t)};
 const mostra=u=>{raiz.remove('abrindo');raiz.add('dentro');recado('');$('titulo').textContent=`Fala, ${u.nome}.`;$('avatar').textContent=[...u.nome][0]?.toUpperCase()||'';$('nome').value=u.nome;
  $('resumo').textContent=[u.email,'Entra com '+u.meios.map(m=>NOME[m]).join(' e '),'Conta criada em '+data(u.criada)].filter(Boolean).join(' · ')};

 /* os PCs ligados: a pessoa digita o código do launcher, vê de que PC ele é e só então confirma */
 let PCS=[],GUARDADO={};
 const chat=p=>{const a=faz('a','btn','Abrir o chat');a.href='/app/?pc='+encodeURIComponent(p.id);a.setAttribute('aria-label','Abrir o chat de '+p.nome);return a};
 const pcs=l=>{PCS=l;$('n-pcs').textContent=`${l.length} de 10`;raiz.toggle('sem-pc',!l.length);$('pcs').replaceChildren(...l.map(p=>{
   const dele=l.filter(x=>x.nome===p.nome).length>1?[]:Object.keys(GR).filter(g=>GUARDADO[g]?.pc===p.nome).map(g=>GR[g].nome);  // dois PCs com o mesmo nome: não dá pra saber de qual veio
   return faz('div','card pc',faz('i','tela'),faz('h3','',p.nome),faz('p','',`Ligado ${tempo(p.desde)}, em ${data(p.desde)}`),faz('p','',dele.length?'Mandou pra conta: '+dele.join(', '):'Nada na conta veio dele.'),
    chat(p),botao('btn quieto','Desligar','Desligar '+p.nome,b=>com(b,$('v-pc'),async()=>{pcs(await pede('pc-tira',{id:p.id}));bom($('v-pc'),'Desligado. O Jarvis desse PC continua funcionando, só sem a conta.');$('cod-pc').focus({preventScroll:true})})))}))};
 const pergunta=v=>{$('certeza-pc').hidden=!v;$('novo-pc').hidden=v};let cod='';
 $('f-pc').onsubmit=e=>{e.preventDefault();cod=$('cod-pc').value;com(e.target.querySelector('button'),$('v-pc'),async()=>{$('nome-pc').textContent=(await pede('pc-ver',{codigo:cod})).pc;pergunta(true);$('pc-sim').focus()})};
 $('pc-nao').onclick=()=>{pergunta(false);$('cod-pc').value='';$('cod-pc').focus()};
 $('pc-sim').onclick=e=>com(e.target,$('v-pc'),async()=>{try{pcs(await pede('pc-ligar',{codigo:cod}))}finally{pergunta(false);$('cod-pc').focus({preventScroll:true})}$('cod-pc').value='';bom($('v-pc'),'Pronto, PC ligado. O launcher percebe sozinho em alguns segundos.')});

 /* o que os PCs guardaram: aqui só vê e apaga, quem grava é o launcher */
 const par=o=>Object.entries(o||{}),sim=b=>b?'Sim':'Não',maiu=t=>t?t[0].toUpperCase()+t.slice(1):'';
 const GR={
  falas:{nome:'Apelidos e atalhos de voz',n:['item','itens'],ganha:'Num PC novo voltam os nomes que você deu pros programas, as correções, os sites e as teclas.',perde:'Uma cópia deles fica na internet, na sua conta.',
   linhas:d=>[...par(d.apelidos).map(([a,b])=>[a,'abre '+b]),...par(d.correcoes).map(([a,b])=>[a,'vira '+b]),...par(d.sites),...(d.atalhos||[]).map(a=>[a.frase,a.teclas])]},
  jogos:{nome:'Jogos',n:['jogo','jogos'],ganha:'Os jogos que deixam a placa de vídeo só pra eles já vêm marcados.',perde:'O nome dos seus jogos fica na conta. As pastas não vão.',linhas:d=>(d.lista||[]).map(j=>[j.nome,j.ativo?'Placa só pra ele':'Sem marca'])},
  aparencia:{nome:'Aparência',n:['escolha','escolhas'],ganha:'O tema, o tamanho e o que aparece na ilha ficam iguais nos seus PCs.',perde:'Nada. São só essas 5 escolhas de visual.',
   linhas:d=>[['Tema',d.tema==='auto'?'Igual ao Windows':maiu(d.tema)],['Tamanho da ilha',maiu(d.tamanho)],['Ilha na tela',sim(d.ilha)],['Música tocando',sim(d.musica)],['Por cima de jogos',sim(d.em_jogo)]]},
  notas:{nome:'Anotações',n:['anotação','anotações'],ganha:'O que você pediu pra ele anotar não se perde se trocar de PC.',perde:'O texto fica na internet. Com isso ligado, não anote senha.',fechado:true,linhas:d=>(d.notas||[]).map(n=>[n.texto,isNaN(new Date(n.quando))?'':hora(n.quando)]).reverse()}};
 const tabela=l=>faz('ul','linhas',...l.map(([a,b])=>faz('li','',faz('span','',a),faz('span','',b))));
 const guardado=r=>{GUARDADO=r;const tem=Object.keys(GR).filter(g=>r[g]);$('n-guardado').textContent=`${tem.length} de ${Object.keys(GR).length}`;
  $('guardado').replaceChildren(...Object.entries(GR).map(([g,G])=>{const x=r[g],c=faz('div','card grupo',faz('h3','',G.nome));
   if(!x){c.append(faz('p','','Nada guardado. A chave fica no launcher, em Conta.'),faz('p','gp',faz('i','','Ganha'),G.ganha),faz('p','gp',faz('i','','Perde'),G.perde));return c}
   const l=G.linhas(x.dados),v=G.fechado?0:l.length>7?6:l.length;c.append(faz('p','',`${l.length} ${G.n[l.length===1?0:1]} · veio de ${x.pc} em ${hora(x.quando)}`),tabela(l.slice(0,v)));
   if(l.length>v)c.append(faz('details','',faz('summary','',v?`Ver ${l.length-v===1?'mais 1':`os outros ${l.length-v}`}`:'Mostrar'),tabela(l.slice(v))));
   c.append(botao('btn quieto','Apagar da conta','Apagar da conta: '+G.nome,b=>com(b,$('v-guardado'),async()=>{const fica=new Set((await pede('guardado-apaga',{grupo:g})).map(y=>y.grupo));guardado(Object.fromEntries(Object.entries(GUARDADO).filter(([k])=>fica.has(k))));pcs(PCS);bom($('v-guardado'),`${G.nome}: apagado da conta. O que está nos seus PCs continua lá.`)})));return c}))};

 $('f-nome').onsubmit=e=>{e.preventDefault();com(e.target.querySelector('button'),$('v-nome'),async()=>{mostra(await pede('nome',{nome:$('nome').value}));bom($('v-nome'),'Salvo.')})};
 const sai=(b,acao,corpo={})=>com(b,acao==='sair'?$('v-sair'):$('v-dados'),async()=>{await pede(acao,corpo);lembra(false);try{localStorage.removeItem('rascunhos');await new Promise(f=>{const r=indexedDB.deleteDatabase('jarvis-ponte');r.onsuccess=r.onerror=r.onblocked=f;setTimeout(f,1500)})}catch{}location.replace(acao==='sair'?'/':'/entrar/')});
 $('sair').onclick=e=>sai(e.target,'sair');$('sair-tudo').onclick=e=>sai(e.target,'sair-tudo');
 const abre=v=>{$('certeza').hidden=!v;$('apagar').setAttribute('aria-expanded',v)};
 $('apagar').onclick=()=>{abre($('certeza').hidden);if(!$('certeza').hidden)$('apagar-nao').focus()};$('apagar-nao').onclick=()=>{abre(false);$('apagar').focus()};
 $('apagar-sim').onclick=e=>sai(e.target,'apagar',{certeza:'apagar'});

 const doLauncher=location.hash==='#pc'||temVez();
 pede('eu').then(async u=>{const v=!doLauncher&&daVolta();if(v)return location.replace(v);mostra(u);if(doLauncher){guardaVez(false);$('pc').scrollIntoView({behavior:'instant'});$('cod-pc').focus({preventScroll:true})}
  try{const d=await pede('dados');GUARDADO=d.configuracoes_guardadas;pcs(d.pcs_ligados);guardado(GUARDADO);$('n-nav').textContent=d.navegadores_que_entraram_nos_ultimos_30_dias}
  catch{$('v-pc').textContent='Não deu pra ver os seus PCs agora. Recarregue a página daqui a pouco.';$('v-guardado').textContent='Não deu pra ver as configurações guardadas agora.';for(const n of ['n-pcs','n-guardado','n-nav'])$(n).textContent='?'}
 }).catch(e=>{if(e.status!==401)return fora('A conta não respondeu agora. Recarregue a página daqui a pouco.');if(doLauncher)guardaVez(true);fora(doLauncher?'Tem um código do launcher? Entre primeiro. Depois a tela já abre no lugar de digitar ele.':'')});
}};
/* na /conta este arquivo vem no começo: quem já entrou neste navegador não vê a página de fora piscar */
try{if(localStorage.getItem('jarvis-conta'))document.documentElement.classList.add('abrindo')}catch{}
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',liga):liga()})();
