'use strict';
// A ponte: esta página é a tela e o teclado, quem pensa e responde é o PC da pessoa. O que sai daqui já vai cifrado pro PC dela, e o site só carrega.
// Por cima dela roda a MESMA janela do chat que o Jarvis mostra no PC: o fetch de "/api/..." vira um pedido pela ponte.
const PONTE = (() => {
  const real = window.fetch.bind(window), C = CIFRA, espera = (ms) => new Promise((r) => setTimeout(r, ms)), RAJADA = 320000, GUARDA = 6e6;
  const L = { pc: null, chave: null, b: null, fim: 0, vale: 0, canal: null, corta: null, ouvindo: false, ses: null, estado: 'parada', pulso: null, ida: 0, ligando: null, ritmo: 550, aperto: null, quieto: 0 };
  class Caiu extends TypeError {}  // o chat já sabe o que fazer quando o Jarvis não responde: é este tipo de erro
  const muda = (e, x) => { if (L.estado === e && !x) return; L.estado = e; L.motivo = x || ''; dispatchEvent(new CustomEvent('ponte', { detail: e })); };

  // ---------- as chaves deste navegador, uma por PC ----------
  const banco = () => new Promise((ok, ruim) => { const r = indexedDB.open('jarvis-ponte', 1); r.onupgradeneeded = () => r.result.createObjectStore('pcs', { keyPath: 'id' }); r.onsuccess = () => ok(r.result); r.onerror = () => ruim(r.error); });
  const nela = async (modo, f) => { const d = await banco(); try { return await new Promise((ok, ruim) => { const t = d.transaction('pcs', modo), r = f(t.objectStore('pcs')); t.oncomplete = () => ok(r.result); t.onerror = t.onabort = () => ruim(t.error); }); } finally { d.close(); } };
  const guardado = (id) => nela('readonly', (s) => s.get(id)), guarda = (x) => nela('readwrite', (s) => s.put(x)), esquece = (id) => nela('readwrite', (s) => s.delete(id));

  // ---------- falar com o site ----------
  async function site(acao, corpo) {
    let r; try { r = await real('/api/ponte/' + acao, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), cache: 'no-store', credentials: acao === 'abre' ? 'same-origin' : 'omit' }); } catch { throw Object.assign(new Caiu('sem internet'), { rede: true }); }
    const j = await r.json().catch(() => ({})); if (!r.ok) throw Object.assign(new Caiu(j.erro || 'falhou'), { status: r.status, erro: j.erro || 'falhou' }); return j;
  }
  const bilhete = (novo) => (!novo && L.b && Date.now() < L.vale - 60000 ? L.b : (L.pegando ||= pega().finally(() => { L.pegando = null; })));
  async function pega() { const d = await site('abre', { pc: L.pc.id, ...(L.b ? { antes: L.b } : {}) }), trocou = d.canal !== L.canal; L.b = d.bilhete; L.vale = Date.now() + d.vale * 1000; L.dados = d; L.canal = d.canal; L.ritmo = d.ritmo; if (trocou) L.corta?.abort(); return L.b; }
  /** Entrega pedaços. -> quantos ouviram (0: o PC está desligado ou o Jarvis fechado) */
  async function entrega(q) {
    for (let v = 0; ; v++) {
      try { const r = await site('manda', { b: await bilhete(), q }); L.ritmo = r.ritmo; return r.n; }
      catch (e) { if (e.status === 401 && v < 2) { L.b = v ? null : L.b; await bilhete(true); continue; } if ((e.erro === 'devagar' || e.rede || e.status >= 500 && e.erro !== 'desligado') && v < 5) { await espera(500 * 2 ** v); continue; } throw e; }
    }
  }

  // ---------- ouvir ----------
  async function ouve() {
    if (L.ouvindo) return; L.ouvindo = true; let cansa = 800;
    try {
      while (L.pc) {
        const t0 = Date.now(); let eu;
        try {
          await bilhete(); eu = L.corta = new AbortController(); const r = await real(L.dados.banco + '/subscribe/' + L.canal, { method: 'POST', headers: { Authorization: 'Bearer ' + L.dados.chave, Accept: 'text/event-stream' }, signal: eu.signal, cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' });
          if (!r.ok) { if (r.status === 401 || r.status === 403) L.vale = 0; throw new Caiu('ouvir'); }
          const le = r.body.pipeThrough(new TextDecoderStream()).getReader(); let b = '';
          for (;;) { const { done, value } = await le.read(); if (done) break; b += value; let k; while ((k = b.indexOf('\n')) >= 0) { const l = b.slice(0, k).trim(); b = b.slice(k + 1); if (l.startsWith('data: subscribe,')) { cansa = 800; aoOuvir(); } else if (l.startsWith('data: message,')) chegou(l.slice(l.indexOf(',', 14) + 1)); } if (b.length > 3e6) break; }
        } catch (e) { if (e.status === 401 || e.status === 404) { L.ouvindo = false; muda(e.status === 404 ? 'sempc' : 'entre'); return; } }
        L.pronto = null; if (!L.pc) break; if (eu?.signal.aborted) continue; if (document.hidden) await new Promise((r) => { document.addEventListener('visibilitychange', r, { once: true }); setTimeout(r, 60000); }); else if (Date.now() - t0 < 60000) { await espera(cansa); cansa = Math.min(30000, cansa * 2); }
      }
    } finally { L.ouvindo = false; }
  }
  let _ouviu = []; const aoOuvir = () => { L.pronto = true; _ouviu.splice(0).forEach((f) => f()); const s = L.ses; if (!s) return; if (s.canal === L.canal) pedeDeNovo(s); else { s.canal = L.canal; diz({ eco: 1, ate: s.entra }); } };  // canal novo: o PC só passa a responder nele quando um pedaço bem fechado chega por lá
  const pedeDeNovo = async (s) => { const de = s.entra; await entrega([{ t: 'rep', s: s.sid, de, k: await s.carimba('b', de) }]).catch(() => 0); };
  const escutando = async () => { ouve(); if (!L.pronto) await Promise.race([new Promise((r) => _ouviu.push(r)), espera(12000).then(() => { throw new Caiu('ouvir'); })]); };

  // ---------- os recados soltos (antes de ter uma ligação) e os pedaços fechados ----------
  const esperando = new Map(); let fila = Promise.resolve();
  const aguarda = (tipos, ms) => new Promise((ok, ruim) => { const x = { ok, tipos }, t = setTimeout(() => { esperando.delete(x); ruim(new Caiu('demorou')); }, ms); esperando.set(x, t); });
  function chegou(t) {
    let d; try { d = JSON.parse(t); } catch { return; } if (d.v !== 1 || !Array.isArray(d.f)) return;
    for (const f of d.f) {
      if (!f || typeof f !== 'object') continue;
      if (f.t === 'x') { fila = fila.then(() => pedaco(f)).catch(() => 0); continue; }
      if (f.t === 'rep') { const s = L.ses; if (s && f.s === s.sid && Number.isInteger(f.de)) s.carimba('p', f.de).then((k) => { if (k === f.k && L.ses === s) repete(f.de); }).catch(() => 0); continue; }
      if (f.t === 'perdi') { if (L.ses && f.s === L.ses.sid) recomeca(); continue; }
      for (const [x, tm] of esperando) if (x.tipos.includes(f.t)) { clearTimeout(tm); esperando.delete(x); x.ok(f); break; }
    }
  }
  async function pedaco(f) {
    const s = L.ses; if (!s || f.s !== s.sid || !Number.isInteger(f.q) || f.q < s.entra || f.q > s.entra + 4000 || s.espera.has(f.q)) return;
    let ms; try { ms = await C.desempacota(await s.abre(f.q, C.de64(f.d))); } catch { return; }  // mexido no caminho: como se não tivesse vindo
    s.espera.set(f.q, ms); L.visto = Date.now(); if (L.estado !== 'ligada') muda('ligada');
    while (s.espera.has(s.entra)) { const q = s.espera.get(s.entra); s.espera.delete(s.entra); s.entra++; for (const m of q) recebe(m); }
    if (s.espera.size && Date.now() - s.pediu > 1200) { s.pediu = Date.now(); pedeDeNovo(s); }
  }
  function recebe(m) {
    if (m.fim) { const tirou = m.fim === 'tirou'; L.ses = null; saida.length = 0; L.pulso = null; caem(); if (tirou) esquece(L.pc.id).catch(() => 0); muda(tirou ? 'novo' : 'desligado'); return; }  // o PC avisou, por dentro da cifra
    if (m.p) { L.pulso = m.p; _pul.splice(0).forEach((f) => f()); return; }
    const p = pedidos.get(m.i); if (!p) return; if (p.t0) { idas.push(Date.now() - p.t0); if (idas.length > 8) idas.shift(); L.ida = Math.min(...idas); p.t0 = 0; }  // o mais rápido dos últimos: os outros esperaram o PC pensar, não o caminho
    if (m.s) p.abre(m); if (m.d != null) p.poe(m.d); if (m.b != null) p.poe(C.de64(m.b)); if (m.f) { p.fecha(); pedidos.delete(m.i); }
  }

  // ---------- a ligação ----------
  let _pul = []; const idas = [], pedidos = new Map(); let nPed = 1;
  async function liga() {
    if (L.ses) return L.ses; if (L.ligando) return L.ligando;
    L.ligando = (async () => {
      muda('ligando'); const g = L.chave = await guardado(L.pc.id); if (!g) { muda('novo'); throw new Caiu('novo'); }
      await escutando(); const eb = await C.par(), meu = { e: eb, eb: await C.publica(eb), rb: C.solto(16) }, nav = await C.id(g.pub);
      let torta = 0;
      for (let v = 0; v < 3; v++) {
        const volta = aguarda(['ola', 'quem'], 7000); volta.catch(() => 0); const n = await entrega([{ t: 'oi', n: nav, e: C.b64(meu.eb), r: C.b64(meu.rb) }]); if (!n) { if (v < 1) { await espera(1500); continue; } muda('desligado'); throw new Caiu('desligado'); }
        let r; try { r = await volta; } catch { continue; }
        if (r.t === 'quem') { muda('novo'); throw new Caiu('novo'); }
        let k, ola; try { k = await C.aperto(L.pc.id, g, meu, r); ola = await C.desempacota(await k.abre(0, C.de64(r.d))); } catch { if (++torta < 3) { v--; continue; } muda('trocou'); throw new Caiu('trocou'); }  // resposta velha, ou de quem não tem a chave do PC desta pessoa: não vale nada, e a chave daqui fica
        L.ses = { ...k, canal: L.canal, entra: 1, sai: 0, espera: new Map(), pediu: 0, guardou: new Map(), tam: 0 }; L.pc.versao = ola[0].ola.versao; L.pc.nome = ola[0].ola.pc || L.pc.nome; g.visto = Date.now(); guarda(g).catch(() => 0);
        muda('ligada'); diz({ dorme: document.hidden }); return L.ses;
      }
      muda('desligado'); throw new Caiu('desligado');
    })(); try { return await L.ligando; } finally { L.ligando = null; }
  }
  /** O Jarvis reiniciou, ou dormiu tempo demais: aperta a mão de novo. O que acabou de ser pedido vai outra vez; o que estava no meio avisa quem pediu, e o chat retoma sozinho. */
  function recomeca() {
    const outra = []; for (const [i, p] of pedidos) if (!p.veio && p.msg && (p.msg.m === 'GET' || Date.now() - p.em < 4000)) outra.push(p.msg); else { pedidos.delete(i); p.cai(new Caiu('caiu')); }
    L.ses = null; saida.length = 0; liga().then(() => diz(...outra), caem);
  }
  function caem() { for (const [i, p] of pedidos) { pedidos.delete(i); p.cai(new Caiu('caiu')); } }

  // ---------- mandar: junta o que sai no mesmo instante ----------
  const saida = []; let indo = false;
  function diz(...ms) { saida.push(...ms); if (!indo) { indo = true; setTimeout(leva, 12); } }
  async function leva() {
    try {
      while (saida.length) {
        const s = L.ses || await liga(), lote = []; let n = 0;
        while (saida.length && lote.length < 12 && n < 560000) { const ms = []; let t = 0; while (saida.length && (!ms.length || t + (saida[0].c || saida[0].b || '').length < 440000)) { const m = saida.shift(); t += (m.c || m.b || '').length + 200; ms.push(m); } const q = s.sai++, f = { t: 'x', s: s.sid, q, d: C.b64(await s.fecha(q, await C.empacota(ms))) }; s.guardou.set(q, f); s.tam += f.d.length; lote.push(f); n += f.d.length; }
        while (s.tam > GUARDA && s.guardou.size > 1) { const [k, f] = s.guardou.entries().next().value; s.guardou.delete(k); s.tam -= f.d.length; }
        await poe(s, lote);
      }
    } catch (e) { saida.length = 0; caem(); if (e.erro) muda(['cheio', 'cheio-conta', 'desligado'].includes(e.erro) ? e.erro === 'desligado' ? 'fora' : 'cheio' : e.status === 401 ? 'entre' : e.status === 404 ? 'sempc' : L.estado, e.erro); else if (L.estado === 'ligada') muda('desligado'); }
    finally { indo = false; if (saida.length) diz(); }
  }
  async function poe(s, lote) { for (let v = 0; v < 4; v++) { if (L.ses !== s) return; if (await entrega(lote)) return; await espera(700 * 2 ** v); } L.ses = null; muda('desligado'); throw new Caiu('desligado'); }  // ninguém ouviu: o PC desligou, dormiu ou ficou sem internet
  function repete(de) { const s = L.ses, l = [...s.guardou.values()].filter((f) => f.q >= de).slice(0, 12); if (!l.length) return; if (l[0].q !== de) { recomeca(); return; } poe(s, l).catch(caem); }

  // ---------- o fetch do chat ----------
  async function pede(u, o = {}) {
    const url = new URL(u, location.origin), rota = url.pathname.slice(5), q = Object.fromEntries(url.searchParams), m = (o.method || 'GET').toUpperCase(); if (o.signal?.aborted) throw new DOMException('parou', 'AbortError');
    const daqui = AQUI[rota]; if (daqui) return daqui(q, o); return vai(rota, q, m, o.body, o.signal);
  }
  const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { 'Content-Type': 'application/json' } });
  async function vai(rota, q, m, corpo, sinal) {
    if (L.estado === 'desligado' && !L.ligando) await liga();
    const i = nPed++, cru = corpo != null && typeof corpo !== 'string'; let abriu, caiu, ctl; const r = new Promise((a, b) => { abriu = a; caiu = b; });
    const corpoR = new ReadableStream({ start(c) { ctl = c; }, cancel() { if (pedidos.delete(i)) diz({ i, x: 1 }); } }), enc = new TextEncoder(); 
    const p = { t0: Date.now(), em: Date.now(), n: 0, veio: false, msg: cru ? null : { i, m, u: rota, q, ...(corpo != null ? { b: corpo } : {}) }, abre: (x) => { p.veio = true; abriu(new Response(corpoR, { status: x.s >= 200 && x.s < 600 ? x.s : 502, headers: { 'Content-Type': String(x.t || 'application/json') } })); }, poe: (x) => { try { ctl.enqueue(typeof x === 'string' ? enc.encode(x) : x); } catch { /* já fechou */ } }, fecha: () => { try { ctl.close(); } catch { /* já fechou */ } }, cai: (e) => { if (p.veio) { try { ctl.error(e); } catch { /* já fechou */ } } else caiu(e); } };
    sinal?.addEventListener('abort', () => { if (pedidos.delete(i)) { diz({ i, x: 1 }); p.cai(new DOMException('parou', 'AbortError')); } }, { once: true });
    if (cru) {
      const b = new Uint8Array(await new Response(corpo).arrayBuffer()); if (b.length > 12e6) return json({ erro: 'Pelo site vai até 12 MB por arquivo. No PC vai até 25.' }, 413);
      pedidos.set(i, p); diz({ i, m, u: rota, q }); for (let k = 0; k === 0 || k < b.length; k += RAJADA) diz({ i, c: C.b64(b.subarray(k, k + RAJADA)), ...(k + RAJADA >= b.length ? { f: 1 } : {}) });
    } else { pedidos.set(i, p); diz(p.msg); }
    return r;
  }
  /** O que é do aparelho de quem está usando, e não do PC. */
  const AQUI = {
    async pulso() { if (L.estado !== 'ligada') { if (L.estado === 'desligado' && Date.now() - L.quieto > 15000 && !document.hidden) { L.quieto = Date.now(); liga().catch(() => 0); } throw new Caiu('fora'); } if (!L.pulso) await Promise.race([new Promise((r) => _pul.push(r)), espera(6000)]); if (!L.pulso) throw new Caiu('fora'); return json({ ...L.pulso, abrir: null, vivo: null, ponte: null }); },
    async link(q, o) { const { url } = JSON.parse(o.body); if (!/^https?:\/\//i.test(url)) return json({ erro: 'Esse link eu não abro.' }, 422); if (/^https?:\/\/(?:localhost|127\.|\[::1\]|[^/]*\.localhost)/i.test(url)) return json({ erro: 'Essa página mora no seu PC, então só abre no navegador de lá. Aqui você vê ela pela prévia.' }, 422); window.open(url, '_blank', 'noopener,noreferrer'); return json({ ok: true }); },
    async cola() { try { return json({ texto: await navigator.clipboard.readText() }); } catch { return json({ erro: 'O navegador não deixou colar. Usa o colar do teclado.' }, 422); } },
    async 'imagem/salva'(q, o) { const { id } = JSON.parse(o.body), r = await vai('imagem', { id: String(id) }, 'GET'); if (!r.ok) return r; const b = await r.blob(), a = document.createElement('a'), n = 'jarvis-' + String(id).replace(/\W/g, '') + (/png|mp4|webm/.exec(b.type) ? '.' + /png|mp4|webm/.exec(b.type)[0] : '.jpg'); a.href = URL.createObjectURL(b); a.download = n; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 30000); return json({ nome: n }); },
  };

  // ---------- as imagens da conversa ----------
  const fotos = new Map(); const olho = 'IntersectionObserver' in window ? new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { olho.unobserve(e.target); traz(e.target); } }, { rootMargin: '300px' }) : null, alvo = new WeakMap();
  function foto(img, url) { alvo.set(img, url); img.classList.add('chegando'); if (fotos.has(url)) traz(img); else if (olho) olho.observe(img); else traz(img); }
  function urlDe(url) { if (!fotos.has(url)) { const p = pede(url).then(async (r) => { if (!r.ok) throw new Error('foto'); return URL.createObjectURL(await r.blob()); }); p.catch(() => fotos.delete(url)); fotos.set(url, p); if (fotos.size > 60) { const [k, v] = fotos.entries().next().value; fotos.delete(k); v.then(URL.revokeObjectURL, () => 0); } } return fotos.get(url); }
  async function traz(img) { try { img.src = await urlDe(alvo.get(img)); } catch { img.dispatchEvent(new Event('error')); } finally { img.classList.remove('chegando'); } }

  // ---------- entrar pela primeira vez ----------
  async function pares(nome, mostra) {
    muda('entrando'); await escutando(); const k = await C.par(), pub = await C.publica(k), nb = C.solto(16), volta = aguarda(['par2', 'par4'], 15000); volta.catch(() => 0);
    if (!await entrega([{ t: 'par1', p: C.b64(pub), c: C.b64(await C.trato(pub, nb)), m: nome }])) { muda('desligado'); throw new Caiu('desligado'); }
    const r = await volta; if (r.t === 'par4') throw Object.assign(new Caiu('par'), { erro: r.x }); const pc = C.de64(r.p, 65), np = C.de64(r.r, 16), num = await C.numero(L.pc.id, pub, pc, nb, np), fim = aguarda(['par4'], 155000); fim.catch(() => 0);
    await entrega([{ t: 'par3', r: C.b64(nb) }]); mostra(num); const s = await fim; if (!s.ok) throw Object.assign(new Caiu('par'), { erro: s.x || 'nao' });
    const chave = await C.deriva(await C.junta(k, pc), await C.resumo('par', L.pc.id, pub, pc, nb, np), 'par', 32); if (!C.igual(await C.mac(chave, 'sim'), C.de64(s.k))) throw Object.assign(new Caiu('par'), { erro: 'mexeram' });
    return { id: L.pc.id, par: k, pub, pc, desde: Date.now() };
  }
  /** O QR (ou o link) que a tela do PC mostrou. O segredo vem depois do #, que o navegador nunca manda pro site. */
  async function peloConvite(nome, [, hash, seg]) {
    muda('entrando'); await escutando(); const k = await C.par(), pub = await C.publica(k), nb = C.solto(16), s = C.de64(seg, 16), volta = aguarda(['qr2'], 15000); volta.catch(() => 0);
    if (!await entrega([{ t: 'qr1', p: C.b64(pub), r: C.b64(nb), m: nome, k: C.b64(await C.mac(s, 'qr-navegador', L.pc.id, pub, nb, nome)) }])) { muda('desligado'); throw new Caiu('desligado'); }
    const r = await volta; if (!r.ok) throw Object.assign(new Caiu('par'), { erro: 'convite' }); const pc = C.de64(r.p, 65), np = C.de64(r.r, 16);
    if (!C.igual((await C.resumo('pc', pc)).slice(0, 16), C.de64(hash, 16)) || !C.igual(await C.mac(s, 'qr-pc', L.pc.id, pub, pc, nb, np), C.de64(r.k))) throw Object.assign(new Caiu('par'), { erro: 'mexeram' });
    return { id: L.pc.id, par: k, pub, pc, desde: Date.now() };
  }

  document.addEventListener('visibilitychange', () => { if (!L.pc || L.estado === 'parada') return; if (document.hidden) { L.dorme = setTimeout(() => L.ses && diz({ dorme: true }), 8000); return; } clearTimeout(L.dorme); if (L.ses) { diz({ dorme: false }); if (!L.pronto) L.corta?.abort(); } else if (['desligado', 'ligada'].includes(L.estado)) liga().catch(() => 0); });
  addEventListener('online', () => L.pc && liga().catch(() => 0));
  // A tela só diz "ligado" se for verdade. Um toque de leve, por dentro da cifra, quando faz um minuto sem novidade ou quando um pedido demora: se algum pedaço se perdeu, os dois lados percebem pelo número. Sem resposta, aperta a mão de novo.
  setInterval(() => {
    if (!L.ses || L.estado !== 'ligada' || document.hidden) return; const a = Date.now(), visto = L.visto || 0; if (L.toquei > visto) { if (a - L.toquei > 11000) { L.toquei = 0; recomeca(); } else if (a - L.toquei > 4500 && L.tocou < 2) { L.tocou = 2; diz({ eco: 1, ate: L.ses.entra }); } return; }
    let toca = a - visto > 60000; for (const p of pedidos.values()) if (!p.veio && a - p.em > [3000, 9000, 30000, 1 / 0][p.n]) { p.n++; toca = true; } if (toca) { L.toquei = a; L.tocou = 1; diz({ eco: 1, ate: L.ses.entra }); }
  }, 1500);
  return {
    L, real, site, guardado, guarda, esquece, liga, diz, foto, urlDe, vai, json, AQUI, pares, peloConvite, espera, Caiu,
    escolhe(pc) { if (L.pc && L.pc.id !== pc.id) { L.ses = null; L.b = null; L.canal = null; } L.pc = pc; }, async sai() { const id = L.pc.id; try { if (L.ses) { await Promise.race([vai('chrome', {}, 'GET'), espera(6000)]); diz({ esquece: true }); await espera(900); } } catch { /* PC desligado: ele tira sozinho depois de 90 dias sem uso, ou a pessoa tira lá */ } finally { await esquece(id); L.ses = null; try { localStorage.removeItem('rascunhos'); } catch { /* sem espaço */ } } },
    instala() { window.fetch = (u, o) => (typeof u === 'string' && u.startsWith('/api/') ? pede(u, o) : real(u, o)); },
  };
})();
window.PONTE = PONTE;
