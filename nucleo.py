"""Núcleo do Jarvis (versão 2): esfera de rede neural em 3D com um núcleo de energia, flutuando na área de trabalho (fundo transparente).
Casca de 640 neurônios ligados, duas órbitas com faíscas e um anel de 72 barras que reage ao som.
- parado: respira devagar, ciano;  ouvindo: a casca ondula com o volume REAL do microfone;  pensando: âmbar, gira rápido, raios do centro até a casca;
- falando: ondas de choque a cada sílaba da voz que está tocando;  erro: vermelho, treme e falha.
Desenho por software (numpy), sem GPU. Só existe enquanto está aberta: fechada, não gasta nada. 60 quadros/s fixos.
Arrasta com o mouse; duplo clique ou clique direito fecha. Abre por "Ei Jarvis, mostra o núcleo" ou pelo botão do launcher."""
import ctypes, math, threading, time
from ctypes import wintypes as W
import numpy as np
import ilha as I  # reaproveita as definições do Windows (janela em camadas) da ilha

ESTADOS = {  # cor, giro (rad/s), ondulação com a voz, brilho do núcleo, raios (pensando), tremor (erro)
    "parado":   ((34, 211, 238), 0.12, 0.0, 0.10, 0.0, 0.0),
    "ouvindo":  ((56, 232, 255), 0.22, 1.0, 0.20, 0.0, 0.0),
    "pensando": ((255, 181, 71), 0.90, 0.3, 0.35, 1.0, 0.0),
    "falando":  ((165, 243, 252), 0.30, 1.0, 0.20, 0.0, 0.0),
    "erro":     ((255, 90, 90), 0.05, 0.0, 0.10, 0.0, 1.0),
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
    def ocioso(s, depois=2.5, *_a): s.ate = time.time() + depois if s.estado != "parado" else 0.0; s._anota()
    def online(s, *_a, **_k): pass
    def mudo(s, *_a): pass
    def fala(s, audio, taxa):
        """Volume da fala, quadro a quadro (30/s), pra esfera pulsar com cada sílaba."""
        n = max(1, int(taxa / 30)); a = np.asarray(audio, np.float32); q = len(a) // n
        if q == 0: return
        rms = np.sqrt((a[:q * n].reshape(q, n) ** 2).mean(1)); rms /= (np.percentile(rms, 95) + 1e-6)
        s.env = (time.time(), np.clip(rms, 0, 1.3)); s._muda("falando", q / 30 + 0.4)
    def _muda(s, e, dura=0.0): s.estado = e; s.ate = time.time() + dura if dura else 0.0; s._anota()
    ARQ = [None]  # dados/nucleo_estado.txt: o launcher desenha o núcleo dele com o estado de verdade
    def _anota(s):
        if not Nucleo.ARQ[0]: return
        try: Nucleo.ARQ[0].write_text(f"{s.estado} {s.ate:.1f}", "ascii")
        except OSError: pass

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
        N = 640; i = np.arange(N); y = 1 - i / (N - 1) * 2; r = np.sqrt(1 - y * y); a = math.pi * (3 - math.sqrt(5)) * i
        s.P = np.stack([np.cos(a) * r, y, np.sin(a) * r], 1).astype(np.float32); s.fase = np.random.random(N).astype(np.float32) * 6.283
        d = ((s.P[:, None, :] - s.P[None, :, :]) ** 2).sum(-1); np.fill_diagonal(d, 9)
        viz = np.argsort(d, 1)[:, :3]; pares = {tuple(sorted((a, int(b)))) for a in range(N) for b in viz[a] if d[a, b] < 0.022}
        s.A, s.B = np.array([p[0] for p in pares]), np.array([p[1] for p in pares])
        s.T = np.linspace(0, 1, 10, dtype=np.float32)[None, :, None]  # amostras por ligação
        S = s.S; Y, X = np.mgrid[0:S, 0:S].astype(np.float32); s.D = np.hypot(X - S / 2, Y - S / 2); s.R2 = s.D / (S / 2); s.borda = np.clip((1 - s.R2) * 5, 0, 1).astype(np.float32)
        s.barras = np.zeros(72, np.float32); s.ang_b = np.linspace(0, 2 * math.pi, 72, endpoint=False).astype(np.float32)
        s.th = np.linspace(0, 2 * math.pi, 200, endpoint=False).astype(np.float32); s.u_barra = np.linspace(0, 1, 18, dtype=np.float32)
        s.raios = []; s.ondas = []; s.ult_silaba = 0.0
        s.rastro = np.zeros((S, S), np.float32); s._tmp = np.zeros((S, S), np.float32); s.cur = None; s.ang = 0.0; s.t0 = time.perf_counter(); s.ultimo = s.t0; s.fala_v = 0.0; s.mic_v = 0.0

    def _quadro(s):
        agora = time.perf_counter(); dt = min(0.1, agora - s.ultimo); s.ultimo = agora; t = agora - s.t0; q = dt * 60  # q: quantos quadros de 60/s se passaram
        if s.ate and time.time() > s.ate: s.estado, s.ate = "parado", 0.0
        alvo = ESTADOS.get(s.estado, ESTADOS["parado"]); vet = np.array([*alvo[0], *alvo[1:]], np.float32)
        if s.cur is None: s.cur = vet
        else:
            k = np.full(len(vet), 1 - 0.03 ** dt, np.float32); k[:3] = 1 - 0.0005 ** dt  # cor troca rápido (ciano -> âmbar sem passar por um verde no meio)
            s.cur = s.cur + (vet - s.cur) * k
        cor, gira, onda, nucleo, raios, tremor = s.cur[:3], *s.cur[3:]
        # volume real: microfone (ouvindo) e voz (falando)
        s.mic_v += ((min(1.0, s.mic * 14) if s.estado == "ouvindo" else 0.0) - s.mic_v) * 0.35
        f = 0.0
        if s.env and s.estado == "falando":
            i = int((time.time() - s.env[0]) * 30); f = float(s.env[1][i]) if 0 <= i < len(s.env[1]) else 0.0
        s.fala_v += (f - s.fala_v) * 0.45
        nv = max(s.mic_v, s.fala_v) if s.estado in ("ouvindo", "falando") else 0.35 * raios + 0.08 + 0.06 * math.sin(t * 1.3)
        S = s.S; C = S / 2; sc = S / 600; s.ang += gira * dt
        R = 170 * sc * (1 + (0.025 * math.sin(t * 1.4) if s.estado == "parado" else 0.05 * nv))
        xs, ys, ws = [], [], []
        def poe(x, y, w): xs.append(np.asarray(x, np.float32).ravel()); ys.append(np.asarray(y, np.float32).ravel()); ws.append(np.broadcast_to(np.asarray(w, np.float32), np.shape(x)).ravel())
        # anel de barras que reage ao som
        alvo_b = nv * (0.35 + 0.65 * np.abs(np.sin(np.arange(72) * 0.7 + t * 4 + np.sin(np.arange(72)) * 3)))
        s.barras += (alvo_b - s.barras) * min(1.0, 0.25 * q)
        ab = s.ang_b + t * 0.15; r0 = R + 46 * sc; r1 = r0 + (6 + s.barras * 46) * sc
        rr = r0 + (r1 - r0)[:, None] * s.u_barra[None, :]
        poe(C + np.cos(ab)[:, None] * rr, C + np.sin(ab)[:, None] * rr, np.repeat((0.025 + s.barras * 0.11)[:, None], len(s.u_barra), 1))
        # casca 3D: ondula com a voz, gira, com profundidade
        P = s.P; ond = 1 + onda * 0.09 * nv * np.sin(P[:, 1] * 9 + t * 7 + s.fase) + raios * 0.03 * np.sin(s.fase + t * 5)
        Q = P * ond[:, None]; ay, ax = s.ang, 0.42 + 0.12 * math.sin(t * 0.3); cy, sy, cx, sx = math.cos(ay), math.sin(ay), math.cos(ax), math.sin(ax)
        x1 = Q[:, 0] * cy + Q[:, 2] * sy; z1 = -Q[:, 0] * sy + Q[:, 2] * cy; y1 = Q[:, 1] * cx - z1 * sx; z2 = Q[:, 1] * sx + z1 * cx
        fz = 1 / (1.9 - z2 * 0.55); V = np.stack([C + x1 * R * fz * 1.25, C + y1 * R * fz * 1.25, np.clip((z2 + 1) / 2, 0, 1)], 1)
        a, b = V[s.A][:, None, :], V[s.B][:, None, :]; L = (a + (b - a) * s.T).reshape(-1, 3)
        poe(L[:, 0], L[:, 1], 0.02 + 0.10 * L[:, 2] ** 2)
        poe(V[:, 0], V[:, 1], 0.10 + 0.62 * V[:, 2] ** 1.5)
        # duas órbitas com uma faísca cada
        for n in range(2):
            inc, raio_o, vel = (1.1, R * 0.92, 1.4) if n else (-0.55, R * 1.12, -0.9)
            rot = inc + t * 0.05; ex, ey = raio_o * np.cos(s.th), raio_o * 0.32 * np.sin(s.th); cr, sr = math.cos(rot), math.sin(rot)
            poe(C + ex * cr - ey * sr, C + ex * sr + ey * cr, 0.05)
            fa = t * vel * (1 + gira); fx, fy = raio_o * math.cos(fa), raio_o * 0.32 * math.sin(fa)
            px_, py_ = C + fx * cr - fy * sr, C + fx * sr + fy * cr; d_ = np.array([0, 1.5, -1.5, 0, 0], np.float32) * sc * 2
            poe(px_ + d_, py_ + np.array([0, 0, 0, 1.5, -1.5], np.float32) * sc * 2, np.array([3.0, 1.2, 1.2, 1.2, 1.2], np.float32))  # faísca: um ponto quente e uma cruz em volta
        # raios do centro até a casca (pensando)
        if raios > 0.5 and np.random.random() < 0.18 * q: s.raios.append([int(np.random.randint(len(P))), 1.0])
        for r_ in s.raios: r_[1] -= 0.06 * q
        s.raios = [r_ for r_ in s.raios if r_[1] > 0]
        for alvo_r, vida in s.raios:
            u = np.linspace(0, 1, 36, dtype=np.float32); tremido = (np.random.random((2, 36)).astype(np.float32) - 0.5) * 14 * sc * (1 - u)
            poe(C + (V[alvo_r, 0] - C) * u + tremido[0], C + (V[alvo_r, 1] - C) * u + tremido[1], 0.55 * vida)
        # ondas de choque a cada sílaba (falando)
        if s.estado == "falando" and nv > 0.55 and t - s.ult_silaba > 0.22: s.ondas.append(0.0); s.ult_silaba = t
        s.ondas = [o + 0.018 * q for o in s.ondas if o + 0.018 * q < 1]
        for o in s.ondas:
            ro = R * (0.4 + o * 1.3); poe(C + ro * np.cos(s.th * 1.5), C + ro * np.sin(s.th * 1.5), 0.16 * (1 - o))
        xy_x, xy_y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
        xi, yi = np.clip(xy_x.astype(np.int32), 0, S - 1), np.clip(xy_y.astype(np.int32), 0, S - 1)
        mapa = np.bincount(yi * S + xi, weights=w.astype(np.float64), minlength=S * S).reshape(S, S).astype(np.float32)
        s.rastro *= 0.45 ** (dt * 30); s.rastro += mapa * min(1.0, dt * 30)  # rastro e brilho pelo TEMPO (não pelo nº de quadros)
        brilho = s._brilho(s.rastro, 0.45, 1.1)  # brilho mais curto que o da versão 1: a rede fica nítida
        # núcleo de energia (branco no centro) e halo em volta
        rn = (34 + nv * 26 + (4 * math.sin(t * 1.4) if s.estado == "parado" else 0)) * sc
        brilho += np.exp(-(s.D / (rn * 0.5)) ** 2) * (1.9 + 1.2 * nucleo) + np.exp(-(s.D / (rn * 1.8)) ** 2) * 0.32 + np.exp(-(s.D / (S * 0.3)) ** 2) * (0.04 + 0.12 * nv)
        brilho *= s.borda  # tudo some antes da borda da janela: nunca aparece um quadrado tingido na área de trabalho
        # cor: satura suave na cor do estado e, onde passa do limite, esquenta pro branco (núcleo e faíscas)
        sat = 1 - np.exp(-2.2 * brilho); quente = np.clip((brilho - 1.2) * 0.45, 0, 1)
        if tremor > 0.5 and math.sin(t * 23) > 0.6:  # erro: falha, com faixas e a imagem pulando pro lado
            y0 = np.random.randint(S); sat[y0:y0 + int(6 + np.random.random() * 18)] *= 1.6
            sl = int((np.random.random() - 0.5) * 14 * sc); sat = np.roll(sat, sl, 1); quente = np.roll(quente, sl, 1)
        c = cor / 255; out = s.px; alfa = None
        for canal, v in ((0, c[2]), (1, c[1]), (2, c[0])):
            np.multiply(sat, v, out=s._tmp); s._tmp += quente * (1 - v); np.clip(s._tmp, 0, 1, out=s._tmp); s._tmp *= 255
            out[..., canal] = s._tmp; alfa = s._tmp.copy() if alfa is None else np.maximum(alfa, s._tmp, out=alfa)
        out[..., 3] = alfa  # pré-multiplicado: alfa = o canal mais forte
        bf = I.BLENDFUNCTION(0, 0, 255, 1)
        I.u32.UpdateLayeredWindow(s.hwnd, s.tela, ctypes.byref(s.pos), ctypes.byref(W.SIZE(S, S)), s.dc, ctypes.byref(W.POINT(0, 0)), 0, ctypes.byref(bf), 2)

    @staticmethod
    def _brilho(r, meio=0.9, quarto=3.2):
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
        return r + amplia(caixa(r2) * meio + amplia(caixa(r4) * quarto))

    @staticmethod
    def _borra(m, f):
        """Brilho suave: reduz por f, borra (caixa 3x3 duas vezes) e amplia de volta."""
        if f > 1: S = m.shape[0]; p = m.reshape(S // f, f, S // f, f).mean((1, 3))
        else: p = m
        for _ in range(2):
            p = (np.roll(p, 1, 0) + p + np.roll(p, -1, 0)) / 3; p = (np.roll(p, 1, 1) + p + np.roll(p, -1, 1)) / 3
        return np.repeat(np.repeat(p, f, 0), f, 1) if f > 1 else p
