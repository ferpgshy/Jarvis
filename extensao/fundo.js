// A ponta do Chrome. Só fala com o Jarvis deste PC (127.0.0.1), e só obedece mensagem assinada com o código que a pessoa colou.
const PORTAS = [47831, 47832, 47833], ENC = new TextEncoder(); let rodando = false, aba = null, porta = null, estado = 'sem_codigo';
const hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');
async function prova(codigo, texto) { const k = await crypto.subtle.importKey('raw', ENC.encode(codigo), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']); return hex(await crypto.subtle.sign('HMAC', k, ENC.encode(texto))); }
const igual = (a, b) => { if (!a || !b || a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return !d; };
const codigo = async () => (await chrome.storage.local.get('codigo')).codigo || '';
function poe(e) { estado = e; chrome.action.setBadgeText({ text: e === 'usando' ? '●' : e === 'ligado' ? '' : '!' }); chrome.action.setBadgeBackgroundColor({ color: e === 'usando' ? '#22d3ee' : '#6b5518' }); }

async function fala(rota, dado, limite) {
  const c = await codigo(); if (!c) throw new Error('sem_codigo'); const corpo = JSON.stringify(dado || {}); let erro = 'fechado';
  for (const p of porta ? [porta, ...PORTAS.filter((x) => x !== porta)] : PORTAS) {
    const nonce = crypto.randomUUID(), hora = String(Date.now());
    try {
      const r = await fetch(`http://127.0.0.1:${p}/ext/${rota}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Hora': hora, 'X-Nonce': nonce, 'X-Prova': await prova(c, [rota, hora, nonce, corpo].join('\n')) }, body: corpo, signal: AbortSignal.timeout(limite), cache: 'no-store', credentials: 'omit' });
      if (r.status === 403) { erro = 'codigo_errado'; continue; } if (!r.ok) continue; const t = await r.text(); if (!igual(r.headers.get('X-Prova'), await prova(c, nonce + '\n' + t))) { erro = 'codigo_errado'; continue; }  // outro programa fingindo ser o Jarvis
      porta = p; return JSON.parse(t);
    } catch (e) { if (e.name === 'TimeoutError' && porta === p) throw new Error('fechado'); }
  }
  porta = null; throw new Error(erro);
}
async function laco() {
  if (rodando) return; rodando = true; const vivo = setInterval(() => chrome.runtime.getPlatformInfo(() => 0), 20000);
  try {
    for (;;) {
      const d = await fala('espera', { versao: chrome.runtime.getManifest().version }, 40000); if (d.versao && d.versao !== chrome.runtime.getManifest().version && !(await recarregou(d.versao))) return;
      if (estado !== 'usando') poe('ligado'); if (d.usando === false && estado === 'usando') poe('ligado'); if (!d.cmd) continue;
      if (ESCONDIDO[d.cmd]) { ESCONDIDO[d.cmd](d.args || {}).then((r) => ({ ok: true, r }), (e) => ({ ok: false, erro: String(e.message || e).slice(0, 300) })).then((r) => fala('resposta', { id: d.id, ...r }, 15000)).catch(() => 0); continue; }  // várias pesquisas correm juntas
      poe('usando'); let r;
      try { r = { ok: true, r: await faz(d.cmd, d.args || {}) }; } catch (e) { r = { ok: false, erro: String(e.message || e).slice(0, 300) }; }
      await fala('resposta', { id: d.id, ...r }, 15000);
    }
  } catch (e) { poe(e.message === 'sem_codigo' || e.message === 'codigo_errado' ? e.message : 'fechado'); } finally { clearInterval(vivo); rodando = false; }
}
async function recarregou(v) { const { tentou } = await chrome.storage.local.get('tentou'); if (tentou === v) return true; await chrome.storage.local.set({ tentou: v }); chrome.runtime.reload(); return false; }

const PODE = /^https?:\/\//;
async function minha() { if (aba == null) aba = (await chrome.storage.session.get('aba')).aba ?? null; if (aba == null) throw new Error('Nenhuma página aberta ainda. Abra uma primeiro.'); try { return await chrome.tabs.get(aba); } catch { aba = null; await chrome.storage.session.remove('aba'); throw new Error('A aba foi fechada. Abra de novo.'); } }
async function adota(id, grupo) { aba = id; await chrome.storage.session.set({ aba }); if (grupo) try { const g = await chrome.tabs.group({ tabIds: [id] }); await chrome.tabGroups.update(g, { title: 'Jarvis', color: 'cyan' }); } catch { /* janela sem grupos */ } }
async function pronta(id, ms = 15000) { const fim = Date.now() + ms; await new Promise((r) => setTimeout(r, 350)); for (;;) { const t = await chrome.tabs.get(id); if (t.status === 'complete' || Date.now() > fim) break; await new Promise((r) => setTimeout(r, 200)); } await new Promise((r) => setTimeout(r, 350)); return chrome.tabs.get(id); }
async function roda(id, f, args) { await chrome.scripting.executeScript({ target: { tabId: id }, files: ['pagina.js'] }); const [x] = await chrome.scripting.executeScript({ target: { tabId: id }, func: (n, a) => { try { return { r: globalThis.__jarvis[n](...a) }; } catch (e) { return { erro: String(e.message || e) }; } }, args: [f, args] }); if (!x || !x.result) throw new Error('Essa página não deixa.'); if (x.result.erro) throw new Error(x.result.erro); return x.result.r; }
// o Jarvis manda junto o site que a pessoa liberou: se a aba já está em outro, nada acontece
async function noSite(site) { const t = await minha(), u = new URL(t.url || 'about:blank'); if (!PODE.test(u.href)) throw new Error('Nessa página eu não mexo.'); if (u.hostname !== site) throw new Error('A página foi pra outro site: ' + u.hostname); return t.id; }
async function faz(cmd, a) {
  if (cmd === 'abre') { if (!PODE.test(a.url)) throw new Error('Só abro endereço http ou https.'); let t = null; try { t = await minha(); } catch { /* ainda não tem */ } if (t) await chrome.tabs.update(t.id, { url: a.url }); else { t = await chrome.tabs.create({ url: a.url, active: true }); await adota(t.id, true); } const f = await pronta(t.id); return { url: f.url, titulo: f.title }; }
  if (cmd === 'pega') { const [t] = await chrome.tabs.query({ active: true, lastFocusedWindow: true }); if (!t || !PODE.test(t.url || '')) throw new Error('A aba da frente não é uma página que eu possa usar.'); if (a.site) { if (new URL(t.url).hostname !== a.site) throw new Error('A aba da frente mudou.'); await adota(t.id, false); } return { url: t.url, titulo: t.title }; }
  if (cmd === 'onde') { const t = await minha(); return { url: t.url, titulo: t.title }; }
  if (cmd === 'solta') { aba = null; await chrome.storage.session.remove('aba'); poe('ligado'); return true; }
  if (cmd === 'volta') { const t = await minha(); await chrome.scripting.executeScript({ target: { tabId: t.id }, func: () => history.back() }); const f = await pronta(t.id); if (f.url === t.url) throw new Error('Não tem página anterior.'); return { url: f.url, titulo: f.title }; }
  const id = await noSite(a.site);
  if (cmd === 'le') return roda(id, 'le', []); if (cmd === 'rola') { await roda(id, 'rola', [a.sentido]); await new Promise((r) => setTimeout(r, 500)); return true; }
  if (cmd === 'clica') await roda(id, 'clica', [a.n, a.nome, !!a.avisado]); else if (cmd === 'escreve') await roda(id, 'escreve', [a.n, a.nome, a.texto, !!a.vai]); else if (cmd === 'escolhe') await roda(id, 'escolhe', [a.n, a.nome, a.texto]); else throw new Error('Não conheço esse comando.');
  const f = await pronta(id); return { url: f.url, titulo: f.title };
}

// ---------- pesquisar numa janela só dele ----------
// Sempre uma janela nova, minimizada: abre, lê e fecha. As janelas e guias da pessoa ele não usa, não fecha e não passa pra frente. Nunca clica nem resolve verificação de robô.
let livres = [], minhas = {}, casa = 0, usando = 0, vez = Promise.resolve(), faxina = 0; const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
const anota = () => chrome.storage.session.set({ guias: minhas }), abertura = (u) => /^http:\/\/127\.0\.0\.1:4783[123]\/pesquisando$/.test(u || '');
const dele = async (id) => { const t = await chrome.tabs.get(+id).catch(() => null); return t && t.windowId === minhas[id] ? t : null; };  // a pessoa arrastou a guia pra janela dela? agora é dela
async function novaGuia() {
  while (livres.length) { const t = await dele(livres.pop()); if (t) return t.id; }
  let t; if (casa && await chrome.windows.get(casa).catch(() => null)) t = await chrome.tabs.create({ windowId: casa, url: 'about:blank', active: false });
  else {  // navegador que estava fechado: uma janelinha por guia, porque a primeira janela comum traria de volta as guias que a pessoa deixou
    // nasce minimizada: com "focused: false" o Windows subia a janela da pessoa por cima do programa que ela estava usando (medido em 23/12/2026, no Brave). O update é porque às vezes ela nasce só atrás
    const comum = (await chrome.windows.getAll({ windowTypes: ['normal'] })).length > 0, j = await chrome.windows.create({ url: 'about:blank', type: comum ? 'normal' : 'popup', state: 'minimized' }); await chrome.windows.update(j.id, { state: 'minimized' }); casa = comum ? j.id : 0; t = j.tabs[0];
  }
  minhas[t.id] = t.windowId; await anota(); await chrome.tabs.update(t.id, { muted: true }).catch(() => 0); return t.id;
}
const guia = () => { clearTimeout(faxina); usando++; const p = vez.then(novaGuia); vez = p.catch(() => 0); return p.catch((e) => { usando--; throw e; }); };
function devolve(id) { usando--; livres.push(id); clearTimeout(faxina); faxina = setTimeout(() => { vez = vez.then(limpa).catch(() => 0); }, 15000); }  // uma resposta faz várias pesquisas: abrir e fechar a cada uma piscava
async function limpa() {  // fecha guia por guia, só as que ele abriu: sem nenhuma, a janela some sozinha
  if (usando) return; livres = []; casa = 0; for (const id of Object.keys(minhas)) if (await dele(id)) await chrome.tabs.remove(+id).catch(() => 0); minhas = {}; await anota();
  for (const j of await chrome.windows.getAll({ populate: true })) if (j.tabs.length === 1 && abertura(j.tabs[0].url)) await chrome.windows.remove(j.id).catch(() => 0);  // a janelinha que ligou o navegador
}
async function sobras() { minhas = (await chrome.storage.session.get('guias')).guias || {}; if (Object.keys(minhas).length) await limpa(); }  // a extensão dormiu no meio
async function carregou(id, ms) { const fim = Date.now() + ms; await dorme(250); while (Date.now() < fim && (await chrome.tabs.get(id)).status !== 'complete') await dorme(120); return chrome.tabs.get(id); }
function achados(n) {  // roda na página do buscador, seja ele qual for: título com link pra fora, e o texto que vem junto
  const casa = location.hostname.replace(/^www\./, '').split('.').slice(-2).join('.'), itens = [], vistos = new Set();
  const real = (h) => { try { let u = new URL(h, location.href); const p = u.searchParams; if (/\/ck\/a/.test(u.pathname) && (p.get('u') || '').startsWith('a1')) u = new URL(decodeURIComponent(escape(atob(p.get('u').slice(2).replace(/-/g, '+').replace(/_/g, '/'))))); else if (p.get('uddg')) u = new URL(p.get('uddg')); else if (u.pathname === '/url' && (p.get('q') || p.get('url'))) u = new URL(p.get('q') || p.get('url')); return u; } catch { return null; } };
  for (const a of document.querySelectorAll('a[href]')) {
    const t = a.querySelector('h1,h2,h3,.title,[class*="title"]') || a.closest('h2,h3'); if (!t || a.closest('#tads,#tadsb,#bottomads,[data-text-ad],.b_ad,[data-testid="ad"],[data-type="ad"]')) continue; const nome = t.innerText.replace(/\s+/g, ' ').trim(), u = real(a.getAttribute('href'));
    if (nome.length < 3 || !u || !/^https?:$/.test(u.protocol) || u.hostname.endsWith(casa) || vistos.has(u.href)) continue; vistos.add(u.href); let c = a, s = '';
    for (let i = 0; i < 7 && c.parentElement; i++) { c = c.parentElement; if (c.querySelectorAll('h3,h2').length > 1 || c === document.body) break; s = c.innerText; if (s.length > nome.length + 90) break; }
    itens.push({ titulo: nome.slice(0, 200), url: u.href.slice(0, 1500), trecho: s.replace(nome, '').replace(/\s+/g, ' ').trim().slice(0, 900) }); if (itens.length >= n) break;
  }
  return { itens, robo: !itens.length && (/^\/sorry\//.test(location.pathname) || !!document.querySelector('#captcha-form,iframe[src*="recaptcha"],iframe[src*="hcaptcha"],iframe[src*="turnstile"],[class*="anomaly"],[class*="captcha"],[id*="captcha"]') || (document.body.innerText.length < 1500 && /n[aã]o (?:é|sou) um rob[oô]|not a robot|tr[aá]fego incomum|unusual traffic/i.test(document.body.innerText))) };
}
const ESCONDIDO = {
  busca: async (a) => {
    const id = await guia(); try {
      if (a.url) await chrome.tabs.update(id, { url: a.url }); else await chrome.search.query({ text: a.q, tabId: id }); let t = await carregou(id, 9000), r = { itens: [] };
      for (let i = 0; i < 5 && !r.itens.length && !r.robo; i++) { if (i) await dorme(400); const [x] = await chrome.scripting.executeScript({ target: { tabId: id }, func: achados, args: [a.n || 6] }); r = x?.result || r; } t = await chrome.tabs.get(id); return { ...r, site: new URL(t.url).hostname };
    } finally { devolve(id); }
  },
  folheia: async (a) => Promise.all((a.urls || []).slice(0, 4).map(async (u) => {
    if (!PODE.test(u)) return { de: u }; const id = await guia(); try { await chrome.tabs.update(id, { url: u }); await carregou(id, 7000); const r = await roda(id, 'le', []); return { de: u, url: r.url, titulo: r.titulo, texto: r.texto }; } catch { return { de: u }; } finally { devolve(id); }
  })),
};

chrome.alarms.create('liga', { periodInMinutes: 0.5 }); chrome.alarms.onAlarm.addListener(laco); chrome.runtime.onStartup.addListener(laco); chrome.runtime.onInstalled.addListener(laco);
chrome.runtime.onMessage.addListener((m, de, resp) => {
  if (de.id !== chrome.runtime.id || de.url !== chrome.runtime.getURL('janela.html')) return; (async () => {
    if (m.t === 'codigo') { await chrome.storage.local.set({ codigo: String(m.v || '').trim() }); porta = null; try { await fala('oi', {}, 4000); poe('ligado'); laco(); } catch (e) { poe(e.message); if (e.message === 'codigo_errado') await chrome.storage.local.remove('codigo'); } }
    if (m.t === 'para') await fala('para', {}, 4000).catch(() => 0); if (m.t === 'sai') { await chrome.storage.local.clear(); poe('sem_codigo'); } if (m.t === 'ver' && estado !== 'usando') { try { await fala('oi', {}, 2500); poe('ligado'); laco(); } catch (e) { poe(e.message); } } resp({ estado });
  })(); return true;
});
sobras().finally(laco);
