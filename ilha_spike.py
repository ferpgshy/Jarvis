"""Ligar e desligar o modo spike: o triângulo se monta, trava e acende, e a barra do timer aparece embaixo (as mesmas medidas da contagem em ilha._spike).
Estado "armar", extra = {fase}: ligou ou desligou. O cartão cuida do próprio tempo e some sozinho."""
import math, time
import ilha as I

UMA, MEIO_V, DIR, CENTRO = 0x20 | 0x8000, 0x04, 0x02, 0x01
RUBRO = (255, 70, 85)
CHEIO, MINI, SAIDA = 4.3, 1.9, 2.0  # s: aviso inteiro, só o triângulo respirando, e o aviso de desligado
VERT = ((12, 5), (19.5, 18), (4.5, 18))
_p = lambda t, a, b: min(1.0, max(0.0, (t - a) / (b - a)))
_sai = lambda p: 1 - (1 - p) ** 3
def _passa(p): c = 1.9; return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2  # encaixa passando um pouco do ponto

def _mix(a, b, p): return tuple(int(a[i] * p + b[i] * (1 - p)) for i in range(3))

def ligou(s): return (s.extra or {}).get("fase") != "desligou"
def idade(s): return time.time() - s.t0
def acabou(s): return idade(s) > (CHEIO + MINI if ligou(s) else SAIDA)
def tamanho(s):
    k = s.k
    if not ligou(s): return s._mede("Modo spike desligado", 10.5, True)[0] + 66 * k, 40 * k
    v = _p(idade(s), CHEIO, CHEIO + 0.4); v = v * v * (3 - 2 * v); return (300 - 246 * v) * k, (66 - 32 * v) * k  # encolhe aos poucos: a mola sozinha passava do ponto

def triangulo(s, cx, cy, G, cor, anel=None, longe=(0, 0, 0), miolo=1.0, trilho=None):
    """longe: quanto cada lado ainda está fora do lugar (0 = encaixado, 1 = fora)."""
    k, u = s.k, G / 24; m = lambda c, a: _mix(c, s.fundo_cor, a) if a < 1 else c
    if anel is not None:
        R = G / 2 + 2 * k; s._anel(cx, cy, R, 1.8 * k, trilho or I.TRILHO)
        if anel > 0.01: s._anel(cx, cy, R, 1.8 * k, cor, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(0.999, anel))
    for i in range(3):
        if longe[i] >= 1: continue
        (ax, ay), (bx, by) = VERT[i], VERT[(i + 1) % 3]; mx, my = (ax + bx) / 2 - 12, (ay + by) / 2 - 13.6; l = math.hypot(mx, my) or 1; dx, dy = mx / l * longe[i] * 34, my / l * longe[i] * 34
        s._linha(cx + (ax - 12 + dx) * u, cy + (ay - 12 + dy) * u, cx + (bx - 12 + dx) * u, cy + (by - 12 + dy) * u, 2 * u, m(cor, 1 - max(0.0, longe[i]) * 0.85))
    if miolo > 0.02: s._circ(cx, cy + 1.5 * u, 2.2 * u * miolo, cor)

def desenha(s, x0, x1, h):
    k, t = s.k, idade(s); cx = (x0 + x1) / 2; m = lambda c, a: _mix(c, s.fundo_cor, min(1.0, max(0.0, a))); escuro = m(RUBRO, 0.22)
    if not ligou(s):  # os lados se soltam e apagam
        q = _sai(_p(t, 0.45, 1.1)); triangulo(s, x0 + 26 * k, h / 2, 18 * k, RUBRO if t < 0.45 else (108, 108, 114), 1 - _sai(_p(t, 0.05, 0.45)), (q * 0.3,) * 3, 1 - q, escuro)
        return s._texto([("Modo spike desligado", x0 + 46 * k, 0, x1 - 12 * k, h, 10.5, True, m(I.BRANCO, _p(t, 0.2, 0.45)), UMA | MEIO_V)])
    if t >= CHEIO:  # encolheu: só o triângulo respirando
        v = _p(t, CHEIO, CHEIO + 0.4); v = v * v * (3 - 2 * v); cx += (x0 + 28 * k - cx) * (1 - v); h += (36 * k - h) * (1 - v)
        a = 0.5 + 0.5 * math.sin(t * 5); return triangulo(s, cx, h / 2, 15 * k, RUBRO, (0.12 + 0.1 * a) * v + (1 - v), miolo=0.8 + 0.3 * a, trilho=escuro)
    xa, xb = x0 + 20 * k, x1 - 20 * k; v = _sai(_p(t, 1.15, 1.5)); G = (16 + 16 * (1 - v)) * k; px = cx + (xa + 8 * k - cx) * v; py = (33 - 15 * v) * k
    clarao = max(0.0, 1 - abs(t - 0.86) / 0.16)  # a última peça encaixa
    if clarao > 0: s._circ(px, py, G * (0.55 + 0.38 * _p(t, 0.8, 1.05)), m(RUBRO, clarao * 0.55))
    triangulo(s, px, py, G, RUBRO if t > 0.86 else I.BRANCO, _sai(_p(t, 0.85, 1.6)) if t > 0.8 else None, tuple(1 - _passa(_p(t, q, q + 0.34)) for q in (0.15, 0.32, 0.49)), _passa(_p(t, 0.72, 0.95)) if t > 0.72 else 0, escuro)
    it = []; o = _p(t, 1.35, 1.65)
    if o > 0: dx = (1 - _sai(o)) * 12 * k; it.append(("Modo spike", xa + 24 * k + dx, 4 * k, xb - 50 * k, 32 * k, 11.5, True, m(I.BRANCO, o), UMA | MEIO_V))
    if t > 1.6: it.append(("armado", xb - 70 * k, 4 * k, xb, 32 * k, 9, False, m(RUBRO, _p(t, 1.6, 1.9)), UMA | MEIO_V | DIR))
    if t > 1.5:  # a barra dos últimos 12 s, já com as zonas
        d = s.extra or {}; IN, ME = d.get("inteiro", 8.0), d.get("meia", 4.5)
        z = xa + (xb - xa) * _sai(_p(t, 1.5, 2.2)); y = 44 * k; pos = lambda v: xa + (xb - xa) * v / 12; s._ret(xa, y - 3 * k, xb, y + 3 * k, 3 * k, m(I.TRILHO, _p(t, 1.5, 1.8)))
        for a_, b_, c_ in ((0, ME, (110, 30, 26)), (ME, IN, (110, 80, 30)), (IN, IN + 1.5, (24, 95, 45))):
            if z > pos(a_): s._ret(pos(a_), y - 3 * k, min(z, pos(b_)), y + 3 * k, 3 * k if a_ == 0 else 0, c_)
        for v, nome in ((ME, "meia"), (IN, "inteiro")):
            if z > pos(v): s._ret(pos(v) - 0.8 * k, y - 6 * k, pos(v) + 0.8 * k, y + 6 * k, 0, I.BRANCO)
            if t > 2.1: it.append((nome, pos(v) - 24 * k, 50 * k, pos(v) + 24 * k, 62 * k, 7.5, False, m(I.CINZA, _p(t, 2.1, 2.4)), UMA | CENTRO))
    if it: s._texto(it)
