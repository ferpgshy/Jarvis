"""Modo spike (Valorant): quando a spike é plantada, mostra os 45 s na ilha e avisa por voz quando o tempo aperta.
Como sabe: lê 10 vezes por segundo SÓ um recorte pequeno do topo da tela (onde o relógio da rodada vira o ícone vermelho da spike).
Não toca no jogo, não lê memória e só roda com o Valorant na frente e o modo ligado ("Jarvis, modo spike").
Atenção: a Riot não permite timer de spike em partida. Vem desligado; quem liga assume o risco."""
import ctypes, pathlib, re, struct, threading, time, zlib
from ctypes import wintypes
import numpy as np

u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
g32.CreateCompatibleBitmap.restype = wintypes.HBITMAP; g32.CreateCompatibleDC.restype = wintypes.HDC; u32.GetDC.restype = wintypes.HDC
g32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]; g32.DeleteObject.argtypes = [wintypes.HGDIOBJ]; g32.DeleteDC.argtypes = [wintypes.HDC]
g32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
u32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]; g32.CreateCompatibleDC.argtypes = [wintypes.HDC]; g32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
g32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]

EXPLODE = 45.0
ROI = (0.475, 0.012, 0.525, 0.085)  # onde fica o relógio da rodada / ícone da spike, em fração da tela (medido no print 2000x1125)
LIMIAR = 0.06  # fração de vermelho-escuro no recorte: com a spike plantada deu 0,20; fora dela, 0
FALAS = {"agora": "Defusa agora!", "meio": "Só se fez meia!", "nao": "Foge!"}
SUMIU = 1.2  # o ícone sumir por menos que isso (algo passou na frente) não reinicia a contagem
AVISO = 1.5  # "defusa agora" sai 1,5 s antes do último momento de começar o defuse inteiro
ORDEM = ["ok", "agora", "meio", "nao", "boom"]
CFG = {"spike_defuse": 7.0, "spike_folga": 1.0}
_E = {"inicio": None, "visto": 0.0, "seguidos": 0, "primeiro": 0.0, "fase": None, "espera_sumir": False}
_T = threading.Lock(); FALAR = [None]; LIGADO = [False]; _LACO = [None]; EM_JOGO = [lambda: False]

# ---------- captura e detecção ----------
def captura(roi=ROI):
    """Só o recorte (BitBlt da tela). Devolve RGB uint8 ou None."""
    W, H = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    x0, y0, x1, y1 = int(W * roi[0]), int(H * roi[1]), int(W * roi[2]), int(H * roi[3]); w, h = x1 - x0, y1 - y0
    tela = u32.GetDC(None); dc = g32.CreateCompatibleDC(tela); bmp = g32.CreateCompatibleBitmap(tela, w, h); velho = g32.SelectObject(dc, bmp)
    try:
        if not g32.BitBlt(dc, 0, 0, w, h, tela, x0, y0, 0x00CC0020): return None  # SRCCOPY
        class BIH(ctypes.Structure): _fields_ = [("s", wintypes.DWORD), ("w", wintypes.LONG), ("h", wintypes.LONG), ("p", wintypes.WORD), ("b", wintypes.WORD), ("c", wintypes.DWORD), ("si", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("u", wintypes.DWORD), ("i", wintypes.DWORD)]
        bi = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = (ctypes.c_ubyte * (w * h * 4))()
        g32.GetDIBits(dc, bmp, 0, h, buf, ctypes.byref(bi), 0)
        return np.frombuffer(buf, np.uint8).reshape(h, w, 4)[..., 2::-1].copy()  # BGRA -> RGB
    finally:
        g32.SelectObject(dc, velho); g32.DeleteObject(bmp); g32.DeleteDC(dc); u32.ReleaseDC(None, tela)

def _mascara(img):
    R, G, B = (img[..., i].astype(np.int16) for i in range(3))
    return (R >= 85) & (G <= 40) & (B <= 45) & (R >= 3 * np.maximum(G, B) + 30)

def vermelho(img):
    """Fração do recorte em vermelho-escuro (o ícone da spike: ~#780000 com contorno branco)."""
    return float(_mascara(img).mean())

# Formato do ícone (triângulo vermelho com anel branco no meio), tirado do print com a spike plantada.
# Não basta ter vermelho: o vermelho precisa ter esse formato, senão menu, placar ou tela de morte disparavam o timer.
_TH, _TW, _C = 82, 100, 6  # tamanho do recorte de referência (print 2000x1125) e da célula da grade
_MOLDE = np.array([int(c) for c in "0000000000000000000122220222210000196998289968000046083010460820000785143416860000049230003492000000833001346000000023034302100000000661016500000000029989910000000000582850000000000018881000000000000362000000"], np.float32).reshape(13, 16) / 9
_MOLDE -= _MOLDE.mean(); _NM = float(np.sqrt((_MOLDE * _MOLDE).sum()))
_YY, _XX = np.mgrid[:_TH, :_TW]; _D2 = (_YY - 36) ** 2 + (_XX - 50) ** 2; _ANEL = (_D2 < 22 ** 2) & (_D2 > 13 ** 2)
_DESLOCA = [(dy, dx) for dy in range(-8, 9, 2) for dx in range(-8, 9, 2)]  # o HUD pode estar uns pixels pra lá ou pra cá
FORMATO_MIN, ANEL_MIN = 0.75, 0.25  # spike de verdade: 0,96 a 1,0 e anel 0,51; círculo/triângulo cheio/faixa vermelha: até 0,54 e anel 0

def _normaliza(img):
    """Qualquer resolução vira o tamanho do recorte de referência (o recorte é em fração da tela)."""
    h, w = img.shape[:2]
    if (h, w) == (_TH, _TW): return img
    return img[(np.arange(_TH) * h // _TH)[:, None], (np.arange(_TW) * w // _TW)[None, :]]

def formato(img):
    """Quanto o vermelho do recorte parece o ícone da spike (0 a 1) e onde está o anel branco."""
    m = _mascara(img); melhor, onde = -1.0, (0, 0)
    for dy, dx in _DESLOCA:
        g = np.roll(np.roll(m, dy, 0), dx, 1)[:78, :96].reshape(13, _C, 16, _C).mean(axis=(1, 3)); g = g - g.mean()
        d = float(np.sqrt((g * g).sum())) * _NM
        c = float((g * _MOLDE).sum() / d) if d else 0.0
        if c > melhor: melhor, onde = c, (dy, dx)
    anel = np.roll(np.roll(_ANEL, -onde[0], 0), -onde[1], 1)
    return melhor, float((img.min(axis=2) >= 160)[anel].mean())

def tem_spike(img):
    if img is None: return False
    img = _normaliza(img)
    if vermelho(img) < LIMIAR: return False  # sem vermelho nenhum: nem compara (quase todo quadro para aqui)
    f, anel = formato(img)
    return f >= FORMATO_MIN and anel >= ANEL_MIN

# ---------- tempo e fases ----------
def fase(resta):
    d, f = CFG.get("spike_defuse", 7.0), CFG.get("spike_folga", 1.0)
    if resta <= 0: return "boom"
    if resta > d + f + AVISO: return "ok"
    if resta > d + f: return "agora"
    if resta > d / 2 + f: return "meio"
    return "nao"

def passo(t, visto):
    """Máquina de estados, chamada 10x/s. A spike conta a partir do 1º quadro com o ícone (confirmado no 2º)."""
    e = _E; fala = None
    with _T:
        if e["espera_sumir"]:  # já explodiu: espera o ícone sumir antes de aceitar outra
            if not visto: e["espera_sumir"] = False
            return None
        if visto:
            if e["inicio"] is None:
                e["seguidos"] += 1
                if e["seguidos"] == 1: e["primeiro"] = t
                if e["seguidos"] >= 2: e["inicio"] = e["primeiro"] - 0.05; e["fase"] = "ok"; print("[spike] plantada: contando 45 s")
            e["visto"] = t
        else:
            e["seguidos"] = 0
            if e["inicio"] is not None and t - e["visto"] > SUMIU and t - e["inicio"] < EXPLODE - 0.5:
                print(f"[spike] sumiu da tela com {EXPLODE - (t - e['inicio']):.1f} s: desarmaram ou a rodada acabou"); _zera(); return None
        if e["inicio"] is None: return None
        resta = EXPLODE - (t - e["inicio"]); f = fase(resta)
        if f != e["fase"]:
            if f in FALAS and ORDEM.index(f) > ORDEM.index(e["fase"] or "ok"): fala = FALAS[f]  # só avisa indo pra frente (nunca repete)
            e["fase"] = f
        if resta < -1.5: _zera(); e["espera_sumir"] = True
    if fala and FALAR[0]: threading.Thread(target=FALAR[0], args=(fala,), daemon=True).start()
    return fala

def _zera(): _E.update(inicio=None, visto=0.0, seguidos=0, fase=None)

def estado(t=None):
    """Pra ilha: None, ou o tempo e a fase da spike."""
    with _T:
        if _E["inicio"] is None or not LIGADO[0]: return None
        resta = EXPLODE - ((t or time.time()) - _E["inicio"])
    f = fase(resta); r = max(0.0, int(resta * 10) / 10)  # arredonda pra baixo: nunca mostra mais tempo do que tem
    d, fo = CFG.get("spike_defuse", 7.0), CFG.get("spike_folga", 1.0); inteiro, meia = d + fo, d / 2 + fo
    rot = {"ok": f"inteiro até {_num(resta - inteiro)} s", "agora": "DEFUSA AGORA", "meio": f"só com meia · {_num(resta - meia)} s", "nao": "FOGE", "boom": "explodiu"}[f]
    return {"texto": _num(resta), "rotulo": rot, "spike": True, "fase": f, "prog": r / EXPLODE, "fim": f == "boom",
            "resta": r, "inteiro": inteiro, "meia": meia}

def _num(x): return f"{max(0.0, int(x * 10) / 10):.1f}".replace(".", ",")  # 38,2 (pra baixo)

# ---------- laço ----------
def _valorant_na_frente():
    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid))
    try:
        import psutil; return psutil.Process(pid.value).name().lower().startswith("valorant")
    except Exception: return False

VAVA = [False]  # o Valorant está na frente (o laço atualiza)
def desvio():
    """Px pra ilha descer: logo abaixo do recorte do relógio/ícone, só com o modo ligado e o Valorant na frente (senão ela tapa o ícone que ele lê)."""
    return int(u32.GetSystemMetrics(1) * (ROI[3] + 0.012)) if LIGADO[0] and VAVA[0] else 0

def _laco():
    pretas = 0
    while True:
        VAVA[0] = LIGADO[0] and _valorant_na_frente()
        if not VAVA[0]:
            if _E["inicio"] is not None and not LIGADO[0]: _zera()
            time.sleep(1); continue
        t0 = time.time(); img = captura()
        if img is not None and img.max() < 8:
            pretas += 1
            if pretas == 50: print("[spike] a captura da tela está vindo preta com o Valorant na frente (modo tela cheia exclusiva?). Tenta o modo janela sem bordas.")
        else: pretas = 0
        antes = _E["inicio"]; passo(t0, tem_spike(img))
        if antes is None and _E["inicio"] is not None and img is not None: _guarda(img)
        time.sleep(max(0.0, 0.1 - (time.time() - t0)))

PASTA = [None]  # dados/spike: o recorte de cada vez que achou a spike (as 10 últimas), pra conferir disparo errado
def _guarda(img):
    if not PASTA[0]: return
    try:
        PASTA[0].mkdir(parents=True, exist_ok=True); h, w = img.shape[:2]
        raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))
        bloco = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        (PASTA[0] / time.strftime("plantada_%Y%m%d_%H%M%S.png")).write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(raw, 6)) + bloco(b"IEND", b""))
        for velho in sorted(PASTA[0].glob("plantada_*.png"))[:-10]: velho.unlink()
    except OSError: pass

def iniciar(cfg, falar, ligado, pasta=None):
    if pasta: PASTA[0] = pathlib.Path(pasta)
    CFG.update({k: cfg[k] for k in ("spike_defuse", "spike_folga") if k in cfg}); FALAR[0] = falar; LIGADO[0] = bool(ligado)
    if not _LACO[0]: _LACO[0] = threading.Thread(target=_laco, daemon=True, name="spike"); _LACO[0].start()

SALVAR = [None]  # salva "modo_spike" na config (jarvis preenche)
def comando(ligar=True):
    LIGADO[0] = bool(ligar)
    if SALVAR[0]: SALVAR[0](ligar)
    if not ligar: _zera(); return "Modo spike desligado."
    if FALAR[0]: threading.Thread(target=lambda: [FALAR[0](f, True) for f in FALAS.values()], daemon=True).start()  # deixa as falas prontas no cache
    return "Modo spike ligado. Quando plantarem, o tempo aparece na ilha."

def regra(t):
    if not re.search(r"\b(?:modo|mode|modi|moto|timer|tempo|contagem|cronometro) (?:d[ao] )?(?:spike|spaik|valorant\w*|bomba)\b", t): return None  # "moto spike", "mode spike": é como o reconhecimento às vezes ouve
    if re.search(r"\b(?:deslig\w*|desativ\w*|desabilit\w*|tir\w*|sai\w*|par[aeo]r?|encerr\w*|fech\w*|cancel\w*|sem|chega|off|acab\w*|termin\w*)\b", t): return ("spike", {"ligar": False})
    return ("spike", {"ligar": True})
