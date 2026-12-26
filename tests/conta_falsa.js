// Banco na memória e Discord/Google de mentira pra testar a conta e a ponte do chat sem internet.
// Rodando direto (node tests/conta_falsa.js) abre o site em http://localhost:8140 com o login funcionando de mentira. /falso-pc?s=<segredo>&nome=<nome> liga um PC na conta que entrou.
const fs = require("node:fs"), path = require("node:path"), http = require("node:http"), { createHash } = require("node:crypto");
const { monta, MEIOS } = require("../site/api/conta/[acao].js");

function memoria() {
  const m = new Map(), fim = new Map(), agora = { ms: 0 }, ouvem = new Map(), t = () => Date.now() + agora.ms;
  const vivo = (k) => { if (fim.has(k) && fim.get(k) <= t()) { m.delete(k); fim.delete(k); } return m.has(k); };
  const db = async (c, k, ...a) => {
    if ([c, k, ...a].some((x) => x === undefined)) throw new Error("comando com undefined: " + c);
    const tem = vivo(k);
    switch (c) {
      case "GET": return tem ? m.get(k) : null;
      case "SET": if ((a.includes("NX") && tem) || (a.includes("XX") && !tem)) return null; m.set(k, String(a[0])); fim.delete(k); if (a.includes("EX")) fim.set(k, t() + a[a.indexOf("EX") + 1] * 1000); return "OK";
      case "INCR": m.set(k, String(Number(tem ? m.get(k) : 0) + 1)); return Number(m.get(k));
      case "DEL": return [k, ...a].filter((x) => { const h = vivo(x); m.delete(x); fim.delete(x); return h; }).length;
      case "SADD": if (!tem) m.set(k, new Set()); a.forEach((x) => m.get(k).add(x)); return a.length;
      case "SREM": if (tem) a.forEach((x) => m.get(k).delete(x)); return a.length;
      case "SMEMBERS": return tem ? [...m.get(k)] : [];
      case "HINCRBY": if (!tem) m.set(k, {}); m.get(k)[a[0]] = (m.get(k)[a[0]] || 0) + Number(a[1]); return m.get(k)[a[0]];
      case "ACL": if (k === "GENTOKEN") return "senha-" + m.size; if (k === "SETUSER") { m.set("acl:" + a[0], a.slice(1)); return "OK"; } if (k === "RESTTOKEN") return "so-ouve"; break;
      case "PUBLISH": { const l = [...(ouvem.get(k) || [])]; l.forEach((f) => f(a[0])); return l.length; }
      case "EXPIRE": if (tem) fim.set(k, t() + a[0] * 1000); return tem ? 1 : 0;
    }
    throw new Error("comando que o banco falso não conhece: " + c);
  };
  db.agora = t;
  const escuta = (canal, f) => { if (!ouvem.has(canal)) ouvem.set(canal, new Set()); ouvem.get(canal).add(f); return () => { ouvem.get(canal).delete(f); if (!ouvem.get(canal).size) ouvem.delete(canal); }; };
  return { db, m, escuta, ouvem, passa: (seg) => { agora.ms += seg * 1000; } };
}

const ENV = { KV_REST_API_TOKEN: "token-falso", DISCORD_LOGIN_ID: "id-d", DISCORD_LOGIN_SEGREDO: "seg-d", GOOGLE_LOGIN_ID: "id-g", GOOGLE_LOGIN_SEGREDO: "seg-g", CONTA_EMAIL_CHAVE: "re_falsa", CONTA_EMAIL_DE: "Jarvis <oi@exemplo.com>" };

// confere o que o Discord e o Google conferem: código de uma vez só, segredo, endereço de volta e a prova (PKCE)
function provedores() {
  const codigos = new Map(), cartas = [], est = { pessoa: { discord: { id: "111", username: "ana", global_name: "Ana", email: "ana@exemplo.com", verified: true }, google: { sub: "222", given_name: "Ana", email: "ana@exemplo.com", email_verified: true } }, cai: false };
  const resp = (status, j) => ({ ok: status < 300, status, json: async () => j });
  const autoriza = (url) => { const q = new URL(url).searchParams, com = url.startsWith(MEIOS.discord.ir) ? "discord" : "google", code = "cod" + codigos.size; codigos.set(code, { com, desafio: q.get("code_challenge"), volta: q.get("redirect_uri") }); return { code, state: q.get("state"), com, volta: q.get("redirect_uri") }; };
  const fetcher = async (url, o = {}) => {
    if (est.cai) throw new Error("sem rede");
    if (url === "https://api.resend.com/emails") { cartas.push(JSON.parse(o.body)); return resp(200, { id: "1" }); }
    const com = Object.keys(MEIOS).find((k) => [MEIOS[k].troca, MEIOS[k].quem].includes(url));
    if (url === MEIOS[com].troca) {
      const b = new URLSearchParams(o.body), c = codigos.get(b.get("code")); codigos.delete(b.get("code"));
      const bom = c && c.com === com && c.volta === b.get("redirect_uri") && b.get("client_secret") === (com === "discord" ? "seg-d" : "seg-g") && createHash("sha256").update(b.get("code_verifier")).digest("base64url") === c.desafio;
      return bom ? resp(200, { access_token: "acesso-" + com }) : resp(400, { error: "invalid_grant" });
    }
    return o.headers.Authorization === "Bearer acesso-" + com ? resp(200, est.pessoa[com]) : resp(401, {});
  };
  return { fetcher, autoriza, cartas, est };
}
module.exports = { memoria, provedores, ENV };

if (require.main === module) {
  const PORTA = Number(process.argv[3]) || 8140, site = `http://localhost:${PORTA}`, raiz = path.join(__dirname, "..", "site"), P = provedores(), B = memoria();
  const so = process.argv[2], env = so === "vazio" ? {} : so === "sem-email" ? { ...ENV, CONTA_EMAIL_CHAVE: "" } : ENV;
  const h = monta({ env, banco: so === "vazio" ? undefined : B.db, fetcher: P.fetcher, site });
  const ponte = require("../site/api/ponte/[acao].js").monta({ env: { ...env, KV_REST_API_URL: site + "/banco" }, banco: B.db, site }), { sha } = require("../site/api/_quem.js"), atraso = Number(process.env.ATRASO) || 0; let somem = 0;
  const TIPO = { ".svg": "image/svg+xml", ".json": "application/json", ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".webp": "image/webp", ".png": "image/png", ".ico": "image/x-icon", ".jpg": "image/jpeg", ".mp4": "video/mp4", ".wav": "audio/wav" };
  const CAB = JSON.parse(fs.readFileSync(path.join(raiz, "vercel.json"), "utf8")).headers.map((x) => ({ vale: new RegExp("^" + x.source + "$"), h: x.headers }));  // os mesmos do ar
  http.createServer(async (req, res) => {
    const u = new URL(req.url, site), api = u.pathname.match(/^\/api\/(conta|ponte)\/([\w-]+)$/), sub = u.pathname.match(/^\/banco\/subscribe\/(jv:[pn]:[\w-]+)$/);
    for (const x of CAB) if (x.vale.test(u.pathname)) for (const { key, value } of x.h) res.setHeader(key, value.replace(/https:\/\/[\w-]+\.upstash\.io/g, "'self'"));
    if (sub) {
      if (req.headers.authorization !== "Bearer so-ouve") { res.writeHead(401); return res.end(); }
      res.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store" }); res.write(`data: subscribe,${sub[1]},1\n\n`);
      const solta = B.escuta(sub[1], (t) => setTimeout(() => { if (somem > 0) { somem--; return; } res.write(`data: message,${sub[1]},${t}\n\n`); }, atraso)); req.on("close", solta); return;
    }
    if (u.pathname === "/falso-pc") { const id = [...B.m.keys()].find((k) => k.startsWith("c:u:"))?.slice(4), s = sha(u.searchParams.get("s")); if (!id) { res.writeHead(409); return res.end("ninguem entrou ainda"); } await B.db("SET", "c:pc:" + s, JSON.stringify({ id: sha("id" + s).slice(0, 12), nome: u.searchParams.get("nome") || "PC-DA-ANA", u: id, desde: new Date().toISOString() })); await B.db("SADD", "c:up:" + id, s); res.writeHead(200); return res.end("ok"); }
    if (u.pathname === "/falso-some") { somem = Number(u.searchParams.get("n")) || 0; res.writeHead(200); return res.end("ok"); }
    if (u.pathname === "/falso") { const v = P.autoriza(u.searchParams.get("url")), nao = `${v.volta}?error=access_denied&state=${v.state}`; res.writeHead(200, { "content-type": TIPO[".html"] }); return res.end(`<meta name=viewport content="width=device-width"><body style="font:18px system-ui;padding:40px"><h1>${v.com} de mentira</h1><p><a id=sim href="${v.volta}?code=${v.code}&state=${v.state}">Autorizar</a></p><p><a id=nao href="${nao}">Cancelar</a></p>`); }
    if (u.pathname === "/cartas") { res.writeHead(200, { "content-type": "application/json" }); return res.end(JSON.stringify(P.cartas)); }
    if (api) {
      let c = ""; for await (const p of req) c += p;
      req.query = { ...Object.fromEntries(u.searchParams), acao: api[2] }; req.body = c;
      const poe = res.setHeader.bind(res);
      res.setHeader = (n, v) => poe(n, n === "Location" && !v.startsWith(site) ? `/falso?url=${encodeURIComponent(v)}` : v);
      res.status = (s) => { res.statusCode = s; return res; }; res.json = (j) => { poe("content-type", "application/json"); res.end(JSON.stringify(j)); };
      return (api[1] === "ponte" ? ponte : h)(req, res);
    }
    let f = path.join(raiz, decodeURIComponent(u.pathname)); if (!f.startsWith(raiz)) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
    if (!fs.existsSync(f)) { res.writeHead(404, { "content-type": TIPO[".html"] }); return res.end(fs.readFileSync(path.join(raiz, "404.html"))); }
    res.writeHead(200, { "content-type": TIPO[path.extname(f)] || "application/octet-stream", "cache-control": "no-store" }); fs.createReadStream(f).pipe(res);
  }).listen(PORTA, "127.0.0.1", () => console.log("no ar em " + site));
}
