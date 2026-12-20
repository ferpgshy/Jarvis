"""Abrir e fechar programa: a ilha vira um portão. A luz (cor do ícone) vaza pela fresta enquanto carrega e só escancara quando a janela aparece.
Estado "abrir", extra = {nome, img, cor, fase, e, es, d, ds, ss, quando}. Fases: abrindo, falta (a Riot espera o clique), aberto, fechado."""
import math, time
import numpy as np

UMA, MEIO_V, DIR, CENTRO = 0x20 | 0x8000, 0x04, 0x02, 0x01
BR, CZ = (245, 245, 247), (165, 165, 173)
MOLA = {"f": (170, 17), "o": (190, 18)}  # fresta e quanto o ícone tomou a cena

def _fase(s): return (s.extra or {}).get("fase") or "abrindo"
def _lado(s): d = s.extra or {}; return min(196 * s.k, max(s._mede(d.get(a) or "", 10.5, True)[0] if i % 2 == 0 else s._mede(d.get(a) or "", 8.5, False)[0] for i, a in enumerate(("e", "es", "d", "ds"))) + 2)
def fresta(s): return {"abrindo": 44, "falta": 58, "fechado": 0}.get(_fase(s))
def tamanho(s):
    k, f = s.k, _fase(s)
    if f == "aberto": return min(440 * k, max(236 * k, s._mede((s.extra or {}).get("nome") or "", 11.5, True)[0] + 64 * k)), 112 * k
    return min(460 * k, 2 * (_lado(s) + 31 * k) + fresta(s) * k), (62 if f == "falta" else 44) * k
def cor_do_icone(img):
    """A cor viva do ícone (RGBA pré-multiplicado de 0 a 1), pra luz ficar com a cara do programa."""
    if img is None: return (123, 135, 148)
    a = img[::4, ::4].astype(np.float32).reshape(-1, 4); al = np.maximum(a[:, 3:], 1e-3); c = np.clip(a[:, :3] / al, 0, 1); mx, mn = c.max(1), c.min(1); p = a[:, 3] * (mx - mn) ** 2 * mx
    if p.sum() < 1.0: return (123, 135, 148)
    r = (c * p[:, None]).sum(0) / p.sum() * 255; return tuple(int(v) for v in r)

def _anda(s, alvo_f, alvo_o):
    """Molas da fresta e da abertura, no tempo real (não depende de quantos quadros saíram)."""
    agora = time.perf_counter(); m = getattr(s, "_porta", None)
    if m is None or m["t0"] != s.t0: m = s._porta = {"t0": s.t0, "t": agora, "f": 300.0 if _fase(s) == "fechado" else 0.0, "vf": 0.0, "o": 1.0 if _fase(s) == "fechado" else 0.0, "vo": 0.0}
    dt = min(0.1, agora - m["t"]); m["t"] = agora
    for _ in range(4):
        for n, alvo in (("f", alvo_f), ("o", alvo_o)): K, D = MOLA[n]; m["v" + n] += ((alvo - m[n]) * K - m["v" + n] * D) * dt / 4; m[n] += m["v" + n] * dt / 4
    if m["f"] < 0: m["f"], m["vf"] = 0.0, abs(m["vf"]) * 0.25  # as folhas batem uma na outra
    return m["f"], min(1.15, max(0.0, m["o"]))

def desenha(s, x0, x1, h, tw):
    d, k, t = s.extra or {}, s.k, time.time(); fase = _fase(s); cor = np.array(d.get("cor") or (123, 135, 148), np.float32); cx = (x0 + x1) / 2
    quando = time.time() - (d.get("quando") or s.t0); aberto = fase == "aberto"; fech = fase == "fechado" and quando > 0.35
    f, o = _anda(s, (tw / k + 60) if aberto or (fase == "fechado" and not fech) else fresta(s), 1.0 if aberto or (fase == "fechado" and not fech) else 0.0)
    if fase in ("abrindo", "falta"): f = max(0.0, f + (3 if fase == "abrindo" else 4) * (math.sin(t * 3.85) * 0.6 + math.sin(t * 10.3) * 0.25) * min(1, f / 20))
    X, Y, C, A, bx0, by1 = s.camada; a0, a1 = cx - f * k / 2, cx + f * k / 2
    if f > 0.3:  # o lado de dentro: luz da cor do programa, com raios
        cy = h * 0.40; R = max(x1 - x0, 120 * k); dist = np.hypot((X - cx) / (0.52 * R), (Y - cy) / (1.15 * h)); claro = cor + (255 - cor) * 0.10
        g = np.stack([np.interp(dist, (0, 0.28, 0.85, 1.3), (claro[i], cor[i], cor[i] * 0.42, cor[i] * 0.20)) for i in range(3)], -1)
        ang = np.arctan2(Y - cy, X - cx); raio = np.clip(np.sin(ang * 9 + t * 0.35) * 0.9 + np.sin(ang * 5 - t * 0.22) * 0.5, 0, 1) * np.clip(1.15 - dist, 0, 1) * np.clip(dist * 4, 0, 1)
        C[:] = np.clip(g + raio[..., None] * 78, 0, 255) / 255 * A[..., None]
        lado = (26 + 30 * o) * k; iy = (h - lado) / 2 * (1 - min(o, 1)) + 12 * k * min(o, 1)
        if d.get("img") is not None: s._imagem(cx - lado / 2, iy, d["img"], lado)
        if fase == "falta":  # o botão Jogar pulsando no meio da fresta
            p = (t * 0.9) % 1; r = 14 * k; s._circ(cx, h / 2, r + 10 * k * p, tuple(int(v + (255 - v) * (0.5 * (1 - p))) for v in cor)); s._circ(cx, h / 2, r, (255, 255, 255))
            import ilha_clipes; ilha_clipes.poligono(s, [(cx - 4 * k, h / 2 - 6.5 * k), (cx + 7 * k, h / 2), (cx - 4 * k, h / 2 + 6.5 * k)], tuple(int(v) for v in cor * 0.85))
    if a0 > x0 - 12 * k:  # as folhas
        m = np.clip(np.maximum(a0 - X, X - a1) + 0.5, 0, 1); bx = np.maximum(a0 - X, X - a1) / k; forca = min(1.0, f / 8)
        brilho = np.clip(1 - bx / 26, 0, 1) ** 1.6 * 0.46 * forca; fio = np.clip(1.6 - bx, 0, 1) * forca
        pin = (cor * brilho[..., None] * (1 - fio[..., None]) + (cor * 0.35 + 255 * 0.65) * fio[..., None]) / 255; m = m * A
        C[:] = pin * m[..., None] + C * (1 - m[..., None] / np.maximum(A, 1e-3)[..., None])
        if not aberto or o < 0.3:
            L = _lado(s); it = []
            for tx, sub, xa, xb, fl in ((d.get("e"), d.get("es"), a0 - 13 * k - L, a0 - 13 * k, DIR), (d.get("d"), d.get("ds"), a1 + 13 * k, a1 + 13 * k + L, 0)):
                if tx: it.append((tx, xa, h / 2 - (19 if sub else 11) * k, xb, h / 2 + (2 if sub else 11) * k, 10.5, True, BR, UMA | MEIO_V | fl))
                if sub: it.append((sub, xa, h / 2 + 1 * k, xb, h / 2 + 19 * k, 8.5, False, CZ, UMA | MEIO_V | fl))
            if it: s._texto(it)
    if aberto and o > 0.6:
        p = min(1.0, (o - 0.6) / 0.3); fundo = cor * 0.5; mist = lambda c: tuple(int(fundo[i] + (c[i] - fundo[i]) * p) for i in range(3))
        s._texto([(d.get("nome") or "", x0 + 10 * k, 71 * k, x1 - 10 * k, 91 * k, 11.5, True, mist((255, 255, 255)), UMA | MEIO_V | CENTRO), (d.get("ss") or "", x0 + 10 * k, 88 * k, x1 - 10 * k, 105 * k, 8.5, False, mist((236, 236, 240)), UMA | MEIO_V | CENTRO)])
