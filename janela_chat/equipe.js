'use strict';
// O chat pai de um projeto: divide o pedido entre os chats filhos, mostra cada um trabalhando e oferece o que vale a pena depois.
Object.assign(I, { equipe: 'M12 4v4M12 8a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M12 8v4M5 16v-2a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v2M5 21a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M12 12v4M12 21a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M19 21a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5', tela: 'M4 5h16v14H4zM4 9h16M8 13h5M8 16h8', dados: 'M5 6c0-1.700 3-3 7-3s7 1.300 7 3-3 3-7 3-7-1.300-7-3zM5 6v12c0 1.700 3 3 7 3s7-1.300 7-3V6M5 12c0 1.700 3 3 7 3s7-1.300 7-3', pincel: 'M4 20c3 0 4-1 4-3a2.500 2.500 0 0 1 5 0c0 3-4 4-9 3zM11 15l8-10 1 1-7 11', prova: 'M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M8 15h8', chave: 'M15 4a5 5 0 0 0-4.700 6.700L4 17v3h3l6.300-6.300A5 5 0 1 0 15 4zM16 8h.01' });
Object.assign(CARA_AG, { telas: 'tela', servidor: 'dados', designer: 'pincel', testes: 'prova', consertos: 'chave', seguranca: 'escudo', escritor: 'lapis' });
const ehPai = () => S.v === 'conversa' && !!(S.conv && S.conv.chefe), paiDe = (pid) => S.d.conversas.find((c) => c.chefe && c.projeto === pid);
const abrePai = tenta(async (pid, texto, manda_) => { const r = await manda('chefe/abre', { projeto: pid }); await atualiza(); await abre('c' + r.id); if (texto) { const t = $('#msg'); t.value = texto; cresce(t); pintaVai(); if (manda_) await envia(); else t.focus(); } });

// ---------- na lista do lado: o pai em cima, os filhos dentro dele, e as outras embaixo ----------
const FILHOS = 6;
function dentroDoProj(p, l) {
  const pai = l.find((c) => c.chefe) || S.d.conversas.find((c) => c.chefe && c.projeto === p.id && c.arquivada), fs = pai ? l.filter((c) => c.pai === pai.id).sort((a, b) => b.id - a.id) : [], outras = l.filter((c) => !c.chefe && !(pai && c.pai === pai.id)), on = S.v === 'conversa' && pai && S.id === pai.id;
  const vivo = (c) => (S.d.andando || []).includes(String(c.id)) || (S.d.esperando || []).includes(String(c.id)) || S.id === c.id && S.v === 'conversa', k = 'eq:' + p.id, tudo = S.abertas.has(k), mostra = tudo ? fs : fs.filter((c, i) => i < FILHOS || vivo(c)), sobra = fs.length - mostra.length;
  const linha = h('.lin.pai' + (pai && pai.nao_lida ? '.nova' : ''), pai ? { 'data-conv': pai.id } : {}, h('button.item', { type: 'button', 'aria-current': String(!!on), title: 'Divide o trabalho entre os chats deste projeto', onclick: () => (pai ? abre('c' + pai.id) : abrePai(p.id)) }, pai && (S.d.andando || []).includes(String(pai.id)) ? h('i.gira.mini', { role: 'img', 'aria-label': 'Trabalhando agora' }) : ic('equipe', 18, '#22d3ee'), h('span', null, pai ? pai.nome : 'Chat pai'), fs.length ? h('small', null, fs.length) : null), pai ? tresPontos(pai.nome, () => itensConversa(pai)) : null);
  return [linha, fs.length ? h('.filhos', null, mostra.map(linhaConversa), sobra > 0 || tudo && fs.length > FILHOS ? h('button.item.maisf', { type: 'button', onclick: () => { if (tudo) S.abertas.delete(k); else S.abertas.add(k); desenhaLado(); } }, tudo ? 'Mostrar menos' : 'Mais ' + sobra) : null) : null, ...outras.map(linhaConversa)].filter(Boolean);
}

// ---------- o cartão da equipe ----------
const DIZ_E = { espera: 'Na fila', fazendo: 'Fazendo', feito: 'Pronta', parou: 'Parou', erro: 'Deu erro', voce: 'Precisa de você' };
const pctDe = (l) => Math.round(l.reduce((s, t) => s + (t.e === 'feito' ? 100 : t.e === 'fazendo' ? Math.min(99, t.pct || 0) : 0), 0) / Math.max(1, l.length));
/** Manda pro pai: se ele está trabalhando, vira recado e ninguém para; senão é uma mensagem normal. */
const dizPai = tenta(async (texto) => { if (S.ocupado) { await recadoPai(texto); return; } const t = $('#msg'), era = t.value; t.value = texto; await envia(); const n = $('#msg'); if (n && era && !n.value) { n.value = era; cresce(n); } });
const recadoPai = async (texto) => { const m = S.vivo; if (m) { (m.extra.falas ||= []).push({ x: texto, r: '' }); S.saindo?.eq?.novo(); } try { await manda('recado', { conversa: S.id, texto }); } catch (x) { if (m) { m.extra.falas = m.extra.falas.filter((f) => f.r || f.x !== texto); S.saindo?.eq?.novo(); } throw x; } };
function cartaoEquipe(m, vivo) {
  const x = m.extra, nome = h('b'), sub = h('small'), conta = h('span.conta'), segs = h('.segs', { 'aria-hidden': 'true' }), lista = h('ol.eql'), falas = h('.eqf', { hidden: true }), linhas = new Map(); let t0 = Date.now(), rot = '';
  const e = h('section.eqp' + (vivo ? '.vivo' : ''), { 'aria-label': 'Os chats que estão nisso' }, h('.eqt', null, h('span.nomes', null, nome, sub), conta), segs, lista, falas);
  const poe = (el, k, v) => { if (el[k] !== v) el[k] = v; };
  function linha(t, i) {
    let l = linhas.get(t.id);
    if (!l) {
      l = { li: h('li'), ro: h('span.roda'), b: h('b'), s: h('small'), p: h('span.ep'), f: h('.efaz'), quem: null, est: null }; l.vai = h('button.eab', { type: 'button', onclick: () => { if (l.t.filho) abre('c' + l.t.filho); } }, l.ro, h('span.et', null, l.b, l.s), l.p); l.li.append(l.vai, l.f); linhas.set(t.id, l); if (vivo && linhas.size > 1) l.li.classList.add('entra');
    }
    l.t = t; const q = t.quem ? t.quem.nome : 'Jarvis', falta = t.e === 'espera' && (t.depende || []).length && (x.equipe || []).filter((y) => t.depende.includes(y.n) && y.e !== 'feito').map((y) => y.n), d = t.e === 'fazendo' ? t.d : t.e === 'espera' ? (falta && falta.length ? 'Espera a ' + falta.join(' e a ') : DIZ_E.espera) : t.d || DIZ_E[t.e];
    if (l.quem !== q) { l.quem = q; l.ro.replaceChildren(t.quem ? rosto(t.quem, 38) : rostoMeu(38)); } if (l.est !== t.e) { l.est = t.e; l.li.className = t.e + (l.li.classList.contains('entra') ? ' entra' : ''); l.f.replaceChildren(...acoesDe(t)); l.vai.disabled = !t.filho; }
    l.vai.disabled = !t.filho; l.vai.title = t.filho ? 'Abrir este chat' : t.pedido || ''; l.ro.style.setProperty('--p', (t.e === 'feito' ? 100 : t.e === 'fazendo' ? Math.max(4, t.pct || 0) : 0) + '%'); poe(l.b, 'textContent', t.n + '. ' + t.titulo); poe(l.s, 'textContent', q + '  ·  ' + d); poe(l.p, 'textContent', t.e === 'fazendo' ? (t.pct ? t.pct + '%' : '') : t.e === 'feito' ? (t.s ? tempoDe(t.s) : '') : t.e === 'espera' ? '' : DIZ_E[t.e]);
    if (lista.children[i] !== l.li) lista.insertBefore(l.li, lista.children[i] || null); return t.id;
  }
  function acoesDe(t) {
    const podeMexer = vivo || ultima(m); if (!podeMexer || S.temp) return []; const b = (t_, r, f) => h('button.cinza', { type: 'button', title: r, onclick: f }, t_);
    if (['parou', 'erro'].includes(t.e)) return [b('Tentar de novo', 'Continua no mesmo chat', () => dizPai('Refaz a tarefa ' + t.n))]; if (t.e === 'espera') return [h('button.quadrado', { type: 'button', title: 'Tirar da lista', 'aria-label': 'Tirar ' + t.titulo, onclick: () => dizPai('Tira a tarefa ' + t.n) }, ic('fechar', 16))]; if (t.e === 'voce') return [b('Responder', 'Escreve a resposta aqui embaixo', () => $('#msg')?.focus())]; return [];
  }
  function cabeca() {
    const l = x.equipe || [], n = l.filter((t) => t.e === 'feito').length, p = pctDe(l), s = Math.round((Date.now() - t0) / 1000), a = l.filter((t) => t.e === 'fazendo');
    poe(nome, 'textContent', !l.length ? rot || 'Começando' : vivo ? (a.length > 1 ? a.length + ' chats trabalhando' : a.length ? a[0].titulo : rot || 'Organizando') : x.planopai ? 'O plano, ainda parado' : n === l.length ? (n === 1 ? 'Tarefa pronta' : 'As ' + n + ' tarefas prontas') : n + ' de ' + l.length + ' tarefas prontas');
    poe(sub, 'textContent', vivo && l.length ? n + ' de ' + l.length + ' prontas' + (rot && !a.length ? '  ·  ' + rot : '') : ''); sub.hidden = !sub.textContent; conta.hidden = !l.length && !vivo; conta.replaceChildren(l.length ? h('b.pct', null, p + '%') : '', vivo ? h('span', null, tempoDe(Math.max(0, s))) : '');
    segs.hidden = l.length < 2 && !vivo; while (segs.children.length > l.length) segs.lastChild.remove(); while (segs.children.length < l.length) segs.append(h('i', null, h('u'))); l.forEach((t, i) => { const k = segs.children[i]; k.className = t.e; k.firstChild.style.width = (t.e === 'feito' ? 100 : t.e === 'fazendo' ? Math.max(3, t.pct || 0) : 0) + '%'; });
  }
  function novo() {
    const l = x.equipe || [], ids = new Set(l.map(linha)); for (const [id, y] of linhas) if (!ids.has(id)) { y.li.remove(); linhas.delete(id); } lista.hidden = !l.length;
    const fs = x.falas || []; falas.hidden = !fs.length; if (fs.length) falas.replaceChildren(...fs.slice(-8).flatMap((f) => [h('p.vc', null, f.x), h('.re', null, f.r ? md(f.r, null) : h('i.gira.mini', { role: 'img', 'aria-label': 'Passando pra ele' }))])); cabeca();
  }
  novo(); return { e, novo, tique: cabeca, diz: (r) => { rot = r; cabeca(); }, desde: (t) => { t0 = t; } };
}

/** Nasceu um chat filho no meio da resposta: ele já entra na lista do lado, sem esperar o fim. */
let _vf = 0; function vejoFilhos(l) { if (!Array.isArray(l) || !l.some((t) => t.filho && !S.d.conversas.some((c) => c.id === t.filho))) return; clearTimeout(_vf); _vf = setTimeout(() => atualiza().catch(() => 0), 250); }

// ---------- embaixo da resposta ----------
function fimDoPai(m) {
  const x = m.extra, f = []; if (!ultima(m) || S.ocupado) return f; const andou = (x.equipe || []).some((t) => t.e !== 'espera'), l = x.equipe || [];
  if (x.planopai) f.push(h('.botoes.plano', null, h('button.forte', { type: 'button', onclick: tenta(async () => { if (emCode() && codePerm() === 'plano') await mudaCfg({ perm: 'edita' }); await dizPai('Pode começar'); }) }, 'Começar'), h('small', null, l.length > 1 ? 'Dá pra mudar falando comigo: tira a 2, junta tal coisa, pede pra 1 usar azul.' : 'Dá pra mudar falando comigo antes.')));
  else if (x.volta && andou) f.push(h('.botoes.plano', null, h('button.forte', { type: 'button', onclick: () => (x.parou || x.caiu ? continua(m) : dizPai('Pode continuar')) }, 'Continuar o que falta'), h('small', null, 'O que já está pronto fica como está.')));
  const o = x.ofertas || []; if (o.length) f.push(h('.ofertas', null, h('h4', null, 'Vale a pena agora'), h('.ofs', null, o.map(oferta)))); return f;
}
function oferta(o) {
  const b = h('button.claro', { type: 'button', onclick: tenta(async () => { if (!o.skill) { await dizPai(o.manda); return; } b.disabled = true; try { await vinculaSkill(projDe(S.conv.projeto), o.skill); b.textContent = 'Vinculada'; avisa(o.skill.titulo + ' agora entra sozinha neste projeto.'); } catch (e) { b.disabled = false; throw e; } }) }, o.skill ? 'Vincular' : 'Fazer');
  return h('.of', null, h('div', null, h('b', null, o.x), h('small', null, o.porque, o.arq ? h('span.arqo', null, o.arq) : null)), h('.obs', null, o.skill ? h('button.cinza', { type: 'button', onclick: () => { ALVO = { p: projDe(S.conv.projeto), qual: 'skills', volta: async () => { b.disabled = true; b.textContent = 'Vinculada'; } }; verSkill(o.skill.id); } }, 'Ler') : null, b));
}
const voltaPai = (c) => (c.pai ? h('button.irp.vpt', { type: 'button', title: 'Voltar pra quem dividiu o trabalho', onclick: () => abre('c' + c.pai) }, 'Veio do chat pai') : null);
const codePerm = () => { try { return JSON.parse(S.conv.code || '{}').perm; } catch { return ''; } };

// ---------- o pai quando ainda não tem nada, e a porta dele na página do projeto ----------
function vazioPai() {
  const p = projDe(S.conv.projeto), usa = (t, vai) => () => { const x = $('#msg'); x.value = t; cresce(x); if (vai) envia(); else { x.focus(); x.setSelectionRange(x.value.length, x.value.length); } };
  return h('.vazio.vpai.entra', null, h('h1', null, 'O que precisa sair em ' + (p ? p.nome : 'este projeto') + '?'), h('p.sub', null, 'Pede tudo de uma vez, do seu jeito ou em lista. Eu divido, ponho cada parte num chat com o agente certo, acompanho e confiro no fim. Enquanto eles trabalham, dá pra falar comigo e mudar o rumo.'),
    h('.ideias', null, h('button', { type: 'button', onclick: usa('O que você sugere fazer agora?', true) }, 'O que você sugere fazer agora?'), h('button', { type: 'button', onclick: usa('Me mostra só o plano primeiro:\n- ') }, 'Quero ver o plano antes de começar'), h('button', { type: 'button', onclick: usa('- \n- \n- ') }, 'Vou escrever uma lista'), h('button', { type: 'button', onclick: () => abre('p' + S.conv.projeto) }, 'Escolher os agentes deste projeto')));
}
function cartaPai(p) {
  const c = paiDe(p.id), id = c && String(c.id), anda = id && (S.d.andando || []).includes(id), pede_ = id && (S.d.esperando || []).includes(id), n = c ? S.d.conversas.filter((x) => x.pai === c.id && !x.arquivada).length : 0;
  return h('button.cpai' + (anda ? '.anda' : ''), { type: 'button', onclick: () => abrePai(p.id) }, h('span.icpai', { 'aria-hidden': 'true' }, ic('equipe', 26)), h('span.dpai', null, h('b', null, 'Chat pai'), h('small', null, pede_ ? 'Parado, esperando você responder' : anda ? 'Trabalhando agora com os chats deste projeto' : 'Pede tudo de uma vez. Ele divide entre os chats, põe o agente certo em cada um e confere no fim.')), n ? h('span.npai', null, quantos(n, 'chat', 'chats')) : null, h('span.vaipai', null, anda || pede_ ? 'Acompanhar' : 'Abrir'));
}
/** Escreveu três coisas ou mais numa sessão comum do projeto: oferece passar pro pai, uma vez. */
function ofereceDividir(d, t) {
  const e = $('#recom'), pid = lugarRec().projeto; if (!e || !pid || ehPai() || R.foram.has(chaveRec('dividir'))) return false; R.d = null; R.viu = ''; e.hidden = false; const sai = () => { R.foram.add(chaveRec('dividir')); limpaRec(); };
  e.replaceChildren(ic('equipe', 22), h('div', null, h('b', null, 'Isso são ' + d.partes + ' coisas. ', h('i', null, 'Quer que o chat pai divida?')), h('small', null, 'Cada parte vai pra um chat com o agente certo, e ele confere tudo junto no fim.')), h('button.forte', { type: 'button', onclick: tenta(async () => { const x = t.value; sai(); t.value = ''; guardaRascunho(); await abrePai(pid, x, true); }) }, 'Dividir'), h('button.quadrado.p', { type: 'button', 'aria-label': 'Agora não', title: 'Agora não', onclick: () => { sai(); recomenda(t); } }, ic('fechar', 17))); return true;
}
