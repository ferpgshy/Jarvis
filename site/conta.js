/* Telas da conta: /entrar e /conta. Quem decide tudo é o servidor (api/conta); aqui só mostra e pergunta. */
(()=>{
const $=i=>document.getElementById(i),API='/api/conta/';
const MSG={cancelou:'Você cancelou no meio. Sem problema, é só tentar de novo.',expirou:'Demorou um pouco e a tentativa venceu. Tenta de novo.',muitas:'Foram tentativas demais. Espera uma hora e tenta de novo.',desligado:'Esse jeito de entrar não está funcionando agora.',email:'Esse e-mail tá incompleto. Confere e tenta de novo.',envio:'Não deu pra mandar o e-mail agora. Tenta daqui a pouco.',codigo:'Código errado. Confere os 6 números.',nome:'Escreve um nome.','codigo-pc':'Esse código não vale. Confere no launcher: são 6 letras e números, e ele vence em 10 minutos.','muitos-pcs':'Já são 10 PCs ligados. Desligue um pra ligar outro.',falhou:'Não deu agora. Tenta de novo daqui a pouco.'};
/* só um aviso neste navegador, pra barra das outras páginas dizer "Minha conta"; quem confere de verdade é o servidor */
const lembra=v=>{try{v?localStorage.setItem('jarvis-conta','1'):localStorage.removeItem('jarvis-conta')}catch{}};
const diz=e=>MSG[Object.hasOwn(MSG,e)?e:'falhou'];
async function pede(acao,corpo){let r;try{r=await fetch(API+acao,corpo?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(corpo)}:{})}catch{throw{erro:'falhou'}}
 const j=await r.json().catch(()=>({}));if(r.status===401)lembra(false);if(!r.ok)throw{status:r.status,erro:j.erro};if(acao==='eu')lembra(true);return j}
/* um clique por vez: trava o botão e mostra o erro no lugar certo */
async function com(b,onde,f){b.disabled=true;onde.className='volta';onde.textContent='';try{await f()}catch(e){if(e.status===401)return location.replace('/entrar/');onde.textContent=diz(e.erro)}finally{b.disabled=false}}

if($('passo-inicio')){
 const aviso=t=>{$('aviso').textContent=t;$('aviso').hidden=!t},q=new URLSearchParams(location.search).get('erro');
 if(q){aviso(diz(q));history.replaceState(null,'','/entrar/')}
 pede('meios').then(m=>{$('m-discord').hidden=!m.discord;$('m-google').hidden=!m.google;$('f-email').hidden=!m.email;if(!m.discord&&!m.google&&!m.email)aviso('A conta ainda não foi ligada. O Jarvis funciona sem ela.')}).catch(()=>aviso(diz('falhou')));
 pede('eu').then(()=>location.replace('/conta/')).catch(()=>{});
 let email='';const passo=n=>{for(const p of ['inicio','codigo'])$('passo-'+p).hidden=p!==n;$('voltar').hidden=n!=='codigo'};
 $('voltar').onclick=()=>{passo('inicio');$('email').focus()};
 $('f-email').onsubmit=e=>{e.preventDefault();const f=e.target;email=$('email').value.trim();
  com(f.querySelector('button'),f.querySelector('.volta'),async()=>{await pede('codigo',{email});$('pra-quem').textContent=email;$('codigo').value='';passo('codigo');$('codigo').focus()})};
 $('codigo').oninput=e=>{e.target.value=e.target.value.replace(/\D/g,'').slice(0,6)};
 $('f-codigo').onsubmit=e=>{e.preventDefault();const f=e.target;com(f.querySelector('button'),f.querySelector('.volta'),async()=>{await pede('confere',{email,codigo:$('codigo').value});location.replace('/conta/')})};
}

if($('conta')){
 const NOME={discord:'Discord',google:'Google',email:'e-mail'},mostra=u=>{$('ola').textContent=u.nome;$('nome').value=u.nome;
  $('resumo').textContent=[u.email,'entra com '+u.meios.map(m=>NOME[m]).join(' e '),'desde '+new Date(u.criada).toLocaleDateString('pt-BR')].filter(Boolean).join(' · ');$('abrindo').hidden=true;$('cara').hidden=$('tudo').hidden=false;if(location.hash==='#pc'){$('pc').scrollIntoView();$('cod-pc').focus({preventScroll:true})}};
 pede('eu').then(mostra).catch(e=>{if(e.status===401)location.replace('/entrar/');else $('abrindo').textContent=diz(e.erro)});
 $('f-nome').onsubmit=e=>{e.preventDefault();com(e.target.querySelector('button'),$('v-nome'),async()=>{mostra(await pede('nome',{nome:$('nome').value}));$('v-nome').className='volta ok';$('v-nome').textContent='Salvo.'})};
 /* os PCs ligados: a pessoa digita o código do launcher, vê de que PC ele é e só então confirma */
 const pcs=l=>{$('sem-pc').hidden=l.length>0;$('pcs').replaceChildren(...l.map(p=>{const d=document.createElement('div'),x=document.createElement('div'),n=document.createElement('b'),q=document.createElement('span'),b=document.createElement('button');d.className='item';n.textContent=p.nome;q.textContent='Ligado desde '+new Date(p.desde).toLocaleDateString('pt-BR');
  b.type='button';b.className='bt quieto';b.textContent='Desligar';b.setAttribute('aria-label','Desligar '+p.nome);b.onclick=()=>com(b,$('v-pc'),async()=>{pcs(await pede('pc-tira',{id:p.id}));$('v-pc').className='volta ok';$('v-pc').textContent='Desligado. O Jarvis desse PC continua funcionando, só sem a conta.'});x.append(n,q);d.append(x,b);return d}))};
 const lePcs=()=>pede('pcs').then(pcs).catch(()=>{});lePcs();const pergunta=v=>{$('certeza-pc').hidden=!v;$('novo-pc').hidden=v};let cod='';
 $('f-pc').onsubmit=e=>{e.preventDefault();cod=$('cod-pc').value;com(e.target.querySelector('button'),$('v-pc'),async()=>{$('nome-pc').textContent=(await pede('pc-ver',{codigo:cod})).pc;pergunta(true);$('pc-sim').focus()})};
 $('pc-nao').onclick=()=>{pergunta(false);$('cod-pc').value='';$('cod-pc').focus()};
 $('pc-sim').onclick=e=>com(e.target,$('v-pc'),async()=>{try{pcs(await pede('pc-ligar',{codigo:cod}))}finally{pergunta(false)}$('cod-pc').value='';$('v-pc').className='volta ok';$('v-pc').textContent='Pronto, PC ligado. O launcher percebe sozinho em alguns segundos.'});
 /* o que os PCs guardaram: aqui só vê e apaga, quem grava é o launcher */
 const GR={falas:['Apelidos e atalhos de voz','item','itens'],jogos:['Jogos','jogo','jogos'],aparencia:['Aparência','escolha','escolhas'],notas:['Anotações','anotação','anotações']};
 const guardado=l=>$('guardado').replaceChildren(...Object.keys(GR).map(g=>{const p=l.find(x=>x.grupo===g),d=document.createElement('div'),x=document.createElement('div'),n=document.createElement('b'),q=document.createElement('span'),b=document.createElement('button');d.className='item';n.textContent=GR[g][0];
  q.textContent=p?`${p.itens} ${GR[g][p.itens===1?1:2]} · veio de ${p.pc} em ${new Date(p.quando).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})}`:'Nada guardado.';x.append(n,q);d.append(x);
  if(p){b.type='button';b.className='bt quieto';b.textContent='Apagar da conta';b.setAttribute('aria-label','Apagar da conta: '+GR[g][0]);b.onclick=()=>com(b,$('v-guardado'),async()=>{guardado(await pede('guardado-apaga',{grupo:g}));$('v-guardado').className='volta ok';$('v-guardado').textContent='Apagado da conta. O que está nos seus PCs continua lá.'});d.append(b)}return d}));
 pede('guardado').then(guardado).catch(()=>{$('v-guardado').textContent='Não deu pra ver as configurações guardadas agora.'});
 const sai=(b,acao,corpo={})=>com(b,$('v-dados'),async()=>{await pede(acao,corpo);lembra(false);location.replace(acao==='sair'?'/':'/entrar/')});
 $('sair').onclick=e=>sai(e.target,'sair');$('sair-tudo').onclick=e=>sai(e.target,'sair-tudo');
 const abre=v=>{$('certeza').hidden=!v;$('apagar').setAttribute('aria-expanded',v)};
 $('apagar').onclick=()=>{abre($('certeza').hidden);if(!$('certeza').hidden)$('apagar-nao').focus()};$('apagar-nao').onclick=()=>{abre(false);$('apagar').focus()};
 $('apagar-sim').onclick=e=>sai(e.target,'apagar',{certeza:'apagar'});
}})();
