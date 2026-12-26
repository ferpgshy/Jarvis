// A ponte do catálogo de skills: o que sai, o que entra e o que ela recusa.
const test = require("node:test"), assert = require("node:assert"), { monta, cabecalho, descreve } = require("../site/api/catalogo.js");
const MD = "---\nname: resume\ndescription: >\n  Write a resume.\n  Use when asked.\nlicense: MIT\n---\n\nCorpo";
function pede(h, query, extra = {}) { return new Promise((ok) => { const cab = {}; const res = { status(s) { this.s = s; return this; }, json(d) { ok({ s: this.s, d, cab }); }, setHeader(k, v) { cab[k] = v; } }; h({ method: "GET", query, headers: { "x-vercel-oidc-token": "tok", "x-forwarded-for": "1.2.3.4" }, ...extra }, res); }); }
function falso(foram, muda = {}) {
  return async (url, o) => {
    foram.push([url, o.headers.Authorization]); const p = url.replace("https://skills.sh/api/v1/skills", ""), j = (d, s = 200) => ({ status: s, ok: s < 400, json: async () => d });
    for (const [k, v] of Object.entries(muda)) if (p.startsWith(k)) return j(v[1], v[0]);
    if (p.startsWith("/search")) return j({ data: [{ id: "a/b/resume", slug: "resume", name: "resume", source: "a/b", installs: 9 }, { id: "x/y/resume", slug: "resume", name: "resume", source: "x/y", installs: 1 }, { id: "../../fora", slug: "f", name: "f", source: "s" }, { id: "a/b/vazia", slug: "vazia", name: "vazia", source: "a/b" }] });
    if (p.startsWith("/audit")) return j({ audits: [{ provider: "Socket", status: "pass", summary: "No\nalerts", riskLevel: "LOW" }, { provider: "Outro", status: "sei la" }] });
    if (p === "/a/b/resume") return j({ source: "a/b", slug: "resume", installs: 9, files: [{ path: "x.py", contents: "print(1)" }, { path: "SKILL.md", contents: MD }] });
    return j({}, 404);
  };
}
test("cabeçalho em várias linhas", () => { assert.deepEqual(cabecalho(MD), { name: "resume", description: "Write a resume. Use when asked.", license: "MIT" }); assert.deepEqual(cabecalho("sem cabeçalho"), {}); assert.deepEqual(cabecalho(null), {}); });
test("procura com descrição, sem repetida, sem vazia e sem caminho torto", async () => {
  const f = [], r = await pede(monta({ busca: falso(f) }), { q: "  write   resume " }); assert.equal(r.s, 200); assert.equal(r.d.itens.length, 1); assert.deepEqual(r.d.itens[0], { id: "a/b/resume", nome: "resume", autor: "a/b", vezes: 9, descricao: "Write a resume. Use when asked.", licenca: "MIT", programas: 1, fora: false, letras: MD.length });
  assert.ok(f[0][0].endsWith("q=write%20resume")); assert.equal(f[0][1], "Bearer tok"); assert.ok(!f.some(([u]) => u.includes("fora"))); assert.match(r.cab["Cache-Control"], /s-maxage/);
});
test("descrição vazia ou só um sinal vira o primeiro parágrafo", () => {
  const t = "---\nname: x\ndescription: \">\"\n---\n\n# Título\n\n> citação que não serve pra explicar nada aqui\n\nTransforma anotação solta de reunião em ata com decisões.\n\nOutro parágrafo.";
  assert.equal(cabecalho(t).description, ">"); assert.equal(descreve(cabecalho(t), t), "Transforma anotação solta de reunião em ata com decisões."); assert.equal(descreve(cabecalho(MD), MD), "Write a resume. Use when asked."); assert.equal(descreve({}, ""), "");
});
test("avisa quando depende de coisa de fora", async () => {
  const uma = async (corpo) => (await pede(monta({ busca: falso([], { "/a/b/resume": [200, { source: "a/b", slug: "resume", installs: 9, files: [{ path: "SKILL.md", contents: MD + "\n" + corpo }] }] }) }), { q: "resume" })).d.itens[0].fora;
  for (const s of ["Set FIRECRAWL_API_KEY first", "run `npx skills add`", "pip install openpyxl", "curl -s https://x", "use the MCP server", "the firecrawl CLI"]) assert.equal(await uma(s), true, s);
  for (const s of ["Write clearly.", "Ask for the job title.", "Use bullet points", "Applies to clients"]) assert.equal(await uma(s), false, s);
});
test("abre uma, com a auditoria, e o SKILL.md na frente", async () => {
  const r = await pede(monta({ busca: falso([]) }), { id: "a/b/resume" }); assert.equal(r.d.arquivos[0].nome, "SKILL.md"); assert.equal(r.d.arquivos.length, 2); assert.equal(r.d.url, "https://www.skills.sh/a/b/resume"); assert.deepEqual(r.d.auditorias.map((a) => a.nota), ["pass", "warn"]); assert.equal(r.d.auditorias[0].resumo, "No alerts");
});
test("não vira porta aberta pra outro endereço", async () => {
  const f = [], h = monta({ busca: falso(f) });
  for (const q of [{}, { q: "a" }, { id: "../x/y" }, { id: "a/../b" }, { id: "https://evil.com/x" }, { id: "a/b/c/d" }, { id: "a/b?x=1" }, { id: "a" }, { id: "a/b\n/c" }, { id: "%2e%2e/a" }]) assert.equal((await pede(h, q)).s, 400, JSON.stringify(q));
  assert.equal((await pede(h, { q: "resume" }, { method: "POST" })).s, 405); assert.deepEqual(f, []);
});
test("sem credencial, fora do ar, sumiu e cheio", async () => {
  assert.equal((await pede(monta({ busca: falso([]) }), { q: "resume" }, { headers: {} })).s, 503);
  assert.equal((await pede(monta({ busca: falso([], { "/search": [500, {}] }) }), { q: "resume" })).s, 502); assert.equal((await pede(monta({ busca: falso([]) }), { id: "a/b/nada" })).s, 404);
  let n = 0; const banco = async (c) => (c === "INCR" ? ++n : null), h = monta({ busca: falso([]), banco, segredo: "s" }); for (let i = 0; i < 60; i++) assert.equal((await pede(h, { q: "resume" })).s, 200); assert.equal((await pede(h, { q: "resume" })).s, 429);
});
test("guarda a resposta pra não repetir o pedido", async () => { const f = [], h = monta({ busca: falso(f) }); await pede(h, { q: "resume" }); const n = f.length; await pede(h, { q: "resume" }); assert.equal(f.length - n, 0); });
