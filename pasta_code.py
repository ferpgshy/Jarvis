"""A pasta em que o Code trabalha: achar e ler arquivo sem sair dela, branch do Git, rodar comando, mostrar a página pronta e desfazer.
Nada aqui decide sozinho: quem chama é a IA (com a permissão da pessoa, em codigo.py) ou um clique na janela."""
import atexit, ctypes, difflib, html, http.server, json, os, pathlib, re, secrets, shutil, subprocess, threading, time, urllib.parse
import caminhos, previa_viva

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
    if t.replace("/", "\\").startswith("\\\\"):  # só de olhar um caminho de rede, o Windows entrega a senha embaralhada pra máquina de lá
        import chat_servidor
        if chat_servidor.de_longe(): raise Erro("Pasta de rede só dá pra escolher na janela do Jarvis, no PC.")
    p = pathlib.Path(t)
    if not p.is_absolute() or not p.is_dir(): raise Erro("Não achei essa pasta. Copia o caminho inteiro, tipo C:\\Projetos\\meu-site.")
    p = p.resolve(); win = pathlib.Path(os.environ.get("SystemRoot", r"C:\Windows")).resolve()
    if p.parent == p: raise Erro("Isso é o disco inteiro. Escolhe a pasta de um projeto.")
    if p == win or win in p.parents: raise Erro("Essa é a pasta do Windows. Escolhe a pasta de um projeto.")
    if _do_jarvis(p): raise Erro("Aí ficam as chaves e as conversas do Jarvis. Escolhe a pasta de um projeto.")
    return p

def _do_jarvis(p):
    """A pasta onde o Jarvis guarda chaves, conversas e o segredo da própria janela: nem a IA nem o site mexem nela pelo Code."""
    d = os.path.normcase(str(caminhos.DADOS.resolve())); x = os.path.normcase(str(p)); return x == d or x.startswith(d + os.sep)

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
    if _do_jarvis(r): raise Erro("aí ficam as chaves e as conversas do Jarvis: ali dentro eu não leio nem mudo nada")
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
        ps[:] = sorted((x for x in ps if x.lower() not in IGNORA and not _atalho(os.path.join(raiz, x)) and not _do_jarvis(os.path.join(raiz, x))), key=str.lower)
        for f in sorted(fs, key=str.lower):
            if _atalho(os.path.join(raiz, f)): continue
            yield pathlib.Path(raiz) / f; n += 1
            if n >= limite: return

def pastas(base, limite=1500):
    """(as pastas do projeto, até as vazias; as de coisa gerada, que aparecem fechadas)"""
    xs, fora = [], []
    for raiz, ps, _ in os.walk(base, followlinks=False):
        for x in sorted(ps, key=str.lower):
            p = pathlib.Path(raiz) / x; gerada = x.lower() in IGNORA or _atalho(p)
            if x.lower() not in (".git", ".hg", ".svn"): (fora if gerada else xs).append(curto(base, p))
            if gerada: ps.remove(x)
        if len(xs) >= limite: break
    return xs[:limite], fora[:60]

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

_NOVIDADE = re.compile(r"\s*(?:async\s+)?(?:def|class|function|elif)\s*\(?\w[^\n]*|\s*(?:export\s+)?(?:const|let|var)\s+\w+\s*=[^\n]*(?:=>|function)[^\n]*")
def _emenda(texto, novo):
    """A IA mandou nos dois campos o trecho já com a função nova dentro: acha onde o pedaço antigo está hoje e põe a novidade junto dele.
    Só quando não tem dúvida: o que sobra é uma função (ou caso) inteira que o arquivo ainda não tem, logo depois ou logo antes de linhas que ele tem, uma vez só. "" se não dá."""
    nl, tl = novo.strip("\n").split("\n"), texto.split("\n"); vezes = lambda ls: [i for i in range(len(tl) - len(ls) + 1) if tl[i:i + len(ls)] == ls]
    for k in range(len(nl) - 1, 0, -1):
        for antigo, resto, fim in ((nl[:k], nl[k:], True), (nl[-k:], nl[:-k], False)):
            onde = vezes(antigo) if sum(len(x.strip()) for x in antigo) > 7 else []; cab = next((x for x in resto if x.strip()), "")
            if len(onde) != 1 or not (antigo[-1] if fim else antigo[0]).strip() or not _NOVIDADE.fullmatch(cab) or any(x.strip() and _NOVIDADE.fullmatch(x) and x in tl for x in resto): continue
            i = onde[0]; j = i + len(antigo); recuo = lambda l: len(l) - len(l.lstrip()); vizinha = next((x for x in (tl[j:] if fim else reversed(tl[:i])) if x.strip()), "")
            if fim and recuo(vizinha) > recuo(cab): continue  # cairia no meio de outra função
            return "\n".join(tl[:j] + resto + tl[j:] if fim else tl[:i] + resto + tl[i:])
    return ""

def faltando(texto):
    """Nomes que este Python usa e que não vêm de lugar nenhum: chamou uma função que ninguém escreveu, ou esqueceu o import. Na dúvida, não acusa."""
    import ast, builtins
    try: a = ast.parse(texto)
    except (SyntaxError, ValueError, RecursionError): return []
    tem, usa = {*dir(builtins), "__file__", "__path__", "__builtins__", "__class__", "_"}, []
    for n in ast.walk(a):
        if isinstance(n, ast.Name): usa.append(n.id) if isinstance(n.ctx, ast.Load) else tem.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): tem.add(n.name)
        elif isinstance(n, ast.arg): tem.add(n.arg)
        elif isinstance(n, ast.ImportFrom) and any(x.name == "*" for x in n.names): return []
        elif isinstance(n, ast.alias): tem.add((n.asname or n.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name: tem.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)): tem.update(n.names)
        elif type(n).__name__ in ("MatchAs", "MatchStar", "TypeVar", "ParamSpec", "TypeVarTuple") and getattr(n, "name", None): tem.add(n.name)
        elif type(n).__name__ == "MatchMapping" and n.rest: tem.add(n.rest)
    return [x for x in dict.fromkeys(usa) if x not in tem] if not {"exec", "globals", "vars"} & set(usa) else []

def _parecido(ls, alvo, antes):
    """O pedaço do arquivo mais parecido com o que a IA quis trocar. "" se nada lembra."""
    maior = max(alvo, key=len); perto = difflib.get_close_matches(maior, [l.strip() for l in ls], 1, 0.6); i = next((k for k, l in enumerate(ls) if perto and l.strip() == perto[0]), None)
    if i is None: return ""
    de = max(0, i - alvo.index(maior) - 1); return antes + "\n".join(x[:300] for x in ls[de:de + min(len(alvo) + 2, 24)])

def troca(texto, velho, novo, todas=False):
    """Troca um trecho exato. Só erro de espaço no começo ou no fim da linha é perdoado, e só quando existe um lugar possível."""
    velho, novo = _sem_numeros(velho.replace("\r\n", "\n")), _sem_numeros(novo.replace("\r\n", "\n"))
    if not velho.strip(): raise Erro("diga qual trecho trocar")
    if velho == novo:
        r = _emenda(texto, novo)
        if r: return r
        raise Erro("não mudei nada, porque trocar e por vieram iguais. " + ("Esse trecho já está assim no arquivo" if velho in texto else "O arquivo ainda NÃO tem esse código novo") + ". Em trocar vai o trecho como ele está HOJE, e em por o mesmo trecho já com a mudança" + ("" if velho in texto else _parecido(texto.split("\n"), [l.strip() for l in velho.strip("\n").split("\n")], ". Hoje está assim, copie daqui:\n")))
    n = texto.count(velho)
    if n == 1 or (n and todas): return texto.replace(velho, novo)
    if n > 1: raise Erro(f"esse trecho aparece {n} vezes. Copie mais linhas em volta pra eu saber qual é")
    ls, alvo = texto.split("\n"), [l.strip() for l in velho.strip("\n").split("\n")]; onde = [i for i in range(len(ls) - len(alvo) + 1) if [l.strip() for l in ls[i:i + len(alvo)]] == alvo]
    if len(onde) > 1: raise Erro(f"esse trecho aparece {len(onde)} vezes. Copie mais linhas em volta pra eu saber qual é")
    if not onde:
        raise Erro("não achei esse trecho no arquivo" + (_parecido(ls, alvo, ". O mais parecido está assim hoje, copie daqui:\n") or ". Leia ele de novo e copie igualzinho"))
    i = onde[0]; recuo = lambda l: l[:len(l) - len(l.lstrip())]; vl, nl = velho.strip("\n").split("\n"), novo.strip("\n").split("\n")
    k = next((j for j, l in enumerate(vl) if l.strip()), 0); de, pra = recuo(vl[k]), recuo(ls[i + k])  # o recuo de verdade é o do arquivo
    nl = [pra + l[len(de):] if l.strip() and l.startswith(de) else l for l in nl] if novo.strip() else []
    return "\n".join(ls[:i] + nl + ls[i + len(alvo):])

PREVIA = pathlib.Path(__file__).resolve().parent / "janela_previa"
_JSX = re.compile(r"(?:\breturn|=>|[(=?:,&|])\s*\(?\s*<(?:[A-Za-z][\w.]*(?:\s[^<>]*)?/?>|>)")
def _tem_jsx(t):
    """<Tag> solta no código é JSX. Dentro de texto, de comentário ou de um /[&<>"]/ não é, e aí a página roda sem montar nada."""
    return bool(_JSX.search(t)) and bool(_JSX.search(_so_codigo(t)))
_PARA = re.compile(r"[\"'`/{}]"); _ASPAS = re.compile(r"""(["'])(?:\\.|(?!\1)[^\\\n])*\1"""); _MODELO = re.compile(r"(?s)(?:\\.|\$(?!\{)|[^`\\$])*(`|\$\{|$)"); _REGEX = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*")
def _so_codigo(t, linhas=False):
    """O JavaScript sem os textos, os comentários e as expressões regulares. linhas: o que sobra continua na linha em que estava."""
    saida, i, dentro_, fim = [], 0, [], ""  # dentro_: as chaves abertas em cada ${...}
    def poe(x):
        nonlocal fim
        saida.append(x); fim = (fim + x)[-12:]
    while m := _PARA.search(t, i):
        poe(t[i:m.start()]); i, c = m.start(), m.group()
        if t.startswith("/*", i):
            de, i = i, (t.find("*/", i + 2) + 1 or len(t)) + 1
            if linhas: saida.append("\n" * t.count("\n", de, i))
            continue
        if t.startswith("//", i) and not fim.endswith(":"): i = (t.find("\n", i) + 1 or len(t) + 1) - 1; continue
        x = _ASPAS.match(t, i) if c in "\"'" else _REGEX.match(t, i) if c == "/" and re.search(r"(?:^|[(,=:\[!&|?{};+>]|\breturn)\s*$", fim) and not re.search(r"</?$", fim) else None
        if x: poe('""'); i = x.end(); continue
        if c == "`" or c == "}" and dentro_ and not dentro_[-1]:
            if c == "}": dentro_.pop()
            x = _MODELO.match(t, i + 1); poe('""' if c == "`" else ")"); de, i = i, x.end()
            if linhas: saida.append("\n" * t.count("\n", de, i))
            if x.group(1) == "${": dentro_.append(0); poe("+(")
            continue
        if dentro_ and c in "{}": dentro_[-1] += 1 if c == "{" else -1
        poe(c); i += 1
    return "".join(saida) + t[i:]
_CRIA = re.compile(r"[{}]|(?m:^)[ \t]*(?:export[ \t]+(?:default[ \t]+)?)?(?:(const|let|class)[ \t]+(?!enum\b)|((?:async[ \t]+)?function\b[ \t]*\*?)[ \t]*)([A-Za-z_$][\w$]*)|(?m:^)[ \t]*import[ \t]+(?!type\b)([^\"'();=]*?)\s*\bfrom\b")
def repetidos(texto, nome="x.jsx"):
    """O que este JavaScript cria duas vezes no mesmo lugar: [(nome, linha da primeira, linha da segunda)]. O navegador recusa o arquivo inteiro por isso, e nem diz em qual arquivo foi.
    Quase sempre são duas versões do arquivo coladas uma na outra. Na dúvida (chave que não fecha), não acusa."""
    s = nome.lower().rsplit(".", 1)[-1]
    if s not in ("js", "jsx", "ts", "tsx", "mjs"): return []
    t = _so_codigo(texto.replace("\r\n", "\n"), True); modulo = s != "js" or bool(re.search(r"(?m)^\s*(?:import\b(?!\s*\()|export\b)", t)); fundo, viu, saida = 0, {}, []
    for m in _CRIA.finditer(t):
        if m.group() == "{": fundo += 1; continue
        if m.group() == "}":
            fundo -= 1
            if fundo < 0: return []
            continue
        if m.group(4) is not None:
            if fundo: continue
            x = m.group(4); ns = [y.split()[-1] for y in re.sub(r"\{.*?\}", "", x, flags=re.S).split(",") if y.strip()] + [y.split()[-1] for z in re.findall(r"\{(.*?)\}", x, re.S) for y in z.split(",") if y.strip() and not y.split()[0] == "type"]; tipo = "import"
        else:
            if fundo: continue
            ns, tipo = [m.group(3)], "funcao" if m.group(2) else "nome"
        l = t.count("\n", 0, m.start(3) if m.group(3) else m.start(4)) + 1
        for n in ns:
            if n in viu and not (tipo == viu[n][1] == "funcao" and (not modulo or s in ("ts", "tsx"))) and not (s in ("ts", "tsx") and "funcao" in (tipo, viu[n][1])): saida.append((n, viu[n][0], l))
            viu.setdefault(n, (l, tipo))
    return saida if fundo == 0 else []
def _diz_repetidos(rs):
    if not rs: return ""
    if len(rs) > 1: return f"linha {rs[0][2]}: o arquivo tem duas versões coladas uma na outra. Isto foi criado duas vezes: {', '.join(f'{n} (linhas {a} e {b})' for n, a, b in rs[:6])}. Fique com uma versão só"
    n, a, b = rs[0]; return f"linha {b}: {n} já foi criado na linha {a}. Fique com um só"
def versoes(texto, nome="x.jsx"):
    """Duas versões coladas no mesmo arquivo -> cada uma sozinha, a mais nova primeiro. Um pedaço igualzinho repetido -> o arquivo sem a repetição. [] se não dá pra separar com certeza."""
    texto = texto.replace("\r\n", "\n"); rs = repetidos(texto, nome); ls = texto.split("\n"); saida = []
    if not rs: return []
    corte = min(b for _, _, b in rs) - 1; limpo = _so_codigo(texto, True).split("\n")
    while corte > 0 and not limpo[corte - 1].strip() and ls[corte - 1].strip(): corte -= 1  # o comentário que abre a segunda versão é dela
    if len(rs) > 1 and corte > max(a for _, a, _ in rs[:1]): saida = ["\n".join(ls[corte:]), "\n".join(ls[:corte]) + "\n"]
    def bloco(l):  # do nome até a chave que ele abriu fechar
        i, f = l - 1, 0
        for k in range(i, len(limpo)):
            f += sum(limpo[k].count(c) for c in "{[(") - sum(limpo[k].count(c) for c in "}])")
            if f <= 0: return i, k + 1
        return i, i + 1
    fora = set()
    for _, a, b in rs:
        (i, j), (x, y) = bloco(a), bloco(b)
        if [l.strip() for l in ls[i:j]] == [l.strip() for l in ls[x:y]]: fora |= set(range(x, y))
    if fora: saida.append("\n".join(l for k, l in enumerate(ls) if k not in fora))
    return [v for v in saida if v.strip() and not repetidos(v, nome)]
def confere(p, texto):
    """Erro de sintaxe que dá pra ver sem rodar o arquivo. "" se está certo (ou se não sei conferir esse tipo)."""
    return _confere(p, texto) or _diz_repetidos(repetidos(texto, p.name))
def _confere(p, texto):
    """Erro de sintaxe que dá pra ver sem rodar o arquivo. "" se está certo (ou se não sei conferir esse tipo)."""
    s = p.suffix.lower()
    if s == ".py":
        import warnings
        try:
            with warnings.catch_warnings(): warnings.simplefilter("ignore"); compile(texto, p.name, "exec")
        except (SyntaxError, ValueError) as e: return f"linha {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', e)}"
    elif s == ".json" and p.name not in ("tsconfig.json", "jsconfig.json"):
        try: json.loads(texto)
        except ValueError as e: return str(e)[:160]
    elif shutil.which("node") and (s in (".jsx", ".tsx", ".ts") or s == ".js" and _tem_jsx(texto)):  # JSX e TypeScript o Node não lê sozinho
        try: return subprocess.run([shutil.which("node"), str(PREVIA / "confere.js"), str(p)], input=texto.encode("utf-8", "replace"), capture_output=True, timeout=10, creationflags=SEM_JANELA, env=_ambiente()).stdout.decode("utf-8", "replace")[:200]  # o texto vai junto: o do disco ainda pode ser o de antes
        except (OSError, subprocess.TimeoutExpired): return ""
    elif s in (".js", ".mjs", ".cjs") and shutil.which("node"):
        try: r = subprocess.run([shutil.which("node"), "--check", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, creationflags=SEM_JANELA, env=_ambiente(), stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired): return ""
        if r.returncode: m = re.search(r":(\d+)\n(?:.*\n)*?(\w*Error: .+)", r.stderr); return f"linha {m.group(1)}: {m.group(2)[:140]}" if m else ""
    return ""

def sem_tipos(texto):
    """Um .jsx com TypeScript no meio ("type Props", "x as string") não abre em lugar nenhum. -> o mesmo arquivo sem os tipos, ou "" se o erro é outro."""
    if not shutil.which("node"): return ""
    try: r = subprocess.run([shutil.which("node"), str(PREVIA / "tira_tipos.js")], input=texto.encode("utf-8"), capture_output=True, timeout=10, creationflags=SEM_JANELA, env=_ambiente()); return r.stdout.decode("utf-8", "replace").replace("\r\n", "\n") if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired): return ""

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
_P = {"srv": None, "pastas": {}, "pediu": {}, "troca": {}, "mortos": {}}; _PT = threading.Lock(); _L = threading.local()  # _L.vivo: o arquivo que a IA está escrevendo agora, só pra quem está vendo a prévia ao vivo
def _saindo(p): return getattr(_L, "vivo", None) and _L.vivo.get(p)
def _texto(p): x = _saindo(p); return x if x else le(p)[0]
TIPOS = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
         ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".pdf": "application/pdf", ".wasm": "application/wasm", ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8", ".xml": "application/xml"}

def _acha(base, raiz, caminho):
    """O "/x" de uma página -> o arquivo: na pasta da página, na raiz do projeto ou em public/. None se não tem."""
    for pai in dict.fromkeys((raiz, base, base / "public")):
        try: p = dentro(base, curto(base, pai) + "/" + caminho.lstrip("/"))
        except Erro: continue
        if _saindo(p) or p.is_file(): return None if SECRETO.match(p.name) else p

# ---------- quem usa quem ----------
_TEM_USO = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".html", ".htm", ".css", ".scss", ".sass", ".less", ".vue", ".svelte", ".astro", ".json", ".py"}
_NOTA = re.compile(r"<!--.*?-->|/\*.*?\*/|^[ \t]*//[^\n]*$", re.S | re.M); _CAMINHO = re.compile(r"""[^\s"'`()<>\[\]{}|,;=]+""")
_DE_PY = re.compile(r"(?m)^[ \t]*(?:from[ \t]+(\.*)([\w.]*)[ \t]+import[ \t]+([^\n#]+)|import[ \t]+([^\n#]+))")
_FINS = ("", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".cjs", ".json", ".css", ".scss", ".vue", ".svelte", "/index.jsx", "/index.tsx", "/index.js", "/index.ts")
def _pedidos(f, t, pais, pontas):
    """O que este arquivo pede: [(pastas onde procurar, da mais perto pra mais longe, [caminhos possíveis])]."""
    perto = [d / x if x else d for d in pais for x in ("", "src", "public", "public/src", "static", "templates")]
    if f.suffix.lower() == ".py":
        for m in _DE_PY.finditer(t):
            pontos, mod, nomes, soltos = m.groups(); limpa = lambda y: [z.split()[0] for z in re.split(r"[,()]", y or "") if z.strip()]; mods = [mod, *(f"{mod}.{n}" if mod else n for n in limpa(nomes))] if soltos is None else limpa(soltos); de = f.parent
            for _ in range(len(pontos or "") - 1): de = de.parent
            for x in mods:
                if x and x.rsplit(".", 1)[-1].lower() in pontas: x = x.replace(".", "/"); yield [de] if pontos else perto, [x + ".py", x + "/__init__.py"]
    if " " in "".join(pontas): t += "\n" + "\n".join(re.sub(" ", "%20", x) for x in re.findall(r"""["'(]([^"'()<>\n]* [^"'()<>\n]*)["')]""", t))
    for u in set(_CAMINHO.findall(t)):
        if "/" in u or "." in u:
            u = urllib.parse.unquote(re.split(r"[?#]", u)[0]); ponta = u.rstrip("/").rsplit("/", 1)[-1].lower()
            if re.match(r"(?i)[a-z][a-z0-9+.-]*:|//", u) or not (ponta in pontas or ponta.rsplit(".", 1)[0] in pontas): continue
            resto = u[2:] if u[:2] in ("@/", "~/") else u.lstrip("/"); yield [f.parent] if u.startswith(".") else perto, [resto + y for y in _FINS] + ([resto[:-3] + y for y in (".ts", ".tsx")] if resto.endswith(".js") else [])
def quem_usa(base, saem):
    """{arquivo que vai sair: [quem ainda precisa dele]}. Só conta quem ficaria sem: se "./ui/button" também acha o Button.jsx, o button.tsx pode ir."""
    norma = lambda p: os.path.normcase(os.path.normpath(p)); vai = {norma(base / n): n for n in saem}; r = {}
    pontas = {x.lower() for n in saem for p in [pathlib.PurePosixPath(n)] for x in (p.name, p.stem, *([p.parent.name] if p.stem.lower() in ("index", "__init__") else []))}
    for f in arquivos(base, 4000) if vai else ():
        if f.suffix.lower() not in _TEM_USO or f.name.lower() == "package-lock.json" or norma(f) in vai: continue
        try:
            if f.stat().st_size > 400_000: continue
            t = _NOTA.sub(" ", le(f)[0])
        except (OSError, Erro): continue
        for casas, nomes in _pedidos(f, t, [d for d in f.parents if d == base or base in d.parents], pontas):
            for d in casas:
                acho = {norma(d / n) for n in nomes if n and os.path.isfile(d / n)}
                if not acho: continue
                for x in acho if acho <= vai.keys() else ():
                    if curto(base, f) not in r.setdefault(vai[x], []): r[vai[x]].append(curto(base, f))
                break
    return r

# Projeto em React, JSX ou TypeScript só abre no navegador depois de "npm install" e "build". Na prévia, o janela_previa/monta.js faz isso na hora, dentro da página.
_IMPORTA = re.compile(r"""(?m)(?:^|;)\s*(?:import|export)\b[^'"`;()]*?["']([^'"\n]+)["']""")
def _precisa_montar(base, raiz, p, mapa, vistos=()):
    """Este script só abre montado? (JSX, TypeScript, import de biblioteca ou de .css, ou outro arquivo dele que é assim)"""
    if p.suffix.lower() in (".jsx", ".tsx", ".ts"): return True
    if p.suffix.lower() not in (".js", ".mjs") or p in vistos or len(vistos) > 40: return False
    try: t = _texto(p)
    except (OSError, Erro): return False
    if _tem_jsx(t): return True
    for q in _IMPORTA.findall(t):
        if re.match(r"(?i)https?:|//", q): continue
        if not re.match(r"\.{0,2}/", q):
            if mapa: continue
            return True
        if pathlib.PurePosixPath(q).suffix.lower() not in (".js", ".mjs"): return True
        outro = _acha(base, raiz, urllib.parse.urljoin("/" + (curto(raiz, p) if raiz in p.parents else curto(base, p)), q))
        if outro and _precisa_montar(base, raiz, outro, mapa, (*vistos, p)): return True
    return False

_SCRIPT = re.compile(r"(?is)<script\b([^>]*)>\s*</script\s*>"); _SRC = re.compile(r"""(?i)\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""")
def _entradas(base, raiz, pagina, t):
    """-> (os scripts desta página que precisam ser montados, a página sem eles)"""
    if re.search(r"(?i)text/babel", t): return [], t  # já trouxe quem monta
    mapa, achei = bool(re.search(r"(?i)type\s*=\s*[\"']?importmap", t)), []
    def troca(m):
        s = _SRC.search(m.group(1)); src = next((x for x in s.groups() if x is not None), "").split("?")[0] if s else ""
        if not src or re.match(r"(?i)[a-z][\w+.-]*:|//", src): return m.group()
        src = urllib.parse.unquote(urllib.parse.urljoin(pagina, src)); p = _acha(base, raiz, src)
        if not p or not _precisa_montar(base, raiz, p, mapa): return m.group()
        achei.append(src); return ""
    novo = _SCRIPT.sub(troca, t)
    if not achei and not _SCRIPT.search(t) and re.search(r"""(?i)\bid\s*=\s*["']?(?:root|app)\b""", t):  # feito com create-react-app: a página não cita o script
        p = next((base / "src" / f"{n}.{e}" for n in ("index", "main") for e in ("jsx", "tsx", "js", "ts") if (base / "src" / f"{n}.{e}").is_file()), None)
        if p and _precisa_montar(base, raiz, p, mapa): achei.append("/" + curto(base, p))
    return achei, novo

_DE_FORA = re.compile(r"""(?is)<(?:script|link)\b[^>]*?\b(?:src|href)\s*=\s*(?:"((?:https?:)?//[^"]*)"|'((?:https?:)?//[^']*)')[^>]*>(?:\s*</script\s*>)?""")
_DO_REACT = {"react": "Children,Component,Fragment,Profiler,PureComponent,StrictMode,Suspense,cloneElement,createContext,createElement,createFactory,createRef,forwardRef,isValidElement,lazy,memo,startTransition,useCallback,useContext,useDebugValue,useDeferredValue,useEffect,useId,useImperativeHandle,useInsertionEffect,useLayoutEffect,useMemo,useReducer,useRef,useState,useSyncExternalStore,useTransition,version",
             "react-dom": "createPortal,createRoot,findDOMNode,flushSync,hydrate,hydrateRoot,render,unmountComponentAtNode,unstable_batchedUpdates,version", "react-dom/client": "createRoot,hydrateRoot", "react/jsx-runtime": "Fragment,jsx,jsxs"}
def _pagina(base, raiz, pagina, p):
    """O .html como vai pra prévia: com quem avisa erro e, se precisa, com quem monta o React. O arquivo da pasta não muda."""
    viva = getattr(_L, "vivo", None) is not None
    t = _texto(p).replace("%PUBLIC_URL%", "")
    if viva: t = _DE_FORA.sub(lambda m: "" if time.time() - _P["mortos"].get(html.unescape(next(x for x in m.groups() if x is not None)), 0) < 60 else m.group(), t)  # não existe: esperar por ele de novo a cada pedaço travava a página
    entra, t = _entradas(base, raiz, pagina, t); poe = f'<script src="/__jarvis/olho.js"{" data-vivo" if viva else ""}></script>'
    if entra:
        versoes = {}
        for d in (base, raiz):
            try: j = json.loads(le(d / "package.json")[0]); versoes = {k: v for g in ("devDependencies", "dependencies") for k, v in (j.get(g) or {}).items() if isinstance(v, str)}; break
            except (OSError, Erro, ValueError, AttributeError): pass
        attr = lambda d: json.dumps(d).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        if not re.search(r"(?i)type\s*=\s*[\"']?importmap", t): poe += '<script type="importmap">' + json.dumps({"imports": {k: f"/__jarvis/{k.replace('/', '_')}.mjs" for k in _DO_REACT}}) + "</script>"
        poe += '<script src="/__jarvis/react.js"></script><script src="/__jarvis/sucrase.js"></script>' + f'<script src="/__jarvis/monta.js" data-entra="{attr(entra)}" data-versoes="{attr(versoes)}"{" data-vivo" if viva else ""}></script>'
    m = re.search(r"(?i)<head\b[^>]*>|<html\b[^>]*>|<!doctype[^>]*>", t); i = m.end() if m else 0
    m = re.search(r"(?i)<head\b[^>]*>", t); i = m.end() if m else i
    return t[:i] + poe + t[i:]

def _traz(base, raiz, quer, de):
    """O arquivo que um import pede, como o Vite acharia: com a terminação que faltou, ou o index da pasta. -> o que o monta.js usa"""
    q = "/src/" + quer[2:] if quer[:2] in ("@/", "~/") else urllib.parse.urljoin(de, quer)
    for fim in ("", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".json", "/index.jsx", "/index.tsx", "/index.js", "/index.ts"):
        p = _acha(base, raiz, q + fim)
        if p: break
    else:
        if getattr(_L, "vivo", None) is not None and re.match(r"\.{0,2}/|[@~]/", quer) and not re.search(r"(?i)\.(?:css|json|svg|png|jpe?g|webp|gif)$", quer): return {"url": q, "tipo": "falta"}  # ele ainda vai escrever este: a página se monta sem ele
        return {"erro": (f"Não achei {quer.lstrip('/')}." if de == "/" else f'{de.lstrip("/")} pede "{quer}", e esse arquivo não existe.')}
    s = p.suffix.lower(); tipo = "js" if s in (".js", ".jsx", ".ts", ".tsx", ".mjs") else "css" if s == ".css" else "json" if s == ".json" else "outro"
    return {"url": "/" + curto(base, p), "tipo": tipo, "texto": _texto(p) if tipo != "outro" else ""}

class _Previa(http.server.BaseHTTPRequestHandler):
    server_version = "Previa"; sys_version = ""; timeout = 20
    def log_message(self, *a): pass
    def do_GET(self):
        try:
            m = re.fullmatch(r"([0-9a-f]{32})\.localhost:(\d+)", self.headers.get("Host", "")); base, raiz, viva = _P["pastas"].get(m.group(1), (None, None, False)) if m and int(m.group(2)) == self.server.server_address[1] else (None, None, False)
            if not base: return self._diz(403, "Essa prévia já fechou.".encode())
            _L.vivo = previa_viva.textos(base) if viva else None
            if self.headers.get("Service-Worker"): return self._diz(404, b"")  # ficaria morando no navegador depois da prévia fechada
            u = urllib.parse.urlsplit(self.path); c = urllib.parse.unquote(u.path)
            if c.startswith("/__jarvis/"): return self._meu(base, raiz, c[10:], u.query)
            p = _acha(base, raiz, c + ("index.html" if c.endswith("/") else ""))
            if not p and not c.endswith("/") and _acha(base, raiz, c + "/index.html"): self.send_response(302); self.send_header("Location", u.path + "/"); self.send_header("Content-Length", "0"); self.end_headers(); return
            if not p and "text/html" in self.headers.get("Accept", "") and "." not in c.rsplit("/", 1)[-1]: c, p = "/", _acha(base, raiz, "index.html")  # página de um app de uma tela só (/produtos): quem escolhe a tela é ele
            if not p: return self._diz(404, "Não tem essa página.".encode())
            if p.suffix.lower() in (".html", ".htm"):
                try: self._anota(base, p); return self._diz(200, _pagina(base, raiz, c, p).encode("utf-8"), TIPOS[".html"])
                except Erro: pass  # grande demais, ou não é texto: vai do jeito que está
            self._anota(base, p); self._diz(200, self._no_lugar(p), TIPOS.get(p.suffix.lower(), "application/octet-stream"))
        except Erro: self._diz(404, "Não tem essa página.".encode())
        except (OSError, ValueError): pass
    def _anota(self, base, p):
        """O navegador escondido do Code diz quem ele é: assim dá pra saber que arquivos a página carrega de verdade."""
        m = re.search(r"JarvisOlho/([0-9a-f]{16})", self.headers.get("User-Agent", ""))
        if m and p and m.group(1) in _P["pediu"]: _P["pediu"][m.group(1)].add(curto(base, p))
    def _no_lugar(self, p):
        """O arquivo, ou a versão dele que o navegador escondido está experimentando: assim ninguém escreve na pasta da pessoa só pra testar."""
        b = self._trocado(p); x = _saindo(p); return x.encode("utf-8") if x else p.read_bytes() if b is None else b
    def _trocado(self, p): m = re.search(r"JarvisOlho/([0-9a-f]{16})", self.headers.get("User-Agent", "")); return _P["troca"].get(m.group(1), {}).get(p) if m else None
    def _meu(self, base, raiz, nome, q):
        """O que é do Jarvis dentro da prévia: quem monta o React e quem conta os erros."""
        if nome == "acha":
            q = {k: v[0] for k, v in urllib.parse.parse_qs(q).items()}
            try: d = _traz(base, raiz, q.get("quer", ""), q.get("de", "/"))
            except Erro as e: d = {"erro": str(e)}
            if d.get("url"):
                p = _acha(base, raiz, d["url"].split("?")[0]); self._anota(base, p); b = self._trocado(p)
                if b is not None and d.get("tipo") != "outro": d["texto"] = b.decode("utf-8")
            return self._diz(200, json.dumps(d, ensure_ascii=False).encode(), TIPOS[".json"])
        if nome == "morto" and _L.vivo is not None:
            if len(_P["mortos"]) > 60: _P["mortos"].clear()
            _P["mortos"][urllib.parse.unquote(q)[:600]] = time.time(); return self._diz(200, b"")
        if nome in ("olho.js", "monta.js", "react.js", "sucrase.js"): return self._diz(200, (PREVIA / nome).read_bytes(), TIPOS[".js"])
        k = next((k for k in _DO_REACT if nome == k.replace("/", "_") + ".mjs"), None)
        if not k: return self._diz(404, b"")
        self._diz(200, f"const R = globalThis.__jarvisReact[{json.dumps(k)}]; export default R; export const {{{_DO_REACT[k]}}} = R;".encode(), TIPOS[".js"])
    def _diz(self, n, b, tipo="text/plain; charset=utf-8"):
        self.send_response(n)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "same-origin")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

def vigia(troca=None):
    """Começa a anotar o que um navegador pede. -> a marca que ele leva no nome. troca: {arquivo: conteúdo} que só este navegador vê no lugar do que está na pasta"""
    m = secrets.token_hex(8); _P["pediu"][m] = set(); _P["troca"][m] = troca or {}; return m
def pediu(marca): _P["troca"].pop(marca, None); return sorted(_P["pediu"].pop(marca, ()))

def local(url):
    """O endereço de um servidor deste PC, sempre com o nome localhost."""
    m = re.fullmatch(r"(?i)(https?)://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])(:\d{1,5})?([/?#]\S*)?", str(url).strip())
    if not m: raise Erro("só mostro página deste PC")
    return f"{m.group(1).lower()}://localhost{m.group(2) or ''}{m.group(3) or '/'}"

def e_previa(url):
    """É o endereço de uma prévia que este Jarvis mesmo abriu?"""
    m = re.match(r"http://([0-9a-f]{32})\.localhost:(\d+)/", str(url)); return bool(m and _P["srv"] and m.group(1) in _P["pastas"] and int(m.group(2)) == _P["srv"].server_address[1])

def pagina(base, mudou=()):
    """A página que mostra este projeto: a que ele acabou de mexer, ou o index.html mais perto da raiz. "" se não tem."""
    xs = [n for n in mudou if n.lower().endswith((".html", ".htm")) and (base / n).is_file()] or [curto(base, x) for x in arquivos(base, 3000) if x.suffix.lower() in (".html", ".htm")]
    return min(xs, key=lambda n: (n.rsplit("/", 1)[-1].lower() != "index.html", n.count("/"), n), default="")

_USA = (".html", ".htm", ".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".css", ".scss")
def soltos(base, mudou):
    """Os arquivos de estilo e de src que ele acabou de fazer e ninguém no projeto usa: escreveu e esqueceu de importar."""
    quem = [n for n in mudou if n.lower().endswith(".css") or re.search(r"(?i)(?:^|/)src/.+\.(?:jsx?|tsx?)$", n) and not re.search(r"(?i)(?:^|/)(?:index|main)\.\w+$|\.(?:test|spec|config|d)\.\w+$", n)]
    if not quem: return []
    textos = {}
    for p in arquivos(base, 2000):
        if p.suffix.lower() in _USA:
            try: textos[curto(base, p)] = le(p)[0]
            except (OSError, Erro): pass
    def usado(n):
        f = n.rsplit("/", 1)[-1]; tronco = f if n.lower().endswith(".css") else f.rsplit(".", 1)[0]
        return any(m != n and re.search(r"""(?:["'/(=]|\./)""" + re.escape(tronco) + r"""(?:\.\w+)?(?:\?[^"'\s)]*)?["')\s>]""", t) for m, t in textos.items())
    return [n for n in quem if n in textos and textos[n].strip() and not usado(n) and not _do_shad(base, n)]

def _do_shad(base, n):
    """Componente oficial do shadcn/ui: fica no projeto esperando ser usado, e isso não é defeito."""
    if not re.search(r"(?:^|/)components/ui/[a-z0-9-]+\.tsx$", n): return False
    try: return "data-slot" in le(base / n)[0]
    except (OSError, Erro): return False
def fora(base, pagina, carregou, mudou):
    """Dos arquivos de tela que ele mexeu, os que a página não carregou e nenhuma outra página usa: mexer neles não muda nada pra quem olha. Quem diz o que carregou é o navegador."""
    quem = [n for n in mudou if n not in carregou and not _do_shad(base, n) and (n.lower().endswith(".css") or n.lower().endswith((".jsx", ".tsx")) and not re.search(r"\.(?:test|spec|stories)\.\w+$", n)) and (base / n).is_file()]
    if not quem or pagina not in carregou: return []
    outros = []
    for p in arquivos(base, 2000):  # citado por um arquivo que carregou (só abre num clique) ou por outra página: aí serve pra alguma coisa
        n = curto(base, p)
        if n in carregou and p.suffix.lower() in _USA or n != pagina and p.suffix.lower() in (".html", ".htm"):
            try: outros.append(le(p)[0])
            except (OSError, Erro): pass
    return [n for n in quem if not any(re.search(r"[\"'/(=]" + re.escape(n.rsplit("/", 1)[-1] if n.lower().endswith(".css") else n.rsplit("/", 1)[-1].rsplit(".", 1)[0]) + r"(?:\.\w+)?(?:\?[^\"'\s)]*)?[\"')\s>]", t) for t in outros)]
def sem_dono(base, pagina, carregou, classes):
    """Os .css do projeto que a página não carrega, mas que têm o estilo de classes que estão peladas nela."""
    saida = []
    for p in arquivos(base, 2000):
        n = curto(base, p)
        if p.suffix.lower() != ".css" or n in carregou: continue
        try: t = le(p)[0]
        except (OSError, Erro): continue
        if sum(1 for c in classes if re.search(r"\." + re.escape(c) + r"(?![\w-])", t)) >= min(2, len(classes) or 9): saida.append(n)
    return fora(base, pagina, carregou, saida)

def previa(base, arquivo, viva=False):
    """O endereço de um arquivo da pasta, pra abrir do lado. viva: a versão que se monta enquanto a IA escreve, num endereço só dela."""
    _L.vivo = previa_viva.textos(base) if viva else None
    try: return _previa(base, arquivo, viva)
    finally: _L.vivo = None
def _previa(base, arquivo, viva):
    p = dentro(base, arquivo); p = p if _saindo(p) else dentro(base, arquivo, True); raiz = base
    if p.name.lower() == "index.html" and p.parent != base:  # public/index.html que chama "/main.js": pra essa página, a raiz do site é a pasta dela
        try: t = _texto(p); raiz = p.parent if re.search(r"""(?i)\b(?:src|href)\s*=\s*["']?(?:/(?!/)|%PUBLIC_URL%)""", t) or _entradas(base, p.parent, "/", t)[0] else base
        except (OSError, Erro): pass
    with _PT:
        if not _P["srv"]:
            class S(http.server.ThreadingHTTPServer): daemon_threads = True; request_queue_size = 128; allow_reuse_address = False; handle_error = lambda *a: None  # com a fila de fábrica (5), a prévia e o navegador escondido juntos derrubavam pedido, e a página não montava
            _P["srv"] = S(("127.0.0.1", 0), _Previa); threading.Thread(target=_P["srv"].serve_forever, args=(0.2,), daemon=True, name="previa").start()
        b = next((k for k, v in _P["pastas"].items() if v == (base, raiz, viva)), None)
        if not b: b = secrets.token_hex(16); _P["pastas"][b] = (base, raiz, viva)
    c = curto(raiz, p) if p != base else ""
    return f"http://{b}.localhost:{_P['srv'].server_address[1]}/{urllib.parse.quote(c[:-10] if c.lower() == 'index.html' or c.lower().endswith('/index.html') else c)}"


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
