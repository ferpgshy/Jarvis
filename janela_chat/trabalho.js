'use strict';
// O cartão do que ele está fazendo: a lista de tarefas, os sites que abriu e o que pensou. Ao vivo enquanto trabalha; pronto, vira uma linha que abre de novo.
// Nada aqui é enfeite: a barra é tarefa pronta sobre o total, e o site só entra quando ele abriu a página.
const CORES_SITE = ['#1d4ed8', '#0e7490', '#15803d', '#a16207', '#c2410c', '#be185d', '#7e22ce', '#475569'];
const corDoSite = (n) => CORES_SITE[[...n].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7) % CORES_SITE.length];
const quantos = (n, um, varios) => n + ' ' + (n === 1 ? um : varios);

function tarefasDe(x) { const t = x.trabalho || {}, ps = (x.passos || []).filter(Boolean).map((p) => ({ x: p.x, d: p.d, e: p.e === 'erro' || p.e === 'recusado' ? 'parou' : p.e })); return [...(t.tarefas || []), ...ps]; }
const temTrabalho = (x) => !!(tarefasDe(x).length || (x.trabalho && (x.trabalho.sites || []).length));

function cartaoTrabalho(x, vivo) {
  let aberto = vivo, mexeu = false, vistos = 0, sitesVistos = 0, notasVistas = 0, t0 = Date.now(), rot = '';
  const gira = h('span.gira', { 'aria-hidden': 'true' }), nome = h('b'), sub = h('small'), conta = h('span.conta'), seta = ic('desce', 18), barra = h('i'), trilho = h('.trilho', { 'aria-hidden': 'true' }, barra);
  const cab = h('button.cabt', { type: 'button', onclick: () => { mexeu = true; abre_(!aberto); } }, gira, h('span.nomes', null, nome, sub), conta, seta);
  const lt = h('ol.tarefas'), ls = h('.sites'), cs = h('div', { hidden: true }, h('h4', null, 'Sites que ele abriu'), ls), notas = h('ul.notas'), cru = h('.cru', { tabindex: '0', 'aria-label': 'O que ele está pensando' }), cp = h('.pensou', { hidden: true }, h('h4', null, 'Pensamentos'), notas, cru);
  const corpo = h('.corpot', null, h('.duas', null, h('div', null, h('h4', null, 'Tarefas'), lt), cs), cp), e = h('section.trab' + (vivo ? '.vivo' : ''), { 'aria-label': 'O que ele fez pra responder' }, cab, trilho, corpo);
  function abre_(a) { aberto = a; corpo.hidden = !a; cab.setAttribute('aria-expanded', String(a)); e.classList.toggle('aberto', a); if (a) cru.scrollTop = cru.scrollHeight; }
  function linha(t, novo) { return h('li.' + (t.e || 'espera') + (novo ? '.novo' : ''), null, h('i', null, t.e === 'feito' ? ic('feito', 14) : t.e === 'parou' ? ic('fechar', 12) : ''), h('div', null, t.x, t.d ? h('small', null, t.d) : null)); }
  function site(s, novo) {
    const f = [h('i.letra', { fundo: corDoSite(s.site) }, (s.site.replace(/^www\./, '')[0] || '?').toUpperCase()), h('span', null, h('b', null, s.site), h('small', null, s.titulo || (s.e === 'lendo' ? 'Lendo' : ''))), h('em', null, s.e === 'lendo' ? h('span.gira', { 'aria-label': 'lendo' }) : s.e === 'li' ? ic('feito', 14) : 'não abriu')];
    return s.url ? h('button.site.' + s.e + (novo ? '.novo' : ''), { type: 'button', title: s.url, onclick: tenta(() => manda('link', { url: s.url })) }, f) : h('.site.' + s.e + (novo ? '.novo' : ''), null, f);
  }
  function cabeca() {
    const ts = tarefasDe(x), t = x.trabalho || {}, prontas = ts.filter((y) => y.e === 'feito').length, agora = ts.find((y) => y.e === 'fazendo'), n = (t.sites || []).filter((y) => y.e === 'li').length;
    if (vivo) {
      const s = Math.round((Date.now() - t0) / 1000); nome.textContent = agora ? agora.x : rot || 'Começando'; sub.textContent = agora && rot && rot !== agora.x && !agora.d ? rot : agora && agora.d || ''; sub.hidden = !sub.textContent;
      conta.textContent = (t.tarefas && t.tarefas.length ? prontas + ' de ' + ts.length + ' · ' : ts.length ? 'passo ' + ts.length + ' · ' : '') + s + ' s'; barra.style.width = (ts.length ? Math.max(4, prontas / ts.length * 100) : 4) + '%'; trilho.hidden = !(t.tarefas && t.tarefas.length);
    } else {
      gira.replaceChildren(ic('feito', 15)); gira.classList.add('ok'); trilho.hidden = true; sub.hidden = true; nome.textContent = t.s ? 'Trabalhou ' + (t.s >= 60 ? Math.floor(t.s / 60) + ' min ' + (t.s % 60 ? t.s % 60 + ' s' : '') : t.s + ' s').trim() : 'O que ele fez';
      conta.textContent = [ts.length ? quantos(ts.length, 'tarefa', 'tarefas') : '', n ? quantos(n, 'site', 'sites') : ''].filter(Boolean).join(' · ');
    }
  }
  function pinta_(k) {
    const t = x.trabalho || {}, ts = tarefasDe(x), ss = t.sites || [], ns = t.notas || [];
    if (!k || k === 'tarefas') { lt.replaceChildren(...ts.map((y, i) => linha(y, vivo && i >= vistos))); vistos = ts.length; }
    if (!k || k === 'sites') { ls.replaceChildren(...ss.map((y, i) => site(y, vivo && i >= sitesVistos))); sitesVistos = ss.length; cs.hidden = !ss.length; }
    if (!k || k === 'notas') { notas.replaceChildren(...ns.map((y, i) => h('li' + (vivo && i >= notasVistas ? '.novo' : ''), null, y))); notasVistas = ns.length; }
    if (!k) cru.textContent = (t.pensou || '').trim(); cru.hidden = !cru.textContent; cp.hidden = !ns.length && cru.hidden; cabeca();
  }
  pinta_(); abre_(aberto);
  return {
    e, abertoPelaPessoa: () => mexeu && aberto, tique: cabeca, diz: (r) => { rot = r; cabeca(); }, passos: () => pinta_('tarefas'), desde: (t) => { t0 = t; },
    novo(d) {  // uma novidade do Jarvis: {k: 'tarefas'|'sites'|'notas', v: [...]} ou {k: 'pensa', x: 'pedaço'}
      const t = (x.trabalho ||= { tarefas: [], sites: [], notas: [], pensou: '', s: 0 });
      if (d.k === 'pensa') { const cola = cru.scrollHeight - cru.scrollTop - cru.clientHeight < 40; t.pensou += d.x; cru.append(d.x); cru.hidden = cp.hidden = false; if (cola) cru.scrollTop = cru.scrollHeight; return; }
      t[d.k] = d.v; pinta_(d.k);
    },
  };
}

// ---------- os botões da sua mensagem ----------
const jaFez = (m) => !!(m.extra && (m.extra.fez || ((m.extra.code || {}).mudou || []).length || (m.extra.cartoes || []).some((c) => c.tipo === 'feito' || ['feito', 'guardada'].includes(c.estado))));
function poeNoCampo(texto, arqs) { S.anexos = (arqs || []).map((a) => ({ ...a, id: (S.temp ? 't' : '') + String(a.id).replace('t', ''), url: a.tipo === 'IMG' ? '/api/imagem?id=' + (S.temp ? 't' : '') + String(a.id).replace('t', '') : null })); pintaAnexos(); const t = $('#msg'); t.value = texto || ''; cresce(t); t.focus(); t.setSelectionRange(t.value.length, t.value.length); }
const arquivosDa = (m) => (m.extra.arquivos || []).map((id) => (S.conv.arquivos || []).find((y) => y.id === id)).filter(Boolean);
const ramifica = tenta(async (m) => {
  if (S.ocupado) { avisa('Espera ele terminar a resposta.'); return; } if (S.temp || !m.id) return;
  const r = await manda('conversa/ramifica', { id: S.id, ate: m.id }); await atualiza(); await abre('c' + r.id); poeNoCampo(m.texto, r.arquivos); avisa('Outra conversa, a partir daqui. A original não muda.');
});
function volta(m) {
  if (S.ocupado) { avisa('Espera ele terminar a resposta.'); return; } if (!m.id) return;
  S.volta = { m, conv: S.conv, antes: $('#msg').value }; poeNoCampo(m.texto, arquivosDa(m)); pintaVolta();
}
function largaVolta(limpa = true) { const v = S.volta; S.volta = null; if (v && limpa && v.conv === S.conv) { S.anexos = []; pintaAnexos(); const t = $('#msg'); if (t) { t.value = v.antes || ''; cresce(t); } } pintaVolta(); }
function pintaVolta() {
  if (S.volta && (S.v !== 'conversa' || S.volta.conv !== S.conv)) S.volta = null; const f = $('.escreve form'); $('.voltando')?.remove(); document.querySelectorAll('#msgs>.some').forEach((x) => x.classList.remove('some')); if (!S.volta || !f) return;
  const { m } = S.volta, i = S.conv.mensagens.indexOf(m), fez = S.conv.mensagens.slice(i + 1).some(jaFez); [...$('#msgs').children].slice(i).forEach((x) => x.classList.add('some'));
  f.prepend(h('.voltando', { role: 'status' }, ic('volta', 18), h('span', null, h('b', null, 'Voltando pra esta mensagem'), h('small', null, 'Quando você mandar, ela e o que veio depois saem da conversa.' + (fez ? ' O que ele já fez no PC continua feito.' : ''))), h('button.cinza', { type: 'button', onclick: () => largaVolta() }, 'Cancelar')));
}
function botoesDaMinha(m) {
  const b = (i, t, f) => h('button', { type: 'button', title: t, 'aria-label': t, onclick: () => f(m) }, ic(i, 18));
  return h('.minhas', null, S.temp ? null : b('ramo', 'Seguir daqui em outra conversa', ramifica), b('volta', 'Voltar pra cá e editar', volta), m.texto ? b('copia', 'Copiar', (x) => copia(x.texto)) : null);
}
