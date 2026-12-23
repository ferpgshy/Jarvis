"""A pasta em que o Code trabalha: achar e ler arquivo sem sair dela, branch do Git, rodar comando, mostrar a página pronta e desfazer.
Nada aqui decide sozinho: quem chama é a IA (com a permissão da pessoa, em codigo.py) ou um clique na janela."""
import atexit, ctypes, difflib, http.server, os, pathlib, re, secrets, shutil, subprocess, threading, time, urllib.parse

IGNORA = {".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", "__pycache__", "dist", "build", ".next", ".nuxt", ".cache", ".pytest_cache", ".mypy_cache", "target", ".idea", ".vs", "coverage", ".turbo", ".gradle"}
SECRETO = re.compile(r"""(?ix)^(?: \.env(?:rc|\.(?!example$|sample$|exemplo$).*)?  |  .*\.(?:pem|key|pfx|p12|keystore|jks|ppk|kdbx)(?:\.(?:bak|old|txt))?  |  id_(?:rsa|dsa|ecdsa|ed25519)(?!.*\.pub$)(?:[._-].*)?
    |  (?:credentials?|secrets?|token|senhas?)(?:\.[\w.]+)?  |  (?!design)(?:.*[ ._-])?(?:credentials?|secrets?|tokens?|senhas?|passwords?|api[_-]?keys?)(?:[ ._-].*)?\.(?:json|txt|toml|ya?ml|ini|cfg|conf|dat|xml|csv|properties|bak|old)
    |  service[_-]?account.*\.json  |  appsettings(?:\..+)?\.json  |  conta\.dat  |  kubeconfig  |  _?\.?netrc  |  \.(?:npmrc|pypirc|git-credentials|htpasswd|pgpass)  )$""")
_RESERVADO = re.compile(r"(?i)^(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?$")
LIMITE = 2_000_000; SEM_JANELA = 0x08000000; BAIXA = 0x00004000


class Erro(ValueError): "Dá pra ler pra IA e pra pessoa."


# ---------- a pasta ----------
def valida(caminho):
    """O caminho que a pessoa escolheu -> a pasta pronta pra usar."""
    t = str(caminho or "").strip().strip('"')
    if not t: raise Erro("Escolhe a pasta do projeto.")
    p = pathlib.Path(t)
    if not p.is_absolute() or not p.is_dir(): raise Erro("Não achei essa pasta. Copia o caminho inteiro, tipo C:\\Projetos\\meu-site.")
    p = p.resolve(); win = pathlib.Path(os.environ.get("SystemRoot", r"C:\Windows")).resolve()
    if p.parent == p: raise Erro("Isso é o disco inteiro. Escolhe a pasta de um projeto.")
    if p == win or win in p.parents: raise Erro("Essa é a pasta do Windows. Escolhe a pasta de um projeto.")
    return p

def dentro(base, nome, existe=False):
    """O caminho que a IA pediu, só se ficar dentro da pasta. Confere antes de tocar no disco: um caminho de rede já entregaria a senha do Windows."""
    t = str(nome or ".").strip().strip("\"'`").replace("/", "\\")
    if t.startswith("\\\\") or "\0" in t: raise Erro("esse caminho fica fora da pasta do projeto")
    if t.startswith("\\"): t = t[1:]
    q = pathlib.Path(t); q = pathlib.Path(os.path.normpath(q if q.is_absolute() else base / q))
    raiz = os.path.normcase(str(base)).rstrip("\\")
    if q.drive != base.drive or not (os.path.normcase(str(q)) + "\\").startswith(raiz + "\\"): raise Erro("esse caminho fica fora da pasta do projeto")
    if any(":" in x or _RESERVADO.match(x) for x in q.parts[len(base.parts):]): raise Erro("esse nome de arquivo não vale no Windows")
    r = q.resolve()
    if r != base and base not in r.parents: raise Erro("esse atalho leva pra fora da pasta do projeto")
    if any(x.lower() == ".git" for x in r.parts[len(base.parts):]): raise Erro("a pasta .git é do próprio Git: ali dentro eu não leio nem mudo nada")  # um arquivo de lá manda o Git rodar programa
    if existe and not r.exists():
        perto = difflib.get_close_matches(r.name.lower(), {x.name.lower(): 0 for x in arquivos(base, 3000)}, 1, 0.6)
        achado = next((curto(base, x) for x in arquivos(base, 3000) if perto and x.name.lower() == perto[0]), "")
        raise Erro(f"não existe {curto(base, r)}" + (f". Parecido: {achado}" if achado else ""))
    return r

def curto(base, p):
    try: return p.relative_to(base).as_posix() or "."
    except ValueError: return p.name

def arquivos(base, limite=5000, de=None):
    """Todo arquivo que interessa, sem as pastas de coisa gerada nem atalho pra fora."""
    n = 0
    for raiz, ps, fs in os.walk(de or base, followlinks=False):
        ps[:] = sorted((x for x in ps if x.lower() not in IGNORA and not _atalho(os.path.join(raiz, x))), key=str.lower)
        for f in sorted(fs, key=str.lower):
            if _atalho(os.path.join(raiz, f)): continue
            yield pathlib.Path(raiz) / f; n += 1
            if n >= limite: return

def _atalho(p):
    try: return os.lstat(p).st_reparse_tag in (0xA0000003, 0xA000000C)  # junção ou link; a pasta do OneDrive também tem marca, mas é pasta de verdade
    except (OSError, AttributeError): return False

def arvore(base, de=None, limite=160):
    """A pasta em texto, um item por linha. Pasta cheia mostra quantos ficaram de fora."""
    de = de or base; saida = []
    def desce(p, nivel):
        try: xs = sorted(os.scandir(p), key=lambda e: (e.is_file(), e.name.lower()))
        except OSError: return
        for e in xs:
            pasta = e.is_dir(follow_symlinks=False)
            if len(saida) >= limite: return
            if pasta and e.name.lower() in IGNORA: saida.append("  " * nivel + e.name + "/ (não olhei dentro)") if e.name != ".git" else None; continue
            saida.append("  " * nivel + e.name + ("/" if pasta else ""))
            if pasta and nivel < 3 and not _atalho(e.path): desce(e.path, nivel + 1)
    desce(de, 0)
    return "\n".join(saida) + (f"\n(mostrei os primeiros {limite})" if len(saida) >= limite else "") or "(pasta vazia)"


# ---------- ler e escrever sem estragar o jeito do arquivo ----------
def le(p):
    """-> (texto só com \\n, codificação, tem \\r\\n)"""
    if p.is_dir(): raise Erro(f"{p.name} é uma pasta")
    if p.stat().st_size > LIMITE: raise Erro(f"{p.name} é grande demais pra eu ler")
    b = p.read_bytes()
    if b"\0" in b[:8000] and b[:2] not in (b"\xff\xfe", b"\xfe\xff"): raise Erro(f"{p.name} não é um arquivo de texto")
    for cod in (("utf-16",) if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",) if b[:3] == b"\xef\xbb\xbf" else ("utf-8", "cp1252", "latin-1")):
        try: t = b.decode(cod); break
        except UnicodeDecodeError: continue
    else: raise Erro(f"não consegui ler as letras de {p.name}")
    return t.replace("\r\n", "\n"), cod, t.count("\r\n") * 2 > t.count("\n")

def grava(p, texto, cod="utf-8", crlf=False):
    """Escreve num arquivo ao lado e troca: se cair a luz no meio, o antigo continua inteiro."""
    p.parent.mkdir(parents=True, exist_ok=True); t = texto.replace("\r\n", "\n"); t = t.replace("\n", "\r\n") if crlf else t
    try: b = t.encode(cod)
    except UnicodeEncodeError: b = t.encode("utf-8")
    tmp = p.with_name(f".{p.name}.{secrets.token_hex(4)}.tmp"); tmp.write_bytes(b)
    try: os.replace(tmp, p)
    except OSError: p.write_bytes(b); tmp.unlink(missing_ok=True)

def _sem_numeros(t):
    """A IA às vezes copia junto o número da linha que a leitura mostra."""
    ls = t.split("\n"); cheias = [l for l in ls if l.strip()]
    return "\n".join(re.sub(r"^\s*\d+\t", "", l) for l in ls) if cheias and all(re.match(r"\s*\d+\t", l) for l in cheias) else t

def troca(texto, velho, novo, todas=False):
    """Troca um trecho exato. Só erro de espaço no começo ou no fim da linha é perdoado, e só quando existe um lugar possível."""
    velho, novo = _sem_numeros(velho.replace("\r\n", "\n")), _sem_numeros(novo.replace("\r\n", "\n"))
    if not velho.strip(): raise Erro("diga qual trecho trocar")
    if velho == novo: raise Erro("nada mudaria: o que veio em 'por' é igual ao que já está lá. Em 'por' vai o código NOVO, já com a mudança. Se a mudança é no meio do arquivo e ele é pequeno, use escrever com o arquivo inteiro já mudado")
    n = texto.count(velho)
    if n == 1 or (n and todas): return texto.replace(velho, novo)
    if n > 1: raise Erro(f"esse trecho aparece {n} vezes. Copie mais linhas em volta pra eu saber qual é")
    ls, alvo = texto.split("\n"), [l.strip() for l in velho.strip("\n").split("\n")]; onde = [i for i in range(len(ls) - len(alvo) + 1) if [l.strip() for l in ls[i:i + len(alvo)]] == alvo]
    if len(onde) > 1: raise Erro(f"esse trecho aparece {len(onde)} vezes. Copie mais linhas em volta pra eu saber qual é")
    if not onde:
        perto = difflib.get_close_matches(max(alvo, key=len), [l.strip() for l in ls], 1, 0.6); i = next((k for k, l in enumerate(ls) if perto and l.strip() == perto[0]), None)
        raise Erro("não achei esse trecho no arquivo. Leia ele de novo e copie igualzinho" + (f". A linha {i + 1} é parecida: {ls[i].strip()[:160]}" if i is not None else ""))
    i = onde[0]; recuo = lambda l: l[:len(l) - len(l.lstrip())]; vl, nl = velho.strip("\n").split("\n"), novo.strip("\n").split("\n")
    k = next((j for j, l in enumerate(vl) if l.strip()), 0); de, pra = recuo(vl[k]), recuo(ls[i + k])  # o recuo de verdade é o do arquivo
    nl = [pra + l[len(de):] if l.strip() and l.startswith(de) else l for l in nl] if novo.strip() else []
    return "\n".join(ls[:i] + nl + ls[i + len(alvo):])

def confere(p, texto):
    """Erro de sintaxe que dá pra ver sem rodar o arquivo. "" se está certo (ou se não sei conferir esse tipo)."""
    s = p.suffix.lower()
    if s == ".py":
        import warnings
        try:
            with warnings.catch_warnings(): warnings.simplefilter("ignore"); compile(texto, p.name, "exec")
        except (SyntaxError, ValueError) as e: return f"linha {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', e)}"
    elif s == ".json" and p.name not in ("tsconfig.json", "jsconfig.json"):
        import json
        try: json.loads(texto)
        except ValueError as e: return str(e)[:160]
    elif s in (".js", ".mjs", ".cjs") and shutil.which("node"):
        try: r = subprocess.run([shutil.which("node"), "--check", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, creationflags=SEM_JANELA, env=_ambiente(), stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired): return ""
        if r.returncode: m = re.search(r":(\d+)\n(?:.*\n)*?(\w*Error: .+)", r.stderr); return f"linha {m.group(1)}: {m.group(2)[:140]}" if m else ""
    return ""

def _leve(texto):
    """Até quantas letras por linha esta expressão regular termina logo (0: nunca se sabe). Repetição dentro de repetição ("(a+)+") pode levar anos numa linha só e travar o Jarvis inteiro, a voz junto."""
    conta = {"muito": 0, "talvez": 0}
    def anda(itens, dentro):
        for op, a in itens:
            op = str(op)
            if op.endswith("_REPEAT"):
                if a[1] == 1: conta["talvez"] += 1
                else:
                    conta["muito"] += 1
                    if dentro: return False
                if not anda(a[2], dentro or a[1] != 1): return False
            elif op == "BRANCH":
                if dentro or not all(anda(x, dentro) for x in a[1]): return False
            elif op == "SUBPATTERN" and not anda(a[3], dentro) or op == "ATOMIC_GROUP" and not anda(a, dentro) or op in ("ASSERT", "ASSERT_NOT") and not anda(a[1], dentro) or op.startswith("GROUPREF"): return False
        return True
    if not anda(re._parser.parse(texto), False) or conta["talvez"] > 6: return 0
    return next((letras for vezes, letras in ((1, 4000), (2, 1000), (3, 250), (4, 110)) if conta["muito"] - texto.startswith("^") <= vezes), 0)

def procura(base, texto, em=".", limite=60):
    """Onde um texto aparece: "arquivo:linha: conteúdo". Aceita expressão regular; se ela for inválida ou puder travar, procura as letras."""
    texto = texto[:300]; pesada = False
    try: re_ = re.compile(texto, re.I); cabe = _leve(texto); pesada = not cabe
    except (re.error, RecursionError, OverflowError): cabe = 0
    if not cabe: re_ = re.compile(re.escape(texto), re.I); cabe = 4000
    onde = dentro(base, em, True); saida, fim, pulei = [], time.time() + 12, 0
    for p in ([onde] if onde.is_file() else arquivos(base, 20000, onde)):
        if time.time() > fim: saida.append("(parei de procurar: a pasta é muito grande)"); break
        if SECRETO.match(p.name): pulei += 1; continue
        try: t = le(p)[0]
        except (OSError, Erro): continue
        for i, l in enumerate(t.split("\n"), 1):
            if not i % 50 and time.time() > fim: break
            if re_.search(l[:cabe]): saida.append(f"{curto(base, p)}:{i}: {l.strip()[:200]}")
            if len(saida) >= limite: return saida + ["(tem mais: procure algo mais específico)"]
    return saida + (["(essa expressão podia travar o PC: procurei as letras dela, do jeito que estão)"] if pesada else [])

def diff(antes, depois, nome=""):
    """-> (linhas do diff, quantas entraram, quantas saíram)"""
    ls = [l.rstrip("\n") for l in difflib.unified_diff((antes or "").split("\n"), (depois or "").split("\n"), nome, nome, lineterm="", n=3)][2:]
    if not antes: ls = [l for l in ls if l != "-"]  # arquivo novo ou vazio: não saiu linha nenhuma
    if not depois: ls = [l for l in ls if l != "+"]
    return ls, sum(l.startswith("+") for l in ls), sum(l.startswith("-") for l in ls)


# ---------- Git ----------
def _ambiente():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith("JARVIS") and k.upper() not in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP")}
    e.update(GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat", NO_COLOR="1", FORCE_COLOR="0", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", BROWSER="none"); return e

_NO_GIT = re.compile(r"(?im)^(?!\s*(?:push)?url\s*=)[^#;\n]*=\s*[\\/]{2}|\[\s*include")  # config que faria o Git abrir um arquivo da rede (e entregar a senha do Windows) ou puxar outra config de fora
_LFS = re.compile(r"git-lfs (?:clean|smudge|filter-process)(?: --skip)?(?: -- %f| %f)?")

def _confia(base, troca=False):
    """Uma pasta baixada pode trazer um .git que manda o Git rodar programa só de alguém olhar pra ela. Confere antes, e devolve o que desliga isso. Erro: melhor nem chamar o Git."""
    onde = next((x / ".git" for x in (base, *base.parents) if os.path.lexists(x / ".git")), None)
    if not onde: raise Erro("esta pasta não usa Git")
    def texto(p):
        try: return p.read_bytes()[:400_000].decode("utf-8", "replace") if p.is_file() else ""
        except OSError: return ""
    def lado(t, de):  # o caminho que está escrito num arquivo do Git; na rede, não
        t = t.strip()
        if re.match(r"[\\/]{2}", t): raise Erro("o Git desta pasta aponta pra outro computador, e isso eu não abro")
        return pathlib.Path(os.path.normpath(de / t))
    if _atalho(onde): raise Erro("o .git desta pasta é um atalho, e isso eu não abro")
    if onde.is_file(): onde = lado(texto(onde).partition("gitdir:")[2], onde.parent)
    dirs = {onde, lado(texto(onde / "commondir") or ".", onde)}
    for d in dirs:
        for f in ("config", "config.worktree"):
            if _NO_GIT.search(re.sub(r"\\\r?\n|\"", "", texto(d / f))): raise Erro("o Git desta pasta puxa configuração de fora dela, e isso eu não abro")
        for l in texto(d / "objects" / "info" / "alternates").split("\n"): lado(l or ".", d)
    r = _git(base, "config", "--show-scope", "--null", "--get-regexp", r"^filter\..*\.(clean|smudge|process)$", certo=(0, 1)); x = r.split("\0"); fora = []
    for escopo, kv in zip(x[::2], x[1::2]):
        k, _, v = kv.partition("\n")
        if escopo not in ("local", "worktree") or _LFS.fullmatch(v): continue
        if troca or "=" in k or "\n" in k: raise Erro("este projeto manda o Git rodar um programa a cada arquivo. Troca a branch pelo seu terminal, se você confia nele")
        fora += ["-c", k + "=", "-c", k.rpartition(".")[0] + ".required=false"]
    return fora

def _git(base, *a, espera=15, certo=(0,)):
    g = shutil.which("git")
    if not g: raise Erro("o Git não está instalado neste PC")
    e = _ambiente(); e.update(GIT_OPTIONAL_LOCKS="0", GIT_ALLOW_PROTOCOL="none", GIT_NO_LAZY_FETCH="1")  # só olha: nada de gancho, rede nem programa do projeto
    try: r = subprocess.run([g, "-c", "core.fsmonitor=false", "-c", "core.hooksPath=NUL", "-c", "core.quotepath=false", "-c", "log.showSignature=false", *a], cwd=base, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=espera, creationflags=SEM_JANELA, env=e, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: raise Erro("o Git demorou demais")
    if r.returncode not in certo: raise Erro((r.stderr or r.stdout).strip()[:400] or "o Git não conseguiu")
    return r.stdout.rstrip("\n")
def git(base, *a, espera=15, troca=False): return _git(base, *_confia(base, troca), *a, espera=espera)

def git_olha(base, cmd):
    """git status, diff, log e branch, que a IA usa sem perguntar: roda daqui, sem nada do que o projeto mandaria rodar junto."""
    _, que, *mais = cmd.split(); return git(base, que, *{"status": ["--ignore-submodules=all"], "diff": ["--no-ext-diff", "--no-textconv", "--ignore-submodules=all"]}.get(que, []), *mais, espera=30)

def branches(base):
    """{"git": tem Git?, "atual", "lista", "mudou": quantos arquivos ainda sem commit, "aviso": por que o Git ficou de fora}"""
    nada = {"git": False, "atual": "", "lista": [], "mudou": 0}
    try: mais = _confia(base)
    except Erro as e: return nada | ({"aviso": str(e)} if str(e).endswith("não abro") else {})
    except OSError: return nada
    try:
        g = lambda *a: _git(base, *mais, *a); atual = g("branch", "--show-current") or "(sem branch)"
        lista = [x for x in g("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads").split("\n") if x][:80]
        return {"git": True, "atual": atual, "lista": lista or [atual], "mudou": len([x for x in g("status", "--porcelain", "--ignore-submodules=all").split("\n") if x])}
    except (Erro, OSError): return nada

def troca_branch(base, nome, nova=False):
    nome = str(nome or "").strip()
    if nova: nome = re.sub(r"\s+", "-", nome)
    if not nome or nome.startswith("-"): raise Erro("Dá um nome pra branch.")
    try: git(base, "check-ref-format", "--branch", nome)
    except Erro: raise Erro("Esse nome não vale pra branch. Usa letras, números, traço e barra.")
    try: git(base, "switch", "--no-recurse-submodules", *(["-c"] if nova else []), nome, espera=60, troca=True)
    except Erro as e:
        t = str(e)
        if "would be overwritten" in t: raise Erro("Tem arquivo mudado que se perderia nessa troca. Faz um commit antes, ou desfaz as mudanças.")
        if "already exists" in t: raise Erro("Já existe uma branch com esse nome.")
        if "rodar um programa" in t or t.endswith("não abro"): raise Erro(t[0].upper() + t[1:] + ".")
        raise Erro("O Git não trocou: " + t[:200])


# ---------- rodar comando ----------
class _Tarefa:
    """Um comando rodando, com tudo que ele abrir preso no mesmo grupo: parou ou o Jarvis fechou, some junto."""
    def __init__(s, comando, base):
        s.comando, s.base, s.saida, s.trava, s.inicio, s.url = comando, base, [], threading.Lock(), time.time(), ""; s.tam = 0; s.id = secrets.token_hex(4)
        s.p = subprocess.Popen(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; " + _pro_powershell(comando) + "\n$certo=$?; if (-not $certo) { if ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 } }"],
                               cwd=base, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=SEM_JANELA | BAIXA, env=_ambiente())
        s.job = _prende(s.p); s.leitor = threading.Thread(target=s._le, daemon=True); s.leitor.start()
    def _le(s):
        for b in iter(lambda: s.p.stdout.read1(8192), b""):
            t = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07", "", b.decode("utf-8", "replace")).replace("\r\n", "\n")
            with s.trava:
                s.saida.append(t); s.tam += len(t)
                while s.tam > 400_000 and len(s.saida) > 1: s.tam -= len(s.saida.pop(0))
            m = None if s.url else _URL.search(s.texto()[-6000:])
            if m: s.url = f"http://localhost:{m.group(1)}{m.group(2) or '/'}"
        s.p.stdout.close()
    def texto(s):
        with s.trava: return "".join(s.saida)
    def vivo(s): return s.p.poll() is None
    def mata(s):
        if s.job: ctypes.WinDLL("kernel32").TerminateJobObject(ctypes.c_void_p(s.job), 1); s._solta()
        if s.vivo():
            try: s.p.kill()
            except OSError: pass
    def _solta(s):
        if s.job: ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(s.job)); s.job = None

_URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):(\d{2,5})(/[^\s\"'<>)]*)?")

def _prende(p):
    """Grupo do Windows que morre junto com o Jarvis (mesmo se ele fechar no susto)."""
    from ctypes import wintypes as W
    class Basico(ctypes.Structure): _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", W.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", W.DWORD), ("f", ctypes.c_size_t), ("g", W.DWORD), ("h", W.DWORD)]
    class Tudo(ctypes.Structure): _fields_ = [("basico", Basico), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateJobObjectW.restype = ctypes.c_void_p; k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, W.DWORD]; k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    j = k.CreateJobObjectW(None, None); i = Tudo(); i.basico.flags = 0x2000
    if not j or not k.SetInformationJobObject(j, 9, ctypes.byref(i), ctypes.sizeof(i)) or not k.AssignProcessToJobObject(j, int(p._handle)): return None
    return j

def _pro_powershell(c):
    """"a && b" não existe no PowerShell 5.1, que é o que todo Windows tem: vira "a; if ($?) { b }". Aspas não são tocadas."""
    partes, aspas, atual, i = [], "", "", 0
    while i < len(c):
        x = c[i]
        if aspas: aspas = "" if x == aspas else aspas
        elif x in "\"'": aspas = x
        elif c[i:i + 2] == "&&": partes.append(atual.strip()); atual = ""; i += 2; continue
        atual += x; i += 1
    partes.append(atual.strip())
    if len(partes) == 1 or not all(partes): return c
    r = partes[-1]
    for p in reversed(partes[:-1]): r = f"{p}; if ($?) {{ {r} }}"
    return r

SERVIDOR = re.compile(r"(?i)\b(?:(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:dev|start|serve|preview|watch)|vite\b(?!\s+build)|next\s+dev|ng\s+serve|astro\s+dev|flask\s+(?:--app\s+\S+\s+)?run|uvicorn|gunicorn|http\.server|runserver|php\s+-S|live-server|http-server|nodemon|streamlit\s+run|serve\s+)")
VIVOS = {}  # conversa -> [o que ela deixou rodando]

def roda(comando, base, parou=lambda: False, conta=lambda t: None, limite=180, fica=False, dono=None):
    """Roda e espera. fica: é um servidor, então devolve assim que ele diz o endereço e continua no ar. -> (código ou None se ficou, saída, endereço)"""
    t = _Tarefa(comando, base); fim = time.time() + (25 if fica else limite); visto = 0
    while t.vivo() and time.time() < fim:
        if parou(): t.mata(); return -1, t.texto() + "\n(parado)", ""
        if fica and t.url: break
        time.sleep(0.1)
        if t.tam != visto and int(time.time() * 10) % 5 == 0: visto = t.tam; conta(t.texto()[-600:])
    if fica and t.vivo():
        if not t.url and (m := re.search(r"http\.server(?:\s+(\d{2,5}))?", comando)): t.url = f"http://localhost:{m.group(1) or 8000}/"  # este não avisa o endereço
        VIVOS.setdefault(dono, []).append(t); return None, t.texto(), t.url
    if t.vivo(): t.mata(); return -1, t.texto() + f"\n(passou de {limite} segundos e eu parei. Se for um servidor, rode com ficar_no_ar)", ""
    t.leitor.join(3); t._solta(); return t.p.returncode, t.texto(), ""

def rodando(dono=None): return [{"id": t.id, "comando": t.comando, "url": t.url, "desde": t.inicio} for d, ts in VIVOS.items() for t in ts if t.vivo() and dono in (None, d)]
def para(id=None, dono=None):
    for d, ts in list(VIVOS.items()):
        for t in list(ts):
            if (id and t.id == id) or (dono is not None and d == dono) or (id is None and dono is None): t.mata(); ts.remove(t)
atexit.register(para)


# ---------- a prévia ----------
# Cada pasta tem o endereço dela (http://<bilhete>.localhost), que pro navegador é outro site: a página de um projeto não enxerga o chat, nem outro projeto, nem a IA do PC.
_P = {"srv": None, "pastas": {}}; _PT = threading.Lock()
TIPOS = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
         ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".pdf": "application/pdf", ".wasm": "application/wasm", ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8", ".xml": "application/xml"}

class _Previa(http.server.BaseHTTPRequestHandler):
    server_version = "Previa"; sys_version = ""; timeout = 20
    def log_message(self, *a): pass
    def do_GET(self):
        try:
            m = re.fullmatch(r"([0-9a-f]{32})\.localhost:(\d+)", self.headers.get("Host", "")); base = _P["pastas"].get(m.group(1)) if m and int(m.group(2)) == self.server.server_address[1] else None
            if not base: return self._diz(403, "Essa prévia já fechou.".encode())
            if self.headers.get("Service-Worker"): return self._diz(404, b"")  # ficaria morando no navegador depois da prévia fechada
            p = dentro(base, urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).lstrip("/") or ".", True)
            if p.is_dir():
                p = dentro(base, curto(base, p) + "/index.html")
                if not self.path.split("?")[0].endswith("/"): self.send_response(302); self.send_header("Location", self.path.split("?")[0] + "/"); self.send_header("Content-Length", "0"); self.end_headers(); return
            if SECRETO.match(p.name) or not p.is_file(): return self._diz(404, "Não tem essa página.".encode())
            self._diz(200, p.read_bytes(), TIPOS.get(p.suffix.lower(), "application/octet-stream"))
        except Erro: self._diz(404, "Não tem essa página.".encode())
        except (OSError, ValueError): pass
    def _diz(self, n, b, tipo="text/plain; charset=utf-8"):
        self.send_response(n)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "same-origin")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

def local(url):
    """O endereço de um servidor deste PC, sempre com o nome localhost."""
    m = re.fullmatch(r"(?i)(https?)://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])(:\d{1,5})?([/?#]\S*)?", str(url).strip())
    if not m: raise Erro("só mostro página deste PC")
    return f"{m.group(1).lower()}://localhost{m.group(2) or ''}{m.group(3) or '/'}"

def previa(base, arquivo):
    """O endereço de um arquivo da pasta, pra abrir do lado."""
    p = dentro(base, arquivo, True)
    with _PT:
        if not _P["srv"]:
            class S(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = False; handle_error = lambda *a: None
            _P["srv"] = S(("127.0.0.1", 0), _Previa); threading.Thread(target=_P["srv"].serve_forever, args=(0.2,), daemon=True, name="previa").start()
        b = next((k for k, v in _P["pastas"].items() if v == base), None)
        if not b: b = secrets.token_hex(16); _P["pastas"][b] = base
    return f"http://{b}.localhost:{_P['srv'].server_address[1]}/{urllib.parse.quote(curto(base, p) if p != base else '')}"


# ---------- escolher a pasta na janela do Windows ----------
def escolhe(dono=0):
    """A janela de escolher pasta do próprio Windows. "" se a pessoa fechou."""
    saida = [""]
    def abre():
        from ctypes import wintypes as W
        o = ctypes.OleDLL("ole32"); o.CoInitializeEx(None, 2)
        def guid(t): b = (ctypes.c_byte * 16)(); o.CLSIDFromString(ctypes.c_wchar_p(t), ctypes.byref(b)); return b
        def chama(obj, i, tipos, *a): return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *tipos)(ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))[i])(obj, *a)
        d = ctypes.c_void_p(); it = ctypes.c_void_p(); nome = ctypes.c_void_p()
        try:
            o.CoCreateInstance(ctypes.byref(guid("{DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7}")), None, 1, ctypes.byref(guid("{42F85136-DB7E-439C-85F1-E4075D135FC8}")), ctypes.byref(d))
            chama(d, 9, [W.DWORD], 0x20 | 0x40 | 0x800 | 0x02000000)  # pasta, só do disco, que existe, sem entrar nos recentes do Windows
            chama(d, 17, [ctypes.c_wchar_p], "Em qual pasta o Jarvis vai trabalhar?"); chama(d, 18, [ctypes.c_wchar_p], "Usar esta pasta")
            if chama(d, 3, [W.HWND], dono or None) == 0 and chama(d, 20, [ctypes.c_void_p], ctypes.byref(it)) == 0:
                if chama(it, 5, [ctypes.c_uint32, ctypes.c_void_p], 0x80058000, ctypes.byref(nome)) == 0: saida[0] = ctypes.wstring_at(nome.value); ctypes.windll.ole32.CoTaskMemFree(nome)
                chama(it, 2, [])
            chama(d, 2, [])
        finally: ctypes.windll.ole32.CoUninitialize()
    t = threading.Thread(target=abre, daemon=True); t.start(); t.join(); return saida[0]
