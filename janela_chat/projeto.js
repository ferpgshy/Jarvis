'use strict';
// Projeto: um assunto do chat, ou uma pasta no Code. Os dois têm as mesmas partes: instruções, agentes, skills, arquivos e memória. Aqui mora também a skill recomendada pra cada tarefa.
Object.assign(I, { elo: 'M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1' });
const projDe = (id) => (id && S.d && S.d.projetos.find((p) => p.id === id)) || null;
const emProjCode = () => S.v === 'code' && !!C.proj;

// ---------- a página: o lado direito é o mesmo nos dois ----------
const parteP = (nome, sub, botao, ...f) => h('section', null, h('.titulo', null, h('h2', null, nome), botao), sub ? h('p.sub', null, sub) : null, ...f);
function ladoDoProjeto(p, volta) {
  const guarda = () => regra.value.trim() !== (p.regra || '').trim(), salvaRegra = tenta(async () => { await manda('projeto/muda', { id: p.id, regra: regra.value }); p.regra = regra.value; salva.hidden = true; avisa('Salvo.'); });
  const salva = h('button.claro', { type: 'button', hidden: true, onclick: () => salvaRegra() }, 'Salvar'), regra = h('textarea.campo', { 'aria-label': 'Como ele deve agir aqui', maxlength: '2000', placeholder: p.pasta ? 'Ex.: loja de roupa em React com Tailwind. Preço sempre em real. Não mexe na pasta api.' : 'Ex.: fala curto. Explica como se eu nunca tivesse visto. No fim, faz uma pergunta.', oninput: () => { salva.hidden = !guarda(); } }); regra.value = p.regra;
  const ent = h('input', { type: 'file', multiple: true, hidden: true, onchange: (e) => soltaNoProjeto([...e.target.files]) }), ags = p.agentes.map((id) => S.d.agentes.find((a) => a.id === id)).filter(Boolean), aqui = p.pasta ? 'sessão' : 'conversa';
  const muda = (d, x) => tenta(async () => { await manda('projeto/muda', { id: p.id, ...d }); await atualiza(); await volta(); if (x) avisa(x); });
  const linhaA = (a) => { const on = p.agente === a.id; return h('.linha.vinc', null, rosto(a, 38), h('span', null, a.nome, h('small', null, a.descricao)), h('button.cinza' + (on ? '.on' : ''), { type: 'button', 'aria-pressed': String(on), title: on ? 'Clica pra voltar pro Jarvis' : 'Toda ' + aqui + ' nova começa com ele', onclick: muda({ agente: on ? null : a.id }, on ? 'Quem responde agora é o Jarvis.' : a.nome + ' começa respondendo aqui.') }, on ? 'Responde aqui' : 'Pôr pra responder'), h('button.quadrado', { type: 'button', title: 'Tirar deste projeto', 'aria-label': 'Tirar ' + a.nome, onclick: muda({ agentes: p.agentes.filter((x) => x !== a.id) }) }, ic('fechar', 17))); };
  const linhaS = (s) => h('.linha.vinc', null, h('span.rosto.sk3', { 'aria-hidden': 'true' }, ic('estrela', 19)), h('span', null, s.nome, h('small', null, s.descricao.split(/ ?Use quando/)[0])), h('button.quadrado', { type: 'button', title: 'Tirar deste projeto', 'aria-label': 'Tirar ' + s.nome, onclick: tenta(async () => { await manda('skill/vincula', { projeto: p.id, id: s.id, tira: true }); await volta(); }) }, ic('fechar', 17)));
  const linhaR = (r) => h('.linha.vinc.sug', null, h('span', null, r.titulo, h('small', null, r.porque + '. ' + r.faz)), h('button.cinza', { type: 'button', onclick: () => { ALVO = { p, volta, qual: 'skills' }; verSkill(r.id); } }, 'Ler'), h('button.claro', { type: 'button', onclick: tenta(async (e) => { e.target.disabled = true; try { await vinculaSkill(p, r); avisa(r.titulo + ' agora vale neste projeto.'); await volta(); } finally { e.target.disabled = false; } }) }, 'Vincular'));
  return h('aside.painel', { 'aria-label': 'Sobre o projeto' },
    parteP('Como ele deve agir aqui', 'Vale pra toda ' + aqui + ' deste projeto.', salva, regra),
    parteP('Agentes daqui', ags.length ? null : 'Quem trabalha neste projeto. Sem nenhum, quem responde é o Jarvis.', h('button.cinza', { type: 'button', onclick: () => vincula(p, 'agentes', volta) }, 'Vincular'), ...ags.map(linhaA)),
    parteP('Skills daqui', p.skills.length ? null : 'Entram sozinhas quando a tarefa tem a ver, só neste projeto.', h('button.cinza', { type: 'button', onclick: () => vincula(p, 'skills', volta) }, 'Vincular'), ...p.skills.map(linhaS), (p.combinam || []).length ? h('h3', null, 'Combinam com este projeto') : null, ...(p.combinam || []).map(linhaR)),
    parteP('Arquivos que ele leu', p.arquivos.length ? null : (p.pasta ? 'Material de fora da pasta: briefing, tabela de preço, manual da marca. ' : '') + 'Solte aqui PDF, Word, Excel, texto ou código. Nada sai do PC.', h('button.cinza', { type: 'button', onclick: () => ent.click() }, 'Escolher'), ent, ...p.arquivos.map((a) => h('.linha', null, h('b.tipo.' + a.tipo, null, a.tipo), h('span', null, a.nome, h('small', null, a.detalhe)), h('button.perigo', { type: 'button', 'aria-label': 'Tirar ' + a.nome, onclick: tenta(async () => { await manda('arquivo/apaga', { id: a.id }); await volta(); }) }, 'Tirar')))),
    parteP('Memória só daqui', p.memorias.length ? null : 'Quando você contar algo que importa numa ' + aqui + ' daqui, eu guardo e aviso.', null, ...p.memorias.map((m) => linhaMemoria(m, volta))));
}
const quandoC = (c) => new Date(c.mexida * 1000).toLocaleDateString('pt-BR', { day: 'numeric', month: 'short' });
const listaP = (l) => h('.papos', null, l.map((c) => { const x = linhaConversa(c); $('.item', x).append(h('small.dia', null, quandoC(c))); return x; }));

// ---------- projeto do chat ----------
async function telaProjeto() {
  const p = await pede('projeto', { id: S.id }), vivas = p.conversas.filter((c) => !c.arquivada && !c.chefe);
  const comeca = async () => { const x = t.value.trim(); S.rascunho['p' + p.id] = ''; const an = S.anexos; nova(p.id); S.anexos = an; pintaAnexos(); $('#msg').value = x; cresce($('#msg')); if (x || an.length) await envia(); else $('#msg').focus(); };
  const t = h('textarea', { rows: '1', 'aria-label': 'Mensagem pra conversa nova', placeholder: 'Começar uma conversa em ' + p.nome, oninput: () => { S.rascunho['p' + p.id] = t.value; anotaRascunho(); cresce(t); recomenda(t); }, onpaste: (e) => { const f = [...(e.clipboardData?.files || [])]; if (f.length) { e.preventDefault(); f.forEach((x) => anexa(x)); } }, onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); comeca(); } } }); t.value = S.rascunho['p' + p.id] || '';
  const arq = h('input', { type: 'file', multiple: true, hidden: true, onchange: (e) => { [...e.target.files].forEach((x) => anexa(x)); e.target.value = ''; } }), rola = $('.projeto .painel')?.scrollTop || 0;
  meio.replaceChildren(h('.projeto.entra', null,
    h('.dentro', null, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver conversas', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), pasta(p.cor, 52), h('h1', null, p.nome), h('button.cinza', { type: 'button', onclick: () => editaProjeto(p) }, 'Editar')),
      h('.recom', { id: 'recom', role: 'status', hidden: true }), h('form.comeca', { onsubmit: (e) => { e.preventDefault(); comeca(); } }, h('.anexos', { id: 'anexos', hidden: true }), t, h('.barra', null, arq, h('button.quadrado', { type: 'button', 'aria-label': 'Anexar arquivo ou imagem', title: 'Anexar só nesta conversa', onclick: () => arq.click() }, ic('clipe', 21)), h('span.onde', null, p.arquivos.length ? 'Ele já leu ' + p.arquivos.length + (p.arquivos.length === 1 ? ' arquivo' : ' arquivos') + ' deste projeto.' : 'Ele segue as instruções e a memória deste projeto.'), h('button.quadrado.manda', { type: 'submit', 'aria-label': 'Mandar' }, ic('manda')))),
      cartaPai(p), h('h2', null, vivas.length ? 'Conversas (' + vivas.length + ')' : 'Conversas'), vivas.length ? listaP(vivas) : h('p.sub', null, 'Nenhuma ainda. Escreve aí em cima que a primeira nasce aqui dentro.')),
    ladoDoProjeto(p, telaProjeto))); cresce(t); pintaAnexos(); limpaRec(); $('.projeto .painel').scrollTop = rola;
}
const soltaNoProjeto = tenta(async (fs) => { const id = emProjCode() ? C.proj.id : S.id; for (const f of fs) { avisa('Lendo ' + f.name); await anexa(f, id); } await (emProjCode() ? releProjCode() : telaProjeto()); });

// ---------- projeto do Code ----------
/** Sessão nova, sem nada escolhido e sem texto: a pessoa diz em qual projeto vai trabalhar. guarda: só trocou de aba, então o que ela já tinha escrito continua. */
const novaCode = tenta(async (guarda) => { guardaRascunho(); if (guarda !== true) { S.rascunho.code = ''; anotaRascunho(); } await comecaCode(null); });
/** A página de uma pasta: a sessão nova nasce aqui dentro, com o jeito, os agentes, as skills e a memória dela. */
const projetoCode = tenta(async (id, texto, anexos) => { guardaRascunho(); if (texto) { S.rascunho['p' + id] = texto; anotaRascunho(); } await comecaCode(id, anexos); });
async function comecaCode(id, anexos = []) {
  if (S.temp && S.id) manda('temp/some').catch(() => 0); const [p] = await Promise.all([id ? pede('projeto', { id }) : null, codeDados()]); C.cfg = { ...C.d.padrao }; S.v = 'code'; S.id = null; S.temp = false; S.novaNo = id; S.agente = p ? p.agente : null; S.skill = null; S.anexos = anexos; S.volta = null; limpaLado(); poeProjCode(p);
  S.conv = { nome: 'Sessão nova', projeto: id, mensagens: [], arquivos: [], pasta: C.pasta }; history.replaceState(null, '', id ? '#p' + id : '#code'); lado.classList.remove('aberta'); if (id) L.fechados.delete('p:' + id); await desenha(); if (id) vivaComPasta();
}
function poeProjCode(p) { C.proj = p; C.info = p ? p.code : null; C.pasta = p && p.code.existe ? p.pasta : null; }
async function releProjCode() { const p = C.proj && await pede('projeto', { id: C.proj.id }); if (!p || !emProjCode() || C.proj.id !== p.id) return; guardaRascunho(); const n = p.agentes.length !== C.proj.agentes.length || p.agente !== C.proj.agente; poeProjCode(p); S.conv.pasta = C.pasta; if (n) S.agente = p.agente; telaProjCode(); }
/** A pasta que ela escolheu vira um projeto (ou abre o que já é dela), e o que estava escrito vai junto. */
const usaPasta = tenta(async (caminho) => { const x = S.v === 'code' && !C.proj ? $('#msg')?.value || '' : '', an = S.v === 'code' && !C.proj ? S.anexos : [], r = await manda('code/projeto', { pasta: caminho }); S.rascunho.code = ''; await atualiza(); await projetoCode(r.id, x.trim() ? x : '', an); });
const pegaPasta = async () => { if (!window.PONTE) avisa('Abri a janela do Windows pra você escolher.'); return (await manda('code/escolhe')).pasta; };
const escolhePasta = tenta(async () => { const p = await pegaPasta(); if (p) await usaPasta(p); });
const mudaPasta = (p) => tenta(async () => { const n = await pegaPasta(); if (!n) return; await manda('code/projeto/pasta', { id: p.id, pasta: n }); if (dlg.open) fecha(); await atualiza(); await projetoCode(p.id); avisa('Agora ele trabalha em ' + n + '.'); });

const topoCodeNovo = () => h('header.topo', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver sessões', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), h('div', null, h('b', null, 'Code'), h('span', null, 'A IA do seu PC trabalhando numa pasta sua')));
function telaNovaCode() {
  if (C.proj) { telaProjCode(); return; }
  const ps = C.d.projetos, vs = C.d.recentes, carta = (cor, nome, sub, faz, ok, x) => h('button.pj' + (ok ? '' : '.sumiu'), { type: 'button', title: x.pasta, ...(x.id ? { 'data-proj': x.id } : {}), onclick: faz }, pasta(ok ? cor : '#55555f', 34), h('span', null, h('b', null, nome), h('small', null, x.onde), h('small', null, sub)));
  meio.replaceChildren(topoCodeNovo(), h('.papo', { id: 'papo' }, h('.codeini', null, h('div', null, h('h1', null, ps.length ? 'Em qual projeto vamos trabalhar?' : 'Escolhe a pasta do projeto'), h('p.sub', null, 'Cada pasta do seu PC vira um projeto, com instruções, agentes, skills e memória só dela. Eu só leio e mudo o que está dentro da pasta.')),
    h('.pjs', null, h('button.pj.outra', { type: 'button', onclick: escolhePasta }, ic('mais', 30, '#22d3ee'), h('span', null, h('b', null, ps.length || vs.length ? 'Outra pasta' : 'Escolher a pasta'), h('small', null, 'Vira um projeto novo'))),
      ps.map((p) => carta(p.cor, p.nome, !p.existe ? 'Não achei mais essa pasta' : p.n ? quantos(p.n, 'sessão', 'sessões') + '  ·  ' + quandoC({ mexida: p.usado }) : 'Nenhuma sessão ainda', () => abre('p' + p.id), p.existe, p)),
      vs.map((x) => carta('#7a8594', x.nome, x.existe ? 'Usada antes, ainda não é projeto' : 'Não achei mais essa pasta', () => usaPasta(x.pasta), x.existe, x))))), h('div', { id: 'msgs', hidden: true }), compositor());
  cresce($('#msg'));
}
const IDEIAS = { vazia: ['Cria um site de uma página, com html, css e js', 'Faz um programa em Python que organiza fotos por data', 'Monta um joguinho da cobrinha que roda no navegador'], cheia: ['Explica o que esse projeto faz e como roda', 'Acha um erro aqui e conserta', 'Escreve os testes que faltam', 'Deixa a tela inicial mais bonita'] };
const ehIdeia = (t) => IDEIAS.vazia.includes(t) || IDEIAS.cheia.includes(t);
function telaProjCode() {
  const p = C.proj, i = p.code, vivas = p.conversas.filter((c) => !c.arquivada && !c.chefe), rola = $('.projeto .painel')?.scrollTop || 0, usa = (t) => () => { const x = $('#msg'); x.value = t; cresce(x); x.focus(); recomenda(x); };
  meio.replaceChildren(h('.projeto.pcode.entra', null, h('.colp', null,
    h('.dentro', { id: 'papo' }, h('.cab', null, h('button.quadrado.abre-lado', { type: 'button', 'aria-label': 'Ver sessões', onclick: () => lado.classList.toggle('aberta') }, ic('menu')), pasta(p.cor, 52), h('div', null, h('h1', null, p.nome), h('small', { title: p.pasta }, p.pasta, i.git.git ? '  ·  branch ' + i.git.atual : i.existe ? '  ·  ' + (i.git.aviso || 'sem Git') : '')), h('button.cinza', { type: 'button', onclick: () => editaProjeto(p) }, 'Editar')),
      i.existe ? null : h('.pastaatual.ruim', null, h('div', null, h('b', null, 'Não achei mais essa pasta'), h('small', null, 'Ela mudou de lugar, de nome ou foi apagada. As sessões e a memória continuam guardadas.')), h('button.forte', { type: 'button', onclick: mudaPasta(p) }, 'Mostrar onde ela está')),
      i.existe ? cartaPai(p) : null, i.existe ? h('.ideias', null, IDEIAS[i.vazia ? 'vazia' : 'cheia'].map((t) => h('button', { type: 'button', onclick: usa(t) }, t))) : null,
      h('h2', null, vivas.length ? 'Sessões (' + vivas.length + ')' : 'Sessões'), vivas.length ? listaP(vivas) : h('p.sub', null, i.vazia ? 'Nenhuma ainda, e a pasta está vazia. Diz aí embaixo o que criar.' : 'Nenhuma ainda. Diz aí embaixo o que você quer.')),
    h('div', { id: 'msgs', hidden: true }), compositor()), ladoDoProjeto(p, releProjCode)));
  const t = $('#msg'); cresce(t); if (C.pasta) t.focus({ preventScroll: true }); if (t.value) recomenda(t); $('.projeto .painel').scrollTop = rola;
}
/** O lado esquerdo do Code: os projetos, com as sessões dentro. O usado por último fica em cima. */
function listaCode(d) {
  const ps = d.projetos.filter((p) => p.pasta), todas = d.conversas.filter((c) => c.pasta), vivas = todas.filter((c) => !c.arquivada), fix = vivas.filter((c) => c.fixada), velhas = todas.filter((c) => c.arquivada), dele = (p) => vivas.filter((c) => c.projeto === p.id && !c.fixada), uso = (p) => Math.max(p.criado, ...vivas.filter((c) => c.projeto === p.id).map((c) => c.mexida));
  return [...(fix.length ? [h('.grupo', null, 'Fixadas'), ...fix.map(linhaConversa)] : []), h('.grupo', null, 'Projetos', h('button', { type: 'button', 'aria-label': 'Vincular uma pasta', title: 'Vincular uma pasta', onclick: escolhePasta }, '+')),
    ...ps.sort((a, b) => uso(b) - uso(a)).map((p) => { const k = 'p:' + p.id, ab = !L.fechados.has(k), l = dele(p), aqui = emProjCode() && C.proj.id === p.id; return h('div', null, h('.lin', { 'data-proj': p.id }, h('button.item.pasta', { type: 'button', title: p.pasta, 'aria-expanded': String(ab), 'aria-current': String(aqui), onclick: () => { if (aqui && ab) { L.fechados.add(k); guardaLado(); desenhaLado(); } else { L.fechados.delete(k); guardaLado(); abre('p' + p.id); } } }, pasta(p.cor), h('span', null, p.nome), h('small', null, p.n)), tresPontos(p.nome, () => itensProjeto(p))), h('.dentro', null, ab ? dentroDoProj(p, l) : l.filter((c) => S.v === 'conversa' && S.id === c.id).map(linhaConversa))); }),
    ps.length ? '' : h('p.grupo', null, 'Cada pasta que você vincular aparece aqui, com as sessões dentro.'),
    velhas.length ? h('button.item.velhas', { type: 'button', 'aria-expanded': String(!!S.verVelhas), onclick: () => { S.verVelhas = !S.verVelhas; desenhaLado(); } }, ic('caixa', 17), h('span', null, 'Arquivadas'), h('small', null, velhas.length)) : '', ...(S.verVelhas ? velhas.map(linhaConversa) : [])];
}

// ---------- vincular agente e skill ----------
let ALVO = null; dlg.addEventListener('close', () => { ALVO = null; });  // de qual projeto é a escolha que está aberta
const vinculaSkill = async (p, r) => { const x = await manda('skill/vincula', { projeto: p.id, ...(r.minha ? { id: r.minha } : { loja: r.id }) }); await atualiza(); return x; };
const vinculaAgente = async (p, id) => { const n = projDe(p.id); await manda('projeto/muda', { id: p.id, agentes: [...(n ? n.agentes : p.agentes), id] }); await atualiza(); };
function vincula(p, qual, volta, aba = 'meus') {
  const ag = qual === 'agentes', corpo = h('.agc.alto'), q = h('input.campo', { placeholder: ag ? 'Procurar agente' : 'Procurar skill', 'aria-label': 'Procurar', oninput: () => busca() });
  const abas = h('.segm', { role: 'group', 'aria-label': 'Onde procurar' }, [['meus', ag ? 'Os seus' : 'As suas'], ['loja', 'Loja']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(k === aba), onclick: () => vincula(p, qual, volta, k) }, k === 'loja' ? ic('loja', 16) : null, t)));
  const meus = () => {
    const t = q.value.trim().toLowerCase(), eu = projDe(p.id) || p, tem = (id) => eu[ag ? 'agentes' : 'skills'].includes(id), l = (ag ? S.d.agentes : S.d.skills).filter((x) => !t || (x.nome + ' ' + x.descricao).toLowerCase().includes(t));
    const troca = (x) => tenta(async () => { const on = tem(x.id); if (ag) await manda('projeto/muda', { id: p.id, agentes: on ? eu.agentes.filter((i) => i !== x.id) : [...eu.agentes, x.id] }); else await manda('skill/vincula', { projeto: p.id, id: x.id, tira: on }); await atualiza(); meus(); volta(); });
    corpo.replaceChildren(h('.ags', null, l.map((x) => fichaA(ag ? x : { nome: x.nome, descricao: x.descricao.split(/ ?Use quando/)[0], rosto: h('span.rosto.sk3', { 'aria-hidden': 'true' }, ic('estrela', 20)) }, tem(x.id), troca(x), tem(x.id) ? 'Vinculad' + (ag ? 'o' : 'a') : null))), l.length ? '' : h('p.nadaf', null, 'Nada seu com esse nome. ', h('button.link', { type: 'button', onclick: () => { const v = q.value; vincula(p, qual, volta, 'loja'); const n = $('.cabf .campo', dlg); n.value = v; n.dispatchEvent(new Event('input')); } }, 'Procurar na loja')));
  };
  const loja = aba === 'loja' ? (ag ? lojaAgentes : lojaSkills)(corpo, q) : null, busca = () => (loja ? loja.busca() : meus());
  ALVO = { p, volta, qual }; dlgLargo(h('h2', null, (ag ? 'Agentes de ' : 'Skills de ') + p.nome), h('p', null, ag ? 'Só trabalham neste projeto. O primeiro que você vincular já começa respondendo.' : 'Entram sozinhas quando a tarefa tem a ver, só neste projeto.'), h('.cabf', null, abas, q), corpo, h('.fim', null, h('button.forte', { type: 'button', onclick: fecha }, 'Pronto')));
  busca(); q.focus();
}

// ---------- a skill certa pra tarefa ----------
const R = { t: 0, vez: 0, d: null, viu: '', foram: new Set() };  // foram: o que já foi oferecido em cada conversa. Uma vez basta
const chaveRec = (a) => (S.v === 'conversa' && S.id || (S.conv && S.conv.projeto ? 'p' + S.conv.projeto : 'nova')) + ':' + a;
const lugarRec = () => ({ conversa: S.v === 'conversa' && S.id || null, projeto: S.v === 'projeto' ? S.id : (S.conv && S.conv.projeto) || null, pasta: (S.v !== 'projeto' && S.conv && S.conv.pasta) || '', skill: S.skill ? S.skill.id : '' });
const temRec = () => S.d.ajustes.chat_recomenda_skill !== false;
function limpaRec() { clearTimeout(R.t); R.vez++; R.d = null; const e = $('#recom'); if (e) { e.hidden = true; e.replaceChildren(); } }
/** A cada letra: quando ela para de escrever, vê se tem uma skill boa pra isso. */
function recomenda(t) {
  const x = t.value.trim(); clearTimeout(R.t); if (!temRec() || x.length < 8 || x[0] === '/' || S.v === 'code' && !C.proj) { limpaRec(); return; }
  R.t = setTimeout(async () => { const n = ++R.vez, d = await manda('recomenda', { ...lugarRec(), texto: x }).catch(() => null); if (n !== R.vez || !t.isConnected) return; if (d && d.partes > 2 && ofereceDividir(d, t)) return; if (d && d.r && !R.foram.has(chaveRec(d.r.atividade))) poeRec(d); else limpaRec(); }, 380);
}
const ondeRec = (d) => (d.onde === 'projeto' ? 'neste projeto' : 'nesta conversa');
function botoesRec(d, usar, faz, sai) {
  const r = d.r, u = h('button.forte', { type: 'button', onclick: tenta(async () => { u.disabled = true; u.textContent = r.minha ? 'Ligando' : 'Trazendo'; try { await usaRec(d); await faz(); } catch (e) { u.disabled = false; u.textContent = usar; throw e; } }) }, usar);
  return [u, h('button.cinza', { type: 'button', onclick: () => { ALVO = d.onde === 'projeto' && projDe(lugarRec().projeto) ? { p: projDe(lugarRec().projeto), qual: 'skills', volta: async () => { R.foram.add(chaveRec(r.atividade)); await relePagina(); await faz(); } } : { rec: d, volta: faz }; verSkill(r.id); } }, 'Ler antes'),
    h('button.quadrado.p', { type: 'button', 'aria-label': 'Agora não', title: 'Agora não', onclick: () => { R.foram.add(chaveRec(r.atividade)); manda('recomenda/nao', { id: r.id }).catch(() => 0); sai(); } }, ic('fechar', 17))];
}
function poeRec(d) {
  const e = $('#recom'); if (!e) return; if (R.d && !e.hidden && R.d.r.id === d.r.id) return; R.d = d; R.viu = d.r.atividade; e.hidden = false;
  e.replaceChildren(ic('estrela', 20), h('div', null, h('b', null, 'Pra ' + d.r.pra + ', recomendo a skill ', h('i', null, d.r.titulo)), h('small', null, d.r.faz)), ...botoesRec(d, 'Usar ' + ondeRec(d), () => { limpaRec(); $('#msg')?.focus(); }, limpaRec));
}
const relePagina = async () => { if (emProjCode()) await releProjCode(); else if (S.v === 'projeto') await telaProjeto(); };
/** Aceitou: num projeto ela passa a valer no projeto; numa conversa solta, só nela. */
async function usaRec(d) {
  const r = d.r, l = lugarRec(), p = projDe(l.projeto); R.foram.add(chaveRec(r.atividade));
  if (p) { await vinculaSkill(p, r); await relePagina(); avisa(r.titulo + ' agora entra sozinha em ' + p.nome + '.'); return; }
  const x = await manda('skill/usa', { conversa: l.conversa, ...(r.minha ? { id: r.minha } : { loja: r.id }) }); await atualiza(); S.skill = x; pintaFixa(); avisa(x.nome + ' vale nesta conversa.');
}
/** Em cima do campo: a skill que ela fixou nesta conversa. */
function pintaFixa() { const e = $('#fixa'); if (!e) return; e.hidden = !S.skill; e.replaceChildren(...(S.skill ? [h('.anexo.fixa', null, ic('estrela', 16, '#22d3ee'), h('span', null, 'Skill: ' + S.skill.nome), h('button', { type: 'button', 'aria-label': 'Parar de usar ' + S.skill.nome, title: 'Parar de usar nesta conversa', onclick: tenta(async () => { if (S.id) await manda('conversa/muda', { id: S.id, skill: '' }); S.skill = null; pintaFixa(); }) }, '×'))] : [])); }
/** Ela mandou sem ver a faixa, ou a regra não conhecia o pedido: a recomendação vai embaixo da resposta, uma vez só. */
async function recomendaDepois(texto, id, viu) {
  const ult = S.conv && S.conv.mensagens[S.conv.mensagens.length - 1], e = $('#msgs')?.lastElementChild; if (!temRec() || S.ocupado || S.v !== 'conversa' || String(S.id) !== String(id) || !ult || ult.papel === 'eu' || !e || ult.extra.erro || ult.extra.parou || ult.extra.skill || texto.trim().length < 12) return;
  const d = await manda('recomenda', { ...lugarRec(), texto, ia: true }).catch(() => null); if (!d || !d.r || d.r.atividade === viu || R.foram.has(chaveRec(d.r.atividade)) || S.ocupado || String(S.id) !== String(id) || !e.isConnected) return;
  R.foram.add(chaveRec(d.r.atividade)); const c = h('.cartao.recomc'), some = () => c.remove(), refazer = !emCode() && !(ult.extra.cartoes || []).length;
  c.append(ic('estrela', 22, '#7fe3ff'), h('div', null, h('b', null, 'Pra ' + d.r.pra + ', tem a skill ' + d.r.titulo), h('small', null, d.r.faz)), ...botoesRec(d, refazer ? 'Usar e refazer' : 'Usar daqui pra frente', () => { some(); if (refazer) refaz(); }, some)); e.append(c); desce();
}
