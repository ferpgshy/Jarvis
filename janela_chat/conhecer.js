// As perguntas pra IA te conhecer: o aviso na conversa nova, uma pergunta por vez e, do lado, a memória nascendo a cada resposta.
const K = { l: [], i: 0, m: [], e: null };
const falta = (n) => (n === 1 ? 'Falta 1 pergunta' : 'Faltam ' + n + ' perguntas');
const trilha = (e) => h('.enchido', { role: 'progressbar', 'aria-label': 'Perguntas respondidas', 'aria-valuemin': '0', 'aria-valuemax': String(e.total), 'aria-valuenow': String(e.feitas) }, h('i'));
function enche(t, e) { t.firstChild.style.width = Math.round((e.feitas / e.total) * 100) + '%'; return t; }

/** O aviso: só na conversa nova, enquanto faltar pergunta. "Agora não" some com ele por uma semana; na segunda vez, some de vez. */
function avisoConhecer() {
  const e = S.d.conhecer; if (!e || !e.aviso) return null; const novo = !e.feitas;
  const a = h('section.conhece-aviso', { 'aria-label': 'Perguntas pra eu te conhecer' }, h('div', null, h('b', null, novo ? 'Eu ainda não te conheço' : falta(e.total - e.feitas) + ' pra eu te conhecer'),
    h('p', null, novo ? 'Responde ' + e.total + ' perguntas rápidas, uns 3 minutos, e eu já começo sabendo seu trabalho, seus gostos e o jeito que você quer as respostas. Dá pra pular qualquer uma.' : 'O que você já respondeu está valendo. Dá pra continuar de onde parou.'), novo ? null : enche(trilha(e), e)),
    h('.lados', null, h('button.forte', { type: 'button', onclick: () => abre('conhecer') }, novo ? 'Começar' : 'Continuar'), h('button.cinza', { type: 'button', onclick: tenta(async () => { await manda('conhecer/depois'); await atualiza(); a.remove(); avisa('Beleza. As perguntas ficam em Memória.'); }) }, 'Agora não')));
  return a;
}
/** O mesmo convite dentro de Memória: lá ele fica sempre, pra continuar ou rever. */
function linhaConhecer() {
  const e = S.d.conhecer, acabou = e.feitas >= e.total;
  return h('.conhece-linha', null, h('div', null, h('b', null, !e.feitas ? 'Perguntas pra eu te conhecer' : acabou ? 'Perguntas respondidas: ' + e.respondidas + ' de ' + e.total : falta(e.total - e.feitas) + ' pra eu te conhecer'), h('small', null, acabou ? 'Mudou alguma coisa? Responde de novo que a resposta nova troca a antiga.' : 'São ' + e.total + ', dá pra pular qualquer uma, e cada resposta vira memória na hora.')),
    ...[acabou ? { ...e, feitas: e.respondidas } : e].map((x) => enche(trilha(x), x)), h('button.' + (acabou ? 'cinza' : 'forte'), { type: 'button', onclick: () => abre('conhecer') }, !e.feitas ? 'Começar' : acabou ? 'Rever respostas' : 'Continuar'));
}

const telaConhecer = async () => {
  const r = await pede('conhecer'); if (S.v !== 'conhecer') return; K.l = r.perguntas; K.m = r.memorias; K.e = r; const f = K.l.findIndex((q) => !q.feita); K.i = f < 0 ? 0 : f;
  meio.replaceChildren(h('.conhece.entra', null, h('.c-dentro', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('.c-conta'), h('button.cinza', { type: 'button', onclick: () => abre('memoria') }, 'Parar por aqui')), h('nav.c-trilha', { 'aria-label': 'Perguntas' }), h('.c-meio')),
    h('aside.c-lado', { 'aria-label': 'O que eu já guardei', 'aria-live': 'polite' })));
  pintaPergunta(); pintaGuardadas([]);
};
function pintaGuardadas(antes) {
  const a = $('.c-lado', meio), v = new Set(antes.map((m) => m.id + m.texto)); if (!a) return;
  a.replaceChildren(h('h2', null, K.m.length ? 'Já guardei (' + K.m.length + ')' : 'O que eu guardar aparece aqui'), K.m.length ? '' : h('p', null, 'Cada resposta vira uma memória com nota de importância. Fica num arquivo deste PC, e você corrige ou apaga quando quiser.'),
    ...K.m.map((m) => h('.c-mem' + (antes.length && !v.has(m.id + m.texto) || !antes.length && K.acabou_de ? '.nova' : ''), null, h('span', null, m.texto), medidor(m))));
  K.acabou_de = false;
}
function pintaTrilha() {
  $('.c-conta', meio).replaceChildren(h('b', null, K.i >= K.l.length ? 'Pronto' : 'Pergunta ' + (K.i + 1) + ' de ' + K.l.length));
  $('.c-trilha', meio).replaceChildren(...K.l.map((q, i) => h('button' + (q.feita ? (q.pulada ? '.pulou' : '.foi') : ''), { type: 'button', title: q.p, 'aria-label': 'Pergunta ' + (i + 1) + ': ' + q.p + (q.feita ? (q.pulada ? ' (pulada)' : ' (respondida)') : ''), 'aria-current': i === K.i ? 'step' : null, onclick: () => { K.i = i; pintaPergunta(); } })));
}
function pintaPergunta() {
  pintaTrilha(); const q = K.l[K.i], c = $('.c-meio', meio); $('.cab .cinza', meio).hidden = !q; if (!q) return pintaFim(c);
  const marca = new Set(q.valor.marcadas), so = q.tipo === 'texto', uma = q.tipo === 'uma';
  const t = q.ex ? h('input.campo.c-texto', { maxlength: '200', placeholder: q.ex, 'aria-label': so ? q.p : q.mais, autocomplete: 'off' }) : null; if (t) t.value = q.valor.texto;
  const vale = () => marca.size > 0 || !!(t && t.value.trim()), vai = h('button.forte.c-vai', { type: 'button', onclick: () => manda1(false) }, K.i === K.l.length - 1 ? 'Terminar' : 'Próxima'), arruma = () => { vai.disabled = !vale(); };
  const manda1 = tenta(async (pula) => {
    if (!pula && !vale()) return; vai.disabled = true;
    try { const antes = K.m, r = await manda('conhecer/responde', pula ? { id: q.id, pula: true } : { id: q.id, valor: { texto: t ? t.value.trim() : '', marcadas: [...marca] } }); if (!pula) { q.valor = { texto: t ? t.value.trim() : '', marcadas: [...marca] }; q.pulada = false; } else if (!q.feita) q.pulada = true; q.feita = true; K.acabou_de = true; K.m = r.memorias; K.e = r; S.d.conhecer = { ...S.d.conhecer, ...r }; pintaGuardadas(antes); K.i++; pintaPergunta(); await atualiza(); }
    finally { arruma(); }
  });
  const ops = q.opcoes.map((o, i) => { const b = h('button.c-op', { type: 'button', role: uma ? 'radio' : 'checkbox', 'aria-checked': String(marca.has(i)), onclick: () => {
    if (uma) { const tinha = marca.has(i); marca.clear(); if (!tinha) marca.add(i); ops.forEach((x, k) => x.setAttribute('aria-checked', String(marca.has(k)))); } else { marca.has(i) ? marca.delete(i) : marca.add(i); b.setAttribute('aria-checked', String(marca.has(i))); } arruma(); } }, h('span', null, h('b', null, o.rotulo), o.sub ? h('small', null, o.sub) : null), h('i', { 'aria-hidden': 'true' }, ic('visto', 16))); return b; });
  c.replaceChildren(h('form.c-q.entra', { onsubmit: (e) => { e.preventDefault(); manda1(false); } }, h('p.c-bloco', null, q.bloco), h('h1', { tabindex: '-1' }, q.p), h('p.c-pra', null, q.pra),
    ops.length ? h('.c-ops' + (q.opcoes.some((o) => o.sub) ? '.largas' : ''), { role: uma ? 'radiogroup' : 'group', 'aria-label': q.p }, ops) : null, t ? h('label.c-escreve', null, ops.length && q.mais ? h('span', null, q.mais) : null, t) : null,
    h('.c-fim', null, h('button.cinza', { type: 'button', disabled: !K.i, onclick: () => { K.i--; pintaPergunta(); } }, 'Voltar'), h('button.cinza', { type: 'button', onclick: () => manda1(true) }, q.feita && !q.pulada ? 'Deixar como está' : 'Pular'), vai)));
  if (t) t.addEventListener('input', arruma); arruma(); (so ? t : $('h1', c)).focus({ preventScroll: true });
}
function pintaFim(c) {
  const n = K.m.length; c.replaceChildren(h('.c-q.entra', null, h('p.c-bloco', null, 'Acabou'), h('h1', { tabindex: '-1' }, n ? 'Pronto, agora eu te conheço.' : 'Tudo pulado, sem problema.'),
    h('p.c-pra', null, n ? 'Guardei ' + n + (n === 1 ? ' memória, e ela já vale' : ' memórias, e elas já valem') + ' na próxima conversa. Daqui pra frente eu vou aprendendo o resto enquanto a gente conversa.' : 'Eu vou te conhecendo enquanto a gente conversa. As perguntas ficam em Memória se mudar de ideia.'),
    h('.c-fim', null, h('button.cinza', { type: 'button', onclick: () => abre('memoria') }, 'Ver tudo que eu sei'), h('button.forte.c-vai', { type: 'button', onclick: () => nova() }, 'Começar uma conversa')))); $('h1', c).focus({ preventScroll: true });
}
