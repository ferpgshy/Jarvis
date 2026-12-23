"use strict";
// Skills e agentes: escolher, criar, importar, e mostrar o que o agente está fazendo. Usa as peças do chat.js.
const dlgLargo = (...f) => { dlg.classList.add('largo'); janelinha(...f); }; dlg.addEventListener('close', () => dlg.classList.remove('largo'));
const agenteDe = (id) => S.d.agentes.find((a) => a.id === id);
const METODOS = [['agir', 'Faz e vai vendo', 'é o mais rápido, bom pra tarefa simples', 'pode esquecer uma parte de pedido grande'], ['planejar', 'Planeja antes', 'não esquece parte de pedido grande', 'demora mais, porque faz cada parte separada'], ['revisar', 'Faz e revisa', 'confere o próprio trabalho e corrige', 'leva quase o dobro do tempo']];

// ---------- dentro da conversa ----------
function abrePainel(qual) {
  const d = $('#modos'), ja = !d.hidden && d.dataset.qual === qual; d.dataset.qual = qual; d.hidden = ja;
  for (const x of ['modo', 'agente']) $('#' + x)?.setAttribute('aria-expanded', String(!ja && x === qual)); return !ja;
}
function pintaAgente() { const b = $('#agente'); if (!b) return; const a = agenteDe(S.agente); b.replaceChildren(a ? h('i.bola', { fundo: a.cor }) : '', a ? a.nome : 'Sem agente'); b.setAttribute('aria-pressed', 'false'); }
function usaAgente(id) { S.agente = id; pintaAgente(); const d = $('#modos'); if (d) { d.hidden = true; $('#agente').setAttribute('aria-expanded', 'false'); $('#msg').focus(); } }
function abreAgentes() {
  if (!abrePainel('agente')) return; const op = (a) => h('button', { type: 'button', 'aria-pressed': String(S.agente === (a ? a.id : null)), onclick: () => usaAgente(a ? a.id : null) }, h('b', null, a ? h('i.bola', { fundo: a.cor }) : '', a ? a.nome : 'Sem agente'), a ? a.descricao : 'Conversa normal: pesquisa, mostra a fonte e responde. É o mais rápido.');
  $('#modos').replaceChildren(op(null), ...S.d.agentes.map(op), h('button', { type: 'button', onclick: () => abre('ferramentas') }, h('b', null, 'Criar o meu'), 'Você diz como ele trabalha e o que ele pode usar.'));
}
function sugereSkill(t) {
  const m = /^\/([\w-]*)$/.exec(t.value), d = $('#modos'); if (!d) return; if (!m) { if (d.dataset.qual === 'skill') d.hidden = true; return; }
  const l = S.d.skills.filter((s) => s.id.includes(m[1].toLowerCase())).slice(0, 9); d.dataset.qual = 'skill'; d.hidden = !l.length;
  d.replaceChildren(...l.map((s) => h('button', { type: 'button', onclick: () => { t.value = '/' + s.id + ' '; d.hidden = true; t.focus(); } }, h('b', null, s.nome), s.descricao.split(/Use quando/)[0])));
}
function teclaSkill(e) {
  const d = $('#modos'); if (!d || d.hidden) return false; if (e.key === 'Escape') { d.hidden = true; e.stopPropagation(); return true; }
  if (d.dataset.qual === 'skill' && (e.key === 'Tab' || (e.key === 'Enter' && !e.shiftKey))) { e.preventDefault(); d.querySelector('button')?.click(); return true; } return false;
}
function quemFez(x) { return h('.selo', null, x.agente ? h('span', null, h('i.bola', { fundo: x.agente.cor }), x.agente.nome + ' · ' + x.agente.metodo.toLowerCase() + (x.demorou ? ' · ' + x.demorou + ' s' : '')) : null, x.skill ? h('span', null, 'Skill: ' + x.skill.nome) : null); }
function listaPassos(ps, pronto) {
  const li = ps.filter(Boolean).map((p) => h('li.' + p.e, null, h('i', null, p.e === 'feito' ? ic('feito', 15) : p.e === 'fazendo' ? '' : ic('fechar', 13)), h('div', null, p.x, p.d ? h('small', null, p.d) : null)));
  if (!pronto) return h('ol.passos', null, li); const n = li.length; return h('details.passos', null, h('summary', null, n === 1 ? 'Ver o passo que ele fez' : 'Ver os ' + n + ' passos que ele fez'), h('ol', null, li));
}
function perguntaPasso(d) {
  const diz = (r) => tenta(async () => { await manda('decide', { id: d.id, r }); });
  return h('.cartao.permissao', { role: 'alertdialog', 'aria-label': 'Ele quer permissão' }, h('div', null, h('b', null, d.titulo), d.detalhe ? h('small.detalhe', null, d.detalhe) : null), h('button.forte', { type: 'button', onclick: diz('sim') }, 'Permitir'), d.libera ? h('button.cinza', { type: 'button', title: 'Não pergunta de novo sobre isto até esta tarefa acabar', onclick: diz('tarefa') }, 'Permitir nesta tarefa') : null, h('button.cinza', { type: 'button', onclick: diz('nao') }, 'Não'));
}

// ---------- a página ----------
let F = null;
async function telaFerramentas() {
  F = await pede('ferramentas'); if (S.v !== 'ferramentas') return; const rola = $('.pagina', meio)?.scrollTop || 0, grupo = (g) => (F.grupos.find((x) => x.id === g) || {}).nome || g.replace(/^mcp:/, '');
  const ent = h('input', { type: 'file', accept: '.md,.zip', hidden: true, onchange: tenta(async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; const r = await manda('skill/importa?' + new URLSearchParams({ nome: f.name }), null, f); await atualiza(); await telaFerramentas(); editaSkill(F.skills.find((s) => s.id === r.id), true); }) });
  meio.replaceChildren(h('.pagina.entra', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('h1', null, 'Skills e agentes')),
    h('.sec', null, h('div', null, h('h2', null, 'Agentes'), h('p.sub', null, 'Fazem uma tarefa em etapas, usando ferramentas. Você vê cada passo, e antes de mexer em qualquer coisa eles pedem.')), h('button.claro', { type: 'button', onclick: () => editaAgente(null) }, ic('mais', 18), 'Criar agente')),
    h('.pecas', null, F.agentes.map((a) => { const falta = a.ferramentas.map((g) => F.grupos.find((x) => x.id === g)).find((g) => g && g.falta); return h('.peca', null, h('b', null, h('i.bola', { fundo: a.cor }), a.nome), h('p', null, a.descricao), h('small', null, F.metodos[a.metodo] + '. Usa: ' + a.ferramentas.map(grupo).map((x) => x[0].toLowerCase() + x.slice(1)).join(', ') + '.'), falta ? h('small.falta', null, falta.falta) : null, h('.fim', null, h('button.forte', { type: 'button', onclick: () => { nova(); usaAgente(a.id); } }, 'Usar'), h('button.cinza', { type: 'button', onclick: () => editaAgente(a) }, a.chave ? 'Copiar e mudar' : 'Editar'))); })),
    h('.sec', null, h('div', null, h('h2', null, 'Skills'), h('p.sub', null, 'Um jeito pronto de fazer uma coisa. Entra sozinha quando tem a ver, ou você chama com / no começo da mensagem.')), ent, h('button.cinza', { type: 'button', onclick: () => ent.click() }, 'Importar SKILL.md ou .zip'), h('button.claro', { type: 'button', onclick: () => editaSkill(null) }, ic('mais', 18), 'Criar skill')),
    h('.pecas', null, F.skills.map((s) => h('button.peca' + (s.ligada ? '' : '.off'), { type: 'button', onclick: () => editaSkill(s) }, h('b', null, s.nome), h('p', null, s.descricao), h('small', null, !s.ligada ? 'Desligada' : (s.sozinha ? 'Entra sozinha ou com /' : 'Só com /') + s.id)))),
    secaoBuscadores(), secaoChrome(), secaoMcp())); $('.pagina', meio).scrollTop = rola;
}
const rotulo = (t, e) => h('label.rot', null, t, e);
function areaDe(v, ph, linhas, max) { const t = h('textarea.campo', { rows: String(linhas), maxlength: String(max), placeholder: ph }); t.value = v || ''; return t; }
function campoDe(v, ph, max) { const t = h('input.campo', { maxlength: String(max), placeholder: ph }); t.value = v || ''; return t; }
function editaAgente(a) {
  const copia = a && a.chave, nome = campoDe(a ? (copia ? 'Meu ' + a.nome.toLowerCase() : a.nome) : '', 'Ex.: Revisor de texto', 60), desc = campoDe(a && a.descricao, 'Pra que ele serve, em uma frase', 240), ins = areaDe(a && a.instrucoes, 'Ex.: leia o texto inteiro, aponte erro de português e sugira uma versão mais curta.', 6, 4000);
  let metodo = a ? a.metodo : 'agir', cor = a ? a.cor : F.cores[F.agentes.length % F.cores.length]; const fs = new Set(a ? a.ferramentas : ['pesquisa', 'conta', 'arquivos']), cs = h('.cores'), ms = h('.modos'), gs = h('.grupos');
  const pinta = () => { cs.replaceChildren(...F.cores.map((c, i) => h('button', { type: 'button', fundo: c, 'aria-label': 'Cor ' + (i + 1), 'aria-pressed': String(c === cor), onclick: () => { cor = c; pinta(); } }))); ms.replaceChildren(...METODOS.map(([k, n, g, p]) => h('button', { type: 'button', 'aria-pressed': String(k === metodo), onclick: () => { metodo = k; pinta(); } }, h('b', null, n), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p)))); gs.replaceChildren(...F.grupos.map((g) => h('button.cinza', { type: 'button', 'aria-pressed': String(fs.has(g.id)), onclick: () => { fs.has(g.id) ? fs.delete(g.id) : fs.add(g.id); pinta(); } }, g.nome))); }; pinta();
  dlgLargo(h('h2', null, a ? (copia ? 'Copiar e mudar' : 'Editar agente') : 'Agente novo'), rotulo('Nome', nome), rotulo('Pra que serve', desc), rotulo('Como ele deve trabalhar', ins), h('.rot', null, 'O jeito'), ms, h('.rot', null, 'O que ele pode usar'), gs, h('.rot', null, 'Cor'), cs,
    h('.fim', null, a && !a.chave ? h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('agente/apaga', { id: a.id }); fecha(); await atualiza(); telaFerramentas(); }) }, 'Apagar') : null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { await manda('agente/grava', { id: a && !a.chave ? a.id : null, nome: nome.value, descricao: desc.value, instrucoes: ins.value, metodo, cor, ferramentas: [...fs] }); fecha(); await atualiza(); telaFerramentas(); }) }, 'Salvar'))); nome.focus();
}
function editaSkill(s, nova_) {
  const trava = s && s.fabrica, nome = campoDe(s && s.nome, 'Ex.: Relatório do estágio', 60), desc = areaDe(s && s.descricao, 'Ex.: Use quando eu disser "faz o relatório" ou "relatório da semana".', 3, 600), txt = areaDe(s && s.texto, 'Escreve como você explicaria pra uma pessoa: o que entregar, em que ordem, o que nunca fazer.', 11, 60000); if (trava) for (const x of [nome, desc, txt]) x.readOnly = true;
  const sw = (k, n, g, p) => { const b = h('button.chave', { type: 'button', role: 'switch', 'aria-checked': String(s[k]), onclick: tenta(async () => { s[k] = !s[k]; b.setAttribute('aria-checked', String(s[k])); await manda('skill/muda', { id: s.id, [k]: s[k] }); atualiza(); telaFerramentas(); }) }, h('span', null, h('strong', null, n), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p)), h('span.pino')); return b; };
  dlgLargo(h('h2', null, nova_ ? 'Skill importada. Confere antes de usar' : s ? s.nome : 'Skill nova'), trava ? h('p', null, 'Essa vem com o Jarvis. Pra mudar, faz uma cópia.') : null, nova_ ? h('p.falta', null, 'Ela chegou desligada. Uma skill manda no jeito que eu respondo, então lê o que está escrito e liga aqui embaixo se estiver certo.') : null, rotulo('Nome', nome), rotulo('Quando usar (frases entre aspas são o gatilho)', desc), rotulo('O que fazer', txt),
    s && s.arquivos.length ? h('p', null, 'Veio junto: ' + s.arquivos.join(', ') + '.') : null, ...((s && s.junto) || []).map((j) => h('details.junto', null, h('summary', null, 'Ler ' + j.nome + ' (ele também entra na instrução)'), h('pre.comando', null, j.texto))), s && s.programas.length ? h('p.falta', null, 'Tem programa dentro (' + s.programas.join(', ') + '). Eu nunca rodo programa que vem em skill, então a parte que depende dele não funciona aqui.') : null,
    s && s.id ? h('.chaves', null, sw('ligada', 'Usar esta skill', 'ele faz do jeito descrito aqui', 'o jeito padrão dele nesse tipo de pedido'), sw('sozinha', 'Entrar sozinha', 'você não precisa lembrar de chamar com /', 'pode entrar num pedido parecido em que você queria o jeito normal')) : null,
    h('.fim', null, s && s.id && !trava ? h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('skill/apaga', { id: s.id }); fecha(); await atualiza(); telaFerramentas(); }) }, 'Apagar') : null, h('button.cinza', { type: 'button', onclick: fecha }, 'Fechar'),
      trava ? h('button.forte', { type: 'button', onclick: () => { fecha(); editaSkill({ ...s, id: null, nome: 'Meu ' + s.nome.toLowerCase(), fabrica: false, arquivos: [], programas: [] }); } }, 'Fazer uma cópia') : h('button.forte', { type: 'button', onclick: tenta(async () => { await manda('skill/grava', { id: s && s.id, nome: nome.value, descricao: desc.value, texto: txt.value }); fecha(); await atualiza(); telaFerramentas(); }) }, 'Salvar')));
  if (!trava) nome.focus();
}

// ---------- servidores MCP ----------
const chaveDe = (on, n, g, p, f) => { const b = h('button.chave', { type: 'button', role: 'switch', 'aria-checked': String(on), onclick: tenta(async () => { on = !on; b.setAttribute('aria-checked', String(on)); try { await f(on); } catch (e) { on = !on; b.setAttribute('aria-checked', String(on)); throw e; } }) }, h('span', null, h('strong', null, n), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p)), h('span.pino')); return b; };
function secaoMcp() {
  return [h('.sec', null, h('div', null, h('h2', null, 'Servidores MCP'), h('p.sub', null, 'O padrão aberto que liga IA a programas e serviços: GitHub, Notion, banco de dados, pasta do PC. Funciona com os mesmos servidores do Claude e do Cursor.')), h('button.cinza', { type: 'button', onclick: colaMcp }, 'Colar a configuração'), h('button.claro', { type: 'button', onclick: () => editaMcp(null) }, ic('mais', 18), 'Adicionar servidor')),
    h('.pecas', null, F.mcp.length ? F.mcp.map((s) => h('button.peca' + (s.ligado ? '' : '.off'), { type: 'button', onclick: () => abreMcp(s) }, h('b', null, s.nome), h('p', null, s.comando), s.erro ? h('small.falta', null, s.erro) : h('small', null, !s.ligado ? 'Desligado' : s.ferramentas.length + (s.ferramentas.length === 1 ? ' ferramenta' : ' ferramentas') + '. Pergunta antes de usar' + (s.ferramentas.some((f) => f.sempre) ? ', menos o que você liberou.' : '.')))) : h('.peca', null, h('b', null, 'Nenhum ainda'), h('p', null, 'No site do servidor que você quer, copia o bloco que começa com mcpServers e cola aqui.')))];
}
function colaMcp() {
  const t = areaDe('', '{\n  "mcpServers": {\n    "nome": { "command": "npx", "args": ["-y", "pacote"] }\n  }\n}', 11, 20000);
  dlgLargo(h('h2', null, 'Colar a configuração'), h('p', null, 'Nada roda ainda. Na próxima tela você vê o comando exato e decide.'), t, h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { const r = await manda('mcp/le', { texto: t.value }); confereMcp(r.servidores); }) }, 'Continuar'))); t.focus();
}
function editaMcp(s) {
  let web = s ? !!s.url : false; const nome = campoDe(s && s.nome, 'Ex.: Notas', 40), cmd = campoDe(s && s.command, 'Ex.: npx', 400), args = areaDe(s && s.args.join('\n'), 'Um por linha. Ex.:\n-y\nnome-do-pacote', 4, 8000), url = campoDe(s && s.url, 'https://', 1000), seg = areaDe(((s && (s.url ? s.headers : s.env)) || []).map((k) => k + '=').join('\n'), '', 3, 8000), corpo = h('div'), jeitos = h('.modos');
  const pinta = () => { seg.placeholder = web ? 'Authorization=Bearer sua-chave' : 'NOME_DA_CHAVE=valor'; jeitos.replaceChildren(...[[false, 'Programa neste PC', 'funciona com quase todo servidor e pode mexer em arquivo seu', 'roda um programa de terceiro na sua conta do Windows'], [true, 'Endereço na internet', 'não instala nada', 'o que você pedir pra ele vai pro servidor de alguém']].map(([w, n, g, p]) => h('button', { type: 'button', 'aria-pressed': String(w === web), onclick: () => { web = w; pinta(); } }, h('b', null, n), h('span.ganha', null, h('b', null, 'Ganha '), g), h('span.perde', null, h('b', null, 'Perde '), p)))); corpo.replaceChildren(...(web ? [rotulo('Endereço', url), rotulo('Cabeçalhos, um por linha (chave de acesso vai aqui)', seg)] : [rotulo('Comando', cmd), rotulo('Argumentos', args), rotulo('Variáveis, uma por linha (chave de acesso vai aqui)', seg)])); }; pinta();
  const junta = () => { const par = {}; for (const l of seg.value.split('\n')) { const i = l.indexOf('='); if (i > 0) par[l.slice(0, i).trim()] = l.slice(i + 1).trim(); } return web ? { url: url.value.trim(), headers: par } : { command: cmd.value.trim(), args: args.value.split('\n').map((x) => x.trim()).filter(Boolean), env: par }; };
  dlgLargo(h('h2', null, s ? 'Mudar servidor' : 'Servidor novo'), rotulo('Nome', nome), jeitos, corpo, h('p', null, 'Chave fica cifrada pelo Windows neste PC.' + (s ? ' Deixou em branco, continua a que já estava.' : '')), h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), h('button.forte', { type: 'button', onclick: tenta(async () => { const r = await manda('mcp/le', { nome: nome.value.trim(), servidor: junta() }); confereMcp(r.servidores, s && s.nome); }) }, 'Continuar'))); nome.focus();
}
function confereMcp(l, velho) {
  const [a, ...resto] = l, s = a.servidor, chaves = Object.entries(s.env || s.headers || {}), b = h('button.forte', { type: 'button', onclick: tenta(async () => { b.disabled = true; b.textContent = 'Ligando'; try { const r = await manda('mcp/poe', { nome: a.nome, servidor: s, visto: a.comando, velho }); if (resto.length) confereMcp(resto); else fecha(); avisa(r.erro ? 'Guardei, mas não ligou. ' + r.erro : a.nome + ' ligado, com ' + r.n + (r.n === 1 ? ' ferramenta.' : ' ferramentas.')); await telaFerramentas(); } finally { b.disabled = false; b.textContent = 'Confiar e ligar'; } }) }, 'Confiar e ligar');
  dlgLargo(h('h2', null, 'Confere antes de ligar “' + a.nome + '”'), h('p', null, s.url ? 'O que eu mandar pra esse servidor vai pra este endereço:' : 'Vou rodar este programa no seu PC, na sua conta do Windows:'), h('pre.comando', null, a.comando), chaves.length ? h('p', null, 'Vai junto, com estes valores:') : null, chaves.length ? h('pre.comando', null, chaves.map(([k, v]) => k + ' = ' + (v || '(o que já estava guardado)')).join('\n')) : null, h('p.falta', null, s.url ? 'Só liga se você conhece quem é dono desse endereço.' : 'Um programa desses pode ler e mexer nos seus arquivos. Só liga se você confia em quem fez.'), h('p', null, 'Depois de ligado, cada ferramenta dele ainda pede a sua permissão antes de rodar.'), h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Não ligar'), b)); if (!dlg.open) dlg.showModal();
}
function abreMcp(s) {
  const le = s.ferramentas.filter((f) => f.le), sempre = new Set(s.ferramentas.filter((f) => f.sempre).map((f) => f.nome));
  dlgLargo(h('h2', null, s.nome), h('pre.comando', null, s.comando), s.erro ? h('p.falta', null, s.erro) : null,
    h('.chaves', null, chaveDe(s.ligado, 'Usar este servidor', 'os agentes podem usar as ferramentas dele', 'enquanto usa, fica um programa a mais aberto ou os dados vão pro endereço dele', async (v) => { await manda('mcp/muda', { nome: s.nome, ligado: v }); if (v) { const r = await manda('mcp/liga', { nome: s.nome }); if (r.erro) avisa(r.erro); } telaFerramentas(); }),
      le.length ? chaveDe(le.every((f) => sempre.has(f.nome)), 'Não perguntar nas que só leem', 'anda mais rápido, sem parar pra pedir', 'quem diz que ela só lê é o próprio servidor', async (v) => { await manda('mcp/muda', { nome: s.nome, sempre: v ? le.map((f) => f.nome) : [] }); telaFerramentas(); }) : null),
    ...s.ferramentas.map((f) => h('.linha', null, h('div', null, h('b', null, f.nome), h('small', null, f.desc)), h('span.vale', null, f.le ? 'Só lê' : 'Mexe: sempre pergunta'))),
    h('.fim', null, h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('mcp/tira', { nome: s.nome }); fecha(); telaFerramentas(); }) }, 'Tirar'), h('button.cinza', { type: 'button', onclick: () => { fecha(); editaMcp(s); } }, 'Mudar'), h('button.cinza', { type: 'button', onclick: fecha }, 'Fechar')));
}

// ---------- buscadores ----------
const SITUACAO = { recusou: 'O site não aceita mais essa chave. Cola uma nova.', acabou: 'A cota grátis acabou. Ele volta sozinho quando renovar.', descansa: 'No limite por agora. Volta sozinho.' };
function cartaoNavegador() {
  const b = F.buscadores, c = F.chrome, on = b.navegador && c.configurado, liga = async (v) => { await manda('ajuste', { chave: 'busca_navegador', valor: v }); telaFerramentas(); };
  return h('.navega', null, h('div', null, h('b', null, 'O seu navegador'), h('p', null, 'Sem chave, ou com a cota dela no fim, ele pesquisa por aqui: abre uma janela só dele, minimizada, pesquisa, lê e fecha sozinho. Não mexe nas suas janelas nem nas suas guias, e você segue usando o navegador normal.'),
    h('small' + (b.cansou || (on && !c.ligado && !b.abre) ? '.falta' : ''), null, !c.configurado ? 'Falta ligar a extensão do Jarvis no Chrome, Edge ou Brave.' : !b.navegador ? 'Desligado.' : b.cansou ? 'O buscador pediu pra provar que não é robô. Volto a usar daqui a pouco.' : c.ligado ? h('span.ganha', null, 'Pronto pra usar.') : b.abre ? h('span.ganha', null, 'Pronto pra usar. O navegador está fechado, então ele abre, pesquisa e fecha sozinho.') : 'O navegador está fechado. Abre ele uma vez, que daí em diante eu abro sozinho.')),
    c.configurado ? h('.chaves', null, chaveDe(b.navegador, 'Pesquisar pelo meu navegador', 'não gasta cota de ninguém e usa o seu buscador padrão', 'as pesquisas entram no seu histórico, uma janela minimizada aparece na barra de tarefas por alguns segundos, e em pesquisa muito grande o buscador pode pedir pra provar que você não é robô', liga)) : h('button.claro', { type: 'button', onclick: ligaChrome }, 'Ligar o navegador'));
}
// sem chave e sem navegador: o aviso fica em cima de onde se escreve, com o jeito de resolver
function semBusca() {
  return [h('div', null, h('b', null, 'Falta escolher por onde eu pesquiso'), h('span', null, 'Agora estou nos buscadores sem conta, que chegam no limite rápido. Liga o seu navegador ou coloca uma chave grátis.')),
    h('button.claro', { type: 'button', onclick: ligaChrome }, 'Ligar o navegador'), h('button.cinza', { type: 'button', onclick: tenta(async () => { await abre('ferramentas'); $('#buscadores')?.scrollIntoView({ block: 'start' }); }) }, 'Colocar uma chave')];
}
function secaoBuscadores() {
  const b = F.buscadores;
  return [h('.sec', { id: 'buscadores' }, h('div', null, h('h2', null, 'Buscadores'), h('p.sub', null, 'A ordem é esta: primeiro a sua chave. Sem chave, ou se a cota acabou, vai direto pelo seu navegador. Sem nenhum dos dois, sobram os buscadores sem conta, que chegam no limite rápido.')), b.guardadas ? h('button.cinza', { type: 'button', onclick: tenta(async () => { await manda('buscador/esquece', {}); avisa('Pesquisas guardadas apagadas.'); telaFerramentas(); }) }, 'Apagar as pesquisas guardadas (' + b.guardadas + ')') : null),
    cartaoNavegador(), h('.pecas', null, b.lista.map((s) => h('button.peca', { type: 'button', onclick: () => abreBuscador(s) }, h('b', null, s.nome), h('p', null, s.cota[0].toUpperCase() + s.cota.slice(1) + '.'), s.situacao ? h('small.falta', null, SITUACAO[s.situacao]) : h('small', null, s.tem ? h('span.ganha', null, 'Ligado com a sua chave') : 'Sem chave. Clica pra colocar a sua.'))))];
}
function abreBuscador(s) {
  const k = h('input.campo', { type: 'password', autocomplete: 'off', spellcheck: 'false', maxlength: '300', placeholder: s.tem ? 'Cola uma chave nova pra trocar' : 'Cola a chave aqui' }), passo = (n, t, ...b) => h('.linha', null, h('b.vale', null, n), h('div', null, t), ...b);
  const b = h('button.forte', { type: 'button', onclick: tenta(async () => { b.disabled = true; b.textContent = 'Testando'; try { await manda('buscador/poe', { id: s.id, chave: k.value }); k.value = ''; fecha(); avisa(s.nome + ' ligado.'); await telaFerramentas(); } finally { b.disabled = false; b.textContent = 'Testar e ligar'; } }) }, 'Testar e ligar');
  dlgLargo(h('h2', null, s.nome), h('p', null, s.cota[0].toUpperCase() + s.cota.slice(1) + '. Quem define a cota é o site, e ela pode mudar.'),
    passo('1', 'Entra no site e cria a sua conta grátis.', h('button.cinza', { type: 'button', onclick: tenta(() => manda('link', { url: s.site })) }, 'Abrir o site')),
    passo('2', 'Procura por “API Keys” e copia a chave.'), passo('3', ['Cola aqui. O Jarvis faz uma busca de teste pra conferir.', k]),
    h('.chaves.solta', null, h('.chave', null, h('span', null, h('strong', null, 'O que muda ligando'), h('span.ganha', null, h('b', null, 'Ganha '), s.ganha), h('span.perde', null, h('b', null, 'Perde '), s.perde + '. O site sabe que a pesquisa veio da sua conta')))),
    h('p', null, 'A chave fica cifrada pelo Windows neste PC e só vai pro ' + s.nome + '. Com ela ligada, é por ela que ele pesquisa primeiro.'),
    h('.fim', null, s.tem ? h('button.perigo', { type: 'button', onclick: tenta(async () => { await manda('buscador/tira', { id: s.id }); fecha(); telaFerramentas(); }) }, 'Tirar a chave') : null, h('button.cinza', { type: 'button', onclick: fecha }, 'Cancelar'), b)); k.focus();
}

// ---------- Chrome ----------
function secaoChrome() {
  const c = F.chrome;
  return [h('.sec', null, h('div', null, h('h2', null, 'Chrome'), h('p.sub', null, 'O agente Navegador abre página, lê, clica e preenche no seu Chrome. Serve no Edge também.')), c.configurado ? h('button.cinza', { type: 'button', onclick: tenta(async () => { await manda('chrome/esquece', {}); avisa('Desligado. Se quiser, tira a extensão em chrome://extensions.'); telaFerramentas(); }) }, 'Desligar o Chrome') : null, h('button.' + (c.ligado ? 'cinza' : 'claro'), { type: 'button', onclick: ligaChrome }, c.ligado ? 'Ver o passo a passo' : 'Ligar o Chrome')),
    h('.pecas', null, h('.peca', null, h('b', null, c.ligado ? 'Ligado' : c.configurado ? 'Esperando o Chrome' : 'Desligado'), h('p', null, c.ligado ? 'Escolhe o agente Navegador numa conversa e pede.' : c.configurado ? 'Abre o Chrome. Se ele já está aberto, clica no ícone do Jarvis lá.' : 'Leva um minuto pra ligar, uma vez só.')),
      h('.peca', null, h('b', null, 'O que ele pergunta antes'), h('p', null, 'Cada site novo, cada clique e cada texto. Enviar, comprar, apagar e aceitar ele pergunta toda vez, sem opção de liberar.')),
      h('.peca', null, h('b', null, 'O que ele nunca faz'), h('p', null, 'Mexer em banco, pagamento e página de login. Ler ou preencher senha, cartão e documento.')))];
}
let _vc; const ligaChrome = tenta(async () => {
  const r = await manda('chrome/prepara', {}), diz = h('p.falta', { role: 'status' }, 'Esperando o Chrome.'), passo = (n, t, ...b) => h('.linha', null, h('b.vale', null, n), h('div', null, t), ...b);
  dlgLargo(h('h2', null, 'Ligar o Chrome'), h('p', null, 'A extensão vem junto com o Jarvis e só fala com este PC.'),
    passo('1', 'Abre a página de extensões: cola este endereço no Chrome.', h('button.cinza', { type: 'button', onclick: () => copia('chrome://extensions') }, 'Copiar chrome://extensions')),
    passo('2', 'Liga o “Modo do desenvolvedor”, no canto de cima à direita (no Edge, embaixo à esquerda).'),
    passo('3', ['Clica em “Carregar sem compactação” (no Edge, “Carregar sem pacote”) e escolhe esta pasta.', h('small', null, r.pasta)], h('button.cinza', { type: 'button', onclick: () => copia(r.pasta) }, 'Copiar a pasta'), h('button.cinza', { type: 'button', onclick: tenta(() => manda('chrome/pasta', {})) }, 'Abrir a pasta')),
    passo('4', 'Clica no ícone de quebra-cabeça do Chrome, depois em Jarvis, e cola o código.', h('button.forte', { type: 'button', onclick: () => copia(r.codigo) }, 'Copiar o código')),
    h('.chaves', null, h('.chave', null, h('span', null, h('strong', null, 'O que muda ligando'), h('span.ganha', null, h('b', null, 'Ganha '), 'ele pesquisa em segundo plano pelo seu buscador, e faz coisa em site por você, com você vendo'), h('span.perde', null, h('b', null, 'Perde '), 'a extensão tem acesso às páginas do Chrome, então o cuidado passa a ser do Jarvis: pra mexer num site ele pede antes, e na pesquisa ele só lê e fecha')))), diz, h('.fim', null, h('button.cinza', { type: 'button', onclick: fecha }, 'Fechar')));
  clearInterval(_vc); _vc = setInterval(async () => { if (!dlg.open) { clearInterval(_vc); return; } const c = await pede('chrome').catch(() => null); if (c && c.ligado) { diz.textContent = 'Ligado. Pode fechar aqui.'; diz.className = 'ganha'; clearInterval(_vc); telaFerramentas(); } }, 1500);
});
