'use strict';
// A conversa ao vivo: a pessoa vai falando e ele vai fazendo. Quem ouve, decide e fala é o Jarvis (conversa_voz.py); aqui é só o painel com o que está acontecendo.
Object.assign(I, { onda: 'M4 10v4M8 6.5v11M12 3.5v17M16 7v10M20 10v4', mudo: 'M9 5a3 3 0 0 1 6 0v5M15 13.4A3 3 0 0 1 9 12V9M5 11a7 7 0 0 0 11.5 5.4M19 11a7 7 0 0 1-.6 2.8M12 18v3M4 4l16 16', sobe: 'M12 19V5M6 11l6-6 6 6', calado: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5' });
const V = { on: false, e: 'ouvindo', x: '', ouvi: '', nota: '', lista: [], dono: true, mudo: false, id: null, conv: null, no: null, corta: null };
const vivaAqui = () => V.on && (S.v === 'conversa' || S.v === 'code') && (S.id != null ? String(S.id) === String(V.id) : S.conv === V.conv);
const vivaFaz = (o, d = {}) => manda('viva/faz', { o, ...d }).catch((e) => { if (V.on) avisa(e.message); });
const botaoViva = () => h('button.quadrado', { type: 'button', id: 'aovivo', 'aria-label': 'Conversar ao vivo', title: 'Conversar ao vivo: você vai falando e ele vai fazendo. Dá pra ligar falando: Ei Jarvis, vamos conversar', onclick: () => vivaLiga() }, ic('onda', 21));

function vivaPainel() {
  if (V.no) return V.no;
  const b = (cls, icone, nome, f) => h('button.quadrado' + cls, { type: 'button', 'aria-label': nome, title: nome, onclick: f }, ic(icone, 20));
  V.no = h('section.viva', { 'aria-label': 'Conversa ao vivo' }, h('.vt', null, h('span.onda', { 'aria-hidden': 'true' }, h('i'), h('i'), h('i'), h('i'), h('i')), h('.vd', { role: 'status', 'aria-live': 'polite' }, h('b'), h('small')),
    b('.vcala', 'calado', 'Parar de falar', () => vivaFaz('cala')), b('.vmudo', 'mic', 'Fechar o microfone', () => { V.mudo = !V.mudo; vivaFaz('mudo', { v: V.mudo }); pintaViva(); }), h('button.cinza.vfim', { type: 'button', onclick: () => vivaFaz('fim') }, 'Encerrar')), h('ol.vl')); return V.no;
}
const VIVA_DIZ = { ouvindo: 'Te ouvindo', entendendo: 'Entendendo', falando: 'Falando', mudo: 'Microfone fechado', ligando: 'Ligando o microfone' };
function pintaViva() {
  if (!V.on) return; const n = vivaPainel(), faz = V.lista.find((i) => i.e === 'fazendo'), fila = V.lista.filter((i) => i.e === 'fila'), feitos = V.lista.filter((i) => ['feito', 'erro', 'parado'].includes(i.e)).slice(-3); n.dataset.e = V.e;
  $('.vd b', n).textContent = VIVA_DIZ[V.e] + (V.e === 'ouvindo' && faz ? ', e trabalhando' : '');
  $('.vd small', n).textContent = V.nota || (V.e === 'falando' ? V.x : V.e === 'ouvindo' && V.x ? V.x + '…' : V.e === 'mudo' ? 'Ele não te ouve. O que está fazendo continua.' : V.ouvi ? 'Você: ' + V.ouvi : V.e === 'ligando' ? 'Só um instante.' : 'Pode falar uma coisa atrás da outra. Pedido novo entra na lista, correção entra no que ele já está fazendo. Pra parar, fala “para tudo”.' + (V.dono ? '' : ' Pra me interromper falando, grave sua voz no launcher.'));
  const m = $('.vmudo', n), nome = V.mudo ? 'Abrir o microfone' : 'Fechar o microfone'; m.setAttribute('aria-label', nome); m.title = nome; m.classList.toggle('on', V.mudo); if (m.dataset.i !== String(V.mudo)) { m.dataset.i = String(V.mudo); m.replaceChildren(ic(V.mudo ? 'mudo' : 'mic', 20)); }
  const chave = JSON.stringify([feitos, faz, fila]), l = $('.vl', n); if (l.dataset.k === chave) return; l.dataset.k = chave; l.hidden = !V.lista.length;
  const linha = (i, sinal, rot, ...bs) => h('li.' + i.e, null, h('span.vs', { 'aria-hidden': 'true' }, sinal), h('span.vx', null, h('em', null, rot), i.x, i.mais.map((x) => h('small', null, '+ ' + x))), ...bs), bt = (icone, nome, o, id) => h('button.quadrado.p', { type: 'button', 'aria-label': nome, title: nome, onclick: () => vivaFaz(o, { id }) }, ic(icone, 16));
  l.replaceChildren(...feitos.map((i) => linha(i, ic(i.e === 'feito' ? 'visto' : i.e === 'erro' ? 'fechar' : 'para', 14), i.e === 'feito' ? 'Pronto' : i.e === 'erro' ? 'Não deu' : 'Parado')), ...(faz ? [linha(faz, h('span.gira.mini'), 'Fazendo', bt('para', 'Parar este', 'para', faz.id))] : []),
    ...fila.map((i, k) => linha(i, String(k + 1), k ? 'Depois' : 'Em seguida', k ? bt('sobe', 'Passar na frente', 'sobe', i.id) : null, bt('fechar', 'Tirar da lista', 'tira', i.id)))); l.scrollTop = l.scrollHeight;
}
/** O microfone nunca fica aberto sem a pessoa ver: fora da conversa, um aviso fixo com o botão de encerrar. */
function pintaPilula() {
  let p = $('#vivap'); const mostra = V.on && !(V.no && V.no.isConnected); if (!mostra) { p?.remove(); return; } if (p) return;
  p = h('div', { id: 'vivap', role: 'status' }, h('span.gira.mini'), h('span', null, 'Conversa ao vivo ligada'), V.id != null && !String(V.id).startsWith('t') ? h('button.cinza', { type: 'button', onclick: () => abre('c' + V.id) }, 'Voltar pra ela') : null, h('button.cinza', { type: 'button', onclick: () => vivaFaz('fim') }, 'Encerrar')); document.body.append(p);
}
function vivaPoe() { const e = $('.escreve'); if (e && vivaAqui()) { if (V.no?.parentElement !== e) e.insertBefore(vivaPainel(), $('form', e)); e.classList.add('comviva'); pintaViva(); } else { V.no?.remove(); $('.escreve.comviva')?.classList.remove('comviva'); } pintaPilula(); }

/** O pedido falado começou a andar: aparece na conversa igual a um digitado, e a resposta chega ao vivo no mesmo lugar. */
async function vivaPedido(d) {
  const era = vivaAqui(); V.id = d.id; if (!era) { atualiza().catch(() => 0); return; }
  if (S.v === 'code') { S.v = 'conversa'; telaConversa(); } if (S.id == null) { S.id = d.id; if (!S.temp) history.replaceState(null, '', '#c' + d.id); }
  for (let i = 0; S.ocupado && i < 80; i++) await new Promise((r) => setTimeout(r, 50));
  if (!V.on && !S.id || String(S.id) !== String(d.id) || S.v !== 'conversa') return; const ms = S.conv.mensagens, u = ms[ms.length - 1];
  if (!u || u.papel !== 'eu' || u.texto !== d.x) { const m = { papel: 'eu', texto: d.x, extra: { voz: true } }; $('.vazio')?.remove(); ms.push(m); $('#msgs').append(mensagem(m)); }
  if (!S.ocupado) corre('assiste', { conversa: d.id });
}
function vivaNovidade(d) {
  if (d.t === 'nivel') { V.no?.style.setProperty('--v', d.v); return; } if (d.t === 'vivo') return;
  if (d.t === 'viva') { V.e = d.e; V.x = d.x; if (d.e !== 'ouvindo') V.nota = ''; if (d.e !== 'ouvindo') V.no?.style.setProperty('--v', 0); }
  else if (d.t === 'ouvi') { V.ouvi = d.x; V.nota = ''; } else if (d.t === 'nota') { V.nota = d.x; setTimeout(() => { if (V.nota === d.x) { V.nota = ''; pintaViva(); } }, 3500); }
  else if (d.t === 'lista') V.lista = d.l; else if (d.t === 'comecou') { V.dono = d.dono; } else if (d.t === 'pedido') vivaPedido(d); else if (d.t === 'acabou' && d.x) avisa(d.x);
  pintaViva();
}
const vivaLiga = tenta(async () => {
  if (V.on) { vivaFaz('fim'); return; } if (S.v === 'code' && !C.pasta) { avisa('Escolhe a pasta primeiro.'); return; }
  const code = naAba(), eu = new AbortController(); Object.assign(V, { on: true, e: 'ligando', x: '', ouvi: '', nota: '', lista: [], mudo: false, id: S.id, conv: S.conv, corta: eu }); vivaPainel(); vivaPoe(); const r0 = setInterval(vivaPoe, 400);
  try {
    const r = await fetch('/api/viva', { method: 'POST', headers: { 'X-Jarvis': '1', 'Content-Type': 'application/json' }, signal: eu.signal, body: JSON.stringify({ conversa: S.id, projeto: S.novaNo, temp: S.temp, agente: S.agente, ecode: code, ...(code && !S.id ? { pasta: C.pasta || S.conv.pasta, code: C.cfg } : {}) }) });
    if (!r.ok) throw new Error((await r.json()).erro || 'Não deu pra ligar o microfone.');
    const leitor = r.body.getReader(), dec = new TextDecoder(); let b = '', k;
    for (;;) { const { done, value } = await leitor.read(); if (done) break; b += dec.decode(value, { stream: true }); while ((k = b.indexOf('\n')) >= 0) { const d = JSON.parse(b.slice(0, k)); b = b.slice(k + 1); vivaNovidade(d); } }
  } catch (e) { if (e.name !== 'AbortError') throw e instanceof TypeError ? new Error('O Jarvis fechou, então a conversa ao vivo parou.') : e; }
  finally { clearInterval(r0); V.on = false; V.no?.remove(); V.no = null; vivaPoe(); pintaVai(); }
});
/** Escolheu a pasta logo depois de pedir por voz: agora dá pra ligar. */
function vivaComPasta() { const t = V.espera; V.espera = 0; if (t && Date.now() - t < 120000 && C.pasta && S.v === 'code') vivaLiga(); }
/** "Ei Jarvis, vamos conversar": liga na conversa que está na tela. Em outra página, começa uma nova. Pediu no Code, vai pro Code. */
async function vivaPorVoz(onde) {
  if (V.on) return; if (onde === 'code' && !naAba()) await abre('code'); else if (S.v !== 'conversa' && S.v !== 'code') nova();
  if (S.v === 'code' && !C.pasta) { V.espera = Date.now(); avisa('Escolhe a pasta, que aí eu já começo a ouvir.'); return; }
  vivaLiga();
}
/** Digitar com a conversa ligada vale como falar: entra na mesma lista. */
function vivaDigitou() { const t = $('#msg'), x = t?.value.trim(); if (!vivaAqui() || !x || S.anexos.length) return false; vivaFaz('diz', { x }); t.value = ''; S.rascunho[chaveR()] = ''; anotaRascunho(); cresce(t); pintaVai(); return true; }
