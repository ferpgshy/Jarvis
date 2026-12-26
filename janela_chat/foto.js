'use strict';
// As imagens da conversa: clicar abre grande (clique ou roda aproxima, arrastar anda, setas trocam) e cada uma tem os botões dela.
const _fotos = new WeakMap(), idFoto = (id) => (S.temp ? 't' : '') + String(id).replace('t', '');
const fotoDe = (a) => ({ id: idFoto(a.id), nome: a.nome, url: a.url || '/api/imagem?id=' + idFoto(a.id), usa: true });
/** Diz de quem é esta imagem na tela, pro botão direito saber o que oferecer. */
function marcaFoto(e, f) { _fotos.set(e, f); e.dataset.foto = ''; return e; }
const fotosDaConversa = () => [...new Map((S.conv?.mensagens || []).filter((m) => m.papel === 'eu').flatMap(arquivosDa).filter((a) => a.tipo === 'IMG').map(fotoDe).map((f) => [f.id, f])).values()];
function abreFoto(f) { const l = f.usa ? fotosDaConversa() : [f], i = l.findIndex((x) => x.id === f.id); veFoto(i < 0 ? [f] : l, Math.max(0, i)); }

// ---------- o que dá pra fazer com ela ----------
let _dizf; function dizFoto(t) { const d = dlg.open && $('.dizf', dlg); if (!d) { avisa(t); return; } d.textContent = t; clearTimeout(_dizf); _dizf = setTimeout(() => { d.textContent = ''; }, 3600); }
async function emPng(url) { const i = new Image(); i.src = window.PONTE ? await PONTE.urlDe(url) : url; await i.decode(); const c = h('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; c.getContext('2d').drawImage(i, 0, 0); return new Promise((ok, nao) => c.toBlob((b) => (b ? ok(b) : nao(new Error('vazia'))), 'image/png')); }
async function copiaFoto(f) { try { await navigator.clipboard.write([new ClipboardItem({ 'image/png': emPng(f.url) })]); dizFoto('Imagem copiada.'); } catch { dizFoto('Não consegui copiar a imagem.'); } }
async function salvaFoto(f) { try { const r = await manda('imagem/salva', { id: f.id }); dizFoto('Salvei em Downloads: ' + r.nome); } catch (e) { dizFoto(e instanceof TypeError ? 'O Jarvis não respondeu. Ele está aberto?' : e.message); } }
function usaFoto(f) { if (dlg.open) fecha(); if (!S.anexos.some((a) => a.id != null && idFoto(a.id) === f.id)) { S.anexos.push({ id: f.id, nome: f.nome, tipo: 'IMG', url: f.url, velho: true }); pintaAnexos(); } $('#msg')?.focus(); }
const acoesFoto = (f) => [{ i: 'copia', t: 'Copiar a imagem', c: 'Copiar', k: 'c', f: () => copiaFoto(f) }, f.id ? { i: 'baixa', t: 'Salvar em Downloads', c: 'Salvar', k: 's', f: () => salvaFoto(f) } : null, f.usa ? { i: 'balao', t: 'Perguntar de novo sobre ela', c: 'Perguntar de novo', k: 'p', f: () => usaFoto(f) } : null].filter(Boolean);
const itensFoto = (f) => [...(dlg.open || !f.abre ? [] : [{ t: 'Abrir grande', k: 'a', f: f.abre }]), ...acoesFoto(f)];
const barraFoto = (f) => [h('span.dizf', { role: 'status' }), ...acoesFoto(f).map((a) => h('button.cinza', { type: 'button', title: a.t, onclick: a.f }, ic(a.i, 17), a.c)), h('button.quadrado', { type: 'button', 'aria-label': 'Fechar', title: 'Fechar', onclick: fecha }, ic('fechar', 18))];

/** A imagem dentro da sua mensagem. */
function fotoDaMsg(a) {
  const f = fotoDe(a); f.abre = () => abreFoto(f); const cabe = (e) => { const i = e.target; i.parentNode.style.width = Math.round(i.naturalWidth * Math.min(1, 340 / i.naturalWidth, 260 / i.naturalHeight)) + 'px'; };  // o botão do tamanho exato da imagem: ela encosta na borda
  return marcaFoto(h('.foto', null, h('button.abref', { type: 'button', 'aria-label': 'Abrir grande: ' + f.nome, onclick: f.abre }, h('img', { src: f.url, alt: f.nome, draggable: 'false', onload: cabe })),
    h('.minhas', null, acoesFoto(f).map((x) => h('button', { type: 'button', title: x.t, 'aria-label': x.t, onclick: x.f }, ic(x.i, 18))))), f);
}
/** A miniatura do que você vai mandar. */
function miniFoto(a) { const f = { id: a.id != null ? idFoto(a.id) : null, nome: a.nome, url: a.url }; f.abre = () => veFoto([f]); return marcaFoto(h('button.mini', { type: 'button', 'aria-label': 'Abrir grande: ' + a.nome, title: 'Abrir grande', onclick: f.abre }, h('img', { src: a.url, alt: '', draggable: 'false' })), f); }

// ---------- ela grande ----------
function veFoto(fs, i = 0) {
  let k = 1, x = 0, y = 0, base = 1, pega = null; const im = h('img', { draggable: 'false' }), folha = h('.folha.solta', { tabindex: '0', 'aria-label': 'Imagem' }, im), cab = h('.cabp');
  const lugar = () => {
    const w = im.naturalWidth * base * k, a = im.naturalHeight * base * k, lx = Math.max(0, (w - folha.clientWidth) / 2), ly = Math.max(0, (a - folha.clientHeight) / 2);
    x = Math.max(-lx, Math.min(lx, x)); y = Math.max(-ly, Math.min(ly, y)); im.style.width = w + 'px'; im.style.transform = 'translate(-50%,-50%) translate(' + x + 'px,' + y + 'px)'; folha.classList.toggle('perto', k > 1);
  };
  const mede = () => { if (!im.naturalWidth || !folha.clientWidth) return; base = Math.min(folha.clientWidth / im.naturalWidth, folha.clientHeight / im.naturalHeight, 2); lugar(); im.classList.add('foi'); };
  const zoom = (n, e) => { const r = folha.getBoundingClientRect(), px = e ? e.clientX - r.left - r.width / 2 : 0, py = e ? e.clientY - r.top - r.height / 2 : 0; n = Math.max(1, Math.min(Math.max(4, 2 / base), n)); x = px - (px - x) * n / k; y = py - (py - y) * n / k; k = n; lugar(); };
  const vai = (n) => {
    i = (n + fs.length) % fs.length; const f = fs[i]; k = 1; x = y = 0; im.classList.remove('foi'); im.src = f.url; im.alt = f.nome; marcaFoto(im, f);
    const seta = (l, t, d) => h('button.quadrado' + (l < 0 ? '.vira' : ''), { type: 'button', 'aria-label': t, title: t, onclick: () => vai(i + l) }, ic('seta', d));
    cab.replaceChildren(...(fs.length > 1 ? [seta(-1, 'Imagem anterior', 18), h('span.quantas', null, i + 1 + ' de ' + fs.length), seta(1, 'Próxima imagem', 18)] : []), h('b.nomef', { title: f.nome }, f.nome), ...barraFoto(f));
  };
  im.addEventListener('load', mede); im.addEventListener('error', () => dizFoto('Essa imagem não está mais guardada.')); const olho = new ResizeObserver(mede); olho.observe(folha);
  folha.addEventListener('wheel', (e) => { e.preventDefault(); zoom(k * Math.exp(-e.deltaY * 0.0016), e); }, { passive: false });
  folha.addEventListener('pointerdown', (e) => { if (e.button || document.querySelector('.menu')) return; pega = { x: e.clientX, y: e.clientY, x0: x, y0: y, naFoto: e.target === im, andou: false }; folha.setPointerCapture(e.pointerId); });
  folha.addEventListener('pointermove', (e) => { if (!pega) return; const dx = e.clientX - pega.x, dy = e.clientY - pega.y; if (!pega.andou && Math.hypot(dx, dy) < 5) return; pega.andou = true; folha.classList.add('puxando'); x = pega.x0 + dx; y = pega.y0 + dy; lugar(); });
  folha.addEventListener('pointerup', (e) => { const p = pega; pega = null; folha.classList.remove('puxando'); if (!p || p.andou) return; if (!p.naFoto) fecha(); else zoom(k > 1 ? 1 : Math.max(2.2, 1 / base), e); });
  folha.addEventListener('pointercancel', () => { pega = null; folha.classList.remove('puxando'); });
  const tecla = (e) => { const t = e.key, sel = (e.ctrlKey || e.metaKey) && t.toLowerCase() === 'c'; if (sel) copiaFoto(fs[i]); else if (e.ctrlKey || e.altKey || e.metaKey) return; else if (t === 'ArrowRight' && fs.length > 1) vai(i + 1); else if (t === 'ArrowLeft' && fs.length > 1) vai(i - 1); else if (t === '+' || t === '=') zoom(k * 1.4); else if (t === '-') zoom(k / 1.4); else if (t === '0') zoom(1); else return; e.preventDefault(); };
  dlg.classList.add('foto'); dlg.addEventListener('keydown', tecla); dlg.addEventListener('close', () => { dlg.classList.remove('foto'); dlg.removeEventListener('keydown', tecla); olho.disconnect(); }, { once: true }); vai(i); janelinha(cab, folha); folha.focus();
}
