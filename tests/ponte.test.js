// A ponte do chat no site: o que ela entrega, e o que ela recusa a quem tenta abusar. Roda com: node --test tests/ponte.test.js
const { test } = require("node:test"), A = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path");
const { monta } = require("../site/api/ponte/[acao].js"), { sha } = require("../site/api/_quem.js"), { memoria, ENV } = require("./conta_falsa.js"), C = require("../site/app/cifra.js");
const SITE = "https://ei-jarvis.vercel.app", S = (l) => l.repeat(43);
console.error = () => {};

/** Um mundo com duas contas: Ana tem dois PCs, Beto tem um. */
async function mundo(mais = {}) {
  const B = memoria(), env = { ...ENV, KV_REST_API_URL: "https://banco.exemplo", ...mais }, novo = () => monta({ env, banco: B.db, agora: () => Date.now() + B.pulo });
  B.pulo = 0; let h = novo();
  for (const [u, sessao, pcs] of [["ana", "s", ["A", "a"]], ["beto", "t", ["B"]]]) {
    await B.db("SET", "c:u:" + u, JSON.stringify({ id: u, nome: u })); await B.db("SET", "c:s:" + sha(S(sessao)), u);
    for (const p of pcs) { const s = sha(S(p)); await B.db("SET", "c:pc:" + s, JSON.stringify({ u, id: "pc-" + p, nome: "PC-" + p })); await B.db("SADD", "c:up:" + u, s); }
  }
  const pede = async (acao, corpo, { sessao, pc, origem = SITE, ip = "1.1.1.1", metodo = "POST", tipo = "application/json", query = {} } = {}) => {
    const r = { h: {}, status(s) { r.s = s; return r; }, json(j) { r.j = j; return r; }, end(b) { r.b = b; return r; }, setHeader(n, v) { r.h[n] = v; } };
    await h({ method: metodo, query: { ...query, acao }, body: corpo, headers: { "content-type": tipo, "x-forwarded-for": ip, ...(origem && { origin: origem }), ...(sessao && { cookie: "__Host-jv=" + S(sessao) }), ...(pc && { authorization: "Bearer " + S(pc) }) } }, r); return r;
  };
  const M = { B, pede, env, novo: () => { h = novo(); }, pc: (l, o) => pede("pc", { x: 1 }, { pc: l, origem: null, ...o }), abre: (l, pc, o) => pede("abre", { pc, ...o?.corpo }, { sessao: l, ...o }), doPC: (b, p, q, o) => pede("manda", { b, p, q }, { origem: null, ...o }), doNav: (b, q, o) => pede("manda", { b, q }, o) };
  return M;
}
const ligados = async (M) => { const p = (await M.pc("A")).j, n = (await M.abre("s", "pc-A")).j, chegou = [], voltou = []; M.B.escuta(p.canal, (t) => chegou.push(JSON.parse(t))); M.B.escuta(n.canal, (t) => voltou.push(JSON.parse(t))); return { p, n, chegou, voltou }; };

test("o navegador fala com o PC certo e o PC responde só pra ele", async () => {
  const M = await mundo(), { p, n, chegou, voltou } = await ligados(M);
  const r = await M.doNav(n.bilhete, [{ t: "oi", x: "fechado" }]); A.equal(r.s, 200); A.equal(r.j.n, 1); A.equal(chegou.length, 1); A.equal(chegou[0].f[0].x, "fechado");
  const v = await M.doPC(p.bilhete, chegou[0].de, [{ t: "ola" }]); A.equal(v.s, 200); A.equal(v.j.n, 1); A.equal(voltou.length, 1); A.equal("de" in voltou[0], false);
  A.equal(r.h["Cache-Control"], "no-store");
});
test("sem entrar na conta, com sessão inventada ou sem o segredo do PC, não sai nada", async () => {
  const M = await mundo(); A.equal((await M.abre(null, "pc-A")).s, 401); A.equal((await M.abre("z", "pc-A")).s, 401); A.equal((await M.pc(null)).s, 401); A.equal((await M.pc("Z")).s, 401);
  for (const h of ["Bearer curto", "Basic " + S("A"), S("A")]) { const r = { h: {}, status(s) { r.s = s; return r; }, json(j) { r.j = j; }, setHeader() {} }; await monta({ env: M.env, banco: M.B.db })({ method: "POST", query: { acao: "pc" }, body: { x: 1 }, headers: { "content-type": "application/json", authorization: h } }, r); A.equal(r.s, 401, h); }
});
test("o PC de uma conta não existe pra outra, e a resposta é a mesma de um PC inventado", async () => {
  const M = await mundo(), de = await M.abre("t", "pc-A"), nada = await M.abre("t", "pc-nao-existe"); A.equal(de.s, 404); A.deepEqual(de.j, nada.j); for (const pc of [null, {}, [], 1, "", "__proto__"]) A.equal((await M.abre("t", pc)).s, 404);
});
test("cada PC ouve num canal só dele, e cada navegador ganha um canal novo impossível de adivinhar", async () => {
  const M = await mundo(), a = (await M.pc("A")).j, a2 = (await M.pc("a")).j, b = (await M.pc("B")).j; A.equal(new Set([a.canal, a2.canal, b.canal]).size, 3); A.equal((await M.pc("A")).j.canal, a.canal);
  const ns = new Set(); for (let i = 0; i < 20; i++) ns.add((await M.abre("s", "pc-A")).j.canal); A.equal(ns.size, 20); for (const c of [a.canal, ...ns]) A.match(c, /^jv:[pn]:[\w-]{32,43}$/);
  A.ok(![a.canal, a2.canal].some((c) => c.includes("pc-A") || c.includes(sha(S("A")))));
});
test("a chave de ouvir só ouve: nenhum outro comando, nenhuma outra chave, só os canais da ponte", async () => {
  const M = await mundo(); await M.pc("A"); A.deepEqual(M.B.m.get("acl:jv-ouve").filter((x) => !x.startsWith(">")), ["reset", "on", "resetkeys", "resetchannels", "&jv:*", "-@all", "+subscribe"]);
  const j = JSON.stringify((await M.pc("A")).j); A.ok(!j.includes(ENV.KV_REST_API_TOKEN)); A.ok(!j.includes(S("A")));
});
test("bilhete mexido, inventado, de outro tipo ou vencido não vale", async () => {
  const M = await mundo(), { p, n, chegou } = await ligados(M); await M.doNav(n.bilhete, [{ t: "x" }]); const de = chegou[0].de, x = n.bilhete, B = (f) => { const b = Buffer.from(x, "base64url"); return f(b) || b.toString("base64url"); };
  for (let i = 0; i < Buffer.from(x, "base64url").length; i += 7) A.equal((await M.pede("manda", { b: B((b) => { b[i] ^= 1; }), q: [{ t: "x" }] })).s, 401, "mexido em " + i);
  for (const b of [x.slice(0, -1), x + "A", x + "=", x.slice(4), B((b) => b.subarray(0, -1).toString("base64url")), B((b) => b.subarray(0, 28).toString("base64url")), Buffer.from(JSON.stringify({ d: "n", c: p.canal, de: "x", u: "ana", e: 9e12 })).toString("base64url"), de, "", null, 5, {}, "a".repeat(5000)]) A.equal((await M.doNav(b, [{ t: "x" }])).s, 401, String(b).slice(0, 40));
  A.equal((await M.doPC(p.bilhete, n.bilhete, [{ t: "x" }])).s, 401); A.equal((await M.doPC(p.bilhete, undefined, [{ t: "x" }])).s, 401);  // o bilhete de falar não serve de endereço de volta
  M.B.pulo = 901e3; const r = await M.doNav(n.bilhete, [{ t: "x" }]); A.equal(r.s, 401); A.equal(r.j.erro, "venceu"); A.equal((await M.doPC(p.bilhete, de, [{ t: "x" }])).s, 200); M.B.pulo = 1801e3; A.equal((await M.doPC(p.bilhete, de, [{ t: "x" }])).s, 401);
});
test("o bilhete não conta pra quem leva o nome do canal do PC, nem quem é a pessoa", async () => {
  const M = await mundo(), { p, n, chegou } = await ligados(M); await M.doNav(n.bilhete, [{ t: "x" }]);
  for (const b of [n.bilhete, p.bilhete, chegou[0].de]) for (const c of ["utf8", "latin1"]) { const t = Buffer.from(b, "base64url").toString(c); A.ok(!/jv:|ana|"c"|"e"/.test(t)); } A.notEqual((await M.abre("s", "pc-A", { corpo: { antes: n.bilhete } })).j.bilhete, n.bilhete); A.ok(!JSON.stringify(n).includes(p.canal));
});
test("um PC não consegue falar com o navegador de outro PC, nem da mesma conta", async () => {
  const M = await mundo(), { n, chegou } = await ligados(M); await M.doNav(n.bilhete, [{ t: "x" }]);
  for (const l of ["B", "a"]) { const o = (await M.pc(l)).j, r = await M.doPC(o.bilhete, chegou[0].de, [{ t: "x" }]); A.equal(r.s, 403); A.equal(r.j.erro, "canal"); }
});
test("só a página do próprio site fala pelo navegador, e um PC nunca vem com Origin", async () => {
  const M = await mundo(), { p, n, chegou } = await ligados(M); await M.doNav(n.bilhete, [{ t: "x" }]);
  for (const origem of [null, "null", "https://mau.exemplo", "https://ei-jarvis.vercel.app.mau.exemplo", "http://ei-jarvis.vercel.app", "http://127.0.0.1:51359"]) { A.equal((await M.abre("s", "pc-A", { origem })).s, 403, "abre " + origem); A.equal((await M.doNav(n.bilhete, [{ t: "x" }], { origem })).s, 403, "manda " + origem); }
  A.equal((await M.pc("A", { origem: SITE })).s, 403); A.equal((await M.doPC(p.bilhete, chegou[0].de, [{ t: "x" }], { origem: SITE })).s, 403);
  A.equal((await M.pede("abre", "pc=pc-A", { sessao: "s", tipo: "application/x-www-form-urlencoded" })).s, 415); A.equal((await M.pede("abre", { pc: "pc-A" }, { sessao: "s", tipo: "text/plain" })).s, 415);
  const cab = Object.keys((await M.abre("s", "pc-A")).h).map((x) => x.toLowerCase()); A.ok(!cab.some((x) => x.startsWith("access-control")));
});
test("pedido torto não passa, e nada derruba", async () => {
  const M = await mundo(), { n } = await ligados(M);
  for (const q of [undefined, null, {}, "x", [], [1], ["x"], [null], [[1]], Array(65).fill({ t: "x" })]) A.equal((await M.doNav(n.bilhete, q)).s, 400);
  A.equal((await M.doNav(n.bilhete, [{ t: "x", d: "a".repeat(700_001) }])).s, 413); A.equal((await M.pede("abre", { pc: "pc-A", x: "a".repeat(4000) }, { sessao: "s" })).s, 413);
  for (const [a, o] of [["pc", { metodo: "GET" }], ["constructor", {}], ["__proto__", {}], ["", {}], ["subscribe", {}]]) A.equal((await M.pede(a, { x: 1 }, o)).s, 404, a); for (const c of ["{", "[]", "", null, "1"]) A.equal((await M.pede("abre", c, { sessao: "s" })).s, 400);
});
test("rajada para, e volta a andar sozinha", async () => {
  const M = await mundo(), { n } = await ligados(M); let foi = 0, r; do { r = await M.doNav(n.bilhete, [{ t: "x" }]); foi++; } while (r.s === 200 && foi < 100); A.equal(r.s, 429); A.equal(r.j.erro, "devagar"); A.ok(foi >= 38 && foi <= 45, "foram " + foi);
  M.B.pulo += 2000; A.equal((await M.doNav(n.bilhete, [{ t: "x" }])).s, 200);
});
test("uma conta não gasta o dia dos outros, e no fim do dia o resto do site continua de pé", async () => {
  const M = await mundo(), hoje = new Date().toISOString().slice(0, 10), { p, n } = await ligados(M);
  await M.B.db("HINCRBY", "b:u:ana:" + hoje, "c", 4900); M.novo(); const r = await M.abre("s", "pc-A"); A.equal(r.s, 429); A.equal(r.j.erro, "cheio-conta"); A.equal((await M.abre("t", "pc-B")).s, 200);
  await M.B.db("HINCRBY", "b:d:" + hoje, "c", 12_000); M.novo(); let x; for (let i = 0; i < 30 && x?.s !== 429; i++) x = await M.pc("B", { ip: "9.9.9." + i }); A.equal(x.s, 429); A.equal(x.j.erro, "cheio");
  M.B.pulo = 86400e3; M.novo(); A.equal((await M.pc("B")).s, 200); A.ok(p && n);
});
test("quem exagera para primeiro: nem várias contas juntas acabam com o dia dos outros", async () => {
  const M = await mundo(), hoje = new Date().toISOString().slice(0, 10), grande = [{ t: "x", d: "a".repeat(690_000) }];
  for (let k = 0; k < 4; k++) { await M.B.db("SET", "c:u:mau" + k, JSON.stringify({ id: "mau" + k, nome: "x" })); await M.B.db("SET", "c:s:" + sha(S(String(k))), "mau" + k); const s = sha("mau" + k); await M.B.db("SET", "c:pc:" + s, JSON.stringify({ u: "mau" + k, id: "pc-m" + k, nome: "x" })); await M.B.db("SADD", "c:up:mau" + k, s); }
  const gastou = async () => (M.B.m.get("b:d:" + hoje) || {}).b || 0, de = []; for (let k = 0; k < 4; k++) { const ip = "7.7.7." + k, n = (await M.abre(String(k), "pc-m" + k, { ip })).j; if (!n.bilhete) { de.push(-1); continue; } for (let i = 0; i < 200; i++) { M.B.pulo += 200; const r = await M.doNav(n.bilhete, grande, { ip }); if (r.s !== 200) { A.equal(r.j.erro, "cheio-conta"); break; } } de.push(Math.round(await gastou() / 1.5e6)); }
  A.ok(de[0] <= 45 && de[3] <= 90, "uso do dia, em %, depois de cada conta: " + de); M.B.pulo = 0; const p = (await M.pc("A")).j, n = (await M.abre("s", "pc-A")).j; A.ok(p.bilhete && n.bilhete); A.equal((await M.doNav(n.bilhete, [{ t: "x" }])).s, 200);
});
test("trocar de conta na mesma internet não dá mais espaço", async () => {
  const M = await mundo(), hoje = new Date().toISOString().slice(0, 10); let ip; { await M.abre("s", "pc-A"); ip = [...M.B.m.keys()].find((k) => k.startsWith("b:i:")); } A.ok(ip && !ip.includes("1.1.1.1")); await M.B.db("HINCRBY", ip, "c", 7200); M.novo(); A.equal((await M.abre("t", "pc-B")).j.erro, "cheio-conta"); A.equal((await M.abre("t", "pc-B", { ip: "2.2.2.2" })).s, 200); A.ok(hoje);
});
test("insistir sem conta quase não gasta do banco", async () => {
  const M = await mundo(); let n = 0; const db = M.B.db, conta = Object.assign(async (...a) => { n++; return db(...a); }, { agora: db.agora }), h = monta({ env: M.env, banco: conta, agora: () => 1e12 + n * 0 + (tempo += 200) }); let tempo = 0;
  const pede = async (acao, cab, query = {}) => { const r = { status(s) { r.s = s; return r; }, json() { return r; }, end() { return r; }, setHeader() {} }; await h({ method: "POST", query: { acao, ...query }, body: { pc: "x" }, headers: { "content-type": "application/json", "x-forwarded-for": "6.6.6.6", ...cab } }, r); return r.s; };
  for (let i = 0; i < 300; i++) await pede("abre", { origin: SITE }); A.equal(n, 0); for (let i = 0; i < 1000; i++) await pede("mede", { authorization: "Bearer " + String(i).padStart(43, "a") }, { n: 1 }); A.ok(n < 350, "mede: " + n); n = 0; for (let i = 0; i < 2000; i++) await pede("pc", { authorization: "Bearer " + String(i).padStart(43, "a") }); A.ok(n < 2100, "pc: " + n);
  A.ok([...M.B.m.keys()].filter((k) => k.startsWith("b:l:")).length <= 3);
});
test("errar a chave o dia inteiro não gasta o banco de todo mundo, e quem é de verdade noutra internet nem percebe", async () => {
  const M = await mundo(); let n = 0; const t = () => Date.now() + M.B.pulo, db = async (...a) => { n++; return M.B.db(...a); }, h = monta({ env: M.env, banco: Object.assign(db, { agora: t }), agora: t });
  const pede = async (acao, cab) => { const r = { status(s) { r.s = s; return r; }, json(j) { r.j = j; return r; }, setHeader() {} }; await h({ method: "POST", query: { acao }, body: { pc: "x" }, headers: { "content-type": "application/json", "x-forwarded-for": "6.6.6.6", ...cab } }, r); return r; };
  for (let i = 0; i < 20000; i++) { M.B.pulo += 4000; M.B.passa(4); await pede("pc", { authorization: "Bearer " + String(i).padStart(43, "a") }); } A.ok(n < 4500, "no dia: " + n);
  A.equal((await pede("pc", { authorization: "Bearer " + S("A"), "x-forwarded-for": "8.8.8.8" })).s, 200); n = 0; A.equal((await pede("pc", {})).s, 401); A.equal(n, 0);
});
test("só pedir bilhete, sem falar nada, também conta no bolso de quem pede", async () => {
  const M = await mundo(); M.B.pulo = 86400e3 - (Date.now() % 86400e3); M.B.passa(M.B.pulo / 1000); const hoje = new Date(Date.now() + M.B.pulo).toISOString().slice(0, 10), gasto = () => Number((M.B.m.get("b:d:" + hoje) || {}).c || 0); let r;
  for (const [f, seg] of [[() => M.abre("s", "pc-A"), 20], [() => M.pc("A"), 31]]) { for (let i = 0; i < 1100; i++) { M.B.pulo += seg * 1e3; M.B.passa(seg); r = await f(); } A.equal(r.s, 429); A.equal(r.j.erro, "cheio-conta"); }
  A.ok(gasto() > 3000 && gasto() < 0.6 * 12_000, "do dia: " + gasto()); A.equal((await M.pc("B", { ip: "9.9.9.9" })).s, 200);
});
test("a página de um projeto, vista de longe, não alcança a casa da pessoa", () => {
  const py = fs.readFileSync(path.join(__dirname, "..", "previa_longe.py"), "utf8"), linha = JSON.parse(/^PAC = (".*")\r?$/m.exec(py)[1]);
  const nomes = { "exemplo.com": "93.184.216.34", "fingido.com": "192.168.0.1", "outro.com": "10.0.0.5", "eu.com": "127.0.0.1" }, f = new Function("dnsResolve", "isPlainHostName", linha + ";return FindProxyForURL")((h) => nomes[h] || null, (h) => !h.includes("."));
  for (const h of ["localhost", "a1b2.localhost", "127.0.0.1", "exemplo.com", "nao-existe.com", "172.32.0.1", "100.128.0.1", "11.0.0.1"]) A.equal(f("", h), "DIRECT", h);
  for (const h of ["roteador", "tv", "192.168.0.1", "10.1.1.1", "172.16.0.1", "172.31.9.9", "169.254.169.254", "100.64.0.1", "100.127.1.1", "0.0.0.0", "fingido.com", "outro.com", "eu.com"]) A.equal(f("", h), "PROXY 127.0.0.1:9", h);
});
test("quanto mais cheio o dia, mais devagar a resposta anda", async () => {
  const M = await mundo(), hoje = new Date().toISOString().slice(0, 10), ve = async () => { M.novo(); for (let i = 0; i < 3; i++) await M.pc("A"); return (await M.pc("A")).j.ritmo; }, v = [await ve()]; for (const c of [6000, 3000, 2000]) { await M.B.db("HINCRBY", "b:d:" + hoje, "c", c); v.push(await ve()); } A.deepEqual(v, [550, 1000, 1800, 3500]);
});
test("PC desligado da conta: o canal dele não abre mais", async () => {
  const M = await mundo(); A.equal((await M.abre("s", "pc-A")).s, 200); const s = sha(S("A")); await M.B.db("DEL", "c:pc:" + s); await M.B.db("SREM", "c:up:ana", s); A.equal((await M.abre("s", "pc-A")).s, 404); A.equal((await M.pc("A")).s, 401);
});
test("saiu da conta no site: não pega bilhete novo", async () => { const M = await mundo(); await M.B.db("DEL", "c:s:" + sha(S("s"))); A.equal((await M.abre("s", "pc-A")).s, 401); });
test("voltar com o bilhete velho mantém o canal, mas só o da própria pessoa e do mesmo PC", async () => {
  const M = await mundo(), a = (await M.abre("s", "pc-A")).j, de = (l, pc, antes) => M.abre(l, pc, { corpo: { antes } });
  A.equal((await de("s", "pc-A", a.bilhete)).j.canal, a.canal); A.notEqual((await de("s", "pc-a", a.bilhete)).j.canal, a.canal); A.notEqual((await de("t", "pc-B", a.bilhete)).j.canal, a.canal); A.notEqual((await de("s", "pc-A", a.bilhete.slice(0, -2) + "xx")).j.canal, a.canal); A.notEqual((await de("s", "pc-A", (await M.pc("A")).j.bilhete)).j.canal, a.canal);
  M.B.pulo = 13 * 3600e3; A.notEqual((await de("s", "pc-A", a.bilhete)).j.canal, a.canal);
});
test("a chave geral desliga tudo", async () => { const M = await mundo({ PONTE_DESLIGADA: "1" }); for (const r of [await M.pc("A"), await M.abre("s", "pc-A")]) { A.equal(r.s, 503); A.equal(r.j.erro, "desligado"); } });
test("medir a internet: só um PC ligado numa conta baixa, e poucas vezes", async () => {
  const M = await mundo(), mede = (l, n, o) => M.pede("mede", "", { pc: l, origem: null, query: { n }, tipo: "application/octet-stream", ...o }); A.equal((await mede("A", "2000000")).b.length, 2_000_000); A.equal((await mede("Z", "1")).s, 401); A.equal((await mede(null, "1")).s, 401); A.equal((await mede("A", "1", { origem: SITE })).s, 403);
  let r; for (let i = 0; i < 13; i++) r = await mede("A", "1"); A.equal(r.s, 429);
});
test("os recados de erro nunca levam o que passou por aqui", async () => {
  const falou = [], antes = console.error; console.error = (...x) => falou.push(x.join(" ")); try { const M = await mundo(), { n } = await ligados(M); M.B.db = null; const h = monta({ env: M.env, banco: async () => { throw new Error("banco caiu"); } }), r = { status(s) { r.s = s; return r; }, json(j) { r.j = j; }, setHeader() {} }; await h({ method: "POST", query: { acao: "manda" }, body: { b: n.bilhete, q: [{ d: "SEGREDO-DA-ANA" }] }, headers: { origin: SITE, "content-type": "application/json" } }, r); A.equal(r.s, 502); A.deepEqual(r.j, { erro: "falhou" }); } finally { console.error = antes; }
  A.ok(falou.length); A.ok(!falou.join().includes("SEGREDO"));
});

// ---------- a cifra: o navegador e o PC chegam nas mesmas contas (tests/test_ponte.py confere o outro lado com os mesmos números) ----------
const VET = JSON.parse(fs.readFileSync(path.join(__dirname, "ponte_vetores.json"), "utf8")), hex = (t) => new Uint8Array(Buffer.from(t, "hex")), H = (b) => Buffer.from(b).toString("hex");
test("resumo, número, derivação e carimbo iguais aos do PC", async () => {
  const v = VET, [sb, sp, nb, np] = [v.sb, v.sp, v.nb, v.np].map(hex); A.equal(H(await C.resumo("pc", sp)), v.resumo); A.equal(await C.numero(v.pc, sb, sp, nb, np), v.numero); A.equal(H(await C.trato(sb, nb)), v.trato); A.equal(H(await C.deriva(hex(v.ikm), hex(v.sal), "chaves", 96)), v.chaves); A.equal(H(await C.mac(nb, "qr-pc", v.pc, sb)), v.carimbo); A.equal(await C.id(sb), v.id);
});
test("o que o PC fechou o navegador abre; mexido, trocado de número ou de sentido, não", async () => {
  const { subtle } = crypto, jwk = async (d, pub) => subtle.importKey("jwk", { kty: "EC", crv: "P-256", d, x: C.b64(pub.slice(1, 33)), y: C.b64(pub.slice(33)) }, { name: "ECDH", namedCurve: "P-256" }, false, ["deriveBits"]);
  const v = VET.aperto, [pub, pc, eb, rb] = [v.pub, v.pc, v.eb, v.rb].map(hex), par = { privateKey: await jwk(v.seg, pub) }, meu = { e: { privateKey: await jwk(v.eseg, eb) }, eb, rb }, k = await C.aperto(v.id, { par, pub, pc }, meu, v.volta);
  A.deepEqual(await C.desempacota(await k.abre(0, hex(v.fechado))), v.aberto); A.equal(H(await k.fecha(3, hex(v.claro))), v.nosso); A.equal(await k.carimba("b", 7), v.rep); A.notEqual(await k.carimba("p", 7), v.rep);
  const torto = hex(v.fechado); torto[5] ^= 1; await A.rejects(k.abre(0, torto)); await A.rejects(k.abre(1, hex(v.fechado))); await A.rejects(k.abre(3, hex(v.nosso)));
  const errado = await C.aperto("outro-pc", { par, pub, pc }, meu, v.volta); await A.rejects(errado.abre(0, hex(v.fechado)));
});
test("chave fora da curva e texto torto são recusados no navegador", async () => {
  const k = await C.par(), ruim = new Uint8Array(65); ruim[0] = 4; ruim[64] = 1; await A.rejects(C.junta(k, ruim)); await A.rejects(C.junta(k, new Uint8Array(65))); for (const t of ["a+b", "a/b", "é", 5, null]) A.throws(() => C.de64(t)); A.throws(() => C.de64("AAAA", 5));
  await A.rejects(C.desempacota(new Uint8Array([7, 1, 2]))); await A.rejects(C.desempacota(new TextEncoder().encode("\0{}"))); A.equal((await C.par()).privateKey.extractable, false);
});

// ---------- a página ----------
test("a página do chat no site só roda o que é dela, e não pode ser posta dentro de outra", () => {
  const cab = JSON.parse(fs.readFileSync(path.join(__dirname, "../site/vercel.json"), "utf8")).headers.find((x) => x.source === "/app/(.*)").headers, tem = Object.fromEntries(cab.map((x) => [x.key.toLowerCase(), x.value])), csp = Object.fromEntries(tem["content-security-policy"].split(";").map((x) => x.trim().split(/\s+/)).map(([k, ...r]) => [k, r.join(" ")]));
  A.deepEqual(JSON.parse(fs.readFileSync(path.join(__dirname, "../site/vercel.json"), "utf8")).headers.find((x) => x.source === "/app")?.headers, cab, "quem digita /app sem a barra tem que receber o mesmo cadeado");
  A.equal(csp["default-src"], "'none'"); A.equal(csp["script-src"], "'self'"); A.equal(csp["frame-ancestors"], "'none'"); A.equal(csp["base-uri"], "'none'"); A.equal(csp["form-action"], "'none'"); A.ok(!/unsafe|\*|data:.*script/.test(csp["script-src"] + csp["style-src"]));
  A.match(csp["connect-src"], /^'self' https:\/\/[\w-]+\.upstash\.io$/, "o endereço do banco tem que ser o de verdade");
  const pag = fs.readFileSync(path.join(__dirname, "../site/app/index.html"), "utf8"); A.ok(!/<script(?![^>]*\ssrc="\/app\/)/.test(pag)); A.ok(!/\son\w+=|style=/.test(pag)); A.match(pag, /noindex/); A.match(pag, /http-equiv="Content-Security-Policy" content="require-trusted-types-for 'script'; trusted-types jarvis"/);
  for (const f of ["cifra.js", "ponte.js", "som.js", "daqui.js", "tela.js", "mic.js"]) { const t = fs.readFileSync(path.join(__dirname, "../site/app", f), "utf8"); A.ok(!/\beval\(|new Function|innerHTML|insertAdjacentHTML|document\.write|outerHTML/.test(t), f); }
});
