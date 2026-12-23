'use strict';
// Entra sozinho nas páginas da prévia do Jarvis (o arquivo do projeto não muda). Conta pra janela do Code se a página deu erro ou abriu em branco.
(() => {
  const erros = []; let espera = 0, agindo = '', fixo = null, teste = {};
  // anota quem escuta clique, pra saber depois qual botão não faz nada
  const ouve = new WeakSet(), poe = EventTarget.prototype.addEventListener; EventTarget.prototype.addEventListener = function (t, ...r) { const q = this || window; if (/^(?:click|mouse(?:down|up)|pointer(?:down|up)|touch(?:start|end))$/.test(t)) ouve.add(q); return poe.call(q, t, ...r); };
  const mortos = () => {
    if (ouve.has(document) || ouve.has(window)) return []; const quais = new Map();
    for (const b of document.querySelectorAll('button,[role=button],input[type=button]')) {
      const c = b.getBoundingClientRect(); if (b.disabled || c.width < 4 || c.height < 4 || (b.form && b.type === 'submit') || b.closest('a[href],label,summary') || ['popovertarget', 'commandfor', 'data-bs-toggle', 'data-toggle', 'aria-hidden'].some((x) => b.hasAttribute(x))) continue;
      let vive = false; for (let e = b; e && !vive; e = e.parentElement) { const ks = Object.keys(e), p = e[ks.find((k) => k.startsWith('__reactProps$'))]; if (ks.some((k) => k.startsWith('__reactContainer$'))) continue;  /* o React põe um clique vazio na raiz */ vive = !!(e.onclick || e.onmousedown || e.onpointerdown || (p && (p.onClick || p.onMouseDown || p.onPointerDown || p.onMouseUp || p.onTouchStart || p.onPointerUp)) || ouve.has(e)); }
      const nome = (b.innerText || b.value || b.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 40); if (!vive && nome) quais.set(nome, (quais.get(nome) || 0) + 1);
    }
    return [...quais].slice(0, 8).map(([n, q]) => '"' + n + '"' + (q > 1 ? ' (' + q + ' vezes)' : ''));
  };
  const vazia = () => { const b = document.body; return !b || !b.innerText.trim() && ![...b.querySelectorAll('img,canvas,svg,video,iframe,input,button,object')].some((e) => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2; }); };
  // Quantas classes da página têm regra no CSS que carregou. CSS de outro site não dá pra ler: aí não conta (fonte do Google não tem classe, essa pode).
  const estilo = () => {
    const nomes = new Set(), usa = new Set(); let regras = 0, fora = false;
    const anda = (rs) => { for (const r of rs) { if (r.selectorText) { regras++; for (const m of r.selectorText.matchAll(/\.((?:\\.|[\w\-\u0080-\uffff])+)/g)) nomes.add(m[1].replace(/\\(.)/g, '$1')); } if (r.cssRules) anda(r.cssRules); } };
    for (const f of document.styleSheets) { try { anda(f.cssRules); } catch { if (!/^https:\/\/fonts\./.test(f.href || '')) fora = true; } }
    document.querySelectorAll('body [class]').forEach((e) => e.classList.forEach((c) => usa.add(c))); const sem = [...usa].filter((c) => !nomes.has(c));
    return fora ? null : { regras, classes: usa.size, sem: sem.length, quais: sem.slice(0, 10) };
  };
  // O que dá pra medir na tela, sem achismo: página mais larga que a janela, texto da cor do fundo, texto em cima de texto. Na dúvida (foto ou degradê atrás), não acusa.
  const visual = (fraco) => {
    const acha = [], W = innerWidth, H = innerHeight, cor = (c) => { const m = /^rgba?\(/.test(c) && c.match(/[\d.]+/g); return m ? [+m[0], +m[1], +m[2], m[3] == null ? 1 : +m[3]] : null; }, diz = (t) => '"' + t.replace(/\s+/g, ' ').trim().slice(0, 40) + '"', quem = (e) => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '');
    const luz = ([r, g, b]) => { const f = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); }, contraste = (a, b) => { const x = luz(a), y = luz(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
    const duvida = (e) => { if (/^(?:IMG|VIDEO|CANVAS|SVG|IFRAME|PICTURE|OBJECT)$/i.test(e.tagName) || e.closest('svg')) return true; const s = getComputedStyle(e); if (s.backgroundImage !== 'none' || +s.opacity < 0.99 || s.mixBlendMode !== 'normal') return true; return ['::before', '::after'].some((p) => { const q = getComputedStyle(e, p); return q.content !== 'none' && q.content !== 'normal' && (q.backgroundImage !== 'none' || (cor(q.backgroundColor) || [0, 0, 0, 1])[3] > 0); }); };
    // de cima pra baixo no ponto (x, y), a partir do elemento e: a cor de fundo que se vê atrás dele. null = não dá pra saber
    const fundo = (e, x, y) => { const pilha = document.elementsFromPoint(x, y), i = pilha.indexOf(e); if (i < 0) return null; for (const q of pilha.slice(i)) { if (duvida(q)) return null; const c = cor(getComputedStyle(q).backgroundColor); if (!c) return null; if (c[3] >= 0.95) return c; if (c[3] > 0.02) return null; } return /dark/.test(getComputedStyle(document.documentElement).colorScheme) ? null : [255, 255, 255, 1]; };
    if (document.documentElement.scrollWidth > W + 12) { const g = [...document.body.querySelectorAll('*')].map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 0 && r.right > W + 12).sort((a, b) => b[1].right - a[1].right || a[1].width - b[1].width)[0]; acha.push('A página fica mais larga que a tela' + (g ? ': ' + quem(g[0]) + ' passa ' + Math.round(g[1].right - W) + ' px pra fora, do lado direito' : '')); }
    const ts = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode()) && ts.length < 250) {
      const e = n.parentElement; if (!n.data.trim() || !e || /^(?:SCRIPT|STYLE|NOSCRIPT|OPTION|TEXTAREA)$/.test(e.tagName)) continue; const s = getComputedStyle(e); if (s.visibility !== 'visible' || +s.opacity < 0.2) continue;
      const a = document.createRange(); a.selectNodeContents(n); for (const r of a.getClientRects()) if (r.width > 6 && r.height > 6 && r.top >= 0 && r.bottom <= H && r.left >= 0 && r.right <= W) ts.push({ e, t: n.data, r, c: cor(s.color), h: s.backgroundClip });
    }
    const some = new Set(), mal = new Set(); for (const t of ts) { if (!/[\p{L}\p{N}]/u.test(t.t) || !t.c || t.c[3] < 0.95 || t.h === 'text' || some.has(t.e)) continue; const f = fundo(t.e, t.r.left + t.r.width / 2, t.r.top + t.r.height / 2); if (f && contraste(t.c, f) < 1.45) some.add(t.e); else if (f && fraco && contraste(t.c, f) < 2.4) mal.add(t.e); }
    if (some.size) acha.push((some.size === 1 ? 'Um texto está quase da cor do fundo e não dá pra ler: ' : some.size + ' textos estão quase da cor do fundo e não dá pra ler: ') + [...some].slice(0, 3).map((e) => diz(e.textContent) + ' (' + quem(e) + ')').join(', '));
    if (mal.size) acha.push((mal.size === 1 ? 'Um texto está apagado, difícil de ler no fundo dele: ' : mal.size + ' textos estão apagados, difíceis de ler no fundo deles: ') + [...mal].slice(0, 3).map((e) => diz(e.textContent) + ' (' + quem(e) + ')').join(', '));
    let bate = null; for (let i = 0; i < ts.length && !bate; i++) for (let j = i + 1; j < ts.length; j++) {
      const a = ts[i], b = ts[j]; if (a.e === b.e || a.e.contains(b.e) || b.e.contains(a.e)) continue; const l = Math.max(a.r.left, b.r.left), d = Math.min(a.r.right, b.r.right), c = Math.max(a.r.top, b.r.top), f = Math.min(a.r.bottom, b.r.bottom);
      if (d - l < 14 || f - c < Math.min(a.r.height, b.r.height) * 0.45) continue; const pilha = document.elementsFromPoint((l + d) / 2, (c + f) / 2), x = pilha.indexOf(a.e), y = pilha.indexOf(b.e); if (x < 0 || y < 0) continue;
      if (pilha.slice(Math.min(x, y), Math.max(x, y)).some((q) => duvida(q) || (cor(getComputedStyle(q).backgroundColor) || [0, 0, 0, 1])[3] > 0.5)) continue; bate = [a, b]; break;
    }
    if (bate) acha.push('Um texto está em cima do outro: ' + bate.map((t) => diz(t.t) + ' (' + quem(t.e) + ')').join(' e ')); return acha;
  };
  // Só no navegador escondido do Code, e só em projeto que ele acabou de criar: aperta os botões que prometem alguma coisa e vê se algo muda na tela. Nada sai pra internet.
  const clica = async () => {
    const PROMETE = /\b(?:adicion\w*|comprar|compre|incluir|colocar|p[oô]r no|curtir|favoritar|add|buy)(?![\w\u00c0-\u00ff])/i, CARRO = /carrinho|sacola|cesta|\bcart\b/i, VAZIO = /(?:carrinho|sacola|cesta)[^.\n]{0,24}vazi[oa]|nenhum (?:item|produto)/i;
    let viu = 0; const soma = () => { viu++; }, fica = (t) => new Promise((r) => setTimeout(r, t)), nome = (b) => (b.innerText || b.value || b.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    window.fetch = () => { soma(); return new Promise(() => {}); }; XMLHttpRequest.prototype.send = soma; navigator.sendBeacon = () => true; window.WebSocket = window.EventSource = function () { soma(); }; window.open = () => { soma(); return null; }; window.alert = soma; window.confirm = () => { soma(); return true; }; window.prompt = () => { soma(); return ''; };
    HTMLFormElement.prototype.submit = soma; addEventListener('submit', (e) => { soma(); e.preventDefault(); }); addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a[href]'); if (a && !e.defaultPrevented && !(a.getAttribute('href') || '').startsWith('#')) e.preventDefault(); });
    const da = (e) => { const c = e.getBoundingClientRect(); return !e.disabled && c.width > 3 && c.height > 3; }, guarda = () => { try { return location.href + JSON.stringify(localStorage) + JSON.stringify(sessionStorage); } catch { return location.href; } };
    new MutationObserver(soma).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true }); const ja = new Set(), nada = []; let pos = false;
    for (let n = 0; n < 5; n++) {
      const b = [...document.querySelectorAll('button,[role=button],input[type=button]')].find((e) => da(e) && !(e.form && e.type === 'submit') && PROMETE.test(nome(e)) && !ja.has(nome(e))); if (!b) break;
      const x = nome(b), antes = guarda(); ja.add(x); agindo = x; viu = 0; b.click(); await fica(150); if (!viu && antes === guarda()) nada.push('"' + x + '"'); if (/^(?:adicion|p[oô]r|colocar|add|incluir)|carrinho/i.test(x)) pos = true;
    }
    const c = pos && [...document.querySelectorAll('a,button,[role=button]')].find((e) => da(e) && !ja.has(nome(e)) && CARRO.test(nome(e) + ' ' + (e.getAttribute('aria-label') || '') + ' ' + (e.id || '') + ' ' + (e.getAttribute('href') || '')));
    if (c && !VAZIO.test(document.body.innerText)) { agindo = nome(c) || 'o carrinho'; c.click(); await fica(250); }
    agindo = ''; teste = { nada, carrinho: !!pos && VAZIO.test(document.body.innerText) }; conta();
  };
  const tenta = (f) => { try { return f(); } catch { return null; } };
  const conta = () => { clearTimeout(espera); espera = setTimeout(() => { const d = { jarvis: 'previa', erros: erros.slice(0, 8), ...(fixo || { vazia: vazia(), estilo: tenta(estilo), visual: tenta(visual), mortos: tenta(mortos) }), ...teste }; document.documentElement.dataset.jarvisOlho = JSON.stringify(d); if (parent !== window) parent.postMessage(d, '*'); }, document.readyState === 'complete' ? 250 : 900); };
  const junta = (t) => { t = String(t).replace(/https?:\/\/[0-9a-f]{32}\.localhost:\d+/g, '').replace(/\s+/g, ' ').trim().slice(0, 400); if (t && agindo) t = 'Ao clicar em "' + agindo + '": ' + t; if (t && !erros.includes(t)) { erros.push(t); conta(); } };
  const onde = (e) => (e.filename ? ' (' + e.filename + (e.lineno ? ', linha ' + e.lineno : '') + ')' : '');
  addEventListener('error', (e) => { const a = e.target; if (a && a !== window && a.tagName) junta('Não abriu ' + (a.src || a.href || a.tagName)); else junta((e.error && e.error.__jarvis) || (e.message || e.error) + onde(e)); }, true);
  addEventListener('unhandledrejection', (e) => junta((e.reason && (e.reason.__jarvis || e.reason.message)) || e.reason));
  const ce = console.error; console.error = (...a) => { junta(a.map((x) => (x && x.message) || (typeof x === 'object' ? '' : x)).join(' ')); ce.apply(console, a); };
  addEventListener('load', () => { conta(); setTimeout(conta, 1500); if (/JarvisClica/.test(navigator.userAgent)) setTimeout(() => { fixo = { vazia: vazia(), estilo: tenta(estilo), visual: tenta(visual), mortos: tenta(mortos) }; if (!fixo.vazia && !erros.length) clica().catch(() => { agindo = ''; }); }, 2100); }); window.__jarvisOlho = junta; if (/JarvisOlho/.test(navigator.userAgent)) window.__jarvisVe = () => tenta(() => visual(true)) || [];
})();
