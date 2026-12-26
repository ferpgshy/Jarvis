'use strict';
// Imagem e vídeo que o Jarvis cria: a tela enquanto ela se forma, o resultado na conversa e o gerador pra baixar (ou tirar) do PC.
Object.assign(I, { quadro: 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15.500 9h.01', filme: 'M4 6h16v12H4zM10 9.500v5l4.500-2.500z', varinha: 'M5 19L15 9M17 3v4M15 5h4M20 11v3M18.500 12.500h3M9 4v2M8 5h2', toca: 'M8 5.500v13l11-6.500z' });
const giga = (b) => (b / 1e9).toFixed(1).replace('.', ',') + ' GB';
const _clipes = new Map();  // o vídeo já trazido: redesenhar a conversa não baixa de novo
function clipe(id) { if (!_clipes.has(id)) { const p = fetch('/api/imagem?id=' + id).then(async (r) => { if (!r.ok) throw new Error('Esse vídeo não está mais guardado.'); return URL.createObjectURL(await r.blob()); }); p.catch(() => _clipes.delete(id)); _clipes.set(id, p); if (_clipes.size > 12) { const [k, v] = _clipes.entries().next().value; _clipes.delete(k); v.then(URL.revokeObjectURL, () => 0); } } return _clipes.get(id); }

/** Um botão embaixo da imagem vale como escrever o pedido. Se não é a última que ele criou, ela vai junto pra ele saber qual é. */
function pedeDela(x, texto) {
  if (S.ocupado) { avisa('Espera esta terminar.'); return; } const t = $('#msg'); if (!t) return; const ultimas = [...S.conv.mensagens].reverse().find((m) => m.papel === 'jarvis')?.extra?.midia || [], so = ultimas.length === 1 && ultimas[0].id === x.id;
  if (!so) usaFoto({ id: idFoto(x.tipo === 'VID' ? x.capa : x.id), nome: x.nome, url: '/api/imagem?id=' + idFoto(x.tipo === 'VID' ? x.capa : x.id) }); t.value = texto; if (texto) envia(); else { cresce(t); t.focus(); t.placeholder = 'O que muda? Ex.: agora de noite, sem o chapéu, em aquarela'; pintaVai(); }
}
function peca(x, viva) {
  const v = x.tipo === 'VID', id = idFoto(x.id), f = { id, nome: x.nome, url: '/api/imagem?id=' + id }, b = (i, t, fn, dica) => h('button.cinza', { type: 'button', title: dica || t, onclick: fn }, ic(i, 17), t), lado_ = h('.quad'), caixa = h('.criada' + (x.h > x.w ? '.alta' : x.w > x.h ? '.larga' : ''), null, lado_);
  lado_.style.aspectRatio = x.w + ' / ' + x.h;
  if (v) {
    const toca = h('button.tocar', { type: 'button', 'aria-label': 'Ver o vídeo: ' + x.nome }, x.capa ? h('img', { src: '/api/imagem?id=' + idFoto(x.capa), alt: '', draggable: 'false', onerror: (e) => e.target.remove() }) : null, h('span', null, ic('toca', 34)));
    const abre_ = async () => { toca.classList.add('vindo'); try { const u = await clipe(id), n = h('video', { controls: true, loop: true, playsInline: true, 'aria-label': x.nome }); n.muted = true; n.src = u; toca.replaceWith(n); await n.play().catch(() => 0); } catch (e) { toca.classList.remove('vindo'); avisa(e instanceof TypeError ? 'O Jarvis não respondeu. Ele está aberto?' : e.message); } };
    toca.addEventListener('click', abre_); lado_.append(toca); if (viva) abre_();
    caixa.append(h('.criadab', null, h('span', null, x.nome), b('atualiza', 'Outro', () => pedeDela(x, 'Faz outro'), 'Criar outro vídeo com a mesma ideia'), b('lapis', 'Mudar', () => pedeDela(x, ''), 'Dizer o que muda'), b('baixa', 'Salvar', () => salvaFoto(f), 'Salvar em Downloads'))); return caixa;
  }
  f.abre = () => veFoto([f]); lado_.append(h('button.abref', { type: 'button', 'aria-label': 'Abrir grande: ' + x.nome, onclick: f.abre }, h('img', { src: f.url, alt: x.nome, draggable: 'false' }))); marcaFoto(lado_, f);
  caixa.append(h('.criadab', null, h('span', null, x.nome), b('atualiza', 'Outra', () => pedeDela(x, 'Faz outra'), 'Criar outra com a mesma ideia'), b('lapis', 'Mudar', () => pedeDela(x, ''), 'Dizer o que muda'), b('filme', 'Animar', () => pedeDela(x, 'Anima essa imagem'), 'Virar um vídeo de 5 segundos'), b('copia', 'Copiar', () => copiaFoto(f)), b('baixa', 'Salvar', () => salvaFoto(f), 'Salvar em Downloads'))); return caixa;
}
const criadas = (l, viva) => h('.criadas' + (l.length > 1 ? '.varias' : ''), null, l.map((x, i) => peca(x, viva && i === l.length - 1)));

/** Enquanto ela se forma: a prévia de verdade, embaçada no começo, e a porcentagem. */
function formando() {
  const q = h('.quad'), im = h('img', { alt: '', hidden: true }), pct = h('b'), fase = h('span'), barra = h('i'), e = h('.criada.formando', { role: 'status', 'aria-label': 'Criando' }, q, h('.criadab', null, fase, h('.trilho', null, barra))); let url = '', era = '';
  q.append(im, pct); return { e, novo(v) {
    q.style.aspectRatio = v.w + ' / ' + v.h; e.classList.toggle('alta', v.h > v.w); e.classList.toggle('larga', v.w > v.h); pct.textContent = v.pct + '%'; fase.textContent = v.fase + ': ' + v.nome; barra.style.width = v.pct + '%';
    if (v.previa && v.previa !== era) { era = v.previa; const s = atob(v.previa), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(new Blob([b], { type: 'image/png' })); im.src = url; im.hidden = false; }
  }, fim() { if (url) URL.revokeObjectURL(url); url = ''; e.remove(); } };
}

// ---------- o gerador ----------
const OQUE = { imagem: { i: 'quadro', t: 'Gerador de imagem', g: 'cria imagem na sua placa em uns 10 a 20 segundos, sem site, sem conta e sem limite por dia', p: 'espaço no disco, e enquanto cria a placa fica toda nisso. Com jogo aberto ele não cria' }, video: { i: 'filme', t: 'Gerador de vídeo', g: 'faz vídeo de 5 segundos e dá movimento às imagens que ele criou', p: 'mais espaço no disco. O vídeo sai sem som' } };
/** O cartão de baixar, com o andamento. acabou: o que fazer quando o gerador ficar pronto. */
function geradorDe(qual, acabou, fazer) {
  const o = OQUE[qual], corpo = h('.gerc'), e = h('.cartao.ger', null, ic(o.i, 28, '#7fe3ff'), corpo); let era = null, relogio = 0;
  const pinta_ = (s) => {
    const b = s.baixa, meu = b.qual === qual, outro = b.qual && !meu, tem = s.tem[qual]; if (era && !tem && era.baixa.qual && !b.qual && b.erro) avisa(b.erro); const acabouAgora = era && !era.tem[qual] && tem; era = s;
    const barra = h('i'); barra.style.width = b.pct + '%';
    corpo.replaceChildren(h('b', null, o.t), ...(!s.aguenta[qual] ? [h('small', null, s.aguenta.porque)] : meu ? [h('.baixando', null, h('.trilho', null, barra), h('span', null, b.pct + '% · ' + giga(b.feito) + ' de ' + giga(b.total) + ' · ' + b.fase + (b.vel ? ' a ' + String(b.vel).replace('.', ',') + ' MB por segundo' : ''))), h('small', null, 'Pode fechar a janela e usar o Jarvis normalmente: ele continua baixando.')]
      : tem ? [h('small', null, 'Está no PC e pronto pra usar.')] : [h('span.ganha', null, h('b', null, 'Ganha '), o.g + '.'), h('span.perde', null, h('b', null, 'Perde '), giga(s.falta[qual]) + ' de internet agora, ' + o.p + '.'), b.erro ? h('small.falta', null, b.erro) : null].filter(Boolean)));
    const bt = (c, t, f, d) => h('button.' + c, { type: 'button', disabled: !!d, onclick: f }, t); e.querySelectorAll(':scope>button').forEach((x) => x.remove());
    if (s.aguenta[qual]) e.append(...(meu ? [bt('cinza', 'Parar', tenta(() => manda('estudio/para')))] : tem ? (acabou ? (fazer && fazer() ? [bt('forte', 'Fazer agora', () => refaz())] : []) : [bt('cinza', 'Tirar do PC', () => tiraGerador(qual, s, () => le(true)))]) : [bt('forte', (s.falta[qual] < s.inteiro[qual] * 0.98 && b.erro ? 'Continuar' : 'Baixar') + ' (' + giga(s.falta[qual]) + ')', tenta(async () => { pinta_(await manda('estudio/baixa', { qual })); vigia(); }), outro)]));
    if (acabouAgora && acabou) acabou(); if (meu || outro) vigia(); else { clearInterval(relogio); relogio = 0; }
  };
  const le = async () => { try { const s = await pede('estudio'); if (e.isConnected) pinta_(s); } catch { /* o Jarvis fechou: a próxima volta tenta de novo */ } };
  function vigia() { if (!relogio) relogio = setInterval(() => { if (e.isConnected) { if (!document.hidden) le(); } else { clearInterval(relogio); relogio = 0; } }, window.PONTE ? 4000 : 1000); }
  corpo.append(h('b', null, o.t), h('small', null, 'Vendo o que o seu PC aguenta')); setTimeout(le); return e;
}
function tiraGerador(qual, s, depois) {
  janelinha(h('h2', null, qual === 'video' ? 'Tirar o gerador de vídeo?' : 'Tirar o gerador de imagem?'), h('p', null, (qual === 'video' ? 'Libera o espaço do vídeo. Criar imagem continua funcionando.' : s.tem.video ? 'Libera ' + giga(s.ocupa) + '. O de vídeo sai junto, porque ele parte da imagem.' : 'Libera ' + giga(s.ocupa) + '.') + ' O que ele já criou continua nas conversas, e dá pra baixar de novo quando quiser.'),
    h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('estudio/tira', { qual }); fecha(); depois(); }) }, 'Tirar do PC')));
}
/** Na conversa: ela pediu e o gerador ainda não está aqui. Terminou de baixar, o PC faz o pedido sozinho (chat_servidor.py), com esta janela aberta ou não. */
const cartaoGerador = (c, m) => geradorDe(c.pacote === 'video' ? 'video' : 'imagem', () => { avisa(c.faz && ultima(m) ? 'Pronto. Fazendo o seu pedido.' : 'Pronto, já dá pra criar.'); setTimeout(pulso, 600); }, () => c.faz && ultima(m));
function secaoEstudio() {
  const usa = (t) => () => { nova(); const x = $('#msg'); x.value = t; cresce(x); x.focus(); };
  return [h('.sec', null, h('div', null, h('h2', null, 'Criar imagem e vídeo'), h('p.sub', null, 'Pede no chat, do seu jeito: “cria uma imagem de…”, “desenha…”, “faz um vídeo de…”. Depois é só falar o que muda: “agora de noite”, “faz outra”, “anima essa”. Tudo sai da sua placa de vídeo e fica guardado no seu PC.'))),
    h('.gers', null, geradorDe('imagem'), geradorDe('video')), h('.ideias', null, ['Cria uma imagem de um gato astronauta tomando café na lua', 'Cria uma logo pra uma padaria chamada Pão Quente', 'Faz um papel de parede de montanhas com neblina', 'Faz um vídeo de um guaxinim andando nos girassóis'].map((t) => h('button', { type: 'button', onclick: usa(t) }, t))),
    h('.chaves.recl', null, h('.chave.fixa', null, h('span', null, h('strong', null, 'O que ele não faz'), h('span', null, 'Não mexe em foto que você manda, só cria do zero e muda o que ele mesmo criou. O vídeo tem 5 segundos e não tem som. Rosto de gente conhecida e texto muito longo podem sair errados.'))))];
}
