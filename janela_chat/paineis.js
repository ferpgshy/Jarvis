'use strict';
// Os painéis de escolha do chat e do Code. É uma folha só, que abre em cima de onde se escreve: mesma cara em tudo, setas andam, Enter escolhe, Esc ou um clique fora fecha.
Object.assign(I, { raio: 'M13 3L5 14h6l-1 7 8-11h-6z', cabeca: 'M9 20v-3H7a2 2 0 0 1-2-2v-2l-1.500-1L5 9a7 7 0 1 1 11.500 6.500V20M10 9a2 2 0 1 1 2 2v1.500', mao: 'M8 12V6a1.500 1.500 0 0 1 3 0v5M11 10V4.500a1.500 1.500 0 0 1 3 0V11M14 7a1.500 1.500 0 0 1 3 0v7a6 6 0 0 1-6 6c-3 0-4.500-2-6.500-6a1.500 1.500 0 0 1 2.500-1.500L8 14', lapis: 'M4 20l1-4.500L15.500 5l3.500 3.500L8.500 19zM13.500 7l3.500 3.500', mapa: 'M9 6h11M9 12h11M9 18h11M4.500 6h.01M4.500 12h.01M4.500 18h.01', aberto: 'M6 11h12v9H6zM9 11V7a3 3 0 0 1 5.800-1', estrela: 'M12 4l2.400 5 5.600.8-4 3.900 1 5.500-5-2.700-5 2.700 1-5.500-4-3.900 5.600-.8z', loja: 'M4 9l1.500-5h13L20 9zM5.500 9v11h13V9M10 20v-6h4v6', pessoa: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.500 20a7.500 7.500 0 0 1 15 0', alvo: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z' });
const num = (x) => String(x).replace('.', ','), milhar = (n) => (n >= 1000 ? num((n / 1000).toFixed(n >= 1e5 ? 0 : 1).replace(/\.0$/, '')) + ' mil' : String(n));
const gp = (x) => (x.ganha || x.perde ? h('span.gp', null, x.ganha ? h('span', null, h('i.g', null, 'Ganha'), x.ganha) : null, x.perde ? h('span', null, h('i.p', null, 'Perde'), x.perde) : null) : null);

// ---------- a folha ----------
const folhaAberta = (q) => { const d = $('#modos'); return !!d && !d.hidden && (!q || d.dataset.qual === q); };
function fechaPainel() { const d = $('#modos'); if (d) { d.hidden = true; d.dataset.qual = ''; } document.querySelectorAll('.barra [aria-expanded]').forEach((x) => x.setAttribute('aria-expanded', 'false')); }
/** Abre (ou fecha, se já era ela) a folha daquele botão. -> o lugar de pôr o conteúdo, ou null se fechou. */
function abreFolha(qual, larg) { const d = $('#modos'); if (!d) return null; const era = folhaAberta(qual); fechaPainel(); if (era) return null; d.hidden = false; d.dataset.qual = qual; d.dataset.larg = larg; d.scrollTop = 0; $('#' + qual)?.setAttribute('aria-expanded', 'true'); return d; }
function poeFolha(...f) { const d = $('#modos'); d.replaceChildren(...f.flat(3).filter(Boolean)); arrumaFolha(); }
function arrumaFolha() { const d = $('#modos'); if (!d || d.hidden) return; const f = d.parentElement.getBoundingClientRect(), b = $('#' + d.dataset.qual)?.getBoundingClientRect(), w = Math.min(+d.dataset.larg || 460, f.width - 2); d.style.width = w + 'px'; d.classList.toggle('estreita', w < 720); d.style.left = Math.max(0, Math.min((b ? b.left - f.left : 0) - 12, f.width - w - 2)) + 'px'; d.style.maxHeight = Math.max(200, Math.min(780, f.top - 18)) + 'px'; }
addEventListener('resize', arrumaFolha);
document.addEventListener('pointerdown', (e) => { const d = $('#modos'); if (d && !d.hidden && !d.contains(e.target) && !e.target.closest('[aria-expanded=true]') && !e.target.closest('dialog') && !(d.dataset.qual === 'skill' && e.target.id === 'msg')) fechaPainel(); });
document.addEventListener('keydown', (e) => {
  const d = $('#modos'); if (!d || d.hidden || dlg.open) return;
  if (e.key === 'Escape') { const q = d.dataset.qual; e.preventDefault(); e.stopPropagation(); fechaPainel(); ($('#' + q) || $('#msg'))?.focus(); return; }
  if (e.target.id === 'msg' || !['ArrowDown', 'ArrowUp'].includes(e.key) || !(d.contains(e.target) || e.target.getAttribute('aria-expanded') === 'true')) return;
  const l = [...d.querySelectorAll('[data-op]')].filter((x) => x.offsetParent); if (!l.length) return; e.preventDefault(); const i = l.indexOf(document.activeElement); l[(i + (e.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length].focus();
}, true);
const cabF = (t, sub, ...mais) => h('.cabf', null, h('div', null, h('b', null, t), sub ? h('small', null, sub) : null), ...mais);
const opcaoF = (o) => h('button.op', { type: 'button', role: 'menuitemradio', 'aria-checked': String(!!o.on), 'data-op': '', disabled: !!o.trava, onclick: o.faz, onfocus: o.foco, title: o.dica }, o.rosto || h('span.opi', null, ic(o.icone, 19)), h('span.opt', null, h('b', null, o.nome, o.selo ? h('em', null, o.selo) : null), o.sub ? h('small', null, o.sub) : null, gp(o)), o.on ? h('span.opon', null, ic('feito', 18)) : null);
const interruptor = (nome, icone, on, x, faz, trava) => h('button.op.liga', { type: 'button', role: 'switch', 'aria-checked': String(!!on), 'data-op': '', disabled: !!trava, onclick: faz }, h('span.opi', null, ic(icone, 19)), h('span.opt', null, h('b', null, nome), gp(x)), h('i.pino'));

// ---------- rápido ou pensar ----------
const JEITOS = [{ id: 'rapido', icone: 'raio', nome: 'Rápido', ganha: 'resposta quase na hora', perde: 'erra mais em conta e em pergunta difícil' }, { id: 'pensar', icone: 'cabeca', nome: 'Pensar mais', ganha: 'acerta mais em conta, código e plano', perde: 'demora mais pra começar a responder' }];
function pintaModo() { const b = $('#modo'), j = JEITOS.find((x) => x.id === S.modo) || JEITOS[0]; if (b) b.replaceChildren(ic(j.icone, 17), h('span', null, j.nome)); }
function abreModos() { if (!abreFolha('modo', 440)) return; poeFolha(cabF('Como eu respondo'), JEITOS.map((j) => opcaoF({ ...j, on: S.modo === j.id, faz: () => { S.modo = j.id; pintaModo(); fechaPainel(); $('#msg')?.focus(); manda('ajuste', { chave: 'chat_modo', valor: j.id }).catch(() => 0); } }))); }

// ---------- o Code: permissão e capacidade ----------
const CARA_PERM = { pergunta: 'mao', edita: 'lapis', plano: 'mapa', livre: 'aberto' };
function abrePerm() { if (abreFolha('cperm', 540)) poeFolha(cabF('O que ele faz sem perguntar'), C.d.permissoes.map((o) => opcaoF({ ...o, icone: CARA_PERM[o.id] || 'escudo', on: C.cfg.perm === o.id, faz: async () => { await mudaCfg({ perm: o.id }); fechaPainel(); $('#msg')?.focus(); } }))); }
function abreForca() { if (abreFolha('cforca', 560)) pintaForca(); }
function pintaForca() {
  const c = C.cfg, fs = C.d.forcas, i = Math.max(0, fs.findIndex((x) => x.id === c.forca)), o = fs[i], muda = async (d) => { await mudaCfg(d); if (folhaAberta('cforca')) pintaForca(); };
  const anda = (e) => { const p = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (!p) return; e.preventDefault(); const n = fs[Math.max(0, Math.min(fs.length - 1, i + p))]; if (n.id !== c.forca) muda({ forca: n.id }).then(() => $('.regua [aria-checked=true]')?.focus()); };
  poeFolha(cabF('Capacidade', c.ultra ? 'Com o Ultracode ligado, vale tudo da Máxima e mais.' : 'Quanto ele se esforça antes de entregar.'),
    h('.regua' + (c.ultra ? '.cheia' : ''), { role: 'radiogroup', 'aria-label': 'Capacidade', onkeydown: anda }, h('i.trilhor', null, h('i', { fundo: null })), fs.map((x, k) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(!c.ultra && k === i), tabindex: k === i ? '0' : '-1', class: c.ultra || k <= i ? 'ate' : null, disabled: c.ultra, onclick: () => muda({ forca: x.id }) }, h('i'), x.nome))),
    h('.dizf2', null, gp(c.ultra ? C.d.ultra : o)), h('.riscof'),
    interruptor('Modo ágil', 'raio', c.agil, C.d.agil, () => muda({ agil: !c.agil })), interruptor('Ultracode', 'estrela', c.ultra, c.ultra ? {} : C.d.ultra, () => muda({ ultra: !c.ultra })));
  const t = $('.trilhor i'); if (t) t.style.width = (c.ultra ? 100 : (i * 100) / (fs.length - 1)) + '%';
}

// ---------- a IA ----------
const botaoModelo = (nome) => h('button.cinza.cb', { type: 'button', id: 'cmodelo', title: 'A IA que responde', 'aria-expanded': 'false', onclick: tenta(abreModelo) }, ic('chip', 17), h('span', null, nome || 'IA local'));
const estadoIA = (m) => (m.atual ? 'Em uso' : m.tem ? 'No PC' : num(m.gb) + ' GB');
async function abreModelo() { if (!abreFolha('cmodelo', 940)) return; if (!C.d) poeFolha(h('.esperaf', null, h('i.gira'), 'Vendo as IAs')); await codeDados(); if (folhaAberta('cmodelo')) pintaModelos((C.d.modelos.find((m) => m.atual) || C.d.modelos[0]).id); }
function pintaModelos(id) {
  const ms = C.d.modelos, d = h('.iad', { 'aria-live': 'polite' }), l = h('.ial', { role: 'menu', 'aria-label': 'IAs' });
  const mostra = (m) => { l.querySelectorAll('.op').forEach((x) => x.classList.toggle('vendo', x.dataset.id === m.id)); d.replaceChildren(...detalheIA(m)); if ($('#modos').classList.contains('estreita')) l.querySelector('[data-id="' + m.id + '"]').after(d); arrumaFolha(); };
  l.append(...ms.map((m) => { const b = opcaoF({ nome: m.nome, sub: m.lema, icone: 'chip', on: m.atual, selo: m.recomendada ? 'Boa pro seu PC' : '', faz: () => mostra(m), foco: () => mostra(m) }); b.dataset.id = m.id; b.setAttribute('role', 'menuitem'); $('.opi', b).replaceWith(anelIA(m)); if (!m.atual) b.append(h('span.estado' + (m.tem ? '.tem' : ''), null, estadoIA(m))); return b; }));
  poeFolha(cabF('Qual IA responde', 'Uma pro Jarvis inteiro: voz, chat e Code. Todas rodam no seu PC, sem limite.'), h('.ias', null, l, d)); mostra(ms.find((m) => m.id === id) || ms[0]);
}
/** O anel ao lado do nome: quanto ela acertou no total, sem número pra decifrar. */
function anelIA(m) { const p = m.medidas ? Math.round((m.medidas.chat + m.medidas.code + m.medidas.voz) / 3) : 0, s = document.createElementNS(NS, 'svg'), c = (cor, d) => { const e = document.createElementNS(NS, 'circle'); for (const [k, v] of Object.entries({ cx: 17, cy: 17, r: 14, fill: 'none', stroke: cor, 'stroke-width': 3, 'stroke-linecap': 'round', ...(d ? { 'stroke-dasharray': d, transform: 'rotate(-90 17 17)' } : {}) })) e.setAttribute(k, v); return e; }; for (const [k, v] of Object.entries({ viewBox: '0 0 34 34', width: 34, height: 34, 'aria-hidden': 'true' })) s.setAttribute(k, v); s.append(c('#2c2c34'), c(m.atual ? '#22d3ee' : '#7a8594', (p * 88) / 100 + ' 88')); const e = h('span.opi.anel', { title: 'Acerto no total da minha prova: ' + p + '%' }, s, h('i', null, m.nome[0])); return e; }
function detalheIA(m) {
  const x = m.medidas, barra = (t, v, dica) => h('.med', { title: dica }, h('span', null, t), h('i.tr', null, (() => { const i = h('i'); i.style.width = v + '%'; return i; })()), h('b', null, v >= 93 ? 'Ótima' : v >= 84 ? 'Muito boa' : v >= 70 ? 'Boa' : v >= 50 ? 'Média' : 'Baixa'));
  return [h('.iat', null, h('div', null, h('b', null, m.nome), h('small', null, m.lema + '. Feita por ' + m.feita + '.'))),
    x ? h('.meds', null, barra('Rapidez', x.rapidez, x.palavras + ' palavras por segundo na minha prova'), barra('Conversa', x.chat, 'Acertou ' + x.chat + '% das perguntas do chat'), barra('Code', x.code, 'Fez certo ' + x.code + '% dos pedidos do Code'), barra('Ouvir você', x.voz, 'Entendeu certo ' + x.voz + '% dos pedidos por voz')) : null,
    h('.cabeia.' + m.cabe, null, ic(m.cabe === 'sim' ? 'feito' : 'chip', 17), { sim: 'Cabe inteira na sua placa de vídeo', aperta: 'Não cabe inteira na sua placa: parte vai pro processador e ela fica mais lenta', sem: 'Aqui ela roda no processador, mais devagar que numa placa de vídeo' }[m.cabe] || ''), gp(m),
    h('.fimia', null, m.atual ? h('button.cinza', { type: 'button', disabled: true }, 'É a que está em uso') : h('button.forte', { type: 'button', onclick: () => pedeModelo(m) }, m.tem ? 'Usar esta' : 'Baixar e usar (' + num(m.gb) + ' GB)'), h('details.medi', null, h('summary', null, 'Como eu medi'), h('p', null, 'Todas fizeram a mesma prova: perguntas no chat, pedidos no Code e pedidos por voz, numa RTX 5070. No seu PC a velocidade muda. ' + m.notas + '.')))];
}

// ---------- agentes ----------
const CARA_AG = { pesquisador: 'lupa', estudos: 'livro', ajudante: 'visto', navegador: 'fora', copiloto: 'pc' };
function rosto(a, t = 44) { const e = h('span.rosto', { 'aria-hidden': 'true' }, a.avatar ? a.avatar : a.chave && CARA_AG[a.chave] ? ic(CARA_AG[a.chave], Math.round(t * 0.5)) : (a.nome || '?').trim()[0].toUpperCase()); e.style.width = e.style.height = t + 'px'; e.style.fontSize = Math.round(t * (a.avatar ? 0.55 : 0.42)) + 'px'; e.style.color = a.cor; e.style.background = a.cor + '26'; return e; }
const rostoMeu = (t) => { const e = h('span.rosto.eu2', { 'aria-hidden': 'true' }, h('img', { src: '/icone.svg', alt: '' })); e.style.width = e.style.height = t + 'px'; return e; };
function pintaAgente() { const b = $('#agente'); if (!b) return; const a = agenteDe(S.agente); b.replaceChildren(a ? rosto(a, 24) : ic('pessoa', 17), h('span', null, a ? a.nome : naAba() ? 'Jarvis' : 'Sem agente')); b.classList.toggle('com', !!a); }
function usaAgente(id) { S.agente = id; pintaAgente(); fechaPainel(); $('#msg')?.focus(); }
const fichaA = (a, on, faz, selo) => h('button.ag', { type: 'button', 'data-op': '', 'aria-pressed': on == null ? null : String(on), onclick: faz }, a.rosto || rosto(a), h('span', null, h('b', null, a.nome), h('small', null, a.descricao)), selo ? h('em', null, selo) : null);
function abreAgentes() { if (abreFolha('agente', 1080)) pintaAgentes('meus'); }
function pintaAgentes(aba) {
  const corpo = h('.agc'), q = h('input.campo', { placeholder: aba === 'loja' ? 'Procurar na loja: currículo, inglês, receita' : 'Procurar nos meus', 'aria-label': 'Procurar agente', oninput: () => busca() });
  const abas = h('.segm', { role: 'group', 'aria-label': 'Onde procurar' }, [['meus', 'Meus'], ['loja', 'Loja']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(k === aba), onclick: () => pintaAgentes(k) }, k === 'loja' ? ic('loja', 16) : null, t)));
  const meus = () => { const t = q.value.trim().toLowerCase(), pj = projDe(S.conv && S.conv.projeto), daqui = (a) => (pj && pj.agentes.includes(a.id) ? 0 : 1), l = S.d.agentes.filter((a) => !t || (a.nome + ' ' + a.descricao).toLowerCase().includes(t)).sort((a, b) => daqui(a) - daqui(b)); corpo.replaceChildren(h('.ags', null, t ? null : fichaA({ rosto: rostoMeu(44), nome: naAba() ? 'Jarvis' : 'Sem agente', descricao: naAba() ? 'Trabalho do meu jeito, sem seguir nenhum agente.' : 'Conversa normal: pesquiso, mostro a fonte e respondo. É o mais rápido.' }, S.agente == null, () => usaAgente(null)), l.map((a) => fichaA(a, S.agente === a.id, () => usaAgente(a.id), daqui(a) ? null : 'Deste projeto'))), t && !l.length ? h('p.nadaf', null, 'Nenhum seu com esse nome. ', h('button.link', { type: 'button', onclick: () => { const v = q.value; pintaAgentes('loja'); const n = $('#modos .campo'); n.value = v; n.dispatchEvent(new Event('input')); } }, 'Procurar na loja')) : ''); };
  const loja = aba === 'loja' ? lojaAgentes(corpo, q) : null, busca = () => (aba === 'loja' ? loja.busca() : meus());
  poeFolha(h('.cabf', null, abas, q, h('button.cinza', { type: 'button', onclick: () => { fechaPainel(); criaAgente(); } }, ic('mais', 16), 'Criar o meu')), corpo); if (aba === 'meus') meus(); else loja.busca(); q.focus();
}
const criaAgente = tenta(async () => { await abre('ferramentas'); editaAgente(null); });
/** A loja de agentes, desenhada dentro de corpo. Serve na folha e na página. */
function lojaAgentes(corpo, q) {
  let cat = '', pag = 0, vez = 0, tempo = 0; const chips = h('.chips'), grade = h('.ags'), pe = h('.pel'), conta = h('p.nadaf'); corpo.replaceChildren(chips, grade, conta, pe);
  const traz = async (mais) => {
    const n = ++vez; if (!mais) { pag = 0; if (!grade.childNodes.length) grade.replaceChildren(...esqueleto(8)); } pe.replaceChildren();
    try {
      const r = await pede('loja/agentes', { q: q.value.trim(), c: cat, p: pag }); if (n !== vez) return;
      chips.replaceChildren(...[{ id: '', nome: 'Todos', n: r.todos }, ...r.categorias].map((c) => h('button', { type: 'button', 'aria-pressed': String(c.id === cat), onclick: () => { cat = c.id; traz(); } }, c.nome, h('small', null, c.n))));
      const l = r.itens.map((a) => fichaA(a, null, () => verAgente(a.id), a.ja ? 'Já é seu' : null)); if (mais) grade.append(...l); else grade.replaceChildren(...l);
      const tit = grade.closest('.lojas')?.querySelector('h2'); if (tit) tit.textContent = 'Loja de agentes: ' + r.todos + ' prontos'; conta.textContent = r.total ? '' : 'Nada com “' + q.value.trim() + '”. Tenta outra palavra, ou cria o seu.'; if (r.mais) pe.replaceChildren(h('button.cinza', { type: 'button', onclick: () => { pag++; traz(true); } }, 'Mostrar mais (' + (r.total - (pag + 1) * 24) + ')')); arrumaFolha();
    } catch (e) { if (n === vez) { grade.replaceChildren(); conta.textContent = e.message; pe.replaceChildren(h('button.cinza', { type: 'button', onclick: () => traz() }, 'Tentar de novo')); } }
  };
  return { busca: () => { clearTimeout(tempo); tempo = setTimeout(traz, q.value ? 160 : 0); } };
}
const esqueleto = (n) => Array.from({ length: n }, () => h('.ag.vaga', null, h('span.rosto'), h('span', null, h('b'), h('small'))));
const verAgente = tenta(async (id) => {
  const v = ALVO; avisaLe(); const a = await pede('loja/agente', { id }), ja = S.d.agentes.length, b = (cl, t, usa) => h('button.' + cl, { type: 'button', onclick: tenta(async (e) => { e.target.disabled = true; try { const r = await manda('loja/agente/poe', { id }); await atualiza(); fecha(); if (usa) { if (!$('#agente')) await nova(); usaAgente(r.id); avisa(a.nome + ' está nesta conversa.'); } else { avisa(S.d.agentes.length > ja ? a.nome + ' agora é seu.' : a.nome + ' já era seu.'); if (S.v === 'ferramentas') telaFerramentas(); } } finally { e.target.disabled = false; } }) }, t);
  dlgLargo(h('.cabeca2', null, rosto(a, 68), h('div', null, h('h2', null, a.nome), h('p', null, a.descricao), h('small', null, a.area + ' · por ' + (a.autor || 'autor não informado') + ' · LobeHub, licença ' + a.licenca))),
    a.alertas.length ? h('ul.alertas', null, a.alertas.map((x) => h('li', null, x))) : null, gp({ ganha: 'ele já chega sabendo trabalhar nesse assunto', perde: 'o texto foi escrito por outra pessoa, e o agente do LobeHub não tem revisão minha. Ele só lê e pesquisa: mexer no PC, só se você liberar em Editar' }),
    h('.rot', null, 'O que ele vai seguir'), h('pre.comando.alto', { tabindex: '0' }, a.instrucoes), a.cortou ? h('p', null, 'É comprido: eu uso as primeiras 12 mil letras.') : null, h('.fim', null, ...(v ? [h('button.cinza', { type: 'button', onclick: () => vincula(v.p, 'agentes', v.volta, 'loja') }, 'Voltar'), h('button.forte', { type: 'button', onclick: tenta(async (e) => { e.target.disabled = true; try { const r = await manda('loja/agente/poe', { id }); await vinculaAgente(v.p, r.id); fecha(); avisa(a.nome + ' agora trabalha em ' + v.p.nome + '.'); await v.volta(); } finally { e.target.disabled = false; } }) }, 'Vincular a ' + v.p.nome)] : [h('button.cinza', { type: 'button', onclick: fecha }, 'Fechar'), b('cinza', 'Só guardar', false), b('forte', 'Usar agora', true)])));
});
const avisaLe = () => { dlgLargo(h('.esperaf', null, h('i.gira'), 'Buscando')); };

// ---------- "/": as skills ----------
let _sk = 0;
function sugereSkill(t) {
  const m = /^\/([\w-]*)$/.exec(t.value), d = $('#modos'); if (!d) return; if (!m) { if (d.dataset.qual === 'skill') fechaPainel(); return; }
  const q = m[1].toLowerCase(), l = S.d.skills.filter((s) => s.id.includes(q)).slice(0, 40); if (!folhaAberta('skill')) { abreFolha('skill', 620); } _sk = 0;
  const poe = (s) => { t.value = '/' + s.id + ' '; fechaPainel(); t.focus(); };
  poeFolha(cabF('Skills', l.length ? 'Setas escolhem, Enter usa.' : 'Nenhuma sua com esse nome.'), l.map((s, i) => { const b = opcaoF({ nome: s.nome, sub: s.descricao.split(/Use quando/)[0], icone: 'estrela', selo: '/' + s.id, faz: () => poe(s) }); b.classList.toggle('vendo', !i); b.tabIndex = -1; return b; }), opcaoF({ nome: 'Procurar mais na loja', sub: 'Skills prontas do catálogo aberto skills.sh', icone: 'loja', faz: () => { t.value = ''; fechaPainel(); abreLoja('skills'); } })); marcaSk();
}
function marcaSk() { const l = [...document.querySelectorAll('#modos .op')]; l.forEach((x, i) => x.classList.toggle('vendo', i === _sk)); l[_sk]?.scrollIntoView({ block: 'nearest' }); }
function teclaSkill(e) {
  if (!folhaAberta('skill')) return false; const l = [...document.querySelectorAll('#modos .op')];
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); _sk = (_sk + (e.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length; marcaSk(); return true; }
  if (e.key === 'Tab' || (e.key === 'Enter' && !e.shiftKey)) { e.preventDefault(); l[_sk]?.click(); return true; } return false;
}
const abreLoja = (aba) => { F_ABA = aba; return abre('ferramentas').then(() => $('.lojas')?.scrollIntoView({ block: 'start' })); };

// ---------- a loja de skills ----------
function lojaSkills(corpo, q) {
  let tema = 'Em destaque', vez = 0, tempo = 0; const chips = h('.chips'), grade = h('.ags.sks'), conta = h('p.nadaf'); corpo.replaceChildren(chips, conta, grade);
  const cartao = (s) => { const e = h('button.ag.sk', { type: 'button', onclick: () => verSkill(s.id) }), pinta = () => e.replaceChildren(...[h('span', null, h('b', null, s.pt ? s.pt.titulo : s.bonito), h('small', { lang: s.pt ? null : 'en' }, s.pt ? s.pt.faz : s.descricao), h('i.pes', null, s.autor.split('/')[0], s.vezes ? ' · ' + milhar(s.vezes) + (s.vezes === 1 ? ' instalação' : ' instalações') : null, s.programas || s.fora ? h('u', { title: s.programas ? 'Traz programa junto. Aqui programa de skill nunca roda.' : 'O texto manda usar um programa, conta ou servidor de outra empresa.' }, s.programas ? 'parte não funciona aqui' : 'depende de outro programa') : null)), s.ja ? h('em', null, 'Já é sua') : null].filter(Boolean)); pinta(); e.poe = (pt) => { s.pt = pt; pinta(); }; e.s = s; return e; };
  // com a IA na placa e o PC livre, os cartões vão virando português um por um. No processador, só traduz o que a pessoa abrir.
  const traduz = async (n) => { for (const e of [...grade.children].filter((x) => x.s && !x.s.pt).slice(0, 12)) { const o = S.d.onde; if (n !== vez || !grade.isConnected || o.lugar !== 'gpu' || o.jogo || !o.ia || S.ocupado || dlg.open) return; const r = await manda('loja/skill/explica', { id: e.s.id }).catch(() => null); if (n !== vez) return; if (r && r.pt) e.poe(r.pt); } };
  const traz = async () => {
    const n = ++vez, p = q.value.trim() || tema; conta.textContent = ''; grade.replaceChildren(...esqueleto(8));
    try {
      const r = await pede('loja/skills', { q: p }); if (n !== vez) return;
      chips.replaceChildren(...r.temas.map((t) => h('button', { type: 'button', 'aria-pressed': String(!q.value.trim() && t === tema), onclick: () => { q.value = ''; tema = t; traz(); } }, t)));
      grade.replaceChildren(...r.itens.map(cartao)); conta.textContent = !r.itens.length ? 'Nada com “' + p + '” no catálogo. Tenta outra palavra.' : r.longe ? 'Não achei nada só de “' + p + '”. Estas são as mais próximas.' : q.value.trim() && r.busca ? 'O catálogo é em inglês: procurei por “' + r.busca + '”.' : ''; traduz(n);
    } catch (e) { if (n === vez) { grade.replaceChildren(h('button.cinza', { type: 'button', onclick: traz }, 'Tentar de novo')); conta.textContent = e.message; } }
  };
  return { busca: () => { clearTimeout(tempo); if (q.value.trim().length === 1) return; tempo = setTimeout(traz, q.value ? 450 : 0); } };
}
const NOTA = { pass: ['ok', 'Passou'], warn: ['olho', 'Atenção'], fail: ['ruim', 'Reprovou'] };
const verSkill = tenta(async (id) => {
  const v = ALVO; avisaLe(); const s = await pede('loja/skill', { id }), faz = h('.explica'), tit = h('h2', null, s.pt ? s.pt.titulo : s.bonito);
  const pinta = (pt) => { if (pt) tit.textContent = pt.titulo; faz.replaceChildren(...(pt ? [h('p', null, pt.faz), h('p', null, pt.quando), h('p.frs', null, 'Entra sozinha quando você pedir: ', pt.frases.map((x) => h('span', null, '“' + x + '”')))] : [h('p', { lang: 'en' }, s.descricao)])); };
  pinta(s.pt); if (!s.pt && S.d.onde.ia) { faz.append(h('.esperaf', null, h('i.gira'), 'Lendo a skill pra te contar em português')); manda('loja/skill/explica', { id }).then((r) => pinta(r.pt)).catch(() => pinta(null)); }
  const poe = (liga) => tenta(async (e) => { e.target.disabled = true; try { await manda('loja/skill/poe', { id, liga }); await atualiza(); fecha(); avisa(liga ? 'Pronto. Ela entra sozinha, ou você chama com / no chat.' : 'Guardei desligada.'); if (S.v === 'ferramentas') telaFerramentas(); } finally { e.target.disabled = false; } });
  dlgLargo(h('.cabeca2', null, h('span.rosto.sk2', { 'aria-hidden': 'true' }, ic('estrela', 34)), h('div', null, tit, h('small', null, s.nome + ' · por ' + s.autor + ' · ' + milhar(s.vezes) + ' instalações' + (s.licenca ? ' · ' + s.licenca : '')))), faz,
    s.auditorias.length ? h('.audits', null, s.auditorias.map((a) => h('span.' + NOTA[a.nota][0], { title: a.resumo }, ic(a.nota === 'pass' ? 'feito' : 'escudo', 15), a.quem + ': ' + NOTA[a.nota][1].toLowerCase()))) : h('p.nadaf', null, 'O skills.sh ainda não tem auditoria de segurança desta.'),
    s.alertas.length ? h('ul.alertas', null, s.alertas.map((x) => h('li', null, x))) : null, s.programas.length ? h('p.falta', null, 'Traz ' + (s.programas.length === 1 ? '1 programa' : s.programas.length + ' programas') + ' junto. Eu nunca rodo programa que vem em skill, então a parte que depende deles não funciona aqui.') : s.fora ? h('p.falta', null, 'O texto dela manda usar um programa, conta ou servidor de outra empresa. O que depender disso não funciona aqui.') : null,
    gp({ ganha: 'eu passo a fazer esse tipo de coisa do jeito que está escrito nela', perde: 'o texto foi escrito por outra pessoa e passa a mandar no jeito da resposta' }),
    h('details.junto', null, h('summary', null, 'Ler o texto inteiro, em inglês (' + milhar(s.letras) + ' letras)'), h('pre.comando.alto', { tabindex: '0', lang: 'en' }, s.texto)), s.letras > s.le ? h('p', null, 'É comprida: eu sigo as primeiras 5 mil letras.') : null,
    h('.fim', null, h('button.cinza', { type: 'button', onclick: tenta(() => manda('link', { url: s.url })) }, 'Ver no skills.sh'), h('button.cinza', { type: 'button', onclick: fecha }, 'Fechar'), v ? h('button.forte', { type: 'button', onclick: tenta(async (e) => { e.target.disabled = true; try { if (v.rec) await usaRec(v.rec); else { await vinculaSkill(v.p, { id, minha: s.ja }); avisa(tit.textContent + ' agora vale em ' + v.p.nome + '.'); } fecha(); await v.volta(); } finally { e.target.disabled = false; } }) }, v.rec ? 'Usar nesta conversa' : 'Vincular a ' + v.p.nome) : s.ja ? h('button.cinza', { type: 'button', disabled: true }, 'Já é sua') : h('button.forte', { type: 'button', onclick: poe(true) }, 'Adicionar e ligar')));
});

// ---------- memória ----------
const NIVEL = ['', 'Passageira', 'Pequena', 'Média', 'Alta', 'Essencial'];
/** Cinco pontos: quanto aquela lembrança pesa. Clicar num ponto manda na importância; clicar de novo no mesmo volta pro automático. */
function medidor(m, volta) {
  const muda = (n) => tenta(async () => { await manda('memoria/muda', { id: m.id, fixo: m.fixo === n ? 0 : n }); avisa(m.fixo === n ? 'Voltou pra conta automática.' : 'Importância: ' + NIVEL[n].toLowerCase() + '.'); volta(); });
  return h('.medidor', { role: 'group', 'aria-label': 'Importância: ' + m.nivel, 'data-n': m.nota }, [1, 2, 3, 4, 5].map((n) => (volta ? h('button', { type: 'button', class: n <= m.nota ? 'on' : null, title: NIVEL[n] + (m.fixo === n ? ' (você escolheu; clica pra voltar pro automático)' : ''), 'aria-label': 'Importância ' + NIVEL[n].toLowerCase(), 'aria-pressed': String(n === m.nota), onclick: muda(n) }) : h('i', { class: n <= m.nota ? 'on' : null }))), h('span', null, m.nivel));
}
function linhaMemoria(m, volta) {
  return h('.lemb', { 'data-n': m.nota }, medidor(m, volta), h('div', null, h('b', null, m.texto), h('small', null, [m.porque.replace(/\.$/, ''), m.origem + ', em ' + new Date(m.quando * 1000).toLocaleDateString('pt-BR')].filter(Boolean).join(' · '))), h('span.vale' + (m.projeto ? '' : '.tudo'), null, m.projeto ? 'Só em ' + (m.projeto_nome || 'um projeto') : 'Vale em tudo'),
    h('.fimm', null, h('button.quadrado', { type: 'button', title: 'Corrigir', 'aria-label': 'Corrigir: ' + m.texto, onclick: () => editaMemoria(m, volta) }, ic('lapis', 18)), h('button.quadrado', { type: 'button', title: 'Esquecer', 'aria-label': 'Esquecer: ' + m.texto, onclick: tenta(async () => { await manda('memoria/apaga', { id: m.id }); avisa('Esqueci.'); await atualiza(); volta(); }) }, ic('fechar', 18))));
}
const M = { q: '', a: '' };
async function telaMemoria() {
  const { memorias } = await pede('memorias'); if (S.v !== 'memoria') return; const lista = h('.lembs'), rola = $('.pagina', meio)?.scrollTop || 0, tipos = [...new Set(memorias.map((m) => m.assunto))].filter(Boolean), chips = h('.chips'); if (M.a && !tipos.includes(M.a)) M.a = '';
  const pinta = () => { const t = M.q.toLowerCase(), l = memorias.filter((m) => (!M.a || m.assunto === M.a) && (!t || m.texto.toLowerCase().includes(t))); chips.replaceChildren(...['', ...tipos].map((a) => h('button', { type: 'button', 'aria-pressed': String(a === M.a), onclick: () => { M.a = a; pinta(); } }, a || 'Todas', h('small', null, a ? memorias.filter((m) => m.assunto === a).length : memorias.length)))); lista.replaceChildren(...(l.length ? l.map((m) => linhaMemoria(m, telaMemoria)) : [h('p.nadaf', null, memorias.length ? 'Nada com essas palavras.' : 'Nada guardado ainda. Conta algo de você numa conversa, tipo “moro em Curitiba” ou “prefiro resposta em tópicos”, que eu guardo e aviso na hora.')])); };
  const q = h('input.campo', { placeholder: 'Procurar no que eu sei', 'aria-label': 'Procurar nas memórias', oninput: () => { M.q = q.value.trim(); pinta(); } }); q.value = M.q;
  const nivel = (n, t) => h('.niv', null, h('.medidor', { 'data-n': n, 'aria-hidden': 'true' }, [1, 2, 3, 4, 5].map((k) => h('i', { class: k <= n ? 'on' : null }))), h('b', null, NIVEL[n]), h('small', null, t));
  meio.replaceChildren(h('.pagina.entra', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('h1', null, 'O que eu sei de você'), h('button.claro', { type: 'button', onclick: () => editaMemoria(null, telaMemoria) }, 'Contar uma coisa')),
    h('p.sub', null, 'Quando você conta algo de você no chat ou no Code, eu dou uma nota de importância e guardo o que vale. Fica só neste PC, e você corrige ou apaga quando quiser.'),
    linhaConhecer(), h('.niveis', null, nivel(5, 'O jeito que você quer que eu aja, e o que você manda lembrar'), nivel(4, 'Quem você é, trabalho e estudo'), nivel(3, 'Gostos, rotina, planos. Daqui pra cima guardo sozinho'), nivel(2, 'Pergunto antes de guardar'), nivel(1, 'Coisa do momento, deixo passar')),
    h('p.sub', null, 'A nota sobe quando você repete ou quando ela ajuda em 3 respostas. Saúde, religião, política, dinheiro e intimidade eu sempre pergunto antes. Senha e documento eu nunca guardo.'),
    memorias.length ? h('.busca2', null, q, chips) : null, lista,
    h('.chaves.embaixo', null, chave('chat_memoria', 'Usar memória', 'ele não pergunta de novo o que você já contou', 'o que você guardar fica escrito num arquivo deste PC'), chave('chat_memoria_sozinho', 'Guardar sozinho o que importa', 'você não precisa confirmar: aparece na conversa o que entrou, com Desfazer', 'de vez em quando entra algo que você não queria, e aí é apagar'), chave('chat_voz', 'Guardar os papos por voz', 'a conversa do “Ei Jarvis” aparece aqui e você continua digitando', 'o que você conversou por voz fica escrito num arquivo deste PC'))));
  pinta(); $('.pagina', meio).scrollTop = rola;
}
