"""A cifra da ponte entre o site e este PC, toda com o que o próprio Windows já traz (CNG, bcrypt.dll): P-256 pra combinar a chave e AES-256-GCM pra fechar cada pedaço.
O site e o banco dele só carregam os pedaços fechados. O mesmo desenho, do lado do navegador, está em site/app/ponte.js, e um teste confere que os dois se entendem."""
import base64, ctypes, hashlib, hmac, secrets, struct
from ctypes import wintypes as W

class Ruim(ValueError): "Chave torta, ou pedaço mexido no caminho."
V = b"jarvis-ponte-1"
_b = ctypes.WinDLL("bcrypt"); _PV, _UL = ctypes.c_void_p, W.ULONG
for n, a in {"BCryptOpenAlgorithmProvider": (_PV, W.LPCWSTR, W.LPCWSTR, _UL), "BCryptSetProperty": (_PV, W.LPCWSTR, _PV, _UL, _UL), "BCryptGenerateKeyPair": (_PV, _PV, _UL, _UL), "BCryptFinalizeKeyPair": (_PV, _UL),
             "BCryptExportKey": (_PV, _PV, W.LPCWSTR, _PV, _UL, _PV, _UL), "BCryptImportKeyPair": (_PV, _PV, W.LPCWSTR, _PV, _PV, _UL, _UL), "BCryptDestroyKey": (_PV,), "BCryptSecretAgreement": (_PV, _PV, _PV, _UL),
             "BCryptDeriveKey": (_PV, W.LPCWSTR, _PV, _PV, _UL, _PV, _UL), "BCryptDestroySecret": (_PV,), "BCryptGenerateSymmetricKey": (_PV, _PV, _PV, _UL, _PV, _UL, _UL),
             "BCryptEncrypt": (_PV, _PV, _UL, _PV, _PV, _UL, _PV, _UL, _PV, _UL), "BCryptDecrypt": (_PV, _PV, _UL, _PV, _PV, _UL, _PV, _UL, _PV, _UL)}.items():
    f = getattr(_b, n); f.argtypes, f.restype = a, ctypes.c_long
def _ok(r, o):
    if r: raise Ruim(f"{o}: 0x{r & 0xffffffff:08x}")
def _alg(nome):
    h = _PV(); _ok(_b.BCryptOpenAlgorithmProvider(ctypes.byref(h), nome, None, 0), nome); return h
_EC, _AES = _alg("ECDH_P256"), _alg("AES")
_gcm = ctypes.create_unicode_buffer("ChainingModeGCM"); _ok(_b.BCryptSetProperty(_AES, "ChainingMode", _gcm, ctypes.sizeof(_gcm), 0), "GCM")

b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip("=")
def de64(t, n=None):
    if not isinstance(t, str): raise Ruim("formato")
    try: b = base64.b64decode(t.encode("ascii") + b"=" * (-len(t) % 4), b"-_", validate=True)
    except (ValueError, UnicodeError): raise Ruim("formato") from None
    if n is not None and len(b) != n: raise Ruim("tamanho")
    return b

# ---------- P-256 ----------
def _importa(tipo, blob):
    k = _PV(); _ok(_b.BCryptImportKeyPair(_EC, None, tipo, ctypes.byref(k), blob, len(blob), 0), "chave"); return k
def nova():
    """-> (segredo de 32 bytes, chave pública de 65)"""
    k = _PV(); _ok(_b.BCryptGenerateKeyPair(_EC, ctypes.byref(k), 256, 0), "gerar"); _ok(_b.BCryptFinalizeKeyPair(k, 0), "gerar")
    try: b = ctypes.create_string_buffer(104); n = _UL(); _ok(_b.BCryptExportKey(k, None, "ECCPRIVATEBLOB", b, 104, ctypes.byref(n), 0), "exportar")
    finally: _b.BCryptDestroyKey(k)
    x = b.raw[8:n.value]; return x[64:96], b"\x04" + x[:64]
def confere(pub):
    """A chave de fora é um ponto da curva? Ponto torto é o jeito clássico de roubar o segredo aos poucos."""
    if not isinstance(pub, bytes) or len(pub) != 65 or pub[0] != 4 or not na_curva(pub): raise Ruim("chave")
    return pub
_P = 2 ** 256 - 2 ** 224 + 2 ** 192 + 2 ** 96 - 1; _B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
def na_curva(pub): x, y = int.from_bytes(pub[1:33], "big"), int.from_bytes(pub[33:], "big"); return x < _P and y < _P and (y * y - (x * x * x - 3 * x + _B)) % _P == 0
def junta(seg, minha, dela):
    """O segredo que só os dois lados conseguem calcular (32 bytes)."""
    confere(dela); a = _importa("ECCPRIVATEBLOB", struct.pack("<II", 0x324B4345, 32) + minha[1:] + seg); b = s = None
    try:
        b = _importa("ECCPUBLICBLOB", struct.pack("<II", 0x314B4345, 32) + dela[1:]); s = _PV(); _ok(_b.BCryptSecretAgreement(a, b, ctypes.byref(s), 0), "juntar")
        o = ctypes.create_string_buffer(32); n = _UL(); _ok(_b.BCryptDeriveKey(s, "TRUNCATE", None, o, 32, ctypes.byref(n), 0), "juntar"); return o.raw[:n.value][::-1]  # o Windows entrega ao contrário
    finally:
        if s: _b.BCryptDestroySecret(s)
        for k in (a, b):
            if k: _b.BCryptDestroyKey(k)

# ---------- AES-256-GCM ----------
class _Info(ctypes.Structure):
    _fields_ = [("cb", _UL), ("versao", _UL), ("iv", _PV), ("n_iv", _UL), ("aad", _PV), ("n_aad", _UL), ("tag", _PV), ("n_tag", _UL), ("mac", _PV), ("n_mac", _UL), ("cbAAD", _UL), ("cbData", ctypes.c_ulonglong), ("flags", _UL)]
class Cofre:
    """Uma chave, um sentido. O número do pedaço é o IV: por isso ele nunca se repete com a mesma chave."""
    def __init__(s, chave, aad):
        if len(chave) != 32: raise Ruim("tamanho")
        s.k, s.aad = _PV(), aad; _ok(_b.BCryptGenerateSymmetricKey(_AES, ctypes.byref(s.k), None, 0, chave, 32, 0), "chave")
    def _roda(s, f, n, dado, tag):
        if not 0 <= n < 2 ** 53: raise Ruim("número")
        iv = ctypes.create_string_buffer(struct.pack(">IQ", 0, n), 12); aad = ctypes.create_string_buffer(s.aad, len(s.aad)); i = _Info(ctypes.sizeof(_Info), 1, ctypes.addressof(iv), 12, ctypes.addressof(aad), len(s.aad), ctypes.addressof(tag), 16)
        o = ctypes.create_string_buffer(len(dado) or 1); q = _UL(); _ok(f(s.k, dado, len(dado), ctypes.byref(i), None, 0, o, len(dado), ctypes.byref(q), 0), "cifra"); return o.raw[:q.value]
    def fecha(s, n, dado): t = ctypes.create_string_buffer(16); c = s._roda(_b.BCryptEncrypt, n, dado, t); return c + t.raw
    def abre(s, n, dado):
        if len(dado) < 16: raise Ruim("curto")
        return s._roda(_b.BCryptDecrypt, n, dado[:-16], ctypes.create_string_buffer(dado[-16:], 16))
    def __del__(s):
        if getattr(s, "k", None): _b.BCryptDestroyKey(s.k); s.k = None

# ---------- as contas dos dois lados ----------
def resumo(rotulo, *ps):
    """SHA-256 com o tamanho de cada parte na frente: duas listas diferentes nunca dão o mesmo texto."""
    m = hashlib.sha256()
    for p in (V, rotulo, *ps): p = p.encode() if isinstance(p, str) else p; m.update(struct.pack(">I", len(p)) + p)
    return m.digest()
def deriva(ikm, sal, rotulo, n):
    prk = hmac.new(sal, ikm, hashlib.sha256).digest(); o = t = b""
    for i in range(1, 256):
        if len(o) >= n: break
        t = hmac.new(prk, t + rotulo + bytes([i]), hashlib.sha256).digest(); o += t
    return o[:n]
def chaves(ikm, tr): k = deriva(ikm, tr, b"chaves", 96); return k[:32], k[32:64], k[64:]  # (navegador -> PC, PC -> navegador, os recados soltos desta ligação)
def numero(pc, sb, sp, nb, np): return f"{int.from_bytes(resumo(b'numero', pc, sb, sp, nb, np)[:8], 'big') % 10 ** 6:06d}"
def trato(sb, nb): return resumo(b"trato", sb, nb)
def carimbo(chave, rotulo, *ps): return hmac.new(chave, resumo(rotulo, *ps), hashlib.sha256).digest()
def id_de(pub): return b64(resumo(b"navegador", pub)[:12])
igual = hmac.compare_digest

def do_pc(pc, seg_p, pub_p, pub_b, eb, rb):
    """O lado do PC no aperto de mão. -> (o que volta pro navegador, o cofre que abre, o cofre que fecha, a chave dos recados soltos)"""
    confere(eb); se, pe = nova(); rp, sid = secrets.token_bytes(16), secrets.token_bytes(12); tr = resumo(b"aperto", pc, pub_b, pub_p, eb, pe, rb, rp, sid)
    kb, kp, solta = chaves(junta(se, pe, eb) + junta(seg_p, pub_p, eb) + junta(se, pe, pub_b), tr)
    return {"s": b64(sid), "e": b64(pe), "r": b64(rp)}, Cofre(kb, V + b"|b|" + sid), Cofre(kp, V + b"|p|" + sid), solta
