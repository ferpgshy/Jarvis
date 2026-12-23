"""A prova do Code: experimenta de verdade o que a IA mudou, numa cópia do projeto, e guarda o que saiu na tela.
A IA só sugere os comandos. Aqui passa só "python arquivo.py ...", "node arquivo.js ..." ou uma função do projeto chamada com valores prontos: nada de código solto."""
import ast, os, pathlib, re, shutil, sys, tempfile
import pasta_code as pasta

MAIS_ARQUIVOS, MAIS_BYTES, LINHAS = 400, 20_000_000, 14
_CONVERSA = re.compile(r"\binput\s*\(|\b(?:flask|django|fastapi|uvicorn|http\.server|socketserver|tkinter|pygame|PyQt\d|PySide\d|streamlit|selenium|playwright|smtplib|requests|urllib|socket|discord|telegram)\b|\bprocess\.stdin\b|\breadline\b|\b(?:express|electron|puppeteer|axios|fetch)\b")  # espera alguém, abre janela ou fala com a internet: não é pra rodar sozinho
_ARGS = re.compile(r"""(?:\s+(?:"[^"$`\u2018-\u201f]*"|'[^'$`\u2018-\u201f]*'|[^\s"'$`;&|<>(){}@#\u2018-\u201f][^\s"'$`;&|<>(){}\u2018-\u201f]*))*""")  # valores prontos: nada que o PowerShell vá calcular ou rodar junto

def tipo(base, mexidos):
    """Como dá pra experimentar o que mudou. -> ("terminal"|"funcao", arquivos) ou ("", [])"""
    term, fun = [], []
    for n in mexidos:
        p = base / n
        if p.suffix.lower() not in (".py", ".js", ".mjs") or re.search(r"(?i)(?:^|/)(?:test_|tests?/)|[._-](?:test|spec)\.", n): continue
        try: t = pasta.le(p)[0]
        except (OSError, pasta.Erro): continue
        if _CONVERSA.search(t) or re.search(r"\b(?:document|window)\.", t): return "", []
        if re.search(r"\bsys\.argv\b|\bargparse\b|\bprocess\.argv\b", t): term.append(n)
        elif p.suffix.lower() == ".py" and "/" not in n and re.search(r"(?m)^def \w+", t): fun.append(n)
    return ("terminal", term) if term else ("funcao", fun) if fun else ("", [])

def _so_chama(codigo, base):
    """import arquivo; print(arquivo.funcao("valor")) e mais nada."""
    try: a = ast.parse(codigo)
    except (SyntaxError, ValueError): return False
    meus = set()
    for x in a.body:
        if isinstance(x, ast.Import) and all(y.asname is None and re.fullmatch(r"\w+", y.name) and y.name not in sys.stdlib_module_names and (base / (y.name + ".py")).is_file() for y in x.names): meus |= {y.name for y in x.names}; continue
        if not isinstance(x, ast.Expr) or not isinstance(x.value, ast.Call): return False
        c = x.value
        if isinstance(c.func, ast.Name) and c.func.id == "print" and not c.keywords and len(c.args) == 1: c = c.args[0]
        if not (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and c.func.value.id in meus and not c.func.attr.startswith("_")): return False
        for v in [*c.args, *(k.value for k in c.keywords)]:
            try: ast.literal_eval(v)
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError): return False
    return bool(meus)

def serve(cmd, base):
    """Este comando pode rodar na cópia?"""
    if len(cmd) > 400: return False
    if m := re.fullmatch(r'python -c "([^"$`\n\u2018-\u201f]+)"', cmd): return _so_chama(m.group(1), base)
    m = re.fullmatch(r"(?:python|node) ([\w./\\]+[\w./\\-]*\.(?:py|js|mjs))( .*)?", cmd)
    if not m or not _ARGS.fullmatch(m.group(2) or ""): return False
    try: return pasta.dentro(base, m.group(1), True).is_file() and m.group(1).lower().endswith(".py") == cmd.startswith("python")
    except (pasta.Erro, OSError): return False

def comandos(texto, base):
    """As linhas da resposta da IA que são comando e podem rodar, sem repetir em seguida."""
    saida = []
    for l in texto.split("\n"):
        l = re.sub(r"^\s*(?:\d+[.)]|[-*>$])\s*", "", l).strip().strip("`").strip()
        if serve(l, base) and (not saida or saida[-1] != l) and not (" -c " in l and l in saida): saida.append(l)
    return saida[:LINHAS]

def copia(base):
    """Uma cópia do projeto, sem senha, sem Git e sem as pastas geradas. None se ele é grande demais."""
    d = pathlib.Path(tempfile.mkdtemp(prefix="jarvis_code_")); soma = 0
    try:
        for i, p in enumerate(pasta.arquivos(base, MAIS_ARQUIVOS + 1)):
            if i >= MAIS_ARQUIVOS: raise pasta.Erro("projeto grande")
            if pasta.SECRETO.match(p.name) or p.is_symlink(): continue
            soma += p.stat().st_size
            if soma > MAIS_BYTES: raise pasta.Erro("projeto grande")
            q = d / p.relative_to(base); q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, q)
        return d
    except (OSError, pasta.Erro): joga(d); return None
def joga(d): shutil.rmtree(d, ignore_errors=True)

def quebras(saida):
    """Os comandos que terminaram em erro do próprio programa. Isto quem vê é o código, não a IA. -> [(comando, erro)]"""
    achou = []
    for b in re.split(r"(?m)^> (?=python |node )", saida)[1:]:
        c, _, t = b.partition("\n"); m = re.findall(r"(?m)^(?:Uncaught )?([A-Za-z_.]*(?:Error|Exception|Exit|Interrupt)\b.*)$", t)
        if m and ("Traceback (most recent call last)" in t or re.search(r"(?m)^\s+at .+:\d+", t)) and m[-1] not in [e for _, e in achou]: achou.append((c, m[-1][:200]))
    return achou

def roda(cmds, base, parou=lambda: False):
    """-> a saída, comando por comando. "" se não deu pra experimentar aqui"""
    d = copia(base)
    if not d: return ""
    py = next((str(base / x) for x in (r".venv\Scripts\python.exe", r"venv\Scripts\python.exe") if (base / x).is_file()), ""); saida = []
    try:
        for c in cmds:
            if parou(): return ""
            cod, t, _ = pasta.roda("& '" + py.replace("'", "''") + "'" + c[6:] if py and c.startswith("python") else c, d, parou, limite=15)
            if cod and re.search(r"(?i)CommandNotFoundException|Microsoft Store|is not recognized|não é reconhecido|nao e reconhecido", t): return ""  # este PC não tem Python ou Node
            t = t.strip().replace(str(d), "."); saida.append(f"> {c}\n{(t if len(t) < 900 else t[:300] + chr(10) + '...' + chr(10) + t[-500:]) or '(não escreveu nada)'}")
        return "\n".join(saida)
    finally: joga(d)
