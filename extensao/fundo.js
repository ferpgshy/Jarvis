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
      if (estado !== 'usando') poe('ligado'); if (d.usando === false && estado === 'usando') poe('ligado'); if (!d.cmd) continue; poe('usando'); let r;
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

chrome.alarms.create('liga', { periodInMinutes: 0.5 }); chrome.alarms.onAlarm.addListener(laco); chrome.runtime.onStartup.addListener(laco); chrome.runtime.onInstalled.addListener(laco);
chrome.runtime.onMessage.addListener((m, de, resp) => {
  if (de.id !== chrome.runtime.id || de.url !== chrome.runtime.getURL('janela.html')) return; (async () => {
    if (m.t === 'codigo') { await chrome.storage.local.set({ codigo: String(m.v || '').trim() }); porta = null; try { await fala('oi', {}, 4000); poe('ligado'); laco(); } catch (e) { poe(e.message); if (e.message === 'codigo_errado') await chrome.storage.local.remove('codigo'); } }
    if (m.t === 'para') await fala('para', {}, 4000).catch(() => 0); if (m.t === 'sai') { await chrome.storage.local.clear(); poe('sem_codigo'); } if (m.t === 'ver' && estado !== 'usando') { try { await fala('oi', {}, 2500); poe('ligado'); laco(); } catch (e) { poe(e.message); } } resp({ estado });
  })(); return true;
});
laco();
