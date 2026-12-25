'use strict';
// O Code: a mesma janela do chat, ligada numa pasta do PC. À esquerda as sessões, no meio a conversa, à direita a página pronta, o que mudou e os arquivos.
Object.assign(I, { pc: 'M4 5h16v11H4zM9 20h6M12 16v4', cel: 'M8 3h8v18H8zM11.500 18h1', atualiza: 'M20 11a8 8 0 1 0-2 6M20 5v6h-6', fora: 'M14 4h6v6M20 4l-9 9M18 14v6H4V6h6', lado: 'M4 5h16v14H4zM14 5v14', escudo: 'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z', forca: 'M4 19v-5M10 19V10M16 19V5', chip: 'M8 8h8v8H8zM5 5h14v14H5zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3', codigo: 'M9 7l-5 5 5 5M15 7l5 5-5 5', bandeira: 'M6 21V4h11l-2 4 2 4H6' });
const C = { d: null, cfg: null, pasta: null, info: null, lado: null, aba: 'previa', url: '', nome: '', tam: 'pc', mud: null, arqs: null, vendo: null, arv: null, abre: {}, segue: false, vivo: null, erro: null, larg: 0, baixa: null, aberta: false, jaTinha: [], viva: null, falta: false, livre: 0, calma: 700, esp: 0, partes: [], rola: { y: 0, segue: true } };
const emCode = () => S.v === 'conversa' && !!S.conv && S.conv.pasta != null && S.conv.pasta !== '';
const naAba = () => S.v === 'code' || emCode();  // a parte esquerda mostra as sessões do Code
const nomeDaPasta = (p) => String(p || '').split(/[\\/]/).filter(Boolean).pop() || '';
async function codeDados() { C.d = await pede('code/tudo'); C.cfg = C.cfg || { ...C.d.padrao }; return C.d; }

// ---------- o lado esquerdo ----------
function trocaAba() { const b = (n, t, on, f) => h('button', { type: 'button', 'aria-pressed': String(on), onclick: f }, ic(n, 17), t); return h('.abas', { role: 'group', 'aria-label': 'Chat ou Code' }, b('balao', 'Chat', !naAba(), () => { if (naAba()) nova(); }), b('codigo', 'Code', naAba(), () => { if (!naAba()) abre('code'); })); }
function listaCode(d) {
  const todas = d.conversas.filter((c) => c.pasta), vivas = todas.filter((c) => !c.arquivada), fix = vivas.filter((c) => c.fixada), velhas = todas.filter((c) => c.arquivada), grupos = new Map();
  for (const c of vivas) if (!c.fixada) { const k = c.pasta.toLowerCase(); if (!grupos.has(k)) grupos.set(k, []); grupos.get(k).push(c); }
  return [...(fix.length ? [h('.grupo', null, 'Fixadas'), ...fix.map(linhaConversa)] : []),
    ...[...grupos.values()].flatMap((l) => [h('.grupo', { title: l[0].pasta }, dobra('s:' + l[0].pasta.toLowerCase(), nomeDaPasta(l[0].pasta), l.length), h('button', { type: 'button', 'aria-label': 'Sessão nova em ' + nomeDaPasta(l[0].pasta), title: 'Sessão nova nesta pasta', onclick: () => novaCode(l[0].pasta) }, '+')), ...(L.fechados.has('s:' + l[0].pasta.toLowerCase()) ? l.filter((c) => S.id === c.id) : l).map(linhaConversa)]),
    vivas.length ? '' : h('p.grupo', null, 'Suas sessões aparecem aqui, separadas por pasta.'),
    velhas.length ? h('button.item.velhas', { type: 'button', 'aria-expanded': String(!!S.verVelhas), onclick: () => { S.verVelhas = !S.verVelhas; desenhaLado(); } }, ic('caixa', 17), h('span', null, 'Arquivadas'), h('small', null, velhas.length)) : '', ...(S.verVelhas ? velhas.map(linhaConversa) : [])];
}

// ---------- sessão nova ----------
const novaCode = tenta(async (pasta) => {
  guardaRascunho(); if (S.temp && S.id) manda('temp/some').catch(() => 0); await codeDados(); C.cfg = { ...C.d.padrao }; S.v = 'code'; S.id = null; S.temp = false; S.novaNo = null; S.agente = null; S.anexos = []; S.volta = null; limpaLado();
  S.conv = { nome: 'Sessão nova', projeto: null, mensagens: [], arquivos: [], pasta: null }; history.replaceState(null, '', '#code'); C.pasta = null; C.info = null; lado.classList.remove('aberta'); const p = pasta || (C.d.recentes.find((x) => x.existe) || {}).pasta;
  if (p) { try { C.info = await pede('code/pasta', { pasta: p }); C.pasta = S.conv.pasta = C.info.pasta; } catch { /* a pasta sumiu: escolhe outra */ } } if (S.v === 'code') await desenha();
});
async function usaPasta(p) { try { const i = await pede('code/pasta', { pasta: p }); C.pasta = i.pasta; C.info = i; S.conv.pasta = i.pasta; } catch (e) { C.pasta = null; C.info = null; S.conv.pasta = null; avisa(e.message); } if (S.v === 'code') telaNovaCode(); vivaComPasta(); }
const escolhePasta = tenta(async () => { avisa('Abri a janela do Windows pra você escolher.'); const r = await manda('code/escolhe'); if (!r.pasta) return; await codeDados(); if (emCode() && S.id) { await novaCode(r.pasta); return; } await usaPasta(r.pasta); });
function telaNovaCode() {
  const era = S.v === 'code' && $('.codeini') ? $('#msg')?.value : null, usa = (t) => () => { const x = $('#msg'); x.value = t; cresce(x); x.focus(); }, rec = C.d.recentes.filter((x) => x.pasta !== C.pasta).slice(0, 6), vazia = C.info && C.info.vazia;
  const ideias = vazia ? ['Cria um site de uma página, com html, css e js', 'Faz um programa em Python que organiza fotos por data', 'Monta um joguinho da cobrinha que roda no navegador'] : ['Explica o que esse projeto faz e como roda', 'Acha um erro aqui e conserta', 'Escreve os testes que faltam', 'Deixa a tela inicial mais bonita'];
  meio.replaceChildren(h('header.topo', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver sessões', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('div', null, h('b', null, 'Code'), h('span', null, 'A IA do seu PC trabalhando numa pasta sua'))),
    h('.papo', { id: 'papo' }, h('.codeini', null, h('h1', null, C.pasta ? 'O que vamos fazer em ' + C.info.nome + '?' : 'Em qual pasta eu vou trabalhar?'),
      C.pasta ? h('.pastaatual', null, pasta('#22d3ee', 26), h('div', null, h('b', null, C.info.nome), h('small', null, C.info.onde + (C.info.git.git ? '  ·  branch ' + C.info.git.atual : '  ·  ' + (C.info.git.aviso || 'sem Git')) + (vazia ? '  ·  pasta vazia' : ''))), h('button.cinza', { type: 'button', onclick: escolhePasta }, 'Trocar de pasta'))
        : h('.pastaatual', null, h('div', null, h('b', null, 'Escolhe a pasta do projeto'), h('small', null, 'Eu só leio e mudo o que está dentro dela.')), h('button.forte', { type: 'button', onclick: escolhePasta }, 'Escolher pasta')),
      rec.length ? h('.recentes', null, h('h4', null, C.pasta ? 'Outras pastas' : 'Usadas antes'), h('div', null, rec.map((x) => h('button', { type: 'button', disabled: !x.existe, title: x.pasta, onclick: () => usaPasta(x.pasta) }, pasta(x.existe ? '#8b9cff' : '#55555f', 20), h('span', null, h('b', null, x.nome), h('small', null, x.existe ? x.onde : 'não achei mais')))))) : null,
      C.pasta ? h('.ideias', null, ideias.map((t) => h('button', { type: 'button', onclick: usa(t) }, t))) : null)), h('div', { id: 'msgs', hidden: true }), compositor());
  const t = $('#msg'); if (era) t.value = era; cresce(t); if (C.pasta) t.focus();
}

// ---------- a barra de baixo ----------
const acha = (l, id) => l.find((x) => x.id === id) || l[0];
function barraCode() {
  const b = (id, i, t, f, dica) => h('button.cinza.cb', { type: 'button', id, title: dica, 'aria-expanded': 'false', onclick: f }, ic(i, 17), h('span', null, t)), c = C.cfg, m = C.d.modelos.find((x) => x.atual) || C.d.modelos[0], g = C.info && C.info.git;
  return [g && g.git ? b('cbranch', 'ramo', g.atual, abreBranch, 'Branch do Git') : null, b('cperm', 'escudo', acha(C.d.permissoes, c.perm).nome, () => abreOpcao('cperm', C.d.permissoes, 'perm'), 'O que ele pode fazer sem perguntar'),
    b('cforca', 'forca', c.ultra ? 'Ultracode' : acha(C.d.forcas, c.forca).nome + (c.agil ? ', ágil' : ''), abreForca, 'Capacidade'), botaoModelo(m.nome), h('span.vao')];
}
const botaoModelo = (nome) => h('button.cinza.cb', { type: 'button', id: 'cmodelo', title: 'A IA que responde', 'aria-expanded': 'false', onclick: tenta(abreModelo) }, ic('chip', 17), h('span', null, nome || 'IA local'));
function pintaBarra() { const d = $('#cbarra'); if (d && C.d) d.replaceChildren(...barraCode().filter(Boolean)); }
function painelCode(qual) { const d = $('#modos'), ja = !d.hidden && d.dataset.qual === qual; d.dataset.qual = qual; d.hidden = ja; document.querySelectorAll('.cb').forEach((x) => x.setAttribute('aria-expanded', String(!ja && x.id === qual))); return ja ? null : d; }
const fechaPainel = () => { const d = $('#modos'); if (d) d.hidden = true; document.querySelectorAll('.cb').forEach((x) => x.setAttribute('aria-expanded', 'false')); };
const ganhaPerde = (x) => [h('span.ganha', null, h('b', null, 'Ganha '), x.ganha), h('span.perde', null, h('b', null, 'Perde '), x.perde)];
const mudaCfg = tenta(async (d) => { const r = await manda('code/muda', { id: S.id || null, code: { ...C.cfg, ...d } }); C.cfg = r.code; C.d.padrao = { ...r.code, perm: r.code.perm === 'livre' ? C.d.padrao.perm : r.code.perm }; pintaBarra(); });
function abreOpcao(id, lista, k) { const d = painelCode(id); if (d) d.replaceChildren(...lista.map((o) => h('button', { type: 'button', 'aria-pressed': String(C.cfg[k] === o.id), onclick: async () => { await mudaCfg({ [k]: o.id }); fechaPainel(); } }, h('b', null, o.nome), ganhaPerde(o)))); }
function abreForca() {
  const d = painelCode('cforca'); if (!d) return; const c = C.cfg;
  const liga = (k, nome, o) => h('button.chave', { type: 'button', role: 'switch', 'aria-checked': String(c[k]), onclick: async () => { await mudaCfg({ [k]: !C.cfg[k] }); d.hidden = true; abreForca(); } }, h('span', null, h('strong', null, nome), ganhaPerde(o)), h('i.pino'));
  d.replaceChildren(...C.d.forcas.map((o) => h('button', { type: 'button', disabled: c.ultra, 'aria-pressed': String(!c.ultra && c.forca === o.id), onclick: async () => { await mudaCfg({ forca: o.id }); fechaPainel(); } }, h('b', null, o.nome), ganhaPerde(o))), liga('agil', 'Modo ágil', C.d.agil), liga('ultra', 'Ultracode', C.d.ultra));
}
async function abreModelo() {
  await codeDados(); const d = painelCode('cmodelo'); if (!d) return; ['modo', 'agente'].forEach((x) => $('#' + x)?.setAttribute('aria-expanded', 'false'));
  d.replaceChildren(...C.d.modelos.map((m) => h('button', { type: 'button', 'aria-pressed': String(m.atual), onclick: () => { if (m.atual) { fechaPainel(); return; } pedeModelo(m); } }, h('b', null, m.nome, h('em.tem', null, m.atual ? 'em uso' : m.tem ? 'já está no PC' : 'baixa ' + String(m.gb).replace('.', ',') + ' GB')), h('small.nota', null, m.feita, h('br'), m.notas.replace(/ (?=\d|de \d)/g, '\u00a0')), ganhaPerde(m))));
}
function pedeModelo(m) {
  fechaPainel(); const gb = String(m.gb).replace('.', ',') + ' GB', barra = h('i'), txt = h('span', null, 'Começando'), prog = h('.baixando', { hidden: true }, h('.trilho', null, barra), txt), vai = h('button.forte', { type: 'button' }, m.tem ? 'Trocar' : 'Baixar ' + gb), nao = h('button.cinza', { type: 'button', onclick: () => { if (C.baixa) manda('code/modelo/para').catch(() => 0); else fecha(); } }, 'Cancelar');
  vai.addEventListener('click', async () => {
    vai.disabled = true; prog.hidden = false; C.baixa = m.id; let erro = '';
    try { const r = await fetch('/api/code/modelo', { method: 'POST', headers: { 'X-Jarvis': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ modelo: m.id }) }); const l = r.body.getReader(), dec = new TextDecoder(); let b = '', ok = false;
      for (;;) { const { done, value } = await l.read(); if (done) break; b += dec.decode(value, { stream: true }); let k; while ((k = b.indexOf('\n')) >= 0) { const x = JSON.parse(b.slice(0, k)); b = b.slice(k + 1); if (x.t === 'baixa') { barra.style.width = x.pct + '%'; txt.textContent = x.pct + '%  ·  ' + String(x.feito).replace('.', ',') + ' de ' + String(x.total).replace('.', ',') + ' GB'; } else if (x.t === 'fim') ok = true; else if (x.t === 'erro') erro = x.x; else if (x.erro) erro = x.erro; } }
      if (!ok && !erro) erro = 'Parou no meio. Tenta de novo que continua de onde estava.';
    } catch { erro = 'O Jarvis não respondeu. Ele está aberto?'; }
    C.baixa = null; await codeDados().catch(() => 0); pintaBarra(); if (!erro) { S.d.onde.modelo = m.nome; pintaOnde(); } if (erro) { vai.disabled = false; prog.hidden = true; avisa(erro); return; } fecha(); avisa('Pronto. Agora o Jarvis usa a ' + m.nome + '.');
  });
  janelinha(h('h2', null, (m.tem ? 'Usar a ' : 'Baixar a ') + m.nome + '?'), h('p', null, ganhaPerde(m)), h('p', null, 'Vale pro Jarvis inteiro: voz, chat e Code, e muda nas Configurações também.' + (m.tem ? '' : ' São ' + gb + ' de download.') + ' A que você usa hoje é apagada depois, pra não ocupar espaço à toa.'), prog, h('.fim', null, nao, vai));
}
function abreBranch() {
  const d = painelCode('cbranch'); if (!d) return; const g = C.info.git, n = h('input.campo', { placeholder: 'Nome da branch nova', 'aria-label': 'Nome da branch nova', maxlength: '80' });
  const vai = tenta(async (nome, nova) => { const r = await manda('code/branch', { ...(S.id ? { id: S.id } : { pasta: C.pasta }), nome, nova }); C.info.git = r.git; pintaBarra(); fechaPainel(); avisa('Agora na branch ' + r.git.atual + '.'); if (C.lado) atualizaLado(); });
  d.replaceChildren(h('.branches', null, g.mudou ? h('p.olho', null, quantos(g.mudou, 'arquivo mudado', 'arquivos mudados') + ' ainda sem commit. O Git leva junto na troca, ou recusa se for perder algo.') : null,
    h('.lb', null, g.lista.map((x) => h('button.item', { type: 'button', 'aria-current': String(x === g.atual), onclick: () => (x === g.atual ? fechaPainel() : vai(x, false)) }, ic('ramo', 16), h('span', null, x), x === g.atual ? ic('feito', 16, '#22d3ee') : null))), h('form.nb', { onsubmit: (e) => { e.preventDefault(); if (n.value.trim()) vai(n.value.trim(), true); } }, n, h('button.cinza', { type: 'submit' }, 'Criar branch'))));
}

// ---------- os prints que ele tirou da página, antes e depois ----------
const fotoPrint = (p) => ({ id: idFoto(p.id), nome: 'Print ' + p.nome, url: urlPrint(p) }), urlPrint = (p) => '/api/imagem?id=' + (S.temp ? 't' : '') + p.id, VEZES = { antes: 'Antes', depois: 'Depois' };
function galeria(ps, vivo) {
  const vs = ['antes', 'depois'].filter((v) => ps.some((p) => p.vez === v)); if (!vs.length) return '';
  return h('.prints' + (vivo ? '.vivo' : ''), null, vs.map((v) => h('div', null, h('b', null, vs.length > 1 ? VEZES[v] : 'O que ele viu'), h('.filap', null, ps.filter((p) => p.vez === v).map((p) => {
    const im = h('img', { src: urlPrint(p), alt: 'Print: ' + p.nome + ', ' + VEZES[v].toLowerCase(), loading: 'lazy' }), b = h('button.print' + (p.w < 500 ? '.cel' : ''), { type: 'button', onclick: () => verPrint(ps, p.nome, v) }, im, h('span', null, p.nome)); im.addEventListener('error', () => b.remove()); return marcaFoto(b, { ...fotoPrint(p), abre: () => verPrint(ps, p.nome, v) });
  })))));
}
/** O print grande, com troca de tela e de antes pra depois sem perder o lugar da rolagem. */
function verPrint(ps, nome, vez) {
  const nomes = [...new Set(ps.map((p) => p.nome))], acha = () => ps.find((p) => p.nome === nome && p.vez === vez) || ps.find((p) => p.nome === nome), im = h('img'), folha = h('.folha', { tabindex: '0', 'aria-label': 'Print da página' }, im), cab = h('.cabp');
  const grupo = (rot, xs, on, vai) => (xs.length > 1 ? h('.abas', { role: 'group', 'aria-label': rot }, xs.map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(k === on), onclick: () => { vai(k); poe(); } }, t))) : null);
  const poe = () => {
    const p = acha(); vez = p.vez; im.src = urlPrint(p); im.alt = 'Print: ' + p.nome + ', ' + VEZES[vez].toLowerCase(); im.className = p.w < 500 ? 'cel' : ''; marcaFoto(im, fotoPrint(p));
    cab.replaceChildren(...[grupo('Tela', nomes.map((n) => [n, n]), nome, (k) => { nome = k; folha.scrollTop = 0; }), grupo('Antes ou depois', ['antes', 'depois'].filter((v) => ps.some((q) => q.nome === nome && q.vez === v)).map((v) => [v, VEZES[v]]), vez, (k) => { vez = k; }), ...barraFoto(fotoPrint(p))].filter(Boolean));
  };
  poe(); dlg.classList.add('foto'); dlg.addEventListener('close', () => dlg.classList.remove('foto'), { once: true }); janelinha(cab, folha); folha.focus();
}

// ---------- o que ele mudou, embaixo da resposta ----------
const pontoMais = (m) => h('em.pm', null, m.mais ? h('i.mais', null, '+' + m.mais) : null, m.menos ? h('i.menos', null, '-' + m.menos) : null);
function resumoCode(m) {
  const x = m.extra.code; if (!x) return ''; const ms = x.mudou || [], f = []; if ((x.prints || []).length) f.push(galeria(x.prints));
  if (ms.length) f.push(h('.mudou', null, h('.cabm', null, h('b', null, quantos(ms.length, 'arquivo mudado', 'arquivos mudados')), h('button.cinza', { type: 'button', onclick: () => abreLado('mudancas') }, 'Ver mudanças'), x.desfeito ? h('span.desf', null, x.desfeito === 'tudo' ? 'Desfeito' : 'Desfeito em parte') : m.id ? h('button.cinza', { type: 'button', onclick: () => desfazCode(m) }, 'Desfazer') : null),
    ms.slice(0, 8).map((y) => h('button.arqm', { type: 'button', onclick: () => abreLado('mudancas', y.arq) }, h('span', null, y.arq), y.como === 'novo' ? h('small', null, 'novo') : y.como === 'apagado' ? h('small.sai', null, 'apagado') : null, pontoMais(y))), ms.length > 8 ? h('small.resto', null, 'e mais ' + (ms.length - 8)) : null));
  if (m.extra.volta && ultima(m) && !S.ocupado) f.push(h('.botoes.plano', null, h('button.forte', { type: 'button', onclick: () => continua(m) }, x.quebrou ? 'Continuar consertando' : 'Continuar de onde parei'), h('small', null, x.quebrou ? 'Ele sabe qual é o erro e tenta de outro jeito.' : 'Não refaz o que já está pronto.')));
  if (x.previa) f.push(h('button.cinza.verpag', { type: 'button', onclick: () => abreLado('previa', x.previa) }, ic('pc', 17), 'Abrir ' + x.previa));
  if (x.plano && ultima(m) && !S.ocupado) f.push(h('.botoes.plano', null, h('button.forte', { type: 'button', onclick: async () => { await mudaCfg({ perm: 'edita' }); const t = $('#msg'); t.value = 'Pode fazer esse plano.'; envia(); } }, 'Fazer isso'), h('small', null, 'Muda a permissão pra "Editar sozinho".')));
  if (x.cortei) f.push(h('small.olho', null, 'Tirei da resposta uma coisa que ele disse que fez e os arquivos não confirmam.'));
  return h('.code', null, f);
}
function desfazCode(m, arq) {
  janelinha(h('h2', null, arq ? 'Desfazer ' + arq + '?' : 'Desfazer o que mudou aqui?'), h('p', null, 'Os arquivos voltam pro que eram antes. Se você mexeu num deles depois, eu não toco nele. O que um comando mudou não volta por aqui.'), h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.perigo', { type: 'button', onclick: tenta(async () => {
    const r = await manda('code/desfaz', { id: S.id, ...(m ? { mensagem: idDaPergunta(m) } : {}), arq }); fecha(); for (const y of S.conv.mensagens) if (r.desfeitas.includes(y.id) && y.extra.code) { y.extra.code.desfeito = r.como; const e = $('.ele[data-id="' + y.id + '"]'); if (e) pinta(e, y); } avisa(r.voltaram.length ? 'Voltei ' + quantos(r.voltaram.length, 'arquivo', 'arquivos') + '.' + (r.ficaram.length ? ' ' + r.ficaram.join(', ') + ' mudou depois, então deixei como está.' : '') : r.ficaram.length ? 'Não voltei: ' + r.ficaram.join(', ') + ' mudou depois.' : 'Não tinha nada pra desfazer.'); if (C.lado) atualizaLado();
  }) }, 'Desfazer')));
}
const idDaPergunta = (m) => { const l = S.conv.mensagens; for (let i = l.indexOf(m) - 1; i >= 0; i--) if (l[i].papel === 'eu') return l[i].id; return null; };

// ---------- o lado direito ----------
const cl = $('#code');
function limpaLado() { clearTimeout(C.branco); C.branco = 0; larga(); cl.hidden = true; cl.replaceChildren(); C.lado = null; C.url = ''; C.nome = ''; C.mud = C.arqs = C.vendo = C.arv = null; C.abre = {}; document.body.classList.remove('comlado'); }
function abreLado(aba, alvo) {
  if (!emCode() || !S.id) return; C.lado = S.id; C.aba = aba; painel.hidden = true; if (aba === 'previa' && alvo) C.nome = alvo; if (aba === 'arquivos' && alvo) C.vendo = { nome: alvo }; C.alvo = aba === 'mudancas' ? alvo : null; cl.hidden = false; document.body.classList.add('comlado'); if (C.larg) cl.style.width = C.larg + 'px'; pintaLado(); atualizaLado();
}
function pintaLado() {
  const t = (k, i, n) => h('button', { type: 'button', role: 'tab', 'aria-selected': String(C.aba === k), onclick: () => { C.segue = false; C.aba = k; pintaLado(); atualizaLado(); } }, ic(i, 16), n), q = (i, n, f, on) => h('button.quadrado.p', { type: 'button', title: n, 'aria-label': n, 'aria-pressed': on == null ? null : String(on), onclick: f }, ic(i, 17));
  larga(); cl.replaceChildren(...[h('.puxa', { role: 'separator', 'aria-orientation': 'vertical', 'aria-label': 'Largura do painel', onpointerdown: puxa }), h('.cabl', null, h('.tabs', { role: 'tablist' }, t('previa', 'pc', 'Prévia'), t('mudancas', 'ramo', 'Mudanças'), t('arquivos', 'pasta', 'Arquivos')), q('fechar', 'Fechar o painel', () => { C.segue = false; limpaLado(); })),
    C.aba === 'previa' ? h('.barl', null, q('atualiza', 'Recarregar a página', () => carregaPrevia(true)), h('span.end', { id: 'endereco', title: C.nome }, C.nome || 'Nenhuma página aberta'), h('span.montando', { id: 'montando', hidden: true, title: 'A página aparece enquanto ele escreve' }, h('i.vivo'), 'Ao vivo'), q('pc', 'Tamanho de computador', () => { C.tam = 'pc'; pintaLado(); atualizaLado(); }, C.tam === 'pc'), q('cel', 'Tamanho de celular', () => { C.tam = 'cel'; pintaLado(); atualizaLado(); }, C.tam === 'cel'), q('fora', 'Abrir no navegador', tenta(() => C.url ? manda('link', { url: C.url }) : 0))) : null, C.aba === 'previa' ? h('.errol', { id: 'errol', role: 'status', hidden: true }) : null, h('.corpol', { id: 'corpol' })].filter(Boolean)); poeTira();
}
const atualizaLado = tenta(async () => { if (!C.lado || cl.hidden) return; if (C.aba === 'previa') await carregaPrevia(); else if (C.aba === 'mudancas') await carregaMudancas(); else await carregaArquivos(); });
// a página conta sozinha se deu erro (janela_previa/olho.js). Só vale recado do quadro que está aberto aqui, e o texto dele nunca vira página nem ordem
addEventListener('message', (e) => {
  const d = e.data, f = d && [...document.querySelectorAll('#corpol iframe')].find((x) => x.contentWindow === e.source); if (!f || e.origin !== new URL(f.dataset.url).origin) return; const viva = 'viva' in f.dataset, chega = _q && _q.f === f;
  if (d.jarvis === 'rolou' && viva && !chega && Number.isFinite(d.y)) { C.rola = { y: d.y, segue: !!d.fim }; return; }
  if (d.jarvis === 'pronta' && viva && chega) { if (Array.isArray(d.partes)) C.partes = d.partes.slice(0, 3000).filter(Number.isInteger); if (Number.isFinite(d.y)) C.rola.y = d.y; chegou(true); return; }
  if (d.jarvis !== 'previa' || !Array.isArray(d.erros)) return; const erros = d.erros.map(String);
  if (!viva) { if (chega) chegou(true); C.jaTinha = erros; mede(erros, d.vazia === true); return; }
  if (!chega || _q.boa) return;
  if (erros.some((x) => !SO_ARQUIVO.test(x) && !C.jaTinha.includes(x))) { chegou(false); return; }  // esse pedaço ainda não abre: fica a última que abriu
  if (d.vazia === true) { _q.branca ||= Date.now(); cansa(); return; }
  _q.boa = true; clearTimeout(_q.fim); _q.fim = setTimeout(() => chegou(true), 400); e.source.postMessage({ jarvis: 'rola', antes: C.partes, ...C.rola }, e.origin);
});
const SO_ARQUIVO = /^Não abriu /;
function mede(erros, vazia) {
  const branca = !erros.length && vazia; C.aberta = !vazia; if (branca && C.branco) return; clearTimeout(C.branco); C.branco = 0; C.erro = erros.length ? erros[0].slice(0, 300) : null; pintaErro();
  if (branca) C.branco = setTimeout(() => { C.erro = 'Ela abriu em branco.'; pintaErro(); }, 4000);  // ainda pode estar carregando: ela avisa de novo assim que aparecer alguma coisa
}
function pintaErro() {
  const b = $('#errol'); if (!b) return; const viva = saindoAqui(), some = !C.erro || viva && C.aberta; b.hidden = some; if (some) return; const falta = SO_ARQUIVO.test(C.erro), diz = !C.aberta ? (viva ? 'Ainda não abre, ele está trabalhando nisso' : 'Esta página não abre certo') : falta ? 'A página abriu, mas faltou um arquivo dela' : 'A página abriu, mas deu um erro nela';
  b.replaceChildren(h('div', null, h('b', null, diz), h('small', null, C.erro)), viva || S.ocupado ? '' : h('button.cinza', { type: 'button', onclick: () => { const t = $('#msg'); if (!t || t.value.trim()) { avisa('Tem uma mensagem escrita. Manda ou apaga ela primeiro.'); return; } t.value = C.aberta ? 'A página ' + C.nome + ' abre, mas tem um erro: ' + C.erro + ' Acha e conserta.' : 'A página ' + C.nome + ' não abre certo. Acha o erro e conserta.'; envia(); } }, 'Pedir pra consertar'));
}
// ---------- a página se montando: a versão nova carrega escondida e só troca de lugar com a outra quando abriu, então nada pisca ----------
let _q = null;  // a que está carregando escondida
const quadro = () => $('#corpol iframe:not(.chega)');
function novoQuadro(url, viva) { return h('iframe', { src: url, 'data-url': url, ...(viva ? { 'data-viva': '' } : {}), title: 'Prévia de ' + C.nome, sandbox: viva ? 'allow-scripts allow-same-origin' : 'allow-scripts allow-same-origin allow-forms allow-modals allow-downloads', referrerpolicy: 'no-referrer' }); }
function larga() { if (_q) { clearTimeout(_q.fim); _q.f.remove(); _q = null; } }
function traz(url, viva) {
  larga(); const c = $('#corpol'); let t = $('.tela', c); if (!t || !t.classList.contains(C.tam)) { t = h('.tela.' + C.tam); c.replaceChildren(t); } const f = novoQuadro(url, viva); f.classList.add('chega'); _q = { f, viva, t0: Date.now(), fim: setTimeout(() => chegou(!viva), viva ? 7000 : 5000) }; t.append(f);
}
function chegou(vale) {
  const q = _q; if (!q) return; _q = null; clearTimeout(q.fim); if (vale) { quadro()?.remove(); q.f.classList.remove('chega'); if (q.viva) { C.calma = Math.max(700, (Date.now() - q.t0) * 1.2); clearTimeout(C.branco); C.branco = 0; C.erro = null; C.aberta = true; pintaErro(); } } else q.f.remove(); pintaSelo();
  if (q.viva) { C.livre = Date.now() + Math.max(300, (Date.now() - q.t0) * 0.8); if (C.falta) montaVivo(); }  // PC lento: menos versões, e nunca duas ao mesmo tempo
}
const vivaDaqui = () => !!C.viva && C.viva.id === S.id && saindoAqui();
/** Em branco: espera mais um pouco. Se já tem pedaço novo pra mostrar espera menos, e cada vez mais se o PC estiver lento. */
function cansa() { const q = _q; if (!q || !q.branca || q.boa) return; clearTimeout(q.fim); q.fim = setTimeout(() => { C.calma = Math.min(5000, C.calma * 1.7); chegou(false); }, Math.max(0, q.branca + (C.falta ? C.calma : 5000) - Date.now())); }
function montaVivo() {
  if (!C.lado || C.aba !== 'previa' || !$('#corpol') || !vivaDaqui()) return; C.falta = true; if (_q) { cansa(); return; } clearTimeout(C.esp); const t = C.livre - Date.now(); if (t > 0) { C.esp = setTimeout(montaVivo, t); return; } C.falta = false; traz(C.viva.url, true);
}
function pintaSelo() { const s = $('#montando'); if (s) s.hidden = !vivaDaqui(); }
/** O código saindo, numa faixa embaixo da página: dá pra ver os dois juntos. */
function poeTira() { pintaSelo(); const v = C.vivo; if (!v || v.e.hidden || !C.lado || C.aba !== 'previa' || !saindoAqui()) return; if (v.e.parentNode !== cl) cl.append(v.e); v.segue(); }
function mostraPrevia(nome) { if (C.lado !== S.id || C.aba !== 'previa' || cl.hidden) { abreLado('previa', nome); return; } if (C.nome !== nome) { C.nome = nome; poeEndereco(); } poeTira(); }
function poeEndereco() { const e = $('#endereco'); if (e) { e.textContent = C.nome || 'Nenhuma página aberta'; e.title = C.nome; } }
/** Acabou de responder: sai a versão ao vivo e entra a página de verdade, como ficou na pasta. */
function acabouCode() { const era = C.viva; C.viva = null; C.falta = false; C.partes = []; C.rola = { y: 0, segue: true }; clearTimeout(C.esp); if (_q && _q.viva) larga(); if (C.lado && (C.aba === 'mudancas' || C.aba === 'previa' && era)) atualizaLado(); pintaSelo(); pintaErro(); }
async function carregaPrevia(forca) {
  if (!forca && vivaDaqui() && quadro()) { montaVivo(); return; }
  const r = await manda('code/previa', { id: S.id, nome: C.nome }), c = $('#corpol'); if (!c || C.aba !== 'previa') return; C.url = r.url; C.nome = r.nome; poeEndereco();
  if (!r.url) { if (vivaDaqui() && quadro()) return; larga(); c.replaceChildren(h('.nadal', null, h('b', null, r.vem ? 'Ele está escrevendo esta página' : 'Ainda não tem página pra mostrar'), h('p', null, r.vem ? 'Ela aparece aqui assim que tiver alguma coisa pra ver, e vai se montando.' : 'Quando ele criar um .html ou ligar um servidor, a página aparece aqui. Pede "mostra a página" se ela já existe.'))); if (vivaDaqui()) montaVivo(); return; }
  clearTimeout(C.branco); C.branco = 0; C.erro = null; pintaErro(); const v = quadro(), cabe = v && v.parentNode.classList.contains(C.tam);
  if (cabe && /^http:\/\/[0-9a-f]{32}\.localhost:/.test(r.url)) { traz(r.url, false); return; }
  if (cabe && v.dataset.url === r.url) { v.src = r.url; return; }
  larga(); c.replaceChildren(h('.tela.' + C.tam, null, novoQuadro(r.url, false))); if (vivaDaqui()) montaVivo();
}
function linhasDiff(ls) { return h('pre.diff', null, ls.filter((l, i) => i || !l.startsWith('@@')).map((l) => h('span.' + (l[0] === '+' ? 'mais' : l[0] === '-' ? 'menos' : l.startsWith('@@') ? 'pula' : 'igual'), null, l.startsWith('@@') ? '···' : l || ' '))); }
async function carregaMudancas() {
  const r = await pede('code/mudancas', { id: S.id }), c = $('#corpol'); if (!c || C.aba !== 'mudancas') return; C.mud = r.mudancas; if (C.info) C.info.git = r.git; const ms = r.mudancas, soma = (k) => ms.reduce((s, m) => s + m[k], 0);
  const viva = saindoAqui() && C.vivo && !C.vivo.e.hidden;
  c.replaceChildren(...(viva ? [C.vivo.e] : []), ...(r.rodando.length ? [h('.rodando', null, r.rodando.map((x) => h('div', null, h('i.vivo'), h('span', null, h('b', null, x.comando), h('small', null, x.url || 'rodando')), h('button.cinza', { type: 'button', onclick: tenta(async () => { await manda('code/para', { id: S.id, tarefa: x.id }); atualizaLado(); }) }, 'Parar'))))] : []),
    ms.length ? h('.totalm', null, h('span', null, quantos(ms.length, 'arquivo mudado', 'arquivos mudados') + ' nesta sessão'), pontoMais({ mais: soma('mais'), menos: soma('menos') }), h('button.cinza', { type: 'button', onclick: () => desfazCode(null) }, 'Desfazer tudo')) : viva ? '' : h('.nadal', null, h('b', null, 'Nada mudou ainda'), h('p', null, 'Cada arquivo que ele mudar aparece aqui, linha por linha, com botão de desfazer.')),
    ...ms.map((m) => h('details.arqd', { open: !viva && ms.length < 4 || m.arq === C.alvo, 'data-arq': m.arq }, h('summary', null, h('span', null, m.arq), m.como !== 'mudou' ? h('small' + (m.como === 'apagado' ? '.sai' : ''), null, m.como) : null, pontoMais(m)), h('.acoes', null, m.como !== 'apagado' ? h('button', { type: 'button', onclick: () => abreLado('arquivos', m.arq) }, 'Ver inteiro') : null, h('button', { type: 'button', onclick: () => desfazCode(null, m.arq) }, 'Desfazer este')), linhasDiff(m.linhas), m.cortou ? h('small.resto', null, 'e mais ' + m.cortou + ' linhas') : null)));
  if (viva) C.vivo.segue();
  if (C.alvo) { c.querySelector('[data-arq="' + CSS.escape(C.alvo) + '"]')?.scrollIntoView({ block: 'start' }); C.alvo = null; }
}
// ---------- a árvore de pastas ----------
/** Arquivo que ele planejou (ou está escrevendo agora) e ainda não existe: aparece na pasta onde vai nascer. -> { caminho: 'espera' | 'fazendo' } */
function vaoNascer() {
  const s = {}, m = saindoAqui() && S.vivo; if (!m) return s; for (const t of (m.extra.trabalho || {}).tarefas || []) if (t.id === 'fazer') for (const i of t.i || []) if (i.e !== 'feito' && /\.\w{1,8}$/.test(i.x)) s[i.x.replace(/\\/g, '/')] = i.e;
  if (C.vivo && C.vivo.on && C.vivo.arq) s[C.vivo.arq.replace(/\\/g, '/')] = 'fazendo'; return s;
}
function montaArvore(arqs, pastas) {
  const no = (p) => ({ p, d: new Map(), f: [] }), raiz = no(''), desce = (cam) => { let n = raiz; if (cam) for (const k of cam.split('/')) { if (!n.d.has(k)) n.d.set(k, no((n.p ? n.p + '/' : '') + k)); n = n.d.get(k); } return n; };
  pastas.forEach(desce); for (const a of arqs) { const k = a.lastIndexOf('/'); desce(k > 0 ? a.slice(0, k) : '').f.push(a); } return raiz;
}
const porNome = (a, b) => a.localeCompare(b, 'pt', { sensitivity: 'base', numeric: true }), nomeDe = (x) => x.slice(x.lastIndexOf('/') + 1);
function pintaArvore() {
  const a = C.arv; if (!a || C.aba !== 'arquivos' || C.vendo || !a.e.isConnected) return; const q = a.q, nasce = vaoNascer(), tem = new Set(a.arquivos), novos = Object.keys(nasce).filter((x) => !tem.has(x));
  const ve = [...a.arquivos, ...novos].filter((x) => x.toLowerCase().includes(q)), raiz = montaArvore(ve, q ? [] : a.pastas), muda = a.mudou || {}, foco = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.no : null, tudo = a.arquivos.length <= 80;
  const toca = (n) => n.f.some((x) => muda[x] || nasce[x]) || [...n.d.values()].some(toca), quantosTem = (n) => n.f.length + [...n.d.values()].reduce((s, y) => s + quantosTem(y), 0), aberta = (n, niv) => q ? true : C.abre[n.p] ?? (tudo || niv < 2 || toca(n));
  const linha = (cls, niv, no, kids, extra) => { const e = h('button.no' + cls, { type: 'button', role: 'treeitem', 'aria-level': String(niv + 1), 'data-no': no, title: no, ...extra }, ...kids); e.style.setProperty('--n', niv); return e; }, marca = (t, c) => h('small.' + c, null, t);
  const arq = (x, niv) => { const m = muda[x], v = nasce[x], fant = !tem.has(x), surgiu = a.vistos && !a.vistos.has(x) && !fant;
    return linha((fant ? '.fant' : '') + (v === 'fazendo' ? '.agora' : '') + (surgiu ? '.nasceu' : ''), niv, x, [h('span.seta0'), ic('arquivo', 17), h('span', null, nomeDe(x)), v === 'fazendo' ? marca('escrevendo', 'agora') : fant ? marca('vai criar', 'vai') : m ? marca(m.como === 'novo' ? 'novo' : 'mudou', m.como === 'novo' ? 'novo' : 'mudo') : null, m && !fant ? pontoMais(m) : null], fant ? { disabled: true } : { onclick: () => { C.vendo = { nome: x }; atualizaLado(); } }); };
  const pasta = (nome, n, niv) => { const on = aberta(n, niv), surgiu = a.pvistas && !a.pvistas.has(n.p) && a.pastas.includes(n.p), t = quantosTem(n);
    return [linha('.dir' + (surgiu ? '.nasceu' : '') + (a.pastas.includes(n.p) || q ? '' : '.fant'), niv, n.p + '/', [ic('desce', 15), ic('pasta', 18), h('span', null, nome), h('em', null, t ? String(t) : 'vazia')], { 'aria-expanded': String(on), onclick: () => { C.abre[n.p] = !on; pintaArvore(); } }), ...(on ? filhos(n, niv + 1) : [])]; };
  const filhos = (n, niv) => [...[...n.d.entries()].sort((x, y) => porNome(x[0], y[0])).flatMap(([k, y]) => pasta(k, y, niv)), ...(q ? [] : a.fechadas.filter((x) => (x.lastIndexOf('/') > 0 ? x.slice(0, x.lastIndexOf('/')) : '') === n.p).map((x) => linha('.dir.gerada', niv, x + '/', [h('span.seta0'), ic('pasta', 18), h('span', null, nomeDe(x)), h('em', null, 'gerada, não mostro')], { disabled: true }))), ...n.f.sort((x, y) => porNome(nomeDe(x), nomeDe(y))).map((x) => arq(x, niv))];
  const ls = filhos(raiz, 0), np = a.pastas.length;
  a.t.replaceChildren(ic('pasta', 18), h('b', null, a.nome), h('span', null, quantos(a.arquivos.length, 'arquivo', 'arquivos') + (np ? ' em ' + quantos(np, 'pasta', 'pastas') : '') + (novos.length ? ', mais ' + novos.length + ' pra criar' : '')));
  a.e.replaceChildren(...(ls.length ? ls : [h('p.grupo', null, a.arquivos.length ? 'Nenhum arquivo com esse nome.' : 'A pasta está vazia.')])); a.vistos = tem; a.pvistas = new Set(a.pastas);
  if (foco != null) a.e.querySelector('[data-no="' + CSS.escape(foco) + '"]')?.focus({ preventScroll: true });
}
/** Setas andam na árvore, como no Explorador: pra baixo e pra cima trocam de linha, direita abre, esquerda fecha ou sobe pra pasta. */
function teclaArvore(e) {
  const b = e.target.closest('.no'); if (!b) return; const ls = [...e.currentTarget.querySelectorAll('.no:not(:disabled)')], i = ls.indexOf(b), ab = b.getAttribute('aria-expanded'), vai = (x) => { if (x) { e.preventDefault(); x.focus(); } };
  if (e.key === 'ArrowDown') vai(ls[i + 1]); else if (e.key === 'ArrowUp') vai(ls[i - 1]); else if (e.key === 'Home') vai(ls[0]); else if (e.key === 'End') vai(ls[ls.length - 1]);
  else if (e.key === 'ArrowRight') { if (ab === 'false') { e.preventDefault(); b.click(); } else if (ab === 'true') vai(ls[i + 1]); }
  else if (e.key === 'ArrowLeft') { if (ab === 'true') { e.preventDefault(); b.click(); } else { const n = +b.getAttribute('aria-level'); vai(ls.slice(0, i).reverse().find((x) => +x.getAttribute('aria-level') < n)); } }
}
async function carregaArquivos() {
  const c = $('#corpol'); if (C.vendo) {
    const a = await pede('code/arquivo', { id: S.id, nome: C.vendo.nome }).catch((e) => ({ erro: e.message, nome: C.vendo.nome })); if (C.aba !== 'arquivos') return;
    c.replaceChildren(...[h('.cabarq', null, h('button.cinza', { type: 'button', onclick: () => { C.vendo = null; atualizaLado(); } }, 'Voltar'), h('b', { title: a.nome }, a.nome), /\.html?$/i.test(a.nome) ? h('button.cinza', { type: 'button', onclick: () => { C.vendo = null; abreLado('previa', a.nome); } }, 'Ver página') : null, a.texto != null ? h('button.cinza', { type: 'button', onclick: () => copia(a.texto) }, 'Copiar') : null),
      a.erro ? h('.nadal', null, h('p', null, a.erro)) : h('.arqv', null, h('pre.nums', { 'aria-hidden': 'true' }, a.texto.split('\n').map((_, i) => i + 1).join('\n')), h('pre', { tabindex: '0' }, a.texto)), a.cortou ? h('small.resto', null, 'Arquivo grande: mostrei só o começo.') : null].filter(Boolean)); return;
  }
  const r = await pede('code/arquivos', { id: S.id }); if (C.aba !== 'arquivos' || C.vendo) return; const era = C.arv, viva = era && era.id === S.id && era.e.isConnected; C.arqs = r.arquivos;
  if (viva) { Object.assign(era, r); pintaArvore(); return; }  // já está na tela: só atualiza, sem perder a busca, o que está aberto nem o lugar da rolagem
  C.arv = { ...r, id: S.id, q: '', e: h('.arv', { role: 'tree', 'aria-label': 'Pastas e arquivos', onkeydown: teclaArvore }), t: h('.raizarv') };
  c.replaceChildren(...[h('.buscal', null, h('input.campo', { placeholder: 'Achar arquivo ou pasta', 'aria-label': 'Achar arquivo ou pasta', oninput: (e) => { C.arv.q = e.target.value.trim().toLowerCase().replace(/\\/g, '/'); pintaArvore(); } }), h('button.cinza', { type: 'button', onclick: tenta(() => manda('code/abre', { id: S.id })) }, 'Abrir a pasta')), C.arv.t, C.arv.e, r.cortou ? h('small.resto', null, 'Mostrei os primeiros 3000.') : null].filter(Boolean)); pintaArvore();
}
function puxa(e) {
  e.preventDefault(); const x0 = e.clientX, l0 = cl.getBoundingClientRect().width, p = e.currentTarget; p.setPointerCapture(e.pointerId); document.body.classList.add('puxando');
  const anda = (m) => { C.larg = Math.round(Math.min(innerWidth - 560, Math.max(320, l0 + x0 - m.clientX))); cl.style.width = C.larg + 'px'; }, solta = () => { p.removeEventListener('pointermove', anda); document.body.classList.remove('puxando'); };
  p.addEventListener('pointermove', anda); p.addEventListener('pointerup', solta, { once: true }); p.addEventListener('pointercancel', solta, { once: true });
}

// ---------- ligações com o chat ----------
/** Abriu uma conversa ligada numa pasta: carrega as escolhas dela e a branch. */
async function entraCode() {
  await codeDados(); const c = S.conv; C.pasta = c.pasta; try { C.cfg = { ...C.d.padrao, ...JSON.parse(c.code || '{}') }; } catch { C.cfg = { ...C.d.padrao }; }
  C.info = await pede('code/pasta', { pasta: c.pasta }).catch(() => ({ pasta: c.pasta, nome: nomeDaPasta(c.pasta), onde: '', existe: false, git: { git: false } })); if (C.lado && C.lado !== S.id) limpaLado();
}
/** Um aviso ao vivo do Code: página pronta pra mostrar, ou arquivo mudado. */
let _mu = 0; function avisoCode(d) {
  if (d.k === 'escreve') { C.vivo ||= aoVivo(true); if (d.v) C.vivo.comeca(d.v); else if (!d.xs) C.vivo.para(); if (d.xs && d.xs.length) C.vivo.poe(d.xs); }
  if (!emCode() || !saindoAqui()) return;
  if (C.aba === 'arquivos' && C.lado && (d.k === 'tarefas' || d.k === 'escreve' && (d.v || !d.xs))) pintaArvore();
  if (d.k === 'monta') { C.viva = { id: S.id, url: d.url, nome: d.nome }; if (C.lado && C.aba === 'previa' && C.nome === d.nome) montaVivo(); return; }
  if (d.k === 'escreve') {
    if (d.v && C.segue && innerWidth > 1180) { if (d.v.pag) mostraPrevia(d.v.pag); else if (C.lado && C.aba === 'previa' && quadro()) poeTira(); else if (C.aba !== 'mudancas' || !C.lado) abreLado('mudancas'); else if (!C.vivo.e.isConnected) atualizaLado(); }
    if (d.v) poeTira(); return;
  }
  if (d.t === 'previa') { C.nome = d.nome; if (!d.cedo && (C.segue || C.aba === 'previa') && (innerWidth > 1180 || C.lado)) { C.vendo = null; const ja = C.lado === S.id && C.aba === 'previa'; mostraPrevia(d.nome); if (ja) atualizaLado(); } } else if (d.t === 'mudou' && C.lado) { clearTimeout(_mu); _mu = setTimeout(atualizaLado, 500); }
}
function topoCode(c) {
  const g = C.info && C.info.git; return h('header.topo', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver sessões', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('div', null, h('b', null, c.nome), h('span', { title: c.pasta }, nomeDaPasta(c.pasta) + (g && g.git ? '  ·  ' + g.atual : ''))),
    S.id ? h('button.cinza', { type: 'button', onclick: () => opcoes({ ...c, id: S.id }) }, 'Organizar') : null, S.id ? h('button.cinza.cl', { type: 'button', 'aria-pressed': String(!!C.lado), onclick: () => { if (C.lado) limpaLado(); else abreLado(C.nome ? 'previa' : 'mudancas'); $('.topo')?.replaceWith(topo()); } }, ic('lado', 17), 'Painel') : null);
}
