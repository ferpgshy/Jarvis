"""Cartões da ilha com a cara de cada app: Spotify ("som"), call e mensagem do Discord, WhatsApp e pesquisa.
A ilha nunca recebe clique: as palavras no rodapé são o que a pessoa fala, e acendem quando ele ouve.
Cada cartão tem uma parte parada (desenhada uma vez e guardada) e uma viva (barras, progresso, quem está falando): só a viva é
redesenhada a cada quadro, porque tudo aqui é por software."""
import math, time
import ilha as I

ESTADOS = ("som", "call", "msg", "busca")
LARG, PAD = 440, 18
UMA, MEIO_V, DIR, CENTRO, QUEBRA, RET = 0x20 | 0x8000, 0x04, 0x02, 0x01, 0x10, 0x8000 | 0x2000
BLURPLE, WPP, SPOT, ONLINE = (88, 101, 242), (37, 211, 102), (30, 215, 96), (35, 165, 90)
BOLAS = [(194, 65, 12), (15, 118, 110), (124, 58, 237), (29, 78, 216), (190, 24, 93), (77, 124, 15)]

def claro(): return I.FUNDO[0] > 127
def mistura(a, b, p): return tuple(a[i] * p + b[i] * (1 - p) for i in range(3))
def destaque(s):
    """A cor do app, escurecida no tema claro pra continuar legível."""
    d = s.extra or {}; c = {"som": SPOT, "call": (148, 156, 247)}.get(s.estado) or {"discord": (148, 156, 247), "whatsapp": WPP}.get(d.get("app"), I.CIANO)
    return {SPOT: (15, 122, 54), (148, 156, 247): (68, 80, 214), WPP: (11, 122, 59)}.get(c, c) if claro() else c
def fundo(s):
    """O cartão do Spotify (e a música fixa) pega a cor da capa; os outros ficam na cor do tema."""
    cor = (s.extra or {}).get("cor") if s.estado == "som" else s.capa_cor_viva if s.estado in ("musica", "musica_expandida") and s.musica else None
    return mistura(cor, (0, 0, 0), 0.32) if cor and not claro() else mistura(cor, I.FUNDO, 0.2) if cor else I.FUNDO

def cor_da_capa(img):
    """A cor que marca a capa: média puxada pros pontos mais coloridos (a média simples de quase toda capa é marrom ou cinza)."""
    import numpy as np
    p = img[::4, ::4, :3].reshape(-1, 3).astype(np.float32); mx, mn = p.max(1), p.min(1); peso = (mx - mn) ** 1.5 * mx + 0.002
    c = (p * peso[:, None]).sum(0) / peso.sum(); c = c / max(0.35, float(c.max())) * 0.86
    return tuple(int(min(255, v * 255)) for v in c)

def compacto(s): return bool((s.extra or {}).get("mini") or s.em_jogo())

# ---------- medidas ----------
def tamanho(s):
    """(largura, altura) do cartão, em px da tela."""
    k, e, d = s.k, s.estado, s.extra or {}; W = LARG * k
    if compacto(s) or _pilula(s): return _linha(s)[0], 38 * k
    if e == "som": return W, (174 if d.get("vol") is not None else 150) * k
    if e == "call": return W, (154 if d.get("vol") is not None else 128) * k
    if e == "msg": return W, (44 + _corpo_msg(s) / k + (42 if d.get("fase") == "pronta" else 14)) * k
    fs = d.get("fontes") or []
    if d.get("resposta") is None: return W, (44 + 25 * len(fs) + 6) * k
    return W, (44 * k + _altura(s, d["resposta"], 10.5, W - 2 * PAD * k, 5) + (70 if fs else 46) * k)

def _altura(s, txt, tam, larg, linhas):
    um = s._mede("Ag", tam, False)[1]; return min(s._mede(txt or " ", tam, False, larg)[1], um * linhas)
def _corpo_msg(s):
    k, d = s.k, s.extra; W = (LARG - 2 * PAD) * k; t = d.get("texto") or ""
    if d.get("app") == "whatsapp": return _altura(s, t, 10.5, W * 0.84 - 20 * k, 5) + 44 * k
    if d.get("fase") == "enviada": return _altura(s, t, 10.5, W - 68 * k, 5) + 42 * k
    return _altura(s, t, 10.5, W - 158 * k, 5) + 22 * k
def _pilula(s):
    f = (s.extra or {}).get("fase")
    return f in ("entrando", "saiu", "cancelada", "lida", "achando") or (f == "enviada" and (s.extra or {}).get("app") == "whatsapp")

def _linha(s):
    """Os cartões de uma linha só (no jogo e nos avisos curtos): (largura, pedaços [(texto, negrito, cor)], onda?, risquinhos?)."""
    k, e, d = s.k, s.estado, s.extra or {}; f = d.get("fase"); onda = riscos = False; B, C = I.BRANCO, _cinza(s)
    if e == "som":
        ps = [("Procurando no Spotify", False, B)] if f == "achando" else [(d.get("titulo") or "", True, B), (f"Volume {d['vol']}%" if d.get("vol") is not None else d.get("artista") or "", False, C)]; onda = True; riscos = bool(d.get("curtiu")) and f != "achando"
    elif e == "call":
        outros = ", ".join(p["nome"] for p in d.get("gente") or [] if not p.get("eu")); onda = f == "entrando"
        ps = [("Entrando na", False, B), (d.get("canal") or "call", True, B)] if f == "entrando" else [("Saí da", False, B), (d.get("canal") or "call", True, B)] if f == "saiu" else \
             [(d.get("canal") or "Call", True, B), ("{} em {}%".format(*d["vol"]) if d.get("vol") else outros or "só você", False, C), ("Você tá mudo", False, I.VERMELHO) if d.get("mudo") else ("Na call", False, _verde())]
    elif e == "msg":
        if f == "cancelada": ps = [("Beleza, não mandei", False, B)]
        elif f in ("enviada", "lida"): ps = [("Enviada pra", False, B), (d.get("quem") or "", True, B)]; riscos = True
        else: ps = [(d.get("quem") or "", True, B), (d.get("texto") or "", False, C)] + ([("Mando?", True, B)] if f == "pronta" else []); onda = True
    elif d.get("resposta"): ps = [(d["resposta"], False, B)]
    else: fs = d.get("fontes") or []; ps = [("Pesquisando", False, B), (f"{sum(1 for x in fs if x[1])} de {len(fs)} fontes" if fs else "", False, C)]; onda = True
    ps = [p for p in ps if p[0]]; teto = {0: 210, 1: 190}; larg = []
    for i, (t, n, _) in enumerate(ps): larg.append(min(s._mede(t, 10, n)[0] + 2, (380 if len(ps) == 1 else teto.get(i, 120)) * k))
    return (2 * PAD + 22 + 8) * k + sum(larg) + 8 * k * (len(ps) - 1) + (34 * k if onda else 0) + (26 * k if riscos else 0), ps, larg, onda, riscos

def _cinza(s): return ((195, 195, 201) if not claro() else (76, 76, 84)) if s.estado == "som" else I.CINZA
def _verde(): return (21, 128, 61) if claro() else ONLINE

# ---------- parte parada ----------
def parado(s, x0, x1, h):
    k, e, d = s.k, s.estado, s.extra or {}; P = PAD * k
    if compacto(s) or _pilula(s): return _desenha_linha(s, x0, h)
    if e == "som": return _som(s, x0, x1, h)
    cab = {"call": ("discord", d.get("canal") or "Call", d.get("servidor") or ""), "msg": (d.get("app"), d.get("quem") or "", d.get("onde") or "")}.get(e, ("busca", "", d.get("pergunta") or ""))
    _logo(s, cab[0], x0 + P, 12 * k, 22 * k); tx = x0 + P + 32 * k; it = []
    if cab[1]: w = min(s._mede(cab[1], 10.5, True)[0] + 2, 230 * k); it.append((cab[1], tx, 12 * k, tx + w, 34 * k, 10.5, True, I.BRANCO, UMA | MEIO_V)); tx += w + 8 * k
    it.append((cab[2], tx, 12 * k, x1 - P - (110 * k if e == "call" else 60 * k if e == "msg" else 0), 34 * k, 10, False, I.CINZA if d.get("resposta") is not None or e != "busca" else I.BRANCO, UMA | MEIO_V))
    if e == "call": it.append(("Você tá mudo" if d.get("mudo") else "Na call", x1 - P - 110 * k, 12 * k, x1 - P, 34 * k, 9, False, I.VERMELHO if d.get("mudo") else _verde(), UMA | MEIO_V | DIR))
    if e == "msg" and d.get("fase") == "enviada": it.append(("Enviada", x1 - P - 84 * k, 12 * k, x1 - P - 20 * k, 34 * k, 9, False, destaque(s), UMA | MEIO_V | DIR)); _riscos(s, x1 - P - 8 * k, 23 * k, destaque(s), 1)
    s._texto(it); {"call": _call, "msg": _msg, "busca": _busca}[e](s, x0, x1, h)

def _logo(s, app, x, y, lado):
    k = s.k
    if app == "busca": s._circ(x + lado / 2, y + lado / 2, lado / 2, I.TRILHO); s._anel(x + lado * 0.45, y + lado * 0.45, lado * 0.2, 1.7 * k, I.CIANO); s._linha(x + lado * 0.6, y + lado * 0.6, x + lado * 0.74, y + lado * 0.74, 1.8 * k, I.CIANO); return
    img = s.logos(app) if s.logos else None
    if img is not None: s._imagem(x, y, img, lado)
    else: s._ret(x, y, x + lado, y + lado, lado * 0.28, {"spotify": SPOT, "whatsapp": WPP}.get(app, BLURPLE))

def _sombra(s, x, y, lado, quanto):
    reg = s._reg(x, y, x + lado, y + lado)
    if reg: X, Y = s.camada[0][reg], s.camada[1][reg]; s._pinta(s._rret(X, Y, x, y, x + lado, y + lado, lado * 0.12) * quanto, fundo(s), reg)

def _riscos(s, cx, cy, cor, n=2):
    k = s.k
    for i in range(n): d = (i - (n - 1) / 2) * 4.5 * k; s._linha(cx - 5 * k + d, cy, cx - 1.8 * k + d, cy + 3.4 * k, 1.5 * k, cor); s._linha(cx - 1.8 * k + d, cy + 3.4 * k, cx + 4.6 * k + d, cy - 4 * k, 1.5 * k, cor)

def _coracao(s, cx, cy, lado, cor):
    r = lado * 0.27; s._circ(cx - r * 0.9, cy - r * 0.5, r, cor); s._circ(cx + r * 0.9, cy - r * 0.5, r, cor)
    for i in range(7): p = i / 6; s._linha(cx - r * 1.62 * (1 - p), cy + r * (0.1 + 1.55 * p), cx + r * 1.62 * (1 - p), cy + r * (0.1 + 1.55 * p), r * 0.62 * (1 - 0.45 * p), cor)

def _chips(s, x1, cy, palavras):
    """As palavras que a pessoa pode falar, da direita pra esquerda. A que ele ouviu acende na cor do app."""
    k, d = s.k, s.extra or {}; x = x1 - PAD * k; it = []
    for i, p in reversed(list(enumerate(palavras))):
        w = s._mede(p, 9, False)[0] + 16 * k; aceso = d.get("ouvi") == p; forte = i == 0 or s.estado == "som"
        s._ret(x - w, cy - 10 * k, x, cy + 10 * k, 10 * k, {"call": BLURPLE}.get(s.estado, BLURPLE if d.get("app") == "discord" else WPP if d.get("app") == "whatsapp" else SPOT if s.estado == "som" else I.CIANO) if aceso else mistura(I.BRANCO, fundo(s), 0.14))
        it.append((p, x - w, cy - 10 * k, x, cy + 10 * k, 9, False, ((255, 255, 255) if s.estado == "call" or d.get("app") == "discord" else (4, 33, 15)) if aceso else I.BRANCO if forte else _cinza(s), UMA | MEIO_V | CENTRO)); x -= w + 6 * k
    s._texto(it)

def _barra(s, x0, x1, cy, p, cor):
    k = s.k; s._ret(x0, cy - 2 * k, x1, cy + 2 * k, 2 * k, mistura(I.BRANCO, fundo(s), 0.22))
    if p > 0: s._ret(x0, cy - 2 * k, x0 + max(4 * k, (x1 - x0) * min(1, p)), cy + 2 * k, 2 * k, cor)

def _som(s, x0, x1, h):
    k, d = s.k, s.extra; P = PAD * k; L = 76 * k; tx = x0 + P + L + 14 * k; fim = x1 - P - (30 * k if d.get("curtiu") else 0)
    if d.get("capa") is None:
        s._capa(x0 + P, 14 * k, L, d.get("titulo")); s._texto([("♪", x0 + P, 14 * k, x0 + P + L, 14 * k + L, 26, True, (255, 255, 255), UMA | MEIO_V | CENTRO)])
    else: s._imagem(x0 + P, 14 * k, d["capa"], L)
    if not d.get("tocando", True): _sombra(s, x0 + P, 14 * k, L, 0.55)  # pausada: a capa apaga
    _logo(s, "spotify", tx, 19 * k, 15 * k)
    s._texto([("Pausada" if not d.get("tocando", True) else d.get("rotulo") or "Tocando agora", tx + 21 * k, 16 * k, fim, 37 * k, 9, False, _cinza(s), UMA | MEIO_V),
              (d.get("titulo") or "", tx, 38 * k, fim, 63 * k, 14, True, I.BRANCO, UMA | MEIO_V), (d.get("artista") or "", tx, 64 * k, fim, 84 * k, 10, False, _cinza(s), UMA | MEIO_V)])
    if d.get("curtiu"): _coracao(s, x1 - P - 10 * k, 28 * k, 22 * k, destaque(s))
    if d.get("vol") is not None:
        y = 127 * k; s._texto([("Volume", x0 + P, y - 9 * k, x0 + P + 52 * k, y + 9 * k, 9, False, _cinza(s), UMA | MEIO_V), (f"{d['vol']}%", x1 - P - 44 * k, y - 9 * k, x1 - P, y + 9 * k, 9, True, I.BRANCO, UMA | MEIO_V | DIR)])
        _barra(s, x0 + P + 54 * k, x1 - P - 50 * k, y, d["vol"] / 100, destaque(s))
    _chips(s, x1, h - 20 * k, ["próxima", "descurte" if d.get("curtiu") else "curte", "abaixa", "pausa" if d.get("tocando", True) else "continua"])

def _call(s, x0, x1, h):
    k, d = s.k, s.extra; P = PAD * k; it = []
    for i, p in enumerate((d.get("gente") or [])[:7]):
        cx = x0 + P + (21 + i * 56) * k; cy = 62 * k
        if p.get("foto") is not None: s._imagem(cx - 17 * k, cy - 17 * k, p["foto"], 34 * k)
        else: s._circ(cx, cy, 17 * k, BOLAS[sum(map(ord, p["nome"])) % len(BOLAS)]); it.append((p["nome"][:1].upper(), cx - 17 * k, cy - 17 * k, cx + 17 * k, cy + 17 * k, 12, True, (255, 255, 255), UMA | MEIO_V | CENTRO))
        if p.get("mudo"): s._circ(cx + 12 * k, cy + 12 * k, 7 * k, fundo(s)); s._icone("mic_off", cx + 12 * k, cy + 12 * k, 11 * k, I.VERMELHO)
        it.append(("Você" if p.get("eu") else p["nome"], cx - 27 * k, cy + 20 * k, cx + 27 * k, cy + 35 * k, 8, False, I.CINZA, UMA | MEIO_V | CENTRO))
    if len(d.get("gente") or []) > 7: it.append((f"+{len(d['gente']) - 7}", x1 - P - 30 * k, 52 * k, x1 - P, 72 * k, 10, True, I.CINZA, UMA | MEIO_V | DIR))
    if d.get("vol"):
        n, v = d["vol"]; y = 112 * k; w = min(s._mede(n, 9, False)[0] + 10 * k, 110 * k); it += [(n, x0 + P, y - 9 * k, x0 + P + w, y + 9 * k, 9, False, I.CINZA, UMA | MEIO_V), (f"{v}%", x1 - P - 44 * k, y - 9 * k, x1 - P, y + 9 * k, 9, True, I.BRANCO, UMA | MEIO_V | DIR)]
        _barra(s, x0 + P + w, x1 - P - 50 * k, y, v / 200 if v > 100 else v / 100, destaque(s))
    s._texto(it); _chips(s, x1, h - 18 * k, ["me desmuta" if d.get("mudo") else "me muta", "quem tá na call", "sai da call"])

def _msg(s, x0, x1, h):
    k, d = s.k, s.extra; P = PAD * k; f = d.get("fase"); y0 = 42 * k; y1 = y0 + _corpo_msg(s); a, b = x0 + P, x1 - P; t = d.get("texto") or ""; L = claro()
    if d.get("app") == "whatsapp":
        s._ret(a, y0, b, y1, 11 * k, (239, 234, 226) if L else (11, 20, 26)); larg = min((b - a) * 0.84, max(96 * k, s._mede(t, 10.5, False)[0] + 24 * k)); bx1, bx0 = b - 14 * k, b - 14 * k - larg; cor = (217, 253, 211) if L else (0, 92, 75)
        s._ret(bx0, y0 + 10 * k, bx1, y1 - 10 * k, 9 * k, cor); s._ret(bx1 - 12 * k, y0 + 10 * k, bx1, y0 + 20 * k, 1 * k, cor)
        for i in range(7): s._linha(bx1 - 1 * k, y0 + (10.8 + i) * k, bx1 + (7 - i) * k, y0 + (10.8 + i) * k, 1.3 * k, cor)
        s._texto([(t, bx0 + 10 * k, y0 + 15 * k, bx1 - 8 * k, y1 - 26 * k, 10.5, False, (17, 27, 33) if L else (233, 237, 239), QUEBRA | RET), (d.get("hora") or "", bx0, y1 - 27 * k, bx1 - 10 * k, y1 - 12 * k, 8, False, (84, 101, 111) if L else (169, 199, 192), UMA | MEIO_V | DIR)])
    elif f == "enviada":
        s._ret(a, y0, b, y1, 11 * k, (255, 255, 255) if L else (49, 51, 56)); nome = d.get("autor") or "Jarvis"; nw = s._mede(nome, 10, True)[0]; tx = a + 54 * k
        s._circ(a + 27 * k, y0 + 27 * k, 16 * k, (11, 11, 13)); s._anel(a + 27 * k, y0 + 27 * k, 8 * k, 2.8 * k, (34, 211, 238)); it = [(nome, tx, y0 + 10 * k, tx + nw + 4, y0 + 28 * k, 10, True, I.BRANCO, UMA | MEIO_V)]; ax = tx + nw + 8 * k
        if d.get("app_tag"): s._ret(ax, y0 + 12 * k, ax + 30 * k, y0 + 26 * k, 4 * k, BLURPLE); it.append(("APP", ax, y0 + 12 * k, ax + 30 * k, y0 + 26 * k, 7, True, (255, 255, 255), UMA | MEIO_V | CENTRO)); ax += 37 * k
        s._texto(it + [("agora", ax, y0 + 10 * k, ax + 60 * k, y0 + 28 * k, 8, False, I.CINZA, UMA | MEIO_V), (t, tx, y0 + 30 * k, b - 12 * k, y1 - 8 * k, 10.5, False, (49, 51, 56) if L else (219, 222, 225), QUEBRA | RET)])
    else:  # a barra de mensagem do Discord
        s._ret(a, y0, b, y1, 9 * k, (213, 214, 218) if L else (47, 47, 53)); s._ret(a + k, y0 + k, b - k, y1 - k, 8 * k, (255, 255, 255) if L else (23, 23, 26)); cy = y0 + 21 * k; c = (90, 92, 99) if L else (169, 171, 178); bg = (255, 255, 255) if L else (23, 23, 26)
        s._linha(a + 14 * k, cy, a + 24 * k, cy, 1.8 * k, c); s._linha(a + 19 * k, cy - 5 * k, a + 19 * k, cy + 5 * k, 1.8 * k, c); x = b - 19 * k
        for i, n in enumerate(("apps", "rosto", "figurinha", "gif", "presente")): _botao_dc(s, n, x - i * 21 * k, cy, c, bg)
        s._texto([(t or d.get("dica") or "", a + 36 * k, y0 + 11 * k, b - 118 * k, y1 - 8 * k, 10.5, False, (I.BRANCO if t else I.CINZA), QUEBRA | RET)])
    if f == "pronta":
        s._texto([("Mando?", x0 + P + 34 * k, h - 32 * k, x0 + P + 110 * k, h - 10 * k, 10.5, True, I.BRANCO, UMA | MEIO_V)]); _chips(s, x1, h - 21 * k, ["manda", "muda", "cancela"])

def _botao_dc(s, nome, cx, cy, c, bg):
    k = s.k; R = lambda a, b, e, f, r, cor=c: s._ret(cx + a * k, cy + b * k, cx + e * k, cy + f * k, r * k, cor)
    if nome == "rosto": s._circ(cx, cy, 6.6 * k, c); s._circ(cx - 2.3 * k, cy - 1.4 * k, 1 * k, bg); s._circ(cx + 2.3 * k, cy - 1.4 * k, 1 * k, bg); s._anel(cx, cy + 0.6 * k, 3 * k, 1.1 * k, bg, 0.35, math.pi - 0.35)
    elif nome == "gif": R(-7, -5, 7, 5, 2); s._texto([("GIF", cx - 8 * k, cy - 6 * k, cx + 8 * k, cy + 6 * k, 5.5, True, bg, UMA | MEIO_V | CENTRO)])
    elif nome == "figurinha": R(-6, -6, 6, 6, 2); R(1.4, 1.4, 6.2, 6.2, 0.6, bg); s._linha(cx + 1.6 * k, cy + 5.4 * k, cx + 5.4 * k, cy + 1.6 * k, 1.2 * k, c)
    elif nome == "presente": R(-6.5, -3.4, 6.5, -0.4, 0.8); R(-5.4, 0.6, -0.6, 6, 0.8); R(0.6, 0.6, 5.4, 6, 0.8); s._anel(cx - 2.4 * k, cy - 5 * k, 1.7 * k, 1.2 * k, c); s._anel(cx + 2.4 * k, cy - 5 * k, 1.7 * k, 1.2 * k, c)
    else: s._circ(cx - 3.3 * k, cy - 3.3 * k, 2.7 * k, c); R(0.8, -6, 6, -0.8, 1.2); R(-6, 0.8, -0.8, 6, 1.2); s._linha(cx + 3.4 * k, cy + 1 * k, cx + 3.4 * k, cy + 6 * k, 1.5 * k, c); s._linha(cx + 0.9 * k, cy + 3.5 * k, cx + 5.9 * k, cy + 3.5 * k, 1.5 * k, c)

def _busca(s, x0, x1, h):
    k, d = s.k, s.extra; P = PAD * k; fs = d.get("fontes") or []; it = []
    if d.get("resposta") is None:
        for i, (dom, lida) in enumerate(fs):
            y = (53 + 25 * i) * k; s._ret(x0 + P, y - 9 * k, x0 + P + 18 * k, y + 9 * k, 5 * k, I.TRILHO)
            it += [(dom[:1].upper(), x0 + P, y - 9 * k, x0 + P + 18 * k, y + 9 * k, 8, True, I.BRANCO, UMA | MEIO_V | CENTRO), (dom, x0 + P + 28 * k, y - 10 * k, x1 - P - 60 * k, y + 10 * k, 9.5, False, I.BRANCO if lida else I.CINZA, UMA | MEIO_V),
                   ("lida" if lida else "abrindo", x1 - P - 60 * k, y - 10 * k, x1 - P, y + 10 * k, 9, False, I.CIANO if lida else I.CINZA, UMA | MEIO_V | DIR)]
        return s._texto(it)
    ah = _altura(s, d["resposta"], 10.5, (LARG - 2 * PAD) * k, 5); it.append((d["resposta"], x0 + P, 42 * k, x1 - P + 2, 42 * k + ah + 2, 10.5, False, I.BRANCO, QUEBRA | RET)); x = x0 + P; y = 42 * k + ah + 17 * k
    for dom, _ in fs:
        w = s._mede(dom, 8, False)[0] + 14 * k
        if x + w > x1 - P: break
        s._ret(x, y - 9 * k, x + w, y + 9 * k, 5 * k, I.TRILHO); s._ret(x + k, y - 8 * k, x + w - k, y + 8 * k, 4 * k, I.FUNDO); it.append((dom, x, y - 9 * k, x + w, y + 9 * k, 8, False, I.CINZA, UMA | MEIO_V | CENTRO)); x += w + 6 * k
    s._texto(it); _chips(s, x1, h - 18 * k, ["abre aí", "valeu"])

def _desenha_linha(s, x0, h):
    k, d = s.k, s.extra or {}; w, ps, larg, onda, riscos = _linha(s); x = x0 + PAD * k; meio = h / 2; it = []
    if s.estado == "som" and d.get("capa") is not None: s._imagem(x, meio - 12 * k, d["capa"], 24 * k)
    else: _logo(s, {"som": "spotify", "call": "discord", "msg": d.get("app")}.get(s.estado, "busca"), x, meio - 11 * k, 22 * k)
    x += 32 * k
    for (t, n, cor), l in zip(ps, larg): it.append((t, x, 0, x + l, h, 10, n, cor, UMA | MEIO_V)); x += l + 8 * k
    s._texto(it)
    if riscos and s.estado == "som": _coracao(s, x + 8 * k, meio + k, 17 * k, destaque(s))
    elif riscos: _riscos(s, x + 8 * k, meio, (83, 189, 235) if d.get("fase") == "lida" else destaque(s), 2 if d.get("app") == "whatsapp" else 1)

# ---------- parte viva ----------
def vivo(s, x0, x1, h):
    """O que mexe a cada quadro: barras no som, progresso, anel de quem fala, cursor e onda da voz."""
    k, e, d = s.k, s.estado, s.extra or {}; P = PAD * k; cor = destaque(s); t = time.time()
    if compacto(s) or _pilula(s):
        if _linha(s)[3]: barras(s, x1 - P - 24 * k, h / 2, cor, e == "som" and d.get("fase") != "achando", 18, e == "som" and not d.get("tocando", True))
        return _fio(s, x0, x1, h, cor)
    if e == "som":
        fim = d.get("fim") or 0; pos = min(fim, (d.get("pos") or 0) + (t - d.get("quando", t) if d.get("tocando", True) else 0)); y = 104 * k; mm = lambda v: f"{int(v) // 60}:{int(v) % 60:02d}"
        if fim:
            _barra(s, x0 + P + 38 * k, x1 - P - 38 * k, y, pos / fim, cor)
            s._texto([(mm(pos), x0 + P, y - 8 * k, x0 + P + 34 * k, y + 8 * k, 8, False, _cinza(s), UMA | MEIO_V), (mm(fim), x1 - P - 34 * k, y - 8 * k, x1 - P, y + 8 * k, 8, False, _cinza(s), UMA | MEIO_V | DIR)])
        return barras(s, x0 + P, h - 20 * k, cor, True, 18, not d.get("tocando", True))
    if e == "call":
        for i, p in enumerate((d.get("gente") or [])[:7]):
            if p.get("id") in (d.get("falando") or ()): s._anel(x0 + P + (21 + i * 56) * k, 62 * k, 19.5 * k, 2.4 * k, ONLINE)
        barras(s, x0 + P, h - 18 * k, cor, False, 16)
    elif e == "msg":
        f = d.get("fase")
        if f in ("escrevendo", "pronta"):
            barras(s, *((x0 + P, h - 21 * k) if f == "pronta" else (x1 - P - 24 * k, 23 * k)), cor, False, 18)
            if not d.get("texto") and d.get("app") == "discord" and int(t * 2) % 2: s._ret(x0 + P + 34 * k, 55 * k, x0 + P + 35.5 * k, 71 * k, 0.7 * k, cor)
    elif d.get("resposta") is not None: barras(s, x0 + P, h - 18 * k, cor, False, 16)
    _fio(s, x0, x1, h, cor)

def _fio(s, x0, x1, h, cor):
    """O fio na base segue a voz."""
    v = min(1.0, s.nivel_mic * 14) if s.estado != "som" else 0; s.fio = getattr(s, "fio", 0.0) + (v - getattr(s, "fio", 0.0)) * 0.3; m = (x0 + x1) / 2; w = (x1 - x0 - 40 * s.k) * 0.5 * s.fio
    if w > 2 * s.k: s._ret(m - w, h - 2.4 * s.k, m + w, h - 0.4 * s.k, s.k, cor)

def barras(s, x, meio, cor, som, alt, quieto=False):
    """Cinco barrinhas. som=True: o volume de verdade da música (cada barra responde num tempo). Senão, a voz."""
    k, t = s.k, time.time(); h = s.historico if som else None; v = min(1.0, s.nivel_mic * 14)
    for i in range(5):
        alvo = (h[-1 - (2, 1, 0, 1, 2)[i] * 2] * (0.75, 0.95, 1.0, 0.85, 0.7)[i] if h and len(h) > 5 else 0.0) if som else v * (0.55 + 0.45 * math.sin(t * 9 + i * 1.3))
        if quieto: alvo = 0.0
        s.barras[i] += (max(0.0, alvo) - s.barras[i]) * (0.6 if alvo > s.barras[i] else 0.22); b = (3 + (alt - 3) * min(1.0, s.barras[i])) * k
        s._ret(x + i * 5 * k, meio - b / 2, x + i * 5 * k + 3 * k, meio + b / 2, 1.5 * k, cor)
