'use strict';
// O painel da esquerda (Chat, Code e as sessões): recolhe numa barra fina de ícones, estica arrastando a borda, e lembra como a pessoa deixou.
Object.assign(I, { barra: 'M4 5h16v14H4zM9 5v14' });
const L = { fino: false, larg: 290, fechados: new Set() }, LARG = [230, 520], estreita = () => innerWidth <= 820;
try { const g = JSON.parse(localStorage.getItem('lado')) || {}; L.fino = g.fino === true; if (g.larg >= LARG[0] && g.larg <= LARG[1]) L.larg = g.larg; L.fechados = new Set(Array.isArray(g.fechados) ? g.fechados.map(String).slice(0, 200) : []); } catch { /* nada guardado ainda */ }
function guardaLado() { try { localStorage.setItem('lado', JSON.stringify({ fino: L.fino, larg: L.larg, fechados: [...L.fechados] })); } catch { /* sem espaço: só não lembra */ } }
function medeLado() { const f = L.fino && !estreita(); lado.classList.toggle('fino', f); lado.style.width = f ? '' : L.larg + 'px'; }
function refazLado() { medeLado(); lado.dataset.aba = ''; lado.replaceChildren(); desenhaLado(); }
/** Recolhe ou abre. Sem dizer nada, troca. No celular ou janela estreita, o painel já é de abrir por cima. */
function dobraLado(v = !L.fino) { if (estreita()) { lado.classList.toggle('aberta'); return; } if (L.fino === v) return; L.fino = v; guardaLado(); refazLado(); $(v ? '.abrel' : '.dobral', lado)?.focus({ preventScroll: true }); }
const botaoDobra = () => h('button.quadrado.p.dobral', { type: 'button', 'aria-label': 'Recolher o painel', title: 'Recolher (Ctrl+B)', onclick: () => dobraLado(true) }, ic('barra', 19));
/** O título de um grupo, que abre e fecha. A sessão que está na tela continua aparecendo com ele fechado. */
function dobra(id, nome, n) { const on = !L.fechados.has(id); return h('button.dobra', { type: 'button', 'aria-expanded': String(on), title: on ? 'Fechar' : 'Abrir', onclick: () => { if (on) L.fechados.add(id); else L.fechados.delete(id); guardaLado(); desenhaLado(); [...lado.querySelectorAll('.dobra')].find((x) => x.textContent.startsWith(nome))?.focus({ preventScroll: true }); } }, ic('desce', 15), h('span', null, nome), on ? null : h('small', null, n)); }
function alcaLado() {
  const anda = (e) => { const x = e.clientX - lado.getBoundingClientRect().left, f = x < 150; if (f !== L.fino) { L.fino = f; medeLado(); desenhaLado(); } if (!f) { L.larg = Math.round(Math.min(Math.max(LARG[0], x), LARG[1], innerWidth * .45)); lado.style.width = L.larg + 'px'; } };
  return h('.puxal', { title: 'Arrasta pra mudar a largura. Dois cliques voltam ao normal.', ondblclick: () => { L.larg = 290; L.fino = false; guardaLado(); refazLado(); }, onpointerdown: (e) => {
    if (e.button) return; e.preventDefault(); document.body.classList.add('puxando'); const solta = () => { removeEventListener('pointermove', anda); removeEventListener('pointerup', solta); removeEventListener('pointercancel', solta); document.body.classList.remove('puxando'); guardaLado(); refazLado(); };
    addEventListener('pointermove', anda); addEventListener('pointerup', solta); addEventListener('pointercancel', solta); } });
}
/** A barra fina: os mesmos lugares do painel aberto, em ícone, e só as sessões que pedem atenção (trabalhando, esperando você, não lida). */
function pintaFino(d, code) {
  const foco = document.activeElement && lado.contains(document.activeElement) ? document.activeElement.getAttribute('aria-label') : null, b = (n, nome, f, on, cor, cls = '') => h('button.fi' + cls, { type: 'button', 'aria-label': nome, title: nome, 'aria-pressed': on == null ? null : String(on), onclick: f }, ic(n, 21, cor));
  const chama = d.conversas.filter((c) => !c.arquivada && ((d.andando || []).includes(String(c.id)) || (d.esperando || []).includes(String(c.id)) || c.nao_lida)).slice(0, 12), diz = (c) => (d.esperando || []).includes(String(c.id)) ? 'esperando você' : (d.andando || []).includes(String(c.id)) ? 'trabalhando agora' : 'não lida';
  lado.dataset.aba = 'fino'; lado.replaceChildren(b('barra', 'Abrir o painel (Ctrl+B)', () => dobraLado(false), null, null, '.abrel'), h('hr'), b('balao', 'Chat', () => { if (code) nova(); }, !code), b('codigo', 'Code', () => { if (!code) abre('code'); }, code), h('hr'),
    b('mais', code ? 'Sessão nova' : 'Conversa nova', () => (code ? novaCode() : nova()), null, null, '.novo'), b('lupa', 'Procurar (Ctrl+K)', () => { dobraLado(false); $('#busca')?.focus(); }),
    h('.lista', null, chama.map((c) => h('button.fi.ses', { type: 'button', 'aria-label': c.nome + ', ' + diz(c), title: c.nome + '\n' + diz(c), 'aria-current': String(S.v === 'conversa' && S.id === c.id), 'data-conv': c.id, onclick: () => abre('c' + c.id) }, h('b', null, (c.nome.match(/[\p{L}\p{N}]/u) || ['?'])[0].toUpperCase()), diz(c) === 'trabalhando agora' ? h('i.gira.mini') : h('i.ponto' + (diz(c) === 'esperando você' ? '.pede' : ''))))),
    h('hr'), b('cel', 'Acesso remoto', () => abre('remoto'), S.v === 'remoto', '#22d3ee'), b('livro', 'Memória', () => abre('memoria'), S.v === 'memoria' || S.v === 'conhecer', '#22d3ee'), b('pecas', 'Skills e agentes', () => abre('ferramentas'), S.v === 'ferramentas', '#22d3ee'), alcaLado());
  if (foco) [...lado.querySelectorAll('.fi')].find((x) => x.getAttribute('aria-label') === foco)?.focus({ preventScroll: true });
}
medeLado(); let _estreita = estreita(); addEventListener('resize', () => { if (estreita() !== _estreita) { _estreita = estreita(); if (S.d) refazLado(); else medeLado(); } });
