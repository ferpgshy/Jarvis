"""A prévia da página pra quem está no site. A página mora no localhost deste PC, então o celular não chega nela: um navegador escondido abre ela aqui,
manda a foto e recebe o toque, o texto e a rolagem. Nada do que a página tem roda no site: o que vai pra lá é imagem."""
import atexit, base64, hashlib, http.client, json, pathlib, shutil, subprocess, tempfile, threading, time, urllib.parse
import cerebro, olha_code, pasta_code as pasta

PARADO, ALTO, QUALIDADE = 180, 3400, 62  # s sem ninguém olhando; altura máxima da foto; WebP
# a página de um projeto não tem o que fazer no roteador, na TV ou noutro PC da casa. No navegador escondido isso nem sai
REDE = [f"*://{x}*" for x in ("10.", "192.168.", "169.254.", *(f"172.{n}." for n in range(16, 32)), *(f"100.{n}." for n in range(64, 128)), "[f", "[::ffff")] + [f"*://*{x}{y}" for x in (".local", ".lan", ".home", ".internal", ".intranet") for y in ("/*", ":*")] + ["file:*", "ftp:*"]
# a lista de cima não pega quadro, formulário, janela nova nem WebSocket. Esta vale pra tudo que o navegador tenta alcançar, com número ou com nome
NOMES = ",".join(f"MAP {x} ~NOTFOUND" for x in ("0.*", "10.*", "192.168.*", "169.254.*", *(f"172.{n}.*" for n in range(16, 32)), *(f"100.{n}.*" for n in range(64, 128)), "[f*", "[::f*", "*.local", "*.lan", "*.home", "*.internal", "*.intranet", "*.home.arpa"))
# e nome que parece de fora mas leva pra dentro (http://roteador/, ou um domínio que aponta pra 192.168...): antes de ligar, ele vê pra que número o nome aponta. De dentro da casa, vai pra uma porta morta
PAC = "function FindProxyForURL(u,h){if(h=='localhost'||/\\.localhost$/.test(h))return 'DIRECT';var i=/^[\\d.]+$/.test(h)?h:isPlainHostName(h)?'':dnsResolve(h);if(!i)return isPlainHostName(h)?'PROXY 127.0.0.1:9':'DIRECT';if(/^127\\./.test(h))return 'DIRECT';return /^(0|10|127|169\\.254|192\\.168|172\\.(1[6-9]|2\\d|3[01])|100\\.(6[4-9]|[7-9]\\d|1[01]\\d|12[0-7]))\\./.test(i)?'PROXY 127.0.0.1:9':'DIRECT'}"
_T = threading.RLock(); _V = {}  # quem -> o navegador dele

MAIS = []  # só os testes usam
class NaoDeu(Exception): pass

class Olho:
    def __init__(s):
        exe = olha_code.edge()
        if not exe: raise NaoDeu("Pra ver a prévia de longe, o PC precisa do Microsoft Edge.")
        s.d = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_longe_")); s.url = ""; s.tam = None; s.usado = time.time(); s.trava = threading.Lock(); s.aba = None; s.p = None
        try:
            s.p = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-component-extensions-with-background-pages", "--disable-sync", "--mute-audio", "--disable-background-networking", f"--user-data-dir={s.d / 'perfil'}", "--window-size=1280,900", "--hide-scrollbars",
                                    "--remote-debugging-port=0", "--host-resolver-rules=" + NOMES, "--proxy-pac-url=data:application/x-ns-proxy-autoconfig;base64," + base64.b64encode(PAC.encode()).decode(), "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", *MAIS, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd=s.d, creationflags=pasta.SEM_JANELA | pasta.BAIXA)
            s.job = pasta._prende(s.p); fim = time.time() + 20  # se o Jarvis cair, este navegador cai junto
            while not s.aba:
                if time.time() > fim or s.p.poll() is not None: raise NaoDeu("O navegador da prévia não abriu aí no PC. Tenta de novo.")
                try:
                    porta = int((s.d / "perfil" / "DevToolsActivePort").read_text().split()[0]); c = http.client.HTTPConnection("127.0.0.1", porta, timeout=3); c.request("GET", "/json/list"); a = next(x for x in json.loads(c.getresponse().read()) if x["type"] == "page"); c.close()
                    s.aba = olha_code._Aba(porta, a["webSocketDebuggerUrl"].split(str(porta), 1)[1], lambda: False)
                except (OSError, ValueError, StopIteration, IndexError, http.client.HTTPException): time.sleep(0.1)
            s.aba.manda("Page.enable"); s.aba.manda("Network.enable"); s.aba.manda("Network.setBlockedURLs", urls=REDE); s.aba.manda("Page.setDownloadBehavior", behavior="deny")
        except BaseException: s.fecha(); raise
    def fecha(s):
        if s.aba:
            try: s.aba.so.close()
            except OSError: pass
        if s.p: olha_code._mata(s.p)
        for _ in range(10):
            shutil.rmtree(s.d, ignore_errors=True)
            if not s.d.exists(): break
            time.sleep(0.1)
    def abre(s, url, w, h, nova):
        if s.tam != (w, h): s.aba.manda("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False); s.tam = (w, h)
        if nova or s.url != url: s.vai(url); s.url = url
    def vai(s, url):
        """Abre e espera ter o que ver. A página que o Jarvis serve conta quando ficou pronta; a de um servidor da pessoa, a gente olha."""
        s.aba.manda("Page.navigate", 20, url=url); fim = time.time() + 14; pronta = 0
        while time.time() < fim and pronta < 3:
            time.sleep(0.1); pronta = pronta + 1 if s.aba.js("(() => { const d = document, o = d.documentElement.dataset.jarvisOlho; if (location.href === 'about:blank' || d.readyState !== 'complete') return false; if (o) { const x = JSON.parse(o); return x.vazia === false || x.erros.length > 0; } return !!d.body && (d.body.innerText.trim() !== '' || !!d.querySelector('img,svg,canvas,video,input,button')); })()") else 0
    def aqui(s):
        """A página ainda é deste PC? Um link, ou a própria página, pode ter levado pra outro site: aí volta, e a pessoa abre no aparelho dela."""
        u = str(s.aba.js("location.href") or "")
        if pasta.e_previa(u) or u in ("", "about:blank"): return
        try:
            if _nosso(pasta.local(u)): raise pasta.Erro("nosso")
        except pasta.Erro:
            volta, s.url = s.url, ""; s.abre(volta, *s.tam, True); x = urllib.parse.urlsplit(u).hostname or "outro lugar"
            if u.startswith("chrome-error:"): raise NaoDeu("Essa página não abriu aí no PC.") from None
            if x in ("localhost", "127.0.0.1", "::1"): raise NaoDeu("Isso é uma peça do próprio Jarvis, não um projeto.") from None
            raise NaoDeu(f"Esse link sai do projeto e vai pra {x[:80]}. Aqui eu só mostro o que roda no seu PC.") from None
    def foto(s, tem=""):
        s.aqui(); w, h = s.tam; m = s.aba.js("(() => { const a = document.activeElement, o = document.documentElement.dataset.jarvisOlho; return { alto: document.documentElement.scrollHeight, y: scrollY, titulo: document.title.slice(0, 80), escreve: !!a && (a.isContentEditable || a.tagName === 'TEXTAREA' || a.tagName === 'SELECT' || a.tagName === 'INPUT' && !/^(?:button|submit|checkbox|radio|file|range|color|image|reset)$/.test(a.type)), senha: !!a && a.type === 'password', valor: a && 'value' in a && a.type !== 'password' ? String(a.value).slice(0, 2000) : '', olho: o ? JSON.parse(o) : null }; })()") or {}
        alto = min(ALTO, max(h, int(m.get("alto") or h))); o = m.get("olho") or {}; s.alto = alto
        d = s.aba.manda("Page.captureScreenshot", 20, format="webp", quality=QUALIDADE, captureBeyondViewport=True, clip={"x": 0, "y": 0, "width": w, "height": alto, "scale": 1})["data"]
        id = hashlib.sha1(d.encode()).hexdigest()[:16]
        return {**({"igual": True} if id == tem else {"foto": d}), "id": id, "w": w, "h": alto, "cortou": int(m.get("alto") or h) > alto, "titulo": str(m.get("titulo") or ""), "escreve": bool(m.get("escreve")), "senha": bool(m.get("senha")), "valor": str(m.get("valor") or ""), "erros": [str(x)[:300] for x in (o.get("erros") or [])[:4]], "vazia": o.get("vazia") is True}

def _nosso(url):
    """É a porta do chat ou a da IA? Pelo navegador escondido ninguém fala com elas."""
    import chat_servidor as cs
    return urllib.parse.urlsplit(url).port in (cs._E["porta"], urllib.parse.urlsplit(cerebro.OLLAMA).port)
def _de(quem):
    with _T:
        v = _V.get(quem)
        if v and v.p.poll() is None: v.usado = time.time(); return v
        if v: v.fecha()
        if len(_V) >= 3: _V.pop(min(_V, key=lambda k: _V[k].usado)).fecha()  # três aparelhos olhando ao mesmo tempo já é muito navegador pra um PC
        v = _V[quem] = Olho()
        if not any(t.name == "previa-longe" for t in threading.enumerate()): threading.Thread(target=_vigia, daemon=True, name="previa-longe").start()
        return v
def _vigia():
    while True:
        time.sleep(15)
        with _T:
            for k in [k for k, v in _V.items() if time.time() - v.usado > PARADO]: _V.pop(k).fecha()
            if not _V: return
def fecha_tudo():
    with _T:
        for k in list(_V): _V.pop(k).fecha()
atexit.register(fecha_tudo)

def _faz(quem, f):
    v = _de(quem)
    with v.trava:
        try: return f(v)
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as e:
            print("[previa] de longe:", type(e).__name__)
            with _T: _V.pop(quem, None)
            v.fecha(); raise NaoDeu("A página não respondeu aí no PC. Recarrega a prévia.")
def ve(quem, url, w, h, nova=False, tem=""):
    """A foto da página inteira. tem: a que o aparelho já está mostrando, pra não mandar a mesma de novo."""
    if not pasta.e_previa(url):
        url = pasta.local(url)
        if _nosso(url): raise NaoDeu("Isso é uma peça do próprio Jarvis, não um projeto.")
    w, h = max(320, min(1600, w)), max(400, min(1200, h))
    def f(v): v.abre(url, w, h, nova); return v.foto(tem)
    return _faz(quem, f)
TECLAS = {"Enter": (13, "\r"), "Tab": (9, ""), "Escape": (27, ""), "Backspace": (8, "")}
def toca(quem, d):
    """Um toque na foto, um texto ou uma tecla: vai pra página de verdade, e volta a foto de como ficou."""
    def f(v):
        if not v.url: raise NaoDeu("Abre a prévia primeiro.")
        v.aqui()
        a = v.aba; w, h = v.tam
        if "x" in d:
            x, y = max(0, min(w - 1, float(d["x"]))), max(0, min(getattr(v, "alto", h) - 1, float(d["y"]))); a.js(f"scrollTo({{top:{max(0, y - h / 2):.0f},behavior:'instant'}})"); y -= float(a.js("scrollY") or 0)
            for t in ("mouseMoved", "mousePressed", "mouseReleased"): a.manda("Input.dispatchMouseEvent", type=t, x=x, y=y, button="none" if t == "mouseMoved" else "left", clickCount=0 if t == "mouseMoved" else 1)
        if isinstance(d.get("texto"), str):
            a.js("(() => { const e = document.activeElement; if (e && e.select) e.select(); else if (e && e.isContentEditable) getSelection().selectAllChildren(e); })()"); t = d["texto"][:4000]
            a.manda("Input.insertText", text=t) if t else a.js("document.execCommand('delete')")
        if d.get("tecla") in TECLAS:
            n, t = TECLAS[d["tecla"]]
            for q in ("keyDown", "keyUp"): a.manda("Input.dispatchKeyEvent", type=q, key=d["tecla"], code=d["tecla"], windowsVirtualKeyCode=n, **({"text": t} if t and q == "keyDown" else {}))
        time.sleep(0.35); return v.foto()
    return _faz(quem, f)
