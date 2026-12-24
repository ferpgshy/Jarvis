"""A prévia se montando enquanto a IA escreve. O arquivo pela metade não abre: aqui ele é cortado no último ponto inteiro e o que ficou aberto é fechado.
Só a prévia ao vivo vê isto: na pasta da pessoa nada muda antes da hora. Quando não dá pra fechar, volta None, e a tela fica na última versão que abriu."""
import pathlib, re, threading

VALE = (".html", ".htm", ".css", ".js", ".mjs", ".jsx", ".ts", ".tsx"); GRANDE = 300_000
_T, _V = threading.Lock(), {}  # pasta -> o arquivo que está saindo agora nela

# ---------- onde dá pra cortar um JavaScript (com ou sem JSX), e o que ficou aberto ali ----------
_JS = re.compile(r"""(?s)\s+|//[^\n]*|/\*.*?(?:\*/|\Z)|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|=>|\?\.(?!\d)|\?\?=?|&&|\|\||\+\+|--|[A-Za-z_$][\w$]*|\d[\w.]*|.""")
_TAG = re.compile(r"""(?s)\s+|/\*.*?\*/|[\w$:.-]+|"[^"]*"|'[^']*'|/>|.""")
_TEXTO, _CRASE = re.compile(r"[^<{]+"), re.compile(r"(?s)(?:[^`\\$]|\\.|\$(?!\{))+"); _ABRE, _FECHA = re.compile(r"<([\w$.:-]*)"), re.compile(r"</\s*([\w$.:-]*)\s*>")
_REG = re.compile(r"/(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*")
_ESPERA = {"", "(", ",", "=", "?", ":", "&&", "||", "??", "{", "}", ";", "[", "=>", "!", "&", "|", "+", "-", "*", "%", "<", ">", "return", "case", "typeof", "default", "do", "else", "in", "of", "void", "delete", "await", "yield", "new", "export"}  # depois destes vem um valor: "<" abre tag, "/" abre regex
_NAO_ACABA = _ESPERA - {"}"} | {"const", "let", "var", "function", "class", "import", "from", "async", "extends", "if", "for", "while", "switch", "try", "as"}; _PAR = {")": "(", "]": "[", "}": "{"}

def _anda(t, jsx=True):
    """Passa pelo código. -> (o que está aberto no fim, (onde dá pra cortar, o que está aberto ali)). O que está aberto é uma corrente: (o de fora, tipo, nome, ternários esperando o ":"). None se o texto não fecha."""
    p, i, n, ant, ant2, bom = None, 0, len(t), "", "", (0, None)
    while i < n:
        k = p[1] if p else ""
        if k == "<":  # entre uma tag e outra
            m = _TEXTO.match(t, i)
            if m: i = m.end(); bom = (i, p); continue
            if t[i] == "{": p = (p, "{", "valor", 0); i += 1; ant = "{"; continue
            m = _FECHA.match(t, i)
            if m:
                if m.group(1) != p[2]: return None
                p = p[0]; i = m.end(); ant = ")"; bom = (i, p); continue
            if t.startswith("</", i): break
            m = _ABRE.match(t, i); p = (p, "t", m.group(1), 0); i = m.end(); continue
        if k == "t":  # dentro de uma tag, nos atributos
            m = _TAG.match(t, i); x = m.group(); i = m.end()
            if x == "/>": p = p[0]; ant = ")"; bom = (i, p)
            elif x == ">": p = (p[0], "<", p[2], 0); bom = (i, p)
            elif x == "{": p = (p, "{", "valor", 0); ant = "{"
            elif x in ('"', "'", "<"): break
            continue
        if k == "`":
            m = _CRASE.match(t, i)
            if m: i = m.end(); continue
            if t[i] == "`": p = p[0]; i += 1; ant = ")"; continue
            if t.startswith("${", i): p = (p, "{", "valor", 0); i += 2; ant = "{"; continue
            break
        m = _JS.match(t, i); x = m.group(); solto = k == "" or k == "{" and p[2] == ""
        if x.isspace() or x[:2] in ("//", "/*"):
            if "\n" in x and solto and ant and ant not in _NAO_ACABA and not (p and p[3]): bom = (i, p)
            i = m.end(); continue
        if x in ('"', "'"): break
        if x == "/" and ant in _ESPERA:
            m = _REG.match(t, i)
            if not m: break
            i = m.end(); ant = ")"; continue
        if x == "<" and jsx and ant in _ESPERA and re.match(r"[A-Za-z_$>]", t[i + 1:i + 2]): m = _ABRE.match(t, i); p = (p, "t", m.group(1), 0); i = m.end(); continue
        i = m.end()
        if x == "`": p = (p, "`", "", 0)
        elif x == "(": p = (p, "(", "chama" if (ant in (")", "]") or re.match(r"[\w$]", ant)) and ant2 != "function" and ant not in _NAO_ACABA and ant != "catch" else "", 0)
        elif x == "[": p = (p, "[", "" if ant in ("const", "let", "var") or p and p[1] == "(" and not p[2] else "lista", 0)
        elif x == "{": p = (p, "{", "lista" if ant in ("=", ":", "[", "?", "&&", "||", "??", "return") or ant == "{" and p and p[2] == "valor" or ant in ("(", ",") and p and p[2] in ("chama", "lista") else "", 0)
        elif x in _PAR:
            if not p or p[1] != _PAR[x]: return None
            fora = p[0]; era = p[2]; p = fora
            if x == "}" and (era == "valor" and p and p[1] in "<t" or t[i:i + 1] in ("\n", "\r", ";") and (not p or p[1] == "{" and p[2] == "") and not (p and p[3])): bom = (i, p)
        elif x == "?" and p: p = (*p[:3], p[3] + 1)
        elif x == ":" and p and p[3]: p = (*p[:3], p[3] - 1)
        elif x == ";" and solto or x == "," and p and p[2] == "lista" and not p[3]: bom = (i, p)
        ant2, ant = ant, x if len(x) < 12 else "nome" if x[0] not in "\"'" else ")"
    return p, bom

def _lista(p):
    r = []
    while p: r.append(p); p = p[0]
    return r[::-1]
def _fecha(p, ficam=0):
    r = _lista(p)[ficam:][::-1]; return ("\n" if r and r[0][1] != "`" else "") + "".join(" : null" * f[3] + {"{": "}", "(": ")", "[": "]", "`": "`", "t": " />", "<": f"</{f[2]}>"}[f[1]] for f in r)
def js(antes, meio, depois="", era="", jsx=True):
    """O arquivo com o pedaço que está sendo escrito no lugar, inteiro o bastante pra rodar. None se ainda não dá."""
    a = _anda(antes + meio, jsx)
    if not a or a[1][0] <= len(antes): return None
    corte, p = a[1]; ficam = []
    if depois.strip():
        b = _anda(antes + era, jsx)
        if not b: return None
        ficam = [f[1:3] for f in _lista(b[0])]
        if [f[1:3] for f in _lista(p)][:len(ficam)] != ficam: return None
    return (antes + meio)[:corte] + _fecha(p, len(ficam)) + depois

_FEITO = r"(?:\b(?:function\*?|const|let|var|class|import)\s+|[{,:]\s*)%s\b"
def _completa(t, nome="", rende=""):
    """O que o resto do arquivo ainda ia trazer: o componente usado lá em cima e feito lá embaixo, e o export do fim."""
    for x in dict.fromkeys(re.findall(r"<([A-Z][\w$]*)", t)):
        if not re.search(_FEITO % re.escape(x), t): t += f"\nfunction {x}(p) {{ return (p && p.children) || null }}"
    if nome and re.search(r"(?m)^\s*(?:import|export)\b", t) and not re.search(r"\bexport\s+default\b|\b(?:create|hydrate)Root\b|ReactDOM\.render", t):
        ns = re.findall(r"(?m)^(?:export\s+)?(?:async\s+)?(?:function|const|let|class)\s+([A-Z][\w$]*)", t); n = nome if nome in ns else ns[-1] if ns else ""
        if n: t += f"\nexport default {n};"
    if rende and re.search(_FEITO % "App", t) and not re.search(r"\b(?:create|hydrate)Root\b|ReactDOM\.render", t): t += f"\nReactDOM.createRoot(document.getElementById('{rende}')).render(<App />);"
    return t

_LIXO = re.compile(r"""(?s)/\*.*?(?:\*/|\Z)|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'""")
def _fundo(t): t = _LIXO.sub("", t); return t.count("{") - t.count("}")
def css(antes, meio, depois="", era=""):
    i = max(meio.rfind("}"), meio.rfind(";")) + 1
    if not i: return None
    t = antes + meio[:i]; falta = _fundo(t) - (_fundo(antes + era) if depois.strip() else 0); return t + "}" * falta + depois if falta >= 0 else None

_SCRIPT = re.compile(r"(?is)<(script|style)\b([^>]*)>")
def _corpo(t):
    """Já tem alguma coisa pra ver? Enquanto ele escreve o estilo lá em cima, a página ainda está em branco."""
    if not t: return None
    m = re.search(r"(?i)<body\b[^>]*>|</head\s*>", t); c = t[m.end():] if m else "" if re.search(r"(?i)<head\b|<html\b", t) else t
    return t if re.search(r"(?i)<script\b", c) or re.search(r"(?i)<(?:img|svg|canvas|video|input|button)\b", c) or re.sub(r"(?is)<!--.*?-->|<style\b.*?</style\s*>|<[^>]*>", "", c).strip() else None
def html(antes, meio, depois="", era=""): return _corpo(_html(antes, meio, depois, era))
def _html(antes, meio, depois="", era=""):
    if not meio.strip(): return None
    t = antes + meio; aberto = None
    for m in _SCRIPT.finditer(t):
        if not re.search(r"(?i)</" + m.group(1) + r"\s*>", t[m.end():]): aberto = m; break
    if aberto and aberto.group(1).lower() == "script":
        i = aberto.end(); monta = re.search(r"(?i)babel|jsx", aberto.group(2)); a, dentro = (antes[i:], meio) if len(antes) >= i else ("", t[i:]); fim = re.search(r"(?i)</script\s*>", depois); era_ = era.split("</script")[0]
        if not depois.strip():
            if not monta: return t[:aberto.start()]  # script comum pela metade só daria erro: a página aparece sem ele
            raiz = re.search(r"""(?i)\bid\s*=\s*["']?(root|app)\b""", t[:i]); x = js(a, dentro); return t[:i] + "\n" + _completa(x, "", raiz.group(1) if raiz else "") + "\n</script>" if x else t[:aberto.start()]
        x = js(a, dentro, depois[:fim.start()] if fim else "", era_, bool(monta)); return t[:i] + x + depois[fim.start():] if x and fim else None
    if aberto:
        i = aberto.end(); fim = re.search(r"(?i)</style\s*>", depois); a, dentro = (antes[i:], meio) if len(antes) >= i else ("", t[i:]); x = css(a, dentro, depois[:fim.start()] if fim else "", era.split("</style")[0]); return t[:i] + x + (depois[fim.start():] if fim else "</style>" + depois) if x else None
    if t.rfind("<!--") > t.rfind("-->"): t = t[:t.rfind("<!--")]
    if t.rfind("<") > t.rfind(">"): t = t[:t.rfind("<")]
    return t + depois if len(t) > len(antes) else None

# ---------- o arquivo que está saindo ----------
def comeca(base, nome, modo):
    """A IA começou a escrever este arquivo. -> True se a página pode mostrar ele se montando."""
    import pasta_code as pasta
    solta(base)
    try: p = pasta.dentro(base, nome)
    except (ValueError, OSError): return False
    if p.suffix.lower() not in VALE or pasta.SECRETO.match(p.name): return False
    t = ""
    if modo != "novo":
        try: t = pasta.le(p)[0]
        except (ValueError, OSError): return False
    with _T: _V[base] = {"p": p, "modo": modo, "era": t, "menos": [], "mais": [], "v": 0, "feito": (0, None), "lugar": None}
    return True
def soma(base, pedacos):
    """Mais um pedaço do que ela escreveu. -> True se já tem coisa nova pra mostrar."""
    v = _V.get(base)
    if not v: return False
    n = 0
    for lado, x in pedacos: v[lado].append(x); n += lado == "mais"
    v["v"] += bool(n); return bool(n)
def solta(base):
    with _T: return bool(_V.pop(base, None))
def nasce(base, nome):
    """Esta página está sendo escrita agora e ainda não existe na pasta?"""
    v = _V.get(base); return bool(v and not v["p"].is_file() and v["p"].suffix.lower() in (".html", ".htm") and v["p"].name.lower() == nome.replace("\\", "/").rsplit("/", 1)[-1].lower())
def _agora(v):
    import pasta_code as pasta
    meio = "".join(v["mais"]); velho = "".join(v["menos"]); antes = depois = ""
    if len(meio) + len(v["era"]) > GRANDE: return None
    if v["modo"] == "fim": antes = v["era"] + ("" if v["era"].endswith("\n") or not v["era"] else "\n")
    elif v["modo"] == "troca":
        if v["lugar"] is None:
            marca = "\x00aqui\x00"
            try: x = pasta.troca(v["era"], velho, marca); x = x[0] if isinstance(x, tuple) else x
            except ValueError: x = ""
            a = x.split(marca) if isinstance(x, str) else []; v["lugar"] = tuple(a) if len(a) == 2 else ()
        if not v["lugar"]: return None
        antes, depois = v["lugar"]
    s = v["p"].suffix.lower()
    if s == ".css": return css(antes, meio, depois, velho)
    if s in (".html", ".htm"): return html(antes, meio, depois, velho)
    x = js(antes, meio, depois, velho, s != ".ts"); return _completa(x, v["p"].stem) if x and s not in (".ts",) else x
def textos(base):
    """{arquivo: como ele está agora}, só pra prévia ao vivo. Só faz a conta quando alguém vai olhar, e uma vez por pedaço."""
    v = _V.get(base)
    if not v: return {}
    n, x = v["feito"]
    if n != v["v"]:
        n = v["v"]
        try: x = _agora(v) or x
        except (ValueError, IndexError, RecursionError): pass
        v["feito"] = (n, x)
    return {v["p"]: x} if x else {}
