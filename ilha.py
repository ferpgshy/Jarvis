"""Ilha dinâmica do Jarvis no estilo notch do MacBook: grudada no topo da tela, com "orelhinhas", cresce pra baixo com mola.
É a única interface do Jarvis.
Janela nativa do Windows com transparência por pixel (UpdateLayeredWindow): formas desenhadas por distância (bordas lisas,
sem serrilhado) com numpy e texto suavizado pelo próprio Windows. Desenho por software, sem GPU.
Nunca pega foco nem clique, não aparece com jogo em tela cheia. Escondida, só confere a fila a cada 100 ms."""
import ctypes, math, queue, threading, time, zlib
from ctypes import wintypes as W
import numpy as np

BRANCO, CINZA, CIANO, VERDE, VERMELHO, AMARELO = (245, 245, 247), (142, 142, 147), (34, 211, 238), (48, 209, 88), (255, 69, 58), (255, 214, 10)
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

class Ilha:
    TAMANHOS = {"pequena": 0.8, "normal": 1.0, "grande": 1.25, "enorme": 1.5}  # config "tamanho_ilha"

    def __init__(s, em_jogo=lambda: False, mostrar_em_jogo=False, info_musica=None, musica_sempre=True, tamanho="normal"):
        s.tamanho = s.TAMANHOS.get(str(tamanho).lower(), 1.0)
        s.q = queue.Queue(); s.em_jogo = em_jogo; s.mostrar_em_jogo = mostrar_em_jogo; s.info_musica = info_musica; s.musica_sempre = musica_sempre
        s.nivel_mic = 0.0; s.musica = None; s.pronta = threading.Event(); s.fontes = {}; s._medidas = {}; s._acorda = threading.Event()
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
    def resposta(s, texto):
        if texto: s._poe("resposta", texto)
    def erro(s, texto): s._poe("erro", texto)
    def ocioso(s, depois=2.5): s._poe("ocioso", depois)

    def _vigia_musica(s):
        ultimo = None
        while True:
            try: m = s.info_musica() if not s.em_jogo() else None
            except Exception: m = None
            s.musica = m if m and m.get("tocando") else None
            chave = (m or {}).get("titulo")
            if s.musica and chave != ultimo: s.q.put(("musica_nova", "")); ultimo = chave
            time.sleep(2)

    # ---------- janela nativa ----------
    def _rodar(s):
        try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError): pass
        try: s.k = u32.GetDpiForSystem() / 96
        except AttributeError: s.k = 1.0
        s.k *= s.tamanho  # tudo na ilha é desenhado em px x k: o tamanho escolhido escala janela, texto e espaços juntos
        s.W, s.H = int(470 * s.k), int(170 * s.k); larg = u32.GetSystemMetrics(0); s.pos = W.POINT((larg - s.W) // 2, 0)
        s._proc = WNDPROC(s._wndproc); inst = k32.GetModuleHandleW(None)
        wc = WNDCLASSEXW(ctypes.sizeof(WNDCLASSEXW), 0, s._proc, 0, 0, inst, None, None, None, None, "JarvisIlha", None); u32.RegisterClassExW(ctypes.byref(wc))
        # LAYERED | TRANSPARENT (clique atravessa) | TOPMOST | TOOLWINDOW (fora da barra) | NOACTIVATE (nunca pega foco)
        s.hwnd = u32.CreateWindowExW(0x00080000 | 0x00000020 | 0x00000008 | 0x00000080 | 0x08000000, "JarvisIlha", "Jarvis", 0x80000000, s.pos.x, 0, s.W, s.H, None, None, inst, None)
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
            return w, (56 if sub else 34) * k, tw
        if e in ("resposta", "erro"):
            lv = MAXW - 2 * P - D - V; tw, th = s._mede(s.dado, 10.5, False)
            if tw <= lv: return max(s.MIN * k, 2 * P + D + V + tw), 38 * k, tw
            th2 = min(s._mede(s.dado, 10.5, False, lv)[1], th * 2)  # no máximo 2 linhas
            return MAXW, th2 + 22 * k, lv
        if e == "entendi":
            lv = MAXW - 2 * P; tw, th = s._mede(s.dado, 10.5, False); lw = s._mede("Você disse", 8.5, False)[0]
            if max(tw, lw) <= lv: return max(s.MIN * k, 2 * P + max(tw, lw)), 56 * k, max(tw, lw)
            th2 = min(s._mede(s.dado, 10.5, False, lv)[1], th * 2)
            return MAXW, th2 + 38 * k, lv
        return 0.0, 0.0, 0.0

    def _alvo(s):
        k, e = s.k, s.estado
        if e in ("online", "resposta", "erro", "entendi"): return s._layout()[:2]
        if e == "ouvindo": return 240 * k, 36 * k
        if e == "musica_expandida": return 380 * k, 112 * k
        if e == "musica": return 260 * k, 32 * k
        return 0.0, 0.0

    def _tique(s):
        agora = time.time()
        while not s.q.empty():
            ev, dado = s.q.get_nowait()
            if ev == "ocioso":
                if s.estado not in ("oculto", "musica"): s.ate = agora + dado
                continue
            if s.em_jogo() and not s.mostrar_em_jogo: continue  # jogo em tela cheia: fica quieta
            if ev == "musica_nova":
                if s.estado in ("oculto", "musica"): s.estado, s.ate, s.t0 = "musica_expandida", agora + 4, agora
                continue
            s.estado, s.dado, s.t0 = ev, dado, agora
            s.ate = (agora + (6 if dado else 2.5)) if ev == "online" else 0.0  # só a abertura some sozinha; o resto espera o "ocioso"
        if s.ate and agora >= s.ate: s.estado, s.ate = ("musica" if s.musica and s.musica_sempre else "oculto"), 0.0
        if s.estado == "musica" and not s.musica: s.estado = "oculto"
        if s.estado == "oculto" and s.musica and s.musica_sempre and not s.em_jogo(): s.estado = "musica"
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
        anima = s.estado in ("ouvindo", "musica", "musica_expandida")
        if not parado or anima or s.estado != getattr(s, "_ultimo", None) or s.dado != getattr(s, "_ultimo_dado", None):
            s._desenha(tw, th); s._ultimo, s._ultimo_dado = s.estado, s.dado
        s._mostra(True)
        s._timer(1000 / 60 if (not parado or anima) else 100)  # 60 quadros/s enquanto mexe; parado (texto): não redesenha

    # ---------- desenho (bordas lisas) ----------
    def _fonte(s, tam, negrito=False):
        chave = (tam, negrito)
        if chave not in s.fontes: s.fontes[chave] = g32.CreateFontW(-int(tam * s.k * 96 / 72), 0, 0, 0, 600 if negrito else 400, 0, 0, 0, 1, 0, 0, 4, 0, FONTE)  # 4 = ANTIALIASED_QUALITY
        return s.fontes[chave]

    def _desenha(s, tw, th):
        k = s.k; px = s.px; px[:] = 0
        cx = s.W / 2; w, h = max(s.w, 0), max(s.h, 0); e = 9 * k; x0, x1 = cx - w / 2, cx + w / 2
        bx0, bx1, by1 = max(0, int(x0 - e - 2)), min(s.W, int(x1 + e + 3)), min(s.H, int(h + 3))
        if bx1 <= bx0 or by1 <= 1: s._envia(); return
        X, Y = s.X[:by1, bx0:bx1], s.Y[:by1, bx0:bx1]
        r = min(h / 2, 18 * k)
        A = s._rret(X, Y, x0, -40 * k, x1, h, r)  # corpo: topo fora da tela, só os cantos de baixo arredondados
        for borda, lado in ((x0, -1), (x1, 1)):  # orelhinhas: canto côncavo ligando o notch à borda de cima
            ccx = borda + lado * e; dentro = ((X - borda) * lado >= 0) & ((X - ccx) * lado <= 0) & (Y <= e)
            A = np.maximum(A, np.where(dentro, np.clip(np.hypot(X - ccx, Y - e) - e + 0.5, 0, 1), 0))
        C = np.zeros(A.shape + (3,), np.float32)  # cor pré-multiplicada; o notch é preto
        s.camada = (X, Y, C, A, bx0, by1)
        if w >= tw * 0.9 and h >= th * 0.82: s._conteudo(x0, x1, h)  # conteúdo só quando já abriu quase tudo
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

    def _pinta(s, a, cor):
        X, Y, C, A, bx0, by1 = s.camada; c = np.array(cor, np.float32) / 255
        C[:] = c * a[..., None] + C * (1 - a[..., None]); A[:] = a + A * (1 - a)

    def _circ(s, cx, cy, r, cor):
        X, Y = s.camada[0], s.camada[1]; s._pinta(np.clip(r - np.hypot(X - cx, Y - cy) + 0.5, 0, 1), cor)

    def _ret(s, x0, y0, x1, y1, r, cor):
        X, Y = s.camada[0], s.camada[1]; s._pinta(s._rret(X, Y, x0, y0, x1, y1, r), cor)

    def _texto(s, itens):
        """itens: (texto, x0, y0, x1, y1, tam, negrito, cor, flags). Desenha branco no buffer de texto e usa como máscara (suavizado pelo Windows)."""
        por_cor = {}
        for it in itens: por_cor.setdefault(it[7], []).append(it)
        for cor, lista in por_cor.items():
            s.pxt[:] = 0; g32.SetTextColor(s.dct, 0x00FFFFFF)
            for txt, x0, y0, x1, y1, tam, neg, _, flags in lista:
                g32.SelectObject(s.dct, s._fonte(tam, neg)); rc = W.RECT(int(x0), int(y0), int(x1), int(y1)); u32.DrawTextW(s.dct, txt, -1, ctypes.byref(rc), flags)
            g32.GdiFlush(); bx0, by1 = s.camada[4], s.camada[5]
            s._pinta(s.pxt[:by1, bx0:bx0 + s.camada[0].shape[1], 1].astype(np.float32) / 255, cor)

    def _onda(s, x, meio, cor, t, n=4):
        k = s.k
        for i in range(n):
            a = 0.5 + 0.5 * math.sin(t * 8 + i * 1.4); bh = (5 + 12 * a) * k
            s._ret(x + i * 5 * k, meio - bh / 2, x + i * 5 * k + 3 * k, meio + bh / 2, 1.5 * k, cor)

    def _capa(s, x, y, lado, titulo):
        cor = CAPAS[zlib.crc32((titulo or "").encode()) % len(CAPAS)]; s._ret(x, y, x + lado, y + lado, lado * 0.2, cor)
        return cor

    def _conteudo(s, x0, x1, h):
        k = s.k; t = time.time() - s.t0; meio = h / 2; e = s.estado
        UMA, MEIO_V, DIR, QUEBRA, RET = 0x20 | 0x8000, 0x04, 0x02, 0x10, 0x8000 | 0x2000  # SINGLELINE|END_ELLIPSIS, VCENTER, RIGHT, WORDBREAK, END_ELLIPSIS|EDITCONTROL
        P, D, V = s.PAD * k, s.PONTO * k, s.VAO * k; CENTRO = 0x01
        if e in ("online", "resposta", "erro"):
            _, _, tw = s._layout(); esq = (x0 + x1) / 2 - (D + V + tw) / 2  # grupo ponto + texto centralizado
            tx0, tx1 = esq + D + V, esq + D + V + tw + 2
        if e == "online":
            cor = VERDE if not s.dado else AMARELO; y1 = 17 * k if s.dado else meio
            s._circ(esq + D / 2, y1, D / 2 + 0.5 * k, cor)
            itens = [("Jarvis online", tx0, y1 - 11 * k, tx1, y1 + 11 * k, 10.5, True, BRANCO, UMA | MEIO_V)]
            if s.dado: itens.append((" · ".join(s.dado), tx0, 29 * k, tx1, 47 * k, 8.5, False, CINZA, UMA | MEIO_V))
            s._texto(itens)
        elif e == "ouvindo":
            raio = (5.5 + 1.8 * math.sin(t * 6)) * k; s._circ(x0 + 25 * k, meio, raio, CIANO)
            s._texto([("Ouvindo", x0, 0, x1, h, 10.5, True, BRANCO, UMA | MEIO_V | 0x01)])  # 0x01 = centro
            alvo = min(1.0, s.nivel_mic * 14)
            for i in range(5):
                s.barras[i] += ((alvo * (0.55 + 0.45 * math.sin(t * 9 + i * 1.3))) - s.barras[i]) * 0.5
                bx = x1 - (21 + (4 - i) * 6) * k; bh = (5 + 15 * s.barras[i]) * k  # mesmo respiro dos dois lados
                s._ret(bx, meio - bh / 2, bx + 3 * k, meio + bh / 2, 1.5 * k, CIANO)
        elif e == "entendi":
            s._texto([("Você disse", x0 + P, 10 * k, x1 - P, 26 * k, 8.5, False, CINZA, UMA | CENTRO),
                      (s.dado, x0 + P, 28 * k, x1 - P, h - 6 * k, 10.5, False, BRANCO, QUEBRA | RET | CENTRO)])
        elif e in ("resposta", "erro"):
            uma = h < 50 * k; s._circ(esq + D / 2, meio if uma else 21 * k, D / 2, VERDE if e == "resposta" else VERMELHO)
            s._texto([(s.dado, tx0, 0 if uma else 11 * k, tx1, h if uma else h - 9 * k, 10.5, False, BRANCO, (UMA | MEIO_V) if uma else (QUEBRA | RET))])
        elif e == "musica" and s.musica:
            lado = 20 * k; cor = s._capa(x0 + 12 * k, meio - lado / 2, lado, s.musica.get("titulo"))
            s._texto([("♪", x0 + 12 * k, meio - lado / 2, x0 + 12 * k + lado, meio + lado / 2, 8, True, BRANCO, UMA | MEIO_V | 0x01)])
            s._onda(x1 - 34 * k, meio, cor, t)
        elif e == "musica_expandida" and s.musica:
            m = s.musica; lado = 52 * k; cor = s._capa(x0 + 18 * k, 12 * k, lado, m.get("titulo"))
            s._texto([("♪", x0 + 18 * k, 12 * k, x0 + 18 * k + lado, 12 * k + lado, 18, True, BRANCO, UMA | MEIO_V | 0x01),
                      (m.get("titulo", ""), x0 + 82 * k, 16 * k, x1 - 60 * k, 36 * k, 10.5, True, BRANCO, UMA),
                      (m.get("artista", ""), x0 + 82 * k, 37 * k, x1 - 60 * k, 55 * k, 8.5, False, CINZA, UMA)])
            s._onda(x1 - 44 * k, 36 * k, cor, t)
            pos, fim = m.get("pos") or 0, m.get("fim") or 0
            if fim > 0:
                p = min(1.0, (pos + t) / fim); yb = 86 * k; xa, xb = x0 + 52 * k, x1 - 52 * k
                s._ret(xa, yb - 2 * k, xb, yb + 2 * k, 2 * k, (58, 58, 60)); s._ret(xa, yb - 2 * k, xa + max(4 * k, (xb - xa) * p), yb + 2 * k, 2 * k, BRANCO)
                agora = int(pos + t)
                s._texto([(f"{agora // 60}:{agora % 60:02d}", x0 + 14 * k, yb - 8 * k, xa - 6 * k, yb + 8 * k, 8, False, CINZA, UMA | MEIO_V | DIR),
                          (f"{int(fim) // 60}:{int(fim) % 60:02d}", xb + 6 * k, yb - 8 * k, x1 - 10 * k, yb + 8 * k, 8, False, CINZA, UMA | MEIO_V)])
