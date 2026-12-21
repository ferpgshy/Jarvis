// Recebe a telemetria do Jarvis (só de quem autorizou) e os problemas que as pessoas contam (voz, launcher e site) e vira issues num repositório PRIVADO do GitHub:
// um issue por erro/pedido não entendido (pela assinatura), e cada nova ocorrência vira um comentário (até 40).
// Precisa de duas variáveis na Vercel: GITHUB_TOKEN (token com acesso a Issues desse repositório) e TELEMETRIA_REPO ("dono/repo").
// O token nunca sai daqui: o Jarvis das pessoas só fala com este endereço.

const MAX_EVENTOS = 30, MAX_COMENTARIOS = 40;
const SIG = /^[0-9a-f]{10}$/, ID = /^[0-9a-f]{32}$/;

const corta = (t, n) => String(t == null ? "" : t).slice(0, n);
const TIPOS = { erro: "erro", nao_entendi: "nao-entendi", chamados: "chamados", relato: "relato", sinal: "sinal" };
const ORIGEM = { voz: "por voz", launcher: "pelo launcher", site: "pelo site" };
const RELATOS_DIA = 60, RELATOS_PESSOA = 8;  // por dia: segura robô e brincadeira
// a pessoa escreve livre: e-mail, link, telefone e números longos saem antes de virar issue
const limpa = (t) => String(t == null ? "" : t).replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "<email>").replace(/https?:\/\/\S+|www\.\S+/gi, "<link>").replace(/(?:\+?\d[\s().-]?){8,}/g, "<numero>").replace(/[\u0000-\u0008\u000b-\u001f]/g, "");
const bloco = (t) => "```\n" + corta(t, 3000).replace(/```/g, "ˋˋˋ") + "\n```";

function valida(corpo) {
  if (!corpo || typeof corpo !== "object") return null;
  const { id, versao, windows, eventos } = corpo;
  if (!ID.test(String(id || "")) || !Array.isArray(eventos) || !eventos.length) return null;
  const ok = eventos.slice(0, MAX_EVENTOS).filter((e) => e && SIG.test(String(e.sig || "")) && TIPOS[e.tipo] && (e.tipo !== "chamados" || (e.dados && typeof e.dados === "object")) && (e.tipo !== "relato" || limpa(e.texto).trim().length >= 4) && (e.tipo !== "sinal" || e.nome));
  if (!ok.length) return null;
  return { id, versao: corta(versao, 20).replace(/[^\d.]/g, ""), windows: corta(windows, 60), eventos: ok };
}

function titulo(e) {
  if (e.tipo === "chamados") return `[chamados] como as pessoas chamam o Jarvis · sig:${e.sig}`;
  if (e.tipo === "relato") return `[${e.classe === "sugestao" ? "ideia" : "relato"}] ${corta(limpa(e.texto).replace(/\s+/g, " ").trim(), 90)} · sig:${e.sig}`;
  if (e.tipo === "sinal") return `[sinal] ${corta(limpa(e.nome), 40)}: ${corta(limpa(e.detalhe), 90)} · sig:${e.sig}`;
  return e.tipo === "erro"
    ? `[erro] ${corta((String(e.detalhe || "").trim().split("\n").pop() || "erro"), 90)} · sig:${e.sig}`
    : `[não entendi] "${corta(e.texto, 90)}" · sig:${e.sig}`;
}

function texto(e, p) {
  const quem = `versão ${p.versao || "?"} · ${p.windows || "Windows"} · instalação ${p.id.slice(0, 8)}`;
  if (e.tipo === "chamados") return `Resumo das tentativas de chamar (${quem}):\n\n` + "```json\n" + corta(JSON.stringify(e.dados, null, 1), 6000) + "\n```";
  if (e.tipo === "relato") return `Contado **${ORIGEM[e.origem] || "por alguém"}** (${quem}):\n\n${bloco(limpa(e.texto).slice(0, 1500))}` + (e.contexto ? `\n${corta(limpa(e.contexto), 300)}` : "");
  if (e.tipo === "sinal") return `O próprio Jarvis percebeu (${quem}):\n\n${bloco(limpa(`${e.nome}: ${e.detalhe || ""}`))}`;
  return e.tipo === "erro" ? `**Onde:** ${corta(e.onde, 80) || "?"}\n${quem}\n\n${bloco(e.detalhe)}` : `**Pedido:** ${corta(e.texto, 160)}\n${quem}`;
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

// Resumo de chamados é estatística, não defeito: fica tudo numa issue só, fechada. Ela só abre quando alguém tentou e não conseguiu nenhuma vez.
const SIG_CHAMADOS = "c4a3ad05aa";
function semSucesso(d) {
  const v = Object.entries((d && d.por) || {}).filter(([via, x]) => via !== "pt" && x && typeof x === "object").map(([, x]) => x);
  const soma = (k) => v.reduce((a, x) => a + (Number(x[k]) || 0), 0);
  return soma("atendeu") === 0 && soma("voz_recusou") >= 5;
}

// quantos relatos chegaram nas últimas 24 h (de todos, e desta instalação)
async function cheio(fetcher, token, repo, id) {
  const desde = Date.now() - 864e5;
  const l = (await gh(fetcher, token, "GET", `/repos/${repo}/issues?state=all&labels=relato&sort=created&direction=desc&per_page=100&page=1`)) || [];
  const hoje = l.filter((i) => Date.parse(i.created_at) > desde);
  return hoje.length >= RELATOS_DIA || hoje.filter((i) => String(i.body || "").includes(`instalação ${id.slice(0, 8)}`)).length >= RELATOS_PESSOA;
}

async function registra(p, { fetcher = fetch, token = process.env.GITHUB_TOKEN, repo = process.env.TELEMETRIA_REPO } = {}) {
  token = String(token || "").trim(); repo = String(repo || "").trim();  // valor colado com espaço ou quebra de linha
  if (!token || !repo) throw new Error("faltam GITHUB_TOKEN e TELEMETRIA_REPO na Vercel");
  let feitos = 0;
  for (const bruto of p.eventos) {
    const resumo = bruto.tipo === "chamados", e = resumo ? { ...bruto, sig: SIG_CHAMADOS } : bruto, abre = !resumo || semSucesso(e.dados);
    if (e.tipo === "relato" && await cheio(fetcher, token, repo, p.id)) { const erro = new Error("muitos relatos hoje"); erro.cheio = true; throw erro; }
    const achado = await acha(fetcher, token, repo, e.sig);
    if (achado) {
      if (achado.state === "closed" && abre) await gh(fetcher, token, "PATCH", `/repos/${repo}/issues/${achado.number}`, { state: "open" }); // voltou depois de corrigido
      if (achado.comments < MAX_COMENTARIOS) await gh(fetcher, token, "POST", `/repos/${repo}/issues/${achado.number}/comments`, { body: (resumo ? (abre ? "**Tentou e não conseguiu nenhuma vez.**\n" : "") : "Aconteceu de novo.\n") + texto(e, p) });
    } else {
      const nova = await gh(fetcher, token, "POST", `/repos/${repo}/issues`, { title: titulo(e), body: texto(e, p), labels: [TIPOS[e.tipo]] });
      if (!abre && nova && nova.number) await gh(fetcher, token, "PATCH", `/repos/${repo}/issues/${nova.number}`, { state: "closed" });
    }
    feitos++;
  }
  return feitos;
}

async function handler(req, res) {
  if (req.method !== "POST") { res.status(405).json({ erro: "use POST" }); return; }
  let corpo = req.body;
  try { if (typeof corpo === "string") corpo = JSON.parse(corpo); } catch { corpo = null; }
  if (JSON.stringify(corpo || {}).length > 64000) { res.status(413).json({ erro: "grande demais" }); return; }
  if (corpo && corpo.site2) { res.status(200).json({ ok: 1 }); return; }  // campo escondido do formulário: só robô preenche
  const p = valida(corpo);
  if (!p) { res.status(400).json({ erro: "formato" }); return; }
  try { const n = await registra(p); res.status(200).json({ ok: n }); }
  catch (e) { if (e.cheio) { res.status(429).json({ erro: "muitos relatos hoje" }); return; } console.error(e.message); res.status(502).json({ erro: "não consegui registrar agora" }); }
}

module.exports = handler;
module.exports.valida = valida;
module.exports.registra = registra;
module.exports.titulo = titulo;
module.exports.semSucesso = semSucesso;
module.exports.texto = texto;
