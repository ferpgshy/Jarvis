'use strict';
// O cartão do que ele está fazendo: a lista de tarefas, os sites que abriu e o que pensou. Ao vivo enquanto trabalha; pronto, vira uma linha que abre de novo.
// Nada aqui é enfeite: a barra é tarefa pronta sobre o total, e o site só entra quando ele abriu a página.
const CORES_SITE = ['#1d4ed8', '#0e7490', '#15803d', '#a16207', '#c2410c', '#be185d', '#7e22ce', '#475569'];
const corDoSite = (n) => CORES_SITE[[...n].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7) % CORES_SITE.length];
const quantos = (n, um, varios) => n + ' ' + (n === 1 ? um : varios);

const tempoDe = (s) => (s < 60 ? s + ' s' : Math.floor(s / 60) + ' min' + (s % 60 ? ' ' + (s % 60) + ' s' : ''));

/** O arquivo saindo na tela, linha por linha, enquanto ele escreve. Segue sozinho até a pessoa rolar pra cima. */
function aoVivo(grande) {
  const pre = h('pre.diff', { tabindex: '0', 'aria-label': 'O que ele está escrevendo agora' }), nome = h('span'), pm = h('em.pm'), e = h('.aovivo' + (grande ? '.grande' : ''), { hidden: true }, h('.cabv', null, h('i.vivo'), nome, pm), pre);
  let linha = null, lado = '', novo = true, mais = 0, menos = 0, cola = true; const LIMITE = grande ? 1200 : 300;
  pre.addEventListener('scroll', () => { cola = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 30; });
  const abreLinha = () => { linha = h('span.' + (lado === 'menos' ? 'menos' : novo ? 'igual' : 'mais')); if (lado === 'menos') menos++; else mais++; if (novo) linha.dataset.n = mais; pre.append(linha); if (pre.childNodes.length > LIMITE) pre.firstChild.remove(); };
  const o = {
    e, on: false, arq: '', linhas: () => (o.on ? mais : 0),
    comeca(v) { o.on = true; o.arq = v.arq; novo = v.modo === 'novo'; linha = null; lado = ''; mais = menos = 0; cola = true; pre.replaceChildren(); nome.textContent = v.arq || 'arquivo'; pm.replaceChildren(); e.hidden = false; e.classList.remove('foi'); },
    poe(xs) {
      for (const [l, x] of xs) { x.split('\n').forEach((p, i) => { if (i || !linha || l !== lado) { lado = l; abreLinha(); } if (p) linha.append(p); }); }
      pm.replaceChildren(...[mais ? h('i.mais', null, '+' + mais) : '', menos ? h('i.menos', null, '-' + menos) : ''].filter(Boolean)); o.segue();
    },
    segue() { if (cola) pre.scrollTop = pre.scrollHeight; }, para() { o.on = false; e.classList.add('foi'); }, some() { o.on = false; e.hidden = true; },
  }; return o;
}

function tarefasDe(x) { const t = x.trabalho || {}, ps = (x.passos || []).filter(Boolean).map((p) => ({ x: p.x, d: p.d, e: p.e === 'erro' || p.e === 'recusado' ? 'parou' : p.e })); return [...(t.tarefas || []), ...ps]; }
const temTrabalho = (x) => !!(tarefasDe(x).length || (x.trabalho && (x.trabalho.sites || []).length));

/** A IA do PC está ocupada com outra conversa: quem está na frente, por que tem fila, e que a vez chega sozinha. */
/** Ninguém confirmou o que vem embaixo: aviso grande, antes do texto. */
const cartaoSemFonte = (v) => h('.filaw.semfonte', { role: 'note' }, h('.filat', null, ic('alerta', 34), h('div', null, h('b', null, 'Sem fonte: a IA pode estar delirando'), h('span', null, v))));
function cartaoFila(v, desde) {
  const n = v.quem.length, ha = h('span.ha'), e = h('.filaw.entra', { role: 'status' });
  const linha = (q) => { const c = S.d.conversas.find((x) => String(x.id) === q.id), p = c && c.projeto && S.d.projetos.find((x) => x.id === c.projeto), onde = q.pasta ? 'Code, ' + q.pasta : p ? 'projeto ' + p.nome : ''; return h('li', null, h(q.agora ? 'i.gira' : 'i.vez'), h('span', null, h('b', null, (c && c.nome) || q.nome || 'Conversa temporária'), h('small', null, (q.agora ? 'A IA está respondendo esta agora' : 'Também está esperando, e chegou antes') + (onde ? ' · ' + onde : ''))), c && S.id !== c.id ? h('button.cinza', { type: 'button', onclick: () => abre('c' + c.id) }, 'Abrir') : null); };
  e.append(h('.filat', null, ic('relogio', 30), h('div', null, h('b', null, 'Você está na fila'), h('span', null, (n === 1 ? 'Tem 1 conversa na sua frente' : 'Tem ' + n + ' conversas na sua frente') + '. ', ha))), h('ul', null, v.quem.map(linha)), h('p', null, h('b', null, 'Por que tem fila? '), v.porque), h('p', null, h('b', null, 'Não precisa fazer nada. '), 'A sua resposta começa sozinha quando chegar a vez, mesmo se você fechar esta janela.'));
  const tique = () => { ha.textContent = 'Esperando há ' + tempoDe(Math.max(1, Math.round((Date.now() - desde) / 1000))) + '.'; }; tique(); return { e, tique, desde };
}
function cartaoTrabalho(x, vivo) {
  let aberto = vivo, mexeu = false, vistos = 0, sitesVistos = 0, notasVistas = 0, t0 = Date.now(), rot = '';
  const gira = h('span.gira', { 'aria-hidden': 'true' }), nome = h('b'), sub = h('small'), conta = h('span.conta'), seta = ic('desce', 18), barra = h('i'), trilho = h('.trilho', { 'aria-hidden': 'true' }, barra);
  const cab = h('button.cabt', { type: 'button', onclick: () => { mexeu = true; abre_(!aberto); } }, gira, h('span.nomes', null, nome, sub), conta, seta);
  const lt = h('ol.tarefas'), ls = h('.sites'), cs = h('div', { hidden: true }, h('h4', null, 'Sites que ele abriu'), ls), cg = h('div', { hidden: true }), notas = h('ul.notas'), vivo_ = aoVivo(false), abertas = new Map(), cru = h('.cru', { tabindex: '0', 'aria-label': 'O que ele está pensando' }), cp = h('.pensou', { hidden: true }, h('h4', null, 'Pensamentos'), notas, cru);
  const corpo = h('.corpot', null, h('.duas', null, h('div', null, h('h4', null, 'Tarefas'), lt), h('div', { hidden: !vivo }, vivo_.e), cs), cg, cp), e = h('section.trab' + (vivo ? '.vivo' : ''), { 'aria-label': 'O que ele fez pra responder' }, h('.topot', null, cab, trilho), corpo);
  function abre_(a) { aberto = a; corpo.hidden = !a; cab.setAttribute('aria-expanded', String(a)); e.classList.toggle('aberto', a); if (a) cru.scrollTop = cru.scrollHeight; }
  function linha(t, novo) { return h('li.' + (t.e || 'espera') + (novo ? '.novo' : ''), null, h('i', null, t.e === 'feito' ? ic('feito', 14) : t.e === 'parou' ? ic('fechar', 12) : ''), h('div', null, t.x, t.d ? h('small', null, t.d) : null)); }
  // As fases do Code, cada uma com o que aconteceu dentro dela. A que está andando fica aberta; a que acabou fecha, e um clique abre.
  function fase(t, ps, novo) {
    const arqs = t.i || [], ja = (p) => arqs.some((a) => p.x === 'Escrever ' + a.x), doArq = (a) => ps.find((p) => p.x === 'Escrever ' + a.x && p.e === 'feito'), soltos = ps.filter((p) => !ja(p)), n = arqs.length + soltos.length, anda = t.e === 'fazendo', ab = abertas.get(t.id) ?? anda, corta = anda && !abertas.get(t.id) ? Math.max(0, soltos.length - 6) : 0;
    const quem = [t.x, t.d ? h('small', null, t.d) : null], li = h('li.' + (t.e || 'espera') + (novo ? '.novo' : ''), null, h('i', null, t.e === 'feito' ? ic('feito', 14) : t.e === 'parou' ? ic('fechar', 12) : ''));
    if (!n) { li.append(h('div', null, quem)); return li; }
    const passo = (y, d) => h('li.' + (y.e === 'erro' || y.e === 'recusado' ? 'parou' : y.e || 'espera'), null, h('i', null, y.e === 'feito' ? ic('feito', 11) : ['parou', 'erro', 'recusado'].includes(y.e) ? ic('fechar', 9) : ''), h('div', null, y.x, d ? h(/^\+\d/.test(d) ? 'em' : 'small', null, d) : null));
    li.append(h('div', null, h('button.fase', { type: 'button', 'aria-expanded': String(ab), onclick: () => { abertas.set(t.id, !ab); pinta_('tarefas'); } }, h('span', null, quem), h('small.n', null, arqs.length && anda ? arqs.filter((a) => a.e === 'feito').length + ' de ' + arqs.length : ''), ic('desce', 15)),
      ab ? h('ol.dentrof', null, arqs.map((a) => { const p = doArq(a); return passo(a, p && p.mais ? '+' + p.mais + (p.mais === 1 ? ' linha' : ' linhas') : ''); }), corta ? h('li.antes', null, h('button', { type: 'button', onclick: () => { abertas.set(t.id, true); pinta_('tarefas'); } }, 'mais ' + quantos(corta, 'passo antes', 'passos antes'))) : null, soltos.slice(corta).map((p) => passo(p, p.d))) : null)); return li;
  }
  const doCode = () => (x.passos || []).some((p) => p && p.f) || (x.trabalho || {}).pct != null;
  function site(s, novo) {
    const f = [h('i.letra', { fundo: corDoSite(s.site) }, (s.site.replace(/^www\./, '')[0] || '?').toUpperCase()), h('span', null, h('b', null, s.site), h('small', null, s.titulo || (s.e === 'lendo' ? 'Lendo' : ''))), h('em', null, s.e === 'lendo' ? h('span.gira', { 'aria-label': 'lendo' }) : s.e === 'li' ? ic('feito', 14) : 'não abriu')];
    return s.url ? h('button.site.' + s.e + (novo ? '.novo' : ''), { type: 'button', title: s.url, onclick: tenta(() => manda('link', { url: s.url })) }, f) : h('.site.' + s.e + (novo ? '.novo' : ''), null, f);
  }
  function cabeca() {
    const ts = tarefasDe(x), t = x.trabalho || {}, prontas = ts.filter((y) => y.e === 'feito').length, agora = ts.find((y) => y.e === 'fazendo'), n = (t.sites || []).filter((y) => y.e === 'li').length;
    if (vivo && t.pct != null) {
      const s = Math.max(0, Math.round((Date.now() - t0) / 1000)), n = vivo_.linhas(), f = (t.tarefas || []).find((y) => y.e === 'fazendo'); nome.textContent = (rot || 'Começando') + (n > 1 ? ', linha ' + n : ''); sub.textContent = f ? f.x + (f.d ? ': ' + f.d : '') : ''; sub.hidden = !f;
      conta.replaceChildren(h('b.pct', null, t.pct + '%'), h('span', null, tempoDe(s))); barra.style.width = Math.max(2, t.pct) + '%'; trilho.hidden = false; trilho.classList.add('g');
    } else if (vivo) {
      const s = Math.round((Date.now() - t0) / 1000); nome.textContent = agora ? agora.x : rot || 'Começando'; sub.textContent = agora && rot && rot !== agora.x && !agora.d ? rot : agora && agora.d || ''; sub.hidden = !sub.textContent;
      conta.textContent = (t.tarefas && t.tarefas.length ? prontas + ' de ' + ts.length + ' · ' : ts.length ? 'passo ' + ts.length + ' · ' : '') + tempoDe(s); barra.style.width = (ts.length ? Math.max(4, prontas / ts.length * 100) : 4) + '%'; trilho.hidden = !(t.tarefas && t.tarefas.length);
    } else {
      gira.replaceChildren(ic('feito', 15)); gira.classList.add('ok'); trilho.hidden = true; sub.hidden = true; const quebrou = !!x.code?.quebrou, meio = !!(x.caiu || x.parou) || quebrou; if (meio) gira.replaceChildren(ic('fechar', 13)); gira.classList.toggle('caiu', meio); nome.textContent = meio ? (quebrou && !x.parou && !x.caiu ? 'Parou com a página quebrada' : 'Parou no meio') + (t.s ? ', depois de ' + tempoDe(t.s) : '') : t.s ? 'Trabalhou ' + tempoDe(t.s) : 'O que ele fez';
      conta.textContent = [ts.length ? quantos(doCode() ? (t.tarefas || []).length : ts.length, 'tarefa', 'tarefas') : '', n ? quantos(n, 'site', 'sites') : ''].filter(Boolean).join(' · ');
    }
  }
  function pinta_(k) {
    const t = x.trabalho || {}, ts = tarefasDe(x), ss = t.sites || [], ns = t.notas || [];
    if (k === 'pct') { cabeca(); return; }
    if ((!k || k === 'tarefas') && doCode()) { const ps = (x.passos || []).filter(Boolean), fs = t.tarefas || [], sem = ps.filter((p) => !fs.some((y) => y.id === p.f)); lt.replaceChildren(...fs.map((y, i) => fase(y, ps.filter((p) => p.f === y.id), vivo && i >= vistos)), ...sem.map((p) => linha({ x: p.x, d: p.d, e: p.e === 'erro' || p.e === 'recusado' ? 'parou' : p.e }))); vistos = fs.length; }
    else if (!k || k === 'tarefas') { lt.replaceChildren(...ts.map((y, i) => linha(y, vivo && i >= vistos))); vistos = ts.length; }
    if (!k || k === 'sites') { ls.replaceChildren(...ss.map((y, i) => site(y, vivo && i >= sitesVistos))); sitesVistos = ss.length; cs.hidden = !ss.length; }
    if (vivo && (!k || k === 'prints') && (t.prints || []).length) { cg.replaceChildren(h('h4', null, 'Prints que ele tirou'), galeria(t.prints, true)); cg.hidden = false; }
    if (!k || k === 'notas') { notas.replaceChildren(...ns.map((y, i) => h('li' + (vivo && i >= notasVistas ? '.novo' : ''), null, y))); notasVistas = ns.length; }
    if (!k) cru.textContent = (t.pensou || '').trim(); cru.hidden = !cru.textContent; cp.hidden = !ns.length && cru.hidden; cabeca();
  }
  pinta_(); abre_(aberto);
  return {
    e, abertoPelaPessoa: () => mexeu && aberto, tique: cabeca, diz: (r) => { rot = r; cabeca(); }, passos: (p) => { if (p && p.e === 'fazendo' && !/^(?:Escrever|Editar) /.test(p.x)) { rot = p.x; vivo_.some(); } pinta_('tarefas'); }, desde: (t) => { t0 = t; },
    novo(d) {  // uma novidade do Jarvis: {k: 'tarefas'|'sites'|'notas', v: [...]} ou {k: 'pensa', x: 'pedaço'}
      const t = (x.trabalho ||= { tarefas: [], sites: [], notas: [], pensou: '', s: 0 });
      if (d.k === 'pensa') { const cola = cru.scrollHeight - cru.scrollTop - cru.clientHeight < 40; t.pensou += d.x; cru.append(d.x); cru.hidden = cp.hidden = false; if (cola) cru.scrollTop = cru.scrollHeight; return; }
      if (d.k === 'escreve') { if (d.v) vivo_.comeca(d.v); else if (!d.xs) vivo_.para(); if (d.xs && d.xs.length) { vivo_.poe(d.xs); cabeca(); } return; }
      t[d.k] = d.v; pinta_(d.k);
    },
  };
}

// ---------- os botões da sua mensagem ----------
const jaFez = (m) => !!(m.extra && (m.extra.fez || ((m.extra.code || {}).mudou || []).length || (m.extra.cartoes || []).some((c) => c.tipo === 'feito' || ['feito', 'guardada'].includes(c.estado))));
function poeNoCampo(texto, arqs, velho) { S.anexos = (arqs || []).map((a) => ({ ...a, velho, id: (S.temp ? 't' : '') + String(a.id).replace('t', ''), url: a.tipo === 'IMG' ? '/api/imagem?id=' + (S.temp ? 't' : '') + String(a.id).replace('t', '') : null })); pintaAnexos(); const t = $('#msg'); t.value = texto || ''; cresce(t); t.focus(); t.setSelectionRange(t.value.length, t.value.length); }
const arquivosDa = (m) => (m.extra.arquivos || []).map((id) => (S.conv.arquivos || []).find((y) => y.id === id)).filter(Boolean);
const ramifica = tenta(async (m) => {
  if (S.ocupado) { avisa('Espera ele terminar a resposta.'); return; } if (S.temp || !m.id) return;
  const r = await manda('conversa/ramifica', { id: S.id, ate: m.id }); await atualiza(); await abre('c' + r.id); poeNoCampo(m.texto, r.arquivos); avisa('Outra conversa, a partir daqui. A original não muda.');
});
function volta(m) {
  if (S.ocupado) { avisa('Espera ele terminar a resposta.'); return; } if (!m.id) return;
  S.volta = { m, conv: S.conv, antes: $('#msg').value, tirados: [] }; poeNoCampo(m.texto, arquivosDa(m), true); pintaVolta();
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
