"""Cartão de clipe da ilha, com a cara do programa favorito. O movimento sai do logo de cada um: no Medal os triângulos do M viram "voltar" e o
rolo de filme corre pra trás; na NVIDIA o bloco verde varre a ilha; na AMD os cantos da seta travam no quadro; no Xbox os três painéis
viram o clipe; na Steam a biela puxa a linha do tempo. Estado "clipe", com extra = {app, fase, tt, ss, logo, foto}.
Fases: volta (salvando), ok (o arquivo existe), grav, marc, erro. Gravando fica só um pontinho com o tempo (mini)."""
import math, time
import numpy as np
import ilha as I

LARG, VX, VY, VW, VH = 392, 16, 13, 96, 54  # px lógicos: largura do cartão e o quadro do clipe
UMA, MEIO_V, DIR = 0x20 | 0x8000, 0x04, 0x02
BR = (255, 255, 255)
# f: fundo de cima; c: texto secundário; cor: destaque; alt: altura com a trilha embaixo; r: canto
EST = {"medal": dict(f=(10, 10, 10), c=(164, 164, 171), cor=(233, 233, 231), alt=125, r=22), "nvidia": dict(f=(12, 13, 11), c=(169, 173, 163), cor=(118, 185, 0), alt=107, r=3),
       "amd": dict(f=(18, 7, 10), c=(192, 165, 171), cor=(224, 0, 52), alt=105, r=0), "xbox": dict(f=(23, 26, 23), c=(170, 181, 166), cor=(155, 240, 11), alt=103, r=16),
       "steam": dict(f=(19, 26, 51), c=(169, 191, 212), cor=(102, 192, 244), alt=125, r=20)}
TRILHA = {"volta", "ok", "marc"}

def est(s): return EST.get((s.extra or {}).get("app") or (s.extra or {}).get("gravando"), EST["medal"])
def app(s): return (s.extra or {}).get("app") or (s.extra or {}).get("gravando") or "medal"
def vale(s): return s.estado == "clipe" or (s.estado == "contagem" and bool((s.extra or {}).get("gravando")))
def suave(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def solta(x):
    """Passa um pouco do ponto e volta (0 a 1)."""
    x = min(1.0, max(0.0, x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2
def mist(a, b, p): return tuple(a[i] + (b[i] - a[i]) * p for i in range(3))

# ---------- medidas ----------
def tamanho(s):
    k, d = s.k, s.extra or {}
    if d.get("gravando"): return (2 * 13 + 24 + s._mede("0" * len(s.dado or "0:00"), 11, True)[0] / k) * k, 34 * k
    if d.get("fase") == "erro":
        return max(220 * k, (12 + 24 + 11 + 11 + 18) * k + s._mede(d.get("tt") or "", 10.5, True)[0] + s._mede(d.get("ss") or "", 10, False)[0] + 4), 42 * k
    return LARG * k, (est(s)["alt"] if d.get("fase") in TRILHA or app(s) == "steam" else 82) * k

# ---------- forma e fundo ----------
def forma(s): return est(s)["r"], app(s) != "nvidia"  # (raio do canto, tem orelhinha?)
def fundo(s, X, Y, C, A, x0, x1, h):
    """Pinta o fundo do app por cima do fundo liso (e corta o canto da AMD). C é pré-multiplicada por A."""
    a, k = app(s), s.k; W = max(1.0, x1 - x0); h = max(1.0, h)
    if a == "medal":
        d = np.hypot((X - (x0 + x1) / 2) / (0.9 * W / 1.15), (Y - h * 1.3) / (1.2 * h)); g = np.interp(d, (0, 0.48, 0.78), (1, 0.24, 0))[..., None]; cor = np.array(EST[a]["f"], np.float32) + g * np.array((81, 81, 78), np.float32)
    elif a == "amd":
        A *= np.clip((x1 + h - 20 * k - (X + Y)) / 1.414 + 0.5, 0, 1); p = np.clip(((X - x0) + Y * 0.27) / W * 1.0 - 0.55, 0, 0.45)[..., None] / 0.45; cor = np.array(EST[a]["f"], np.float32) + p * np.array((56, -1, 12), np.float32)
    elif a == "xbox": cor = np.array(EST[a]["f"], np.float32) + np.clip(Y / max(1, h), 0, 1)[..., None] * np.array((8, 16, 6), np.float32)
    elif a == "steam": cor = np.array(EST[a]["f"], np.float32) + np.clip(((X - x0) / W * 0.35 + Y / max(1, h) * 0.85) - 0.2, 0, 1)[..., None] * np.array((-7, 53, 74), np.float32)
    else: cor = np.array(EST[a]["f"], np.float32)
    C[:] = np.clip(cor, 0, 255) / 255 * A[..., None]

# ---------- pincéis ----------
def _cena():
    """Sem foto da tela (jogo exclusivo, teste): uma cena simples."""
    y, x = np.mgrid[0:144, 0:256].astype(np.float32); a = np.empty((144, 256, 3), np.float32); a[:] = (0.43, 0.52, 0.58); a[80:] = (0.30, 0.27, 0.23); a[38:80, 26:78] = (0.30, 0.35, 0.39); a[24:80, 176:232] = (0.30, 0.35, 0.39)
    m = np.hypot(x - 128, (y - 74) * 1.0) < 8; a[m] = (0.12, 0.13, 0.15); a[82:114, 116:140] = (0.70, 0.26, 0.23); return a
CENA = _cena()
def imagem(s, x0, y0, x1, y1, r, brilho=1.0, esc=1.0, dx=0.0, tinta=None, mascara=None, skew=0.0, aperta=1.0, usa=None):
    """A foto do momento dentro de um retângulo arredondado. esc/dx mexem na foto; skew inclina (painéis do Xbox); aperta gira o painel de lado."""
    k = s.k; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hw = (x1 - x0) / 2; sob = abs(skew) * hw; reg = s._reg(cx - hw, y0 - sob, cx + hw, y1 + sob)
    if not reg or aperta <= 0.02: return
    X, Y = s.camada[0][reg], s.camada[1][reg]; U = (X - cx) / aperta; V = Y - cy - (X - cx) * skew
    qx, qy = np.abs(U) - (hw - r), np.abs(V) - ((y1 - y0) / 2 - r); m = np.clip(0.5 - (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r), 0, 1)
    if mascara is not None: m = m * mascara(X, Y)
    f = (s.extra or {}).get("foto"); f = CENA if f is None else f; H, W = f.shape[:2]; a, b = usa or ((x1 - x0) / 2, (y1 - y0) / 2); e = max(2 * a / W, 2 * b / H) * esc
    iu = np.clip(U / e + W / 2 + dx * W, 0, W - 1).astype(np.int32); iv = np.clip(V / e + H / 2, 0, H - 1).astype(np.int32); cor = f[iv, iu] * brilho
    if tinta is not None: cor = cor * (1 - tinta[1]) + np.array(tinta[0], np.float32) / 255 * tinta[1]
    C, A = s.camada[2][reg], s.camada[3][reg]; C[:] = cor * m[..., None] + C * (1 - m[..., None]); A[:] = m + A * (1 - m)
def borda(s, x0, y0, x1, y1, r, esp, cor):
    reg = s._reg(x0 - esp, y0 - esp, x1 + esp, y1 + esp)
    if not reg: return
    X, Y = s.camada[0][reg], s.camada[1][reg]; s._pinta(np.clip(s._rret(X, Y, x0 - esp, y0 - esp, x1 + esp, y1 + esp, r + esp) - s._rret(X, Y, x0, y0, x1, y1, r), 0, 1), cor, reg)
def poligono(s, pts, cor, alfa=1.0):
    """Polígono convexo (triângulo, painel inclinado), bordas lisas."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; reg = s._reg(min(xs), min(ys), max(xs), max(ys))
    if not reg: return
    X, Y = s.camada[0][reg], s.camada[1][reg]; m = np.ones_like(X); area = sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(pts))); sg = 1 if area > 0 else -1
    for i in range(len(pts)): (ax, ay), (bx, by) = pts[i - 1], pts[i]; L = math.hypot(bx - ax, by - ay) or 1; m = np.minimum(m, np.clip(sg * ((Y - ay) * (bx - ax) - (X - ax) * (by - ay)) * -1 / L + 0.5, 0, 1))
    s._pinta(m * alfa, cor, reg)
def ponto(s, cx, cy, r, t): s._circ(cx, cy, r * (0.86 + 0.14 * math.cos(t * 5.2)), (255, 59, 59))

# ---------- o cartão ----------
def desenha(s, x0, x1, h):
    k, d = s.k, s.extra or {}; t = time.time() - s.t0; f, a, e = d.get("fase"), app(s), est(s)
    if d.get("gravando"): return _mini(s, x0, x1, h, a)
    if f == "erro":
        x = x0 + 12 * k; _logo(s, a, x, h / 2 - 12 * k, 24 * k); x += 35 * k; w = s._mede(d.get("tt") or "", 10.5, True)[0] + 2
        s._texto([(d.get("tt") or "", x, 0, x + w, h, 10.5, True, I_BR(s), UMA | MEIO_V), (d.get("ss") or "", x + w + 11 * k, 0, x1 - 10 * k, h, 10, False, e["c"], UMA | MEIO_V)]); return
    v = (x0 + VX * k, VY * k, x0 + (VX + VW) * k, (VY + VH) * k); {"medal": _medal, "nvidia": _nvidia, "amd": _amd, "xbox": _xbox, "steam": _steam}[a](s, f, t, v, x0 + VX * k, x1 - VX * k, h)
    ss = d.get("ss") or ""
    if f == "grav" and d.get("desde"): import captura; ss = " · ".join(p for p in (captura.relogio(time.time() - d["desde"]), ss) if p)
    tx = v[2] + 15 * k; fim = x1 - 54 * k; ap = min(1.0, t / 0.2) if f == "volta" else 1.0
    s._texto([(d.get("tt") or "", tx, 17 * k, fim, 43 * k, 13.5, True, mist(e["f"], (245, 245, 247), ap), UMA | MEIO_V), (ss, tx, 44 * k, fim, 63 * k, 10, False, mist(e["f"], e["c"], ap), UMA | MEIO_V)])
    _logo(s, a, x1 - 46 * k, 13 * k, 30 * k)
    if a == "nvidia" and f == "volta" and t < 0.95:  # o bloco verde varre a ilha inteira
        p = t / 0.95; L = x1 - x0; b0, b1 = (x1 - L * suave(p / 0.45), x1) if p < 0.45 else (x0, x0 + L * (1 - suave((p - 0.45) / 0.55)))
        if b1 - b0 > 1: s._ret(b0, -2 * k, b1, h - 0.5, 0, (118, 185, 0))
def I_BR(s): return (245, 245, 247)
def _logo(s, a, x, y, lado):
    img = (s.extra or {}).get("logo")
    if img is not None: s._imagem(x, y, img, lado)
    else: s._ret(x, y, x + lado, y + lado, lado * 0.22, EST[a]["cor"])

def _mini(s, x0, x1, h, a):
    k, t, m = s.k, time.time(), h / 2; x = x0 + 13 * k
    if a == "nvidia": s._ret(x, m - 7 * k, x + 7 * k, m + 7 * k, 0, (118, 185, 0) if int(t * 1.8) % 2 else (60, 92, 6)); ponto(s, x + 13 * k, m, 3.4 * k, t)
    elif a == "xbox":
        for i in range(3): b = (4 + 5 * abs(math.sin(t * (4.4, 6.1, 5.2)[i] + i))) * k; cx = x + (2.6 + 6 * i) * k; poligono(s, [(cx - 2.4 * k, m + b + 0.5 * k), (cx - 2.4 * k, m - b + 0.5 * k), (cx + 2.4 * k, m - b - 0.5 * k), (cx + 2.4 * k, m + b - 0.5 * k)], (155, 240, 11))
    elif a == "steam": s._anel(x + 8 * k, m, 6.2 * k, 2.6 * k, (102, 192, 244), t * 4, t * 4 + 4.4); ponto(s, x + 8 * k, m, 3 * k, t)
    elif a == "amd": _cantos(s, x + 8 * k, m, 6 * k, 6 * k, 0, 4.2 * k, 1.8 * k); ponto(s, x + 8 * k, m, 3.4 * k, t)
    else: s._anel(x + 8 * k, m, 6.4 * k, 1.8 * k, (90, 90, 88)); s._anel(x + 8 * k, m, 6.4 * k, 1.8 * k, BR, t * 5, t * 5 + 1.7); ponto(s, x + 8 * k, m, 3.2 * k, t)
    s._texto([(s.dado or "", x + 24 * k, 0, x1 - 8 * k, h, 11, True, (245, 245, 247), UMA | MEIO_V)])

# ---- Medal: rolo de filme e os dois triângulos do M
def _medal(s, f, t, v, xa, xb, h):
    k = s.k; x0, y0, x1, y1 = v; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if f == "volta":
        imagem(s, *v, 5 * k, 0.5, 1.06)
        for i in (0, 1): a = 0.5 + 0.5 * math.sin(t * 11 - i * 1.4); X = cx + (-9 + 17 * i - 4 * a) * k; poligono(s, [(X - 7.5 * k, cy), (X + 7.5 * k, cy - 9.5 * k), (X + 7.5 * k, cy + 9.5 * k)], BR, 0.6 + 0.4 * (1 - a))
    elif f == "grav":
        s._anel(cx, cy, 23 * k, 5 * k, (58, 58, 57)); s._anel(cx, cy, 23 * k, 5 * k, BR, t * 5.7, t * 5.7 + 1.6); ponto(s, cx, cy, 10 * k, t)
    else:
        e = 1 + 0.5 * (1 - solta(t / 0.4)); hw, hh = (x1 - x0) / 2 * e, (y1 - y0) / 2 * e; al = min(1, t / 0.15); imagem(s, cx - hw, cy - hh, cx + hw, cy + hh, 5 * k, al); borda(s, cx - hw, cy - hh, cx + hw, cy + hh, 5 * k, 2.2 * k, mist((20, 20, 20), BR, al))
    if f not in TRILHA: return
    L, G = 52 * k, 4 * k; y = h - 45 * k; passo = L + G; anda = (-390 + 362 * suave(t / 1.1)) * k if t < 1.1 else (-28 + (t - 1.1) * 150) * k
    ini = xa + (anda if f == "volta" else -28 * k); eu = xa + (xb - xa) * 0.62
    X = s.camada[0]; corte = lambda XX, YY: np.clip(np.minimum(XX - xa, xb - XX) + 0.5, 0, 1)
    n0 = math.floor((xa - ini) / passo); apaga = 1.0 if f == "volta" else 0.45
    for i in range(n0, n0 + 9):
        a = ini + i * passo; alvo = f == "marc" and a <= eu < a + passo
        if a + L < xa or a > xb: continue
        imagem(s, a, y, a + L, y + 30 * k, 3 * k, 1.0 if alvo else apaga * (0.8 + 0.2 * ((i * 37) % 5) / 4), 1 + 0.05 * ((i * 53) % 4), ((i * 29) % 7 - 3) * 0.012, mascara=corte)
        if alvo:
            borda(s, a, y, a + L, y + 30 * k, 3 * k, 1.8 * k, BR); q = solta(t / 0.45); py = y - 34 * k * (1 - q); m = a + L / 2; poligono(s, [(m - 7 * k, py - 9 * k), (m + 7 * k, py - 9 * k), (m, py + 3 * k)], BR)

# ---- NVIDIA: cantos retos, bloco verde, um tracinho por fatia do clipe
def _nvidia(s, f, t, v, xa, xb, h):
    k = s.k; x0, y0, x1, y1 = v; V = (118, 185, 0)
    if f == "grav":
        m = (x0 + x1) / 2; s._ret(x0, y0, m, y1, 0, V if int(t * 1.8) % 2 == 0 else (52, 80, 8)); s._ret(m, y0, x1, y1, 0, (27, 30, 23)); ponto(s, (m + x1) / 2, (y0 + y1) / 2, 9 * k, t); return
    imagem(s, *v, 0)
    if f == "volta":
        q = abs(((t * 1.8) % 2) - 1); q = round(q * 5) / 5; w = (x1 - x0) * (0.12 + 0.38 * q); reg = s._reg(x1 - w, y0, x1, y1)
        if reg: X, Y = s.camada[0][reg], s.camada[1][reg]; m = s._rret(X, Y, x1 - w, y0, x1, y1, 0)[..., None]; s.camada[2][reg] = s.camada[2][reg] * (1 - m) + s.camada[2][reg] * m * np.array(V, np.float32) / 190
    else: q = suave(t / 0.35); s._ret(x0 - 6 * k, y1 - (y1 - y0) * q, x0, y1, 0, V)
    y = h - 27 * k; w = (xb - xa + 3 * k) / 30; cheios = 30 if f != "volta" else min(30, int(t / 0.96 * 30)); pulso = f == "volta" and cheios == 30
    for i in range(30):
        ligado = 29 - i < cheios; c = V if ligado else (43, 46, 39)
        if pulso: c = mist((52, 80, 8), V, 0.5 + 0.5 * math.cos((i * 0.35 + t * 7)))  # esperando o arquivo: a onda corre pra trás
        s._ret(xa + i * w, y, xa + i * w + w - 3 * k, y + 12 * k, 0, c)

# ---- AMD: os cantos da seta do logo como mira de câmera
def _cantos(s, cx, cy, hw, hh, ang, perna, esp, cor=(224, 0, 52)):
    c, n = math.cos(ang), math.sin(ang); R = lambda x, y: (cx + x * c - y * n, cy + x * n + y * c)
    for sx, sy in ((1, -1), (-1, 1)):
        q = R(sx * hw, sy * hh); a = R(sx * (hw - perna), sy * hh); b = R(sx * hw, sy * (hh - perna)); s._linha(*a, *q, esp, cor); s._linha(*q, *b, esp, cor)
def _amd(s, f, t, v, xa, xb, h):
    k = s.k; x0, y0, x1, y1 = v; cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; imagem(s, *v, 0, 0.8 if f == "volta" else 1.0)
    ang, e = 0.0, 1.0
    if f == "volta": p = (t % 2.2) / 1.1 if t > 1.1 else t / 1.1; ang = math.pi * (1 - suave(p / 0.7)) if t < 1.1 else 0.0; e = 1.35 - 0.07 * min(1, p / 0.7) - 0.28 * suave((p - 0.7) / 0.3) if t < 1.1 else 1.06 + 0.06 * math.sin(t * 7)
    elif f == "grav": e = 1.045 + 0.045 * math.sin(t * 4.5)
    else: e = 1 + 0.3 * (1 - solta(t / 0.35))
    g = 3.5 * k; _cantos(s, cx, cy, (hw + g) * e, (hh + g) * e, ang, 20 * k, 5.5 * k)
    if f == "grav": ponto(s, cx, cy, 10 * k, t); return
    y0t, y1t = h - 25 * k, h - 15 * k; fim = xb - 26 * k; reg = s._reg(xa - 8 * k, y0t, fim + 8 * k, y1t)
    if not reg: return
    X, Y = s.camada[0][reg], s.camada[1][reg]; U = X + (Y - (y0t + y1t) / 2) * 0.7; faixa = lambda a, b: np.clip(np.minimum(np.minimum(U - a, b - U), np.minimum(Y - y0t, y1t - Y)) + 0.5, 0, 1)
    s._pinta(faixa(xa, fim), (53, 16, 26), reg); cheio = 1.0 if f != "volta" else suave(t / 1.05); m = faixa(fim - (fim - xa) * cheio, fim)
    if f == "volta" and t > 1.05: m = m * (0.55 + 0.45 * (0.5 + 0.5 * np.cos(U / (26 * k) + t * 8)))
    p = np.clip((U - xa) / max(1, fim - xa), 0, 1)[..., None]; cor = np.array((255, 90, 54), np.float32) * (1 - p) + np.array((224, 0, 52), np.float32) * p; C, A = s.camada[2][reg], s.camada[3][reg]; C[:] = cor / 255 * m[..., None] + C * (1 - m[..., None]); A[:] = m + A * (1 - m)

# ---- Xbox: três painéis inclinados
def _xbox(s, f, t, v, xa, xb, h):
    k = s.k; x0, y0, x1, y1 = v; V = (155, 240, 11); g = 3.5 * k; w = (x1 - x0 - 2 * g) / 3; sk = -math.tan(math.radians(9))
    if f == "volta":
        for i in range(3): a = x0 + i * (w + g); ap = abs(math.cos(math.pi * ((t * 1.55) - i * 0.17))); imagem(s, a, y0, a + w, y1, 4 * k, 1.0, 1.2, (i - 1) * 0.16, (V, 0.2 + 0.45 * (1 - ap)), None, sk, max(0.05, ap), ((x1 - x0) / 2, (y1 - y0) / 2))
    elif f == "grav":
        for i in range(3):
            q = 0.35 + 0.65 * abs(math.sin(t * (2.9, 4.1, 3.4)[i] + i)); a = x0 + i * (w + g); tp = y1 - (y1 - y0) * q; o = w / 2 * sk; poligono(s, [(a, y1 - o), (a, tp - o), (a + w, tp + o), (a + w, y1 + o)], V)
        return
    else:
        q = solta(t / 0.5); p = min(1.0, max(0.0, q)); corte = 0.34 * (1 - p) * (x1 - x0); ma = (x0 + x1) / 2
        dentro = (lambda XX, YY: np.clip(np.minimum(XX - (x0 + corte), (x1 - corte) - XX) + 0.5, 0, 1)) if p < 1 else None
        imagem(s, *v, 5 * k, 1.0, mascara=dentro, skew=sk * (1 - p))
        if p >= 0.98: borda(s, *v, 5 * k, 2 * k, V)
    _tres(s, t, f, xa, xb, h)
def _tres(s, t, f, xa, xb, h):
    k = s.k; w = (xb - xa - 10 * k) / 3; y = h - 23 * k
    for i in range(3):
        a = xa + i * (w + 5 * k); s._ret(a, y, a + w, y + 8 * k, 4 * k, (44, 58, 41)); q = 1.0 if f != "volta" else min(1.0, max(0.0, t / 0.34 - (2 - i)))
        if f == "volta" and t > 1.05: q = 1.0
        c = (155, 240, 11) if f != "volta" or t <= 1.05 else mist((62, 96, 20), (155, 240, 11), 0.5 + 0.5 * math.cos(t * 7 + i * 1.6))
        if q > 0.04: s._ret(a + w - max(8 * k, w * q), y, a + w, y + 8 * k, 4 * k, c)

# ---- Steam: biela e linha do tempo
def _steam(s, f, t, v, xa, xb, h):
    k = s.k; x0, y0, x1, y1 = v; u = (x1 - x0) / 64; gira = f == "grav"; ang = math.radians(3 + 19 * math.sin(t * 4.8)) if gira or t < 0.9 else math.radians(3); c, n = math.cos(ang), math.sin(ang)
    P = lambda x, y: (x0 + (22 + (x - 22) * c - (y - 24) * n) * u, y0 + (24 + (x - 22) * n + (y - 24) * c) * u); a, b, m = P(6, 21), P(22, 24), P(46, 13)
    s._linha(*a, *b, 8 * u, BR); s._linha(*b, *m, 8 * u, BR); s._circ(*b, 6.5 * u, BR); s._circ(*b, 3.6 * u, (26, 63, 102)); s._circ(*m, 10 * u, BR); s._circ(*m, 6.5 * u, (20, 52, 90)); r = t * 4.8; s._circ(m[0] + 4.2 * u * math.sin(r), m[1] - 4.2 * u * math.cos(r), 1.7 * u, (102, 192, 244))
    y = h - 15 * k; reg = s._reg(xa, y - 14 * k, xb, y)
    if reg:
        X, Y = s.camada[0][reg], s.camada[1][reg]; passo = 12 * k; U = X - xa + (t * 20 * k if gira else 0.0); d = np.abs((U + passo / 2) % passo - passo / 2); alta = np.abs((U + passo * 2.5) % (passo * 5) - passo * 2.5) < passo / 2
        m_ = np.clip(1.25 * k - d, 0, 1) * np.where(alta, Y >= y - 13 * k, Y >= y - 8 * k) * np.clip((X - xa) / (0.12 * (xb - xa)), 0, 1) * np.clip((xb - X) / (0.12 * (xb - xa)), 0, 1) * 0.85; s._pinta(m_.astype(np.float32), (102, 192, 244), reg)
    L = xb - xa; s._ret(xa + L * 0.88, y - 30 * k, xa + L * 0.88 + 2 * k, y, 0, (255, 90, 90))
    if f == "marc": q = solta(t / 0.5); px = xa + L * 0.62; py = y - 24 * k - 34 * k * (1 - q); s._ret(px, py, px + 2.5 * k, py + 24 * k, 0, BR); poligono(s, [(px + 1 * k, py), (px + 13 * k, py + 6.5 * k), (px + 1 * k, py + 13 * k)], (102, 192, 244))
