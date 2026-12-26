'use strict';
// O que na janela do PC é do Windows, e aqui precisa de outro jeito: a prévia do Code (que mora no localhost do PC) e escolher uma pasta de lá.
(() => {
  const P = PONTE, e = P.e = (tag, a, ...f) => { const [t, ...cl] = tag.split('.'), n = document.createElement(t || 'div'); if (cl.length) n.className = cl.join(' '); for (const k in a || {}) { const v = a[k]; if (v == null || v === false) continue; if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v === true ? '' : v); } n.append(...f.flat(3).filter((x) => x != null && x !== false)); return n; };
  const manda = async (rota, d) => { const r = await P.vai(rota, {}, 'POST', JSON.stringify(d)), j = await r.json(); if (!r.ok) throw new Error(j.erro || 'Não deu.'); return j; };

  // ---------- a prévia: uma foto viva da página que está aberta no PC. Tocar, escrever e rolar vão pra página de verdade ----------
  P.quadro = (url, viva) => {
    const img = e('img', { alt: 'Prévia de ' + C.nome, draggable: 'false' }), toque = e('i.qtoque', { hidden: true }), diz = e('p.qdiz', { role: 'status' }, e('.gira'), 'Abrindo a página no seu PC'), campo = e('input', { type: 'text', 'aria-label': 'Escrever na página', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'go' });
    const barra = e('form.qescreve', { hidden: true, onsubmit: (ev) => { ev.preventDefault(); faz({ texto: campo.value, tecla: 'Enter' }); } }, campo, e('button', { type: 'button', onclick: () => faz({ texto: campo.value }) }, 'Escrever'), e('button', { type: 'submit', title: 'Escreve e aperta Enter' }, 'Enter')), rola = e('.qrola', null, e('.qfolha', null, img, toque)), q = e('.quadro', { 'data-url': url, 'data-viva': viva ? '' : null }, rola, barra, diz);
    let tem = '', vez = 0, blob = '', ocupado = false, vazias = 0; const solta = () => { if (blob) URL.revokeObjectURL(blob); blob = ''; };
    function poe(r) {
      if (!q.isConnected) { solta(); return; } diz.hidden = true;
      if (!r.igual) { const antes = blob; tem = r.id; blob = URL.createObjectURL(new Blob([CIFRA.de64(r.foto.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''))], { type: 'image/webp' })); img.width = r.w; img.height = r.h; img.src = blob; if (antes) setTimeout(() => URL.revokeObjectURL(antes), 1500); q.dataset.w = r.w; }
      const abre = r.escreve && barra.hidden, era = campo.type; campo.type = r.senha ? 'password' : 'text'; barra.hidden = !r.escreve || viva; if (r.escreve && !viva && (abre || era !== campo.type)) { campo.value = r.valor || ''; campo.focus({ preventScroll: true }); }
      previaDiz(q, { jarvis: 'previa', erros: r.erros || [], vazia: r.vazia === true }, () => { previaDiz(q, { jarvis: 'pronta', partes: [], y: 0 }, () => 0); if (C.rola.segue !== false) rola.scrollTop = rola.scrollHeight; else rola.scrollTop = C.rola.topo || 0; });
      if (r.vazia && !viva && vazias++ < 4) setTimeout(() => ve(false), 1500);
    }
    async function ve(nova) { const eu = ++vez, cel = C.tam === 'cel', larg = $('#corpol')?.clientWidth || 0; try { const r = await manda('code/previa/ve', { url, largura: cel ? 390 : larg >= 700 ? Math.min(1600, larg) : 1280, alto: 800, nova, tem }); if (eu === vez) poe(r); } catch (x) { if (eu === vez && q.isConnected) { if (viva && _q && _q.f === q) { chegou(false); return; } diz.hidden = false; diz.replaceChildren(x instanceof TypeError ? 'O PC não respondeu.' : x.message, e('button.cinza', { type: 'button', onclick: () => { diz.replaceChildren(e('.gira'), 'Abrindo a página no seu PC'); ve(true); } }, 'Tentar de novo')); } } }
    async function faz(d) { if (ocupado) return; ocupado = true; q.classList.add('indo'); const eu = ++vez; try { const r = await manda('code/previa/toca', d); if (eu === vez) { poe(r); setTimeout(() => eu === vez && q.isConnected && ve(false), 1300); } } catch (x) { avisa(x instanceof TypeError ? 'O PC não respondeu.' : x.message); } finally { ocupado = false; q.classList.remove('indo'); } }
    img.addEventListener('click', (ev) => { if (viva) { avisa('Ele ainda está escrevendo. Quando terminar, dá pra tocar na página.'); return; } const b = img.getBoundingClientRect(), k = +q.dataset.w / b.width, x = ev.clientX - b.left, y = ev.clientY - b.top; toque.style.left = x + 'px'; toque.style.top = y + 'px'; toque.hidden = true; void toque.offsetWidth; toque.hidden = false; faz({ x: Math.round(x * k), y: Math.round(y * k) }); });
    if (viva) rola.addEventListener('scroll', () => { if (!q.classList.contains('chega')) C.rola = { y: 0, topo: rola.scrollTop, segue: rola.scrollHeight - rola.scrollTop - rola.clientHeight < 40 }; }, { passive: true });
    q.recarrega = () => { diz.hidden = !!blob; ve(true); }; const larga = q.remove.bind(q); q.remove = () => { vez++; larga(); solta(); }; queueMicrotask(() => ve(true)); return q;
  };

  // ---------- escolher uma pasta do PC ----------
  P.AQUI['code/escolhe'] = () => new Promise((ok) => {
    const d = e('dialog', { id: 'pastas', 'aria-labelledby': 'pastas-t' }), corpo = e('.plista'), onde = e('p.ponde'), usa = e('button.forte', { type: 'button', disabled: true }, 'Usar esta pasta'); let atual = '';
    const fim = (p) => { d.close(); d.remove(); ok(P.json({ pasta: p })); }, linha = (n, p, cls = '') => e('button' + cls, { type: 'button', onclick: () => vai(p) }, n);
    async function vai(p) {
      corpo.setAttribute('aria-busy', 'true'); usa.disabled = true; let r; try { const x = await P.vai('code/pastas', p ? { onde: p } : {}, 'GET'); r = await x.json(); if (!x.ok) throw new Error(r.erro); } catch (x) { corpo.removeAttribute('aria-busy'); usa.disabled = !atual; onde.textContent = x instanceof TypeError ? 'O PC não respondeu.' : 'Não consegui abrir essa pasta.'; return; }
      atual = r.onde; onde.textContent = r.onde; usa.disabled = false; corpo.removeAttribute('aria-busy'); corpo.replaceChildren(e('.patalhos', null, r.atalhos.map((a) => linha(a.nome, a.pasta))), ...(r.acima ? [linha('Voltar pra pasta de cima', r.acima, '.pcima')] : []), ...r.pastas.map((x) => linha(x.nome, x.pasta)), r.pastas.length ? '' : e('p', null, 'Não tem pasta aqui dentro.')); corpo.scrollTop = 0;
    }
    usa.addEventListener('click', () => fim(atual)); d.addEventListener('cancel', (ev) => { ev.preventDefault(); fim(''); }); d.append(e('h2', { id: 'pastas-t' }, 'Escolhe uma pasta do seu PC'), onde, corpo, e('.fim', null, e('button.cinza', { type: 'button', onclick: () => fim('') }, 'Cancelar'), usa)); document.body.append(d); d.showModal(); vai('');
  });

  // ---------- celular: a conversa aberta fecha a lista quando se toca fora, e o teclado não esconde o campo ----------
  document.addEventListener('pointerdown', (ev) => { const l = document.querySelector('#lado.aberta'); if (l && innerWidth <= 820 && !l.contains(ev.target) && !ev.target.closest('.menu,dialog')) { ev.preventDefault(); l.classList.remove('aberta'); } }, true);
  const vv = window.visualViewport; if (vv) { const raiz = document.documentElement.style, mede = () => { if (vv.scale === 1 && innerHeight - vv.height > 80) raiz.setProperty('--alto', Math.round(vv.height) + 'px'); else raiz.removeProperty('--alto'); if (vv.offsetTop > 0 && vv.scale === 1) scrollTo(0, 0); }; vv.addEventListener('resize', mede); addEventListener('resize', mede); mede(); }  // só com o teclado do celular aberto: a conversa encolhe pra caber em cima dele
})();
