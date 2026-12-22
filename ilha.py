"""Ilha dinâmica do Jarvis no estilo notch do MacBook: grudada no topo da tela, com "orelhinhas", cresce pra baixo com mola.
É a única interface do Jarvis.
Janela nativa do Windows com transparência por pixel (UpdateLayeredWindow): formas desenhadas por distância (bordas lisas,
sem serrilhado) com numpy e texto suavizado pelo próprio Windows. Desenho por software, sem GPU.
Nunca pega foco nem clique, não aparece com jogo em tela cheia. Escondida, só confere a fila a cada 100 ms."""
import ctypes, math, queue, threading, time, zlib
from ctypes import wintypes as W
import numpy as np

BRANCO, CINZA, CIANO, VERDE, VERMELHO, AMARELO = (245, 245, 247), (142, 142, 147), (34, 211, 238), (48, 209, 88), (255, 69, 58), (255, 214, 10)
AMBAR, LARANJA, GELO, NUVEM, SOL = (255, 181, 71), (255, 138, 92), (127, 227, 255), (201, 214, 226), (255, 194, 74)
FUNDO, TRILHO = (0, 0, 0), (58, 58, 60)
# temas (config "tema_ilha": escuro, claro ou auto = segue o Windows). O claro escurece os destaques pra continuarem legíveis no fundo branco.
TEMAS = {"escuro": dict(FUNDO=(0, 0, 0), TRILHO=(58, 58, 60), BRANCO=(245, 245, 247), CINZA=(142, 142, 147), CIANO=(34, 211, 238), VERDE=(48, 209, 88), VERMELHO=(255, 69, 58),
                        AMARELO=(255, 214, 10), AMBAR=(255, 181, 71), LARANJA=(255, 138, 92), GELO=(127, 227, 255), NUVEM=(201, 214, 226), SOL=(255, 194, 74)),
         "claro": dict(FUNDO=(246, 246, 248), TRILHO=(214, 214, 219), BRANCO=(24, 24, 27), CINZA=(104, 104, 112), CIANO=(8, 145, 178), VERDE=(22, 163, 74), VERMELHO=(220, 38, 38),
                       AMARELO=(202, 138, 4), AMBAR=(217, 119, 6), LARANJA=(234, 88, 12), GELO=(2, 132, 199), NUVEM=(100, 116, 139), SOL=(234, 150, 10))}

def windows_claro():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k: return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 1
    except Exception: return False

def aplica_tema(nome):
    """Troca as cores da ilha (variáveis do módulo: o desenho lê na hora). Devolve o tema aplicado ("escuro" ou "claro")."""
    nome = str(nome or "escuro").lower()
    if nome == "auto": nome = "claro" if windows_claro() else "escuro"
    t = TEMAS.get(nome, TEMAS["escuro"]); globals().update(t); _icones(); return nome if nome in TEMAS else "escuro"

def _icones():
    global COR_ICONE
    COR_ICONE = {"check": VERDE, "sol": SOL, "sol_nuvem": SOL, "nuvem": NUVEM, "chuva": GELO, "tempestade": AMARELO, "floco": GELO, "vento": GELO, "gota": GELO,
             "power": GELO, "nota": VERDE, "falante": BRANCO, "relogio": AMBAR, "gravar": (255, 77, 94), "teclado": BRANCO, "camera": BRANCO, "globo": GELO,
             "play": (255, 77, 94), "janela": BRANCO, "x": CINZA, "alerta": VERMELHO, "estrela": AMBAR, "mic_off": LARANJA, "lua": GELO}
_icones()
CAPAS = [(216, 90, 48), (127, 119, 221), (29, 158, 117), (212, 83, 126), (55, 138, 221), (186, 117, 23)]
FONTE = "Segoe UI Variable Text"

u32, g32, k32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("gdi32"), ctypes.WinDLL("kernel32")
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
class WNDCLASSEXW(ctypes.Structure): _fields_ = [("cbSize", W.UINT), ("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE), ("hIcon", W.HICON), ("hCursor", W.HANDLE), ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR), ("lpszClassName", W.LPCWSTR), ("hIconSm", W.HICON)]
class BITMAPINFOHEADER(ctypes.Structure): _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG), ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]
class BLENDFUNCTION(ctypes.Structure): _fields_ = [("BlendOp", ctypes.c_byte), ("BlendFlags", ctypes.c_byte), ("SourceConstantAlpha", ctypes.c_byte), ("AlphaFormat", ctypes.c_byte)]
class MSG(ctypes.Structure): _fields_ = [("hwnd", W.HWND), ("message", W.UINT), ("wParam", W.WPARAM), ("lParam", W.LPARAM), ("time", W.DWORD), ("pt", W.POINT)]
u32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]; u32.DefWindowProcW.restype = LRESULT
u32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]; u32.CreateWindowExW.restype = W.HWND
u32.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
u32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.POINTER(W.POINT), ctypes.POINTER(W.SIZE), W.HDC, ctypes.POINTER(W.POINT), W.DWORD, ctypes.POINTER(BLENDFUNCTION), W.DWORD]
u32.GetDC.restype = W.HDC; u32.GetDC.argtypes = [W.HWND]; u32.ShowWindow.argtypes = [W.HWND, ctypes.c_int]; u32.SetTimer.argtypes = [W.HWND, ctypes.c_size_t, W.UINT, ctypes.c_void_p]
u32.GetMessageW.argtypes = [ctypes.POINTER(MSG), W.HWND, W.UINT, W.UINT]; u32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]; u32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
u32.DrawTextW.argtypes = [W.HDC, W.LPCWSTR, ctypes.c_int, ctypes.POINTER(W.RECT), W.UINT]
g32.CreateCompatibleDC.restype = W.HDC; g32.CreateCompatibleDC.argtypes = [W.HDC]
g32.CreateDIBSection.restype = W.HBITMAP; g32.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
g32.SelectObject.restype = W.HGDIOBJ; g32.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
g32.CreateFontW.restype = W.HFONT; g32.CreateFontW.argtypes = [ctypes.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR]
g32.SetTextColor.argtypes = [W.HDC, W.COLORREF]; g32.SetBkMode.argtypes = [W.HDC, ctypes.c_int]
k32.GetModuleHandleW.restype = W.HMODULE

def _dib(hdc, w, h):
    bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); bits = ctypes.c_void_p()
    hb = g32.CreateDIBSection(hdc, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
    arr = np.ctypeslib.as_array(ctypes.cast(bits, ctypes.POINTER(ctypes.c_uint8)), shape=(h, w, 4))
    return hb, arr

PULSO = [None]  # jarvis preenche: a ilha bate o ponto a cada volta (se parar, o vigia avisa que ela travou)
PRESO = [None]  # jarvis preenche: avisa a telemetria que um cartão ficou preso

class Ilha:
    TAMANHOS = {"pequena": 0.8, "normal": 1.0, "grande": 1.25, "enorme": 1.5}  # config "tamanho_ilha"

    def __init__(s, em_jogo=lambda: False, mostrar_em_jogo=False, info_musica=None, musica_sempre=True, tamanho="normal", contagem=None, tema="escuro", logos=None, medidor=None, info_som=None):
        s.tema = tema; s._tema_visto = time.time(); aplica_tema(tema)
        s.tamanho = s.TAMANHOS.get(str(tamanho).lower(), 1.0); s.contagem = contagem  # contagem(): timer/cronômetro rodando ({"texto": "4:59", ...}) ou None
        s.q = queue.Queue(); s.em_jogo = em_jogo; s.mostrar_em_jogo = mostrar_em_jogo; s.info_musica = info_musica; s.musica_sempre = musica_sempre
        s.logos = logos; s.medidor = medidor; s.info_som = info_som  # cartões dos apps (ilha_apps): ícone do app, volume real da música, o que o Windows diz que toca
        s.historico = []; s.capa_cor_viva = None; s.fundo_cor = None; s.estatico = (None, None); s._medindo = False
        s.nivel_mic = 0.0; s.musica = None; s.capa = None; s.capa_cor = None; s.mudo_on = False; s.extra = {}; s._escalas = {}; s.pronta = threading.Event(); s.fontes = {}; s._medidas = {}; s._acorda = threading.Event()
        threading.Thread(target=s._rodar, daemon=True, name="ilha").start(); s.pronta.wait(5)
        if info_musica: threading.Thread(target=s._vigia_musica, daemon=True, name="ilha-musica").start()

    # ---------- chamadas de qualquer thread ----------
    def _poe(s, ev, dado):
        """Põe o evento na fila e acorda a janela NA HORA (antes esperava a próxima batida: até 100 ms de engasgo no começo da animação)."""
        s.q.put((ev, dado)); s._acorda.set()
    def online(s, avisos=()): s._poe("online", list(avisos))
    def ouvindo(s): s._poe("ouvindo", "")
    def nivel(s, v): s.nivel_mic = v
    def entendi(s, texto): s._poe("entendi", texto)
    def pensando(s, titulo="Pensando", sub=""):
        """A IA vai demorar e a pessoa merece saber por quê ("Carregando a IA" / "a primeira pergunta demora mais")."""
        s._poe("pensando", (titulo, {"sub": sub}))
    def resposta(s, texto, icone=None, img=None, grande=None, capa=False):
        """icone: nome de COR_ICONE (desenhado); img: numpy RGBA (ícone real do app); grande: número em destaque ("24°")."""
        if texto: s._poe("resposta", (texto, {"icone": icone, "img": img, "grande": grande, "capa": capa}))
    def erro(s, texto, *_a, **_k): s._poe("erro", (texto, {"icone": "alerta"}))
    def mudo(s, ligado): s.mudo_on = bool(ligado)  # call mutada: aparece um aviso enquanto ele ouve
    def ocioso(s, depois=2.5): s._poe("ocioso", depois)
    def cartao(s, tipo, **dado):
        """Cartão de um app (ilha_apps): tipo "som", "call", "msg" ou "busca"."""
        s._poe(tipo, ("", dado))
        if tipo == "som": s._mede_som()
    def atualiza(s, tipo, **dado):
        """Muda só estes campos do cartão que está aberto (sem piscar nem recomeçar a animação)."""
        s._poe("atualiza", (tipo, dado))
    def fecha_clipe(s, depois):
        """O cartão de clipe cuida do próprio tempo (o "ocioso" das falas não fecha ele no meio do "salvando")."""
        s._poe("fecha_clipe", depois)
    def _mede_som(s):
        """Enquanto a música aparece na ilha: lê o volume real dela ~30x/s (70 microssegundos cada) e, a cada 1 s, o que está tocando."""
        if s._medindo or not s.medidor: return
        s._medindo = True
        def roda():
            try:
                with s.medidor() as ler:
                    topo, prox, calado = 0.15, 0.0, time.time()
                    while time.time() - calado < 3:
                        if s.estado in ("som", "musica", "musica_expandida"): calado = time.time()
                        v = ler(); topo = max(v, topo * 0.998, 0.05); s.historico.append(min(1.0, v / topo) ** 1.6); del s.historico[:-16]
                        if s.estado == "som" and s.info_som and time.time() > prox:
                            prox = time.time() + 1.0; n = s.info_som(s.extra or {})
                            if n: s.atualiza("som", **n)
                        time.sleep(0.033)
            except Exception as e: print("[ilha] som:", repr(e))
            finally: s._medindo = False; s.historico = []
        threading.Thread(target=roda, daemon=True, name="ilha-som").start()
    def musica_fixa(s, ligado, info=None):
        """Liga/desliga a música fixa no topo na hora (config "ilha_musica"), sem reiniciar o Jarvis."""
        s.musica_sempre = bool(ligado)
        if ligado and info and not s.info_musica:
            s.info_musica = info; threading.Thread(target=s._vigia_musica, daemon=True, name="ilha-musica").start()

    def _vigia_musica(s):
        ultimo = None
        while True:
            if not s.musica_sempre: s.musica = None; ultimo = None; time.sleep(2); continue  # desligada no launcher: não consulta nada
            try: m = s.info_musica() if not s.em_jogo() else None
            except Exception: m = None
            s.musica = m if m and m.get("tocando") else None
            chave = (m or {}).get("titulo")
            if s.musica and chave != ultimo:
                try:
                    import icones
                    img = icones.de_bytes(m.get("capa"), 160)
                    s.capa = icones.arredonda(img, 160 * 0.2) if img is not None else None
                    import ilha_apps; s.capa_cor_viva = ilha_apps.cor_da_capa(img) if img is not None else None
                    s.capa_cor = tuple(int(v) for v in (img[..., :3].reshape(-1, 3).mean(0) * 255 * 1.4).clip(60, 255)) if img is not None else None
                except Exception: s.capa = s.capa_cor = None
            if s.musica and chave != ultimo: s.q.put(("musica_nova", "")); ultimo = chave
            if s.musica: s._mede_som()
            time.sleep(2)

    # ---------- janela nativa ----------
    def _rodar(s):
        try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError): pass
        try: s.k = u32.GetDpiForSystem() / 96
        except AttributeError: s.k = 1.0
        s.k *= s.tamanho  # tudo na ilha é desenhado em px x k: o tamanho escolhido escala janela, texto e espaços juntos
        s.W, s.H = int(480 * s.k), int(270 * s.k); larg = u32.GetSystemMetrics(0); s.pos = W.POINT((larg - s.W) // 2, 0)
        s._proc = WNDPROC(s._wndproc); inst = k32.GetModuleHandleW(None)
        cria = lambda nome: u32.RegisterClassExW(ctypes.byref(WNDCLASSEXW(ctypes.sizeof(WNDCLASSEXW), 0, s._proc, 0, 0, inst, None, None, None, None, nome, None)))
        classe = "JarvisIlha"
        if not cria(classe): classe = f"JarvisIlha{id(s)}"; cria(classe)  # já tem uma ilha neste processo (testes): cada uma com a sua
        # LAYERED | TRANSPARENT (clique atravessa) | TOPMOST | TOOLWINDOW (fora da barra) | NOACTIVATE (nunca pega foco)
        s.hwnd = u32.CreateWindowExW(0x00080000 | 0x00000020 | 0x00000008 | 0x00000080 | 0x08000000, classe, "Jarvis", 0x80000000, s.pos.x, 0, s.W, s.H, None, None, inst, None)
        s.tela = u32.GetDC(None); s.dc = g32.CreateCompatibleDC(s.tela); s.dct = g32.CreateCompatibleDC(s.tela)
        s.bmp, s.px = _dib(s.tela, s.W, s.H); g32.SelectObject(s.dc, s.bmp)
        s.bmpt, s.pxt = _dib(s.tela, s.W, s.H); g32.SelectObject(s.dct, s.bmpt); g32.SetBkMode(s.dct, 1)
        s.Y, s.X = np.mgrid[0:s.H, 0:s.W].astype(np.float32) + 0.5
        s.estado, s.dado, s.ate, s.t0 = "oculto", "", 0.0, time.time(); s.w = s.h = s.vw = s.vh = 0.0; s.visivel = False; s.barras = [0.0] * 5; s.ritmo = 0
        s.ritmo = 100; threading.Thread(target=s._relogio, daemon=True, name="ilha-relogio").start(); s.pronta.set()
        msg = MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0: u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))

    def _wndproc(s, hwnd, m, wp, lp):
        if m == 0x8001:  # WM_APP+1: batida do relógio (thread _ritmo)
            try: s._tique()
            except Exception as e: print("[ilha]", repr(e))
            return 0
        if m == 0x0021: return 3  # WM_MOUSEACTIVATE -> MA_NOACTIVATE
        return u32.DefWindowProcW(hwnd, m, wp, lp)

    def _timer(s, ms):
        if ms < s.ritmo: s._acorda.set()  # vai começar a mexer: não espera o fim da batida lenta
        s.ritmo = ms

    def _relogio(s):
        """O timer do Windows só tem ~15,6 ms de precisão (dá uns 37 quadros/s). Esta thread usa o sleep de alta resolução e avisa a janela no ritmo pedido."""
        prox = time.perf_counter()
        while True:
            u32.PostMessageW(s.hwnd, 0x8001, 0, 0)
            if s.ritmo >= 100:  # parada: espera a batida lenta, mas acorda na hora se chegar evento
                if s._acorda.wait(s.ritmo / 1000): s._acorda.clear()
                prox = time.perf_counter(); continue
            s._acorda.clear(); prox += s.ritmo / 1000
            espera = prox - time.perf_counter()
            if espera > 0: time.sleep(espera)  # sleep de alta resolução: 60 quadros/s certinhos
            else: prox = time.perf_counter()

    def _mostra(s, sim):
        if sim != s.visivel: u32.ShowWindow(s.hwnd, 4 if sim else 0); s.visivel = sim  # 4 = mostra SEM ativar
        if sim and time.time() - getattr(s, "_topo", 0) > 1:  # jogo ou app "sempre no topo" aberto depois passa na frente: volta pro topo (sem pegar foco)
            u32.SetWindowPos(s.hwnd, W.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010); s._topo = time.time()  # HWND_TOPMOST; NOSIZE|NOMOVE|NOACTIVATE

    # ---------- estados ----------
    # medidas em px lógicos (x k): respiro lateral, ponto de status, espaço ponto-texto, limites de largura
    PAD, PONTO, VAO, MIN, MAX = 20, 8, 10, 150, 450

    def _mede(s, txt, tam, neg, largura=0):
        """(largura, altura) reais do texto com a fonte da ilha. largura>0: quebra em linhas nessa largura."""
        chave = (txt, tam, neg, int(largura))
        if chave not in s._medidas:
            g32.SelectObject(s.dct, s._fonte(tam, neg)); rc = W.RECT(0, 0, int(largura) or 4000, 0)
            u32.DrawTextW(s.dct, txt, -1, ctypes.byref(rc), 0x400 | (0x10 if largura else 0x20))  # CALCRECT | (WORDBREAK ou SINGLELINE)
            s._medidas[chave] = (rc.right - rc.left, rc.bottom - rc.top)
        return s._medidas[chave]

    def _layout(s):
        """Largura, altura e caixas de texto do estado atual. O conteúdo (ponto + texto) fica sempre centralizado."""
        k, e = s.k, s.estado; P, D, V = s.PAD * k, s.PONTO * k, s.VAO * k; MAXW = s.MAX * k
        if e == "online":
            sub = " · ".join(s.dado) if s.dado else ""; t1 = s._mede("Jarvis online", 10.5, True); t2 = s._mede(sub, 8.5, False) if sub else (0, 0)
            tw = min(max(t1[0], t2[0]), MAXW - 2 * P - D - V); w = max(s.MIN * k, 2 * P + D + V + tw)
            return w, (56 if sub else 34) * k, tw, D + V
        if e in ("resposta", "erro"):
            ex = s.extra or {}; G = (40 if ex.get("capa") else 30 if ex.get("grande") else 24 if ex.get("img") is not None else 20) * k
            esq = G + V + ((s._mede(ex["grande"], 17, True)[0] + V) if ex.get("grande") else 0)
            base = (60 if ex.get("capa") else 54 if ex.get("grande") else 44 if ex.get("img") is not None else 38) * k
            lv = MAXW - 2 * P - esq; tw, th = s._mede(s.dado, 10.5, False)
            if tw <= lv: return max(s.MIN * k, 2 * P + esq + tw), base, tw, esq
            th2 = min(s._mede(s.dado, 10.5, False, lv)[1], th * 2)  # no máximo 2 linhas
            return MAXW, max(base, th2 + 22 * k), lv, esq
        if e == "entendi":
            lv = MAXW - 2 * P; tw, th = s._mede(s.dado, 10.5, False); lw = s._mede("Você disse", 8.5, False)[0]
            if max(tw, lw) <= lv: return max(s.MIN * k, 2 * P + max(tw, lw)), 56 * k, max(tw, lw), 0
            th2 = min(s._mede(s.dado, 10.5, False, lv)[1], th * 2)
            return MAXW, th2 + 38 * k, lv, 0
        if e == "pensando":
            sub = (s.extra or {}).get("sub"); tw = max(s._mede(s.dado or "Pensando", 10.5, True)[0], s._mede(sub, 8.5, False)[0] if sub else 0); return 2 * P + 16 * k + V + tw, (54 if sub else 36) * k, tw, 16 * k + V
        if e == "contagem" and (s.extra or {}).get("gravando"): import ilha_clipes; return (*ilha_clipes.tamanho(s), 0, 0)
        if e == "contagem" and (s.extra or {}).get("spike"): return 300 * k, 66 * k, 0, 0  # spike: tempo + frase em cima, barra dos últimos 12 s embaixo
        if e == "contagem":
            ex = s.extra or {}; G = 16 * k; rot = ex.get("rotulo") or ""
            forte = ex.get("fase") in ("nao", "boom", "agora")
            tw = s._mede("8" * len(s.dado or "0:00"), 12, True)[0] + (V + s._mede(rot, 10 if forte else 8.5, forte)[0] + 2 if rot else 0)  # largura pelos dígitos mais largos: não pula a cada segundo
            return max(120 * k, 2 * P + G + V + tw), 34 * k, tw, G + V
        return 0.0, 0.0, 0.0, 0

    def _alvo(s):
        k, e = s.k, s.estado
        if e in ("online", "resposta", "erro", "entendi", "pensando", "contagem"): return s._layout()[:2]
        if e in ("som", "call", "msg", "busca"): import ilha_apps; return ilha_apps.tamanho(s)
        if e == "clipe": import ilha_clipes; return ilha_clipes.tamanho(s)
        if e == "abrir": import ilha_abrir; return ilha_abrir.tamanho(s)
        if e == "armar": import ilha_spike; return ilha_spike.tamanho(s)
        if e == "ouvindo": return 240 * k, 36 * k
        if e == "musica_expandida": return 380 * k, 112 * k
        if e == "musica": return 260 * k, 32 * k
        return 0.0, 0.0

    # Segurança: quem mostra um cartão manda ele sumir depois. Se o pedido morrer no meio, ele não fica preso na tela pra sempre.
    LIMITE = {"clipe": 20, "abrir": 25, "ouvindo": 180, "pensando": 150}; LIMITE_GERAL = 120  # s sem nenhuma novidade
    def _tique(s):
        agora = time.time()
        if PULSO[0]: PULSO[0]()
        while not s.q.empty():
            ev, dado = s.q.get_nowait(); s.novidade = agora
            if ev == "ocioso":
                if s.estado not in ("oculto", "musica", "clipe", "abrir", "armar"): s.ate = agora + dado
                continue
            if ev == "fecha_clipe":
                if s.estado in ("clipe", "abrir"): s.ate = agora + dado
                continue
            if ev not in ("clipe", "abrir") and not (ev == "atualiza" and dado[0] == "abrir") and s.em_jogo() and not s.mostrar_em_jogo: continue  # jogo em tela cheia: fica quieta
            if ev == "musica_nova":
                if s.estado in ("oculto", "musica"): s.estado, s.ate, s.t0 = "musica_expandida", agora + 4, agora
                continue
            if ev == "atualiza":
                if s.estado == dado[0]: s.extra = {**(s.extra or {}), **dado[1]}; s.estatico = (None, None)
                continue
            s.extra = {}; s.estatico = (None, None)
            if isinstance(dado, tuple): dado, s.extra = dado
            s.estado, s.dado, s.t0 = ev, dado, agora
            s.ate = (agora + (6 if dado else 2.5)) if ev == "online" else 0.0  # só a abertura some sozinha; o resto espera o "ocioso"
        if s.estado == "entendi" and agora - s.t0 > 1.1: s.estado, s.t0, s.dado, s.extra = "pensando", agora, "Pensando", {}  # demorou: é a IA pensando
        if s.ate and agora >= s.ate: s.estado, s.ate = ("musica" if s.musica and s.musica_sempre else "oculto"), 0.0
        if not s.ate and s.estado not in ("oculto", "musica", "contagem") and agora - max(s.t0, getattr(s, "novidade", 0)) > s.LIMITE.get(s.estado, s.LIMITE_GERAL): print(f"[ilha] {s.estado} ficou preso: tirei da tela"); PRESO[0] and PRESO[0](s.estado); s.estado = "musica" if s.musica and s.musica_sempre else "oculto"
        if s.estado == "musica" and not s.musica: s.estado = "oculto"
        if s.estado == "oculto" and s.musica and s.musica_sempre and not s.em_jogo(): s.estado = "musica"
        if s.estado == "armar":  # o aviso do modo spike tem o próprio tempo
            import ilha_spike
            if ilha_spike.acabou(s): s.estado = "musica" if s.musica and s.musica_sempre and not s.em_jogo() else "oculto"
        if s.contagem and s.estado in ("oculto", "musica", "contagem", "armar"):  # timer/cronômetro rodando: fica no topo, até por cima do jogo
            try: c = s.contagem()
            except Exception: c = None
            if c and (s.estado != "armar" or c.get("spike")): s.estado, s.dado, s.extra = "contagem", c["texto"], c  # plantaram no meio do aviso: ele vira o timer
            elif s.estado == "contagem": s.estado = "musica" if s.musica and s.musica_sempre and not s.em_jogo() else "oculto"
        tw, th = s._alvo()
        # mola com leve passar do ponto, em passos fixos de 1/60 s: o movimento não depende de quantas batidas chegaram
        p = time.perf_counter(); dt = p - getattr(s, "_ultimo_passo", p); s._ultimo_passo = p
        s._acum = (getattr(s, "_acum", 0.0) + dt) if dt < 0.2 else 1 / 60
        passos = 0
        while s._acum >= 1 / 60 and passos < 6:
            s.vw = (s.vw + (tw - s.w) * 0.04) * 0.8367; s.vh = (s.vh + (th - s.h) * 0.04) * 0.8367  # = 0.16 / 0.70 a 30 passos/s
            s.w += s.vw; s.h += s.vh; s._acum -= 1 / 60; passos += 1
        if s.estado == "oculto" and s.w < 6 and abs(s.vw) < 0.5:
            s.w = s.h = s.vw = s.vh = 0.0; s._mostra(False); s._timer(100); return
        parado = abs(s.vw) < 0.05 and abs(s.vh) < 0.05 and abs(tw - s.w) < 0.5 and abs(th - s.h) < 0.5
        ex_ = s.extra or {}
        cartao = s.estado in ("som", "call", "msg", "busca") or (s.estado == "clipe" and agora - s.t0 > 1.3) or (s.estado == "contagem" and bool(ex_.get("gravando")))
        anima = cartao or s.estado in ("clipe", "abrir", "armar", "ouvindo", "musica", "musica_expandida", "pensando", "entendi") or (s.estado == "contagem" and (ex_.get("fim") or ex_.get("fase") in ("nao", "boom", "agora")))
        if not parado or anima or s.estado != getattr(s, "_ultimo", None) or s.dado != getattr(s, "_ultimo_dado", None):
            s._desenha(tw, th); s._ultimo, s._ultimo_dado = s.estado, s.dado
        s._mostra(True)
        s._timer(1000 / 30 if cartao and parado else 1000 / 60 if (not parado or anima) else 100)  # 60 quadros/s enquanto mexe; parado (texto): não redesenha

    # ---------- desenho (bordas lisas) ----------
    def _fonte(s, tam, negrito=False):
        chave = (tam, negrito)
        if chave not in s.fontes: s.fontes[chave] = g32.CreateFontW(-int(tam * s.k * 96 / 72), 0, 0, 0, 600 if negrito else 400, 0, 0, 0, 1, 0, 0, 4, 0, FONTE)  # 4 = ANTIALIASED_QUALITY
        return s.fontes[chave]

    def _desenha(s, tw, th):
        k = s.k; px = s.px; px[:] = 0
        ex_ = s.extra or {}; tremor = 3 * k * math.sin(time.time() * 55) if s.estado == "contagem" and ex_.get("fase") == "nao" else 0.0  # spike: "foge", a ilha treme
        cx = s.W / 2 + tremor; w, h = max(s.w, 0), max(s.h, 0); e = 9 * k; x0, x1 = cx - w / 2, cx + w / 2
        bx0, bx1, by1 = max(0, int(x0 - e - 2)), min(s.W, int(x1 + e + 3)), min(s.H, int(h + 3))
        if bx1 <= bx0 or by1 <= 1: s._envia(); return
        X, Y = s.X[:by1, bx0:bx1], s.Y[:by1, bx0:bx1]
        import ilha_clipes; clipe = ilha_clipes.vale(s); r = min(h / 2, 18 * k); orelha = True
        if clipe: raio, orelha = ilha_clipes.forma(s); r = min(h / 2, raio * k)
        A = s._rret(X, Y, x0, -40 * k, x1, h, r)  # corpo: topo fora da tela, só os cantos de baixo arredondados
        for borda, lado in ((x0, -1), (x1, 1)) if orelha else ():  # orelhinhas: canto côncavo ligando o notch à borda de cima
            ccx = borda + lado * e; dentro = ((X - borda) * lado >= 0) & ((X - ccx) * lado <= 0) & (Y <= e)
            A = np.maximum(A, np.where(dentro, np.clip(np.hypot(X - ccx, Y - e) - e + 0.5, 0, 1), 0))
        if time.time() - s._tema_visto > 5: s._tema_visto = time.time(); aplica_tema(s.tema)  # "auto": acompanha o Windows
        import ilha_apps
        alvo = np.array(ilha_clipes.est(s)["f"] if clipe else ilha_apps.fundo(s), np.float32); s.fundo_cor = alvo if s.fundo_cor is None or s.w < 8 * k else s.fundo_cor + (alvo - s.fundo_cor) * 0.14  # a cor da capa entra aos poucos
        if np.abs(alvo - s.fundo_cor).max() < 1.2: s.fundo_cor = alvo
        C = A[..., None] * (s.fundo_cor / 255)  # cor pré-multiplicada; o notch tem a cor do fundo do tema
        s.camada = (X, Y, C, A, bx0, by1)
        if clipe:
            ilha_clipes.fundo(s, X, Y, C, A, x0, x1, h); vazio = A <= 0
            if w >= tw * 0.86 and h >= th * 0.7: ilha_clipes.desenha(s, x0, x1, h)
            C[vazio] = 0; A[vazio] = 0  # nada do cartão passa da borda enquanto a ilha ainda está crescendo
        elif s.estado == "abrir":
            vazio = A <= 0
            if w >= tw * 0.6 and h >= th * 0.6: import ilha_abrir; ilha_abrir.desenha(s, x0, x1, h, tw)
            C[vazio] = 0; A[vazio] = 0
        elif s.estado == "armar":
            vazio = A <= 0
            if w >= min(tw, 300 * k) * 0.55 and h >= th * 0.55: import ilha_spike; ilha_spike.desenha(s, x0, x1, h)
            C[vazio] = 0; A[vazio] = 0
        elif s.estado in ilha_apps.ESTADOS:
            if w >= tw * 0.9 and h >= th * 0.82:  # a parte parada do cartão é desenhada uma vez e guardada: por quadro, só as barras e o progresso
                chave = (s.estado, bx0, bx1, by1, round(x0, 1), round(h, 1), tuple(int(v) for v in s.fundo_cor), ilha_apps.compacto(s))
                if s.estatico[0] != chave: ilha_apps.parado(s, x0, x1, h); s.estatico = (chave, (C.copy(), A.copy()))
                else: C[:], A[:] = s.estatico[1]
                ilha_apps.vivo(s, x0, x1, h)
        elif w >= tw * 0.9 and h >= th * 0.82: s._conteudo(x0, x1, h)  # conteúdo só quando já abriu quase tudo
        X, Y, C, A, bx0, by1 = s.camada
        out = px[:by1, bx0:bx1]; out[..., 0] = np.clip(C[..., 2] * 255, 0, 255); out[..., 1] = np.clip(C[..., 1] * 255, 0, 255); out[..., 2] = np.clip(C[..., 0] * 255, 0, 255); out[..., 3] = np.clip(A * 255, 0, 255)
        s._envia()

    def _envia(s):
        bf = BLENDFUNCTION(0, 0, 255, 1)  # AC_SRC_OVER, alfa por pixel
        u32.UpdateLayeredWindow(s.hwnd, s.tela, ctypes.byref(s.pos), ctypes.byref(W.SIZE(s.W, s.H)), s.dc, ctypes.byref(W.POINT(0, 0)), 0, ctypes.byref(bf), 2)

    @staticmethod
    def _rret(X, Y, x0, y0, x1, y1, r):
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        qx, qy = np.abs(X - cx) - (hx - r), np.abs(Y - cy) - (hy - r)
        d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
        return np.clip(0.5 - d, 0, 1)

    def _reg(s, x0, y0, x1, y1):
        """Só o retângulo que a forma ocupa (em coordenadas da camada): cada forma calcula a SUA área, não a ilha inteira."""
        X = s.camada[0]; bx0 = s.camada[4]; H, L = X.shape
        c0, c1, r0, r1 = max(0, int(x0) - bx0 - 2), min(L, int(x1) - bx0 + 3), max(0, int(y0) - 2), min(H, int(y1) + 3)
        return (slice(r0, r1), slice(c0, c1)) if c1 > c0 and r1 > r0 else None

    def _pinta(s, a, cor, reg=None):
        X, Y, C, A, bx0, by1 = s.camada; c = np.array(cor, np.float32) / 255
        if reg is not None: C, A = C[reg], A[reg]
        C[:] = c * a[..., None] + C * (1 - a[..., None]); A[:] = a + A * (1 - a)

    def _circ(s, cx, cy, r, cor):
        reg = s._reg(cx - r, cy - r, cx + r, cy + r)
        if reg: X, Y = s.camada[0][reg], s.camada[1][reg]; s._pinta(np.clip(r - np.hypot(X - cx, Y - cy) + 0.5, 0, 1), cor, reg)

    def _ret(s, x0, y0, x1, y1, r, cor):
        reg = s._reg(x0, y0, x1, y1)
        if reg: X, Y = s.camada[0][reg], s.camada[1][reg]; s._pinta(s._rret(X, Y, x0, y0, x1, y1, r), cor, reg)

    def _linha(s, x0, y0, x1, y1, esp, cor):
        """Traço com pontas redondas (distância ao segmento): bordas lisas."""
        reg = s._reg(min(x0, x1) - esp, min(y0, y1) - esp, max(x0, x1) + esp, max(y0, y1) + esp)
        if not reg: return
        X, Y = s.camada[0][reg], s.camada[1][reg]; dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy or 1e-6
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
        s._pinta(np.clip(0.5 - (np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy)) - esp / 2), 0, 1), cor, reg)

    def _anel(s, cx, cy, r, esp, cor, a0=None, a1=None):
        """Anel (ou arco de a0 a a1, em radianos, sentido horário a partir das 3h)."""
        reg = s._reg(cx - r - esp, cy - r - esp, cx + r + esp, cy + r + esp)
        if not reg: return
        X, Y = s.camada[0][reg], s.camada[1][reg]; m = np.clip(0.5 - (np.abs(np.hypot(X - cx, Y - cy) - r) - esp / 2), 0, 1)
        if a0 is not None:
            ang = np.mod(np.arctan2(Y - cy, X - cx) - a0, 2 * math.pi); m = m * (ang <= np.mod(a1 - a0, 2 * math.pi))
        s._pinta(m, cor, reg)

    def _imagem(s, x, y, img, lado):
        """Compõe uma imagem RGBA pré-multiplicada (ícone do app, capa) com o canto em (x, y), no tamanho lado x lado."""
        chave = (id(img), int(lado))
        if chave not in s._escalas:
            import icones
            if len(s._escalas) > 24: s._escalas.clear()
            s._escalas[chave] = icones.redimensiona(img, int(lado))
        im = s._escalas[chave]; X, Y, C, A, bx0, by1 = s.camada
        ix, iy = int(round(x)) - bx0, int(round(y)); h, w = im.shape[:2]
        x0, y0, x1, y1 = max(ix, 0), max(iy, 0), min(ix + w, C.shape[1]), min(iy + h, C.shape[0])
        if x1 <= x0 or y1 <= y0: return
        sub = im[y0 - iy:y1 - iy, x0 - ix:x1 - ix]; a = sub[..., 3:]
        C[y0:y1, x0:x1] = sub[..., :3] + C[y0:y1, x0:x1] * (1 - a); A[y0:y1, x0:x1] = a[..., 0] + A[y0:y1, x0:x1] * (1 - a[..., 0])

    def _icone(s, nome, cx, cy, tam, cor=None):
        """Ícones de traço desenhados por distância (bordas lisas), numa grade de 24 como os ícones de UI."""
        u = tam / 24; cor = cor or COR_ICONE.get(nome, BRANCO); e = 2.1 * u; L = lambda x0, y0, x1, y1, c=cor, es=e: s._linha(cx + (x0 - 12) * u, cy + (y0 - 12) * u, cx + (x1 - 12) * u, cy + (y1 - 12) * u, es, c)
        O = lambda x, y, r, c=cor: s._circ(cx + (x - 12) * u, cy + (y - 12) * u, r * u, c)
        R = lambda x, y, r, c=cor, es=e, a0=None, a1=None: s._anel(cx + (x - 12) * u, cy + (y - 12) * u, r * u, es, c, a0, a1)
        Q = lambda x0, y0, x1, y1, r, c=cor: s._ret(cx + (x0 - 12) * u, cy + (y0 - 12) * u, cx + (x1 - 12) * u, cy + (y1 - 12) * u, r * u, c)
        def nuvem(dy=0, c=NUVEM): O(8.5, 14 + dy, 4.2, c); O(13.5, 11.5 + dy, 5.3, c); O(17.5, 14.5 + dy, 3.6, c); Q(6, 14 + dy, 20, 18.2 + dy, 2.1, c)
        if nome == "check": L(5, 12.5, 10, 17.5, es=2.6 * u); L(10, 17.5, 19, 7, es=2.6 * u)
        elif nome == "sol":
            O(12, 12, 4.6)
            for i in range(8): a = i * math.pi / 4; L(12 + 7.2 * math.cos(a), 12 + 7.2 * math.sin(a), 12 + 9.6 * math.cos(a), 12 + 9.6 * math.sin(a))
        elif nome == "sol_nuvem":
            O(8.5, 8.5, 3.6, SOL)
            for i in range(6): a = math.pi * (0.75 + i * 0.3); L(8.5 + 5.6 * math.cos(a), 8.5 + 5.6 * math.sin(a), 8.5 + 7.4 * math.cos(a), 8.5 + 7.4 * math.sin(a), SOL)
            nuvem(2)
        elif nome == "nuvem": nuvem()
        elif nome == "chuva":
            nuvem(-3)
            for x in (8, 12, 16): L(x, 18.5, x - 1.2, 21.5, GELO)
        elif nome == "tempestade": nuvem(-3); L(13, 15.5, 10.5, 19.5, AMARELO); L(10.5, 19.5, 13.5, 19.5, AMARELO); L(13.5, 19.5, 11, 23, AMARELO)
        elif nome == "floco":
            L(12, 2.5, 12, 21.5); L(3.8, 7.3, 20.2, 16.7); L(20.2, 7.3, 3.8, 16.7)
            for a in range(6):
                t = a * math.pi / 3 - math.pi / 2; px, py = 12 + 6.5 * math.cos(t), 12 + 6.5 * math.sin(t)
                for d in (-0.6, 0.6): L(px, py, px + 2.6 * math.cos(t + math.pi + d), py + 2.6 * math.sin(t + math.pi + d), es=1.6 * u)
        elif nome == "vento": L(3, 8, 15, 8); L(3, 12, 19, 12); L(3, 16, 12, 16); R(15, 5.5, 2.5, a0=-math.pi / 2, a1=math.pi / 2); R(19, 9.5, 2.5, a0=-math.pi / 2, a1=math.pi / 2)
        elif nome == "gota": O(12, 15, 5.2); L(12, 3.5, 7.3, 13, es=2.4 * u); L(12, 3.5, 16.7, 13, es=2.4 * u); Q(9.5, 7, 14.5, 13, 1, cor)
        elif nome == "power": R(12, 13, 7.5, a0=-math.pi / 2 + 0.75, a1=-math.pi / 2 - 0.75); L(12, 3, 12, 11)
        elif nome == "nota": O(8, 17.5, 3.4); L(11, 17.5, 11, 4.5); L(11, 4.5, 18, 6.5); L(18, 6.5, 18, 9.5)
        elif nome == "falante":
            Q(3.5, 9, 8, 15, 1); L(8, 9.5, 13, 5); L(13, 5, 13, 19); L(13, 19, 8, 14.5); Q(7, 8.5, 12.5, 15.5, 0.5)
            R(13, 12, 4.5, a0=-0.8, a1=0.8); R(13, 12, 8, a0=-0.8, a1=0.8)
        elif nome == "relogio": R(12, 12, 8.8); L(12, 12, 12, 7); L(12, 12, 15.5, 14)
        elif nome == "gravar": R(12, 12, 9, c=(110, 30, 40)); O(12, 12, 5.5)
        elif nome == "teclado":
            Q(2.5, 6, 21.5, 18, 2.5); Q(4.3, 7.8, 19.7, 16.2, 1.2, FUNDO)
            for y in (10, 13):
                for x in (6.5, 9.5, 12.5, 15.5, 18): O(x, y, 0.9)
            L(8, 15.6, 16, 15.6, es=1.4 * u)
        elif nome == "camera": Q(2.5, 7, 21.5, 19, 2.5); Q(4.3, 8.8, 19.7, 17.2, 1.2, FUNDO); Q(8, 4.5, 16, 8, 1); R(12, 13, 3.6)
        elif nome == "globo": R(12, 12, 9); L(3.5, 12, 20.5, 12, es=1.6 * u); L(12, 3, 12, 21, es=1.6 * u); R(12, 12, 4.5, es=1.6 * u, a0=-math.pi / 2, a1=math.pi / 2); R(12, 12, 4.5, es=1.6 * u, a0=math.pi / 2, a1=3 * math.pi / 2)
        elif nome == "play": Q(2.5, 5.5, 21.5, 18.5, 5); L(10, 8.8, 10, 15.2, BRANCO, 2.4 * u); L(10, 8.8, 15.5, 12, BRANCO, 2.4 * u); L(10, 15.2, 15.5, 12, BRANCO, 2.4 * u); Q(10, 10, 12.5, 14, 0.5, BRANCO)
        elif nome == "janela": Q(3, 4.5, 21, 19.5, 2.5); Q(4.8, 8.6, 19.2, 17.7, 1, FUNDO)
        elif nome == "x": L(6, 6, 18, 18, es=2.6 * u); L(18, 6, 6, 18, es=2.6 * u)
        elif nome == "alerta": L(12, 3.5, 21, 19.5); L(21, 19.5, 3, 19.5); L(3, 19.5, 12, 3.5); L(12, 9.5, 12, 14); O(12, 16.8, 1.3)
        elif nome == "estrela": L(12, 3, 12, 21, es=2.4 * u); L(3, 12, 21, 12, es=2.4 * u); O(12, 12, 3.2); L(6.5, 6.5, 17.5, 17.5, es=1.2 * u); L(17.5, 6.5, 6.5, 17.5, es=1.2 * u)
        elif nome == "mic_off": Q(9, 3, 15, 15, 3); R(12, 11, 7, a0=0, a1=math.pi); L(12, 18, 12, 21); L(4, 4, 20, 20, es=2.4 * u)
        elif nome == "lua": O(12, 12, 8.5); O(16, 8.5, 7.5, FUNDO)
        else: L(5, 12.5, 10, 17.5, es=2.6 * u); L(10, 17.5, 19, 7, es=2.6 * u)

    def _texto(s, itens):
        """itens: (texto, x0, y0, x1, y1, tam, negrito, cor, flags). Desenha branco no buffer de texto e usa como máscara (suavizado pelo Windows)."""
        por_cor = {}
        for it in itens: por_cor.setdefault(it[7], []).append(it)
        for cor, lista in por_cor.items():
            reg = s._reg(min(i[1] for i in lista), min(i[2] for i in lista), max(i[3] for i in lista), max(i[4] for i in lista))
            if not reg: continue
            bx0 = s.camada[4]; ry, rx = reg; ax = slice(rx.start + bx0, rx.stop + bx0)  # mesma área no buffer de texto (coordenadas da janela)
            s.pxt[ry, ax] = 0; g32.SetTextColor(s.dct, 0x00FFFFFF)
            for txt, x0, y0, x1, y1, tam, neg, _, flags in lista:
                g32.SelectObject(s.dct, s._fonte(tam, neg)); rc = W.RECT(int(x0), int(y0), int(x1), int(y1)); u32.DrawTextW(s.dct, txt, -1, ctypes.byref(rc), flags)
            g32.GdiFlush()
            s._pinta(s.pxt[ry, ax, 1].astype(np.float32) / 255, cor, reg)

    def _onda(s, x, meio, cor, t, n=4):
        k = s.k
        for i in range(n):
            a = 0.5 + 0.5 * math.sin(t * 8 + i * 1.4); bh = (5 + 12 * a) * k
            s._ret(x + i * 5 * k, meio - bh / 2, x + i * 5 * k + 3 * k, meio + bh / 2, 1.5 * k, cor)

    def _capa(s, x, y, lado, titulo):
        cor = CAPAS[zlib.crc32((titulo or "").encode()) % len(CAPAS)]; s._ret(x, y, x + lado, y + lado, lado * 0.2, cor)
        return cor

    def _tri_spike(s, cx, cy, G, cor, p):
        """O triângulo da spike com o anel do tempo em volta (p = fração que falta)."""
        k = s.k; s._anel(cx, cy, G / 2 + 2 * k, 1.8 * k, TRILHO); s._anel(cx, cy, G / 2 + 2 * k, 1.8 * k, cor, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(0.999, max(0.02, p or 0)))
        u = G / 24
        for (ax, ay), (bx, by) in (((12, 5), (19.5, 18)), ((19.5, 18), (4.5, 18)), ((4.5, 18), (12, 5))): s._linha(cx + (ax - 12) * u, cy + (ay - 12) * u, cx + (bx - 12) * u, cy + (by - 12) * u, 2 * u, cor)
        s._circ(cx, cy + 1.5 * u, 2.2 * u, cor)

    def _spike(s, x0, x1, h, ex):
        """Spike: tempo e frase de contexto em cima; embaixo a barra dos últimos 12 s com os marcos "inteiro" e "meia"."""
        k = s.k; UMA, MEIO_V, DIR, CENTRO = 0x20 | 0x8000, 0x04, 0x02, 0x01; JAN = 12.0
        fz = ex.get("fase"); r = max(0.0, ex.get("resta", 0.0)); I_, M_ = ex.get("inteiro", 8.0), ex.get("meia", 4.5)
        cor = {"ok": BRANCO, "agora": VERDE, "meio": AMBAR, "nao": VERMELHO, "boom": VERMELHO}.get(fz, BRANCO); R = min(h / 2, 18 * k)
        if fz == "agora":  # último momento pra começar o defuse inteiro: fundo verde pulsando
            a = 0.5 + 0.5 * math.sin(time.time() * 18); s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, R, (int(10 + 25 * a), int(60 + 80 * a), int(25 + 35 * a)))
        elif fz == "nao":  # não dá mais: fundo vermelho pulsando (e a ilha treme)
            a = 0.5 + 0.5 * math.sin(time.time() * 14); s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, R, (int(90 + 110 * a), int(12 + 10 * a), int(8 + 8 * a)))
        elif fz == "boom": s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, R, (215, 40, 28) if (time.time() * 6) % 2 < 1 else (70, 10, 8))
        forte = fz in ("agora", "nao", "boom")
        if forte: cor = BRANCO
        G = 16 * k; xl = x0 + 20 * k; s._tri_spike(xl + G / 2, 18 * k, G, cor, ex.get("prog"))
        s._texto([(s.dado or "", xl + G + 8 * k, 4 * k, xl + G + 70 * k, 32 * k, 12, True, cor, UMA | MEIO_V),
                  (ex.get("rotulo") or "", xl + G + 62 * k, 4 * k, x1 - 18 * k, 32 * k, 10 if forte else 8.5, forte, BRANCO if forte else CINZA, UMA | MEIO_V | DIR)])
        xa, xb, y = x0 + 20 * k, x1 - 20 * k, 44 * k; pos = lambda t: xa + (xb - xa) * min(1.0, max(0.0, t) / JAN)
        s._ret(xa, y - 3 * k, xb, y + 3 * k, 3 * k, (52, 52, 56))
        for a_, b_, c_ in ((0, M_, (110, 30, 26)), (M_, I_, (110, 80, 30)), (I_, I_ + 1.5, (24, 95, 45))): s._ret(pos(a_), y - 3 * k, pos(b_), y + 3 * k, 0, c_)  # zonas: foge, só com meia, defusa agora
        if r > 0: s._ret(xa, y - 3 * k, max(xa + 6 * k, pos(r)), y + 3 * k, 3 * k, cor)  # o que falta
        for t_ in (M_, I_): s._ret(pos(t_) - 0.8 * k, y - 6 * k, pos(t_) + 0.8 * k, y + 6 * k, 0, BRANCO)
        if r > 0: s._circ(pos(r), y, 5 * k, BRANCO)
        cinza = BRANCO if forte else CINZA
        s._texto([("meia", pos(M_) - 22 * k, 50 * k, pos(M_) + 22 * k, 62 * k, 7.5, False, cinza, UMA | CENTRO),
                  ("inteiro", pos(I_) - 24 * k, 50 * k, pos(I_) + 24 * k, 62 * k, 7.5, False, cinza, UMA | CENTRO)]
                 + ([("12 s+", xb - 34 * k, 50 * k, xb, 62 * k, 7.5, False, cinza, UMA | DIR)] if r > JAN else []))

    def _conteudo(s, x0, x1, h):
        k = s.k; t = time.time() - s.t0; meio = h / 2; e = s.estado
        UMA, MEIO_V, DIR, QUEBRA, RET = 0x20 | 0x8000, 0x04, 0x02, 0x10, 0x8000 | 0x2000  # SINGLELINE|END_ELLIPSIS, VCENTER, RIGHT, WORDBREAK, END_ELLIPSIS|EDITCONTROL
        P, D, V = s.PAD * k, s.PONTO * k, s.VAO * k; CENTRO = 0x01
        if e in ("online", "resposta", "erro", "pensando"):
            _, _, tw, lado_esq = s._layout(); esq = (x0 + x1) / 2 - (lado_esq + tw) / 2  # grupo ícone + texto centralizado
            tx0, tx1 = esq + lado_esq, esq + lado_esq + tw + 2
        if e == "online":
            cor = VERDE if not s.dado else AMARELO; y1 = 17 * k if s.dado else meio
            s._circ(esq + D / 2, y1, D / 2 + 0.5 * k, cor)
            itens = [("Jarvis online", tx0, y1 - 11 * k, tx1, y1 + 11 * k, 10.5, True, BRANCO, UMA | MEIO_V)]
            if s.dado: itens.append((" · ".join(s.dado), tx0, 29 * k, tx1, 47 * k, 8.5, False, CINZA, UMA | MEIO_V))
            s._texto(itens)
        elif e == "pensando":
            ang = t * 7; s._anel(esq + 8 * k, meio, 6.5 * k, 2.2 * k, (60, 42, 12)); s._anel(esq + 8 * k, meio, 6.5 * k, 2.2 * k, AMBAR, ang, ang + 1.9)
            brilho = 0.55 + 0.45 * math.sin(t * 4.5); cor = tuple(int(c * (0.6 + 0.4 * brilho)) for c in (255, 217, 160))
            sub = (s.extra or {}).get("sub")
            s._texto([(s.dado or "Pensando", tx0, 0, tx1, h, 10.5, True, cor, UMA | MEIO_V)] if not sub else
                     [(s.dado, tx0, meio - 20 * k, tx1, meio + 1 * k, 10.5, True, cor, UMA | MEIO_V), (sub, tx0, meio + 1 * k, tx1, meio + 19 * k, 8.5, False, CINZA, UMA | MEIO_V)])
        elif e == "ouvindo":
            raio = (5.5 + 1.8 * math.sin(t * 6)) * k; s._circ(x0 + 25 * k, meio, raio, CIANO)
            s._anel(x0 + 25 * k, meio, raio + (3 + 4 * ((t * 1.4) % 1)) * k, 1.4 * k, tuple(int(c * (1 - (t * 1.4) % 1)) for c in CIANO))  # onda saindo do ponto
            if s.mudo_on: s._icone("mic_off", x0 + 48 * k, meio, 15 * k)  # a call está mutada enquanto você fala
            s._texto([("Ouvindo", x0, 0, x1, h, 10.5, True, BRANCO, UMA | MEIO_V | 0x01)])  # 0x01 = centro
            alvo = min(1.0, s.nivel_mic * 14)
            for i in range(5):
                s.barras[i] += ((alvo * (0.55 + 0.45 * math.sin(t * 9 + i * 1.3))) - s.barras[i]) * 0.5
                bx = x1 - (21 + (4 - i) * 6) * k; bh = (5 + 15 * s.barras[i]) * k  # mesmo respiro dos dois lados
                s._ret(bx, meio - bh / 2, bx + 3 * k, meio + bh / 2, 1.5 * k, CIANO)
        elif e == "entendi":
            # largura e altura do texto FIXAS (as do tamanho final), não as da animação: com a largura mudando fração de pixel
            # a cada quadro, a última palavra pulava de linha ou virava "..." e voltava: o fim da frase piscava
            lw, lh, tw, _ = s._layout(); cx = round((x0 + x1) / 2); tx0, tx1 = cx - int(tw / 2) - 2, cx + int(tw / 2) + 3
            s._texto([("Você disse", tx0, 10 * k, tx1, 26 * k, 8.5, False, CINZA, UMA | CENTRO),
                      (s.dado, tx0, 28 * k, tx1, int(lh - 6 * k), 10.5, False, BRANCO, QUEBRA | RET | CENTRO)])
        elif e in ("resposta", "erro"):
            ex = s.extra or {}; G = (40 if ex.get("capa") else 30 if ex.get("grande") else 24 if ex.get("img") is not None else 20) * k
            uma = s._mede(s.dado, 10.5, False)[0] <= tw + 1
            if ex.get("img") is not None: s._imagem(esq, meio - G / 2, ex["img"], G)
            else: s._icone(ex.get("icone") or ("alerta" if e == "erro" else "check"), esq + G / 2, meio, G)
            itens = []
            if ex.get("grande"):
                gw = s._mede(ex["grande"], 17, True)[0]; itens.append((ex["grande"], esq + G + V, 0, esq + G + V + gw + 2, h, 17, True, BRANCO, UMA | MEIO_V))
            if uma: itens.append((s.dado, tx0, 0, tx1, h, 10.5, False, BRANCO, UMA | MEIO_V))
            else:
                th = min(s._mede(s.dado, 10.5, False, tw)[1], s._mede(s.dado, 10.5, False)[1] * 2); itens.append((s.dado, tx0, meio - th / 2, tx1, meio + th / 2 + 2, 10.5, False, BRANCO, QUEBRA | RET))
            s._texto(itens)
        elif e == "contagem" and (s.extra or {}).get("spike"): s._spike(x0, x1, h, s.extra)
        elif e == "contagem":
            ex = s.extra or {}; _, _, tw, esq_ = s._layout(); esq = (x0 + x1) / 2 - (esq_ + tw) / 2; G = 16 * k
            fim = ex.get("fim"); pausa = ex.get("pausado"); fz = ex.get("fase")
            cor = VERMELHO if fim else CINZA if pausa else AMBAR if ex.get("pouco") else CIANO if ex.get("crono") else BRANCO
            if ex.get("spike"): cor = {"ok": BRANCO, "agora": VERDE, "meio": AMBAR, "nao": VERMELHO, "boom": VERMELHO}.get(fz, BRANCO)
            if fz == "agora":  # último momento pra começar o defuse inteiro: borda verde piscando
                a = 0.5 + 0.5 * math.sin(time.time() * 18)
                s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, min(h / 2, 18 * k), (int(10 + 25 * a), int(60 + 80 * a), int(25 + 35 * a))); cor = BRANCO
            if fz == "nao":  # não dá mais: o fundo pulsa em vermelho e o texto fica branco
                a = 0.5 + 0.5 * math.sin(time.time() * 14); s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, min(h / 2, 18 * k), (int(90 + 110 * a), int(12 + 10 * a), int(8 + 8 * a))); cor = BRANCO
            if fz == "boom": s._ret(x0 + 3 * k, 0, x1 - 3 * k, h - 2 * k, min(h / 2, 18 * k), (215, 40, 28) if (time.time() * 6) % 2 < 1 else (70, 10, 8)); cor = BRANCO
            elif fim and int(time.time() * 2) % 2: cor = (120, 40, 34)  # acabou: pisca até alguém responder
            p = ex.get("prog")
            if ex.get("spike"):  # o triângulo da spike, com o anel do tempo em volta
                s._tri_spike(esq + G / 2, meio, G, cor, p)
            elif p is not None: s._anel(esq + G / 2, meio, G / 2 - 1 * k, 2 * k, TRILHO); s._anel(esq + G / 2, meio, G / 2 - 1 * k, 2 * k, cor, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(0.999, max(0.02, p)))
            else: s._icone("relogio", esq + G / 2, meio, G, cor)
            nw = s._mede("8" * len(s.dado), 12, True)[0]; tx = esq + G + V
            itens = [(s.dado, tx, 0, tx + nw + 2, h, 12, True, cor, UMA | MEIO_V)]
            forte = fz in ("nao", "boom", "agora")
            if ex.get("rotulo"): itens.append((ex["rotulo"], tx + nw + V, 0, tx + tw + 2, h, 10 if forte else 8.5, forte, BRANCO if forte else CINZA, UMA | MEIO_V))
            s._texto(itens)
        elif e == "musica" and s.musica:
            lado = 20 * k
            if s.capa is not None: s._imagem(x0 + 12 * k, meio - lado / 2, s.capa, lado); cor = s.capa_cor or CIANO
            else:
                cor = s._capa(x0 + 12 * k, meio - lado / 2, lado, s.musica.get("titulo"))
                s._texto([("♪", x0 + 12 * k, meio - lado / 2, x0 + 12 * k + lado, meio + lado / 2, 8, True, BRANCO, UMA | MEIO_V | 0x01)])
            m = s.musica; nome = m.get("titulo") or ""; art = m.get("artista") or ""
            if nome:  # o nome no meio da pílula (antes ficava só capa e onda, e sem capa sobrava uma pílula preta)
                s._texto([(f"{nome} · {art}" if art else nome, x0 + 12 * k + lado + 10 * k, 0, x1 - 44 * k, h, 9, False, CINZA if m.get("sem_nome") else BRANCO, UMA | MEIO_V)])
            import ilha_apps; ilha_apps.barras(s, x1 - 38 * k, meio, cor, True, 15)
        elif e == "musica_expandida" and s.musica:
            m = s.musica; lado = 52 * k
            if s.capa is not None: s._imagem(x0 + 18 * k, 12 * k, s.capa, lado); cor = s.capa_cor or CIANO; nota = []
            else: cor = s._capa(x0 + 18 * k, 12 * k, lado, m.get("titulo")); nota = [("♪", x0 + 18 * k, 12 * k, x0 + 18 * k + lado, 12 * k + lado, 18, True, BRANCO, UMA | MEIO_V | 0x01)]
            s._texto(nota + [(m.get("titulo", ""), x0 + 82 * k, 16 * k, x1 - 60 * k, 36 * k, 10.5, True, BRANCO, UMA),
                      (m.get("artista", ""), x0 + 82 * k, 37 * k, x1 - 60 * k, 55 * k, 8.5, False, CINZA, UMA)])
            s._onda(x1 - 44 * k, 36 * k, cor, t)
            pos, fim = m.get("pos") or 0, m.get("fim") or 0
            if fim > 0:
                p = min(1.0, (pos + t) / fim); yb = 86 * k; xa, xb = x0 + 52 * k, x1 - 52 * k
                s._ret(xa, yb - 2 * k, xb, yb + 2 * k, 2 * k, TRILHO); s._ret(xa, yb - 2 * k, xa + max(4 * k, (xb - xa) * p), yb + 2 * k, 2 * k, BRANCO)
                agora = int(pos + t)
                s._texto([(f"{agora // 60}:{agora % 60:02d}", x0 + 14 * k, yb - 8 * k, xa - 6 * k, yb + 8 * k, 8, False, CINZA, UMA | MEIO_V | DIR),
                          (f"{int(fim) // 60}:{int(fim) % 60:02d}", xb + 6 * k, yb - 8 * k, x1 - 10 * k, yb + 8 * k, 8, False, CINZA, UMA | MEIO_V)])
