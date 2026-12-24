'use strict';
// Janela do chat do Jarvis. Tudo que vem da IA, de arquivo ou de página vira texto (createTextNode): nada é interpretado como HTML.
const $ = (s, p = document) => p.querySelector(s);
const lado = $('#lado'), meio = $('#meio'), painel = $('#fontes'), dlg = $('#janelinha');
const S = { d: null, v: 'conversa', id: null, conv: null, proj: null, novaNo: null, temp: false, abertas: new Set(), busca: '', anexos: [], modo: 'rapido', ocupado: false, rascunho: {}, on: null, agente: null, mudou: 0, caiu: false };

function h(tag, a, ...f) {
  const [t, ...cl] = tag.split('.'), e = document.createElement(t || 'div'); if (cl.length) e.className = cl.join(' ');
  for (const k in a || {}) { const v = a[k]; if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'cor') e.style.color = v; else if (k === 'fundo') e.style.background = v; else if (k in e && k !== 'list' && typeof v !== 'string') e[k] = v; else e.setAttribute(k, v === true ? '' : v); }
  for (const x of f.flat(3)) if (x != null && x !== false) e.append(x.nodeType ? x : document.createTextNode(x)); return e;
}
const NS = 'http://www.w3.org/2000/svg';
const I = { pasta: 'M3 7.5A2.5 2.5 0 0 1 5.500 5h3.600l2.400 2.500h7A2.500 2.500 0 0 1 21 10v6.500a2.500 2.500 0 0 1-2.500 2.500h-13A2.500 2.500 0 0 1 3 16.500z', arquivo: 'M7 3h6.500L19 8.500V19a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM13 3v6h6', desce: 'M6 9l6 6 6-6', ramo: 'M7 8v8M9 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0zM9 18a2 2 0 1 0-4 0 2 2 0 0 0 4 0zM19 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0zM17 8c0 4-10 3-10 8', volta: 'M9 7L4 12l5 5M4 12h10a6 6 0 0 1 6 6', copia: 'M9 9h11v11H9zM5 15H4V4h11v1', mais: 'M12 5v14M5 12h14', clipe: 'M20 11.5l-8 8a5 5 0 0 1-7-7l8.5-8.5a3.4 3.4 0 0 1 4.8 4.8L9.9 17.2a1.7 1.7 0 0 1-2.4-2.4l7.5-7.5', mic: 'M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3', manda: 'M12 19V5M5.5 11.5L12 5l6.5 6.5', para: 'M7 7h10v10H7z', livro: 'M6 3h12v18l-6-4.5L6 21z', menu: 'M4 7h16M4 12h16M4 17h16', pecas: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM17 14v6M14 17h6', feito: 'M5 12.5l4.5 4.5L19 7', fechar: 'M6 6l12 12M18 6L6 18', relogio: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5.5l3.5 2', visto: 'M5 12.5l4.5 4.5L19 7', tres: 'M5.5 12h.01M12 12h.01M18.500 12h.01', seta: 'M9.500 6l6 6-6 6', pino: 'M9 4h6l-1 6 3 3v2H7v-2l3-3zM12 15v5', caixa: 'M4 5h16v4H4zM5.500 9v10h13V9M10 13h4', menos: 'M6 12h12', grande: 'M6.500 6.500h11v11h-11z', normal: 'M5 9h10v10H5zM9 9V5h10v10h-4', baixa: 'M12 4v11M7 10.500l5 5 5-5M5 20h14', balao: 'M4 5h16v11h-9l-4.500 4v-4H4z', lupa: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l4.5 4.5' };
function ic(n, t = 20, cor) { const s = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path'); for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', width: t, height: t, fill: 'none', stroke: cor || 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v); p.setAttribute('d', I[n]); s.append(p); return s; }
function pasta(cor, t = 20) { const s = ic('mais', t); s.setAttribute('fill', cor); s.setAttribute('stroke', 'none'); s.firstChild.setAttribute('d', 'M3 6.5A2.5 2.5 0 0 1 5.500 4H9l2.500 2.500h7A2.500 2.500 0 0 1 21 9v8.500a2.500 2.500 0 0 1-2.500 2.500h-13A2.500 2.500 0 0 1 3 17.500z'); return s; }
let _av; function avisa(t) { const a = $('#aviso'); a.textContent = t; const c = emCode() && $('#msg').closest('form').getBoundingClientRect(); a.style.bottom = c && c.height && c.top > innerHeight / 2 ? innerHeight - c.top + 12 + 'px' : ''; a.classList.add('on'); clearTimeout(_av); _av = setTimeout(() => a.classList.remove('on'), 3600); }

async function pede(rota, q) { const r = await fetch('/api/' + rota + (q ? '?' + new URLSearchParams(q) : '')); const d = await r.json(); if (!r.ok) throw new Error(d.erro || 'Não deu.'); return d; }
async function manda(rota, d, cru) { const r = await fetch('/api/' + rota, { method: 'POST', headers: { 'X-Jarvis': '1', 'Content-Type': 'application/json' }, body: cru || JSON.stringify(d || {}) }); const j = await r.json(); if (!r.ok) throw new Error(j.erro || 'Não deu.'); return j; }
const tenta = (f) => async (...a) => { try { return await f(...a); } catch (e) { avisa(e instanceof TypeError ? 'O Jarvis não respondeu. Ele está aberto?' : e.message); } };

// ---------- texto da IA: markdown simples ----------
function linhaMd(t, fontes) {
  const f = document.createDocumentFragment(); const re = /(`[^`\n]+`)|\*\*([^*\n]+)\*\*|__([^_\n]+)__|\*([^*\n]+)\*|\[(\d{1,2})\]|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>()"']+)/g; let i = 0, m;
  while ((m = re.exec(t))) {
    if (m.index > i) f.append(t.slice(i, m.index)); i = re.lastIndex;
    if (m[1]) f.append(h('code', null, m[1].slice(1, -1))); else if (m[2] || m[3]) f.append(h('b', null, linhaMd(m[2] || m[3], fontes))); else if (m[4]) f.append(h('i', null, m[4]));
    else if (m[5]) { const n = +m[5], x = (fontes || []).find((y) => y.n === n); if (x || fontes === null) f.append(h('button.cita', { type: 'button', title: x ? x.titulo + ' · ' + x.site : '', 'aria-label': 'Fonte ' + n + (x ? ': ' + x.titulo : ''), onclick: (e) => x && mostraFonte(e.target, n) }, n)); else f.append(m[0]); }
    else { const u = m[7] || m[8]; f.append(h('button', { type: 'button', title: u, cor: '#7fe3ff', onclick: tenta(() => manda('link', { url: u })) }, m[6] || u)); }
  }
  if (i < t.length) f.append(t.slice(i)); return f;
}
function md(txt, fontes) {
  const saida = [], ls = (txt || '').replace(/\r/g, '').split('\n'); let i = 0; const L = (t) => linhaMd(t, fontes);
  while (i < ls.length) {
    const l = ls[i]; let m;
    if (!l.trim()) { i++; continue; }
    if ((m = l.match(/^\s*```(\S*)/))) { const c = []; i++; while (i < ls.length && !/^\s*```/.test(ls[i])) c.push(ls[i++]); i++; const cod = c.join('\n'); saida.push(h('.bloco', null, h('pre', null, h('code', null, cod)), h('button.copia', { type: 'button', onclick: () => copia(cod) }, 'Copiar'))); continue; }
    if ((m = l.match(/^(#{1,4})\s+(.+)/))) { saida.push(h('h' + Math.min(4, m[1].length + 1), null, L(m[2]))); i++; continue; }
    if (/^\s*\|.*\|\s*$/.test(l) && /^\s*\|[\s:|-]+\|\s*$/.test(ls[i + 1] || '')) { const cel = (x) => x.trim().slice(1, -1).split('|').map((y) => y.trim()), tb = h('table', null, h('tr', null, cel(l).map((x) => h('th', null, L(x))))); i += 2; while (i < ls.length && /^\s*\|.*\|\s*$/.test(ls[i])) tb.append(h('tr', null, cel(ls[i++]).map((x) => h('td', null, L(x))))); saida.push(h('.rola', null, tb)); continue; }
    if (/^\s*(?:[-*•]|\d+[.)])\s+/.test(l)) { const num = /^\s*\d/.test(l), ul = h(num ? 'ol' : 'ul', num ? { start: String(parseInt(l, 10)) } : null); while (i < ls.length && (/^\s*(?:[-*•]|\d+[.)])\s+/.test(ls[i]))) ul.append(h('li', null, L(ls[i++].replace(/^\s*(?:[-*•]|\d+[.)])\s+/, '')))); saida.push(ul); continue; }
    if (/^\s*>/.test(l)) { const c = []; while (i < ls.length && /^\s*>/.test(ls[i])) c.push(ls[i++].replace(/^\s*>\s?/, '')); saida.push(h('blockquote', null, L(c.join(' ')))); continue; }
    if (/^\s*(?:---+|\*\*\*+)\s*$/.test(l)) { i++; continue; }
    const p = h('p'); while (i < ls.length && ls[i].trim() && !/^\s*(?:```|#{1,4}\s|[-*•]\s|\d+[.)]\s|>|\|)/.test(ls[i])) { if (p.childNodes.length) p.append(h('br')); p.append(L(ls[i++])); } if (!p.childNodes.length) p.append(L(ls[i++])); saida.push(p);
  }
  return saida;
}
async function copia(t) { try { await navigator.clipboard.writeText(t); avisa('Copiado.'); } catch { avisa('Não consegui copiar.'); } }

// ---------- a lista do lado ----------
function linhaConversa(c) { return h('.lin' + (c.nao_lida ? '.nova' : ''), { 'data-conv': c.id }, h('button.item', { type: 'button', 'aria-current': String(S.v === 'conversa' && S.id === c.id), onclick: () => abre('c' + c.id) }, (S.d.esperando || []).includes(String(c.id)) && S.id !== c.id ? h('i.ponto.pede', { title: 'Esperando você responder', role: 'img', 'aria-label': 'Esperando você responder' }) : (S.d.andando || []).includes(String(c.id)) ? h('i.gira.mini', { title: 'Trabalhando agora', role: 'img', 'aria-label': 'Trabalhando agora' }) : c.nao_lida ? h('i.ponto', { title: 'Não lida', role: 'img', 'aria-label': 'Não lida' }) : null, h('span', null, c.nome), c.voz ? h('small', { title: 'Começou por voz' }, ic('mic', 15, '#22d3ee')) : null), tresPontos(c.nome, () => itensConversa(c))); }
function desenhaLado() {
  const d = S.d; if (!d || $('.renome', lado)) return; const rola = $('.lista', lado)?.scrollTop || 0;
  const code = naAba();
  if (L.fino && !estreita()) { pintaFino(d, code); return; }
  if (!$('.lista', lado) || lado.dataset.aba !== String(code)) {
    if (lado.dataset.aba !== String(code)) { S.busca = ''; S.achados = null; } lado.dataset.aba = String(code); lado.replaceChildren(h('.marca', null, h('img', { src: '/icone.svg', width: '30', height: '30', alt: '' }), h('b', null, 'Jarvis'), h('span', null, 'só neste PC')), h('.altol', null, trocaAba(), botaoDobra()),
      h('button.claro', { type: 'button', onclick: () => (code ? novaCode(C.pasta) : nova()) }, ic('mais', 18), code ? 'Sessão nova' : 'Conversa nova'),
      h('input.campo', { id: 'busca', placeholder: code ? 'Procurar nas sessões' : 'Procurar em tudo que já falamos', autocomplete: 'off', 'aria-label': 'Procurar nas conversas', oninput: (e) => { S.busca = e.target.value.trim(); procura(); } }), h('.lista'), h('.pe'));
  }
  const l = $('.lista', lado);
  const achados = S.achados && S.achados.filter((a) => !!(d.conversas.find((c) => c.id === a.id) || {}).pasta === code);
  if (S.busca) l.replaceChildren(...(achados || []).map((a) => h('button.item.achado', { 'data-conv': a.id, type: 'button', onclick: () => abre('c' + a.id) }, h('b', null, a.nome), h('i', null, a.trecho))), achados && !achados.length ? h('p.grupo', null, 'Não achei nada com isso.') : '');
  else if (code) l.replaceChildren(...listaCode(d));
  else {
    const vivas = d.conversas.filter((c) => !c.arquivada && !c.pasta), soltas = vivas.filter((c) => !c.projeto && !c.fixada), fixadas = vivas.filter((c) => c.fixada), velhas = d.conversas.filter((c) => c.arquivada && !c.pasta);
    l.replaceChildren(...(fixadas.length ? [h('.grupo', null, 'Fixadas'), ...fixadas.map(linhaConversa)] : []), h('.grupo', null, 'Projetos', h('button', { type: 'button', 'aria-label': 'Criar projeto', title: 'Criar projeto', onclick: () => editaProjeto() }, '+')),
      ...d.projetos.map((p) => { const ab = S.abertas.has(p.id); return h('div', null, h('.lin', { 'data-proj': p.id }, h('button.item.pasta', { type: 'button', 'aria-expanded': String(ab), 'aria-current': String(S.v === 'projeto' && S.id === p.id), onclick: () => { if (S.v === 'projeto' && S.id === p.id && ab) S.abertas.delete(p.id); else S.abertas.add(p.id); abre('p' + p.id); } }, pasta(p.cor), h('span', null, p.nome), h('small', null, p.n)), tresPontos(p.nome, () => itensProjeto(p))), ab ? h('.dentro', null, vivas.filter((c) => c.projeto === p.id).map(linhaConversa)) : null); }),
      d.projetos.length ? '' : h('p.grupo', null, 'Junte conversas e arquivos de um assunto só.'),
      h('.grupo', null, soltas.length ? dobra('soltas', 'Soltas', soltas.length) : 'Soltas'), ...(L.fechados.has('soltas') ? soltas.filter((c) => S.id === c.id && S.v === 'conversa') : soltas).map(linhaConversa), soltas.length ? '' : h('p.grupo', null, 'Suas conversas aparecem aqui.'),
      velhas.length ? h('button.item.velhas', { type: 'button', 'aria-expanded': String(!!S.verVelhas), onclick: () => { S.verVelhas = !S.verVelhas; desenhaLado(); } }, ic('caixa', 17), h('span', null, 'Arquivadas'), h('small', null, velhas.length)) : '', ...(S.verVelhas ? velhas.map(linhaConversa) : []));
  }
  l.scrollTop = rola;
  if (!$('.puxal', lado)) lado.append(alcaLado()); $('.pe', lado).replaceChildren(h('button.item.pasta', { type: 'button', 'aria-current': String(S.v === 'memoria'), onclick: () => abre('memoria') }, ic('livro', 20, '#22d3ee'), h('span', null, 'Memória'), h('small', null, d.memorias)),
    h('button.item.pasta', { type: 'button', 'aria-current': String(S.v === 'ferramentas'), onclick: () => abre('ferramentas') }, ic('pecas', 20, '#22d3ee'), h('span', null, 'Skills e agentes'), h('small', null, d.skills.length + d.agentes.length)));
}
let _pr; function procura() { clearTimeout(_pr); if (!S.busca) { S.achados = null; desenhaLado(); return; } _pr = setTimeout(tenta(async () => { S.achados = (await pede('busca', { q: S.busca })).achados; desenhaLado(); }), 160); }
async function atualiza() { S.d = await pede('tudo'); S.mudou = S.d.mudou; if (!S.modoLido) { S.modo = S.d.ajustes.chat_modo; S.modoLido = true; } desenhaLado(); }

// ---------- navegação ----------
const abre = tenta(async (ir) => {
  if (ir === 'code') { lado.classList.remove('aberta'); await novaCode(); return; }
  guardaRascunho(); lado.classList.remove('aberta'); S.on = null;
  if (ir === 'memoria' || ir === 'ferramentas') { S.v = ir; S.id = null; } else if (/^p\d+$/.test(ir)) { S.v = 'projeto'; S.temp = false; S.id = +ir.slice(1); S.abertas.add(S.id); }
  else if (/^c\d+$/.test(ir)) { S.v = 'conversa'; S.temp = false; S.id = +ir.slice(1); S.conv = await pede('conversa', { id: S.id }); S.agente = S.conv.agente || null; if (emCode()) await entraCode(); if (S.conv.projeto) S.abertas.add(S.conv.projeto); if (S.conv.nao_lida) { const l = S.d.conversas.find((c) => c.id === S.id); if (l) l.nao_lida = 0; manda('conversa/muda', { id: S.id, nao_lida: false }).catch(() => 0); } }
  history.replaceState(null, '', '#' + ir); await desenha(); assiste();
});
function nova(projeto = null, temp = false) { guardaRascunho(); if (S.temp && S.id) manda('temp/some').catch(() => 0); S.v = 'conversa'; S.id = null; S.temp = temp; S.novaNo = projeto; S.agente = null; S.conv = { nome: temp ? 'Conversa temporária' : 'Conversa nova', projeto, mensagens: [], arquivos: [] }; S.anexos = []; lado.classList.remove('aberta'); history.replaceState(null, '', '#'); desenha(); }
const chaveR = () => (S.v === 'code' || emCode() && !S.id ? 'code' : S.v === 'conversa' ? (S.id || 'nova') : ''); function guardaRascunho() { const t = $('#msg'); if (t && (S.v === 'conversa' || S.v === 'code')) S.rascunho[chaveR()] = t.value; anotaRascunho(); }
// o que você estava escrevendo também não se perde se a janela fechar ou a luz cair (menos na conversa temporária)
let _ra; function anotaRascunho() { clearTimeout(_ra); _ra = setTimeout(() => { if (S.temp) return; const g = Object.entries(S.rascunho).filter(([k, v]) => v && v.trim() && !/^t\d/.test(k)).slice(-40).map(([k, v]) => [k, v.slice(0, 20000)]); try { localStorage.setItem('rascunhos', JSON.stringify(Object.fromEntries(g))); } catch { /* sem espaço: segue sem guardar */ } }, 250); }
try { S.rascunho = JSON.parse(localStorage.getItem('rascunhos')) || {}; } catch { S.rascunho = {}; }
async function desenha() { solta(); desenhaLado(); painel.hidden = true; if (!emCode() || C.lado !== S.id) limpaLado(); if (S.v === 'code') telaNovaCode(); else if (S.v === 'conversa') telaConversa(); else if (S.v === 'projeto') await telaProjeto(); else if (S.v === 'ferramentas') await telaFerramentas(); else await telaMemoria(); }

// ---------- conversa ----------
const fontesDe = (m) => (m.extra && m.extra.fontes) || [];
function topo() {
  if (emCode()) return topoCode(S.conv);
  const c = S.conv, p = c.projeto && S.d.projetos.find((x) => x.id === c.projeto);
  return h('header.topo', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')),
      h('div', null, h('b', null, c.nome), h('span', null, S.temp ? 'Não entra no histórico nem na memória' : p ? 'Projeto ' + p.nome : 'Conversa solta')),
      S.id && !S.temp ? h('button.cinza', { type: 'button', onclick: () => opcoes({ ...c, id: S.id }) }, 'Organizar') : null,
      h('button.cinza', { type: 'button', 'aria-pressed': String(S.temp), onclick: () => nova(null, !S.temp) }, S.temp ? 'Temporária ligada' : 'Conversa temporária'));
}
// a resposta que está saindo é desta conversa? (pelo número: a conversa pode ter sido lida de novo no meio)
const saindoAqui = () => !!S.saindo && S.v === 'conversa' && (S.saindo.conv === S.conv || (S.saindo.id != null && S.saindo.id === S.id));
/** Foi pra outra conversa: a resposta de lá continua no Jarvis, e esta janela só para de olhar. Quando voltar, assiste() mostra tudo que saiu até aí. */
function solta() { const x = S.saindo; if (!x || saindoAqui()) return; x.largou = true; S.saindo = S.vivo = null; S.ocupado = false; C.vivo?.some(); if (x.id != null) x.corta.abort(); }
/** O que está andando muda antes do próximo pulso: a lista do lado já mostra. */
function andaAqui(id, sim) { if (id == null || /^t/.test(id)) return; const k = String(id), l = (S.d.andando || []).filter((x) => x !== k); S.d.andando = sim ? [...l, k] : l; desenhaLado(); }
function telaConversa() {
  const c = S.conv, corpo = h('div', { id: 'msgs' });
  meio.replaceChildren(topo(), h('.papo', { id: 'papo' }, corpo), compositor());
  const viva = saindoAqui() ? S.saindo : null; for (const m of c.mensagens) if (!viva || m !== viva.m) corpo.append(mensagem(m)); if (viva) corpo.append(viva.e); else if (!c.mensagens.length && !emCode()) corpo.append(vazio());
  ajeitaFontes(); desce(true); $('#msg').focus();
}
function vazio() {
  const n = S.d.nome, p = S.novaNo && S.d.projetos.find((x) => x.id === S.novaNo);
  const ds = S.temp ? ['O que falar aqui, some.'] : p ? ['O que vamos fazer em ' + p.nome + '?'] : ['Fala' + (n ? ', ' + n : '') + '. O que vai ser?'];
  const usa = (t) => () => { const x = $('#msg'); x.value = t; cresce(x); x.focus(); };
  return h('.vazio.entra', null, h('h1', null, ds[0]), h('.ideias', null, ['Explica por que o céu é azul, com as fontes', 'Resume esse PDF e me faz 5 perguntas', 'O que tem de errado nesse print?', 'Me ajuda a escrever um e-mail pedindo folga'].map((t) => h('button', { type: 'button', onclick: usa(t) }, t))),
    h('p.regra', null, 'Pergunta de fato eu sempre pesquiso e mostro a fonte. Não achei, eu falo que não achei.'));
}
function mensagem(m) {
  if (m.papel === 'eu') {
    const e = h('.eu', { 'data-id': m.id }), aq = m.extra.arquivos || [];
    if (m.extra.marcado) e.append(h('.marcado', null, m.extra.marcado));
    for (const a of aq) { const x = (S.conv.arquivos || []).find((y) => y.id === a); if (x && x.tipo === 'IMG') e.append(fotoDaMsg(x)); else if (x) e.append(h('.anexo', null, h('b.tipo.' + x.tipo, null, x.tipo), h('span', null, x.nome))); }
    e.append(h('.fala', null, m.texto ? h('p', null, m.texto) : null, botoesDaMinha(m))); return e;
  }
  const e = h('.ele', { 'data-id': m.id }); pinta(e, m); return e;
}
function pinta(e, m) {
  const x = m.extra || {}, fs = fontesDe(m); e.replaceChildren();
  if (x.agente || x.skill) e.append(quemFez(x)); if (temTrabalho(x)) { const c = cartaoTrabalho(x, false); if (m.aberto) $('.cabt', c.e).click(); e.append(c.e); }
  if (x.memorias && x.memorias.length) e.append(h('button.memo', { type: 'button', onclick: () => abre('memoria') }, ic('livro', 16), (x.memorias.length === 1 ? 'Usei 1 memória: ' : 'Usei ' + x.memorias.length + ' memórias: ') + x.memorias.map((y) => y.texto).join(' · ').slice(0, 140)));
  if (m.texto) e.append(h('.txt', null, md(m.texto, fs)));
  if (x.code) e.append(resumoCode(m));
  if (fs.length) e.append(h('.fs', null, fs.map((f) => h('button.fch', { type: 'button', title: f.url || f.titulo, onclick: (ev) => mostraFonte(ev.currentTarget, f.n) }, h('b', null, f.n), h('span', null, f.titulo), h('small', null, f.site)))));
  (x.cartoes || []).forEach((c, i) => e.append(cartao(c, i, m, e)));
  const selo = h('.selo'); if (x.conferida) selo.append(h('span.ok', null, 'Cada frase foi conferida na fonte')); if (x.cortadas) selo.append(h('span', null, x.cortadas === 1 ? 'Cortei 1 frase que a fonte não confirmava' : 'Cortei ' + x.cortadas + ' frases que a fonte não confirmava')); if (x.nota) selo.append(h('span', null, x.nota)); if (x.aviso) selo.append(h('span.olho', null, x.aviso)); if (x.parou) selo.append(h('span', null, 'Parei no meio.')); if (x.voltou) selo.append(h('span', null, 'Fui interrompido e continuei de onde tinha parado')); if (x.caiu) selo.append(h('span.olho', null, S.temp ? 'O Jarvis fechou no meio desta resposta.' : 'O Jarvis fechou no meio. Quando ele voltar, continuo de onde parei.'));
  if (selo.childNodes.length) e.append(selo);
  if (m.id && !x.erro && m.texto) e.append(h('.botoes', null, h('button', { type: 'button', onclick: () => copia(m.texto.replace(/\s*\[\d+\]/g, '')) }, 'Copiar'), ultima(m) && !((x.code || {}).mudou || []).length ? h('button', { type: 'button', onclick: refaz }, 'Refazer') : null)); else if (x.erro && ultima(m)) e.append(h('.botoes', null, h('button', { type: 'button', onclick: refaz }, 'Tentar de novo')));
}
const ultima = (m) => { const l = S.conv.mensagens; return l[l.length - 1] === m; };
function cartao(c, i, m, e) {
  const faz = (f, mais) => tenta(async () => { const r = await manda('cartao', { mensagem: (S.temp ? 't' : '') + m.id, i, faz: f, ...mais }); m.extra.cartoes[i] = r.c; pinta(e, m); atualiza(); });
  const b = (cl, t, f, mais) => h('button.' + cl, { type: 'button', disabled: !m.id, onclick: faz(f, mais) }, t);
  if (c.tipo === 'memoria') {
    if (c.estado === 'recusada') return h('.selo', null, 'Não guardei.');
    if (c.estado === 'guardada') return h('.cartao.mem', null, h('div', null, 'Guardado na memória: ', h('b', null, c.texto)), b('cinza', 'Desfazer', 'desfaz'));
    const p = c.projeto && S.d.projetos.find((x) => x.id === c.projeto); return h('.cartao.mem', null, h('div', null, p ? 'Guardo na memória deste projeto? ' : 'Guardo na memória? ', h('b', null, c.texto)), b('forte', 'Guardar', 'sim'), p ? b('cinza', 'Vale em tudo', 'sim', { projeto: null }) : null, b('cinza', 'Agora não', 'nao'));
  }
  if (c.tipo === 'google') return h('.cartao', null, ic('lupa', 24, '#7fe3ff'), h('div', null, h('b', null, 'Procurar no Google'), h('small', null, c.detalhe)), b('cinza', 'Abrir a busca', 'sim'));
  if (c.tipo === 'confirma') return h('.cartao', null, h('div', null, h('b', null, c.titulo), c.estado === 'aberto' ? null : h('small', null, c.estado === 'feito' ? c.resultado : 'Não fiz nada.')), c.estado === 'aberto' ? [b('forte', 'Confirmar', 'sim'), b('cinza', 'Não', 'nao')] : null);
  return h('.cartao', null, ic(c.icone === 'relogio' ? 'relogio' : 'visto', 24, '#5ee07f'), h('div', null, h('b', null, c.titulo), h('small', null, c.estado === 'desfeito' ? 'Desfeito.' : c.estado === 'nao_deu' ? 'Não deu pra desfazer.' : c.detalhe)), c.desfaz && !['desfeito', 'nao_deu'].includes(c.estado) ? b('cinza', 'Desfazer', 'desfaz') : null);
}
function mostraFonte(alvo, n) {
  const m = S.conv.mensagens.find((x) => String(x.id) === alvo.closest('.ele')?.dataset.id) || S.vivo; if (!m) return; const mesma = S.on && S.on.m === m && S.on.n === n && !painel.hidden && innerWidth <= 1180 && painel.classList.contains('aberta');
  if (C.lado) limpaLado(); document.querySelectorAll('.cita.on').forEach((x) => x.classList.remove('on')); S.on = { m, n }; if (mesma) { painel.classList.remove('aberta'); return; } painel.classList.add('aberta'); if (alvo.classList.contains('cita')) alvo.classList.add('on'); pintaFontes(m, n);
}
function ajeitaFontes() { const m = [...S.conv.mensagens].reverse().find((x) => fontesDe(x).length); painel.classList.remove('aberta'); if (m && !C.lado) pintaFontes(m, 0); else painel.hidden = true; }
function pintaFontes(m, n) {
  const fs = fontesDe(m); painel.hidden = !fs.length; if (!fs.length) return;
  painel.replaceChildren(h('h2', null, 'Fontes'), h('p', null, 'O pedaço exato que eu li pra responder.'), ...fs.map((f) => h('.fonte' + (f.n === n ? '.on' : ''), { 'data-n': f.n }, h('b', null, f.n + '. ' + f.titulo), h('small', null, f.site + (f.detalhe ? ' · ' + f.detalhe : '')), h('p', null, f.trecho), f.url ? h('button.cinza', { type: 'button', onclick: tenta(() => manda('link', { url: f.url })) }, 'Abrir a página') : null)));
  if (n) painel.querySelector('.fonte.on')?.scrollIntoView({ block: 'nearest' });
}
const papo = () => $('#papo'); function desce(ja) { const p = papo(); if (p && (ja || p.scrollHeight - p.scrollTop - p.clientHeight < 160)) p.scrollTop = p.scrollHeight; }

// ---------- escrever ----------
function compositor() {
  const t = h('textarea', { id: 'msg', rows: '2', placeholder: S.v === 'code' ? (C.pasta ? 'Diz o que você quer em ' + C.info.nome : 'Escolhe a pasta e diz o que você quer') : emCode() ? 'Pede outra coisa neste projeto' : 'Fala comigo. Dá pra colar imagem ou soltar arquivo aqui', 'aria-label': 'Sua mensagem', oninput: (e) => { cresce(e.target); sugereSkill(e.target); guardaRascunho(); if (V.on) pintaVai(); }, onpaste: (e) => { const f = [...(e.clipboardData?.files || [])]; if (f.length) { e.preventDefault(); f.forEach((x) => anexa(x)); } }, onkeydown: (e) => { if (teclaSkill(e)) return; if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); envia(); } } });
  t.value = S.rascunho[chaveR()] || '';
  const arq = h('input', { type: 'file', multiple: true, hidden: true, onchange: (e) => { [...e.target.files].forEach((x) => anexa(x)); e.target.value = ''; } });
  const f = h('form', { onsubmit: (e) => { e.preventDefault(); envia(); } }, h('.anexos', { id: 'anexos', hidden: true }), t, h('.barra', null, arq,
    h('button.quadrado', { type: 'button', 'aria-label': 'Anexar arquivo ou imagem', title: 'Anexar arquivo ou imagem', onclick: () => arq.click() }, ic('clipe', 21)),
    naAba() ? h('.cbarra', { id: 'cbarra' }, barraCode()) : [h('button.cinza', { type: 'button', id: 'modo', 'aria-expanded': 'false', onclick: abreModos }, S.modo === 'pensar' ? 'Pensar mais' : 'Rápido'), h('button.cinza', { type: 'button', id: 'agente', 'aria-expanded': 'false', onclick: abreAgentes })], h('span.onde', { id: 'onde' }),
    h('button.quadrado', { type: 'button', id: 'mic', 'aria-label': 'Falar em vez de digitar', title: 'Falar em vez de digitar', onclick: fala }, ic('mic', 21)), botaoViva(),
    h('button.quadrado.manda', { id: 'vai', type: 'submit', 'aria-label': 'Mandar' }, ic('manda', 22))), h('.modos', { id: 'modos', hidden: true }));
  const r = h('.escreve', null, h('.sembusca', { id: 'sembusca', role: 'status', hidden: true }), f); setTimeout(() => { cresce(t); pintaAnexos(); pintaOnde(); pintaVai(); pintaAgente(); pintaVolta(); vivaPoe(); }, 0); return r;
}
function cresce(t) { t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight, innerHeight * 0.38) + 'px'; }
function pintaOnde(o = S.d.onde) { const s = $('#sembusca'), falta = o.busca === '' && !naAba(); if (s && s.hidden === falta) { s.hidden = !falta; s.replaceChildren(...(s.hidden ? [] : semBusca())); } const e = $('#onde'); if (!e) return; e.hidden = naAba() && !o.jogo && o.ia; e.classList.toggle('jogo', o.jogo || !o.ia); const q = o.modelo.includes('abliterated') ? 'Qwen 3.5 de 9B, sem trava,' : o.modelo.includes('9b') ? 'Qwen 3.5 de 9B' : 'Qwen 3.5'; e.textContent = !o.ia ? 'A IA local está desligada: liga no launcher, em Conexões' : o.jogo ? 'Jogo aberto: penso no processador, mais devagar' : o.lugar === 'gpu' ? q + ' na placa de vídeo' : q + ' no processador'; }
function pintaVai() { const b = $('#vai'); if (!b) return; const para = S.ocupado && !(V.on && vivaAqui() && $('#msg')?.value.trim()); b.disabled = false; b.classList.toggle('para', para); b.setAttribute('aria-label', para ? 'Parar' : 'Mandar'); b.replaceChildren(ic(para ? 'para' : 'manda', 22)); setTimeout(pintaErro); }
function abreModos() {
  const d = $('#modos'), b = $('#modo'); if (!abrePainel('modo')) return;
  d.replaceChildren(...[['rapido', 'Rápido', 'resposta quase na hora', 'erra mais em conta e em pergunta difícil'], ['pensar', 'Pensar mais', 'acerta mais em conta, código e plano', 'demora mais pra começar a responder']].map(([k, n, g, p]) => h('button', { type: 'button', 'aria-pressed': String(S.modo === k), onclick: () => { S.modo = k; b.textContent = n; d.hidden = true; b.setAttribute('aria-expanded', 'false'); manda('ajuste', { chave: 'chat_modo', valor: k }).catch(() => 0); } }, h('b', null, n), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p))));
}
async function encolhe(f) { const b = await createImageBitmap(f), k = Math.min(1, 1344 / Math.max(b.width, b.height)), c = h('canvas'); c.width = Math.max(1, Math.round(b.width * k)); c.height = Math.max(1, Math.round(b.height * k)); const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(b, 0, 0, c.width, c.height); return new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.92)); }
async function anexa(f, projeto) {
  const a = { nome: f.name || 'imagem colada.png', lendo: true }; if (!projeto) { S.anexos.push(a); pintaAnexos(); }
  try {
    let b = f; if (/^image\//.test(f.type)) { try { b = await encolhe(f); } catch { throw new Error('Não consegui abrir essa imagem.'); } a.url = URL.createObjectURL(b); }
    const r = await manda('arquivo/novo?' + new URLSearchParams({ nome: a.nome, ...(projeto ? { projeto } : S.temp ? { temp: 1 } : {}) }), null, b); Object.assign(a, r.arquivo, { lendo: false });
  } catch (e) { S.anexos = S.anexos.filter((x) => x !== a); avisa(e.message); }
  if (projeto) return; pintaAnexos();
}
function pintaAnexos() { const d = $('#anexos'); if (!d) return; d.hidden = !S.anexos.length; d.replaceChildren(...S.anexos.map((a) => h('.anexo' + (a.lendo ? '.lendo' : ''), null, a.url ? miniFoto(a) : h('b.tipo.' + (a.tipo || 'TXT'), null, a.tipo || '…'), h('span', null, a.lendo ? 'Lendo ' + a.nome : a.nome), h('button', { type: 'button', 'aria-label': 'Tirar ' + a.nome, onclick: () => { S.anexos = S.anexos.filter((x) => x !== a); pintaAnexos(); if (a.velho) S.volta?.tirados.push(a.id); else if (a.id) manda('arquivo/apaga', { id: a.id }).catch(() => 0); } }, '×')))); }
const fala = tenta(async () => { const b = $('#mic'); if (b.classList.contains('ouvindo')) return; b.classList.add('ouvindo'); try { const r = await manda('ouve', naAba() ? { ecode: true, conversa: S.id, pasta: C.pasta || S.conv?.pasta || '' } : {}), t = $('#msg'); if (r.texto) { t.value = (t.value ? t.value.trimEnd() + ' ' : '') + r.texto; cresce(t); t.focus(); } else avisa('Não ouvi nada. Clica e fala logo depois do bipe.'); } finally { b.classList.remove('ouvindo'); } });

/** Esta conversa está sendo respondida e a janela não estava olhando (fechou, ou o Jarvis voltou agora): liga nela e mostra tudo até aqui. */
function assiste() { if (S.ocupado || S.v !== 'conversa' || !S.id || S.temp || !(S.d.andando || []).includes(String(S.id))) return; corre('assiste', { conversa: S.id }); }
function continua(m) { if (S.ocupado) return; S.conv.mensagens = S.conv.mensagens.filter((x) => x !== m); telaConversa(); corre('continua', { conversa: S.id }); }
async function releConversa() { const era = S.id, c = await pede('conversa', { id: era }).catch(() => null); if (c && !S.ocupado && S.id === era && S.v === 'conversa') { guardaRascunho(); S.conv = c; telaConversa(); } }
async function corre(rota, corpo, aoCriar) {
  const eu = { conv: S.conv, id: S.id, corta: new AbortController() };
  S.ocupado = true; C.segue = true; C.vivo?.some(); pintaVai(); const conv = S.conv, m = { papel: 'jarvis', texto: '', extra: {} }; let trab = null; S.vivo = m; const comTrab = () => { if (!trab) { trab = cartaoTrabalho(m.extra, true); trab.desde(t0); e.prepend(trab.e); et.hidden = true; trab.diz(rot); } return trab; }; const e = h('.ele.entra'), et = h('.etapa', null, 'Já vou'); e.append(et); S.saindo = Object.assign(eu, { e, m }); andaAqui(eu.id, true); $('#msgs').append(e); desce(true); let txt = null, quadro = 0, t0 = Date.now(), rot = 'Já vou';
  let parado = 0; const rel = setInterval(() => { if (parado) { t0 += Date.now() - parado; parado = Date.now(); trab?.desde(t0); } const s = Math.round((Date.now() - t0) / 1000); if (trab) trab.tique(); else if (et.isConnected && s >= 4) et.textContent = rot + ' · ' + tempoDe(s); }, 1000); let ouviu = false, sumiu = false;
  const pintaTxt = () => { quadro = 0; if (!txt) { txt = h('.txt'); e.insertBefore(txt, et); } txt.replaceChildren(...md(m.texto, null)); desce(); };
  try {
    const r = await fetch('/api/' + rota, { method: 'POST', headers: { 'X-Jarvis': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), signal: eu.corta.signal });
    if (!r.ok) { sumiu = rota === 'assiste'; throw new Error((await r.json()).erro || 'Não deu.'); }
    const leitor = r.body.getReader(), dec = new TextDecoder(); let b = '', fim = false;
    for (;;) {
      const { done, value } = await leitor.read(); if (done) break; b += dec.decode(value, { stream: true }); let k;
      while ((k = b.indexOf('\n')) >= 0) {
        const d = JSON.parse(b.slice(0, k)); b = b.slice(k + 1); ouviu = true;
        if (d.t === 'conversa') { eu.id = d.id; andaAqui(d.id, true); if (eu.largou) { atualiza().catch(() => 0); eu.corta.abort(); break; } aoCriar && aoCriar(d.id, conv); if (eu.parar) manda('para', { conversa: d.id }).catch(() => 0); } if (eu.largou) break; if (d.t === 'conversa') continue; if (d.t === 'eu') { const u = conv.mensagens[conv.mensagens.length - 1]; if (u) u.id = d.id; if (e.previousElementSibling) e.previousElementSibling.dataset.id = d.id; } else if (d.t === 'nome') { conv.nome = d.x; if (saindoAqui()) { S.conv.nome = d.x; $('.topo')?.replaceWith(topo()); } atualiza().catch(() => 0); }
        else if (d.t === 'etapa') { rot = d.x; et.textContent = d.x; if (trab) trab.diz(d.x); } else if (d.t === 'desde') { t0 = Date.now() - d.s * 1000; if (trab) trab.desde(t0); } else if (d.t === 'w' && d.k === 'monta') avisoCode(d); else if (d.t === 'w') { comTrab().novo(d); if (d.k === 'escreve') avisoCode(d); desce(); } else if (d.t === 'passo') { (m.extra.passos ||= [])[d.i] = d.p; comTrab().passos(d.p); desce(); } else if (d.t === 'pede') { parado = Date.now(); trab?.diz('Esperando você responder'); e.insertBefore(perguntaPasso(d), et); et.hidden = true; desce(true); } else if (d.t === 'pediu') { parado = 0; $('.permissao', e)?.remove(); et.hidden = !!trab; } else if (d.t === 'p') { m.texto += d.x; if (!quadro) quadro = requestAnimationFrame(pintaTxt); } else if (d.t === 'limpa') { m.texto = ''; } else if (d.t === 'previa' || d.t === 'mudou') avisoCode(d);
        else if (d.t === 'fim') { fim = true; m.aberto = trab && trab.abertoPelaPessoa(); Object.assign(m, d.m); }
      }
    }
    if (!fim) throw new Error('O Jarvis fechou no meio da resposta.');
  } catch (x) { if (eu.largou) { clearInterval(rel); cancelAnimationFrame(quadro); return; } if (ouviu && !S.temp && (x instanceof TypeError || x.message === 'O Jarvis fechou no meio da resposta.')) m.extra.caiu = sumiu = true; else m.extra.erro = true; if (!sumiu) m.texto = m.texto || (x instanceof TypeError ? 'O Jarvis não respondeu. Ele está aberto?' : x.message); }
  clearInterval(rel); cancelAnimationFrame(quadro); if (eu.largou) return; const aqui = saindoAqui(); if (!m.extra.caiu) andaAqui(eu.id, false); S.ocupado = false; S.vivo = null; S.saindo = null; C.vivo?.some(); if (sumiu) { if (aqui) { if (m.extra.caiu) { pinta(e, m); pintaVai(); } else releConversa(); } return; } conv.mensagens.push(m); if (m.id) e.dataset.id = m.id;
  if (aqui && S.conv !== conv && !S.conv.mensagens.some((y) => m.id && y.id === m.id)) S.conv.mensagens.push(m);
  if (aqui && (S.conv !== conv || !e.isConnected)) { guardaRascunho(); telaConversa(); } else if (aqui) { document.querySelectorAll('.ele .botoes button:nth-child(2)').forEach((x) => x.remove()); pinta(e, m); pintaVai(); ajeitaFontes(); desce(); } if (aqui) acabouCode(); atualiza().catch(() => 0);
}
function paraJa() { const b = $('#vai'); if (b) { b.disabled = true; b.setAttribute('aria-label', 'Parando'); } const e = $('#msgs .ele:last-child .etapa'); if (e) e.textContent = 'Parando'; $('.trab.vivo')?.classList.add('parando'); const x = S.saindo; if (x && x.id == null) x.parar = true; else manda('para', { conversa: x ? x.id : S.id }).catch(() => { if (b) b.disabled = false; }); }
async function envia() {
  if (V.on && vivaDigitou()) return;
  if (S.ocupado) { paraJa(); return; }
  let t = $('#msg'); const texto = t.value.trim(); if (S.anexos.some((a) => a.lendo)) { avisa('Espera um pouco, ainda estou lendo o arquivo.'); return; } if (!texto && !S.anexos.length) return;
  if (S.v === 'code') { if (!C.pasta) { avisa('Escolhe a pasta primeiro.'); return; } S.v = 'conversa'; telaConversa(); t = $('#msg'); }
  const n = (x) => +String(x).replace('t', ''), arqs = S.anexos.map((a) => a.id); S.conv.arquivos = [...(S.conv.arquivos || []), ...S.anexos.map((a) => ({ ...a, id: n(a.id) }))]; const m = { papel: 'eu', texto, extra: { arquivos: arqs.map(n) } };
  const desde = S.volta && S.volta.conv === S.conv ? S.volta.m : null; if (desde) { const i = S.conv.mensagens.indexOf(desde), ficou = (id) => arqs.map(n).includes(n(id)) || S.conv.mensagens.some((y) => (y.extra?.arquivos || []).includes(n(id))); S.conv.mensagens.splice(i); S.volta.tirados.filter((id) => !ficou(id)).forEach((id) => manda('arquivo/apaga', { id }).catch(() => 0)); [...$('#msgs').children].slice(i).forEach((x) => x.remove()); largaVolta(false); }
  $('.vazio')?.remove(); S.conv.mensagens.push(m); $('#msgs').append(mensagem(m)); S.rascunho[chaveR()] = ''; anotaRascunho(); S.anexos = []; pintaAnexos(); t.value = ''; cresce(t); const eraNova = !S.id;
  await corre('manda', { conversa: S.id, projeto: S.novaNo, temp: S.temp, texto, arquivos: arqs, modo: S.modo, agente: S.agente, janela: true, desde: desde ? desde.id : null, ...(emCode() && !S.id ? { pasta: S.conv.pasta, code: C.cfg } : {}) }, (id, conv) => { if (eraNova && !S.id && S.conv === conv) { S.id = id; if (!S.temp) history.replaceState(null, '', '#c' + id); } });
}
function refaz() { if (S.ocupado) return; const l = S.conv.mensagens; while (l.length && l[l.length - 1].papel !== 'eu') l.pop(); telaConversa(); corre('refaz', { conversa: S.id, modo: S.modo, janela: true }); }

// ---------- projeto ----------
async function telaProjeto() {
  const p = await pede('projeto', { id: S.id }), guarda = () => regra.value.trim() !== (p.regra || '').trim(), salvaRegra = tenta(async () => { await manda('projeto/muda', { id: p.id, regra: regra.value }); p.regra = regra.value; salva.hidden = true; avisa('Salvo.'); });
  const salva = h('button.claro', { type: 'button', hidden: true, onclick: () => salvaRegra() }, 'Salvar'), regra = h('textarea.campo', { 'aria-label': 'Como ele deve agir aqui', placeholder: 'Ex.: fala curto. Explica como se eu nunca tivesse visto. No fim, faz uma pergunta.', oninput: () => { salva.hidden = !guarda(); } }); regra.value = p.regra;
  const ent = h('input', { type: 'file', multiple: true, hidden: true, onchange: (e) => soltaNoProjeto([...e.target.files]) }), vivas = p.conversas.filter((c) => !c.arquivada);
  const comeca = async () => { const x = t.value.trim(); S.rascunho['p' + p.id] = ''; const an = S.anexos; nova(p.id); S.anexos = an; pintaAnexos(); $('#msg').value = x; cresce($('#msg')); if (x || an.length) await envia(); else $('#msg').focus(); };
  const t = h('textarea', { rows: '1', 'aria-label': 'Mensagem pra conversa nova', placeholder: 'Começar uma conversa em ' + p.nome, oninput: () => { S.rascunho['p' + p.id] = t.value; anotaRascunho(); cresce(t); }, onpaste: (e) => { const f = [...(e.clipboardData?.files || [])]; if (f.length) { e.preventDefault(); f.forEach((x) => anexa(x)); } }, onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); comeca(); } } }); t.value = S.rascunho['p' + p.id] || '';
  const arq = h('input', { type: 'file', multiple: true, hidden: true, onchange: (e) => { [...e.target.files].forEach((x) => anexa(x)); e.target.value = ''; } });
  const parte = (nome, sub, botao, ...f) => h('section', null, h('.titulo', null, h('h2', null, nome), botao), sub ? h('p.sub', null, sub) : null, ...f), quando = (c) => new Date(c.mexida * 1000).toLocaleDateString('pt-BR', { day: 'numeric', month: 'short' });
  meio.replaceChildren(h('.projeto.entra', null,
    h('.dentro', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), pasta(p.cor, 52), h('h1', null, p.nome), h('button.cinza', { type: 'button', onclick: () => editaProjeto(p) }, 'Editar')),
      h('form.comeca', { onsubmit: (e) => { e.preventDefault(); comeca(); } }, h('.anexos', { id: 'anexos', hidden: true }), t, h('.barra', null, arq, h('button.quadrado', { type: 'button', 'aria-label': 'Anexar arquivo ou imagem', title: 'Anexar só nesta conversa', onclick: () => arq.click() }, ic('clipe', 21)), h('span.onde', null, p.arquivos.length ? 'Ele já leu ' + p.arquivos.length + (p.arquivos.length === 1 ? ' arquivo' : ' arquivos') + ' deste projeto.' : 'Ele segue as instruções e a memória deste projeto.'), h('button.quadrado.manda', { type: 'submit', 'aria-label': 'Mandar' }, ic('manda')))),
      h('h2', null, vivas.length ? 'Conversas (' + vivas.length + ')' : 'Conversas'), vivas.length ? h('.papos', null, vivas.map((c) => { const l = linhaConversa(c); $('.item', l).append(h('small.dia', null, quando(c))); return l; })) : h('p.sub', null, 'Nenhuma ainda. Escreve aí em cima que a primeira nasce aqui dentro.')),
    h('aside.painel', { 'aria-label': 'Sobre o projeto' },
      parte('Como ele deve agir aqui', 'Vale pra toda conversa deste projeto.', salva, regra),
      parte('Arquivos que ele leu', p.arquivos.length ? null : 'Solte aqui PDF, Word, Excel, texto ou código. Nada sai do PC.', h('button.cinza', { type: 'button', onclick: () => ent.click() }, 'Escolher'), ent, ...p.arquivos.map((a) => h('.linha', null, h('b.tipo.' + a.tipo, null, a.tipo), h('span', null, a.nome, h('small', null, a.detalhe)), h('button.perigo', { type: 'button', 'aria-label': 'Tirar ' + a.nome, onclick: tenta(async () => { await manda('arquivo/apaga', { id: a.id }); telaProjeto(); }) }, 'Tirar')))),
      parte('Memória só daqui', p.memorias.length ? null : 'Quando você contar algo que vale guardar, eu pergunto.', null, ...p.memorias.map((m) => linhaMemoria(m, telaProjeto)))))); cresce(t); pintaAnexos();
}
const soltaNoProjeto = tenta(async (fs) => { for (const f of fs) { avisa('Lendo ' + f.name); await anexa(f, S.id); } await telaProjeto(); });

// ---------- memória ----------
function linhaMemoria(m, volta) { return h('.linha', null, h('div', null, h('b', null, m.texto), h('small', null, m.origem + ', em ' + new Date(m.quando * 1000).toLocaleDateString('pt-BR'))), h('span.vale' + (m.projeto ? '' : '.tudo'), null, m.projeto ? 'Só em ' + (m.projeto_nome || 'um projeto') : 'Vale em tudo'), h('button.cinza', { type: 'button', onclick: () => editaMemoria(m, volta) }, 'Corrigir'), h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('memoria/apaga', { id: m.id }); avisa('Esqueci.'); await atualiza(); volta(); }) }, 'Esquecer')); }
function chave(k, nome, g, p) { const on = S.d.ajustes[k]; return h('button.chave', { type: 'button', role: 'switch', 'aria-checked': String(on), onclick: tenta(async () => { await manda('ajuste', { chave: k, valor: !on }); await atualiza(); telaMemoria(); }) }, h('span', null, h('strong', null, nome), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p)), h('span.pino')); }
async function telaMemoria() {
  const { memorias } = await pede('memorias');
  meio.replaceChildren(h('.pagina.entra', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('h1', null, 'O que eu sei de você'), h('button.claro', { type: 'button', onclick: () => editaMemoria(null, telaMemoria) }, 'Contar uma coisa')), h('p.sub', null, 'Fica só neste PC. Você vê de onde veio, corrige e apaga. Se apagar, eu esqueço na hora.'),
    h('.chaves', null, chave('chat_memoria', 'Usar memória', 'ele não pergunta de novo o que você já contou', 'o que você guardar fica escrito num arquivo deste PC'), chave('chat_voz', 'Guardar os papos por voz', 'a conversa do “Ei Jarvis” aparece aqui e você continua digitando', 'o que você conversou por voz fica escrito num arquivo deste PC')),
    memorias.length ? memorias.map((m) => linhaMemoria(m, telaMemoria)) : h('p.sub', null, 'Nada guardado ainda. Me conta algo numa conversa que eu pergunto se guardo.')));
}

// ---------- janelinhas ----------
function janelinha(...f) { dlg.replaceChildren(...f.filter(Boolean)); if (!dlg.open) dlg.showModal(); }
const fecha = () => dlg.close(); const escolheProjeto = (v) => { const s = h('select.campo', { 'aria-label': 'Projeto' }, h('option', { value: '' }, 'Nenhum, conversa solta'), S.d.projetos.map((p) => h('option', { value: String(p.id) }, p.nome))); s.value = v ? String(v) : ''; return s; };
function editaProjeto(p, depois) {
  const n = h('input.campo', { placeholder: 'Ex.: Trabalho de redes', maxlength: '80', 'aria-label': 'Nome do projeto' }); n.value = p ? p.nome : ''; let cor = p ? p.cor : S.d.cores[S.d.projetos.length % S.d.cores.length]; const cs = h('.cores'), pc = () => cs.replaceChildren(...S.d.cores.map((c, i) => h('button', { type: 'button', fundo: c, 'aria-label': 'Cor ' + (i + 1), 'aria-pressed': String(c === cor), onclick: () => { cor = c; pc(); } }))); pc();
  janelinha(h('h2', null, p ? 'Editar projeto' : 'Projeto novo'), h('p', null, 'Uma pasta com conversas, arquivos e memória de um assunto só.'), n, cs, h('.fim', null, p ? h('button.perigo', { type: 'button', onclick: () => apagaProjeto(p) }, 'Apagar projeto') : null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { if (!n.value.trim()) { n.focus(); return; } const r = p ? await manda('projeto/muda', { id: p.id, nome: n.value, cor }) : await manda('projeto/novo', { nome: n.value, cor }); fecha(); await atualiza(); if (depois) await depois(r.id, n.value.trim()); else abre('p' + (p ? p.id : r.id)); }) }, p ? 'Salvar' : 'Criar'))); n.focus();
}
function apagaProjeto(p) { const vai = (c) => tenta(async () => { const aqui = S.v === 'projeto' ? S.id === p.id : S.conv?.projeto === p.id; await manda('projeto/apaga', { id: p.id, com_conversas: c }); fecha(); await atualiza(); if (aqui) nova(); }); janelinha(h('h2', null, 'Apagar “' + p.nome + '”?'), h('p', null, 'Os arquivos lidos e a memória deste projeto somem de vez. As conversas podem ficar soltas ou ir junto.'), h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.cinza', { type: 'button', onclick: vai(false) }, 'Apagar e manter as conversas'), h('button.perigo', { type: 'button', onclick: vai(true) }, 'Apagar tudo'))); }
function opcoes(c) {
  const n = h('input.campo', { maxlength: '90', 'aria-label': 'Nome da conversa' }), s = escolheProjeto(c.projeto); n.value = c.nome;
  janelinha(h('h2', null, 'Organizar conversa'), h('label', null, 'Nome'), n, c.pasta ? null : h('label', null, 'Projeto'), c.pasta ? null : s, h('.fim', null, h('button.perigo', { type: 'button', onclick: () => janelinha2(c) }, 'Apagar'), h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { await manda('conversa/muda', { id: c.id, nome: n.value, projeto: s.value }); fecha(); await atualiza(); abre('c' + c.id); }) }, 'Salvar')));
}
function janelinha2(c) { dlg.replaceChildren(h('h2', null, 'Apagar “' + c.nome + '”?'), h('p', null, c.pasta ? 'Some a conversa e o que dava pra desfazer por ela. Os arquivos da pasta ficam como estão.' : 'Some de vez deste PC. O que virou memória continua guardado.'), h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('conversa/apaga', { id: c.id }); fecha(); await atualiza(); if (naTela(c)) { if (c.pasta) novaCode(c.pasta); else nova(); } else if (S.v === 'projeto') await telaProjeto(); }) }, 'Apagar'))); }
function editaMemoria(m, volta) { const t = h('textarea.campo', { maxlength: '300', 'aria-label': 'O que lembrar', placeholder: 'Ex.: Você prefere andar a pé e detesta fila.' }), s = escolheProjeto(m ? m.projeto : null); s.firstChild.textContent = 'Vale em tudo'; t.value = m ? m.texto : ''; janelinha(h('h2', null, m ? 'Corrigir' : 'Contar uma coisa'), t, h('label', null, 'Onde vale'), s, h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { if (!t.value.trim()) { t.focus(); return; } await manda(m ? 'memoria/muda' : 'memoria/nova', { id: m && m.id, texto: t.value, projeto: s.value }); fecha(); await atualiza(); volta(); }) }, 'Guardar'))); t.focus(); }

// ---------- soltar arquivo, pulso ----------
let _dentro = 0; addEventListener('dragenter', (e) => { if ([...e.dataTransfer.types].includes('Files') && ['conversa', 'projeto', 'code'].includes(S.v)) { _dentro++; $('#solta').hidden = false; } }); addEventListener('dragleave', () => { if (--_dentro <= 0) { _dentro = 0; $('#solta').hidden = true; } }); addEventListener('dragover', (e) => e.preventDefault());
addEventListener('drop', (e) => { e.preventDefault(); _dentro = 0; $('#solta').hidden = true; const fs = [...e.dataTransfer.files]; if (!fs.length) return; const c = $('.comeca')?.getBoundingClientRect(), noTexto = c && e.clientX >= c.left && e.clientX <= c.right && e.clientY >= c.top && e.clientY <= c.bottom; if (S.v === 'projeto' && !noTexto) soltaNoProjeto(fs); else if (['conversa', 'projeto', 'code'].includes(S.v)) fs.forEach((f) => anexa(f)); });
addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); if (L.fino) dobraLado(false); $('#busca')?.focus(); } if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'b') { e.preventDefault(); dobraLado(); } if (e.key === 'Escape' && !dlg.open) { if (S.ocupado) paraJa(); painel.classList.remove('aberta'); lado.classList.remove('aberta'); } });
async function pulso() {
  try { const r = await pede('pulso'); S.aoPulsar?.(true); if (S.caiu) { S.caiu = false; avisa('O Jarvis voltou.'); await atualiza(); } S.d.onde = r.onde; pintaOnde(r.onde); if (String(S.d.andando) !== String(r.andando) || String(S.d.esperando || []) !== String(r.esperando)) { S.d.andando = r.andando; S.d.esperando = r.esperando; desenhaLado(); } if (r.abrir) await abre(r.abrir); if (r.vivo) await vivaPorVoz(r.vivo); else if (r.abrir) ; else if (r.mudou !== S.mudou && !S.ocupado) { await atualiza(); if (S.v === 'conversa' && S.id && !S.temp && !dlg.open) { const era = S.id, c = await pede('conversa', { id: era }).catch(() => null); if (c && !S.ocupado && S.id === era && S.v === 'conversa' && c.mensagens.length !== S.conv.mensagens.length) { guardaRascunho(); S.conv = c; telaConversa(); } } } if (!S.ocupado && S.v === 'conversa' && r.andando.includes(String(S.id))) { await releConversa(); assiste(); } }
  catch { S.aoPulsar?.(false); if (!S.caiu) { S.caiu = true; if (!S.aoPulsar) avisa('O Jarvis fechou ou está reiniciando. Assim que ele voltar, eu volto.'); } }
}
(async () => {
  if (document.readyState === 'loading') await new Promise((ok) => document.addEventListener('DOMContentLoaded', ok));  // os outros arquivos da tela chegam depois deste: sem esperar, às vezes ela abria pela metade
  if (typeof naAba !== 'function' && !sessionStorage.getItem('denovo')) { sessionStorage.setItem('denovo', '1'); location.reload(); return; }  // um deles não veio: tenta mais uma vez
  try { sessionStorage.removeItem('denovo'); await atualiza(); const viva = (S.d.andando || []).find((x) => /^\d+$/.test(x)), ir = viva ? 'c' + viva : location.hash.slice(1); if (/^(?:c\d+|p\d+|memoria|ferramentas|code)$/.test(ir)) await abre(ir); if (!meio.childNodes.length) nova(); setInterval(pulso, 2500); pulso(); } catch (e) { meio.replaceChildren(h('.pagina', null, h('h1', null, 'Não consegui abrir o chat'), h('p.sub', null, e.message))); } })();
