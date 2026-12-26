// Quem está pedindo: a pessoa que entrou no site (cookie) ou um PC ligado à conta dela (segredo do launcher). A conta e a ponte usam a mesma conferência.
const { createHash } = require("node:crypto");
const C_SESSAO = "__Host-jv";

const sha = (t) => createHash("sha256").update(String(t)).digest("hex");
const leCookie = (req, nome) => { for (const p of String(req.headers.cookie || "").split(";")) { const i = p.indexOf("="); if (i > 0 && p.slice(0, i).trim() === nome) return p.slice(i + 1).trim(); } return ""; };
const le = async (db, k) => { const t = await db("GET", k); return t ? JSON.parse(t) : null; };
const conta = (db, id) => (id ? le(db, `c:u:${id}`) : null);
const pc = (db, s) => (s ? le(db, `c:pc:${s}`) : null);
/** -> { u: a conta, s: a sessão embaralhada } ou null */
async function sessao(db, req) {
  const t = leCookie(req, C_SESSAO), u = db && /^[\w-]{43}$/.test(t) ? await conta(db, await db("GET", `c:s:${sha(t)}`)) : null;
  return u ? { u, s: sha(t) } : null;
}
/** Tem cara de quem entrou? Sem isso nem vale perguntar ao banco */
const temSessao = (req) => /^[\w-]{43}$/.test(leCookie(req, C_SESSAO));
/** O segredo que o PC mandou, embaralhado como está no banco. "" se não veio direito */
const segredoPC = (req) => { const m = /^Bearer ([\w-]{43})$/.exec(String(req.headers.authorization || "")); return m ? sha(m[1]) : ""; };
/** -> { p: o PC, u: a conta dele, s } ou null */
async function doPC(db, req) { const s = segredoPC(req), p = await pc(db, s), u = p && p.u ? await conta(db, p.u) : null; return u ? { p, u, s } : null; }

module.exports = { C_SESSAO, sha, leCookie, conta, pc, sessao, temSessao, segredoPC, doPC };
