"""Núcleo do Jarvis: esfera de rede neural flutuando na área de trabalho (fundo transparente), que reage ao que ele está fazendo.
- parado: respira devagar, ciano;  ouvindo: ondula com o volume REAL do microfone;  pensando: âmbar, gira rápido, com anéis;
- falando: pulsa com o volume REAL da voz que está tocando;  erro: treme em vermelho.
Desenho por software (numpy), sem GPU. Só existe enquanto está aberta: fechada, não gasta nada. 60 quadros/s fixos.
Arrasta com o mouse; duplo clique ou clique direito fecha. Abre por "Ei Jarvis, mostra o núcleo" ou pelo botão do launcher."""
import ctypes, math, threading, time
from ctypes import wintypes as W
import numpy as np
import ilha as I  # reaproveita as definições do Windows (janela em camadas) da ilha

ESTADOS = {  # cor, giro (rad/s), ondulação, linhas, raio relativo, anéis, tremor
    "parado":   ((63, 215, 255), 0.15, 0.02, 0.55, 0.86, 0.0, 0.0),
    "ouvindo":  ((63, 215, 255), 0.35, 0.05, 0.75, 0.86, 0.25, 0.0),
    "pensando": ((255, 181, 71), 1.60, 0.05, 0.90, 0.80, 1.0, 0.0),
    "falando":  ((120, 230, 255), 0.45, 0.03, 0.80, 0.90, 0.35, 0.0),
    "erro":     ((255, 90, 95), 0.25, 0.02, 0.60, 0.84, 0.0, 1.0),
}

class Nucleo:
    def __init__(s, tamanho=1.0):
        s.tamanho = tamanho; s.aberto = False; s.hwnd = None; s.estado = "parado"; s.ate = 0.0; s.mic = 0.0; s.env = None
        s._acorda = threading.Event(); s._pronta = threading.Event()

    # ---------- eventos (mesmos nomes da ilha: o Jarvis manda pros dois) ----------
    def ouvindo(s, *_a): s._muda("ouvindo")
    def nivel(s, v, *_a): s.mic = float(v)
    def entendi(s, *_a): s._muda("pensando")
    def resposta(s, *_a, **_k):
        if s.estado != "falando": s._muda("falando", 1.6)  # resposta só na tela (sem voz): um pulso curto
    def erro(s, *_a, **_k): s._muda("erro", 2.5)
    def ocioso(s, depois=2.5, *_a): s.ate = time.time() + depois if s.estado != "parado" else 0.0
    def online(s, *_a, **_k): pass
    def mudo(s, *_a): pass
    def fala(s, audio, taxa):
        """Volume da fala, quadro a quadro (30/s), pra esfera pulsar com cada sílaba."""
        n = max(1, int(taxa / 30)); a = np.asarray(audio, np.float32); q = len(a) // n
        if q == 0: return
        rms = np.sqrt((a[:q * n].reshape(q, n) ** 2).mean(1)); rms /= (np.percentile(rms, 95) + 1e-6)
        s.env = (time.time(), np.clip(rms, 0, 1.3)); s._muda("falando", q / 30 + 0.4)
    def _muda(s, e, dura=0.0): s.estado = e; s.ate = time.time() + dura if dura else 0.0

    # ---------- abrir e fechar ----------
    def abrir(s):
        if not s.hwnd: threading.Thread(target=s._rodar, daemon=True, name="nucleo").start(); s._pronta.wait(5)
        s.aberto = True; I.u32.ShowWindow(s.hwnd, 4); s._acorda.set(); return "Mostrando o núcleo."
    def fechar(s):
        s.aberto = False
        if s.hwnd: I.u32.ShowWindow(s.hwnd, 0)
        return "Núcleo fechado."
    def alternar(s): return s.fechar() if s.aberto else s.abrir()

    # ---------- janela ----------
    def _rodar(s):
        try: k = I.u32.GetDpiForSystem() / 96
        except AttributeError: k = 1.0
        S = s.S = int(460 * k * s.tamanho) // 4 * 4
        s._proc = I.WNDPROC(s._wndproc); inst = I.k32.GetModuleHandleW(None)
        wc = I.WNDCLASSEXW(ctypes.sizeof(I.WNDCLASSEXW), 0x0008, s._proc, 0, 0, inst, None, None, None, None, "JarvisNucleo", None); I.u32.RegisterClassExW(ctypes.byref(wc))  # CS_DBLCLKS
        larg, alt = I.u32.GetSystemMetrics(0), I.u32.GetSystemMetrics(1); s.pos = W.POINT((larg - S) // 2, (alt - S) // 2)
        # LAYERED | TOPMOST | TOOLWINDOW (fora da barra de tarefas) | NOACTIVATE: não rouba o foco do jogo/app
        s.hwnd = I.u32.CreateWindowExW(0x00080000 | 0x00000008 | 0x00000080 | 0x08000000, "JarvisNucleo", "Núcleo do Jarvis", 0x80000000, s.pos.x, s.pos.y, S, S, None, None, inst, None)
        s.tela = I.u32.GetDC(None); s.dc = I.g32.CreateCompatibleDC(s.tela); s.bmp, s.px = I._dib(s.tela, S, S); I.g32.SelectObject(s.dc, s.bmp)
        s._prepara(); s._pronta.set()
        threading.Thread(target=s._relogio, daemon=True, name="nucleo-relogio").start()
        msg = I.MSG()
        while I.u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0: I.u32.TranslateMessage(ctypes.byref(msg)); I.u32.DispatchMessageW(ctypes.byref(msg))

    def _wndproc(s, hwnd, m, wp, lp):
        if m == 0x8002:
            try: s._quadro()
            except Exception as e: print("[nucleo]", repr(e))
            return 0
        if m == 0x0084: return 2  # WM_NCHITTEST -> HTCAPTION: arrasta a esfera de qualquer ponto
        if m in (0x00A3, 0x00A5): s.fechar(); return 0  # duplo clique / clique direito: fecha
        if m == 0x0003: s.pos = W.POINT(ctypes.c_short(lp & 0xFFFF).value, ctypes.c_short((lp >> 16) & 0xFFFF).value); return 0  # WM_MOVE
        if m == 0x0021: return 3  # não ativa ao clicar
        return I.u32.DefWindowProcW(hwnd, m, wp, lp)

    def _relogio(s):
        prox = time.perf_counter()
        while True:
            if not s.aberto: s._acorda.wait(); s._acorda.clear(); prox = time.perf_counter()
            I.u32.PostMessageW(s.hwnd, 0x8002, 0, 0); prox += 1 / 60  # 60 quadros/s fixos
            espera = prox - time.perf_counter()
            if espera > 0: time.sleep(espera)
            else: prox = time.perf_counter()

    # ---------- esfera ----------
    def _prepara(s):
        N = 520; i = np.arange(N); y = 1 - i / (N - 1) * 2; r = np.sqrt(1 - y * y); a = math.pi * (3 - math.sqrt(5)) * i
        s.P = np.stack([np.cos(a) * r, y, np.sin(a) * r], 1).astype(np.float32)
        d = ((s.P[:, None, :] - s.P[None, :, :]) ** 2).sum(-1); np.fill_diagonal(d, 9)
        viz = np.argsort(d, 1)[:, :2]; pares = {tuple(sorted((a, b))) for a in range(N) for b in viz[a]}
        s.A, s.B = np.array([p[0] for p in pares]), np.array([p[1] for p in pares])
        s.T = np.linspace(0, 1, 14, dtype=np.float32)[None, :, None]  # amostras por linha (linha contínua, não pontilhada)
        S = s.S; Y, X = np.mgrid[0:S, 0:S].astype(np.float32); s.R2 = np.hypot(X - S / 2, Y - S / 2) / (S / 2)
        s.rastro = np.zeros((S, S), np.float32); s._tmp = np.zeros((S, S), np.float32); s.cur = None; s.ang = 0.0; s.t0 = time.perf_counter(); s.ultimo = s.t0; s.fala_v = 0.0; s.mic_v = 0.0

    def _quadro(s):
        agora = time.perf_counter(); dt = min(0.1, agora - s.ultimo); s.ultimo = agora; t = agora - s.t0
        if s.ate and time.time() > s.ate: s.estado, s.ate = "parado", 0.0
        alvo = ESTADOS.get(s.estado, ESTADOS["parado"]); vet = np.array([*alvo[0], *alvo[1:]], np.float32)
        if s.cur is None: s.cur = vet
        else:
            k = np.full(len(vet), 1 - 0.03 ** dt, np.float32); k[:3] = 1 - 0.0005 ** dt  # cor troca rápido (ciano -> âmbar sem passar por um verde no meio)
            s.cur = s.cur + (vet - s.cur) * k
        cor, gira, onda, linhas, raio, aneis, tremor = s.cur[:3], *s.cur[3:]
        # volume real: microfone (ouvindo) e voz (falando)
        s.mic_v += ((min(1.0, s.mic * 14) if s.estado == "ouvindo" else 0.0) - s.mic_v) * 0.35
        f = 0.0
        if s.env and s.estado == "falando":
            i = int((time.time() - s.env[0]) * 30); f = float(s.env[1][i]) if 0 <= i < len(s.env[1]) else 0.0
        s.fala_v += (f - s.fala_v) * 0.45
        s.ang += gira * dt; S = s.S; R = S / 2 * raio * 0.78 * (1 + 0.03 * math.sin(t * 1.3) + 0.10 * s.fala_v + 0.07 * s.mic_v)
        P = s.P; ond = 1 + onda * np.sin(P[:, 0] * 6 + t * 3) * np.cos(P[:, 1] * 5 - t * 2) + 0.07 * s.mic_v * np.sin(P[:, 1] * 9 + t * 14)
        if tremor > 0.02: ond = ond + (np.random.random(len(P)).astype(np.float32) - 0.5) * 0.06 * tremor
        Q = P * ond[:, None]; ca, sa, cb, sb = math.cos(s.ang), math.sin(s.ang), math.cos(0.35), math.sin(0.35)
        x1 = Q[:, 0] * ca + Q[:, 2] * sa; z1 = -Q[:, 0] * sa + Q[:, 2] * ca; y1 = Q[:, 1] * cb - z1 * sb; z2 = Q[:, 1] * sb + z1 * cb
        esc = 600 / (600 - z2 * R * 0.9); V = np.stack([S / 2 + x1 * R * esc, S / 2 + y1 * R * esc, z2], 1)
        # linhas (amostradas) + pontos + anéis, somados num mapa de brilho
        a, b = V[s.A][:, None, :], V[s.B][:, None, :]; L = (a + (b - a) * s.T).reshape(-1, 3)
        pw = np.concatenate([linhas * 0.15 * (0.35 + 0.65 * (L[:, 2] + 1) / 2), 0.55 * (0.3 + 0.7 * (V[:, 2] + 1) / 2)])
        xy = np.concatenate([L[:, :2], V[:, :2]])
        if aneis > 0.02:
            th = np.linspace(0, 2 * math.pi, 220, endpoint=False, dtype=np.float32); extra = []
            for n in range(3):
                rx, ry, rot = R * (1.25 + n * 0.14), R * (0.32 + n * 0.1), s.ang * (-1.3 if n % 2 else 1) + n
                ex, ey = rx * np.cos(th), ry * np.sin(th); extra.append(np.stack([S / 2 + ex * math.cos(rot) - ey * math.sin(rot), S / 2 + ex * math.sin(rot) + ey * math.cos(rot)], 1))
            ext = np.concatenate(extra); xy = np.concatenate([xy, ext]); pw = np.concatenate([pw, np.full(len(ext), 0.22 * aneis, np.float32)])
        xi, yi = np.clip(xy[:, 0].astype(np.int32), 0, S - 1), np.clip(xy[:, 1].astype(np.int32), 0, S - 1)
        mapa = np.bincount(yi * S + xi, weights=pw.astype(np.float64), minlength=S * S).reshape(S, S).astype(np.float32)
        s.rastro *= 0.45 ** (dt * 30); s.rastro += mapa * min(1.0, dt * 30)  # rastro e brilho pelo TEMPO (não pelo nº de quadros): igual a 30 ou 60 quadros/s
        brilho = s._brilho(s.rastro)
        chave = round(raio * 200)  # brilho do centro: o formato só muda com o raio (devagar); guarda e só escala
        if getattr(s, "_nuc", (None,))[0] != chave: s._nuc = (chave, (np.clip(1 - s.R2 / max(0.05, raio * 0.62), 0, 1) ** 2).astype(np.float32))
        brilho += s._nuc[1] * (0.22 + 0.45 * s.fala_v + 0.25 * s.mic_v)
        np.multiply(brilho, -2.6, out=brilho); np.exp(brilho, out=brilho); np.subtract(1.0, brilho, out=brilho); brilho *= 255  # 1 - e^(-x): satura suave
        c = cor / 255; out = s.px
        for canal, v in ((0, c[2]), (1, c[1]), (2, c[0]), (3, max(c))): np.multiply(brilho, v, out=s._tmp); out[..., canal] = s._tmp
        bf = I.BLENDFUNCTION(0, 0, 255, 1)
        I.u32.UpdateLayeredWindow(s.hwnd, s.tela, ctypes.byref(s.pos), ctypes.byref(W.SIZE(S, S)), s.dc, ctypes.byref(W.POINT(0, 0)), 0, ctypes.byref(bf), 2)

    @staticmethod
    def _brilho(r):
        """rastro + brilho suave (borrado a 1/2 e a 1/4 da resolução), sem ampliar cópias: soma por "broadcast"."""
        S = r.shape[0]; h, q = S // 2, S // 4
        r2 = (r[0::2, 0::2] + r[1::2, 0::2] + r[0::2, 1::2] + r[1::2, 1::2]) * 0.25
        r4 = (r2[0::2, 0::2] + r2[1::2, 0::2] + r2[0::2, 1::2] + r2[1::2, 1::2]) * 0.25
        def caixa(p):
            for _ in range(2):
                p = (np.roll(p, 1, 0) + p + np.roll(p, -1, 0)) * (1 / 3); p = (np.roll(p, 1, 1) + p + np.roll(p, -1, 1)) * (1 / 3)
            return p
        def amplia(p):  # dobra a resolução misturando vizinhos (bilinear): sem quadradinhos
            v = (p + np.roll(p, -1, 0)) * 0.5; a = np.stack([p, (p + np.roll(p, -1, 1)) * 0.5], -1); b = np.stack([v, (v + np.roll(v, -1, 1)) * 0.5], -1)
            return np.stack([a, b], 1).reshape(p.shape[0] * 2, p.shape[1] * 2)
        return r + amplia(caixa(r2) * 0.9 + amplia(caixa(r4) * 3.2))

    @staticmethod
    def _borra(m, f):
        """Brilho suave: reduz por f, borra (caixa 3x3 duas vezes) e amplia de volta."""
        if f > 1: S = m.shape[0]; p = m.reshape(S // f, f, S // f, f).mean((1, 3))
        else: p = m
        for _ in range(2):
            p = (np.roll(p, 1, 0) + p + np.roll(p, -1, 0)) / 3; p = (np.roll(p, 1, 1) + p + np.roll(p, -1, 1)) / 3
        return np.repeat(np.repeat(p, f, 0), f, 1) if f > 1 else p
