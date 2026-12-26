// A ponte entre o Jarvis e o catálogo aberto de skills (skills.sh). O skills.sh pede uma credencial que só um projeto da Vercel tem, então a busca passa por aqui.
// Daqui só sai a palavra procurada ou o nome da skill: nada de quem está pedindo vai pra lá, e nada fica guardado além do cache das respostas.
//   GET /api/catalogo?q=write+resume      -> { itens: [{ id, nome, autor, vezes, descricao, licenca, programas, letras }] }
//   GET /api/catalogo?id=dono/repo/skill  -> { id, nome, descricao, licenca, vezes, url, arquivos: [{ nome, texto }], auditorias: [{ quem, nota, risco, resumo }] }

const { upstash, passou, deQuem } = require("./_banco.js");

const BASE = "https://skills.sh/api/v1/skills", ID = /^[\w.-]{1,100}(?:\/[\w.-]{1,100}){1,2}$/;
const POR_MINUTO = 60, QUANTAS = 18, MAX_ARQUIVOS = 60, MAX_LETRAS = 900_000, UM_DIA = 86_400_000, NO_CACHE = 400;
const PROGRAMA = /\.(?:py|js|mjs|cjs|ts|sh|ps1|bat|cmd|exe|vbs|dll|rb|go|rs)$/i;
const valido = (id) => ID.test(id || "") && !id.split("/").some((p) => /^\.+$/.test(p));  // "a/../b" sairia do catálogo
const corta = (t, n) => String(t == null ? "" : t).slice(0, n), umaLinha = (t, n) => corta(String(t == null ? "" : t).replace(/\s+/g, " ").trim(), n);

/** O cabeçalho do SKILL.md: name, description e license, inclusive descrição em várias linhas. */
function cabecalho(texto) {
  const m = /^\uFEFF?---\r?\n([\s\S]*?)\r?\n---/.exec(texto || ""), saida = {}; if (!m) return saida;
  let k = null;
  for (const l of m[1].split(/\r?\n/)) {
    const x = /^([A-Za-z][\w-]*):\s*(.*)$/.exec(l);
    if (x) { k = x[1].toLowerCase(); const v = x[2].trim(); saida[k] = /^[>|][+-]?$/.test(v) ? "" : v.replace(/^(["'])([\s\S]*)\1$/, "$2"); }
    else if (k && l.trim()) saida[k] = (saida[k] + " " + l.trim().replace(/^- /, "")).trim();
  }
  return saida;
}
/** Tem skill publicada com a descrição vazia ou só um ">": aí vale o primeiro parágrafo do texto. */
function descreve(c, texto) {
  if (String(c.description || "").trim().length >= 12) return c.description;
  const p = String(texto || "").replace(/^\uFEFF?---\r?\n[\s\S]*?\r?\n---/, "").split(/\r?\n\s*\r?\n/).map((x) => x.trim()).find((x) => x.length > 30 && !/^[#`|<>*-]/.test(x));
  return p || c.description || "";
}
/** A skill manda usar programa, conta ou servidor de fora? Quem só segue o texto não tem isso. */
const DE_FORA = /(?:\b|_)api[_ -]?key\b|\bnpx |\bnpm i(?:nstall)? |\bpip3? install|\buvx? |\bbrew install|\bcurl -|\bmcp (?:server|tool)|\bCLI\b/i;
const doSkill = (arqs) => arqs.find((f) => String(f.path).toLowerCase() === "skill.md");

function monta({ busca = fetch, banco = null, segredo = "", agora = Date.now } = {}) {
  const cache = new Map();
  const guarda = (k, v) => { if (cache.size >= NO_CACHE) cache.delete(cache.keys().next().value); cache.set(k, { v, ate: agora() + UM_DIA / 4 }); return v; };
  async function pega(rota, chave) {
    const c = cache.get(rota); if (c && c.ate > agora()) return c.v;
    const r = await busca(BASE + rota, { headers: { Authorization: `Bearer ${chave}` }, signal: AbortSignal.timeout(12_000) });
    if (r.status === 404) return guarda(rota, null);
    if (!r.ok) throw new Error(`skills.sh ${r.status}`);
    return guarda(rota, await r.json());
  }
  const caminho = (id) => "/" + id.split("/").map(encodeURIComponent).join("/");
  function resumo(s, d) {
    const arqs = (d && d.files) || [], sk = doSkill(arqs), c = cabecalho(sk && sk.contents);
    return sk ? { id: s.id, nome: umaLinha(c.name || s.name, 80), autor: umaLinha(s.source, 100), vezes: Number(s.installs) || 0, descricao: umaLinha(descreve(c, sk.contents), 400), licenca: umaLinha(c.license, 80), programas: arqs.filter((f) => PROGRAMA.test(f.path)).length, fora: DE_FORA.test(sk.contents), letras: sk.contents.length } : null;
  }
  async function procura(q, chave) {
    const d = await pega("/search?limit=40&q=" + encodeURIComponent(q), chave), vistos = new Set();
    const ls = ((d && d.data) || []).filter((s) => valido(s.id) && !s.isDuplicate && !vistos.has(s.slug) && vistos.add(s.slug)).slice(0, QUANTAS);
    const ds = await Promise.all(ls.map((s) => pega(caminho(s.id), chave).catch(() => null)));
    return { itens: ls.map((s, i) => resumo(s, ds[i])).filter(Boolean) };
  }
  async function abre(id, chave) {
    const [d, a] = await Promise.all([pega(caminho(id), chave), pega("/audit" + caminho(id), chave).catch(() => null)]); if (!d || !d.files) return null;
    let resta = MAX_LETRAS; const arquivos = [];
    for (const f of [...d.files].sort((x, y) => (doSkill([y]) ? 1 : 0) - (doSkill([x]) ? 1 : 0)).slice(0, MAX_ARQUIVOS)) { const t = String(f.contents || ""); if (t.length > resta) continue; resta -= t.length; arquivos.push({ nome: corta(f.path, 200), texto: t }); }
    const r = resumo({ id, name: d.slug, source: d.source, installs: d.installs }, d); if (!r) return null;
    return { ...r, url: "https://www.skills.sh" + caminho(id), cortou: arquivos.length < d.files.length, arquivos, auditorias: ((a && a.audits) || []).slice(0, 6).map((x) => ({ quem: umaLinha(x.provider, 60), nota: ["pass", "warn", "fail"].includes(x.status) ? x.status : "warn", risco: umaLinha(x.riskLevel, 12), resumo: umaLinha(x.summary, 400) })) };
  }
  return async function handler(req, res) {
    if (req.method !== "GET") { res.status(405).json({ erro: "use GET" }); return; }
    const q = umaLinha((req.query || {}).q, 80), id = corta((req.query || {}).id, 320);
    if (id ? !valido(id) : q.length < 2) { res.status(400).json({ erro: "formato" }); return; }
    const chave = req.headers["x-vercel-oidc-token"];
    if (!chave) { res.status(503).json({ erro: "catálogo desligado" }); return; }
    if (banco) { let demais = false; try { demais = await passou(banco, "c:p:" + deQuem(req, segredo), POR_MINUTO, 60); } catch (e) { console.error(e.message); } if (demais) { res.status(429).json({ erro: "muitas buscas em um minuto" }); return; } }
    try {
      const r = id ? await abre(id, chave) : await procura(q, chave);
      if (!r) { res.status(404).json({ erro: "essa skill saiu do catálogo" }); return; }
      res.setHeader("Cache-Control", "public, max-age=0, s-maxage=21600, stale-while-revalidate=86400"); res.status(200).json(r);
    } catch (e) { console.error(e.message); res.status(502).json({ erro: "o catálogo não respondeu" }); }
  };
}

let pronto;
module.exports = (req, res) => {
  const v = (k) => String(process.env[k] || "").trim();
  pronto = pronto || monta({ banco: v("KV_REST_API_URL") && v("KV_REST_API_TOKEN") ? upstash(v("KV_REST_API_URL"), v("KV_REST_API_TOKEN"), fetch) : null, segredo: v("KV_REST_API_TOKEN") }); return pronto(req, res);
};
module.exports.monta = monta;
module.exports.cabecalho = cabecalho;
module.exports.descreve = descreve;
