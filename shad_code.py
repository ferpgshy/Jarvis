"""Os componentes oficiais do shadcn/ui, direto do registro público deles (ui.shadcn.com), do jeito que o "npx shadcn add" faria: arquivo dentro do projeto, tema no CSS e o atalho @/.
Sai daqui só o nome do componente. O que chega vira arquivo de texto no projeto da pessoa, depois do sim dela; nada é executado aqui."""
import json, re
from concurrent.futures import ThreadPoolExecutor
import pasta_code as pasta

REG = "https://ui.shadcn.com/r/styles/new-york-v4/"; NPM = "https://registry.npmjs.org/"
NOMES = ("accordion alert alert-dialog aspect-ratio avatar badge breadcrumb button button-group calendar card carousel chart checkbox collapsible command context-menu dialog drawer dropdown-menu empty field hover-card input input-group input-otp item kbd label menubar native-select navigation-menu "
         "pagination popover progress radio-group resizable scroll-area select separator sheet sidebar skeleton slider sonner spinner switch table tabs textarea toggle toggle-group tooltip").split()
_OUTRO = {"botao": "button", "botoes": "button", "buttons": "button", "cartao": "card", "cards": "card", "campo": "input", "inputs": "input", "etiqueta": "badge", "modal": "dialog", "tabela": "table", "abas": "tabs", "toast": "sonner", "menu": "dropdown-menu", "dropdown": "dropdown-menu", "rotulo": "label", "radio": "radio-group", "avatares": "avatar", "loader": "spinner", "loading": "spinner"}
PEDIU = re.compile(r"(?i)\bshad(?:\s?cn)?(?:\s?/?\s?ui)?\b")
_NOME = re.compile(r"[a-z][a-z0-9-]{1,40}")

def _pega(u):
    import requests
    r = requests.get(u, timeout=12, headers={"User-Agent": "Jarvis", "Accept": "application/json"}, allow_redirects=False)
    if r.status_code != 200 or len(r.content) > 400_000: raise pasta.Erro(f"o site do shadcn não entregou {u.rsplit('/', 1)[-1]}")
    return r.json()

def quais(texto):
    """"button, card e modal" -> os nomes de lá. Nome que não existe volta separado."""
    xs = [_OUTRO.get(x, x) for x in re.findall(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", pasta_sa(texto)) if x not in ("e", "o", "a", "os", "as", "do", "da", "ui", "shadcn", "componentes", "components", "componente", "and")]
    return list(dict.fromkeys(x for x in xs if x in NOMES)), list(dict.fromkeys(x for x in xs if x not in NOMES))
def peca(nome):
    """"src/components/ui/DropdownMenu.jsx" -> "dropdown-menu", se é uma peça que o shadcn tem. Senão, "" """
    m = re.search(r"/ui/([\w-]+)\.(?:jsx?|tsx?)$", "/" + nome); k = re.sub(r"(?<=[a-z])(?=[A-Z])", "-", m.group(1)).lower() if m else ""; return k if k in NOMES else ""
def oficial(nome, texto): return bool(peca(nome)) and nome.endswith(".tsx") and "data-slot" in texto
def pasta_sa(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(c)).lower()

def usa(texto):
    """As bibliotecas que o arquivo importa de verdade, sem o React."""
    ns = re.findall(r"""(?m)^\s*(?:import|export)\b[^;'"]*?\bfrom\s*["']([^"'.][^"']*)["']|^\s*import\s*["']([^"'.][^"']*)["']""", texto or ""); ns = [re.match(r"((?:@[a-z0-9][\w.-]*/)?[a-z0-9][\w.-]*)(?:/|$)", a or b) for a, b in ns]
    return list(dict.fromkeys(m.group(1) for m in ns if m and m.group(1) not in ("react", "react-dom")))
def baixa(nomes, pega=_pega):
    """-> ({"components/ui/button.tsx": conteúdo, ...}, {bibliotecas}). Traz junto os componentes de que cada um precisa."""
    feitos, fila, arqs, libs = set(), [n for n in nomes if n in NOMES], {}, {}
    while fila:
        leva = [n for n in dict.fromkeys(fila) if n not in feitos][:30]; fila = []
        if not leva or len(feitos) > 60: break
        with ThreadPoolExecutor(6) as e: ds = list(e.map(lambda n: pega(REG + n + ".json"), leva))
        for n, d in zip(leva, ds):
            feitos.add(n)
            for x in d.get("dependencies") or []:
                m = re.fullmatch(r"((?:@[a-z0-9][\w.-]*/)?[a-z0-9][\w.-]*)(?:@([\w.^~*-]+))?", str(x))
                if m: libs[m.group(1)] = m.group(2) or libs.get(m.group(1), "")
            for a in d.get("files") or []:
                m = re.fullmatch(r"registry/new-york-v4/(ui|hooks|lib)/([a-z0-9-]+\.tsx?)", str(a.get("path"))); t = a.get("content")
                if not m or not isinstance(t, str): continue
                t = re.sub(r"@/registry/new-york-v4/ui/", "@/components/ui/", t.replace("\r\n", "\n")); t = re.sub(r"@/registry/new-york-v4/(hooks|lib)/", r"@/\1/", t); arqs[("components/ui/" if m.group(1) == "ui" else m.group(1) + "/") + m.group(2)] = t
                for x in usa(t): libs.setdefault(x, "")  # o site esquece de listar algumas, e sem elas o build não fecha
            fila += [x for x in d.get("registryDependencies") or [] if isinstance(x, str) and _NOME.fullmatch(x)]
    if not arqs: raise pasta.Erro("o site do shadcn não entregou nenhum arquivo")
    return arqs, libs

def versoes(libs, pega=_pega):
    def uma(x):
        n, v = x
        if v and v[0].isdigit(): return n, "^" + v
        if v and v[0] in "^~": return n, v
        try: return n, "^" + str(pega(NPM + n + "/latest")["version"])
        except Exception: return n, "latest"
    with ThreadPoolExecutor(6) as e: return dict(e.map(uma, libs.items()))

_COR = ("background", "foreground", "card", "card-foreground", "popover", "popover-foreground", "primary", "primary-foreground", "secondary", "secondary-foreground", "muted", "muted-foreground", "accent", "accent-foreground", "destructive", "border", "input", "ring", "chart-1", "chart-2", "chart-3", "chart-4", "chart-5")
_TRIO = re.compile(r"[\d.]+(?:deg)?\s+[\d.]+%\s+[\d.]+%(?:\s*/\s*[\d.]+%?)?")
def cores_do(css):
    """As cores que o projeto já tem: ({do claro}, {do escuro})."""
    pega_ = lambda q: {k: v.strip() for b in re.findall(q + r"\s*\{([^}]*)\}", css) for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;{}]+);", b)}
    return pega_(r":root"), pega_(r"(?:\.dark|\[data-theme=[\"']?dark[\"']?\])")
def tema(claro=None, escuro=None, pega=_pega):
    """O CSS do tema. As cores que o projeto já usa valem no lugar das de fábrica, escritas do jeito que ele escreve ("222 47% 11%" é o jeito antigo, que precisa de hsl() em volta)."""
    d = pega("https://ui.shadcn.com/r/colors/neutral.json"); v = d.get("cssVarsV4") or d.get("inlineColors") or {}; ok = lambda x: re.fullmatch(r"[\w#%.,()/ +-]{1,60}", str(x))
    a = {**{"radius": "0.625rem"}, **(v.get("light") or {}), **{k: x for k, x in (claro or {}).items() if k in (*_COR, "radius") and ok(x)}}; trio = {k for k in _COR if _TRIO.fullmatch(str(a.get(k, "")))}
    b = {k: x for k, x in {**{k: x for k, x in (v.get("dark") or {}).items() if k not in trio}, **{k: x for k, x in (escuro or {}).items() if k in _COR and ok(x)}}.items() if bool(_TRIO.fullmatch(str(x))) == (k in trio)}
    def bloco(q, m): return f"{q} {{\n" + "\n".join(f"  --{k}: {m[k]};" for k in (*(["radius"] if q == ":root" else []), *_COR) if k in m and ok(m[k])) + "\n}\n"
    usa = lambda k: f"hsl(var(--{k}))" if k in trio else f"var(--{k})"
    return ('@import "tailwindcss";\n\n@custom-variant dark (&:is(.dark *));\n\n' + bloco(":root", a) + "\n" + bloco(".dark", b) + "\n@theme inline {\n  --radius-sm: calc(var(--radius) - 4px);\n  --radius-md: calc(var(--radius) - 2px);\n  --radius-lg: var(--radius);\n  --radius-xl: calc(var(--radius) + 4px);\n"
            + "\n".join(f"  --color-{k}: {usa(k)};" for k in _COR) + f"\n}}\n\n@layer base {{\n  * {{ border-color: {usa('border')}; }}\n  body {{ background-color: {usa('background')}; color: {usa('foreground')}; }}\n}}\n")

def exporta(t):
    """O que dá pra importar de um componente baixado, e as variações dele: é o que a IA precisa saber pra usar sem inventar."""
    ns = [x.split()[-1] for g in re.findall(r"export\s*\{([^}]*)\}", t) for x in g.split(",") if x.strip() and not x.strip().startswith("type ")] + re.findall(r"export\s+(?:function|const)\s+(\w+)", t); vs = {}
    for grupo in ("variant", "size"):
        m = re.search(rf"\n      {grupo}: \{{\n(.*?)\n      \}}", t, re.S)
        if m: vs[grupo] = re.findall(r"(?m)^        \"?([\w-]+)\"?:", m.group(1))
    return list(dict.fromkeys(ns)), vs
