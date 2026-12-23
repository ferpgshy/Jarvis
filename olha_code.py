"""O olho do Code: abre num navegador de verdade, escondido, a página que ele acabou de fazer, e conta o que aconteceu: deu erro, ficou em branco, o que aparece.
É o Edge que já vem no Windows, num perfil vazio que é apagado depois: sem os sites, as senhas nem as extensões da pessoa."""
import html, json, os, pathlib, re, shutil, subprocess, tempfile, time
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
    return {"erros": list(dict.fromkeys(erros))[:6], "vazia": bool(d["vazia"]) if "vazia" in d else not texto and not re.search(r"(?i)<(?:img|canvas|svg|video|iframe|input|button)\b", corpo), "estilo": d.get("estilo") if isinstance(d.get("estilo"), dict) else None, "visual": [str(v)[:300] for v in d.get("visual") or []][:3], "mortos": [str(v)[:80] for v in d.get("mortos") or []][:8], "nada": [str(v)[:80] for v in d.get("nada") or []][:5], "carrinho": d.get("carrinho") is True, "titulo": re.sub(r"\s+", " ", html.unescape(t.group(1))).strip()[:120] if t else "", "texto": texto[:1500]}

def olha(url, parou=lambda: False, largura=1280, altura=900, clica=False):
    for espera in ESPERA:
        r = _abre(url, parou, largura, altura, clica, espera)
        if r or parou() or not edge(): return r
def _abre(url, parou, largura, altura, clica, espera):
    """-> o que _le conta, mais "foto" (o print em PNG, ou None). None se este PC não tem o Edge ou a página não abriu a tempo.
    clica: aperta os botões da página e vê se algo muda (só em projeto que o Code acabou de criar)."""
    exe = edge()
    if not exe: return None
    d = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_olho_")); foto = d / "p.png"
    try:
        with open(d / "dom", "wb") as dom, open(d / "avisos", "wb") as av:
            p = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-component-extensions-with-background-pages", "--disable-sync", "--mute-audio", "--disable-background-networking",
                                  "--disable-features=msSmartScreenProtection",  # só neste navegador escondido: ele esperava 6 s pra perguntar pra Microsoft sobre um endereço que é deste PC
                                  *([UA] if clica else []), f"--user-data-dir={d / 'perfil'}",
                                  f"--window-size={largura},{altura}", "--hide-scrollbars", "--enable-logging=stderr", "--log-level=0", "--virtual-time-budget=5000", f"--screenshot={foto}", "--dump-dom", url], stdout=dom, stderr=av, stdin=subprocess.DEVNULL, cwd=d, creationflags=pasta.SEM_JANELA | pasta.BAIXA)
            fim = time.time() + espera
            while p.poll() is None:
                if parou() or time.time() > fim: _mata(p); return None
                time.sleep(0.05)
        t = (d / "dom").read_text("utf-8", "replace")
        if not t.strip(): return None
        return {**_le(t, (d / "avisos").read_text("utf-8", "replace")), "foto": foto.read_bytes() if foto.is_file() else None}
    except OSError: return None
    finally:
        for _ in range(10):  # o Edge ainda solta o perfil por um instante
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
