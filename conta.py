"""Contas: por regra ("quanto é 32 vezes 1 milhão", "seno de 30", "fatorial de 5") e pela IA (calcular{expressao}).
A IA nunca faz conta de cabeça: escreve a expressão e quem calcula é isto aqui, com precisão.
Nada de eval: a expressão vira árvore e só números, + - * / // % ** e as funções de FUNCOES/ESPECIAIS passam."""
import ast, math, operator, re, threading, time, unicodedata

# ---------------- motor ----------------
def _fat(n):
    if n != int(n) or n < 0 or n > 170: raise ValueError("fatorial só de inteiro de 0 a 170")
    return float(math.factorial(int(n)))

def _int(*v):
    if any(x != int(x) for x in v): raise ValueError("precisa de número inteiro")
    return [int(x) for x in v]

class Demorou(Exception): "Conta que não acaba: um integral dentro do outro, por exemplo."
_PRAZO = threading.local()
def _ainda():
    if time.perf_counter() > getattr(_PRAZO, "fim", math.inf): raise Demorou
def _comb(n, k):
    n, k = _int(n, k)
    if n >= 0 and min(k, n - k) > 1100: raise OverflowError  # passa de 10^308 com certeza, e fazer a conta inteira travaria
    return float(math.comb(n, k))
def _perm(n, k):
    n, k = _int(n, k)
    if n >= k > 170: raise OverflowError
    return float(math.perm(n, k))

def _log(x, b=10): return math.log(x, b)
def _cbrt(x): return math.copysign(abs(x) ** (1 / 3), x)

FUNCOES = {"sqrt": math.sqrt, "raiz": math.sqrt, "cbrt": _cbrt, "cubica": _cbrt, "nroot": lambda x, n: _cbrt(x) if n == 3 else x ** (1 / n),
           "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
           "sind": lambda x: math.sin(math.radians(x)), "cosd": lambda x: math.cos(math.radians(x)), "tand": lambda x: math.tan(math.radians(x)),
           "asind": lambda x: math.degrees(math.asin(x)), "acosd": lambda x: math.degrees(math.acos(x)), "atand": lambda x: math.degrees(math.atan(x)),
           "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "log": _log, "log10": math.log10, "log2": math.log2, "ln": math.log, "exp": math.exp,
           "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round, "fatorial": _fat, "factorial": _fat,
           "comb": _comb, "perm": _perm,
           "combin": _comb, "binomial": _comb, "combinacao": _comb,
           "arranjo": _perm, "permutacao": lambda n, k=None: _perm(n, n if k is None else k),
           "mdc": lambda a, b: float(math.gcd(*_int(a, b))), "gcd": lambda a, b: float(math.gcd(*_int(a, b))),
           "mmc": lambda a, b: float(math.lcm(*_int(a, b))), "lcm": lambda a, b: float(math.lcm(*_int(a, b))),
           "degrees": math.degrees, "radians": math.radians, "min": min, "max": max, "hypot": math.hypot,
           "juros_compostos": lambda c, i, n: c * (1 + i) ** n, "media": lambda *v: sum(v) / len(v)}
CONSTANTES = {"pi": math.pi, "e": math.e, "tau": math.tau, "phi": (1 + 5 ** 0.5) / 2}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}

def _avalia(no, var=None):
    var = var or {}
    if isinstance(no, ast.Expression): return _avalia(no.body, var)
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)) and not isinstance(no.value, bool): return float(no.value)
    if isinstance(no, ast.Name) and no.id in var: return var[no.id]
    if isinstance(no, ast.Name) and no.id in CONSTANTES: return CONSTANTES[no.id]
    if isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.USub, ast.UAdd)):
        v = _avalia(no.operand, var); return -v if isinstance(no.op, ast.USub) else v
    if isinstance(no, ast.BinOp) and type(no.op) in OPS: return OPS[type(no.op)](_avalia(no.left, var), _avalia(no.right, var))
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Pow):
        b, e = _avalia(no.left, var), _avalia(no.right, var)
        if abs(e) > 1000 or (abs(b) > 1e6 and abs(e) > 50): raise OverflowError
        r = b ** e
        if isinstance(r, complex): raise ValueError("resultado não é real")
        return r
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and not no.keywords:
        if no.func.id in ESPECIAIS: return ESPECIAIS[no.func.id](no.args, var)
        if no.func.id in FUNCOES: return float(FUNCOES[no.func.id](*[_avalia(a, var) for a in no.args]))
    raise ValueError("isso não é uma conta que eu sei fazer")

def _fx(no, nome="x"): return lambda x: _ainda() or _avalia(no, {nome: x})

def _raizes(args, var):
    """raizes(x**2-5*x+6) ou raizes(expr, de, ate): zeros reais (varredura + bisseção)."""
    f = _fx(args[0]); a, b = (_avalia(args[1], var), _avalia(args[2], var)) if len(args) == 3 else (-1000.0, 1000.0)
    def y(x):
        try: return f(x)
        except (ValueError, ZeroDivisionError, OverflowError): return None
    achadas, n = [], 20000; passo = (b - a) / n; ax, ay = a, y(a)
    for i in range(1, n + 1):
        x = a + i * passo; v = y(x)
        if v is not None and ay is not None:
            if v == 0: achadas.append(x)
            elif ay * v < 0:
                lo, hi, flo = ax, x, ay
                for _ in range(90):
                    m = (lo + hi) / 2; fm = y(m)
                    if fm is None: break
                    if flo * fm <= 0: hi = m
                    else: lo, flo = m, fm
                r = (lo + hi) / 2; fr = y(r)
                if fr is not None and abs(fr) < 1e-6 * max(1, abs(ay), abs(v)): achadas.append(r)
        ax, ay = x, v
    unicas = []
    for r in achadas:
        if not any(abs(r - u) < 1e-7 for u in unicas): unicas.append(round(r, 10) + 0.0)
    return unicas

def _deriva(args, var):
    """deriva(x**3, 2): derivada em x = 2 (diferenças centrais de 4ª ordem)."""
    f = _fx(args[0]); x = _avalia(args[1], var); h = 1e-4 * max(1, abs(x))
    return (-f(x + 2 * h) + 8 * f(x + h) - 8 * f(x - h) + f(x - 2 * h)) / (12 * h)

def _integra(args, var):
    """integra(x**2, 0, 3): integral definida (Simpson, 20 000 fatias)."""
    f = _fx(args[0]); a, b = _avalia(args[1], var), _avalia(args[2], var); n = 20000; h = (b - a) / n
    return h / 3 * (f(a) + f(b) + 4 * sum(f(a + (2 * i - 1) * h) for i in range(1, n // 2 + 1)) + 2 * sum(f(a + 2 * i * h) for i in range(1, n // 2)))

def _soma(args, var):
    """soma(1/n**2, 1, 100): somatório de n = 1 até 100 (até 1 milhão de termos)."""
    a, b = (int(_avalia(x, var)) for x in args[1:3])
    if b - a > 10**6: raise OverflowError
    return float(sum(_ainda() or _avalia(args[0], {**var, "n": float(n)}) for n in range(a, b + 1)))

def _limite(args, var):
    """limite(sin(x)/x, 0): aproxima pelos dois lados."""
    f = _fx(args[0]); a = _avalia(args[1], var); vs = []
    for h in (1e-6, 1e-7, 1e-8):
        try: vs += [f(a + h), f(a - h)]
        except (ZeroDivisionError, ValueError, OverflowError): pass
    if not vs or max(vs) - min(vs) > 1e-4 * max(1, abs(vs[0])): raise ValueError("o limite não existe ou não converge")
    return sum(vs) / len(vs)

def _sem_var(f):
    """A IA às vezes escreve como no sympy: solve(expr, x), integrate(expr, (x, 0, 3)), diff(expr, x, 2): tira o "x" solto e abre a tupla."""
    def g(args, var):
        a = args[:1] + [x for x in args[1:] if not (isinstance(x, ast.Name) and x.id in ("x", "n"))]  # o primeiro é a conta: "integra(x, 0, 3)"
        if len(a) == 2 and isinstance(a[1], ast.Tuple): a = [a[0]] + [x for x in a[1].elts if not (isinstance(x, ast.Name) and x.id in ("x", "n"))]
        return f(a, var)
    return g

ESPECIAIS = {k: _sem_var(f) for k, f in {"raizes": _raizes, "solve": _raizes, "resolve": _raizes, "roots": _raizes, "deriva": _deriva, "diff": _deriva, "derivada": _deriva,
             "integra": _integra, "integrate": _integra, "integral": _integra, "soma": _soma, "sum": _soma, "somatorio": _soma, "limite": _limite, "limit": _limite}.items()}

def formata(v):
    """Número do jeito brasileiro: 32.029.824,32."""
    if abs(v) >= 1e15 or (0 < abs(v) < 1e-6): return f"{v:.6g}".replace(".", ",").replace("e+", " vezes 10 elevado a ").replace("e-", " vezes 10 elevado a menos ")
    if abs(v - round(v)) < 1e-9: return f"{int(round(v)):,}".replace(",", ".")
    casas = 2 if abs(v) >= 10 else 4 if abs(v) >= 1 else 6
    s = f"{v:,.{casas}f}".rstrip("0").rstrip(".")
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def resolve(expressao, frase=""):
    """A IA manda a conta ("comb(10,3)", "raizes(x**2-5*x+6)", "integra(sind(x),0,90)"); devolve o resultado pra falar.
    frase: o pedido falado. Se fala em graus e a IA usou sin/cos/tan (radianos), troca pra graus."""
    e = str(expressao).strip().replace("^", "**").replace("×", "*").replace("÷", "/").replace(",", ", ")
    e = re.sub(r"\blambda\s+[a-z]\s*:\s*", "", e)  # "limite(lambda x: sin(x)/x, 0)" -> "limite(sin(x)/x, 0)"
    if re.search(r"\bgraus?\b", _txt(frase)): e = re.sub(r"\b(a?(?:sin|cos|tan))\(", r"\1d(", e)
    if not e or len(e) > 400: return "Não consegui montar essa conta."
    _PRAZO.fim = time.perf_counter() + 6
    try: r = _avalia(ast.parse(e, mode="eval"))
    except Demorou: return "Essa conta demora demais. Tenta uma parte por vez."
    except ZeroDivisionError: return "Não dá pra dividir por zero."
    except (OverflowError, MemoryError, RecursionError): return "Esse número fica grande demais."
    except ValueError as ex: return "Essa conta não tem resultado real." if "domain" in str(ex) or "real" in str(ex) else f"Não consegui fazer essa conta: {ex}."
    except (SyntaxError, TypeError, IndexError): return "Não consegui montar essa conta."
    if isinstance(r, list):
        return "Não tem solução real." if not r else ("A solução é " if len(r) == 1 else "As soluções são ") + ", ".join(formata(x) for x in r[:6]) + "."
    if math.isnan(r) or math.isinf(r): return "Essa conta não tem resultado real."
    return formata(r)

# ---------------- conta falada (regra, sem IA) ----------------
UNI = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10,
       "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19,
       "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90,
       "cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "trezentas": 300, "quatrocentos": 400, "quatrocentas": 400,
       "quinhentos": 500, "quinhentas": 500, "seiscentos": 600, "seiscentas": 600, "setecentos": 700, "setecentas": 700, "oitocentos": 800, "oitocentas": 800,
       "novecentos": 900, "novecentas": 900, "meio": 0.5, "meia": 0.5}
ESCALA = {"mil": 10**3, "milhao": 10**6, "milhoes": 10**6, "bilhao": 10**9, "bilhoes": 10**9, "trilhao": 10**12, "trilhoes": 10**12}

def _txt(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))

INICIO = re.compile(r"^(?:(?:ei|hey|oi|ola|fala|e ai|eae)\s+)?(?:jarvis[\s,]+)?(?:(?:(?:voce|vc)\s+)?(?:pode|consegue|sabe)\s+(?:me\s+)?(?:dizer|falar|calcular|fazer)?\s*|me\s+(?:diz|fala|responde)\s+)?")
GATILHO = re.compile(r"^(?:quanto\s+(?:que\s+)?(?:e|da|fica|sao|seria)|qual\s+(?:e\s+)?(?:o\s+resultado|a\s+conta)\s+de|calcul[ae](?:\s+(?:ai|pra mim))?|faz(?:\s+(?:a|essa))?\s+conta(?:\s+de)?|faca\s+a\s+conta(?:\s+de)?|resultado\s+de|conta)\s*[:,]?\s*(.+)$")
COMECA_CONTA = r"^(?:[\d(]|raiz|seno|cosseno|tangente|fatorial|log|logaritmo)"

def _numero(s):
    """"932.01010" (ponto decimal do reconhecimento), "1.932.010" (milhar), "2,5" -> número."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", s): return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d+,\d+", s): return float(s.replace(",", "."))
    if re.fullmatch(r"\d+(?:\.\d+)?", s): return float(s)
    return None

def _valor(trecho):
    """"1 milhao 932 mil e 10" -> 1932010; "trinta e dois" -> 32. None se tiver palavra que não é número."""
    total, atual, achou = 0.0, 0.0, False
    for p in trecho.split():
        if p == "e": continue
        n = _numero(p) if p[0].isdigit() else UNI.get(p)
        if n is not None: atual += n; achou = True; continue
        if p in ESCALA: total += (atual or 1) * ESCALA[p]; atual = 0.0; achou = True; continue
        return None
    return total + atual if achou else None

FALADO = {"+": "mais", "-": "menos", "*": "vezes", "/": "dividido por", "**": "elevado a"}
UNARIAS = {"R": ("raiz(", "raiz quadrada de"), "C": ("cubica(", "raiz cúbica de"), "SEN": ("sind(", "seno de"), "COS": ("cosd(", "cosseno de"),
           "TAN": ("tand(", "tangente de"), "FAT": ("fatorial(", "fatorial de"), "LN": ("ln(", "logaritmo natural de"), "LOG": ("log(", "log de")}

def calcula(texto):
    """Resposta falada se a frase é uma conta simples; None se não é (aí a IA resolve com calcular{})."""
    s = _txt(texto).strip().rstrip("?!. ")
    s = INICIO.sub("", s, count=1).strip()
    m = GATILHO.match(s)
    corpo = m.group(1) if m else (s if re.match(COMECA_CONTA, s) else None)
    if not corpo: return None
    c = " " + corpo.replace("×", " vezes ").replace("÷", " dividido por ") + " "
    c = re.sub(r"\s+(?:por favor|pra mim|ai|agora)\s*$", " ", c)
    c = re.sub(r"raiz\s+quadrada\s+de|raiz\s+de", " R ", c); c = re.sub(r"raiz\s+cubica\s+de", " C ", c)
    c = re.sub(r"\bseno\s+de\b", " SEN ", c); c = re.sub(r"\bcosseno\s+de\b", " COS ", c); c = re.sub(r"\btangente\s+de\b", " TAN ", c)
    c = re.sub(r"\bfatorial\s+de\b", " FAT ", c); c = re.sub(r"(\d+)\s+fatorial\b|(\d+)\s*!", lambda m: f" FAT {m.group(1) or m.group(2)} ", c)
    c = re.sub(r"\blogaritmo\s+natural\s+de\b|\bln\s+de\b", " LN ", c); c = re.sub(r"\blog(?:aritmo)?\s+de\b", " LOG ", c)
    c = re.sub(r"\s+graus?\b", " ", c)
    c = re.sub(r"\s*(?:%|por\s*cento)\s+(?:de|do|da|sobre)\s+", " PCT ", c); c = re.sub(r"\s*(?:%|por\s*cento)", " PC ", c)
    c = re.sub(r"\bao\s+quadrado\b", " ^ 2 ", c); c = re.sub(r"\bao\s+cubo\b", " ^ 3 ", c); c = re.sub(r"\belevado\s+(?:a|ao|na|a potencia)?\b", " ^ ", c)
    c = re.sub(r"\bmultiplicado\s+por\b|\bvezes\b|\*|(?<=\d)\s*x\s*(?=\d)|\sx\s", " * ", c)
    c = re.sub(r"\bdividido\s+por\b|\bdivide\s+por\b|\bsobre\b|/", " / ", c)
    c = re.sub(r"\bmais\b|\+", " + ", c); c = re.sub(r"\bmenos\b|\s-\s|(?<=\d)-(?=\d)", " - ", c); c = c.replace("^", " ** ")
    pedacos = re.split(r"(\*\*|[*/+\-]|\bR\b|\bC\b|\bSEN\b|\bCOS\b|\bTAN\b|\bFAT\b|\bLN\b|\bLOG\b|\bPCT\b|\bPC\b|\(|\))", c)
    expr, falado, tem_op, fecha = [], [], False, 0
    for p in pedacos:
        p = p.strip()
        if not p: continue
        if p in FALADO: expr.append(p); falado.append(FALADO[p]); tem_op = True; continue
        if p in UNARIAS: expr.append(UNARIAS[p][0]); falado.append(UNARIAS[p][1]); fecha += 1; tem_op = True; continue
        if p == "PCT": expr += ["/", "100", "*"]; falado.append("por cento de"); tem_op = True; continue
        if p == "PC": expr += ["/", "100"]; falado.append("por cento"); tem_op = True; continue
        if p in ("(", ")"): expr.append(p); continue
        v = _valor(p)
        if v is None: return None  # palavra que não é número ("quanto é o dólar"): não é conta de regra
        expr.append(repr(v)); falado.append(formata(v))
        if fecha: expr.append(")" * fecha); fecha = 0
    if not tem_op or not expr or fecha: return None
    try: r = _avalia(ast.parse(" ".join(expr), mode="eval"))
    except ZeroDivisionError: return "Não dá pra dividir por zero."
    except (OverflowError, ValueError, SyntaxError, TypeError): return None
    if math.isnan(r) or math.isinf(r): return None
    conta = " ".join(falado)
    return f"{conta[0].upper()}{conta[1:]} dá {formata(r)}."
