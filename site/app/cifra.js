'use strict';
// A cifra da ponte, do lado do navegador. O mesmo desenho está em ponte_cripto.py, no PC, e um teste confere que os dois se entendem.
// As chaves nascem aqui e no PC. A deste navegador fica guardada de um jeito que nem esta página consegue ler (só usar), e o site nunca vê nenhuma.
const CIFRA = (() => {
  const { subtle } = crypto, V = 'jarvis-ponte-1', enc = new TextEncoder(), dec = new TextDecoder(), by = (x) => (typeof x === 'string' ? enc.encode(x) : x);
  function b64(b) { let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
  function de64(t, n) { if (typeof t !== 'string' || !/^[\w-]*$/.test(t)) throw new Error('formato'); const s = atob(t.replace(/-/g, '+').replace(/_/g, '/')), o = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) o[i] = s.charCodeAt(i); if (n != null && o.length !== n) throw new Error('tamanho'); return o; }
  const cola = (...p) => { const o = new Uint8Array(p.reduce((s, x) => s + x.length, 0)); let i = 0; for (const x of p) { o.set(x, i); i += x.length; } return o; };
  const lista = (rot, ps) => { const l = []; for (const p of [V, rot, ...ps].map(by)) { const t = new Uint8Array(4); new DataView(t.buffer).setUint32(0, p.length); l.push(t, p); } return cola(...l); };  // o tamanho de cada parte na frente: duas listas diferentes nunca dão o mesmo texto
  const resumo = async (rot, ...ps) => new Uint8Array(await subtle.digest('SHA-256', lista(rot, ps)));
  const EC = { name: 'ECDH', namedCurve: 'P-256' }, par = () => subtle.generateKey(EC, false, ['deriveBits']), publica = async (k) => new Uint8Array(await subtle.exportKey('raw', k.publicKey));
  const junta = async (k, p) => new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: await subtle.importKey('raw', p, EC, false, []) }, k.privateKey, 256));
  const deriva = async (ikm, sal, rot, n) => new Uint8Array(await subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: sal, info: enc.encode(rot) }, await subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']), n * 8));
  const mac = async (chave, rot, ...ps) => new Uint8Array(await subtle.sign('HMAC', await subtle.importKey('raw', chave, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), await resumo(rot, ...ps)));
  const igual = (a, b) => { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; };
  const numero = async (pc, sb, sp, nb, np) => String(new DataView((await resumo('numero', pc, sb, sp, nb, np)).buffer).getBigUint64(0) % 1000000n).padStart(6, '0');
  /** Um sentido da conversa. O número do pedaço é o IV: por isso ele nunca se repete com a mesma chave. */
  async function cofre(bruta, letra, sid, uso) {
    const k = await subtle.importKey('raw', bruta, 'AES-GCM', false, [uso]), aad = cola(enc.encode(V + '|' + letra + '|'), sid), alg = (n) => { const iv = new Uint8Array(12); new DataView(iv.buffer).setBigUint64(4, BigInt(n)); return { name: 'AES-GCM', iv, additionalData: aad }; };
    return async (n, b) => new Uint8Array(await subtle[uso](alg(n), k, b));
  }
  /** O aperto de mão. guardado: { par, pub, pc (a chave pública do PC) }. volta: o "ola" que veio. -> { fecha, abre, sid } */
  async function aperto(pcId, guardado, meu, volta) {
    const pe = de64(volta.e, 65), rp = de64(volta.r, 16), sid = de64(volta.s, 12), tr = await resumo('aperto', pcId, guardado.pub, guardado.pc, meu.eb, pe, meu.rb, rp, sid);
    const ks = await deriva(cola(await junta(meu.e, pe), await junta(meu.e, guardado.pc), await junta(guardado.par, pe)), tr, 'chaves', 96), solta = ks.slice(64); return { sid: volta.s, carimba: async (quem, de) => b64(await mac(solta, 'rep-' + quem, volta.s, String(de))), fecha: await cofre(ks.slice(0, 32), 'b', sid, 'encrypt'), abre: await cofre(ks.slice(32, 64), 'p', sid, 'decrypt') };
  }
  const passa = async (b, T) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new T('deflate-raw'))).arrayBuffer());
  async function empacota(ms) { const b = enc.encode(JSON.stringify(ms)); if (b.length > 700) { const z = await passa(b, CompressionStream); if (z.length < b.length) return cola(new Uint8Array([1]), z); } return cola(new Uint8Array([0]), b); }
  async function desempacota(b) { const x = b[0] === 1 ? await passa(b.subarray(1), DecompressionStream) : b[0] === 0 ? b.subarray(1) : null, ms = x && JSON.parse(dec.decode(x)); if (!Array.isArray(ms)) throw new Error('formato'); return ms; }
  return { V, b64, de64, resumo, par, publica, junta, deriva, mac, igual, numero, aperto, empacota, desempacota, id: async (pub) => b64((await resumo('navegador', pub)).slice(0, 12)), trato: (sb, nb) => resumo('trato', sb, nb), solto: (n) => crypto.getRandomValues(new Uint8Array(n)) };
})();
if (typeof module !== 'undefined') module.exports = CIFRA;
