"""O microfone e a caixa de som de quem está no site. O navegador grava (e ele mesmo percebe quando a pessoa parou de falar), este PC entende e responde,
e a voz do Jarvis volta pra tocar lá. O som anda em 16 mil amostras por segundo, 8 bits na curva μ (a do telefone): uma fala de 5 s dá 80 mil bytes."""
import queue, re, threading, time
import numpy as np

TAXA = 16000; _FILAS = {}; _T = threading.Lock()  # navegador -> o que ele falou e ainda não foi ouvido


def abre_mu(b):
    """bytes da curva μ -> int16"""
    x = ~np.frombuffer(b, np.uint8); e = (x >> 4) & 7; m = ((x & 15).astype(np.int32) * 8 + 132 << e) - 132; return np.where(x & 128, -m, m).astype(np.int16)
def fecha_mu(a):
    """float (-1 a 1) -> bytes da curva μ"""
    x = np.clip(np.asarray(a, np.float32) * 32767, -32635, 32635).astype(np.int32); s = np.where(x < 0, 128, 0); x = np.abs(x) + 132; e = np.clip(np.floor(np.log2(x)).astype(np.int32) - 7, 0, 7); return (~(s | e << 4 | (x >> e + 3) & 15) & 255).astype(np.uint8).tobytes()
def pra_16k(a, taxa):
    """Troca a taxa cortando o que não cabe: sem isso o agudo da voz volta como chiado."""
    a = np.asarray(a, np.float32).reshape(-1); n = len(a)
    if taxa == TAXA or not n: return a
    f = np.fft.rfft(a, n + 512); novo = int(round((n + 512) * TAXA / taxa)); g = np.zeros(novo // 2 + 1, f.dtype); k = min(len(f), len(g)); g[:k] = f[:k]; return (np.fft.irfft(g, novo) * novo / (n + 512)).astype(np.float32)[: int(n * TAXA / taxa)]

def texto(gancho, dado):
    """O que a pessoa disse."""
    f = gancho.get("transcreve")
    if not f: from chat_servidor import Erro; raise Erro("Pra eu te ouvir, o Jarvis precisa estar aberto e com os ouvidos prontos aí no PC.", 422)
    a = abre_mu(bytes(dado)[: TAXA * 45])
    if len(a) < TAXA // 4: return ""
    a = np.concatenate([a, np.zeros(-len(a) % 1280, np.int16)]); return (f([a[i:i + 1280] for i in range(0, len(a), 1280)]) or "").strip()

def chegou(quem, dado):
    q = _FILAS.get(quem)
    if not q: return False
    q.put(bytes(dado)); return True

def som(gancho, emite, quem):
    """O mesmo que o jarvis.py entrega pra conversa ao vivo daqui, só que do outro lado da ponte."""
    fila = queue.Queue()
    def abre():
        if not gancho.get("transcreve") or not gancho.get("audio"): from chat_servidor import Erro; raise Erro("Ainda estou ligando a voz aí no PC. Tenta de novo em alguns segundos.", 422)
        with _T: _FILAS[quem] = fila
    def fecha():
        with _T:
            if _FILAS.get(quem) is fila: del _FILAS[quem]
    def ouve(espera, nivel, parou, entendendo):
        fim = time.time() + espera
        while time.time() < fim:
            try: d = fila.get(timeout=0.15)
            except queue.Empty:
                if parou(): return "", ""
                continue
            entendendo(); return texto(gancho, d), ""
        return "", ""
    def fala(t, cala):
        frases = [f for f in re.split(r"(?<=[.!?…])\s+", t.strip()) if f] or [t]; ate = time.time()
        for f in frases:
            if cala(): emite({"t": "cala"}); return False
            a = gancho["audio"](f)
            if not a: continue
            x = pra_16k(a[0], a[1]); import ponte_cripto; emite({"t": "som", "b": ponte_cripto.b64(fecha_mu(x))}); ate = max(ate, time.time() + 0.35) + len(x) / TAXA
            while time.time() < ate - 1.2:  # a frase seguinte vai um pouco antes desta acabar
                if cala() or not fila.empty(): emite({"t": "cala"}); return False
                time.sleep(0.05)
        while time.time() < ate:
            if cala() or not fila.empty(): emite({"t": "cala"}); return False
            time.sleep(0.05)
        return True
    return {"dono": lambda: True, "abre": abre, "fecha": fecha, "ouve": ouve, "fala": fala}
