"""Modo spike (Valorant): quando a spike é plantada, mostra os 45 s na ilha e avisa por voz quando o tempo aperta.
Como sabe: lê 20 vezes por segundo SÓ um recorte pequeno do topo da tela (onde o relógio da rodada vira o ícone vermelho da spike).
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

EXPLODE = 45.0  # se ajusta sozinho: cada spike que explode mede o tempo real do plant detectado até a explosão (ver _calibra)
ROI = (0.475, 0.012, 0.525, 0.085)  # onde fica o relógio da rodada / ícone da spike, em fração da tela (medido no print 2000x1125)
LIMIAR = 0.06  # fração de vermelho-escuro no recorte: com a spike plantada deu 0,20; fora dela, 0
FALAS = {"agora": "Defusa agora!", "meio": "Só se fez meia!", "nao": "Foge!"}
SUMIU = 2.5  # o ícone sumir por menos que isso (pulsou, algo passou na frente) não esconde a contagem
INTERVALO = 0.05  # 20 leituras por segundo pela tela: o plant é visto no máximo 0,05 s depois (e a média dos dois lados zera o erro)
FIM_RELOGIO = 0.7  # o relógio tem que ficar isso no lugar do ícone pra contar como fim de round (o ícone pisca 0,2 s no meio; medido)
RETOMA = 6.0  # achou de novo até 6 s depois de perder: é a mesma spike, continua de onde estava (plant novo não acontece tão rápido)
AVISO = 1.5  # "defusa agora" sai 1,5 s antes do último momento de começar o defuse inteiro
ORDEM = ["ok", "agora", "meio", "nao", "boom"]
CFG = {"spike_defuse": 7.0, "spike_folga": 1.0}
_E = {"inicio": None, "visto": 0.0, "seguidos": 0, "primeiro": 0.0, "fase": None, "espera_sumir": False, "perdida": None}  # perdida: (início, fase, quando perdeu)
_T = threading.Lock(); FALAR = [None]; LIGADO = [False]; _LACO = [None]; EM_JOGO = [lambda: False]

# ---------- onde fica o ícone (qualquer resolução) ----------
# O HUD do Valorant acompanha a ALTURA da imagem e fica centralizado: em 16:9, 16:10, 4:3 (esticado ou não), 5:4, 21:9 e 32:9
# o ícone tem a mesma altura relativa e fica no meio. Por isso o recorte é medido pela altura, a partir do centro da janela do jogo
# (funciona em janela, sem bordas, tela cheia e em qualquer monitor). Com faixas pretas em cima e embaixo, mede dentro delas.
LARG = (ROI[2] - ROI[0]) * 16 / 9  # largura do recorte em "alturas" (0,0889)
u32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u32.GetForegroundWindow.restype = wintypes.HWND; u32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]; u32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

def recorte(W, H, barra=0):
    """(x0, y0, x1, y1) do recorte numa imagem W x H com `barra` px de faixa preta em cima e embaixo."""
    ch = H - 2 * barra; m = LARG * ch / 2; cx = W / 2
    return int(round(cx - m)), int(round(barra + ROI[1] * ch)), int(round(cx + m)), int(round(barra + ROI[3] * ch))

def barra_esperada(W, H):
    """Altura da faixa preta se o jogo deixar a imagem em 16:9 dentro de uma tela mais alta (16:10, 4:3 com faixas)."""
    return max(0, int((H - W * 9 / 16) / 2)) if W / H < 16 / 9 - 0.01 else 0

class _BIH(ctypes.Structure): _fields_ = [("s", wintypes.DWORD), ("w", wintypes.LONG), ("h", wintypes.LONG), ("p", wintypes.WORD), ("b", wintypes.WORD), ("c", wintypes.DWORD), ("si", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("u", wintypes.DWORD), ("i", wintypes.DWORD)]
def _blit(x, y, w, h):
    """Pedaço da tela (coordenadas da área de trabalho virtual: qualquer monitor). RGB uint8 ou None."""
    if w <= 0 or h <= 0: return None
    tela = u32.GetDC(None); dc = g32.CreateCompatibleDC(tela); bmp = g32.CreateCompatibleBitmap(tela, w, h); velho = g32.SelectObject(dc, bmp)
    try:
        if not g32.BitBlt(dc, 0, 0, w, h, tela, x, y, 0x00CC0020): return None  # SRCCOPY
        bi = _BIH(ctypes.sizeof(_BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = (ctypes.c_ubyte * (w * h * 4))()
        g32.GetDIBits(dc, bmp, 0, h, buf, ctypes.byref(bi), 0)
        return np.frombuffer(buf, np.uint8).reshape(h, w, 4)[..., 2::-1].copy()  # BGRA -> RGB
    finally:
        g32.SelectObject(dc, velho); g32.DeleteObject(bmp); g32.DeleteDC(dc); u32.ReleaseDC(None, tela)

_FAIXA = {"chave": None, "quando": 0.0, "barra": 0}
def _janela():
    """(hwnd, x, y, W, H, barra) da janela da frente: área do cliente em coordenadas da tela, e a faixa preta (se tiver)."""
    hwnd = u32.GetForegroundWindow(); r = wintypes.RECT()
    if not hwnd or not u32.GetClientRect(hwnd, ctypes.byref(r)) or r.right < 64 or r.bottom < 64: return None
    W, H = r.right, r.bottom; pt = wintypes.POINT(0, 0); u32.ClientToScreen(hwnd, ctypes.byref(pt))
    b = barra_esperada(W, H); chave = (hwnd, W, H)
    if b < 4: barra = 0
    elif _FAIXA["chave"] == chave and time.time() - _FAIXA["quando"] < 3: barra = _FAIXA["barra"]
    else:  # confere a faixa num canto de cima (o meio pode estar com a ilha): preto puro = tem faixa
        tira = _blit(pt.x + int(W * 0.02), pt.y + b // 3, max(8, int(W * 0.10)), max(1, b // 3))
        barra = b if tira is not None and tira.max() <= 3 else 0
        _FAIXA.update(chave=chave, quando=time.time(), barra=barra)
    return hwnd, pt.x, pt.y, W, H, barra

def captura(roi=None):
    """Só o recorte do ícone (BitBlt da tela). Sem roi: medido na janela da frente (qualquer resolução/monitor).
    roi = frações da tela principal (só pra testes e ferramentas). Devolve RGB uint8 ou None."""
    if roi is not None:
        W, H = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
        x0, y0, x1, y1 = int(W * roi[0]), int(H * roi[1]), int(W * roi[2]), int(H * roi[3]); return _blit(x0, y0, x1 - x0, y1 - y0)
    j = _janela()
    if not j: return None
    _, x, y, W, H, barra = j; x0, y0, x1, y1 = recorte(W, H, barra)
    return _blit(x + x0, y + y0, x1 - x0, y1 - y0)

_JAN = {"tam": None, "dc": None, "bmp": None}
def captura_janela():
    """O recorte tirado da janela do jogo (PrintWindow), sem nada que esteja por cima dela, como a ilha.
    Mais caro que a captura da tela (uns 22 ms de processador): só usado enquanto a ilha está aberta tapando o ícone."""
    j = _janela()
    if not j: return None
    hwnd, _, _, W, H, barra = j; tela = u32.GetDC(None)
    try:
        if _JAN["tam"] != (W, H):
            if _JAN["bmp"]: g32.DeleteObject(_JAN["bmp"]); g32.DeleteDC(_JAN["dc"])
            _JAN["dc"] = g32.CreateCompatibleDC(tela); _JAN["bmp"] = g32.CreateCompatibleBitmap(tela, W, H); g32.SelectObject(_JAN["dc"], _JAN["bmp"]); _JAN["tam"] = (W, H)
        if not u32.PrintWindow(hwnd, _JAN["dc"], 3): return None  # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        x0, y0, x1, y1 = recorte(W, H, barra)
        bi = _BIH(ctypes.sizeof(_BIH), W, H, 1, 32, 0, 0, 0, 0, 0, 0); n = y1 - y0; buf = (ctypes.c_ubyte * (W * n * 4))()  # de baixo pra cima: só as linhas do recorte
        g32.GetDIBits(_JAN["dc"], _JAN["bmp"], H - y1, n, buf, ctypes.byref(bi), 0)
        return np.frombuffer(buf, np.uint8).reshape(n, W, 4)[::-1, x0:x1, 2::-1].copy()
    finally: u32.ReleaseDC(None, tela)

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

ONDE = [None]  # onde o ícone estava na última vez (com a spike rodando, só procura perto dali: 9 posições em vez de 81)
def formato(img, perto=None):
    """Quanto o vermelho do recorte parece o ícone da spike (0 a 1) e onde está o anel branco."""
    m = _mascara(img); melhor, onde = -1.0, (0, 0)
    for dy, dx in (_DESLOCA if perto is None else [(a, b) for a, b in _DESLOCA if abs(a - perto[0]) <= 2 and abs(b - perto[1]) <= 2]):
        g = np.roll(np.roll(m, dy, 0), dx, 1)[:78, :96].reshape(13, _C, 16, _C).mean(axis=(1, 3)); g = g - g.mean()
        d = float(np.sqrt((g * g).sum())) * _NM
        c = float((g * _MOLDE).sum() / d) if d else 0.0
        if c > melhor: melhor, onde = c, (dy, dx)
    ONDE[0] = onde
    anel = np.roll(np.roll(_ANEL, -onde[0], 0), -onde[1], 1)
    return melhor, float((img.min(axis=2) >= 160)[anel].mean())

def relogio_voltou(img):
    """O relógio da rodada voltou no lugar do ícone: nenhum vermelho e os números brancos ("0:04").
    Com a spike, o vermelho nunca fica abaixo de 0,07 (nem pulsando); com o relógio, é 0 e os números ocupam uns 7%."""
    if img is None: return False
    n = _normaliza(img); mn = n.min(axis=2); branco = float(((mn >= 200) & (n.max(axis=2).astype(np.int16) - mn <= 30)).mean())
    return vermelho(n) < 0.02 and branco >= 0.02

SEGUINDO_MIN = 0.6  # com a contagem rodando, basta o vermelho ter mais ou menos o formato (o ícone pulsa e o anel branco some em alguns quadros)
def tem_spike(img, seguindo=False):
    if img is None: return False
    img = _normaliza(img)
    if vermelho(img) < LIMIAR / 2: return False  # sem vermelho nenhum: nem compara (quase todo quadro para aqui)
    f, anel = formato(img, ONDE[0] if seguindo else None)
    if seguindo: return f >= SEGUINDO_MIN
    return vermelho(img) >= LIMIAR and f >= FORMATO_MIN  # o "anel branco" é transparente (só parecia branco com céu atrás): não dá pra exigir

# ---------- tempo e fases ----------
def fase(resta):
    d, f = CFG.get("spike_defuse", 7.0), CFG.get("spike_folga", 1.0)
    if resta <= 0: return "boom"
    if resta > d + f + AVISO: return "ok"
    if resta > d + f: return "agora"
    if resta > d / 2 + f: return "meio"
    return "nao"

def passo(t, visto, intervalo=0.1, acabou=False):
    """Máquina de estados, chamada 10x/s. A spike conta a partir do 1º quadro com o ícone (confirmado no 2º)."""
    e = _E; fala = None
    with _T:
        if e["espera_sumir"]:  # já explodiu: espera o ícone sumir DE VEZ (0,7 s fora) antes de aceitar outra; ele pisca e em alguns modos fica na tela depois de explodir
            if visto: e["fora_desde"] = None
            elif e.get("fora_desde") is None: e["fora_desde"] = t
            elif t - e["fora_desde"] >= FIM_RELOGIO - 1e-6: e["espera_sumir"] = False; e["fora_desde"] = None
            return None
        if visto:
            e["relogio"] = None
            if e["inicio"] is None:
                e["seguidos"] += 1
                if e["seguidos"] == 1: e["primeiro"] = t
                if e["seguidos"] >= 2:
                    p_ = e["perdida"]; e["perdida"] = None
                    if p_ and t - p_[2] < RETOMA and t - p_[0] < EXPLODE + 1:  # é a mesma spike: continua (não recomeça do 45)
                        e["inicio"], e["fase"] = p_[0], p_[1]; print(f"[spike] voltou a ver: continuando com {EXPLODE - (t - p_[0]):.1f} s")
                    else: e["inicio"] = e["primeiro"] - intervalo / 2; e["fase"] = "ok"; print(f"[spike] plantada: contando {EXPLODE:.1f} s")  # plantou, em média, meio intervalo antes do 1º quadro
                    e["intervalo"] = intervalo
            e["visto"] = t
        else:
            e["seguidos"] = 0
            if not acabou: e["relogio"] = None
            elif e.get("relogio") is None: e["relogio"] = t
            if e["inicio"] is not None and e.get("relogio") is not None and t - e["relogio"] >= FIM_RELOGIO - 1e-6:  # o relógio da rodada voltou e ficou: acabou o round
                print(f"[spike] o relógio da rodada voltou com {EXPLODE - (t - e['inicio']):.1f} s: rodada acabou"); _calibra(e)
                perdida = (e["inicio"], e["fase"], t); _zera(); e["perdida"] = perdida; return None
            if e["inicio"] is not None and t - e["visto"] > SUMIU and t - e["inicio"] < EXPLODE - 0.5:
                print(f"[spike] sumiu da tela com {EXPLODE - (t - e['inicio']):.1f} s: desarmaram ou a rodada acabou"); perdida = (e["inicio"], e["fase"], t); _zera(); e["perdida"] = perdida; return None
        if e["inicio"] is None: return None
        resta = EXPLODE - (t - e["inicio"]); f = fase(resta)
        if f != e["fase"]:
            if f in FALAS and ORDEM.index(f) > ORDEM.index(e["fase"] or "ok"): fala = FALAS[f]  # só avisa indo pra frente (nunca repete)
            e["fase"] = f
        if resta < -1.5:
            if t - e["visto"] > 0.3: _calibra(e)  # o ícone já sumiu: explodiu
            _zera(); e["espera_sumir"] = True
    if fala and FALAR[0]: threading.Thread(target=FALAR[0], args=(fala,), daemon=True).start()
    return fala

SALVAR_TEMPO = [None]  # guarda as medições na config (jarvis preenche)
MEDIDAS = []  # as últimas 5 medições do plant detectado até a explosão
def _calibra(e):
    """O tempo de verdade, do plant que ele detectou até a explosão (o último quadro com o ícone + meio intervalo), já com o atraso da detecção.
    Só conta se parece explosão (perto do tempo esperado); entra na média devagar, pra um round esquisito não estragar."""
    global EXPLODE
    dur = e["visto"] - e["inicio"] + e.get("intervalo", 0.1) / 2
    if not 43.5 <= dur <= 46.5 or abs(dur - EXPLODE) > 0.8: return  # desarme no último segundo (relógio volta também) não ensina
    MEDIDAS.append(round(dur, 2)); del MEDIDAS[:-5]; EXPLODE = round(sum(MEDIDAS) / len(MEDIDAS), 2)  # média justa das últimas 5 explosões
    print(f"[spike] explodiu: medi {dur:.2f} s do plant detectado até a explosão; o timer agora usa {EXPLODE:.2f} s (média de {len(MEDIDAS)})")
    if SALVAR_TEMPO[0]: threading.Thread(target=SALVAR_TEMPO[0], args=(list(MEDIDAS),), daemon=True).start()

def _zera(): _E.update(inicio=None, visto=0.0, seguidos=0, fase=None, perdida=None, relogio=None)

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

COBERTA = [lambda: False]  # a ilha está aberta no topo, tapando o ícone (jarvis preenche)

def _laco():
    try: u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # PER_MONITOR_AWARE_V2: tamanhos reais com escala de 125%/150%
    except (AttributeError, OSError): pass
    pretas = 0
    while True:
        if not LIGADO[0] or not _valorant_na_frente():
            if _E["inicio"] is not None and not LIGADO[0]: _zera()
            time.sleep(1); continue
        t0 = time.time(); coberta = False
        try: coberta = bool(COBERTA[0]())
        except Exception: pass
        img = captura_janela() if coberta else captura()  # ilha por cima: lê a janela do jogo (sem a ilha), 5 vezes por segundo
        if coberta and (img is None or img.max() < 8): img = None  # a janela veio vazia: esse quadro não conta (nem como "sumiu")
        if img is not None and img.max() < 8:
            pretas += 1
            if pretas == 50: print("[spike] a captura da tela está vindo preta com o Valorant na frente (modo tela cheia exclusiva?). Tenta o modo janela sem bordas.")
        else: pretas = 0
        if img is None and coberta: time.sleep(0.2); continue
        antes = _E["inicio"]; visto = tem_spike(img, antes is not None)
        passo(t0, visto, 0.2 if coberta else INTERVALO, antes is not None and not visto and relogio_voltou(img))
        if antes is None and _E["inicio"] is not None and img is not None: _guarda(img)
        if antes is not None and _E["inicio"] is None and not _E["espera_sumir"] and img is not None and not relogio_voltou(img): _guarda(img, "sumiu")  # pra ver por que perdeu (o relógio de volta é o normal)
        time.sleep(max(0.0, (0.2 if coberta else INTERVALO) - (time.time() - t0)))

PASTA = [None]  # dados/spike: o recorte de cada vez que achou a spike (as 10 últimas), pra conferir disparo errado
def _guarda(img, nome="plantada"):
    if not PASTA[0]: return
    try:
        PASTA[0].mkdir(parents=True, exist_ok=True); h, w = img.shape[:2]
        raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))
        bloco = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        (PASTA[0] / time.strftime(nome + "_%Y%m%d_%H%M%S.png")).write_bytes(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(raw, 6)) + bloco(b"IEND", b""))
        for velho in sorted(PASTA[0].glob(nome + "_*.png"))[:-10]: velho.unlink()
    except OSError: pass

def iniciar(cfg, falar, ligado, pasta=None):
    if pasta: PASTA[0] = pathlib.Path(pasta)
    global EXPLODE
    CFG.update({k: cfg[k] for k in ("spike_defuse", "spike_folga") if k in cfg}); FALAR[0] = falar; LIGADO[0] = bool(ligado)
    try: MEDIDAS[:] = [float(x) for x in cfg.get("spike_medidas", []) if 43.5 <= float(x) <= 46.5][-5:]  # as explosões medidas antes
    except (TypeError, ValueError): MEDIDAS[:] = []
    EXPLODE = round(sum(MEDIDAS) / len(MEDIDAS), 2) if MEDIDAS else 45.0
    if not _LACO[0]: _LACO[0] = threading.Thread(target=_laco, daemon=True, name="spike"); _LACO[0].start()
    if falar and (ligado or MEDIDAS): threading.Thread(target=prepara_falas, daemon=True, name="spike-falas").start()

RESPOSTAS = ("Modo spike desligado.", "Modo spike ligado. Quando plantarem, o tempo aparece na ilha.")
def prepara_falas():
    """Issue 16: ligar o modo no meio do jogo levou 8 s, 5,7 deles carregando a voz com o processador a 95%. Quem usa o modo spike
    deixa as falas dele prontas ao abrir o Jarvis (PC ainda folgado): a resposta de ligar e desligar e os avisos da rodada."""
    frases = [f for r in RESPOSTAS for f in re.split(r"(?<=[.!?…])\s+", r) if f] + list(FALAS.values())
    for f in dict.fromkeys(frases):
        try: FALAR[0](f, True)
        except Exception: pass

SALVAR = [None]  # salva "modo_spike" na config (jarvis preenche)
def comando(ligar=True):
    LIGADO[0] = bool(ligar)
    if SALVAR[0]: SALVAR[0](ligar)
    if not ligar: _zera(); return RESPOSTAS[0]
    if FALAR[0]: threading.Thread(target=lambda: [FALAR[0](f, True) for f in FALAS.values()], daemon=True).start()  # deixa as falas prontas no cache
    return RESPOSTAS[1]

def regra(t):
    if not re.search(r"\b(?:mod\w*|moto|timer|tempo|contagem|cronometro) (?:d[ao] )?(?:spike|spaik|valorant\w*|bomba)\b", t): return None  # "moto spike", "mode spike": é como o reconhecimento às vezes ouve
    if re.search(r"\b(?:deslig\w*|desativ\w*|desabilit\w*|tir\w*|sai\w*|par[aeo]r?|encerr\w*|fech\w*|cancel\w*|sem|chega|off|acab\w*|termin\w*)\b", t): return ("spike", {"ligar": False})
    return ("spike", {"ligar": True})
