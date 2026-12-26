'use strict';
// O que só existe na versão web: entrar, escolher o PC, permitir este navegador, a faixa que mostra como está o PC, e a explicação de como funciona.
(() => {
  const P = PONTE, L = P.L, porta = document.querySelector('#porta'), faixa = document.querySelector('#faixa'), dlg = document.querySelector('#longe');
  const e = P.e;
  const D = { pcs: [], pc: null, info: null, aberto: false, versoes: [], convite: null, desde: 0, tenta: 0 };
  const bt = (t, f, cls = 'forte') => e('button.' + cls, { type: 'button', onclick: f }, t);
  const tela = (t, p, ...mais) => { porta.hidden = false; porta.replaceChildren(e('.caixa', null, e('img', { src: '/icone.svg', width: 56, height: 56, alt: '' }), e('h1', null, t), p ? e('p', null, p) : null, ...mais)); };
  const passos = (...ps) => e('ol.passos', null, ps.map((x) => e('li', null, x)));
  const eu = () => { const u = navigator.userAgent, n = /Edg\//.test(u) ? 'Edge' : /OPR\//.test(u) ? 'Opera' : /Firefox|FxiOS/.test(u) ? 'Firefox' : /SamsungBrowser/.test(u) ? 'Samsung Internet' : /Chrome|CriOS/.test(u) ? 'Chrome' : /Safari/.test(u) ? 'Safari' : 'Navegador', o = /iPhone/.test(u) ? 'no iPhone' : /iPad/.test(u) || /Macintosh/.test(u) && navigator.maxTouchPoints > 1 ? 'no iPad' : /Android/.test(u) ? 'no Android' : /Windows/.test(u) ? 'no Windows' : /Macintosh/.test(u) ? 'no Mac' : /Linux|CrOS/.test(u) ? 'no Linux' : ''; return (n + ' ' + o).trim(); };
  const lembra = { le: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, poe: (k, v) => { try { localStorage.setItem(k, v); } catch { /* sem espaço ou janela anônima */ } } };

  // ---------- chegar até o PC ----------
  async function comeca() {
    if (!window.isSecureContext || !crypto?.subtle || !window.indexedDB || !window.CompressionStream || !window.DecompressionStream || !window.TextDecoderStream) { tela('Este navegador é antigo demais', 'Pra falar com o seu PC com segurança, o chat precisa de um navegador atualizado. Atualiza ele, ou abre no Chrome, no Edge, no Firefox ou no Safari de hoje.'); return; }
    const m = /^#l=([\w-]{4,40})\.([\w-]{22})\.([\w-]{22})$/.exec(location.hash) || /^#l=([\w-]{4,40})\.([\w-]{22})\.([\w-]{22})$/.exec(sessionStorage.getItem('convite') || ''); if (location.hash.startsWith('#l=')) history.replaceState(null, '', '/app/');  // o segredo do convite sai do endereço na hora
    let r; try { r = await P.real('/api/conta/pcs', { cache: 'no-store' }); } catch { semNet(); return; }
    if (r.status === 401) { sessionStorage.setItem('volta', '/app/'); if (m) sessionStorage.setItem('convite', m[0]); tela('Entra na sua conta', 'O Acesso remoto é a tela do Jarvis que está no seu PC. Entra com a mesma conta que você ligou nele.', bt('Entrar', () => location.assign('/entrar/')), como()); return; }
    if (!r.ok) { tela('O site não respondeu direito', 'Espera um pouco e tenta de novo.', bt('Tentar de novo', () => location.reload())); return; }
    sessionStorage.removeItem('convite'); D.pcs = await r.json(); D.versoes = await P.real('/app/versoes.json', { cache: 'no-store' }).then((x) => x.json()).catch(() => []);
    if (!D.pcs.length) { tela('Falta ligar o seu PC', 'O Acesso remoto conversa com o Jarvis do seu PC, e a sua conta ainda não tem nenhum.', passos('No PC, abre o Jarvis e entra em Conta.', 'Clica em ligar e confere o código aqui no site.', 'Volta aqui: o PC aparece sozinho.'), e('.botl', null, bt('Ver a minha conta', () => location.assign('/conta/')), bt('Ainda não tenho o Jarvis', () => location.assign('/baixar/'), 'cinza')), como()); return; }
    if (m) { const p = D.pcs.find((x) => x.id === m[1]); if (p) { P.escolhe({ ...p }); await convite(m); return; } tela('Esse convite é de outra conta', 'O QR foi feito num PC que não está ligado na conta que entrou aqui. Confere se é a mesma conta dos dois lados.', bt('Ver a minha conta', () => location.assign('/conta/'))); return; }
    const ult = new URLSearchParams(location.search).get('pc') || lembra.le('jarvis-pc'), p = D.pcs.find((x) => x.id === ult) || (D.pcs.length === 1 ? D.pcs[0] : null); if (p) await vaiPro(p); else escolhePC();
  }
  function semNet() { tela('Você está sem internet', 'Assim que a conexão voltar, eu sigo sozinho.'); addEventListener('online', () => comeca(), { once: true }); }
  function escolhePC() { tela('Qual PC?', 'Cada um tem as próprias conversas, arquivos e IA.', e('.pcs', null, D.pcs.map((p) => e('button.pc', { type: 'button', onclick: () => trocaPC(p) }, e('b', null, p.nome), e('small', null, 'ligado na conta em ' + new Date(p.desde).toLocaleDateString('pt-BR')))))); }
  function trocaPC(p) { if (lembra.le('jarvis-pc') !== p.id) { try { localStorage.removeItem('rascunhos'); } catch { /* nada guardado */ } } lembra.poe('jarvis-pc', p.id); if (D.aberto) { location.assign('/app/?pc=' + encodeURIComponent(p.id)); return; } vaiPro(p); }
  async function vaiPro(p) {
    lembra.poe('jarvis-pc', p.id); P.escolhe({ ...p }); if (!await P.guardado(p.id).catch(() => null)) { novo(); return; }
    tela('Chamando ' + p.nome, 'Falando com o seu PC.', e('.gira')); try { await P.liga(); await abreChat(); } catch { mostra(); }
  }
  /** Cada estado que impede o chat de abrir, dito com todas as letras. */
  function mostra() {
    const p = L.pc || {}, s = L.estado; if (D.aberto) { pintaFaixa(); return; } const outro = D.pcs.length > 1 ? bt('Escolher outro PC', escolhePC, 'cinza') : null;
    if (s === 'novo') { novo(); return; } if (s === 'entre') { location.reload(); return; } if (s === 'ligando' || s === 'ligada' || s === 'entrando') return;
    if (s === 'trocou') { tela('Não reconheci esse PC', 'Quem respondeu não provou que é o mesmo Jarvis que você permitiu, então não mandei nada. Tenta de novo primeiro. Se você reinstalou o Jarvis ou ligou a conta outra vez, aí sim precisa permitir este navegador de novo.', bt('Tentar de novo', () => location.reload()), bt('Permitir de novo', novo), outro); return; }
    if (s === 'sempc') { tela('Esse PC saiu da sua conta', 'Liga ele de novo na tela Conta do Jarvis, no PC.', bt('Ver a minha conta', () => location.assign('/conta/'))); return; }
    if (s === 'cheio') { tela('O Acesso remoto descansa até amanhã', 'O caminho entre o site e os PCs tem um limite por dia, e o de hoje acabou. No PC, o chat continua funcionando igual, sem limite nenhum.', bt('Tentar de novo', () => vaiPro(p)), como()); return; }
    if (s === 'fora') { tela('O Acesso remoto está desligado agora', 'É uma pausa nossa, não é o seu PC. Lá, o chat continua funcionando normal.', bt('Tentar de novo', () => vaiPro(p))); return; }
    if (!navigator.onLine) { semNet(); return; }
    tela(p.nome + ' não respondeu', 'O Acesso remoto só funciona com o seu PC ligado, porque é ele que pensa e responde. Eu fico tentando sozinho.', passos('O PC está ligado e acordado? Suspenso ou hibernando, ele não atende.', 'O Jarvis está aberto? O ícone dele fica perto do relógio.', 'Ele está com internet?', 'O Jarvis de lá é a versão 2.7.5 ou mais nova? Antes disso ele não sabe falar com o site.', 'No PC, em Acesso remoto, a chave está ligada?'), e('.botl', null, bt('Tentar agora', () => vaiPro(p)), outro), como());
    clearTimeout(D.tenta); D.tenta = setTimeout(() => { if (!D.aberto && L.estado === 'desligado' && !document.hidden) vaiPro(p); }, 25000);
  }

  // ---------- permitir este navegador ----------
  function novo() {
    const p = L.pc; tela('Permitir este navegador', p.nome + ' ainda não conhece este navegador. É uma vez só, e quem decide é você, na frente do PC.', bt('Pedir pra entrar', numero), e('p.ou', null, 'Ou clica em Acesso remoto, na janela do Jarvis no PC, e lê o QR com a câmera do celular.'), D.pcs.length > 1 ? bt('Escolher outro PC', escolhePC, 'cinza') : null, como());
  }
  const DEU = { nao: ['O PC disse não', 'Alguém clicou em Não permitir lá.'], ocupado: ['Tem outro pedido na frente', 'Responde o que está na tela do PC e tenta de novo.'], espera: ['Pedidos demais', 'O PC parou de aceitar pedidos por um tempo, pra ninguém ficar insistindo. Usa o QR do PC, ou espera meia hora.'], convite: ['Esse convite venceu', 'O QR vale por 5 minutos e só uma vez. Gera outro no PC.'], mexeram: ['Alguma coisa mexeu no caminho', 'A resposta não bateu com a do seu PC, então eu parei. Tenta de novo em outra rede.'] };
  function naoDeu(x) { const [t, d] = DEU[x.erro] || ['O pedido venceu', 'Ninguém respondeu no PC a tempo.']; if (['desligado', 'cheio', 'fora', 'sempc'].includes(L.estado) && !DEU[x.erro]) { mostra(); return; } tela(t, d, bt('Tentar de novo', novo), como()); }
  async function numero() {
    tela('Chamando ' + L.pc.nome, 'Falando com o seu PC.', e('.gira'));
    try {
      let certo; const viu = new Promise((r) => { certo = r; }); const g = await P.pares(eu(), (n) => { const b = bt('É o mesmo número', () => { b.disabled = true; b.textContent = 'Falta permitir no PC'; certo(); }); tela('Olha a tela do PC', 'A janela do Jarvis abriu lá com um número. Só permite se for igual a este:', e('output.numero', { 'aria-label': n.split('').join(' ') }, n.slice(0, 3), e('i'), n.slice(3)), b, e('p.ou', null, 'Números diferentes? Clica em Não permitir no PC e não continua.')); });
      if (!porta.querySelector('button:disabled')) { porta.querySelector('.ou').textContent = 'O PC já permitiu. Falta você confirmar que o número era igual nas duas telas.'; } await viu; await entra(g);
    } catch (x) { naoDeu(x); }
  }
  async function convite(m) { tela('Entrando pelo convite', 'Conferindo com o seu PC.', e('.gira')); try { await entra(await P.peloConvite(eu(), [m[0], m[2], m[3]])); } catch (x) { naoDeu(x); } }
  async function entra(g) { await P.guarda(g); navigator.storage?.persist?.().catch(() => 0); await vaiPro(L.pc); }

  // ---------- a janela do chat, na mesma versão do PC ----------
  const num = (v) => String(v).split('.').reduce((n, x) => n * 100 + +x, 0), seguro = window.trustedTypes?.createPolicy('jarvis', { createScriptURL: (u) => { if (!/^\/app\/\d+\.\d+\.\d+\/[a-z]+\.js$/.test(u)) throw new TypeError('não'); return u; } }) || { createScriptURL: (u) => u };
  async function abreChat() {
    if (D.aberto) { pintaFaixa(); return; } const v = D.versoes.filter((x) => num(x.v) <= num(L.pc.versao)).sort((a, b) => num(b.v) - num(a.v))[0]; if (!v) { tela('O site ainda não tem essa versão', 'O Jarvis do seu PC está na ' + L.pc.versao + ', e a tela dela chega aqui em alguns minutos.', bt('Tentar de novo', () => location.reload())); return; }
    D.aberto = true; document.title = 'Chat do Jarvis'; const folha = e('link', { rel: 'stylesheet', href: `/app/${v.v}/chat.css` }); await new Promise((r) => { folha.onload = folha.onerror = r; document.head.insertBefore(folha, document.querySelector('link[href="/app/app.css"]')); });
    porta.remove(); document.body.classList.add('chat'); document.body.insertBefore(e('div', { id: 'tudo' }, e('nav', { id: 'lado', 'aria-label': 'Conversas' }), e('main', { id: 'meio' }), e('aside', { id: 'fontes', 'aria-label': 'Fontes da resposta', hidden: true }), e('aside', { id: 'code', 'aria-label': 'Prévia, mudanças e arquivos', hidden: true })), dlg);
    document.body.append(e('div', { id: 'solta', hidden: true }, 'Solta aqui que eu leio'), e('div', { id: 'aviso', role: 'status', 'aria-live': 'polite' }), e('dialog', { id: 'janelinha' })); P.instala(); faixa.hidden = false; pintaFaixa(); let foi; P.carregou = new Promise((r) => { foi = r; });
    for (const n of v.js) await new Promise((ok, ruim) => { const s = document.createElement('script'); s.src = seguro.createScriptURL(`/app/${v.v}/${n}.js`); s.onload = ok; s.onerror = ruim; document.body.append(s); }).catch(() => 0);
    if (innerWidth < 700 && typeof C === 'object') C.tam = 'cel'; foi();
    info().then(() => { if (!lembra.le('jarvis-web-viu')) { lembra.poe('jarvis-web-viu', '1'); painel('como'); } }).catch(() => 0);
  }

  // ---------- a faixa: sempre à vista, porque tudo aqui depende do PC ----------
  async function info(mede) { const r = await P.vai('pc', mede ? { mede: '1' } : {}, 'GET'); if (!r.ok) throw new Error('pc'); D.info = await r.json(); D.info.ida = L.ida; pintaFaixa(); if (dlg.open && D.aba) painel(D.aba); return D.info; }
  const DIZ = { ligada: 'ligado', ligando: 'ligando', desligado: 'não responde', cheio: 'limite do dia', fora: 'site em pausa', novo: 'precisa permitir', trocou: 'precisa permitir', sempc: 'saiu da conta', entre: 'entra de novo' };
  const aviso = () => {
    const i = D.info, o = L.pulso?.onde, s = L.estado; if (s === 'desligado') return ['ruim', 'Seu PC parou de responder. Se ele dormiu, desligou ou ficou sem internet, o chat volta quando ele voltar.']; if (s === 'cheio') return ['ruim', 'O limite do dia entre o site e os PCs acabou. No PC o chat continua normal.']; if (s === 'fora') return ['ruim', 'O Acesso remoto está em pausa. No PC ele continua normal.']; if (['novo', 'trocou'].includes(s)) return ['ruim', 'Este navegador não está mais permitido no PC. Recarrega a página pra pedir de novo.'];
    if (o && !o.ia) return ['', 'A IA está desligada no seu PC. Liga ela no launcher, na tela IA.']; if (o?.jogo) return ['', 'Tem um jogo aberto no PC: a IA está no processador e responde mais devagar.'];
    if (i?.bateria?.tem && !i.bateria.tomada && i.bateria.pct <= 25) return ['', 'O PC está com ' + i.bateria.pct + '% de bateria e fora da tomada. Se ele desligar, o chat para.']; if (i?.internet?.sobe && i.internet.sobe < 2) return ['', 'A internet do PC está lenta pra enviar (' + n1(i.internet.sobe) + ' Mb/s). As respostas podem chegar aos poucos.']; return null;
  };
  const n1 = (x) => (x == null ? '?' : x >= 20 ? String(Math.round(x)) : String(x).replace('.', ','));
  function pintaFaixa() {
    if (!D.aberto) return; const s = L.estado, i = D.info, a = aviso(), o = L.pulso?.onde; faixa.dataset.e = s === 'ligada' ? 'bom' : s === 'ligando' ? 'meio' : 'ruim';
    const ficha = [o?.ia !== false && i?.ia?.nome ? i.ia.nome + (o && o.lugar === 'gpu' ? ' na placa' : ' no processador') : null, L.ida ? 'responde em ' + (L.ida < 1000 ? L.ida + ' ms' : n1(Math.round(L.ida / 100) / 10) + ' s') : null, i?.internet?.sobe ? 'envia ' + n1(i.internet.sobe) + ' Mb/s' : null, i?.pecas?.placa ? i.pecas.placa.replace(/^(?:NVIDIA |AMD |Intel\(R\) )/, '') : null].filter(Boolean);
    faixa.replaceChildren(e('button.meupc', { type: 'button', onclick: () => painel('pc'), title: 'Tudo aqui roda no seu PC. Clica pra ver como ele está.' }, e('i'), e('span.quem', null, e('b', null, L.pc.nome), e('em', null, DIZ[s] || s)), e('span.fichas', null, ficha.join('  ·  '))), e('button.comoe', { type: 'button', onclick: () => painel('como') }, 'Como funciona'), a ? e('p.' + (a[0] || 'nota'), { role: 'status' }, a[1], s === 'desligado' ? e('button', { type: 'button', onclick: () => P.liga().then(() => info()).catch(() => 0) }, 'Tentar agora') : null) : '');
    document.documentElement.style.setProperty('--faixa', faixa.offsetHeight + 'px');
  }
  const linha = (n, v, x) => (v ? e('div', null, e('dt', null, n), e('dd', null, v, x ? e('small', null, x) : null)) : null), barra = (p) => { const b = e('span.medida', { role: 'img', 'aria-label': Math.round(p) + '%' }, e('i')); b.firstChild.style.width = Math.max(2, Math.min(100, p)) + '%'; return b; };
  function painel(aba) {
    D.aba = aba; const i = D.info, abas = e('.abasl', { role: 'tablist' }, [['pc', 'Seu PC'], ['como', 'Como funciona']].map(([k, t]) => e('button', { type: 'button', role: 'tab', 'aria-selected': String(k === aba), onclick: () => painel(k) }, t))), x = e('button.fechal', { type: 'button', 'aria-label': 'Fechar', onclick: () => dlg.close() }, '×');
    dlg.replaceChildren(e('.cabl2', null, e('h2', { id: 'longe-t' }, aba === 'pc' ? L.pc.nome : 'Como o Acesso remoto funciona'), x), abas, aba === 'pc' ? doPC(i) : explica()); if (!dlg.open) dlg.showModal(); if (aba === 'pc' && (!i || Date.now() - D.viu > 20000)) { D.viu = Date.now(); info().catch(() => 0); }
  }
  function doPC(i) {
    if (!i) return e('p', null, L.estado === 'ligada' ? 'Perguntando pro seu PC.' : 'O PC não está respondendo, então não dá pra ver como ele está.'); const p = i.pecas, n = i.agora, t = i.internet, ia = i.ia, gb = (v) => n1(v) + ' GB';
    return e('.pcp', null, e('p.lead', null, L.estado === 'ligada' ? 'É este PC que pensa, responde e mexe nos arquivos. Este aparelho é só a tela.' : 'O PC não está respondendo agora. Isto é como ele estava da última vez.'),
      e('dl', null, linha('IA', ia.ligada ? ia.nome : 'Desligada', ia.ligada ? (ia.onde === 'gpu' ? 'na placa de vídeo, o jeito rápido' : ia.jogo ? 'no processador, porque tem um jogo aberto' : 'no processador, mais devagar') : 'liga no launcher, na tela IA'), linha('Placa de vídeo', p.placa || 'Só a do processador', p.vram ? p.vram + ' GB de memória' : ''), linha('Processador', p.processador.replace(/\s+\d+-Core Processor|\(R\)|\(TM\)|CPU @.*$/g, ''), p.nucleos + ' núcleos'), linha('Memória RAM', p.ram + ' GB'), linha('Sistema', p.windows, 'Jarvis ' + i.versao), i.bateria.tem ? linha('Bateria', i.bateria.pct + '%', i.bateria.tomada ? 'na tomada' : 'fora da tomada: se acabar, o chat para') : null),
      e('h3', null, 'Agora'), e('.usos', null, [['Processador', n.cpu, n.cpu + '%'], ['Memória', n.ram / p.ram * 100, gb(n.ram) + ' de ' + p.ram], n.placa != null ? ['Placa', n.placa, n.placa + '%'] : null, n.vram != null && p.vram ? ['Memória da placa', n.vram / p.vram * 100, gb(n.vram) + ' de ' + p.vram] : null].filter(Boolean).map(([a, b, c]) => e('div', null, e('span', null, a), e('b', null, c), barra(b)))),
      e('h3', null, 'Internet do PC'), e('.usos.net', null, [['Baixa', t.desce, 'Mb/s'], ['Envia', t.sobe, 'Mb/s'], ['Vai e volta até você', L.ida, 'ms']].map(([a, b, u]) => e('div', null, e('span', null, a), e('b', null, b ? n1(b) + ' ' + u : 'medindo')))), e('p.sub', null, t.erro || 'As respostas saem do PC, então o que mais conta é o Envia. ' + (t.por ? 'Ele está no ' + t.por + '.' : ''), t.quando ? ' Medido às ' + new Date(t.quando * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) + '.' : ''),
      e('.botl', null, bt('Medir de novo', async (ev) => { const b = ev.target; b.disabled = true; b.textContent = 'Medindo'; await info(true).catch(() => 0); painel('pc'); }, 'cinza'), D.pcs.length > 1 ? bt('Trocar de PC', () => { dlg.replaceChildren(e('h2', { id: 'longe-t' }, 'Qual PC?'), e('.pcs', null, D.pcs.map((q) => e('button.pc', { type: 'button', onclick: () => trocaPC(q) }, e('b', null, q.nome), q.id === L.pc.id ? e('small', null, 'é este') : null)))); }, 'cinza') : null, bt('Tirar este navegador', sai, 'perigo')));
  }
  function sai() { dlg.replaceChildren(e('h2', { id: 'longe-t' }, 'Tirar este navegador?'), e('p', null, 'Ele deixa de ter acesso ao seu PC na hora. Pra voltar, você permite de novo na frente dele. As conversas continuam no PC.'), e('.botl', null, bt('Cancelar', () => painel('pc'), 'cinza'), bt('Tirar', async () => { await P.sai(); location.assign('/conta/'); }, 'perigo'))); }
  const COMO = [['Quem trabalha é o seu PC', 'A IA, as conversas, os arquivos e os projetos ficam nele. O site é só a tela e o teclado, de qualquer lugar.'], ['Ele precisa estar ligado', 'Com o PC ligado, acordado, com internet e o Jarvis aberto, funciona. Desligou, suspendeu ou caiu a internet de lá, o Acesso remoto para até ele voltar.'], ['A velocidade é a do seu PC', 'Resposta rápida depende da placa de vídeo dele, e não deste aparelho. Com um jogo aberto, a IA vai pro processador e fica mais lenta.'], ['Os dois são o mesmo chat', 'O que você faz aqui aparece lá na hora, e o que acontece lá aparece aqui. Se este aparelho perder a internet no meio, o PC continua, e a resposta aparece quando você voltar.'], ['O site não lê nada', 'Tudo sai daqui cifrado e só abre no seu PC. O site carrega os pedaços fechados e não guarda conversa nenhuma.'], ['Quem usa este navegador manda no PC', 'Ele pode pedir as mesmas coisas que você pede lá, inclusive mexer em arquivos. Em aparelho dos outros, tira o acesso quando terminar.'], ['O que muda daqui', 'O microfone e a voz são os deste aparelho. Arquivo vai até 12 MB. A prévia do Code é uma imagem viva da página: dá pra tocar, escrever e rolar. Ligar a extensão do Chrome e abrir pasta no Windows, só lá.'], ['Tem um limite por dia', 'O caminho entre o site e os PCs é de graça e tem um teto diário, dividido entre todo mundo que usa. No PC não tem limite nenhum.']];
  function explica() { return e('.como', null, COMO.map(([t, x]) => e('div', null, e('b', null, t), e('p', null, x)))); }
  const como = () => e('details.comoc', { open: innerWidth >= 1080 }, e('summary', null, 'Como funciona o Acesso remoto'), explica());

  addEventListener('ponte', () => { if (!L.pc) return; const fora = ['novo', 'trocou', 'sempc', 'entre'].includes(L.estado); if (fora) try { localStorage.removeItem('rascunhos'); } catch { /* sem espaço */ } if (D.aberto && fora) { location.replace('/app/?pc=' + L.pc.id); return; }  // tirado no PC, ou saiu da conta: a conversa não fica na tela de quem não pode mais
    if (D.aberto) { pintaFaixa(); if (L.estado === 'ligada' && (!D.info || Date.now() - D.desde > 180000)) { D.desde = Date.now(); info().catch(() => 0); } } else if (!['ligando', 'ligada', 'entrando', 'novo'].includes(L.estado) && !porta.querySelector('.numero')) mostra(); });
  setInterval(() => { if (D.aberto) pintaFaixa(); }, 4000); addEventListener('resize', () => D.aberto && pintaFaixa()); dlg.addEventListener('close', () => { D.aba = null; }); dlg.addEventListener('click', (ev) => { if (ev.target === dlg) dlg.close(); });
  P.painel = painel; P.dados = D; comeca();
})();
