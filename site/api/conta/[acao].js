// Conta do Jarvis: entrar com Discord, Google ou código no e-mail, e cuidar da própria conta. Tudo opcional: baixar e usar o Jarvis não precisa de conta.
// Sem senha e sem guardar token do Discord ou do Google: eles só dizem quem é a pessoa, uma vez, e o acesso é jogado fora.
// Variáveis na Vercel (o que faltar só some da tela de entrar):
//   KV_REST_API_URL e KV_REST_API_TOKEN: o banco (Upstash Redis, criado em Storage)
//   DISCORD_LOGIN_ID e DISCORD_LOGIN_SEGREDO · GOOGLE_LOGIN_ID e GOOGLE_LOGIN_SEGREDO
//   CONTA_EMAIL_CHAVE e CONTA_EMAIL_DE: Resend, com domínio próprio verificado
// Cada pedaço é testado em tests/conta.test.js.
const { createHash, createHmac, randomBytes, randomInt, timingSafeEqual } = require("node:crypto");
const { upstash, passou, deQuem } = require("../_banco.js");

const SITE = "https://ei-jarvis.vercel.app";
const DIAS = 30, SESSAO = DIAS * 86400, IDA = 600, CODIGO = 600, TENTATIVAS = 5;
const PC_ESPERA = 600, PC_VALE = 365 * 86400, PCS = 10, LETRAS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";  // sem I, L, O, 0 e 1: não confunde ao copiar da tela
const C_SESSAO = "__Host-jv", C_IDA = "__Host-jv-ida";
const MEIOS = {
  discord: {
    ir: "https://discord.com/oauth2/authorize", troca: "https://discord.com/api/oauth2/token", quem: "https://discord.com/api/users/@me", escopo: "identify email",
    le: (u) => ({ sub: u.id, email: u.email, certo: u.verified === true, nome: u.global_name || u.username }),
  },
  google: {
    ir: "https://accounts.google.com/o/oauth2/v2/auth", troca: "https://oauth2.googleapis.com/token", quem: "https://openidconnect.googleapis.com/v1/userinfo", escopo: "openid email profile",
    le: (u) => ({ sub: u.sub, email: u.email, certo: u.email_verified === true, nome: u.given_name || u.name }),
  },
};

const sha = (t) => createHash("sha256").update(String(t)).digest("hex");
const solto = (n = 32) => randomBytes(n).toString("base64url");
const igual = (a, b) => { const x = Buffer.from(sha(a)), y = Buffer.from(sha(b)); return timingSafeEqual(x, y); };
const limpaNome = (t) => String(t == null ? "" : t).normalize("NFC").replace(/[\p{C}<>]/gu, "").replace(/\s+/g, " ").trim().slice(0, 40);
const limpaEmail = (t) => { const e = String(t == null ? "" : t).trim().toLowerCase(); return e.length <= 254 && /^[^\s@<>"',;:\\()[\]]+@[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(e) ? e : ""; };

// Configurações que acompanham a conta: só estes quatro grupos, neste formato. O que fugir dele é recusado inteiro.
const ruim = (erro = "formato", status = 400) => { throw new Recusa(status, erro); };
const texto = (t, max) => { if (typeof t !== "string") ruim(); const x = t.replace(/\p{C}/gu, "").trim(); if (!x) ruim(); if (x.length > max) ruim("grande", 413); return x; };
const lista = (l, max, f) => { if (!Array.isArray(l)) ruim(); if (l.length > max) ruim("grande", 413); return l.map((x) => (x && typeof x === "object" ? f(x) : ruim())); };
const pares = (o, max, tam, ok = () => true) => { if (!o || typeof o !== "object" || Array.isArray(o)) ruim(); const l = Object.entries(o); if (l.length > max) ruim("grande", 413); return Object.fromEntries(l.map(([k, x]) => { const y = texto(x, tam); if (!ok(y)) ruim(); return [texto(k, 80), y]; })); };
const ehSite = (t) => { try { return ["http:", "https:"].includes(new URL(t).protocol); } catch { return false; } };
const sim = (b) => (typeof b === "boolean" ? b : ruim()), um = (t, de) => (de.includes(t) ? t : ruim());
const GRUPOS = {
  falas: (d) => ({ apelidos: pares(d.apelidos, 300, 120), correcoes: pares(d.correcoes, 300, 120), sites: pares(d.sites, 300, 500, ehSite), atalhos: lista(d.atalhos, 50, (a) => ({ frase: texto(a.frase, 300), teclas: texto(a.teclas, 60) })), em_jogo: sim(d.em_jogo) }),
  jogos: (d) => ({ lista: lista(d.lista, 500, (j) => ({ nome: texto(j.nome, 120), ativo: sim(j.ativo) })) }),
  aparencia: (d) => ({ tema: um(d.tema, ["escuro", "claro", "auto"]), tamanho: um(d.tamanho, ["pequena", "normal", "grande", "enorme"]), ilha: sim(d.ilha), musica: sim(d.musica), em_jogo: sim(d.em_jogo) }),
  notas: (d) => ({ notas: lista(d.notas, 500, (n) => ({ texto: texto(n.texto, 1000), quando: texto(n.quando, 32) })) }),
};
const quantos = { falas: (d) => Object.keys(d.apelidos).length + Object.keys(d.correcoes).length + Object.keys(d.sites).length + d.atalhos.length, jogos: (d) => d.lista.length, aparencia: () => 5, notas: (d) => d.notas.length };
class Recusa extends Error { constructor(status, erro) { super(erro); this.status = status; this.erro = erro; } }

function monta({ env = process.env, fetcher = fetch, banco, site = SITE, meios = MEIOS } = {}) {
  const v = (n) => String(env[n] || "").trim();  // valor colado com espaço ou quebra de linha
  const db = banco || (v("KV_REST_API_URL") && v("KV_REST_API_TOKEN") ? upstash(v("KV_REST_API_URL"), v("KV_REST_API_TOKEN"), fetcher) : null);
  const chaves = { discord: [v("DISCORD_LOGIN_ID"), v("DISCORD_LOGIN_SEGREDO")], google: [v("GOOGLE_LOGIN_ID"), v("GOOGLE_LOGIN_SEGREDO")] };
  const ligado = { discord: !!db && chaves.discord.every(Boolean), google: !!db && chaves.google.every(Boolean), email: !!db && !!v("CONTA_EMAIL_CHAVE") && !!v("CONTA_EMAIL_DE") };
  const voltaDe = (com) => `${site}/api/conta/volta-${com}`;
  // o código de 6 números é curto: no banco só fica embaralhado com um segredo que não está lá
  const selo = (email, cod) => createHmac("sha256", v("KV_REST_API_TOKEN") || "local").update(`${email}\n${cod}`).digest("hex");

  const cookie = (nome, valor, seg) => `${nome}=${valor}; Path=/; Max-Age=${seg}; HttpOnly; Secure; SameSite=Lax`;
  const leCookie = (req, nome) => { for (const p of String(req.headers.cookie || "").split(";")) { const i = p.indexOf("="); if (i > 0 && p.slice(0, i).trim() === nome) return p.slice(i + 1).trim(); } return ""; };
  const ip = (req) => deQuem(req, v("KV_REST_API_TOKEN"));

  async function limite(chave, max, seg) {
    if (await passou(db, `c:l:${chave}`, max, seg)) throw new Recusa(429, "muitas");
  }

  // ---- quem é
  const leConta = async (id) => { const t = id && await db("GET", `c:u:${id}`); return t ? JSON.parse(t) : null; };
  const guarda = (u) => db("SET", `c:u:${u.id}`, JSON.stringify(u));

  async function achaOuCria(meio, { sub, email, certo, nome }) {
    if (!sub) throw new Recusa(502, "falhou");
    const chave = `c:i:${meio}:${sha(sub)}`, e = certo ? limpaEmail(email) : "";  // e-mail não confirmado não junta contas nem entra na conta
    let u = await leConta(await db("GET", chave));
    if (u) return u;
    if (e) u = await leConta(await db("GET", `c:e:${sha(e)}`));
    if (!u) {
      u = { id: solto(12), nome: limpaNome(nome) || "Você", email: e, criada: new Date().toISOString(), meios: [] };
      if (e && !await db("SET", `c:e:${sha(e)}`, u.id, "NX")) {  // duas abas ao mesmo tempo, ou sobra de conta apagada
        const outra = await leConta(await db("GET", `c:e:${sha(e)}`));
        if (outra) u = outra; else await db("SET", `c:e:${sha(e)}`, u.id);
      }
    }
    if (!u.meios.some((m) => m.meio === meio)) u.meios.push({ meio, chave });
    await guarda(u);
    await db("SET", chave, u.id);
    return u;
  }

  async function abre(u) {
    const t = solto();
    await db("SET", `c:s:${sha(t)}`, u.id, "EX", SESSAO);
    await db("SADD", `c:us:${u.id}`, sha(t));
    await db("EXPIRE", `c:us:${u.id}`, SESSAO);
    return cookie(C_SESSAO, t, SESSAO);
  }
  async function dentro(req) {
    const t = leCookie(req, C_SESSAO);
    const u = db && /^[\w-]{43}$/.test(t) ? await leConta(await db("GET", `c:s:${sha(t)}`)) : null;
    if (!u) throw new Recusa(401, "entre");
    return { u, s: sha(t) };
  }
  const publico = (u) => ({ nome: u.nome, email: u.email, criada: u.criada, meios: u.meios.map((m) => m.meio) });
  async function fechaTudo(id) {
    const l = (await db("SMEMBERS", `c:us:${id}`)) || [];
    await db("DEL", `c:us:${id}`, ...l.map((s) => `c:s:${s}`));
  }

  // ---- PC ligado: o launcher mostra um código curto, a pessoa digita na conta dela e confirma. O launcher guarda só um segredo que não abre a conta:
  // com ele dá pra ver o nome e o e-mail, ler e gravar as configurações guardadas e desligar o próprio PC, mais nada. No banco fica embaralhado.
  const leCodigo = (t) => { const c = String(t == null ? "" : t).toUpperCase().replace(/[^A-Z0-9]/g, ""); return c.length === 6 && [...c].every((x) => LETRAS.includes(x)) ? c : ""; };
  const lePC = async (s) => { const t = s && await db("GET", `c:pc:${s}`); return t ? JSON.parse(t) : null; };
  async function pcsDe(id) {
    const l = [];
    for (const s of (await db("SMEMBERS", `c:up:${id}`)) || []) { const p = await lePC(s); if (p && p.u === id) l.push({ ...p, s }); else await db("SREM", `c:up:${id}`, s); }
    return l.sort((a, b) => (a.desde < b.desde ? -1 : 1));
  }
  const mostraPC = (p) => ({ id: p.id, nome: p.nome, desde: p.desde });
  async function tiraPC(id, s) { await db("DEL", `c:pc:${s}`); await db("SREM", `c:up:${id}`, s); }
  async function tiraPCs(id) { const l = (await db("SMEMBERS", `c:up:${id}`)) || []; await db("DEL", `c:up:${id}`, ...l.map((s) => `c:pc:${s}`)); }
  async function esperando(req, u, texto) {  // o PC que mostrou este código e ainda não foi ligado
    await limite(`pc:${u.id}`, 20, 3600); await limite(`pcip:${ip(req)}`, 40, 3600);
    const c = leCodigo(texto); if (!c) throw new Recusa(400, "codigo-pc");
    const k = `c:p:${selo("pc", c)}`, s = await db("GET", k), p = await lePC(s);
    if (!p || p.u) throw new Recusa(400, "codigo-pc");
    return { k, s, p };
  }
  function segredoPC(req) { const m = /^Bearer ([\w-]{43})$/.exec(String(req.headers.authorization || "")); if (!m) throw new Recusa(401, "entre"); return sha(m[1]); }

  // ---- configurações guardadas. O site só vê e apaga; quem grava é o launcher de um PC ligado
  const leGrupo = async (id, g) => { const t = await db("GET", `c:g:${id}:${g}`); return t ? JSON.parse(t) : null; };
  async function guardado(id) { const r = {}; for (const g of Object.keys(GRUPOS)) { const x = await leGrupo(id, g); if (x) r[g] = x; } return r; }
  const resumo = (r) => Object.entries(r).map(([grupo, x]) => ({ grupo, pc: x.pc, quando: x.quando, itens: quantos[grupo](x.dados) }));
  async function doPC(req) {
    const p = await lePC(segredoPC(req)), u = p && p.u ? await leConta(p.u) : null; if (!u) throw new Recusa(401, "entre");
    await limite(`g:${u.id}`, 600, 3600); return { p, u };
  }

  // ---- o que dá pra pedir
  const vai = (res, url, cookies) => { if (cookies) res.setHeader("Set-Cookie", cookies); res.setHeader("Location", url); res.status(302).end(); };
  const GET = {
    async meios(req, res) { res.status(200).json(ligado); },

    async ir(req, res) {
      const com = String(req.query.com || "");
      if (!Object.hasOwn(meios, com) || !ligado[com]) return vai(res, `${site}/entrar/?erro=desligado`);
      await limite(`ir:${ip(req)}`, 60, 3600);
      const state = solto(), prova = solto(48), q = new URLSearchParams({
        client_id: chaves[com][0], redirect_uri: voltaDe(com), response_type: "code", scope: meios[com].escopo, state,
        code_challenge: createHash("sha256").update(prova).digest("base64url"), code_challenge_method: "S256",
      });
      if (com === "google") q.set("prompt", "select_account");
      vai(res, `${meios[com].ir}?${q}`, cookie(C_IDA, `${com}.${state}.${prova}`, IDA));
    },

    async eu(req, res) { res.status(200).json(publico((await dentro(req)).u)); },
    async pcs(req, res) { res.status(200).json((await pcsDe((await dentro(req)).u.id)).map(mostraPC)); },
    async guardado(req, res) { res.status(200).json(resumo(await guardado((await dentro(req)).u.id))); },

    async dados(req, res) {
      const { u } = await dentro(req), l = (await db("SMEMBERS", `c:us:${u.id}`)) || [];
      res.setHeader("Content-Disposition", 'attachment; filename="minha-conta-jarvis.json"');
      res.status(200).json({ ...publico(u), codigo_da_conta: u.id, pcs_ligados: (await pcsDe(u.id)).map(mostraPC), navegadores_que_entraram_nos_ultimos_30_dias: l.length, configuracoes_guardadas: Object.fromEntries(Object.entries(await guardado(u.id)).map(([g, x]) => [g, { pc: x.pc, quando: x.quando, dados: x.dados }])) });
    },
  };

  async function volta(com, req, res) {
    const fim = cookie(C_IDA, "", 0), erro = (q) => vai(res, `${site}/entrar/?erro=${q}`, fim);
    if (!ligado[com]) return erro("desligado");
    const [id, seg] = chaves[com], [de, state, prova] = leCookie(req, C_IDA).split("."), q = req.query;
    if (de !== com || !state || !prova || typeof q.state !== "string" || !igual(q.state, state)) return erro("expirou");
    if (q.error || typeof q.code !== "string" || !q.code) return erro(q.error === "access_denied" ? "cancelou" : "falhou");
    try {
      await limite(`volta:${ip(req)}`, 60, 3600);
      const t = await fetcher(meios[com].troca, {
        method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json" },
        body: new URLSearchParams({ grant_type: "authorization_code", code: q.code, redirect_uri: voltaDe(com), client_id: id, client_secret: seg, code_verifier: prova }).toString(),
      });
      const tj = await t.json().catch(() => ({}));
      if (!t.ok || !tj.access_token) throw new Error(`${com} troca: ${t.status} ${String(tj.error || "").slice(0, 60)}`);
      const p = await fetcher(meios[com].quem, { headers: { Authorization: `Bearer ${tj.access_token}` } });
      if (!p.ok) throw new Error(`${com} perfil: ${p.status}`);
      const u = await achaOuCria(com, meios[com].le(await p.json()));
      vai(res, `${site}/conta/`, [fim, await abre(u)]);
    } catch (e) { if (e instanceof Recusa && e.status === 429) return erro("muitas"); console.error("conta:", e.message); erro("falhou"); }
  }
  GET["volta-discord"] = (a, b) => volta("discord", a, b);
  GET["volta-google"] = (a, b) => volta("google", a, b);

  const POST = {
    // a resposta é a mesma pra e-mail com ou sem conta: não dá pra descobrir quem usa o Jarvis
    async codigo(req, res, c) {
      if (!ligado.email) throw new Recusa(404, "desligado");
      const e = limpaEmail(c.email); if (!e) throw new Recusa(400, "email");
      await limite(`cip:${ip(req)}`, 20, 3600); await limite(`ce:${sha(e)}`, 5, 3600);
      const cod = String(randomInt(0, 1e6)).padStart(6, "0");
      await db("SET", `c:k:${sha(e)}`, selo(e, cod), "EX", CODIGO); await db("DEL", `c:kt:${sha(e)}`);
      const r = await fetcher("https://api.resend.com/emails", {
        method: "POST", headers: { Authorization: `Bearer ${v("CONTA_EMAIL_CHAVE")}`, "Content-Type": "application/json" },
        body: JSON.stringify({ from: v("CONTA_EMAIL_DE"), to: [e], subject: `${cod} é o seu código do Jarvis`, text: `Seu código pra entrar no Jarvis: ${cod}\n\nEle vale por 10 minutos e só uma vez. Não passe pra ninguém.\nSe não foi você que pediu, ignore este e-mail.` }),
      });
      if (!r.ok) { await db("DEL", `c:k:${sha(e)}`); console.error("conta: e-mail", r.status); throw new Recusa(502, "envio"); }
      res.status(200).json({ ok: 1 });
    },

    async confere(req, res, c) {
      if (!ligado.email) throw new Recusa(404, "desligado");
      const e = limpaEmail(c.email), cod = String(c.codigo || "").replace(/\D/g, "");
      if (!e || cod.length !== 6) throw new Recusa(400, "codigo");
      const k = `c:k:${sha(e)}`, kt = `c:kt:${sha(e)}`;
      await db("SET", kt, 0, "EX", CODIGO, "NX");
      if (await db("INCR", kt) > TENTATIVAS) { await db("DEL", k); throw new Recusa(429, "expirou"); }
      const certo = await db("GET", k);
      if (!certo) throw new Recusa(400, "expirou");
      if (!igual(certo, selo(e, cod))) throw new Recusa(400, "codigo");
      if (!await db("DEL", k)) throw new Recusa(400, "expirou");  // vale uma vez só, mesmo com dois pedidos juntos
      const u = await achaOuCria("email", { sub: e, email: e, certo: true, nome: e.split("@")[0] });
      res.setHeader("Set-Cookie", await abre(u)); res.status(200).json({ ok: 1 });
    },

    async nome(req, res, c) {
      const { u } = await dentro(req), n = limpaNome(c.nome); if (!n) throw new Recusa(400, "nome");
      u.nome = n;
      if (!await db("SET", `c:u:${u.id}`, JSON.stringify(u), "XX")) throw new Recusa(401, "entre");  // apagada em outra aba nesse instante: não volta
      res.status(200).json(publico(u));
    },
    async "pc-ver"(req, res, c) { const { u } = await dentro(req); res.status(200).json({ pc: (await esperando(req, u, c.codigo)).p.nome }); },
    async "pc-ligar"(req, res, c) {
      const { u } = await dentro(req), { k, s, p } = await esperando(req, u, c.codigo);
      if ((await pcsDe(u.id)).length >= PCS) throw new Recusa(409, "muitos-pcs");
      if (!await db("DEL", k)) throw new Recusa(400, "codigo-pc");  // dois cliques, ou duas pessoas com o mesmo código: só uma liga
      if (!await db("SET", `c:pc:${s}`, JSON.stringify({ u: u.id, id: solto(9), nome: p.nome, desde: new Date().toISOString() }), "EX", PC_VALE, "XX")) throw new Recusa(400, "codigo-pc");
      await db("SADD", `c:up:${u.id}`, s);
      res.status(200).json((await pcsDe(u.id)).map(mostraPC));
    },
    async "pc-tira"(req, res, c) {
      const { u } = await dentro(req), l = await pcsDe(u.id), p = l.find((x) => x.id === c.id); if (p) await tiraPC(u.id, p.s);
      res.status(200).json(l.filter((x) => x !== p).map(mostraPC));
    },
    async "guardado-apaga"(req, res, c) {
      const { u } = await dentro(req); if (typeof c.grupo !== "string" || !Object.hasOwn(GRUPOS, c.grupo)) throw new Recusa(400, "formato");
      await db("DEL", `c:g:${u.id}:${c.grupo}`); res.status(200).json(resumo(await guardado(u.id)));
    },
    async sair(req, res) {
      try { const { u, s } = await dentro(req); await db("DEL", `c:s:${s}`); await db("SREM", `c:us:${u.id}`, s); } catch (e) { if (!(e instanceof Recusa)) throw e; }
      res.setHeader("Set-Cookie", cookie(C_SESSAO, "", 0)); res.status(200).json({ ok: 1 });
    },
    async "sair-tudo"(req, res) {
      const { u } = await dentro(req); await fechaTudo(u.id); await tiraPCs(u.id);
      res.setHeader("Set-Cookie", cookie(C_SESSAO, "", 0)); res.status(200).json({ ok: 1 });
    },
    async apagar(req, res, c) {
      const { u } = await dentro(req); if (c.certeza !== "apagar") throw new Recusa(400, "certeza");
      await fechaTudo(u.id); await tiraPCs(u.id);
      await db("DEL", `c:u:${u.id}`, ...u.meios.map((m) => m.chave), ...(u.email ? [`c:e:${sha(u.email)}`] : []), ...Object.keys(GRUPOS).map((g) => `c:g:${u.id}:${g}`));
      res.setHeader("Set-Cookie", cookie(C_SESSAO, "", 0)); res.status(200).json({ ok: 1 });
    },
  };

  // só pro launcher: navegador sempre diz de que site veio num POST, e aqui isso é recusado
  const LAUNCHER = {
    async "pc-novo"(req, res, c) {
      await limite(`pcn:${ip(req)}`, 20, 3600);
      const nome = limpaNome(c.nome) || "PC", t = solto(), s = sha(t);
      for (let i = 0; i < 5; i++) {
        const cod = Array.from({ length: 6 }, () => LETRAS[randomInt(0, LETRAS.length)]).join("");
        if (!await db("SET", `c:p:${selo("pc", cod)}`, s, "EX", PC_ESPERA, "NX")) continue;
        await db("SET", `c:pc:${s}`, JSON.stringify({ nome }), "EX", PC_ESPERA);
        return res.status(200).json({ codigo: cod, segredo: t, vale: PC_ESPERA });
      }
      throw new Recusa(502, "falhou");
    },
    async "pc-estado"(req, res) {
      const s = segredoPC(req), p = await lePC(s); if (!p) throw new Recusa(401, "entre");
      if (!p.u) return res.status(200).json({ estado: "espera" });
      const u = await leConta(p.u); if (!u) { await tiraPC(p.u, s); throw new Recusa(401, "entre"); }
      await db("EXPIRE", `c:pc:${s}`, PC_VALE);
      res.status(200).json({ estado: "ligado", ...publico(u), pc: p.nome, desde: p.desde });
    },
    async "pc-guardado"(req, res) { res.status(200).json({ grupos: await guardado((await doPC(req)).u.id) }); },
    // base = a versão que este PC conhece. Se outro PC gravou depois, recusa: ninguém passa por cima sem a pessoa escolher
    async "pc-guarda"(req, res, c) {
      const { u, p } = await doPC(req); if (typeof c.grupo !== "string" || !Object.hasOwn(GRUPOS, c.grupo) || !c.dados || typeof c.dados !== "object") throw new Recusa(400, "formato");
      const dados = GRUPOS[c.grupo](c.dados), k = `c:g:${u.id}:${c.grupo}`, trava = `c:gl:${u.id}`;
      if (!await db("SET", trava, 1, "EX", 10, "NX")) throw new Recusa(409, "ocupado");
      try {
        const agora = await leGrupo(u.id, c.grupo); if ((agora ? agora.rev : "") !== String(c.base || "")) throw new Recusa(409, "mudou");
        const x = { rev: solto(9), pc: p.nome, quando: new Date().toISOString(), dados }; await db("SET", k, JSON.stringify(x));
        if (!await leConta(u.id)) { await db("DEL", k); throw new Recusa(401, "entre"); }  // a conta foi apagada nesse instante: não deixa sobra
        res.status(200).json({ rev: x.rev, quando: x.quando });
      } finally { await db("DEL", trava); }
    },
    async "pc-desliga"(req, res) { const s = segredoPC(req), p = await lePC(s); if (p) await tiraPC(p.u || "", s); res.status(200).json({ ok: 1 }); },
  };

  return async function handler(req, res) {
    res.setHeader("Cache-Control", "no-store"); res.setHeader("Referrer-Policy", "no-referrer");
    const acao = String((req.query || {}).acao || ""), launcher = req.method === "POST" && Object.hasOwn(LAUNCHER, acao), mapa = launcher ? LAUNCHER : req.method === "POST" ? POST : req.method === "GET" ? GET : {};
    try {
      if (!Object.hasOwn(mapa, acao)) throw new Recusa(404, "nada");
      if (!db && acao !== "meios" && acao !== "ir") throw new Recusa(503, "desligado");
      if (req.method === "GET") return await mapa[acao](req, res);
      if (launcher ? req.headers.origin : req.headers.origin !== site) throw new Recusa(403, "origem");  // outro site não mexe na conta de quem está dentro
      if (!/^application\/json\b/i.test(String(req.headers["content-type"] || ""))) throw new Recusa(415, "formato");
      let c = req.body; if (typeof c === "string") { try { c = JSON.parse(c); } catch { c = null; } }
      if (!c || typeof c !== "object" || JSON.stringify(c).length > (launcher && acao === "pc-guarda" ? 200000 : 2000)) throw new Recusa(400, "formato");
      await mapa[acao](req, res, c);
    } catch (e) {
      if (!(e instanceof Recusa)) console.error("conta:", acao, e.message);
      if (req.method === "GET" && acao === "ir") return vai(res, `${site}/entrar/?erro=${e instanceof Recusa ? e.erro : "falhou"}`);
      res.status(e instanceof Recusa ? e.status : 502).json({ erro: e instanceof Recusa ? e.erro : "falhou" });
    }
  };
}

let pronto;
module.exports = (req, res) => (pronto = pronto || monta())(req, res);
module.exports.monta = monta;
module.exports.MEIOS = MEIOS;
