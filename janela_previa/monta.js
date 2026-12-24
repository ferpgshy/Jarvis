'use strict';
// Monta na hora, dentro da página, um projeto em React, JSX ou TypeScript que ainda não passou por "npm install" nem "build".
// Só existe na prévia do Jarvis: nenhum arquivo do projeto muda. O React vem daqui mesmo; outra biblioteca vem do esm.sh, pela internet.
(() => {
  const eu = document.currentScript, versoes = JSON.parse(eu.dataset.versoes || '{}'), mods = new Map(), fora = new Map(Object.entries(window.__jarvisReact));
  const env = { MODE: 'development', DEV: true, PROD: false, SSR: false, BASE_URL: '/', NODE_ENV: 'development', PUBLIC_URL: '' }, daqui = (q) => /^(?:\.{0,2}\/|@\/|~\/)/.test(q);
  const erro = (t) => { const e = new Error(t); e.__jarvis = t; return e; };
  const folha = (l) => new Promise((ok) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: l, onload: ok, onerror: ok }); document.head.append(e); });
  async function tailwind(texto) {
    const novo = /@import\s+["']tailwindcss/.test(texto), s = document.createElement('style'); s.type = 'text/tailwindcss'; s.textContent = texto; document.head.append(s);
    await new Promise((ok) => { const j = document.createElement('script'); j.src = novo ? 'https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4' : 'https://cdn.tailwindcss.com'; j.onload = ok; j.onerror = () => { window.__jarvisOlho?.('Não consegui baixar o Tailwind. O PC está com internet?'); ok(); }; document.head.append(j); });
  }
  async function deFora(q) {
    if (fora.has(q)) return; const p = q.split('/'), nome = q[0] === '@' ? p.slice(0, 2).join('/') : p[0], resto = q.slice(nome.length), v = /^[\^~]?\d[\w.-]*$/.test(versoes[nome] || '') ? '@' + versoes[nome] : '', u = 'https://esm.sh/' + nome + v + resto;
    if (/\.css$/.test(q)) { fora.set(q, {}); await folha(u); return; }
    try { fora.set(q, await import(u + '?external=react,react-dom')); } catch (e) { throw erro('Não consegui abrir a biblioteca "' + q + '". Ou ela não existe com esse nome, ou o PC está sem internet.'); }
  }
  async function traz(quer, de) {
    const r = await fetch('/__jarvis/acha?' + new URLSearchParams({ quer, de }), { cache: 'no-store' }), a = await r.json(); if (a.erro) throw erro(a.erro); if (mods.has(a.url)) return a.url;
    if (a.tipo === 'falta') { mods.set(a.url, { url: a.url, pronto: new Proxy({ __esModule: true }, { get: (_, k) => (k === '__esModule' ? true : typeof k === 'string' ? (p) => (p && p.children) || null : undefined) }) }); return a.url; }  // só na prévia ao vivo: o arquivo que ele ainda vai escrever
    const m = { mapa: {}, url: a.url }; mods.set(a.url, m);
    if (a.tipo === 'css') { if (/@tailwind\s|@import\s+["']tailwindcss/.test(a.texto)) await tailwind(a.texto); else await folha(a.url); m.pronto = /\.module\.\w+$/.test(a.url) ? { __esModule: true, default: new Proxy({}, { get: (_, k) => String(k) }) } : {}; return a.url; }
    if (a.tipo === 'json') { m.pronto = JSON.parse(a.texto); return a.url; } if (a.tipo !== 'js') { m.pronto = { __esModule: true, default: a.url }; return a.url; }
    const ts = /\.tsx?$/.test(a.url), t = a.texto.replace(/\bimport\.meta\.env\b/g, '__env').replace(/\bimport\.meta\.url\b/g, JSON.stringify(location.origin + a.url)).replace(/\bimport\.meta\.hot\b/g, 'undefined');
    try { m.fonte = Sucrase.transform(t, { transforms: ['imports', ...(/\.ts$/.test(a.url) ? [] : ['jsx']), ...(ts ? ['typescript'] : [])], jsxRuntime: 'automatic', production: true, filePath: a.url }).code; } catch (e) { throw erro('Erro de escrita em ' + String(e.message).replace(/^Error transforming /, '')); }
    await Promise.all([...new Set([...m.fonte.matchAll(/\brequire\(\s*(['"])([^'"\n]+)\1\s*\)/g)].map((x) => x[2]))].map(async (q) => { if (daqui(q)) m.mapa[q] = await traz(q, a.url); else await deFora(q); })); return a.url;
  }
  // importou um nome que o arquivo não exporta: no navegador de verdade é erro na hora. Aqui viraria "undefined", e o erro só apareceria longe dali
  function confereNomes(m, q) {
    const d = mods.get(m.mapa[q]); if (!d || !d.feito) return; const x = d.module.exports, cjs = !x || typeof x !== 'object' || !x.__esModule && Object.keys(x).length > 0, i = m.fonte.search(new RegExp('var \\w+ = require\\([\'"]' + q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '[\'"]\\)')); if (i < 0) return;
    const v = m.fonte.slice(i + 4).match(/^\w+/)[0], v2 = (m.fonte.match(new RegExp('var (\\w+) = _interopRequireDefault\\(' + v + '\\)')) || [])[1], eu2 = d.url.split('/').pop().replace(/\.\w+$/, ''), codigo = m.fonte.replace(/'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"/g, "''");
    if (v2 && !cjs && !('default' in x) && new RegExp('\\b' + v2 + '\\.default\\b').test(codigo)) throw erro(d.url + ' não tem export default, e ' + m.url + ' importa ele assim.' + (new RegExp('\\b(?:function|const|class|let|var) ' + eu2 + '\\b').test(d.fonte) ? ' Falta esta linha no fim dele: export default ' + eu2 + ';' : ''));
    for (const [, n] of codigo.matchAll(new RegExp('\\b' + v + '\\.(\\w+)', 'g'))) if (!x || typeof x === 'object' && !(n in x)) throw erro(d.url + ' não exporta "' + n + '", e ' + m.url + ' importa esse nome dele.' + (new RegExp('\\b(?:function|const|class|let|var) ' + n + '\\b').test(d.fonte) ? ' Ele existe lá, só falta o export na frente.' : ''));
  }
  function roda(url) {
    const m = mods.get(url); if (m.pronto) return m.pronto; if (m.module) return m.module.exports; m.module = { exports: {} };
    const pede = (q) => { if (m.mapa[q]) { const x = roda(m.mapa[q]); confereNomes(m, q); return x; } if (fora.has(q)) return fora.get(q); throw erro(url + ' pede "' + q + '", que não carregou.'); };
    let f; try { f = new Function('require', 'module', 'exports', '__env', 'process', m.fonte + '\n//# sourceURL=' + url); } catch (e) { throw erro((e.name || 'Erro') + ': ' + e.message + ' (em ' + url + ')'); }  // aqui o navegador não diz em qual arquivo foi
    f(pede, m.module, m.module.exports, env, { env }); m.feito = true; return m.module.exports;
  }
  function mostra(e) {
    const t = e.__jarvis || (e.name || 'Erro') + ': ' + (e.message || e) + (window.__jarvisOnde?.(e) || ''); window.__jarvisOlho?.(t); if (document.body.innerText.trim()) return;
    const d = document.createElement('div'); d.dataset.jarvisAviso = '1'; d.style.cssText = 'margin:32px;padding:20px 24px;border-radius:14px;background:#2a1416;color:#ffd6d1;font:16px/1.5 system-ui'; const b = document.createElement('b'), p = document.createElement('p'); b.textContent = 'A página não montou'; p.textContent = t; p.style.margin = '6px 0 0'; d.append(b, p); document.body.append(d);
  }
  window.__jarvisMeu = (u) => mods.has(u);
  (async () => {
    if (document.readyState === 'loading') await new Promise((ok) => document.addEventListener('DOMContentLoaded', ok));
    for (const q of JSON.parse(eu.dataset.entra)) try { roda(await traz(q, '/')); } catch (e) { mostra(e); }
  })();
})();
