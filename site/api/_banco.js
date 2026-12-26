// O que a conta e a telemetria dividem: o banco (Upstash Redis, pela API REST) e o limite de pedidos. Arquivo com _ na frente não vira endereço na Vercel.
const { createHmac } = require("node:crypto");

function upstash(url, token, fetcher) {
  return async (...comando) => {
    const r = await fetcher(url, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, body: JSON.stringify(comando) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.error) throw new Error(`banco ${comando[0]}: ${r.status} ${String(j.error || "").slice(0, 120)}`);
    return j.result;
  };
}

// true se passou do limite. A contagem some sozinha depois de "seg" segundos
// quem já passou fica lembrado aqui por meio minuto: insistir não gasta mais nada do banco, que é de todo mundo
const barrados = new WeakMap();
async function passou(db, chave, max, seg) {
  let m = barrados.get(db); if (!m) barrados.set(db, (m = new Map())); const a = (db.agora || Date.now)(); if (m.get(chave) > a) return true;
  await db("SET", chave, 0, "EX", seg, "NX"); if (await db("INCR", chave) <= max) return false;
  if (m.size > 5000) m.clear(); m.set(chave, a + Math.min(30, seg) * 1000); return true;
}

// um provedor entrega bilhões de endereços IPv6 pra mesma casa: conta a rede (/64), não o endereço
function rede(ip) {
  if (!ip.includes(":")) return ip;
  const v4 = ip.match(/(\d+\.\d+\.\d+\.\d+)$/); if (v4) return v4[1];
  const [a, b = ""] = ip.toLowerCase().split("::"), x = a ? a.split(":") : [], y = b ? b.split(":") : [];
  return [...x, ...(ip.includes("::") ? Array(Math.max(0, 8 - x.length - y.length)).fill("0") : []), ...y].slice(0, 4).map((g) => g.replace(/^0+(?=.)/, "")).join(":");
}
// quem está pedindo, embaralhado com um segredo que não fica no banco (só com o sha dava pra testar todos os endereços e descobrir)
const deQuem = (req, segredo) => createHmac("sha256", segredo || "local").update("ip\n" + (rede(String(req.headers["x-forwarded-for"] || "").split(",")[0].trim()) || "?")).digest("hex").slice(0, 24);

module.exports = { upstash, passou, rede, deQuem };
