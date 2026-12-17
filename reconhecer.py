"""Reconhece a música que está tocando ("qual música é essa?") quando o Windows não sabe o nome: Instagram, vídeo, jogo,
alguém tocando perto. Ouve o som do PC (o que sai nas caixas ou no fone) e, se o PC estiver quieto, o microfone.
A impressão digital do som é calculada aqui no PC (shazamio-core) e só ela vai pro reconhecimento gratuito do Shazam:
o áudio não sai do PC. Sem internet ou se o serviço mudar, devolve None e o Jarvis avisa."""
import asyncio, io, threading, time, uuid, wave
import numpy as np, requests

SR = 16000
ULTIMA = {}  # última música reconhecida: {"titulo", "artista", "capa"} (a ilha mostra a capa)


def disponivel():
    try:
        import shazamio_core, soundcard  # noqa: F401
        return True
    except Exception: return False


def volume(a):
    return float(np.sqrt(np.mean(np.square(a)))) if a is not None and len(a) else 0.0


def gravar_pc(segundos):
    """Grava o som que o Windows está tocando (loopback da saída padrão). float32 16 kHz mono, ou None."""
    try:
        import soundcard as sc
        alto = sc.default_speaker(); mic = sc.get_microphone(alto.id, include_loopback=True)
        with mic.recorder(samplerate=SR, channels=1) as r: return np.asarray(r.record(numframes=int(SR * segundos)), np.float32).reshape(-1)
    except Exception as e: print("[música] não consegui ouvir o som do PC:", repr(e)); return None


def _wav(a):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
    return b.getvalue()


def _assinatura(a):
    import shazamio_core
    async def faz(): return await shazamio_core.Recognizer().recognize_bytes(_wav(a))
    return asyncio.run(faz())


URL = "https://amp.shazam.com/discovery/v5/pt-BR/BR/iphone/-/tag/{}/{}"
PARAMS = {"sync": "true", "webv3": "true", "sampling": "true", "connected": "", "shazamapiversion": "v3", "sharehub": "true", "hubv5minorversion": "v5.1", "hidelb": "true", "video": "v3"}
CABECA = {"X-Shazam-Platform": "IPHONE", "X-Shazam-AppVersion": "14.1.0", "Accept": "*/*", "Accept-Language": "pt-BR", "User-Agent": "Shazam/3685 CFNetwork/1197 Darwin/20.0.0"}


def identificar(a, post=requests.post):
    """Áudio float32 16 kHz -> {"titulo", "artista", "capa_url"} ou None (não achou). Erro de rede levanta exceção."""
    if a is None or len(a) < SR * 3: return None
    if volume(a) > 0: a = a / max(1e-6, float(np.abs(a).max())) * 0.9  # som baixinho (microfone longe) também funciona
    s = _assinatura(a)
    corpo = {"timezone": "America/Sao_Paulo", "signature": {"uri": s.signature.uri, "samplems": int(s.signature.samples)}, "timestamp": int(time.time() * 1000), "context": {}, "geolocation": {}}
    r = post(URL.format(str(uuid.uuid4()).upper(), str(uuid.uuid4()).upper()), params=PARAMS, json=corpo, headers=CABECA, timeout=12)
    r.raise_for_status(); j = r.json(); t = j.get("track") or {}
    if not j.get("matches") or not t.get("title"): return None
    return {"titulo": t["title"], "artista": t.get("subtitle", ""), "capa_url": (t.get("images") or {}).get("coverart", "")}


def capa(url):
    try:
        r = requests.get(url, timeout=6); r.raise_for_status(); return r.content
    except Exception: return None


def reconhecer(ler_mic=None, segundos=9, pc=gravar_pc, achar=identificar):
    """Ouve o PC e, ao mesmo tempo, o microfone (ler_mic(segundos) -> float32 ou None). Tenta o som do PC primeiro
    (a música que toca no fone o microfone não ouve); se o PC estava quieto ou não reconheceu, tenta o microfone.
    Devolve (resultado ou None, de onde ouviu: "pc" | "mic" | None)."""
    out = {}
    t = threading.Thread(target=lambda: out.update(pc=pc(segundos)), daemon=True); t.start()
    mic = ler_mic(segundos) if ler_mic else None
    t.join(segundos + 5); som_pc = out.get("pc")
    for nome, a in (("pc", som_pc), ("mic", mic)):
        if volume(a) < (0.002 if nome == "pc" else 0.004): continue  # quieto: nada pra reconhecer aí
        r = achar(a)
        if r:
            ULTIMA.clear(); ULTIMA.update(r, capa=None)
            return r, nome
    return None, ("pc" if volume(som_pc) >= 0.002 else "mic" if volume(mic) >= 0.004 else None)
