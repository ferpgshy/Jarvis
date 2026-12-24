"""O olho do Code: abre num navegador de verdade, escondido, a página que ele acabou de fazer, e conta o que aconteceu: deu erro, ficou em branco, o que aparece.
É o Edge que já vem no Windows, num perfil vazio que é apagado depois: sem os sites, as senhas nem as extensões da pessoa."""
import base64, html, http.client, json, os, pathlib, re, secrets, shutil, socket, struct, subprocess, tempfile, time
import pasta_code as pasta

UA = "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0 JarvisClica"  # é assim que o olho.js sabe que pode clicar
ESPERA = (15, 25)  # segundos de cada tentativa: com o PC no limite, às vezes o Edge engasga na largada, e abrir de novo resolve (medido: 2 de 12 com todos os núcleos ocupados)
_CONSOLE = re.compile(r':CONSOLE:\d+\] "(.*)", source: (\S*) \((\d+)\)\s*$')

def edge():
    for p in (r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe", r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"):
        p = os.path.expandvars(p)
        if os.path.exists(p): return p
    return shutil.which("msedge")

def _mata(p):
    try:
        import psutil
        for x in psutil.Process(p.pid).children(recursive=True): x.kill()
    except Exception: pass
    try: p.kill(); p.wait(3)
    except Exception: pass

def _olho(x):
    """O recado que o olho.js deixou na página -> os mesmos campos de _le. {} se ele não falou."""
    try: d = json.loads(x or "{}")
    except (ValueError, TypeError): return {}
    return {"erros": [str(y)[:400] for y in d.get("erros") or []][:6], "vazia": d.get("vazia") is True, "estilo": d.get("estilo") if isinstance(d.get("estilo"), dict) else None} if d else {}
def _le(dom, avisos):
    """O que o navegador devolveu -> {"erros", "vazia", "titulo", "texto"}"""
    m = re.search(r'(?i)<html\b[^>]*\bdata-jarvis-olho="([^"]*)"', dom); d = {}
    if m:
        try: d = json.loads(html.unescape(m.group(1)))
        except ValueError: pass
    erros = [str(x)[:400] for x in d.get("erros") or []]
    if not m:  # servidor do próprio projeto (npm run dev): sem o olho.js, vale o que o navegador escreveu
        for l in avisos.splitlines():
            c = _CONSOLE.search(l)
            if c and c.group(1).startswith("Uncaught") and not c.group(2).startswith("chrome-extension:"): erros.append(f"{c.group(1)[:300]} ({c.group(2).split('?')[0]}, linha {c.group(3)})")
    corpo = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1\s*>|<!--.*?-->", " ", dom); t = re.search(r"(?is)<title[^>]*>(.*?)</title>", corpo); corpo = re.sub(r"(?is)<head\b.*?</head\s*>", " ", corpo)
    texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corpo))).strip()
    return {"erros": list(dict.fromkeys(erros))[:6], "vazia": bool(d["vazia"]) if "vazia" in d else not texto and not re.search(r"(?i)<(?:img|canvas|svg|video|iframe|input|button)\b", corpo), "estilo": d.get("estilo") if isinstance(d.get("estilo"), dict) else None, "visual": [str(v)[:500] for v in d.get("visual") or []][:3], "fraco": [str(v)[:500] for v in d.get("fraco") or []][:2], "mortos": [str(v)[:80] for v in d.get("mortos") or []][:8], "nada": [str(v)[:80] for v in d.get("nada") or []][:5], "carrinho": d.get("carrinho") is True, "titulo": re.sub(r"\s+", " ", html.unescape(t.group(1))).strip()[:120] if t else "", "texto": texto[:1500]}

def olha(url, parou=lambda: False, largura=1280, altura=900, clica=False, troca=None):
    for espera in ESPERA:
        r = _abre(url, parou, largura, altura, clica, espera, troca)
        if r or parou() or not edge(): return r
def _abre(url, parou, largura, altura, clica, espera, troca=None):
    """-> o que _le conta, mais "foto" (o print em PNG, ou None). None se este PC não tem o Edge ou a página não abriu a tempo.
    clica: aperta os botões da página e vê se algo muda (só em projeto que o Code acabou de criar)."""
    exe = edge()
    if not exe: return None
    d = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_olho_")); foto = d / "p.png"; marca = pasta.vigia(troca)
    try:
        with open(d / "dom", "wb") as dom, open(d / "avisos", "wb") as av:
            p = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-component-extensions-with-background-pages", "--disable-sync", "--mute-audio", "--disable-background-networking",
                                  "--disable-features=msSmartScreenProtection",  # só neste navegador escondido: ele esperava 6 s pra perguntar pra Microsoft sobre um endereço que é deste PC
                                  UA.replace("JarvisClica", "JarvisOlho/" + marca + (" JarvisClica" if clica else "")), f"--user-data-dir={d / 'perfil'}",
                                  f"--window-size={largura},{altura}", "--hide-scrollbars", "--enable-logging=stderr", "--log-level=0", "--virtual-time-budget=5000", f"--screenshot={foto}", "--dump-dom", url], stdout=dom, stderr=av, stdin=subprocess.DEVNULL, cwd=d, creationflags=pasta.SEM_JANELA | pasta.BAIXA)
            fim = time.time() + espera
            while p.poll() is None:
                if parou() or time.time() > fim: _mata(p); return None
                time.sleep(0.05)
        t = (d / "dom").read_text("utf-8", "replace")
        if not t.strip(): return None
        return {**_le(t, (d / "avisos").read_text("utf-8", "replace")), "carregou": pasta.pediu(marca), "foto": foto.read_bytes() if foto.is_file() else None}
    except OSError: return None
    finally:
        pasta.pediu(marca)
        for _ in range(10):  # o Edge ainda solta o perfil por um instante
            shutil.rmtree(d, ignore_errors=True)
            if not d.exists(): break
            time.sleep(0.1)

# ---------- a vistoria: abre no PC e no celular, rola a página inteira, abre o carrinho, tira os prints e mede ----------
TELAS = (("Computador", 1280, 900), ("Celular", 390, 844)); ALTO = 3400  # px do print mais comprido
class _Aba:
    """Uma aba do navegador escondido, comandada pelo protocolo dele (CDP). Só deste PC, numa porta que ele escolhe, num perfil vazio que some depois."""
    def __init__(s, porta, caminho, parou):
        s.n, s.parou, s.buf = 0, parou, b""; s.so = socket.create_connection(("127.0.0.1", porta), 5); s.so.settimeout(0.25)
        s.so.sendall(f"GET {caminho} HTTP/1.1\r\nHost: 127.0.0.1:{porta}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(secrets.token_bytes(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        fim = time.time() + 5
        while b"\r\n\r\n" not in s.buf: s._chega(fim)
        cab, s.buf = s.buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in cab.split(b"\r\n")[0]: raise OSError("o navegador não abriu a conversa")
    def _chega(s, fim):
        if s.parou() or time.time() > fim: raise TimeoutError
        try: x = s.so.recv(1 << 18)
        except socket.timeout: return
        if not x: raise OSError("o navegador fechou")
        s.buf += x
    def _pega(s, n, fim):
        while len(s.buf) < n: s._chega(fim)
        x, s.buf = s.buf[:n], s.buf[n:]; return x
    def _le(s, fim):
        t = b""
        while True:
            a, b = s._pega(2, fim); n = b & 127
            if n > 125: n = struct.unpack("!H" if n == 126 else "!Q", s._pega(2 if n == 126 else 8, fim))[0]
            x = s._pega(n, fim)
            if a & 15 == 8: raise OSError("o navegador fechou")
            if a & 15 in (0, 1): t += x
            if a & 128 and a & 15 in (0, 1): return json.loads(t)
    def manda(s, metodo, prazo=12, **k):
        s.n += 1; d = json.dumps({"id": s.n, "method": metodo, "params": k}).encode(); m = secrets.token_bytes(4); n = len(d)
        s.so.sendall(bytes([129]) + (bytes([128 | n]) if n < 126 else bytes([254]) + struct.pack("!H", n) if n < 65536 else bytes([255]) + struct.pack("!Q", n)) + m + bytes(x ^ m[i & 3] for i, x in enumerate(d)))
        fim = time.time() + prazo
        while True:
            r = s._le(fim)
            if r.get("id") == s.n:
                if "error" in r: raise OSError(str(r["error"].get("message"))[:200])
                return r["result"]
    def js(s, x, prazo=12):
        r = s.manda("Runtime.evaluate", prazo, expression=x, awaitPromise=True, returnByValue=True); e = (r.get("exceptionDetails") or {}).get("exception") or {}
        if e.get("className") == "SyntaxError": raise ValueError("comando meu escrito errado: " + str(e.get("description"))[:200])  # calado, a foto saía com a página rolada e ninguém sabia
        return r["result"].get("value") if "exceptionDetails" not in r else None
    def vai(s, url, parou):
        """Abre e espera a página parar de se montar."""
        s.manda("Page.navigate", 20, url=url); fim = time.time() + 14
        while time.time() < fim and not parou():
            if s.js("(() => { const o = document.documentElement.dataset.jarvisOlho; return location.href !== 'about:blank' && document.readyState === 'complete' && !!o && (JSON.parse(o).vazia === false || JSON.parse(o).erros.length > 0); })()"): break
            time.sleep(0.1)
        s.js("Promise.race([Promise.all([document.fonts && document.fonts.ready, ...[...document.images].filter((i) => !i.complete && i.loading !== 'lazy').map((i) => new Promise((r) => { i.onload = i.onerror = r; }))]), new Promise((r) => setTimeout(r, 2500))]).then(() => 1)")
    def foto(s, w, h, escala=1, y=0):
        """O print. O vidro borrado (backdrop-filter) sai antes: na foto comprida ele às vezes engolia o que estava dentro, e um campo certo aparecia vazio."""
        s.js("(() => { if (!document.getElementById('__jarvisFoto')) { const e = document.createElement('style'); e.id = '__jarvisFoto'; e.textContent = '*,*::before,*::after{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}'; document.head.append(e); } return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 80)))); })()")
        return base64.b64decode(s.manda("Page.captureScreenshot", 20, format="jpeg", quality=80, captureBeyondViewport=True, clip={"x": 0, "y": y, "width": w, "height": h, "scale": escala})["data"])

def _do_olho(vis):
    """As frases do olho.js no jeito da vistoria, uma de cada tipo."""
    acha = [{"id": "largo" if v.startswith("A página fica mais larga") else "cor" if "cor do fundo" in v else "apagado" if "apagad" in v else "em cima", "t": str(v)[:500], "leve": False} for v in vis]; return list({x["id"]: x for x in reversed(acha)}.values())[::-1]
def vistoria(url, parou=lambda: False, clica=True, largura=0):
    """-> {"telas": [{"nome", "w", "h", "foto" (JPEG), "acha": [{"id", "t", "leve"}]}], "carregou": [arquivos do projeto que a página pediu], "sem": [classes sem estilo]}. None se não deu.
    clica: também aperta o carrinho, com a internet do navegador cortada. largura: só esta tela."""
    exe = edge()
    if not exe: return None
    d = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_olho_")); p = aba = None; marca = pasta.vigia(); r = {"telas": [], "carregou": [], "sem": [], "mini": None, "tom": None, "grade": 0}; js = (pasta.PREVIA / "vistoria.js").read_text("utf-8")
    try:
        p = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-component-extensions-with-background-pages", "--disable-sync", "--mute-audio", "--disable-background-networking", "--disable-features=msSmartScreenProtection",
                              f"{UA.replace('JarvisClica', 'JarvisOlho/' + marca)}", f"--user-data-dir={d / 'perfil'}", "--window-size=1280,900", "--hide-scrollbars", "--remote-debugging-port=0", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd=d, creationflags=pasta.SEM_JANELA | pasta.BAIXA)
        fim = time.time() + ESPERA[1]; porta = 0
        while not aba:
            if parou() or time.time() > fim or p.poll() is not None: return None
            try:
                porta = int((d / "perfil" / "DevToolsActivePort").read_text().split()[0]); c = http.client.HTTPConnection("127.0.0.1", porta, timeout=3); c.request("GET", "/json/list"); ab = next(x for x in json.loads(c.getresponse().read()) if x["type"] == "page"); c.close()
                aba = _Aba(porta, ab["webSocketDebuggerUrl"].split(str(porta), 1)[1], parou)
            except (OSError, ValueError, StopIteration, IndexError, http.client.HTTPException): time.sleep(0.1)
        aba.manda("Page.enable"); aba.manda("Network.enable"); aba.manda("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        for nome, w, h in TELAS:
            if largura and w != largura: continue
            aba.manda("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False); aba.vai(url, parou)
            vis = []; alto = min(int(aba.js("document.documentElement.scrollHeight") or h), 12000)
            for y in range(0, min(alto, 6 * h), h - 80):  # rola inteira: o que só aparece rolando também conta
                aba.js(f"scrollTo({{top:{y},behavior:'instant'}}); new Promise((r) => setTimeout(r, 90))"); vis += [v for v in aba.js("window.__jarvisVe ? __jarvisVe() : []") or [] if v not in vis]
            aba.js("scrollTo({top:0,behavior:'instant'}); Promise.race([Promise.all([...document.images].filter((i) => !i.complete).map((i) => new Promise((r) => { i.onload = i.onerror = r; }))), new Promise((r) => setTimeout(r, 1200))]).then(() => new Promise((r) => setTimeout(r, 60)))"); m = aba.js(js + f"\n;__jarvisVistoria({'true' if w < 500 else 'false'})") or {}
            acha = _do_olho(vis)
            acha += [{"id": str(x["id"])[:20], "t": str(x["t"])[:300], "leve": bool(x.get("leve")), "sel": str(x.get("sel") or "")[:60]} for x in m.get("acha") or []]; h2 = min(max(h, int(m.get("alto") or h)), ALTO)
            o = _olho(aba.js("document.documentElement.dataset.jarvisOlho")); e = problema({**o, "visual": []}) if o else ""; acha = ([{"id": "erro", "t": e, "leve": False}] if e else []) + [x for x in acha if not e or x["id"] != "semestilo"]
            r["telas"].append({"nome": nome, "w": w, "h": h2, "foto": aba.foto(w, h2), "acha": acha}); r["sem"] = r["sem"] or [str(x)[:40] for x in m.get("sem") or []]
            if w > 500: r["mini"] = aba.foto(w, min(h2, 1700), 0.5); r["tom"] = m.get("tom"); r["grade"] = int(m.get("grade") or 0)
            if clica and w > 500:
                aba.manda("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
                k = aba.js("__jarvisAbre()")
                if k and k.get("nome"):
                    acha = [{"id": "abre", "t": f'Cliquei em "{str(k["nome"])[:40]}" e ele abriu sem um fundo atrás: ' + ", ".join(f'"{str(x)[:34]}"' for x in k["soltos"]) + (" fica solto" if len(k["soltos"]) == 1 else " ficam soltos") + " em cima da página", "leve": False}] if k["abriu"] and not k["fora"] and k.get("soltos") else [] if k["abriu"] and not k["fora"] else [{"id": "abre", "t": f'Cliquei em "{str(k["nome"])[:40]}" e ' + ("abriu fora da tela, lá embaixo da página: tem que aparecer na frente, por cima" if k["abriu"] else "nada apareceu na tela"), "leve": False}]
                    if acha and k.get("caixa"): acha[0]["caixa"] = [str(k["caixa"][0])[:60], int(k["caixa"][1]), bool(k["caixa"][2]), bool(k["caixa"][3])]
                    m = aba.js("__jarvisVistoria(false)") or {}; ja = {x["t"] for x in r["telas"][-1]["acha"]}; acha += [{"id": str(x["id"])[:20], "t": str(x["t"])[:300], "leve": bool(x.get("leve"))} for x in m.get("acha") or [] if x["t"] not in ja and x["id"] not in {y["id"] for y in r["telas"][-1]["acha"]}]
                    hx = h2 if k["abriu"] and k["fora"] else h; r["telas"].append({"nome": "Carrinho aberto", "w": w, "h": min(max(hx, int(m.get("alto") or hx)) if k["fora"] else h, ALTO) if k["abriu"] else h, "acha": acha}); x = r["telas"][-1]; x["foto"] = aba.foto(w, x["h"], y=0 if k["fora"] else int(aba.js("scrollY") or 0))  # clicar pode rolar a página: a foto é do que a pessoa vê
                    acha += [y for y in _do_olho(aba.js("window.__jarvisVe ? __jarvisVe() : []") or []) if k["abriu"] and y["id"] != "largo" and y["t"] not in ja and y["id"] not in {z["id"] for z in r["telas"][-2]["acha"]}]
                    if k["abriu"] and aba.js("__jarvisFecha()") is False: acha.append({"id": "preso", "t": f'Cliquei em "{str(k["nome"])[:40]}", ele abriu e não tem como fechar: tampa o próprio botão e não tem um X', "leve": False})
                aba.manda("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        return r if r["telas"] else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError): return r if r["telas"] and not parou() else None
    finally:
        r["carregou"] = pasta.pediu(marca)
        if aba:
            try: aba.so.close()
            except OSError: pass
        if p: _mata(p)
        for _ in range(10):
            shutil.rmtree(d, ignore_errors=True)
            if not d.exists(): break
            time.sleep(0.1)

def feia(r): return "Medi a página aberta: " + ". ".join(r["visual"]) + "." if r.get("visual") else ""
def botoes(r):
    """Projeto novo: os botões que não fazem nada, ou que fazem e ninguém vê."""
    d = ["Estes botões não fazem nada quando a pessoa clica: " + ", ".join(r["mortos"]) + "."] if r.get("mortos") else []
    nada = [x for x in r.get("nada") or [] if not any(m.startswith(x) for m in r.get("mortos") or [])]
    if nada: d.append("Cliquei em " + ", ".join(nada) + " e nada mudou na tela: o que a pessoa fez tem que aparecer na hora, no número do carrinho ou num aviso.")
    if r.get("carrinho"): d.append("Pus um produto no carrinho, abri o carrinho e ele continua vazio.")
    return " ".join(d)
def problema(r):
    """O que deu errado, numa frase pra pessoa e pra IA. "" se abriu certo."""
    if not r: return ""
    e = "; ".join(r["erros"]); s = r.get("estilo") or {}; quais = ", ".join(str(x)[:40] for x in s.get("quais") or [])
    if not e and not r["vazia"] and s.get("classes", 0) >= 4 and s["sem"] > s["classes"] * 0.6:  # abre sem erro nenhum, e feia: o CSS não chegou nela
        return f"A página abriu sem o estilo. Ela usa classes que nenhum CSS carregado define: {quais}." + (" Nenhum CSS foi carregado: falta importar ou ligar o arquivo .css." if not s.get("regras") else " Ou falta carregar o .css certo, ou os nomes das classes não são os mesmos nos dois.")
    return ("A página abriu em branco" + (". O navegador disse: " + e if e else ", e o navegador não disse o motivo.")) if r["vazia"] else ("O navegador reclamou: " + e if e else feia(r))
