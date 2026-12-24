"""Code: passa o estilo solto do React (style={{...}}) pra classes do Tailwind, e a tag crua pro componente oficial do shadcn, por regra.
É conta exata, então não vai pra IA: a pequena erra a cópia do trecho e leva 15 segundos em cada um. O que não dá pra saber só lendo (uma variável, uma conta) fica como está."""
import math, re

# ---------- ler o JSX ----------
def _fecha(t, i):
    """t[i] abre { ( ou [ -> a posição logo depois de onde fecha. ValueError se não fecha."""
    pilha = []
    while i < len(t):
        c = t[i]
        if c in "\"'":
            j = i + 1
            while j < len(t) and t[j] != c and t[j] != "\n": j += 2 if t[j] == "\\" else 1
            i = j + 1; continue
        if c == "`": i = _molde(t, i); continue
        if t.startswith("//", i): i = (t.find("\n", i) + 1) or len(t); continue
        if t.startswith("/*", i): i = (t.find("*/", i) + 2) if "*/" in t[i:] else len(t); continue
        if c in "{([": pilha.append(c)
        elif c in "})]":
            if not pilha or "{(["["})]".index(c)] != pilha.pop(): raise ValueError("não casa")
            if not pilha: return i + 1
        i += 1
    raise ValueError("não fecha")
def _molde(t, i):
    """t[i] é uma crase -> a posição logo depois da que fecha."""
    i += 1
    while i < len(t):
        if t[i] == "\\": i += 2
        elif t[i] == "`": return i + 1
        elif t.startswith("${", i): i = _fecha(t, i + 1)
        else: i += 1
    raise ValueError("não fecha")
def tags(t):
    """As tags do JSX: [{"nome", "de", "ate", "so" (fecha nela mesma), "tem": {atributo: (início, fim, valor cru ou None)}}]"""
    saida = []
    for m in re.finditer(r"<([A-Za-z][\w.]*)(?=[\s/>])", t):
        i, tem = m.end(), {}
        try:
            while True:
                while i < len(t) and t[i].isspace(): i += 1
                if t.startswith("/>", i) or t.startswith(">", i): so = t[i] == "/"; saida.append({"nome": m.group(1), "de": m.start(), "ate": i + 1 + so, "so": so, "tem": tem}); break
                if t.startswith("{", i): i = _fecha(t, i); continue
                a = re.compile(r"[A-Za-z_][\w:.-]*").match(t, i)
                if not a: break
                j = a.end(); v = None
                if t.startswith("=", j):
                    if t.startswith("{", j + 1): f = _fecha(t, j + 1)
                    elif t[j + 1:j + 2] in ('"', "'"): f = t.index(t[j + 1], j + 2) + 1
                    else: break
                    v = t[j + 1:f]; j = f
                tem[a.group()] = (i, j, v); i = j
        except ValueError: continue
    return saida

# ---------- saber o valor ----------
class NaoSei(Exception): pass
def _pedacos(x):
    """Separa pelas vírgulas de fora."""
    i = de = 0; saida = []
    while i < len(x):
        if x[i] in "{([": i = _fecha(x, i)
        elif x[i] == "`": i = _molde(x, i)
        elif x[i] in "\"'": j = x.index(x[i], i + 1); i = j + 1
        elif x.startswith("//", i): i = (x.find("\n", i) + 1) or len(x)
        elif x.startswith("/*", i): i = x.index("*/", i) + 2
        elif x[i] == ",": saida.append(x[de:i]); i += 1; de = i
        else: i += 1
    return [y for y in (re.sub(r"//[^\n]*|/\*.*?\*/", "", p, flags=re.S).strip() for p in [*saida, x[de:]]) if y]
def objeto(x, sabe):
    """O texto de um objeto do JavaScript ("{ a: '1px' }") -> dict"""
    x = x.strip()
    if not x.startswith("{") or _fecha(x, 0) != len(x): raise NaoSei
    d = {}
    for p in _pedacos(x[1:-1]):
        m = re.match(r"""(?:([A-Za-z_$][\w$]*)|(['"])([^'"]+)\2)\s*:\s*(.+)$""", p, re.S)
        if not m: raise NaoSei
        d[m.group(1) or m.group(3)] = conta(m.group(4), sabe)
    return d
def conta(x, sabe):
    """O valor de uma expressão simples: texto, número, theme.cor, soma e conta. sabe: {"theme": {...}}"""
    x = x.strip()
    if x.startswith("{"): return objeto(x, sabe)
    ps = re.findall(r"""\s*(`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\d*\.?\d+|[A-Za-z_$][\w$]*(?:\??\.[A-Za-z_$][\w$]*)*|[-+*/()])""", x)
    if re.sub(r"\s", "", "".join(ps)) != re.sub(r"\s", "", x): raise NaoSei
    def num(v):
        try: return float(v)
        except ValueError: return math.nan
    def soma():
        a = vezes()
        while ps and ps[0] in "+-":
            o = ps.pop(0); b = vezes(); a = _js(a) + _js(b) if o == "+" and (isinstance(a, str) or isinstance(b, str)) else num(a) + (num(b) if o == "+" else -num(b))
        return a
    def vezes():
        a = um()
        while ps and ps[0] in "*/": o = ps.pop(0); b = num(um()); a = num(a) * b if o == "*" else num(a) / b if b else math.nan
        return a
    def um():
        if not ps: raise NaoSei
        p = ps.pop(0)
        if p == "(":
            v = soma()
            if not ps or ps.pop(0) != ")": raise NaoSei
            return v
        if p == "-": return -num(um())
        if p[0] in "'\"": return re.sub(r"\\(.)", r"\1", p[1:-1])
        if p[0] == "`": return re.sub(r"\$\{([^{}]*)\}", lambda m: _js(conta(m.group(1), sabe)), p[1:-1])
        if p[0].isdigit() or p[0] == ".": return float(p)
        if p in ("undefined", "null"): return None
        v = sabe
        for k in p.replace("?", "").split("."):
            if not isinstance(v, dict) or k not in v: raise NaoSei
            v = v[k]
        return v
    v = soma()
    if ps: raise NaoSei
    return v
_js = lambda v: "undefined" if v is None else v if isinstance(v, str) else "NaN" if isinstance(v, float) and math.isnan(v) else f"{v:.6g}" if isinstance(v, float) else str(v)
def constantes(t):
    """Os objetos fixos de um arquivo: const theme = { ... } -> {"theme": {...}}"""
    d = {}
    for m in re.finditer(r"(?m)^\s*(?:export\s+)?const\s+([A-Za-z_$][\w$]*)\s*=\s*(?=\{)", t):
        try: d[m.group(1)] = objeto(t[m.end():_fecha(t, m.end())], d)
        except (NaoSei, ValueError, IndexError): pass
    return d

# ---------- cor ----------
def rgb(v):
    """Uma cor do CSS -> (r, g, b), ou None. Entende "222 47% 11%", o jeito antigo do shadcn."""
    v = str(v).strip().lower()
    if v in ("white", "black"): return (255.0,) * 3 if v == "white" else (0.0,) * 3
    if m := re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v): h = m.group(1); h = "".join(c * 2 for c in h) if len(h) == 3 else h; return tuple(float(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    if m := re.fullmatch(r"rgb\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)\s*\)", v): return tuple(map(float, m.groups()))
    if m := re.fullmatch(r"(?:hsl\(\s*)?([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%\s*\)?", v):
        h, s, l = float(m.group(1)) / 30, float(m.group(2)) / 100, float(m.group(3)) / 100; a = s * min(l, 1 - l); f = lambda n: l - a * max(-1, min((n + h) % 12 - 3, 9 - (n + h) % 12, 1)); return tuple(255 * f(n) for n in (0, 8, 4))
    if m := re.fullmatch(r"oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?\s*\)", v):
        L = float(m.group(1)) / (100 if m.group(2) else 1); c, h = float(m.group(3)), math.radians(float(m.group(4))); a, b = c * math.cos(h), c * math.sin(h)
        x, y, z = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
        g = lambda u: 255 * max(0, min(1, 12.92 * u if u <= .0031308 else 1.055 * max(u, 0) ** (1 / 2.4) - .055)); return g(4.0767416621 * x - 3.3077115913 * y + .2309699292 * z), g(-1.2684380046 * x + 2.6097574011 * y - .3413193965 * z), g(-.0041960863 * x - .7034186147 * y + 1.707614701 * z)
    return None
_FUNDOS = ("background", "muted", "card", "primary", "destructive", "secondary", "accent"); _LETRAS = ("foreground", "muted-foreground", "primary", "destructive")
def _cor(v, tema, onde):
    """A cor do tema que é esta, ou a própria cor: "muted-foreground", "[#dcfce7]"."""
    x = str(v).strip(); r = rgb(x)
    if x.lower() in ("transparent", "inherit"): return x.lower()
    if x.lower() == "currentcolor": return "current"
    if m := re.fullmatch(r"(?:hsl\()?var\(--(?:color-)?([\w-]+)\)\)?", x): return m.group(1) if m.group(1) in tema else f"[{_junto(x)}]"
    if not r and not re.fullmatch(r"(?:[a-z]+|(?:rgba?|hsla?|oklch|oklab|lab|lch|color)\([^()]*\)|#[0-9a-fA-F]{4}|#[0-9a-fA-F]{8})", x): raise NaoSei
    if r and onde == "text" and min(r) >= 254: return "white"
    if r:
        perto = [(sum((a - b) ** 2 for a, b in zip(r, q)) ** .5, i, k) for i, k in enumerate({"bg": _FUNDOS, "text": _LETRAS, "border": ("border", "input", "primary", "destructive")}[onde]) if k in tema and (q := rgb(tema[k]))]
        if perto and min(perto)[0] <= 24: return min(perto)[2]
    return f"[{_junto(x)}]"

# ---------- virar classe ----------
_junto = lambda v: re.sub(r"\s*,\s*", ",", re.sub(r"\s+", " ", str(v).strip())).replace("_", r"\_").replace(" ", "_")
_SEM_PX = {"fontWeight", "lineHeight", "opacity", "flex", "flexGrow", "flexShrink", "order", "zIndex", "zoom", "gridRow", "gridColumn", "columnCount", "aspectRatio", "scale"}
def _medida(v):
    """'1rem' -> '4', '13px' -> '[13px]', 'auto' -> 'auto', '100%' -> 'full'"""
    v = str(v).strip()
    if v in ("0", "0px", "0rem"): return "0"
    if v == "auto": return "auto"
    if v == "100%": return "full"
    if m := re.fullmatch(r"(\d*\.?\d+)(px|rem)", v):
        q = float(m.group(1)) * (4 if m.group(2) == "rem" else .25)
        if q * 2 == int(q * 2) and q <= 96: return f"{q:g}"
    if not re.fullmatch(r"-?\d*\.?\d+(?:px|r?em|%|v[hw]|[sld]v[hw]|ch|fr)|(?:calc|min|max|clamp|var)\(.+\)|(?:min|max|fit)-content", v): raise NaoSei
    return f"[{_junto(v)}]"
def _menos(c, m): return f"{c}-{m}"
def _lados(c, v):
    """padding e margin de 1 a 4 valores."""
    ps = re.findall(r"[a-z-]+\([^()]*\)|\S+", str(v))
    if not 1 <= len(ps) <= 4 or c == "p" and "auto" in ps: raise NaoSei
    def um(l, x):
        n = re.fullmatch(r"-(\d.*)", x); return f"-{c}{l}-{_medida(n.group(1))}" if n and c == "m" else f"{c}{l}-{_medida(x).replace('full', '[100%]')}"
    a = (ps * 4)[:4] if len(ps) in (1, 2) else [*ps, ps[1]][:4]
    if len(set(a)) == 1: return [um("", a[0])]
    if a[0] == a[2] and a[1] == a[3]: return [um("y", a[0]), um("x", a[1])]
    return [um(l, x) for l, x in zip("trbl", a)]
_LETRA = {"0.75": "xs", "0.875": "sm", "1": "base", "1.125": "lg", "1.25": "xl", "1.5": "2xl", "1.875": "3xl", "2.25": "4xl", "3": "5xl", "3.75": "6xl"}
_CANTO = ((.25, "sm"), (.375, "md"), (.5, "lg"), (.75, "xl"), (1.0, "2xl"))
_IGUAL = {"display": {"flex": "flex", "grid": "grid", "block": "block", "inline-block": "inline-block", "inline-flex": "inline-flex", "inline": "inline", "none": "hidden"}, "flexDirection": {"column": "flex-col", "row": "flex-row", "column-reverse": "flex-col-reverse", "row-reverse": "flex-row-reverse"},
          "flexWrap": {"wrap": "flex-wrap", "nowrap": "flex-nowrap"}, "justifyContent": {"center": "justify-center", "space-between": "justify-between", "space-around": "justify-around", "space-evenly": "justify-evenly", "flex-start": "justify-start", "start": "justify-start", "flex-end": "justify-end", "end": "justify-end"},
          "alignItems": {"center": "items-center", "flex-start": "items-start", "start": "items-start", "flex-end": "items-end", "end": "items-end", "stretch": "items-stretch", "baseline": "items-baseline"}, "alignSelf": {"center": "self-center", "flex-start": "self-start", "flex-end": "self-end", "stretch": "self-stretch"},
          "textAlign": {k: "text-" + k for k in ("left", "center", "right", "justify")}, "position": {k: k for k in ("relative", "absolute", "fixed", "sticky", "static")}, "cursor": {k: "cursor-" + k for k in ("pointer", "default", "not-allowed", "wait", "move", "text")}, "overflow": {k: "overflow-" + k for k in ("hidden", "auto", "scroll", "visible")},
          "overflowX": {k: "overflow-x-" + k for k in ("hidden", "auto", "scroll")}, "overflowY": {k: "overflow-y-" + k for k in ("hidden", "auto", "scroll")}, "textDecoration": {"none": "no-underline", "underline": "underline", "line-through": "line-through"}, "textTransform": {"uppercase": "uppercase", "lowercase": "lowercase", "capitalize": "capitalize", "none": "normal-case"},
          "fontStyle": {"italic": "italic", "normal": "not-italic"}, "listStyle": {"none": "list-none"}, "listStyleType": {"none": "list-none"}, "objectFit": {k: "object-" + k for k in ("cover", "contain", "fill", "none")}, "whiteSpace": {k: "whitespace-" + k for k in ("nowrap", "normal", "pre", "pre-wrap", "pre-line")}, "boxSizing": {"border-box": "box-border", "content-box": "box-content"},
          "fontWeight": {"400": "font-normal", "normal": "font-normal", "500": "font-medium", "600": "font-semibold", "700": "font-bold", "bold": "font-bold", "800": "font-extrabold", "300": "font-light", "900": "font-black"}, "border": {"none": "border-0", "0": "border-0"}, "outline": {"none": "outline-none"}, "background": {"none": "bg-transparent"}, "maxWidth": {"none": "max-w-none"}, "userSelect": {"none": "select-none"}, "pointerEvents": {"none": "pointer-events-none"}}
_TAM = {"width": "w", "height": "h", "minWidth": "min-w", "maxWidth": "max-w", "minHeight": "min-h", "maxHeight": "max-h", "gap": "gap", "rowGap": "gap-y", "columnGap": "gap-x", "top": "top", "right": "right", "bottom": "bottom", "left": "left", "inset": "inset", **{f"{p}{l}": f"{c}{l[0].lower()}" for p, c in (("padding", "p"), ("margin", "m")) for l in ("Top", "Right", "Bottom", "Left")}}
def _uma(k, v, tema):
    if k in _IGUAL and str(v) in _IGUAL[k]: return [_IGUAL[k][str(v)]]
    if k in ("padding", "margin"): return _lados(k[0], v)
    if k in _TAM:
        c = _TAM[k]
        if str(v) in ("100vh", "100vw") and k[-1] in "th" and (k.lower().endswith("height") == (str(v) == "100vh")): return [c + "-screen"]
        if n := re.fullmatch(r"-(\d.*)", str(v)):
            if c[0] == "m" and c[:3] not in ("min", "max") or k in ("top", "right", "bottom", "left", "inset"): return [f"-{c}-{_medida(n.group(1))}"]
            raise NaoSei
        m = _medida(v); return [f"{c}-" + (m if not (m == "full" and c[0] in "pg") else "[100%]")]
    if k == "fontSize":
        m = re.fullmatch(r"(\d*\.?\d+)(rem|px)", str(v)); q = f"{float(m.group(1)) / (1 if m.group(2) == 'rem' else 16):g}" if m else ""
        return ["text-" + _LETRA[q]] if q in _LETRA else [f"text-{_medida(v)}"] if _medida(v).startswith("[") else [f"text-[{_junto(v)}]"]
    if k == "color": return ["text-" + _cor(v, tema, "text")]
    if k in ("background", "backgroundColor"):
        if re.match(r"(?:repeating-)?(?:linear|radial|conic)-gradient\(", str(v)): return [f"bg-[{_junto(v)}]"]
        return ["bg-" + _cor(v, tema, "bg")]
    if k == "borderColor": return ["border-" + _cor(v, tema, "border")]
    if k == "borderRadius":
        if str(v) in ("50%", "9999px", "999px", "100px"): return ["rounded-full"]
        if str(v) in ("0", "0px"): return ["rounded-none"]
        m = re.fullmatch(r"(\d*\.?\d+)(rem|px)", str(v)); q = float(m.group(1)) / (1 if m.group(2) == "rem" else 16) if m else None; perto = min(_CANTO, key=lambda c: abs(c[0] - q)) if m else None
        return ["rounded-" + perto[1]] if m and abs(perto[0] - q) <= .13 else [f"rounded-[{_junto(v)}]"]
    if k in ("border", "borderTop", "borderBottom", "borderLeft", "borderRight"):
        m = re.fullmatch(r"(\d+)px\s+(solid|dashed|dotted)\s+(.+)", str(v)); c = "border" + (f"-{k[6].lower()}" if k != "border" else "")
        if str(v) in ("none", "0"): return [c + "-0"]
        if not m: raise NaoSei
        cor = _cor(m.group(3), tema, "border"); return [c if m.group(1) == "1" else f"{c}-{m.group(1)}", *([] if m.group(2) == "solid" else ["border-" + m.group(2)]), *([] if cor == "border" else ["border-" + cor])]
    if k == "flex" and str(v) in ("1", "1 1 0%"): return ["flex-1"]
    if k == "opacity" and re.fullmatch(r"0?\.\d{1,2}|[01]", str(v)): return [f"opacity-{float(v) * 100:g}"]
    if k == "zIndex" and re.fullmatch(r"\d+", str(v)): return [f"z-{v}"]
    if not re.fullmatch(r"[A-Za-z]+", k) or not re.fullmatch(r"[\w\s.,%#()/+*'-]{1,160}", str(v)): raise NaoSei
    return [f"[{re.sub(r'[A-Z]', lambda m: '-' + m.group().lower(), k)}:{_junto(v)}]"]
def classes(d, tema):
    """{"fontSize": "1.25rem", "padding": "1rem"} -> ["text-xl", "p-4"]. NaoSei se alguma parte não dá."""
    saida = []
    for k, v in d.items():
        if v is None or isinstance(v, (dict, bool)):
            if isinstance(v, dict): raise NaoSei
            continue
        if isinstance(v, float): v = "NaN" if math.isnan(v) else f"{v:.6g}" + ("px" if k not in _SEM_PX and v else "")
        if re.search(r"NaN|undefined", str(v)) or not str(v).strip(): continue  # o navegador já jogava fora
        saida += _uma(k, str(v).strip(), tema)
    return list(dict.fromkeys(saida))
_GRUPOS = (("p", r"p-"), ("px", r"p[xlr]-"), ("py", r"p[ytb]-"), ("m", r"-?m-"), ("mx", r"-?m[xlr]-"), ("my", r"-?m[ytb]-"), ("letra", r"text-(?:xs|sm|base|lg|\d?xl|\[\d.*)$"), ("lado", r"text-(?:left|center|right|justify)$"), ("cor", r"text-"), ("peso", r"font-(?!sans|serif|mono)"), ("fundo", r"bg-"), ("canto", r"rounded"),
           ("tela", r"(?:flex|grid|block|hidden|inline|inline-\w+)$"), ("dir", r"flex-(?:col|row)"), ("just", r"justify-"), ("items", r"items-"), ("gap", r"gap-"), ("w", r"w-"), ("h", r"h-"), ("maxw", r"max-w-"), ("opaco", r"opacity-"))
def _grupo(c): return next((g for g, r in _GRUPOS if re.match(r, c)), "")
def _soma(tem, novas):
    """As classes que já estavam mais as novas. O style ganhava das classes, então a que diz a mesma coisa sai."""
    gs = {_grupo(c) for c in novas} - {""}; gs |= {x for g, xs in (("p", ("px", "py")), ("m", ("mx", "my"))) if g in gs for x in xs}
    return [*(c for c in tem if _grupo(re.sub(r"^(?:(?:sm|md|lg|xl|2xl):)+", "", c)) not in gs), *(c for c in novas if c not in tem or _grupo(c))]
def _objeto_de(v, sabe):
    x = v.strip()[1:-1].strip(); d = objeto(x, sabe) if x.startswith("{") else conta(x, sabe)
    if not isinstance(d, dict): raise NaoSei
    return d
def solto(t, sabe=None):
    """Os style que ainda dá pra tirar daqui: [(tag, as classes ou None se depende de uma conta)]. tema não importa pra contar."""
    saida = []
    for g in tags(t):
        if "style" in g["tem"] and g["tem"]["style"][2]:
            try: saida.append((g, classes(_objeto_de(g["tem"]["style"][2], {**constantes(t), **(sabe or {})}), {})))
            except (NaoSei, ValueError, IndexError): saida.append((g, None))
    return saida
def converte(t, sabe=None, tema=None):
    """-> (o texto sem os style que viraram classe, quantos)"""
    sabe = {**constantes(t), **(sabe or {})}; trocas, n = [], 0
    for g in tags(t):
        st, cl = g["tem"].get("style"), g["tem"].get("className")
        if not st or not st[2] or cl and not re.fullmatch(r"""(["'])[^"'{}]*\1|\{\s*(["'])[^"'{}]*\2\s*\}""", cl[2] or ""): continue
        try: novas = classes(_objeto_de(st[2], sabe), tema or {})
        except (NaoSei, ValueError, IndexError): continue
        tem = re.sub(r"""^[{\s]*["']|["'][\s}]*$""", "", cl[2]).split() if cl else []; todas = " ".join(_soma(tem, novas)); novo = f'className="{todas}"' if todas else ""; n += 1; a, b = st[0], st[1]
        if cl or not novo:  # o style sai com o espaço dele
            while a and t[a - 1] in " \t": a -= 1
            if a and t[a - 1] == "\n" and t[b:b + 1] in ("\n", "\r"): a -= 1
            trocas.append((a, b, "")); trocas += [(cl[0], cl[1], novo)] if cl and novo else []
        else: trocas.append((a, b, novo))
    for a, b, x in sorted(trocas, reverse=True): t = t[:a] + x + t[b:]
    return t, n

# ---------- a tag crua ----------
def _miolo(t, tem):
    """O Card oficial não tem espaço dos lados: quem dá é o CardContent. Card com o conteúdo solto dentro fica colado na borda. -> (texto, quantos)"""
    fonte = re.search(r"""(?m)^(\s*import\s*\{)([^}]*)(\}\s*from\s*["'][^"']+/ui/card(?:\.\w+)?["'])""", t)
    if "CardContent" not in tem or not fonte or not re.search(r"\bCard\b(?!\s+as)", fonte.group(2)): return t, 0
    n = 0
    for g in sorted((g for g in tags(t) if g["nome"] == "Card" and not g["so"]), key=lambda g: -g["de"]):
        f = t.find("</Card>", g["ate"]); dentro = t[g["ate"]:f]; cl = (g["tem"].get("className") or (0, 0, ""))[2] or ""
        if f < 0 or not dentro.strip() or re.search(r"<Card\b|<Card[A-Z]|\{\s*(?:props\.)?children\s*\}", dentro) or re.search(r"(?<![\w-])p[xlr]?-", cl): continue
        a = len(dentro) - len(dentro.lstrip()); b = len(dentro.rstrip()); t = t[:g["ate"]] + dentro[:a] + "<CardContent>" + dentro[a:b] + "</CardContent>" + dentro[b:] + t[f:]; n += 1
    if n and not re.search(r"\bCardContent\b", fonte.group(2)): t = t[:fonte.start()] + fonte.group(1) + fonte.group(2).rstrip().rstrip(",") + ", CardContent " + fonte.group(3) + t[fonte.end():]
    return t, n
def oficializa(t, tem):
    """<label> -> <Label>, com o import. tem: {"label": ["Label"], "button": ["Button", "buttonVariants"]}, o que cada oficial do projeto exporta. -> (texto, quantas)"""
    n, imp = 0, []
    for k, nome in (("label", "Label"), ("button", "Button"), ("textarea", "Textarea"), ("input", "Input")):
        if nome not in (tem.get(k) or []): continue
        fonte = re.search(rf"""(?m)^\s*import\b[^;'"]*\b{nome}\b[^;'"]*from\s*["']([^"']+)["']""", t); meu = bool(fonte and re.search(rf"/ui/{k}(?:\.\w+)?$", fonte.group(1)))
        if not meu and re.search(rf"\b{nome}\b", re.sub(r"""(["'`])(?:(?!\1).)*\1|>[^<{{]*<""", "", t)) and re.search(rf"(?:function|const|class|let|var|import)\b[^;=(]*\b{nome}\b", t): continue  # este nome já é outra coisa aqui
        gs = [g for g in tags(t) if g["nome"] == k]
        if k == "input": gs = [g for g in gs if g["so"] and not re.search(r"checkbox|radio|file|hidden|range|color|\{", (g["tem"].get("type") or (0, 0, ""))[2] or "")]
        elif len(gs) != len(re.findall(rf"</{k}\s*>", t)) + sum(g["so"] for g in gs): continue
        if not gs: continue
        for g in sorted(gs, key=lambda g: -g["de"]): t = t[:g["de"] + 1] + nome + t[g["de"] + 1 + len(k):]
        if k != "input": t = re.sub(rf"</{k}(\s*>)", rf"</{nome}\1", t)
        n += len(gs); imp += [] if meu else [f"import {{ {nome} }} from '@/components/ui/{k}';"]
    t, m = _miolo(t, tem.get("card") or []); n += m
    if imp:
        fins = [m.end() for m in re.finditer(r"""(?m)^import\b[^;'"]*(?:from\s*)?["'][^"']+["'][ \t]*;?[ \t]*$""", t)]; i = fins[-1] if fins else 0
        t = t[:i] + ("\n" if fins else "") + "\n".join(imp) + ("" if fins else "\n") + t[i:]
    return t, n
