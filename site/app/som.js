'use strict';
// O microfone e a caixa de som deste aparelho, no lugar dos do PC. Aqui só se percebe quando a pessoa começou e parou de falar; quem entende é o PC dela.
(() => {
  const TAXA = 16000, P = PONTE; let ctx = null;
  const conjunto = async () => { ctx ||= new (window.AudioContext || window.webkitAudioContext)(); if (ctx.state === 'suspended') await ctx.resume(); return ctx; };
  /** -1 a 1 -> a curva μ do telefone, 1 byte por amostra (o mesmo de voz_longe.py) */
  function fechaMu(a) { const o = new Uint8Array(a.length); for (let i = 0; i < a.length; i++) { let x = Math.max(-32635, Math.min(32635, Math.round(a[i] * 32767))); const s = x < 0 ? 128 : 0; x = Math.abs(x) + 132; const e = Math.min(7, Math.max(0, 31 - Math.clz32(x) - 7)); o[i] = ~(s | e << 4 | (x >> e + 3) & 15); } return o; }
  function abreMu(b) { const o = new Float32Array(b.length); for (let i = 0; i < b.length; i++) { const x = ~b[i] & 255, e = x >> 4 & 7, m = ((x & 15) * 8 + 132 << e) - 132; o[i] = (x & 128 ? -m : m) / 32768; } return o; }
  /** Baixa a taxa tirando a média: 48 mil vira 16 mil sem chiar. */
  function pra16(a, de) { if (de === TAXA) return a; const r = de / TAXA, n = Math.floor(a.length / r), o = new Float32Array(n); for (let i = 0; i < n; i++) { const i0 = i * r, i1 = Math.min(a.length, i0 + r); let s = 0, p = 0; for (let k = Math.floor(i0); k < i1; k++) { const w = Math.min(k + 1, i1) - Math.max(k, i0); s += a[k] * w; p += w; } o[i] = s / p; } return o; }

  // ---------- a caixa de som ----------
  let fim = 0; const tocando = new Set(), falando = () => !!ctx && ctx.currentTime < fim;
  function toca(b64) { const a = abreMu(CIFRA.de64(b64)); if (!ctx || !a.length) return; const b = ctx.createBuffer(1, a.length, TAXA); b.copyToChannel(a, 0); const s = ctx.createBufferSource(); s.buffer = b; s.connect(ctx.destination); fim = Math.max(fim, ctx.currentTime + 0.05); s.start(fim); fim += b.duration; tocando.add(s); s.onended = () => tocando.delete(s); }
  function cala() { for (const s of tocando) { try { s.stop(); } catch { /* já parou */ } } tocando.clear(); fim = 0; }
  function bipe() { const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime; o.frequency.value = 880; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.08, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.16); o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + 0.18); }

  // ---------- o microfone ----------
  async function microfone() {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Este navegador não tem como usar o microfone.');
    let fonte; try { fonte = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } }); }
    catch (e) { throw new Error(e.name === 'NotFoundError' ? 'Não achei nenhum microfone neste aparelho.' : 'O microfone está bloqueado neste navegador. Libera ele no cadeado, do lado do endereço.'); }
    const c = await conjunto(); await c.audioWorklet.addModule('/app/mic.js'); const de = c.createMediaStreamSource(fonte), no = new AudioWorkletNode(c, 'mic'), mudo = c.createGain(); mudo.gain.value = 0; de.connect(no); no.connect(mudo).connect(c.destination);
    return { taxa: c.sampleRate, ouve: (f) => { no.port.onmessage = (e) => f(e.data); }, fecha: () => { no.port.onmessage = null; de.disconnect(); no.disconnect(); fonte.getTracks().forEach((t) => t.stop()); } };
  }
  /** Percebe a fala pelo volume, comparado com o barulho do lugar. fala(som): a pessoa terminou. comecou(): abriu a boca. */
  function percebe(mic, { fala, comecou, nivel, silencio = 800, alto = () => 1 }) {
    const passo = 1024 / mic.taxa * 1000; let antes = [], agora = null, quieto = 0, fortes = 0; const piso = [];
    mic.ouve((b) => {
      let s = 0; for (const x of b) s += x * x; const v = Math.sqrt(s / b.length), ord = [...piso].sort((x, y) => x - y), chao = ord.length > 15 ? ord[Math.floor(ord.length * 0.2)] : 0.004, corte = Math.max(0.011, chao * 2.6) * alto(); nivel?.(v);
      if (!agora) { piso.push(v); if (piso.length > 160) piso.shift(); antes.push(b); if (antes.length > 14) antes.shift(); fortes = v > corte ? fortes + 1 : Math.max(0, fortes - 1); if (fortes >= 4) { agora = [...antes]; antes = []; quieto = 0; fortes = 0; comecou?.(); } return; }
      agora.push(b); quieto = v > Math.max(0.008, chao * 1.8) ? 0 : quieto + passo;
      if (quieto >= silencio || agora.length * passo > 40000) { const t = new Float32Array(agora.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of agora) { t.set(x, i); i += x.length; } agora = null; fala(fechaMu(pra16(t, mic.taxa))); }
    });
    return () => !!agora;
  }

  // ---------- o que o chat pede ----------
  const erro = (e) => P.json({ erro: e.message }, 422);
  P.AQUI.ouve = async (q, o) => {
    let mic; try { mic = await microfone(); } catch (e) { return erro(e); } bipe(); let som; try { som = await new Promise((ok) => { let falou = false; percebe(mic, { fala: ok, comecou: () => { falou = true; } }); setTimeout(() => falou || ok(null), 9000); }); } finally { mic.fecha(); }
    if (!som) return P.json({ texto: '' }); const d = JSON.parse(o.body || '{}'); return P.vai('ouve/som', Object.fromEntries(Object.entries(d).filter(([, v]) => v).map(([k, v]) => [k, String(v)])), 'POST', som);
  };
  let mudo = false;
  P.AQUI['viva/faz'] = (q, o) => { const d = JSON.parse(o.body || '{}'); if (d.o === 'mudo') mudo = !!d.v; if (d.o === 'cala' || d.o === 'fim') cala(); return P.vai('viva/faz', {}, 'POST', o.body); };
  P.AQUI.viva = async (q, o) => {
    let mic; try { mic = await microfone(); } catch (e) { return erro(e); } mudo = false; cala();
    let r; try { r = await P.vai('viva', q, 'POST', o.body, o.signal); } catch (e) { mic.fecha(); throw e; } if (!r.ok) { mic.fecha(); return r; }
    const enc = new TextEncoder(), dec = new TextDecoder(), le = r.body.getReader(); let ctl, b = '', ult = 0, acabou = false; const poe = (x) => { if (!acabou) try { ctl.enqueue(enc.encode(JSON.stringify(x) + '\n')); } catch { /* fechou */ } }, solta = () => { acabou = true; mic.fecha(); cala(); };
    percebe(mic, { silencio: 900, alto: () => (falando() ? 2.6 : 1), nivel: (v) => { if (!mudo && !falando() && performance.now() - ult > 100) { ult = performance.now(); poe({ t: 'nivel', v: Math.min(1, v * 9) }); } },
      comecou: () => { if (!mudo && falando()) { cala(); P.vai('viva/faz', {}, 'POST', '{"o":"cala"}').catch(() => 0); } }, fala: (som) => { if (!mudo && !acabou && som.length > TAXA * 0.35) P.vai('viva/som', {}, 'POST', som).catch(() => 0); } });
    return new Response(new ReadableStream({ start(c) { ctl = c; }, async pull(c) {
      try { for (;;) { const { done, value } = await le.read(); if (done) { solta(); c.close(); return; } b += dec.decode(value, { stream: true }); let k, foi = false; while ((k = b.indexOf('\n')) >= 0) { const l = b.slice(0, k); b = b.slice(k + 1); if (!l) continue; const d = JSON.parse(l); if (d.t === 'som') toca(d.b); else if (d.t === 'cala') cala(); else { c.enqueue(enc.encode(l + '\n')); foi = true; } } if (foi) return; } } catch (e) { solta(); c.error(e); }
    }, cancel() { solta(); le.cancel().catch(() => 0); } }), { headers: { 'Content-Type': 'application/x-ndjson' } });
  };
  P.som = { fechaMu, abreMu, pra16, percebe };
})();
