// Recebe a telemetria do Jarvis (só de quem autorizou) e os problemas que as pessoas contam (voz, launcher e site) e vira issues num repositório PRIVADO do GitHub:
// um issue por erro/pedido não entendido (pela assinatura), e cada nova ocorrência vira um comentário (até 40).
// Precisa de duas variáveis na Vercel: GITHUB_TOKEN (token com acesso a Issues desse repositório) e TELEMETRIA_REPO ("dono/repo").
// O token nunca sai daqui: o Jarvis das pessoas só fala com este endereço.

const { upstash, passou, deQuem } = require("./_banco.js");

const MAX_EVENTOS = 30, MAX_COMENTARIOS = 40;
const SIG = /^[0-9a-f]{10}$/, ID = /^[0-9a-f]{32}$/;

const corta = (t, n) => String(t == null ? "" : t).slice(0, n);
const TIPOS = { erro: "erro", nao_entendi: "nao-entendi", chamados: "chamados", relato: "relato", sinal: "sinal" };
// o que o Jarvis percebe sozinho: a área vira etiqueta e começo do título
const AREAS = { "travou": "travou", "lento": "lento", "consumo": "consumo", "entendeu errado": "entendeu-errado", "insatisfeito": "insatisfeito", "microfone": "microfone", "instalação": "instalacao", "falhou": "falhou" };
const ORIGEM = { voz: "por voz", launcher: "pelo launcher", site: "pelo site" };
const RELATOS_DIA = 60, RELATOS_PESSOA = 8;  // por dia: segura robô e brincadeira
const PEDIDOS_HORA = 60, NOVAS_HORA = 20, NOVAS_DIA = 200;  // o número da instalação qualquer um inventa: aqui conta por endereço de internet e no total
const tem = (o, k) => typeof k === "string" && Object.hasOwn(o, k);
// texto solto no corpo da issue: sem marcar ninguém, sem link, sem HTML e sem fingir a marca de PCs
const linha = (t, n) => corta(t, n).replace(/[\r\n]+/g, " ").replace(/[<>]/g, (c) => (c === "<" ? "&lt;" : "&gt;")).replace(/[[\]`]/g, "\\$&").replace(/@/g, "@\u200b");
// a pessoa escreve livre: e-mail, link, telefone e números longos saem antes de virar issue
const limpa = (t) => String(t == null ? "" : t).replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "<email>").replace(/https?:\/\/\S+|www\.\S+/gi, "<link>").replace(/(?:\+?\d[\s().-]?){8,}/g, "<numero>").replace(/[\u0000-\u0008\u000b-\u001f]/g, "");
const bloco = (t) => "```\n" + corta(t, 3000).replace(/```/g, "ˋˋˋ").replace(/<!--/g, "<!\u200b--") + "\n```";

function valida(corpo) {
  if (!corpo || typeof corpo !== "object") return null;
  const { id, versao, windows, eventos } = corpo;
  if (!ID.test(String(id || "")) || !Array.isArray(eventos) || !eventos.length) return null;
  const ok = eventos.slice(0, MAX_EVENTOS).filter((e) => e && SIG.test(String(e.sig || "")) && tem(TIPOS, e.tipo) && (e.tipo !== "chamados" || (e.dados && typeof e.dados === "object")) && (e.tipo !== "relato" || limpa(e.texto).trim().length >= 4) && (e.tipo !== "sinal" || e.nome));
  if (!ok.length) return null;
  return { id, versao: corta(versao, 20).replace(/[^\d.]/g, ""), windows: corta(windows, 60), eventos: ok };
}

function titulo(e) {
  if (e.tipo === "chamados") return `[chamados] como as pessoas chamam o Jarvis · sig:${e.sig}`;
  if (e.tipo === "relato") return `[${e.classe === "sugestao" ? "ideia" : "relato"}] ${corta(limpa(e.texto).replace(/\s+/g, " ").trim(), 90)} · sig:${e.sig}`;
  if (e.tipo === "sinal") {
    const extra = e.frase ? `"${corta(limpa(e.frase), 60)}"` : corta(limpa(e.detalhe), 80);
    return `[${tem(AREAS, e.area) ? e.area : "sinal"}] ${corta(limpa(e.nome), 60)}${extra ? ": " + extra : ""} · sig:${e.sig}`;
  }
  return e.tipo === "erro"
    ? `[erro] ${corta((String(e.detalhe || "").trim().split("\n").pop() || "erro"), 90)} · sig:${e.sig}`
    : `[não entendi] "${corta(limpa(e.texto), 90)}" · sig:${e.sig}`;
}

function texto(e, p) {
  const quem = `versão ${p.versao || "?"} · ${linha(p.windows, 60) || "Windows"} · instalação ${p.id.slice(0, 8)}`;
  if (e.tipo === "chamados") return `Resumo dos disparos do microfone (conversa e vídeo em volta também contam) (${quem}):\n\n` + "```json\n" + corta(JSON.stringify(e.dados, null, 1), 6000).replace(/```/g, "ˋˋˋ").replace(/<!--/g, "<!\u200b--") + "\n```";
  if (e.tipo === "relato") return `Contado **${tem(ORIGEM, e.origem) ? ORIGEM[e.origem] : "por alguém"}** (${quem}):\n\n${bloco(limpa(e.texto).slice(0, 1500))}` + (e.contexto ? `\n${linha(limpa(e.contexto), 300)}` : "");
  if (e.tipo === "sinal") {
    const cel = (t) => linha(limpa(t), 200).replace(/[|]+/g, " "), nums = Object.entries(e.numeros && typeof e.numeros === "object" ? e.numeros : {}).slice(0, 14);
    return `O próprio Jarvis percebeu (${quem}).\n\n**O que aconteceu:** ${cel(e.nome)}${e.detalhe ? ` (${cel(e.detalhe)})` : ""}\n` + (e.causa ? `**Causa provável:** ${cel(e.causa)}\n` : "")
      + (e.frase ? `\n**A pessoa falou:**\n${bloco(limpa(e.frase))}\n` : "") + (nums.length ? `\n| Medida | Valor |\n|---|---|\n` + nums.map(([k, v]) => `| ${cel(k)} | ${cel(v)} |`).join("\n") + "\n" : "");
  }
  return e.tipo === "erro" ? `**Onde:** ${linha(e.onde, 80) || "?"}\n${quem}\n\n${bloco(e.detalhe)}` : `**Pedido:** ${linha(limpa(e.texto), 160)}\n${quem}`;
}

async function gh(fetcher, token, metodo, caminho, corpo) {
  const r = await fetcher("https://api.github.com" + caminho, {
    method: metodo,
    headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "User-Agent": "jarvis-telemetria", "X-GitHub-Api-Version": "2022-11-28", ...(corpo ? { "Content-Type": "application/json" } : {}) },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  if (!r.ok) { let m = ""; try { m = String((await r.json()).message || ""); } catch {} throw new Error(`GitHub ${metodo} ${caminho.split("?")[0]}: ${r.status} ${m.slice(0, 160)}`); }
  return r.status === 204 ? null : r.json();
}

// acha a issue do mesmo problema pelo "sig:" do título, listando as issues (a busca do GitHub demora pra ver issue nova e duplicava)
async function acha(fetcher, token, repo, sig) {
  for (let pag = 1; pag <= 3; pag++) {
    const lista = await gh(fetcher, token, "GET", `/repos/${repo}/issues?state=all&sort=updated&direction=desc&per_page=100&page=${pag}`);
    const achado = (lista || []).find((i) => !i.pull_request && String(i.title || "").endsWith(`sig:${sig}`));
    if (achado || !lista || lista.length < 100) return achado || null;
  }
  return null;
}

// Resumo de chamados é estatística, não defeito: fica tudo numa issue só, fechada. Ela só abre quando há sinal de que o DONO tentou e não conseguiu nenhuma vez.
// Disparo não é tentativa: conversa e vídeo perto do microfone também disparam. Medido: outra pessoa fica abaixo de 0,20 em 81% das vezes, o dono em 6% no pior caso.
const SIG_CHAMADOS = "c4a3ad05aa";
function semSucesso(d) {
  const v = Object.entries((d && d.por) || {}).filter(([via, x]) => via !== "pt" && x && typeof x === "object").map(([, x]) => x);
  const soma = (k) => v.reduce((a, x) => a + (Number(x[k]) || 0), 0), pt = ((d && d.por) || {}).pt || {};
  if (soma("atendeu") + (Number(pt.atendeu) || 0) > 0) return "";
  if (soma("disse_jarvis") + (Number(pt.disse_jarvis) || 0) > 0) return "falou \"Jarvis\" e a voz foi recusada: calibragem fraca, outro microfone ou outra pessoa";
  if (soma("voz_recusou") < 5) return "";
  if (d.atendeu_ha_h === null && Number(d.contando_ha_h) >= 24) return "nunca atendeu ninguém em mais de um dia: a calibragem pode ter sido feita por outra pessoa";
  const parecida = v.reduce((a, x) => a + (Array.isArray(x.voz) ? x.voz.slice(2).reduce((m, n) => m + (Number(n) || 0), 0) : 0), 0);
  return parecida >= 5 ? "a voz parece um pouco a do dono, mas não passou: calibragem fraca ou outro microfone" : "";
}

// em quantos PCs diferentes: guardado escondido no corpo da issue e mostrado no título ("· 3 PCs")
const MARCA = /<!-- pcs:([0-9a-f,]*) -->/;
function maisUm(issue, id) {
  const pcs = new Set(((String(issue.body || "").match(MARCA) || [])[1] || "").split(",").filter(Boolean)); const antes = pcs.size; pcs.add(id.slice(0, 8));
  if (pcs.size === antes || pcs.size > 500) return null;
  const marca = `<!-- pcs:${[...pcs].join(",")} -->`, corpo = String(issue.body || "");
  return { body: MARCA.test(corpo) ? corpo.replace(MARCA, marca) : corpo + "\n" + marca, title: String(issue.title).replace(/( · \d+ PCs)?( · sig:[0-9a-f]{10})$/, pcs.size > 1 ? ` · ${pcs.size} PCs$2` : "$2") };
}

// quantos relatos chegaram nas últimas 24 h (de todos, e desta instalação)
async function cheio(fetcher, token, repo, id) {
  const desde = Date.now() - 864e5;
  const l = (await gh(fetcher, token, "GET", `/repos/${repo}/issues?state=all&labels=relato&sort=created&direction=desc&per_page=100&page=1`)) || [];
  const hoje = l.filter((i) => Date.parse(i.created_at) > desde);
  return hoje.length >= RELATOS_DIA || hoje.filter((i) => String(i.body || "").includes(`instalação ${id.slice(0, 8)}`)).length >= RELATOS_PESSOA;
}

async function registra(p, { fetcher = fetch, token = process.env.GITHUB_TOKEN, repo = process.env.TELEMETRIA_REPO, nova: podeNova = async () => {} } = {}) {
  token = String(token || "").trim(); repo = String(repo || "").trim();  // valor colado com espaço ou quebra de linha
  if (!token || !repo) throw new Error("faltam GITHUB_TOKEN e TELEMETRIA_REPO na Vercel");
  let feitos = 0;
  for (const bruto of p.eventos) {
    const resumo = bruto.tipo === "chamados", e = resumo ? { ...bruto, sig: SIG_CHAMADOS } : bruto, motivo = resumo ? semSucesso(e.dados) : "", abre = !resumo || !!motivo;
    const leitura = motivo ? `**O dono tentou e não conseguiu nenhuma vez:** ${motivo}.\n\n` : "Só estatística: nada indica que o dono tentou e foi recusado.\n\n";
    if (e.tipo === "relato" && await cheio(fetcher, token, repo, p.id)) { const erro = new Error("muitos relatos hoje"); erro.cheio = true; throw erro; }
    const achado = await acha(fetcher, token, repo, e.sig);
    if (achado) {
      const pcs = resumo ? null : maisUm(achado, p.id);
      if (pcs) await gh(fetcher, token, "PATCH", `/repos/${repo}/issues/${achado.number}`, pcs);
      if (achado.state === "closed" && abre) await gh(fetcher, token, "PATCH", `/repos/${repo}/issues/${achado.number}`, { state: "open" }); // voltou depois de corrigido
      if (achado.comments < MAX_COMENTARIOS) await gh(fetcher, token, "POST", `/repos/${repo}/issues/${achado.number}/comments`, { body: (resumo ? leitura : "Aconteceu de novo.\n") + texto(e, p) });
    } else {
      await podeNova();
      const nova = await gh(fetcher, token, "POST", `/repos/${repo}/issues`, { title: titulo(e), body: (resumo ? leitura : "") + texto(e, p) + `\n<!-- pcs:${p.id.slice(0, 8)} -->`, labels: [TIPOS[e.tipo], ...(e.tipo === "sinal" && tem(AREAS, e.area) ? [AREAS[e.area]] : [])] });
      if (!abre && nova && nova.number) await gh(fetcher, token, "PATCH", `/repos/${repo}/issues/${nova.number}`, { state: "closed" });
    }
    feitos++;
  }
  return feitos;
}

// segura quem tenta encher a caixa de problemas. Banco fora do ar não cala ninguém: o aviso passa e valem os limites de relato lá de cima
function limites(req, db, segredo) {
  const quem = deQuem(req, segredo), confere = async (...l) => {
    for (const [chave, max, seg] of l) {
      let demais = false; try { demais = await passou(db, chave, max, seg); } catch (e) { console.error(e.message); }
      if (demais) { const erro = new Error("pedidos demais"); erro.cheio = true; throw erro; }
    }
  };
  return db ? { pedido: () => confere([`t:p:${quem}`, PEDIDOS_HORA, 3600]), nova: () => confere([`t:n:${quem}`, NOVAS_HORA, 3600], ["t:dia", NOVAS_DIA, 86400]) } : { pedido: async () => {}, nova: async () => {} };
}

async function handler(req, res) {
  if (req.method !== "POST") { res.status(405).json({ erro: "use POST" }); return; }
  let corpo = req.body;
  try { if (typeof corpo === "string") corpo = JSON.parse(corpo); } catch { corpo = null; }
  if (JSON.stringify(corpo || {}).length > 64000) { res.status(413).json({ erro: "grande demais" }); return; }
  if (corpo && corpo.site2) { res.status(200).json({ ok: 1 }); return; }  // campo escondido do formulário: só robô preenche
  const p = valida(corpo);
  if (!p) { res.status(400).json({ erro: "formato" }); return; }
  const url = String(process.env.KV_REST_API_URL || "").trim(), chave = String(process.env.KV_REST_API_TOKEN || "").trim(), L = limites(req, url && chave ? upstash(url, chave, fetch) : null, chave);
  try { await L.pedido(); const n = await registra(p, { nova: L.nova }); res.status(200).json({ ok: n }); }
  catch (e) { if (e.cheio) { res.status(429).json({ erro: "muitos relatos hoje" }); return; } console.error(e.message); res.status(502).json({ erro: "não consegui registrar agora" }); }
}

module.exports = handler;
module.exports.valida = valida;
module.exports.limites = limites;
module.exports.registra = registra;
module.exports.titulo = titulo;
module.exports.semSucesso = semSucesso;
module.exports.texto = texto;
