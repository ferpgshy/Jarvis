'use strict';
// O menu do botão direito e a barra de cima da janela. O menu do navegador nunca aparece: aqui só tem o que serve pro chat.
let _menu = null;
function fechaMenu(foca) { if (!_menu) return; const m = _menu; _menu = null; m.nos.forEach((n) => n.remove()); m.dono?.classList.remove('com-menu'); if (foca && m.antes?.isConnected) m.antes.focus(); }
/** itens: null separa; { t: texto, k: tecla, f: ação, sub: itens, marca, perigo, off } */
function abreMenu(x, y, itens, dono) {
  fechaMenu(); const antes = document.activeElement, casa = dlg.open ? dlg : document.body; dono?.classList.add('com-menu');
  _menu = { nos: [], antes, dono }; const m = desenhaMenu(itens, casa, null); poeMenu(m, x, y, x); m.focus({ preventScroll: true });
}
function poeMenu(m, x, y, xEsq) { const r = m.getBoundingClientRect(), b = 8; m.style.left = Math.max(b, x + r.width + b > innerWidth ? xEsq - r.width : x) + 'px'; m.style.top = Math.max(b, Math.min(y, innerHeight - r.height - b)) + 'px'; }
const NOMES = { del: 'Del' };
function desenhaMenu(itens, casa, pai) {
  let sub = null, rel = 0; const bs = [], nivel = _menu.nos.length;
  const fechaSub = () => { clearTimeout(rel); if (sub) { _menu?.nos.splice(nivel + 1).forEach((n) => n.remove()); sub.b.setAttribute('aria-expanded', 'false'); sub = null; } };
  const abreSub = (b, it, foca) => { if (sub?.b !== b) { fechaSub(); const m = desenhaMenu(it.sub, casa, () => { fechaSub(); b.focus(); }), r = b.getBoundingClientRect(); sub = { b, m }; b.setAttribute('aria-expanded', 'true'); poeMenu(m, r.right + 4, r.top - 6, r.left - 4); } if (foca) sub.m.querySelector('button:not(:disabled)')?.focus(); };
  const faz = (b, it) => { if (it.off) return; if (it.sub) { abreSub(b, it, true); return; } fechaMenu(true); tenta(async () => it.f())(); };
  const e = h('.menu', { role: 'menu', tabindex: '-1' }, itens.map((it) => {
    if (!it) return h('.risco', { role: 'separator' });
    const b = h('button' + (it.perigo ? '.apaga' : ''), { type: 'button', role: it.marca == null ? 'menuitem' : 'menuitemradio', 'aria-checked': it.marca == null ? null : String(it.marca), disabled: !!it.off, tabindex: '-1', 'aria-haspopup': it.sub ? 'menu' : null, onclick: () => faz(b, it),
      onpointerenter: () => { clearTimeout(rel); if (it.sub) rel = setTimeout(() => abreSub(b, it), 110); else rel = setTimeout(fechaSub, 180); b.focus({ preventScroll: true }); } },
    it.cor ? pasta(it.cor, 17) : null, h('span', null, it.t), it.sub ? ic('seta', 15) : it.marca ? ic('feito', 16, '#22d3ee') : it.k ? h('kbd', null, NOMES[it.k] || it.k.toUpperCase()) : null); bs.push([b, it]); return b;
  }));
  e.addEventListener('keydown', (ev) => {
    const vivos = bs.filter(([, it]) => !it.off).map(([b]) => b), i = vivos.indexOf(document.activeElement), k = ev.key, vai = (n) => vivos[(n + vivos.length) % vivos.length]?.focus(); ev.stopPropagation();
    if (k === 'ArrowDown') vai(i + 1); else if (k === 'ArrowUp') vai(i < 0 ? -1 : i - 1); else if (k === 'Home') vai(0); else if (k === 'End') vai(-1);
    else if (k === 'Escape' || k === 'ArrowLeft') { if (pai) pai(); else if (k === 'Escape') fechaMenu(true); } else if (k === 'Tab') fechaMenu(true);
    else if (k === 'ArrowRight') { const a = bs.find(([b]) => b === document.activeElement); if (a?.[1].sub) abreSub(a[0], a[1], true); }
    else if (k === 'Enter' || k === ' ') { if (i < 0) return ev.preventDefault(); const a = bs.find(([b]) => b === document.activeElement); faz(...a); }
    else if (!ev.ctrlKey && !ev.altKey && !ev.metaKey) { const q = k === 'Delete' || k === 'Backspace' ? 'del' : k.toLowerCase(), a = bs.find(([, it]) => it.k === q && !it.off); if (!a) return; faz(...a); } else return;
    ev.preventDefault();
  });
  casa.append(e); _menu.nos.push(e); return e;
}
addEventListener('pointerdown', (e) => { if (_menu && !e.target.closest?.('.menu')) fechaMenu(); }, true);
addEventListener('wheel', (e) => { if (_menu && !e.target.closest?.('.menu')) fechaMenu(); }, { capture: true, passive: true });
addEventListener('blur', () => fechaMenu()); addEventListener('resize', () => fechaMenu());

// ---------- o que dá pra fazer com cada coisa ----------
const muda = async (c, d, aviso) => { await manda('conversa/muda', { id: c.id, ...d }); await atualiza(); if (aviso) avisa(aviso); };
const naTela = (c) => S.v === 'conversa' && !S.temp && S.id === c.id;
function itensConversa(c) {
  const move = (p, nome) => async () => { await muda(c, { projeto: p }, p ? 'Foi pra ' + nome + '.' : 'Agora ela está solta.'); if (p) S.abertas.add(p); if (naTela(c)) { S.conv.projeto = p; $('.topo')?.replaceWith(topo()); } if (S.v === 'projeto') await telaProjeto(); desenhaLado(); };
  return [{ t: c.fixada ? 'Desafixar' : 'Fixar', k: 'p', off: !!c.arquivada, f: () => muda(c, { fixada: !c.fixada }) }, { t: c.nao_lida ? 'Marcar como lida' : 'Marcar como não lida', k: 'u', f: () => muda(c, { nao_lida: !c.nao_lida }) }, { t: 'Mudar o nome', k: 'r', f: () => renomeia(c) }, null,
    c.pasta || c.chefe ? undefined : { t: 'Mover', k: 'm', sub: [...S.d.projetos.filter((p) => !p.pasta).map((p) => ({ t: p.nome, cor: p.cor, marca: c.projeto === p.id, f: move(p.id, p.nome) })), S.d.projetos.some((p) => !p.pasta) ? null : undefined, { t: 'Nenhum, conversa solta', marca: !c.projeto, f: move(null) }, null, { t: 'Projeto novo', f: () => editaProjeto(null, async (id, nome) => move(id, nome)()) }].filter((x) => x !== undefined) },
    c.chefe ? undefined : { t: 'Duplicar', k: 'd', f: async () => { const r = await manda('conversa/duplica', { id: c.id }); await atualiza(); await abre('c' + r.id); avisa('Cópia pronta. A original não muda.'); } }, null,
    { t: c.arquivada ? 'Tirar do arquivo' : 'Arquivar', k: 'a', f: async () => { await muda(c, { arquivada: !c.arquivada }, c.arquivada ? 'Voltou pra lista.' : 'Arquivada. Ela fica no fim da lista.'); if (!c.arquivada && naTela(c)) { if (c.pasta) abre(c.projeto ? 'p' + c.projeto : 'code'); else nova(); } else if (emProjCode()) await releProjCode(); if (S.v === 'projeto') await telaProjeto(); } },
    { t: 'Apagar', k: 'del', perigo: true, f: () => { janelinha(); janelinha2(c); } }].filter((x) => x !== undefined);
}
const itensProjeto = (p) => [p.pasta ? { t: 'Sessão nova aqui', k: 'n', f: () => abre('p' + p.id) } : { t: 'Conversar neste projeto', k: 'n', f: () => nova(p.id) }, { t: 'Nome e cor', k: 'r', f: () => editaProjeto(p) }, p.pasta ? { t: 'A pasta mudou de lugar', k: 'm', f: mudaPasta(p) } : undefined, null, { t: 'Apagar', k: 'del', perigo: true, f: () => apagaProjeto(p) }].filter((x) => x !== undefined);
function renomeia(c) {
  const l = $('.lin[data-conv="' + c.id + '"]', lado); if (!l || !l.offsetParent) { opcoes(c); return; }
  let foi = false; const fim = tenta(async (salva) => { if (foi) return; foi = true; const n = i.value.trim(); i.remove(); try { if (salva && n && n !== c.nome) { await manda('conversa/muda', { id: c.id, nome: n }); if (naTela(c)) { S.conv.nome = n; $('.topo')?.replaceWith(topo()); } } } finally { await atualiza(); } });
  const i = h('input.campo.renome', { maxlength: '90', 'aria-label': 'Nome da conversa', onkeydown: (e) => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); fim(true); } else if (e.key === 'Escape') fim(false); }, onblur: () => fim(true) }); i.value = c.nome; l.replaceChildren(i); i.focus(); i.select();
}
function itensTexto(e) {
  const a = e.selectionStart ?? 0, b = e.selectionEnd ?? 0, sel = e.type === 'password' ? '' : e.value.slice(a, b), volta = () => { e.focus(); e.setSelectionRange(a, b); };
  return [{ t: 'Recortar', k: 'x', off: !sel, f: async () => { await copia(sel); volta(); document.execCommand('delete'); } }, { t: 'Copiar', k: 'c', off: !sel, f: () => copia(sel) },
    { t: 'Colar', k: 'v', f: async () => { const { texto } = await manda('cola'); volta(); if (texto) document.execCommand('insertText', false, texto); else avisa('Não tem texto copiado. Imagem você cola com Ctrl+V.'); } }, null, { t: 'Selecionar tudo', k: 'a', off: !e.value, f: () => { e.focus(); e.select(); } }];
}
function itensDe(alvo) {
  const campo = alvo.closest('textarea,input:not([type=file])'); if (campo) return [itensTexto(campo)];
  const l = alvo.closest('[data-conv]'); if (l) { const c = S.d.conversas.find((x) => x.id === +l.dataset.conv); return c ? [itensConversa(c), l] : null; }
  const j = alvo.closest('[data-proj]'); if (j) { const p = S.d.projetos.find((x) => x.id === +j.dataset.proj); return p ? [itensProjeto(p), j] : null; }
  const ft = alvo.closest('[data-foto]'), fotoAqui = ft && _fotos.get(ft); if (fotoAqui) return [itensFoto(fotoAqui)];
  const sel = String(getSelection()).trim(), link = alvo.closest('button[title^="http"]'), it = []; if (sel) it.push({ t: 'Copiar', k: 'c', f: () => copia(sel) }); if (link) it.push({ t: 'Copiar o link', k: 'l', f: () => copia(link.title) });
  const b = alvo.closest('.ele[data-id],.eu'), m = b && S.v === 'conversa' && S.conv.mensagens.find((x) => String(x.id) === b.dataset.id); if (m && m.texto) { it.push({ t: m.papel === 'eu' ? 'Copiar a mensagem' : 'Copiar a resposta', k: sel ? 't' : 'c', f: () => copia(m.texto.replace(/\s*\[\d+\]/g, '')) }); if (m.papel === 'eu' && m.id && !S.ocupado) it.push(...(S.temp ? [] : [{ t: 'Seguir daqui em outra conversa', k: 's', f: () => ramifica(m) }]), { t: 'Voltar pra cá e editar', k: 'v', f: () => volta(m) }); if (m.papel !== 'eu' && ultima(m) && !S.ocupado) it.push({ t: 'Refazer', k: 'r', f: refaz }); }
  return it.length ? [it] : null;
}
addEventListener('contextmenu', (e) => { e.preventDefault(); if (e.target.closest?.('.menu')) return; const r = S.d && itensDe(e.target); if (!r) { fechaMenu(); return; } let { clientX: x, clientY: y } = e; if (!x && !y) { const q = e.target.getBoundingClientRect(); x = q.left + 12; y = q.bottom; } abreMenu(x, y, ...r); });
function tresPontos(nome, itens) { return h('button.tres', { type: 'button', 'aria-label': 'Opções de ' + nome, title: 'Opções', 'aria-haspopup': 'menu', onclick: (e) => { e.stopPropagation(); const r = e.currentTarget.getBoundingClientRect(); abreMenu(r.left, r.bottom + 4, itens(), e.currentTarget.closest('.lin')); } }, ic('tres', 18)); }

// ---------- ligado ao Jarvis (só dentro da janela dele; no navegador não existe) ----------
// a janela conta quando ele dorme, acorda ou reinicia; a página mostra isso na hora e volta sozinha, na mesma conversa
(() => {
  const casa = window.chrome?.webview; if (!casa) return; let estado = 'acordado', falhas = 0; const tudo = document.querySelector('#tudo');
  const acorda = h('button.forte', { type: 'button', onclick: () => { casa.postMessage('acorda'); pinta('acordando'); } }, 'Acordar o Jarvis'), titulo = h('b'), texto = h('p'), capa = h('.pausa', { hidden: true, role: 'status' }, h('div', null, h('img', { src: '/icone.svg', width: '64', height: '64', alt: '' }), titulo, texto, acorda));
  document.documentElement.classList.add('janela'); document.body.append(capa);
  function pinta(e) {
    const dorme = e === 'dormindo'; titulo.textContent = dorme ? 'O Jarvis está dormindo' : 'O Jarvis está voltando'; texto.textContent = dorme ? 'Suas conversas estão guardadas. Acorda ele pra continuar de onde parou.' : 'Assim que ele abrir, você continua daqui mesmo.';
    acorda.hidden = !dorme; capa.classList.toggle('volta', !dorme); capa.hidden = false; tudo.inert = true;
  }
  S.aoPulsar = (ok) => {
    if (ok) { falhas = 0; if (!capa.hidden && estado === 'acordado') { capa.hidden = true; tudo.inert = false; document.querySelector('#msg')?.focus(); } return; }
    if (estado === 'acordado' && ++falhas >= 2) { pinta('acordando'); if (falhas % 2 === 0) casa.postMessage('perdido'); }
  };
  casa.addEventListener('message', (e) => { if (String(e.data).startsWith('ir:')) { const ir = String(e.data).slice(3); if (ir !== 'volta') abre(ir); else if (S.v === 'remoto') nova(); return; } if (e.data === estado) return; estado = e.data; falhas = 0; if (estado === 'acordado') pulso(); else pinta(estado); });
  casa.postMessage('oi');
})();
