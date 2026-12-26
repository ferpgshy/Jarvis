// A ponte do chat no site: leva pedaços fechados do navegador da pessoa até o PC dela, e de volta. O que passa aqui já vem cifrado de ponta a ponta
// (as chaves só existem no navegador e no PC): nem o site nem o banco conseguem ler. Nada é guardado, só entregue a quem está ouvindo na hora.
// Os dois lados ouvem direto do banco, com uma chave que só sabe ouvir e só em canal com nome impossível de adivinhar. Quem fala passa por aqui, com um bilhete curto.
// PONTE_DESLIGADA=1 na Vercel desliga tudo. Cada pedaço é testado em tests/ponte.test.js.
const { createHmac, createHash, createCipheriv, createDecipheriv, randomBytes } = require("node:crypto");
const { upstash, passou, deQuem } = require("../_banco.js"), quem = require("../_quem.js");

const SITE = "https://ei-jarvis.vercel.app", USUARIO = "jv-ouve";
const VALE = { p: 1800, n: 900 }, RETORNO = 12 * 3600, CHAVE = 20 * 86400;  // segundos
const MAIOR = 700_000, PEDACOS = 64, RAJADA = 40, POR_SEGUNDO = 6;
const TETO = { comandos: 12_000, bytes: 150e6 }, LOTE = 25;  // por dia: a ponte nunca gasta o que a conta e o resto do site precisam
// quanto uma conta, ou uma internet, pode usar do dia. Com o dia vazio, bastante; enchendo, cada vez menos: quem exagera para primeiro e não deixa os outros sem
const FATIA = (dia) => (dia < 0.4 ? 0.4 : dia < 0.7 ? 0.15 : 0.06);

class Recusa extends Error { constructor(status, erro) { super(erro); this.status = status; this.erro = erro; } }
const solto = (n) => randomBytes(n).toString("base64url");

function monta({ env = process.env, fetcher = fetch, banco, site = SITE, agora = Date.now } = {}) {
  const v = (n) => String(env[n] || "").trim(), url = v("KV_REST_API_URL").replace(/\/+$/, ""), raiz = v("KV_REST_API_TOKEN");
  const db = banco || (url && raiz ? upstash(url, raiz, fetcher) : null), hmac = (para, t) => createHmac("sha256", "ponte\n" + para + "\n" + (raiz || "local")).update(t).digest("base64url");

  // ---- bilhete: quem é, pra onde pode falar e até quando. Fechado com a chave do site: confere sem ida ao banco, e quem carrega não lê o nome do canal que está dentro
  const cofre = createHash("sha256").update("ponte-bilhete\n" + (raiz || "local")).digest();
  const assina = (tipo, d) => { const iv = randomBytes(12), k = createCipheriv("aes-256-gcm", cofre, iv).setAAD(Buffer.from(tipo)); return Buffer.concat([iv, k.update(JSON.stringify(d)), k.final(), k.getAuthTag()]).toString("base64url"); };
  function abre(tipo, t, folga = 0) {
    let d; try { if (!/^[\w-]{40,1200}$/.test(t)) throw 0; const b = Buffer.from(t, "base64url"); if (b.toString("base64url") !== t) throw 0; const k = createDecipheriv("aes-256-gcm", cofre, b.subarray(0, 12), { authTagLength: 16 }).setAAD(Buffer.from(tipo)); k.setAuthTag(b.subarray(-16)); d = JSON.parse(Buffer.concat([k.update(b.subarray(12, -16)), k.final()])); } catch { throw new Recusa(401, "bilhete"); }
    if (d.e + folga < agora() / 1000) throw new Recusa(401, "venceu"); return d;
  }
  const ate = (seg) => Math.floor(agora() / 1000) + seg, canalPC = (s) => `jv:p:${hmac("canal", s)}`;

  // ---- a chave que só ouve: uma pra todos, trocada sozinha de tempos em tempos
  let ouve = null, ouveAte = 0;
  async function ouvinte() {
    if (ouve && ouveAte > agora()) return ouve;
    for (let i = 0; i < 12; i++) {
      const t = await db("GET", "b:o"); if (t) { ouve = t; ouveAte = agora() + 300_000; return t; }
      if (await db("SET", "b:ol", 1, "EX", 20, "NX")) {
        const senha = await db("ACL", "GENTOKEN", USUARIO);
        await db("ACL", "SETUSER", USUARIO, "reset", "on", ">" + senha, "resetkeys", "resetchannels", "&jv:*", "-@all", "+subscribe");
        const novo = await db("ACL", "RESTTOKEN", USUARIO, senha); await db("SET", "b:o", novo, "EX", CHAVE); await db("DEL", "b:ol"); continue;
      }
      await new Promise((f) => setTimeout(f, 250));
    }
    throw new Recusa(503, "falhou");
  }

  // ---- quanto já foi hoje. Soma na memória e só vai ao banco de vez em quando: contar cada pedaço custaria o dobro
  let doDia = 0;
  const soma = new Map(), baldes = new Map(), dia = () => new Date(agora()).toISOString().slice(0, 10);
  async function gasta(chave, teto, comandos, bytes, ja) {
    const k = `${chave}:${dia()}`, x = soma.get(k) || { c: 0, b: 0, tc: 0, tb: 0 }; soma.set(k, x); x.c += comandos; x.b += bytes;
    if (x.c >= LOTE || x.b > 4e6 || ja && !x.viu) {
      x.viu = true;
      const [c, b] = [x.c, x.b]; x.c = x.b = 0; x.tc = Number(await db("HINCRBY", k, "c", c)); if (x.tc === c) await db("EXPIRE", k, 2 * 86400); if (b) x.tb = Number(await db("HINCRBY", k, "b", Math.round(b)));
      if (soma.size > 500) for (const y of soma.keys()) if (!y.endsWith(dia()) || soma.size > 2000) soma.delete(y);
    }
    const parte = Math.max((x.tc + x.c) / teto.comandos, (x.tb + x.b) / teto.bytes); if (chave === "b:d") doDia = parte; if (parte >= 1) throw new Recusa(429, chave === "b:d" ? "cheio" : "cheio-conta"); return parte;
  }
  /** O gasto de uma conta e da internet de onde ela vem, antes de contar no dia de todos */
  async function doBolso(u, ip, comandos, bytes) { const f = FATIA(doDia); for (const [k, x] of [["b:u:" + u, 1], ["b:i:" + ip, 1.5]]) await gasta(k, { comandos: TETO.comandos * f * x, bytes: TETO.bytes * f * x }, comandos, bytes, true); }
  /** ms entre um pedaço e outro: quanto mais cheio o dia, mais devagar a resposta chega, em vez de parar */
  const ritmo = (parte) => (parte < 0.4 ? 550 : parte < 0.7 ? 1000 : parte < 0.9 ? 1800 : 3500);
  function balde(k) {
    const t = agora() / 1000, x = baldes.get(k) || { n: RAJADA, t }; x.n = Math.min(RAJADA, x.n + (t - x.t) * POR_SEGUNDO); x.t = t; baldes.set(k, x);
    if (baldes.size > 5000) baldes.clear(); if (x.n < 1) throw new Recusa(429, "devagar"); x.n--;
  }
  // segredo ou sessão que não existe: cada tentativa custa conta do banco, que é de todo mundo. Uma internet tem um tanto por dia pra errar
  const maus = new Map();
  function jaErrou(ip) { if (maus.get(ip) > agora()) throw new Recusa(429, "muitas"); }
  async function errou(ip) { if (await passou(db, `b:l:f:${ip}`, 600, 86400)) { if (maus.size > 5000) maus.clear(); maus.set(ip, agora() + 3600_000); throw new Recusa(429, "muitas"); } throw new Recusa(401, "entre"); }
  async function limite(chave, max, seg) { if (await passou(db, `b:l:${chave}`, max, seg)) throw new Recusa(429, "muitas"); }

  const POST = {
    // ---- o PC: pega a chave de ouvir, o canal dele e o bilhete pra responder
    async pc(req, res) {
      if (req.headers.origin) throw new Recusa(403, "origem"); if (!quem.segredoPC(req)) throw new Recusa(401, "entre"); const ip = deQuem(req, raiz); balde("i" + ip); jaErrou(ip);
      await limite(`pi:${ip}`, 400, 3600); const x = await quem.doPC(db, req); if (!x) await errou(ip);
      await limite(`p:${x.s}`, 120, 3600); await doBolso(x.u.id, ip, 8, 0); const c = canalPC(x.s), parte = await gasta("b:d", TETO, 8, 0, true);
      res.status(200).json({ banco: url, chave: await ouvinte(), canal: c, pc: x.p.id, nome: x.p.nome, bilhete: assina("fala", { d: "p", c, u: x.u.id, e: ate(VALE.p) }), vale: VALE.p, ritmo: ritmo(parte) });
    },
    // ---- o navegador: só quem entrou na conta, e só pros PCs dela
    async abre(req, res, c) {
      const ip = deQuem(req, raiz); balde("i" + ip); if (!quem.temSessao(req)) throw new Recusa(401, "entre"); jaErrou(ip);
      await limite(`ni:${ip}`, 600, 3600); const x = await quem.sessao(db, req); if (!x) await errou(ip);
      await limite(`n:${x.u.id}`, 240, 3600); await doBolso(x.u.id, ip, 8, 0); const parte = await gasta("b:d", TETO, 8, 0, true);
      let alvo = null; for (const s of (await db("SMEMBERS", `c:up:${x.u.id}`)) || []) { const p = await quem.pc(db, s); if (p && p.u === x.u.id && p.id === c.pc) { alvo = s; break; } }
      if (!alvo) throw new Recusa(404, "pc"); const para = canalPC(alvo); let canal = `jv:n:${solto(24)}`;
      if (c.antes) { try { const a = abre("fala", c.antes, RETORNO); if (a.d === "n" && a.u === x.u.id && a.c === para) canal = a.de; } catch { /* bilhete velho demais: canal novo */ } }
      res.status(200).json({ banco: url, chave: await ouvinte(), canal, bilhete: assina("fala", { d: "n", c: para, de: canal, u: x.u.id, e: ate(VALE.n) }), vale: VALE.n, ritmo: ritmo(parte) });
    },
    // ---- o PC mede a internet dele: manda 1 MB e recebe até 2. Nada é olhado nem guardado
    async mede(req, res, c) {
      if (req.headers.origin) throw new Recusa(403, "origem"); const s = quem.segredoPC(req); if (!s) throw new Recusa(401, "entre"); const ip = deQuem(req, raiz); balde("i" + ip);
      if (Number(c.n) > 0) { jaErrou(ip); await limite(`mi:${ip}`, 60, 3600); if (!await quem.doPC(db, req)) await errou(ip); await limite(`m:${s}`, 12, 3600); }
      res.setHeader("Content-Type", "application/octet-stream"); res.status(200).end(Number(c.n) > 0 ? randomBytes(2_000_000) : "");
    },
    // ---- entrega. n = quantos estavam ouvindo: 0 quer dizer que o outro lado está desligado
    async manda(req, res, c, tam) {
      const b = abre("fala", c.b), doPc = b.d === "p"; if (doPc ? req.headers.origin : req.headers.origin !== site) throw new Recusa(403, "origem");
      if (!Array.isArray(c.q) || !c.q.length || c.q.length > PEDACOS || c.q.some((x) => !x || typeof x !== "object" || Array.isArray(x))) throw new Recusa(400, "formato");
      let canal = b.c, leva = { v: 1, de: null, f: c.q };
      if (doPc) { const r = abre("retorno", c.p); if (r.c !== b.c) throw new Recusa(403, "canal"); canal = r.r; delete leva.de; } else leva.de = assina("retorno", { r: b.de, c: b.c, e: ate(RETORNO) });
      balde(doPc ? "p" + canal : "n" + b.de); const t = tam * 2; await doBolso(b.u, deQuem(req, raiz), 1, t); const parte = await gasta("b:d", TETO, 1.25, t);
      res.status(200).json({ n: Number(await db("PUBLISH", canal, JSON.stringify(leva))), ritmo: ritmo(parte) });
    },
  };

  return async function handler(req, res) {
    res.setHeader("Cache-Control", "no-store"); res.setHeader("Referrer-Policy", "no-referrer"); const acao = String((req.query || {}).acao || "");
    try {
      if (req.method !== "POST" || !Object.hasOwn(POST, acao)) throw new Recusa(404, "nada");
      if (!db || v("PONTE_DESLIGADA")) throw new Recusa(503, "desligado");
      if (acao === "abre" && req.headers.origin !== site) throw new Recusa(403, "origem");
      if (acao === "mede") return await POST.mede(req, res, { n: (req.query || {}).n });
      if (!/^application\/json\b/i.test(String(req.headers["content-type"] || ""))) throw new Recusa(415, "formato");
      let c = req.body; if (typeof c === "string") { try { c = JSON.parse(c); } catch { c = null; } }
      const tam = c && typeof c === "object" ? JSON.stringify(c).length : 0; if (!tam || Array.isArray(c)) throw new Recusa(400, "formato"); if (tam > (acao === "manda" ? MAIOR : 3000)) throw new Recusa(413, "grande");
      await POST[acao](req, res, c, tam);
    } catch (e) {
      if (!(e instanceof Recusa)) console.error("ponte:", acao, String(e.message).slice(0, 160));  // nunca o que passou por aqui
      res.status(e instanceof Recusa ? e.status : 502).json({ erro: e instanceof Recusa ? e.erro : "falhou" });
    }
  };
}

let pronto;
module.exports = (req, res) => (pronto = pronto || monta())(req, res);
module.exports.monta = monta;
