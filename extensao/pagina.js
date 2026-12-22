// Roda dentro da página, num mundo separado do dela. Lê o texto visível, numera o que dá pra clicar e mexe só no número pedido.
// Campo de senha, cartão, documento e código: nem lê, nem escreve. Nenhuma decisão é tomada aqui: quem pede permissão é o Jarvis.
(() => {
  if (globalThis.__jarvis) return;
  const SECRETO = /senha|passw|passcode|\bpin\b|cvv|cvc|cart[aã]o|card.?(?:num|no|holder)|\bcc.?(?:num|csc|exp)|\bcpf\b|\bcnpj\b|\brg\b|token|otp|c[oó]digo de (?:verifica|seguran)|one.?time|verification code|ssn|iban|conta (?:corrente|banc)|ag[eê]ncia/i;
  const PERIGO = /\b(?:enviar?|mandar?|send|submit|publicar?|postar?|publish|post|comprar?|buy|pagar?|pay|finalizar|checkout|encomendar|place order|assinar|subscribe|confirmar?|confirm|excluir|apagar|deletar|remover|delete|remove|cancelar|unsubscribe|transferir|transfer|sacar|doar|donate|aceit\w+|accept|agree|concord\w+|autoriz\w+|authorize|permitir|allow|instalar|install|baixar|download|sair|log ?out|sign ?out|salvar|save|criar conta|sign ?up|cadastr\w+|inscrever|reservar|book|contratar|bloquear|denunciar|pedir|fazer pedido|fechar pedido|order|apostar|bet|compartilh\w+|share|respond\w+|reply|conclu\w+|continuar?|continue|avan[cç]ar|proceed|lixeira|trash|desativ\w+|deactivate|disable|desconect\w+|disconnect|encaminhar|forward|seguir|follow|deixar de seguir|unfollow|sim|ok|yes|encerr\w+|esvazi\w+|empty|limpar|clear|substitu\w+|replace|redefin\w+|reset|restaur\w+|move[rd]? para|entrar|join)\b/i;
  let itens = [];
  const limpa = (t, n = 90) => String(t || '').replace(/[\u0000-\u001f\u200b-\u200f\u202a-\u202e\u2060-\u2069]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
  const visivel = (e) => { if (!e.isConnected) return false; const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); };
  const rotulo = (e) => limpa(e.getAttribute('aria-label') || (e.labels && [...e.labels].map((l) => (l.contains(e) ? [...l.childNodes].filter((x) => !x.contains(e)).map((x) => x.textContent).join(' ') : l.innerText)).join(' ')) || (e.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).map((i) => document.getElementById(i)?.innerText || '').join(' ') || (/^(?:submit|button|reset)$/.test(e.type) ? e.value : '') || (e.matches('input,select,textarea') ? '' : e.innerText) || e.placeholder || e.title || e.querySelector?.('img[alt],svg[aria-label]')?.getAttribute('alt') || e.name || '');
  const campo = (e) => e.matches('input:not([type=button]):not([type=submit]):not([type=reset]):not([type=checkbox]):not([type=radio]):not([type=image]),textarea,[contenteditable=""],[contenteditable=true]');
  const secreto = (e) => campo(e) && (/^(?:password|file|hidden)$/.test(e.type) || /^(?:cc-|one-time-code|current-password|new-password)/.test(e.autocomplete || '') || SECRETO.test([rotulo(e), e.name, e.id, e.placeholder, e.getAttribute('autocomplete')].join(' ')));
  const busca = (e) => e.type === 'search' || !!e.closest('[role=search]') || /^(?:q|query|search|busca|pesquisa|s|k)$/i.test(e.name || '') || /\b(?:pesquisar?|buscar?|procurar?|search)\b/i.test(rotulo(e));
  // o nome pra quem não enxerga pode dizer uma coisa e o botão mostrar outra: olha os dois
  const perigo = (e) => { const n = [rotulo(e), limpa(e.innerText, 200), e.value, e.title].join(' '), f = e.form || e.closest('form'); if (PERIGO.test(n)) return true; if (e.matches('button:not([type]),[type=submit],[type=image]') && f) return !busca(e) && !f.matches('[role=search]') && ![...f.elements].some((x) => campo(x) && busca(x)); return e.matches('a[download],a[href^="mailto:"],a[href^="tel:"]'); };
  function* anda(raiz) { for (const e of raiz.querySelectorAll('a[href],button,input,select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=option],[contenteditable=""],[contenteditable=true]')) yield e; for (const e of raiz.querySelectorAll('*')) if (e.shadowRoot) yield* anda(e.shadowRoot); }
  // só o que a pessoa também enxerga: letra transparente, minúscula ou fora da tela é onde página ruim esconde ordem pra IA
  function texto(raiz) {
    const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT), ve = new Map(); let s = '', bloco = null;
    const olha = (p) => { if (p.closest('script,style,noscript,template,textarea,select,[aria-hidden=true]') || !p.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return null; const c = getComputedStyle(p), r = p.getBoundingClientRect(); if (parseFloat(c.fontSize) < 6 || /rgba\([^)]*, 0\)|transparent/.test(c.color) || (c.color === c.backgroundColor) || r.right + scrollX < 0 || r.bottom + scrollY < 0) return null; let b = p; while (b.parentElement && /^inline|contents/.test(getComputedStyle(b).display)) b = b.parentElement; return b; };
    while (w.nextNode() && s.length < 13000) { const v = w.currentNode.nodeValue; if (!v.trim()) { if (s && !/\s$/.test(s)) s += ' '; continue; } const p = w.currentNode.parentElement; if (!p) continue; if (!ve.has(p)) ve.set(p, olha(p)); const b = ve.get(p); if (!b) continue; if (b !== bloco) s += '\n'; bloco = b; s += v.replace(/\s+/g, ' '); }
    return s.trim();
  }
  function le() {
    itens = []; const vistos = new Set(), dentro = [], fora = [];
    for (const e of anda(document)) { if (vistos.has(e) || e.disabled || !visivel(e) || e.type === 'hidden') continue; vistos.add(e); const n = rotulo(e); if (!n && !campo(e)) continue; const r = e.getBoundingClientRect(); (r.bottom > 0 && r.top < innerHeight ? dentro : fora).push(e); }
    const lista = [...dentro, ...fora].slice(0, 70).map((e) => { const s = secreto(e), c = campo(e); itens.push(new WeakRef(e)); return { n: itens.length, tipo: s ? 'protegido' : c ? 'campo' : e.matches('select') ? 'lista' : e.matches('a,[role=link]') ? 'link' : e.matches('[type=checkbox],[type=radio],[role=checkbox]') ? 'marcar' : 'botao', nome: rotulo(e), valor: s || !c ? '' : limpa(e.value ?? e.innerText, 60), perigo: !s && !c && perigo(e), busca: c && busca(e) }; });
    const m = document.querySelector('main,article,[role=main]'), t = m ? texto(m) : '', corpo = t.length > 400 || !document.body ? t : texto(document.body);
    return { url: location.href, titulo: limpa(document.title, 140), texto: corpo.replace(/[\u200b-\u200f\u202a-\u202e\u2060-\u2069]/g, '').replace(/[ \t]+/g, ' ').replace(/\s*\n\s*/g, '\n').slice(0, 12000), itens: lista, embaixo: scrollY + innerHeight < document.documentElement.scrollHeight - 40 };
  }
  function pega(n, nome) { const e = itens[n - 1]?.deref(); if (!e || !visivel(e) || rotulo(e) !== nome) throw new Error('A página mudou. Leia de novo antes de continuar.'); return e; }
  const mostra = (e) => { e.scrollIntoView({ block: 'center' }); const o = e.style.outline; e.style.outline = '3px solid #22d3ee'; setTimeout(() => { e.style.outline = o; }, 900); };
  globalThis.__jarvis = {
    le, rola: (s) => { scrollBy(0, (s === 'cima' ? -0.85 : 0.85) * innerHeight); return true; },
    clica: (n, nome, avisado) => { const e = pega(n, nome); if (secreto(e)) throw new Error('Esse campo é protegido. Só a pessoa mexe nele.'); if ((perigo(e) || !e.matches('a,[role=link]')) && !avisado) throw new Error('Esse botão precisa de confirmação.'); mostra(e); e.focus?.(); e.click(); return true; },
    escolhe: (n, nome, v) => { const e = pega(n, nome); const o = [...e.options].find((x) => limpa(x.label).toLowerCase() === v.toLowerCase()) || [...e.options].find((x) => limpa(x.label).toLowerCase().includes(v.toLowerCase())); if (!o) throw new Error('Essa opção não existe. As que existem: ' + [...e.options].slice(0, 25).map((x) => limpa(x.label, 40)).join(', ')); mostra(e); e.value = o.value; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); return true; },
    escreve: (n, nome, texto, vai) => {
      const e = pega(n, nome); if (!campo(e) || secreto(e)) throw new Error('Esse campo é protegido. Só a pessoa mexe nele.'); if (vai && !busca(e)) throw new Error('Só dá pra mandar direto em campo de busca.'); mostra(e); e.focus();
      if (e.isContentEditable) { e.textContent = texto; } else { const p = e instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype; Object.getOwnPropertyDescriptor(p, 'value').set.call(e, texto); }
      e.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: 'insertText', data: texto })); e.dispatchEvent(new Event('change', { bubbles: true }));
      if (vai) { const f = e.form; const cont = e.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true, cancelable: true })); if (cont && f) f.requestSubmit(); } return true;
    },
  };
})();
