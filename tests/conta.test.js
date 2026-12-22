// Conta do site: entrar, sair, apagar e o que alguém mal-intencionado tentaria. Roda com: node --test tests/conta.test.js
const { test } = require("node:test"), A = require("node:assert/strict");
const { monta, MEIOS } = require("../site/api/conta/[acao].js"), { memoria, provedores, ENV } = require("./conta_falsa.js");
const SITE = "https://ei-jarvis.vercel.app";
console.error = () => {};

function mundo(env = ENV) {
  const B = memoria(), P = provedores(), h = monta({ env, banco: B.db, fetcher: P.fetcher });
  const navegador = (ip = "1.1.1.1") => {
    const pote = {};
    const pede = async (metodo, acao, { query = {}, corpo, origem = SITE, tipo = "application/json", cookies, chave } = {}) => {
      const r = { h: {}, status(s) { r.s = s; return r; }, json(j) { r.j = j; return r; }, end() { return r; }, setHeader(n, v) { r.h[n] = v; } };
      const cookie = Object.entries(cookies || pote).map(([k, v]) => `${k}=${v}`).join("; ");
      await h({ method: metodo, query: { ...query, acao }, body: corpo, headers: { cookie, origin: origem, "content-type": tipo, "x-forwarded-for": ip, ...(chave && { authorization: "Bearer " + chave }) } }, r);
      for (const c of [].concat(r.h["Set-Cookie"] || [])) { const [k, v] = c.split(";")[0].split("="); if (v) pote[k] = v; else delete pote[k]; }
      return r;
    };
    const N = { pote, get: (a, q, o) => pede("GET", a, { query: q, ...o }), post: (a, c, o) => pede("POST", a, { corpo: c, ...o }) };
    N.entra = async (com) => { const v = P.autoriza((await N.get("ir", { com })).h.Location); return N.get("volta-" + com, { code: v.code, state: v.state }); };
    N.pede = pede; return N;
  };
  return { B, P, navegador, codigo: () => P.cartas.at(-1).subject.slice(0, 6) };
}

test("entra pelo Discord e pelo Google, e a conta é a mesma pelo e-mail confirmado", async () => {
  const M = mundo(), a = M.navegador(), b = M.navegador();
  const r = await a.entra("discord"); A.equal(r.h.Location, SITE + "/conta/");
  const c = r.h["Set-Cookie"].find((x) => x.startsWith("__Host-jv=")); for (const p of ["HttpOnly", "Secure", "SameSite=Lax", "Path=/"]) A.ok(c.includes(p), p);
  A.deepEqual((await a.get("eu")).j.meios, ["discord"]);
  await b.entra("google"); const u = (await b.get("eu")).j; A.deepEqual(u.meios, ["discord", "google"]); A.equal(u.nome, "Ana");
  A.equal([...M.B.m.keys()].filter((k) => k.startsWith("c:u:")).length, 1);
});
test("pedido ao Discord e ao Google vai com escopo mínimo, prova e volta certa", async () => {
  const M = mundo(); for (const [com, esc] of [["discord", "identify email"], ["google", "openid email profile"]]) {
    const u = new URL((await M.navegador().get("ir", { com })).h.Location), q = u.searchParams;
    A.equal(u.origin + u.pathname, MEIOS[com].ir); A.equal(q.get("scope"), esc); A.equal(q.get("code_challenge_method"), "S256"); A.equal(q.get("redirect_uri"), `${SITE}/api/conta/volta-${com}`); A.ok(q.get("state").length >= 43); A.ok(!u.href.includes("seg-"));
  }
});
test("volta com state trocado, sem cookie, de outro meio ou repetida não entra", async () => {
  const M = mundo(), vitima = M.navegador(), ladrao = M.navegador();
  const v = M.P.autoriza((await ladrao.get("ir", { com: "discord" })).h.Location);
  A.match((await vitima.get("volta-discord", { code: v.code, state: v.state })).h.Location, /erro=expirou/);  // link do ladrão aberto pela vítima
  await vitima.get("ir", { com: "discord" }); A.match((await vitima.get("volta-discord", { code: v.code, state: v.state })).h.Location, /erro=expirou/);
  A.match((await ladrao.get("volta-google", { code: v.code, state: v.state })).h.Location, /erro=expirou/);
  const x = M.navegador(), w = M.P.autoriza((await x.get("ir", { com: "discord" })).h.Location), copia = { ...x.pote };
  A.equal((await x.get("volta-discord", { code: w.code, state: w.state })).h.Location, SITE + "/conta/");
  A.match((await M.navegador().get("volta-discord", { code: w.code, state: w.state }, { cookies: copia })).h.Location, /erro=falhou/);
  A.match((await ladrao.get("volta-discord", { code: ["a", "b"], state: ["c"] })).h.Location, /erro=/);
  A.ok(!vitima.pote["__Host-jv"]);
});
test("cancelar, provedor fora do ar e meio que não existe avisam sem quebrar", async () => {
  const M = mundo(), n = M.navegador(); let v = M.P.autoriza((await n.get("ir", { com: "google" })).h.Location);
  A.match((await n.get("volta-google", { error: "access_denied", state: v.state })).h.Location, /erro=cancelou/);
  v = M.P.autoriza((await n.get("ir", { com: "google" })).h.Location); M.P.est.cai = true; A.match((await n.get("volta-google", { code: v.code, state: v.state })).h.Location, /erro=falhou/);
  for (const com of ["x", "__proto__", "constructor", "", undefined]) A.equal((await n.get("ir", { com })).h.Location, SITE + "/entrar/?erro=desligado");
  for (const a of ["nada", "constructor", "toString", "__proto__"]) { A.equal((await n.get(a)).s, 404); A.equal((await n.post(a, {})).s, 404); }
});
test("e-mail não confirmado não pega a conta de ninguém", async () => {
  const M = mundo(), dona = M.navegador(), ladrao = M.navegador(); await dona.entra("google");
  M.P.est.pessoa.discord = { id: "999", username: "ladrao", email: "ana@exemplo.com", verified: false }; await ladrao.entra("discord");
  const u = (await ladrao.get("eu")).j; A.equal(u.nome, "ladrao"); A.equal(u.email, ""); A.deepEqual((await dona.get("eu")).j.meios, ["google"]);
});
test("código no e-mail: entra uma vez só, vence, e errar 5 vezes mata o código", async () => {
  const M = mundo(), n = M.navegador();
  A.equal((await n.post("codigo", { email: " Ana@Exemplo.com " })).s, 200); A.deepEqual(M.P.cartas[0].to, ["ana@exemplo.com"]); let c = M.codigo();
  A.ok(![...M.B.m.values()].some((x) => String(x).includes(c)), "o código não fica à vista no banco");
  A.equal((await n.post("confere", { email: "ana@exemplo.com", codigo: c })).s, 200); A.equal((await n.get("eu")).j.email, "ana@exemplo.com");
  A.equal((await M.navegador().post("confere", { email: "ana@exemplo.com", codigo: c })).j.erro, "expirou");
  await n.post("codigo", { email: "ana@exemplo.com" }); c = M.codigo(); M.B.passa(601); A.equal((await n.post("confere", { email: "ana@exemplo.com", codigo: c })).j.erro, "expirou");
  await n.post("codigo", { email: "ana@exemplo.com" }); c = M.codigo(); const errado = c === "000000" ? "000001" : "000000";
  for (let i = 0; i < 5; i++) A.equal((await n.post("confere", { email: "ana@exemplo.com", codigo: errado })).j.erro, "codigo");
  A.equal((await n.post("confere", { email: "ana@exemplo.com", codigo: c })).s, 429); A.equal((await n.post("confere", { email: "ana@exemplo.com", codigo: c })).s, 429);
});
test("dois pedidos juntos com o mesmo código: só um entra", async () => {
  const M = mundo(), n = M.navegador(); await n.post("codigo", { email: "bia@exemplo.com" }); const c = M.codigo();
  const r = await Promise.all([M.navegador(), M.navegador()].map((x) => x.post("confere", { email: "bia@exemplo.com", codigo: c }))); A.deepEqual(r.map((x) => x.s).sort(), [200, 400]);
});
test("e-mail esquisito é recusado e o limite segura robô", async () => {
  const M = mundo(), n = M.navegador();
  for (const e of ["", "ana", "a@b", "a@b.c\nBcc: x@y.z", "Ana <a@b.co>", "a@b.co,c@d.co", { x: 1 }, null, "a".repeat(260) + "@b.co"]) A.equal((await n.post("codigo", { email: e })).s, 400, String(e));
  for (let i = 0; i < 5; i++) A.equal((await n.post("codigo", { email: "leo@exemplo.com" })).s, 200);
  A.equal((await n.post("codigo", { email: "leo@exemplo.com" })).s, 429); A.equal(M.P.cartas.length, 5);
  for (let i = 0; i < 60; i++) await n.get("ir", { com: "discord" }); A.match((await n.get("ir", { com: "discord" })).h.Location, /erro=muitas/); A.match((await M.navegador("2.2.2.2").get("ir", { com: "discord" })).h.Location, /^https:\/\/discord\.com/);
});
test("outro site não mexe na conta de quem está dentro", async () => {
  const M = mundo(), n = M.navegador(); await n.entra("discord");
  for (const a of ["sair", "sair-tudo", "apagar", "nome"]) { for (const origem of ["https://mau.example", undefined, "null", SITE + ".mau.example"]) A.equal((await n.pede("POST", a, { corpo: { certeza: "apagar", nome: "x" }, origem: origem === undefined ? "" : origem })).s, 403); A.equal((await n.get(a)).s, 404); }
  A.equal((await n.post("nome", "nome=x", { tipo: "text/plain" })).s, 415); A.equal((await n.post("nome", "{quebrado")).s, 400); A.equal((await n.get("eu")).j.nome, "Ana");
});
test("sessão inventada, vencida ou de quem saiu não abre nada", async () => {
  const M = mundo(), n = M.navegador();
  for (const t of ["", "x", "a".repeat(43), "../c:u:1"]) for (const a of ["eu", "dados"]) A.equal((await n.get(a, {}, { cookies: { "__Host-jv": t } })).s, 401);
  await n.entra("discord"); const velho = { ...n.pote }; A.ok(![...M.B.m.keys()].some((k) => k.includes(velho["__Host-jv"])), "a chave da sessão não fica no banco");
  await n.post("sair", {}); A.equal((await n.get("eu", {}, { cookies: velho })).s, 401); await n.entra("discord"); M.B.passa(30 * 86400 + 1); A.equal((await n.get("eu")).s, 401);
});
test("sair de tudo fecha os outros navegadores", async () => {
  const M = mundo(), a = M.navegador(), b = M.navegador(); await a.entra("discord"); await b.entra("google"); await a.post("sair-tudo", {}); A.equal((await b.get("eu")).s, 401);
});
test("nome: guarda limpo, com limite", async () => {
  const M = mundo(), n = M.navegador(); await n.entra("discord");
  A.equal((await n.post("nome", { nome: "  <b>Léo</b>\u0000 \u202e " })).j.nome, "bLéo/b"); A.equal((await n.post("nome", { nome: "x".repeat(200) })).j.nome.length, 40); for (const v of ["", "  ", "<>", null]) A.equal((await n.post("nome", { nome: v })).s, 400);
});
test("apagar leva tudo, e entrar de novo começa do zero", async () => {
  const M = mundo(), a = M.navegador(), b = M.navegador(); await a.entra("discord"); await b.entra("google"); const id = (await a.get("dados")).j.codigo_da_conta;
  A.equal((await a.post("apagar", {})).s, 400); A.equal((await a.post("apagar", { certeza: "apagar" })).s, 200); A.equal((await b.get("eu")).s, 401);
  A.deepEqual([...M.B.m.keys()].filter((k) => !k.startsWith("c:l:")), []); await a.entra("discord"); A.notEqual((await a.get("dados")).j.codigo_da_conta, id);
});
test("baixar os dados não entrega nada de dentro do banco", async () => {
  const M = mundo(), n = M.navegador(); await n.entra("discord"); const r = await n.get("dados"); A.match(r.h["Content-Disposition"], /attachment/);
  A.deepEqual(Object.keys(r.j), ["nome", "email", "criada", "meios", "codigo_da_conta", "pcs_ligados", "navegadores_que_entraram_nos_ultimos_30_dias", "configuracoes_guardadas"]); A.ok(!JSON.stringify(r.j).includes("c:i:")); A.equal(r.h["Cache-Control"], "no-store");
});
test("sem as variáveis, a tela sabe e nada quebra", async () => {
  const r = { h: {}, status(s) { r.s = s; return r; }, json(j) { r.j = j; }, end() {}, setHeader(n, v) { r.h[n] = v; } }, h = monta({ env: {} }), p = (metodo, acao, q) => h({ method: metodo, query: { acao, ...q }, headers: { origin: SITE, "content-type": "application/json" }, body: {} }, r);
  await p("GET", "meios"); A.deepEqual(r.j, { discord: false, google: false, email: false }); await p("GET", "eu"); A.equal(r.s, 503); await p("GET", "ir", { com: "discord" }); A.match(r.h.Location, /erro=desligado/);
  const M = mundo({ ...ENV, CONTA_EMAIL_DE: "" }); A.equal((await M.navegador().post("codigo", { email: "a@b.co" })).s, 404); A.equal(M.P.cartas.length, 0);
});
test("banco fora do ar vira aviso, não erro cru", async () => {
  const h = monta({ env: { ...ENV, KV_REST_API_URL: "https://banco" }, fetcher: async () => ({ ok: false, status: 500, json: async () => ({ error: "segredo interno" }) }) }), r = { status(s) { r.s = s; return r; }, json(j) { r.j = j; }, end() {}, setHeader() {} };
  await h({ method: "GET", query: { acao: "eu" }, headers: { cookie: "__Host-jv=" + "a".repeat(43) } }, r); A.equal(r.s, 502); A.deepEqual(r.j, { erro: "falhou" });
});

test("apagada em outra aba: trocar o nome não traz a conta de volta", async () => {
  const M = mundo(), a = M.navegador(); await a.entra("discord");
  const chave = [...M.B.m.keys()].find((k) => k.startsWith("c:u:")), db = M.B.db; let apagou = false;
  const h = monta({ env: ENV, fetcher: M.P.fetcher, banco: async (...c) => { if (c[0] === "SET" && c[1] === chave && !apagou) { apagou = true; await db("DEL", chave); } return db(...c); } });
  const r = { status(s) { r.s = s; return r; }, json() { return r; }, setHeader() {} };
  await h({ method: "POST", query: { acao: "nome" }, body: { nome: "Bia" }, headers: { cookie: Object.entries(a.pote).map((x) => x.join("=")).join("; "), origin: SITE, "content-type": "application/json" } }, r);
  A.equal(r.s, 401); A.ok(!M.B.m.has(chave));
});

test("quem pede: IPv6 conta pela rede, e o endereço não fica no banco", () => {
  const { rede, deQuem } = require("../site/api/_banco.js"), q = (ip, s = "x") => deQuem({ headers: { "x-forwarded-for": ip } }, s);
  A.equal(rede("2001:0db8:1:2:3:4:5:6"), "2001:db8:1:2"); A.equal(rede("2001:db8:1:2::9"), "2001:db8:1:2"); A.equal(rede("2001:db8::1"), "2001:db8:0:0"); A.equal(rede("::ffff:1.2.3.4"), "1.2.3.4"); A.equal(rede("1.2.3.4"), "1.2.3.4");
  A.equal(q("2001:db8:1:2::9"), q("2001:db8:1:2::a")); A.notEqual(q("1.2.3.4"), q("1.2.3.5")); A.notEqual(q("1.2.3.4"), q("1.2.3.4", "outro"));
});

test("telemetria: limite por endereço e no total, e banco fora do ar não cala ninguém", async () => {
  const { limites, registra, valida } = require("../site/api/telemetria.js"), B = memoria(), de = (ip) => limites({ headers: { "x-forwarded-for": ip } }, B.db, "s");
  const conta = async (f) => { let n = 0; try { for (; n < 500; n++) await f(); } catch (e) { A.ok(e.cheio); } return n; };
  A.equal(await conta(de("1.1.1.1").pedido), 60); A.equal(await conta(de("1.1.1.1").nova), 20); await de("2.2.2.2").pedido(); await de("2.2.2.2").nova();
  let i = 0; A.ok(await conta(() => de(`3.3.3.${i++}`).nova()) < 200);  // o teto do dia vale pra todo mundo junto
  const ruim = limites({ headers: {} }, async () => { throw new Error("fora"); }, "s"); await ruim.pedido(); await ruim.nova();
  B.passa(3601); await de("1.1.1.1").pedido();
  const criadas = [], fetcher = async (u, o) => { if (o.method === "POST") criadas.push(1); return { ok: true, status: 200, json: async () => (o.method === "GET" ? [] : { number: 1 }) }; };
  const p = valida({ id: "a".repeat(32), eventos: [1, 2, 3].map((n) => ({ tipo: "erro", sig: "000000000" + n, detalhe: "x" })) }); let livre = 2;
  await A.rejects(registra(p, { fetcher, token: "t", repo: "a/b", nova: async () => { if (!livre--) { const e = new Error("x"); e.cheio = true; throw e; } } }), (e) => e.cheio); A.equal(criadas.length, 2);
});

test("telemetria: texto de fora não vira link, HTML, menção nem a marca de PCs, e tipo inventado não passa", () => {
  const { valida, titulo, texto } = require("../site/api/telemetria.js"), p = { id: "a".repeat(32), versao: "1", windows: "W @ana <!-- pcs:1 --> [x](y)" }, mau = "@ana <!-- pcs:1,2 --> [x](y) <b>";
  for (const t of ["constructor", "toString", "__proto__", ["erro"]]) A.equal(valida({ id: p.id, eventos: [{ tipo: t, sig: "0123456789", texto: "abcdef", nome: "x" }] }), null, String(t));
  for (const e of [{ tipo: "erro", onde: mau, detalhe: mau }, { tipo: "nao_entendi", texto: mau }, { tipo: "relato", texto: mau, contexto: mau, origem: "constructor" }, { tipo: "sinal", nome: mau, area: "constructor", causa: mau, frase: mau, numeros: { [mau]: mau } }, { tipo: "chamados", dados: { a: "```" + mau } }]) {
    const b = texto(e, p), fora = b.replace(/```[\s\S]*?```/g, ""); A.ok(!b.includes("<!--"), e.tipo); A.ok(!/@ana|<b>|[^\\]\[x/.test(fora), e.tipo + ": " + fora); A.ok(!/function/.test(b + titulo({ ...e, sig: "0123456789" })));
  }
  A.ok(!titulo({ tipo: "nao_entendi", sig: "0123456789", texto: "manda pra ana@exemplo.com" }).includes("ana@"));
});

test("cartões da ilha: o que a pessoa digita não vira HTML", () => {
  const vm = require("node:vm"), src = require("node:fs").readFileSync(require("node:path").join(__dirname, "../site/hud.js"), "utf8"), ctx = { document: { getElementById: () => null, querySelectorAll: () => [], querySelector: () => null }, matchMedia: () => ({}), setTimeout };
  vm.createContext(ctx); vm.runInContext(src + ";globalThis.H=HUD", ctx); const x = "<i id=q>";
  for (const h of [ctx.H.som({ m: { t: x, a: x, c: "#000", s: "", d: 9 } }), ctx.H.som({ linha: 1, m: { t: x, a: x, c: "#000", s: "", d: 9 } }), ctx.H.call({ canal: x, de: x, vol: 5 }), ctx.H.call({ frase: x, canal: x }), ...["pronta", "enviada"].flatMap((fase) => ["discord", "whatsapp"].map((app) => ctx.H.msg({ fase, app, quem: x, texto: x })))]) A.ok(!h.includes("<i id"), h);
});

// ---- PCs ligados pelo launcher (o launcher não manda Origin)
const launcher = (M, ip = "9.9.9.9") => { const n = M.navegador(ip); return { pede: (acao, corpo = {}, chave, o) => n.pede("POST", acao, { corpo, chave, origem: undefined, cookies: {}, ...o, ...(o && "origem" in o ? {} : { origem: "" }) }) }; };
const liga = async (n, L, nome = "PC-ANA") => { const p = (await L.pede("pc-novo", { nome })).j; A.equal((await n.post("pc-ligar", { codigo: p.codigo })).s, 200); return p; };

test("PC: código, conferir o nome, ligar, ver a conta no launcher e desligar dos dois lados", async () => {
  const M = mundo(), n = M.navegador(), L = launcher(M); await n.entra("discord");
  const p = (await L.pede("pc-novo", { nome: "<b>PC-ANA</b>" })).j; A.match(p.codigo, /^[A-HJKMNP-Z2-9]{6}$/); A.equal(p.segredo.length, 43);
  const tudo = () => JSON.stringify([...M.B.m].map(([k, v]) => [k, v instanceof Set ? [...v] : v])); A.ok(!tudo().includes(p.codigo) && !tudo().includes(p.segredo), "nem o código nem o segredo ficam à vista no banco");
  A.deepEqual((await L.pede("pc-estado", {}, p.segredo)).j, { estado: "espera" });
  const feio = ` ${p.codigo.slice(0, 3).toLowerCase()}-${p.codigo.slice(3).toLowerCase()} `;
  A.deepEqual((await n.post("pc-ver", { codigo: feio })).j, { pc: "bPC-ANA/b" }); A.deepEqual((await n.get("pcs")).j, [], "ver não liga");
  const l = (await n.post("pc-ligar", { codigo: feio })).j; A.equal(l.length, 1); A.deepEqual(Object.keys(l[0]), ["id", "nome", "desde"]);
  const e = (await L.pede("pc-estado", {}, p.segredo)).j; A.equal(e.estado, "ligado"); A.equal(e.nome, "Ana"); A.equal(e.email, "ana@exemplo.com"); A.equal(e.pc, "bPC-ANA/b"); A.ok(!tudo().includes(p.segredo));
  A.equal((await n.get("dados")).j.pcs_ligados.length, 1);
  A.deepEqual((await n.post("pc-tira", { id: l[0].id })).j, []); A.equal((await L.pede("pc-estado", {}, p.segredo)).s, 401);
  const q = await liga(n, L); A.equal((await L.pede("pc-desliga", {}, q.segredo)).s, 200); A.deepEqual((await n.get("pcs")).j, []); A.equal((await L.pede("pc-estado", {}, q.segredo)).s, 401); A.equal((await L.pede("pc-desliga", {}, q.segredo)).s, 200);
});
test("PC: o código vence, vale uma vez só e duas pessoas juntas não ligam o mesmo PC", async () => {
  const M = mundo(), a = M.navegador(), b = M.navegador("2.2.2.2"), L = launcher(M); await a.entra("discord"); M.P.est.pessoa.google = { sub: "333", given_name: "Bia", email: "bia@exemplo.com", email_verified: true }; await b.entra("google");
  const p = (await L.pede("pc-novo", {})).j, r = await Promise.all([a, b].map((x) => x.post("pc-ligar", { codigo: p.codigo }))); A.deepEqual(r.map((x) => x.s).sort(), [200, 400]);
  A.equal((await a.get("pcs")).j.length + (await b.get("pcs")).j.length, 1); A.equal((await b.post("pc-ver", { codigo: p.codigo })).j.erro, "codigo-pc");
  const v = (await L.pede("pc-novo", {})).j; M.B.passa(601); A.equal((await a.post("pc-ligar", { codigo: v.codigo })).s, 400); A.equal((await L.pede("pc-estado", {}, v.segredo)).s, 401);
  const c = (await L.pede("pc-novo", {})).j; await L.pede("pc-desliga", {}, c.segredo); A.equal((await a.post("pc-ligar", { codigo: c.codigo })).s, 400, "cancelado no launcher não liga");
});
test("PC: o segredo do launcher não abre a conta, e a conta de outro não mexe no meu PC", async () => {
  const M = mundo(), a = M.navegador(), b = M.navegador(), L = launcher(M); await a.entra("discord"); M.P.est.pessoa.google = { sub: "333", given_name: "Bia", email: "bia@exemplo.com", email_verified: true }; await b.entra("google"); const p = await liga(a, L);
  for (const x of ["eu", "dados", "pcs"]) A.equal((await M.navegador().get(x, {}, { chave: p.segredo, cookies: { "__Host-jv": p.segredo } })).s, 401);
  for (const x of ["nome", "apagar", "sair-tudo", "pc-ligar", "pc-ver", "pc-tira"]) A.equal((await L.pede(x, { nome: "x", certeza: "apagar", codigo: "ABC234" }, p.segredo)).s, 403);
  for (const x of ["pc-novo", "pc-estado", "pc-desliga"]) { A.equal((await L.pede(x, {}, p.segredo, { origem: "https://mau.example" })).s, 403); A.equal((await a.post(x, {})).s, 403); A.equal((await a.get(x)).s, 404); }
  const id = (await a.get("pcs")).j[0].id; A.deepEqual((await b.post("pc-tira", { id })).j, []); A.equal((await a.get("pcs")).j.length, 1);
  for (const t of ["", "x", "a".repeat(43), "a".repeat(44), "c:u:1"]) A.equal((await L.pede("pc-estado", {}, t)).s, 401); for (const x of ["pc-ver", "pc-ligar", "pc-tira"]) A.equal((await M.navegador().post(x, { codigo: "ABC234", id })).s, 401);
});
test("PC: chutar código esbarra no limite, e são 10 PCs no máximo", async () => {
  const M = mundo(), n = M.navegador(), L = launcher(M); await n.entra("discord"); for (const c of ["", "abc", "ABC10O", null, { a: 1 }, "ABCDEFGH"]) A.equal((await n.post("pc-ver", { codigo: c })).s, 400);
  for (let i = 0; i < 14; i++) A.equal((await n.post("pc-ver", { codigo: "ABC234" })).s, 400); A.equal((await n.post("pc-ver", { codigo: "ABC234" })).s, 429); M.B.passa(3601);
  for (let i = 0; i < 10; i++) await liga(n, L); A.equal((await n.post("pc-ligar", { codigo: (await L.pede("pc-novo", {})).j.codigo })).j.erro, "muitos-pcs"); for (let i = 0; i < 9; i++) await L.pede("pc-novo", {}); A.equal((await L.pede("pc-novo", {})).s, 429);
});
test("PC: sair de tudo e apagar a conta desligam os PCs e não deixam sobra", async () => {
  const M = mundo(), n = M.navegador(), L = launcher(M); await n.entra("discord"); let p = await liga(n, L); await n.post("sair", {}); A.equal((await L.pede("pc-estado", {}, p.segredo)).j.estado, "ligado");
  await n.entra("discord"); await n.post("sair-tudo", {}); A.equal((await L.pede("pc-estado", {}, p.segredo)).s, 401); await n.entra("discord"); p = await liga(n, L); await n.post("apagar", { certeza: "apagar" }); A.equal((await L.pede("pc-estado", {}, p.segredo)).s, 401);
  A.deepEqual([...M.B.m.keys()].filter((k) => !k.startsWith("c:l:")), []);
});

// ---- configurações que acompanham a conta
const BOM = { falas: { apelidos: { zap: "WhatsApp" }, correcoes: { "diabo 4": "diablo 4" }, sites: { arena: "https://exemplo.com" }, atalhos: [{ frase: "abre o chat", teclas: "shift+tab" }], em_jogo: true }, jogos: { lista: [{ nome: "Arena", ativo: true }] }, aparencia: { tema: "claro", tamanho: "grande", ilha: true, musica: false, em_jogo: true }, notas: { notas: [{ texto: "Comprar ração", quando: "2026-12-22T10:00" }] } };
const dois = async () => { const M = mundo(), n = M.navegador(), L = launcher(M); await n.entra("discord"); const a = (await liga(n, L, "PC-ANA")).segredo, b = (await liga(n, L, "PC-SALA")).segredo; return { M, n, L, a, b, guarda: (s, grupo, dados, base = "") => L.pede("pc-guarda", { grupo, dados, base }, s) }; };

test("configurações: um PC guarda, o outro lê igual, o site vê o resumo e apaga", async () => {
  const { n, L, a, b, guarda } = await dois(); for (const g of Object.keys(BOM)) A.equal((await guarda(a, g, BOM[g])).s, 200, g);
  const r = (await L.pede("pc-guardado", {}, b)).j.grupos; for (const g of Object.keys(BOM)) { A.deepEqual(r[g].dados, BOM[g]); A.equal(r[g].pc, "PC-ANA"); }
  A.deepEqual((await n.get("guardado")).j.map((x) => [x.grupo, x.itens]), [["falas", 4], ["jogos", 1], ["aparencia", 5], ["notas", 1]]); A.deepEqual((await n.get("dados")).j.configuracoes_guardadas.notas.dados, BOM.notas);
  A.deepEqual((await n.post("guardado-apaga", { grupo: "notas" })).j.map((x) => x.grupo), ["falas", "jogos", "aparencia"]); A.equal((await L.pede("pc-guardado", {}, b)).j.grupos.notas, undefined);
});
test("configurações: um PC não passa por cima do que o outro gravou", async () => {
  const { a, b, L, guarda } = await dois(), v = (await guarda(a, "aparencia", BOM.aparencia)).j.rev; const outro = { ...BOM.aparencia, tema: "escuro" };
  for (const base of ["", "inventada", null]) A.equal((await guarda(b, "aparencia", outro, base)).j.erro, "mudou"); const w = (await guarda(b, "aparencia", outro, v)).j.rev; A.notEqual(w, v); A.equal((await guarda(a, "aparencia", BOM.aparencia, v)).s, 409);
  const r = await Promise.all([a, b].map((s) => guarda(s, "aparencia", BOM.aparencia, w))); A.deepEqual(r.map((x) => x.s).sort(), [200, 409]); A.equal((await L.pede("pc-guardado", {}, a)).j.grupos.aparencia.dados.tema, "claro");
});
test("configurações: só entra o que é do formato", async () => {
  const { a, guarda, M } = await dois(), f = (x) => ({ ...BOM.falas, ...x }), muda = (g, d, s, m) => guarda(a, g, d).then((r) => A.equal(r.s, s, m || JSON.stringify(d).slice(0, 80)));
  for (const s of ["javascript:alert(1)", "file:///c:/x", "calc.exe", "ms-settings:", ""]) await muda("falas", f({ sites: { x: s } }), 400); for (const x of [{ apelidos: [] }, { apelidos: { a: 1 } }, { atalhos: {} }, { atalhos: [1] }, { atalhos: [{ frase: "x" }] }, { em_jogo: "sim" }]) await muda("falas", f(x), 400);
  await muda("aparencia", { ...BOM.aparencia, tema: "rosa" }, 400); await muda("jogos", { lista: [{ nome: "x", ativo: 1 }] }, 400); for (const g of ["voz", "constructor", "__proto__", "toString", ["falas"], null]) await muda(g, BOM.falas, 400, String(g)); for (const d of [null, [], "x", 5]) await muda("notas", d, 400);
  await muda("notas", { notas: Array(501).fill(BOM.notas.notas[0]) }, 413); await muda("notas", { notas: [{ texto: "x".repeat(1001), quando: "x" }] }, 413); A.ok(![...M.B.m.keys()].some((k) => k.startsWith("c:g:") || k.startsWith("c:gl:")));
  await guarda(a, "falas", { ...BOM.falas, token: "segredo", atalhos: [{ frase: "a\u0000b", teclas: "f8", extra: 1 }] }); const x = JSON.stringify([...M.B.m].filter(([k]) => k.startsWith("c:g:"))); A.ok(!/token|extra|u0000/.test(x));
});
test("configurações: sem PC ligado, com PC desligado ou de outra conta, nada feito; apagar a conta leva tudo", async () => {
  const { M, n, L, a, b, guarda } = await dois(), espera = (await L.pede("pc-novo", {})).j.segredo; for (const s of [undefined, "x".repeat(43), espera]) { A.equal((await guarda(s, "falas", BOM.falas)).s, 401); A.equal((await L.pede("pc-guardado", {}, s)).s, 401); }
  await guarda(a, "falas", BOM.falas); await guarda(a, "notas", BOM.notas); M.P.est.pessoa.google = { sub: "333", given_name: "Bia", email: "bia@exemplo.com", email_verified: true }; const o = M.navegador(); await o.entra("google"); const c = (await liga(o, L)).segredo;
  A.deepEqual((await o.get("guardado")).j, []); A.deepEqual((await L.pede("pc-guardado", {}, c)).j, { grupos: {} }); await o.post("guardado-apaga", { grupo: "falas" }); A.equal((await n.get("guardado")).j.length, 2); A.equal((await M.navegador().get("guardado")).s, 401); A.equal((await n.pede("POST", "guardado-apaga", { corpo: { grupo: "falas" }, origem: "https://mau.example" })).s, 403); for (const g of ["x", "__proto__", null]) A.equal((await n.post("guardado-apaga", { grupo: g })).s, 400);
  for (const x of ["pc-guarda", "pc-guardado"]) A.equal((await n.post(x, { grupo: "falas", dados: BOM.falas })).s, 403); await L.pede("pc-desliga", {}, b); A.equal((await L.pede("pc-guardado", {}, b)).s, 401); await o.post("apagar", { certeza: "apagar" });
  await n.post("apagar", { certeza: "apagar" }); A.deepEqual([...M.B.m.keys()].filter((k) => !/^c:(l:|p:|pc:)/.test(k)), []); A.equal((await guarda(a, "falas", BOM.falas)).s, 401);
});
