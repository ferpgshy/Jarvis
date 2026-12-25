"""O que falta pra um projeto em React abrir: a página, o arquivo que liga o app nela, e a configuração velha que aponta pra uma pasta que não existe mais. Tudo por regra, sem IA.
E o que a pessoa quer dizer com "cadê a prévia?" e "tá não"."""
import http.client, json, os, pathlib, re, socket, unicodedata
import pasta_code as pasta

_sa = lambda t: re.sub(r"\s+", " ", "".join(c for c in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(c)).lower()).strip()
def _le(p):
    try: return pasta.le(p)[0].replace("\r\n", "\n") if p.is_file() else ""
    except (OSError, pasta.Erro): return ""

# ---------- a pasta só tem sobra? ----------
_CONFIG = re.compile(r"(?i)(?:package(?:-lock)?\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|[jt]sconfig(?:\.\w+)?\.json|components\.json|(?:vite|vitest|tailwind|postcss|eslint|prettier|babel|jest)\.config\.\w+|vite-env\.d\.ts|\..+|.+\.(?:md|txt)|licen[cs]e)")
def so_sobra(base):
    """Pasta vazia, ou só com configuração: a pessoa apagou o projeto e está começando outro."""
    return all(_CONFIG.fullmatch(p.name) for p in pasta.arquivos(base, 60))

# ---------- a configuração que ficou pra trás ----------
_VITE = ("vite.config.js", "vite.config.ts", "vite.config.mjs", "vite.config.mts"); _ROOT = re.compile(r"""\broot\s*:\s*(['"])([^'"\n]+)\1\s*,?""")
def config_velha(base, raiz="", casa="src"):
    """O Vite olha pra uma pasta sem página, ou o atalho @/ leva a uma pasta que não existe: aponta pra onde o projeto está. raiz: a pasta da página. casa: a do código. -> {arquivo: texto novo}"""
    b = pathlib.Path(base); novo = {}
    def certo(m):
        q, ponto, velha, resto = m.group(1), m.group(2) or "", m.group(3), m.group(4) or ""
        return m.group() if (b / velha).is_dir() or velha == casa else f"{q}{ponto}{casa}{resto}"
    for n in (*_VITE, "jsconfig.json", "tsconfig.json", "tsconfig.app.json"):
        t = era = _le(b / n)
        if not t: continue
        if n in _VITE and (m := _ROOT.search(t)):
            r = m.group(2).strip().strip("./").rstrip("/")
            if r != raiz and not (b / r / "index.html").is_file():
                if raiz: t = t[:m.start(2)] + raiz + t[m.end(2):]
                else:
                    t = re.sub(r"(?m)^[ \t]*" + re.escape(m.group()) + r"[ \t]*\n", "", t, count=1) if re.search(r"(?m)^[ \t]*" + re.escape(m.group()) + r"[ \t]*$", t) else t.replace(m.group(), "", 1)
                    t = re.sub(r"(?m)^[ \t]*publicDir\s*:\s*false\s*,?[ \t]*\n", "", t, count=1)
        elif n in _VITE and raiz and not (b / "index.html").is_file() and re.search(r"""type\s*=\s*["']?module""", _le(b / raiz / "index.html")): t = re.sub(r"(defineConfig\(\s*\{)", lambda m: m.group(1) + f"\n  root: '{raiz}',", t, count=1)  # a página não está na raiz, e o Vite só procura lá
        t = re.sub(r"""(['"])(\./)?((?:[\w.-]+/)*src)(/\*?)?(?=\1)""", certo, t)
        if t != era: novo[n] = t
    return novo

# ---------- a página que ninguém fez ----------
_OUTRO_JEITO = {"next", "nuxt", "astro", "gatsby", "expo", "react-native", "@remix-run/react", "@react-router/dev", "electron", "@angular/core", "vue", "svelte", "react-scripts"}  # estes têm a página deles em outro lugar
def _pacote(base):
    try: d = json.loads(_le(pathlib.Path(base) / "package.json") or "{}"); return d if isinstance(d, dict) else {}
    except ValueError: return {}
def casca(base):
    """React com App e sem página, ou com uma página que chama um arquivo que ninguém fez: o index.html e o main que faltam. -> ({arquivo: conteúdo}, pasta da página, pasta do código). ({}, "", "") se não é o caso."""
    b = pathlib.Path(base); nada = ({}, "", ""); pj = _pacote(b); ds = {**(pj.get("dependencies") if isinstance(pj.get("dependencies"), dict) else {}), **(pj.get("devDependencies") if isinstance(pj.get("devDependencies"), dict) else {})}
    if _OUTRO_JEITO & set(ds): return nada
    ns = [pasta.curto(b, p) for p in pasta.arquivos(b, 3000)]
    perto = lambda xs: min(xs, key=lambda n: (n.count("/"), n), default=""); pag, pede = perto([n for n in ns if n.lower().endswith((".html", ".htm"))]), ""
    if pag:
        m = re.search(r"""(?i)<script\b[^>]*\bsrc\s*=\s*["']\.?/?((?:[\w.-]+/)*(?:main|index)\.[jt]sx?)["']""", _le(b / pag)); fica = pag.rpartition("/")[0]; pede = (fica + "/" if fica else "") + m.group(1) if m else ""
        if not pede or (b / pede).is_file() or (b / m.group(1)).is_file(): return nada
    entra = perto([n for n in ns if re.search(r"(?:^|/)(?:main|index)\.[jt]sx?$", n) and re.search(r"\bcreateRoot\b|ReactDOM\s*\.\s*render", _le(b / n))]); app = perto([n for n in ns if re.search(r"(?:^|/)App\.(?:[jt]sx|js)$", n)])
    if not entra and not app or pag and (entra or not app): return nada
    casa = (entra or app).rpartition("/")[0]; raiz = casa.rpartition("/")[0] if casa.rsplit("/", 1)[-1] == "src" else casa; novos = {}
    if not entra:
        t = _le(b / app); ts = app.endswith(".tsx"); solto = not re.search(r"\bexport\s+default\b|\bas\s+default\b", t) and re.search(r"\bexport\s+(?:function|const|class)\s+App\b", t)
        css = next((x for x in ("index.css", "style.css", "styles.css", "global.css", "globals.css") if (b / casa / x).is_file() and x not in t), ""); velho = re.search(r"\d+", str(ds.get("react", ""))); velho = velho and int(velho.group()) < 18
        entra = pede or (casa + "/" if casa else "") + ("main.tsx" if ts else "main.jsx"); perto_ = pasta.pathlib.PurePosixPath(os.path.relpath(app.rsplit(".", 1)[0], entra.rpartition("/")[0] or ".").replace("\\", "/")).as_posix(); perto_ = perto_ if perto_.startswith(".") else "./" + perto_; alvo = "document.getElementById('root')" + ("!" if ts else "")
        novos[entra] = ("import React from 'react';\n" + ("import ReactDOM from 'react-dom';\n" if velho else "import { createRoot } from 'react-dom/client';\n") + f"import {'{ App }' if solto else 'App'} from '{perto_}{'' if ts else '.' + app.rsplit('.', 1)[-1]}';\n" + (f"import '{perto_[:-3]}{css}';\n" if css else "")
                        + "\n" + (f"ReactDOM.render(<App />, {alvo});\n" if velho else f"createRoot({alvo}).render(\n  <React.StrictMode>\n    <App />\n  </React.StrictMode>\n);\n"))
    if pag: return novos, raiz, casa
    titulo = re.sub(r"[-_]+", " ", re.sub(r"[^\w -]", "", str(pj.get("name") or b.name))).strip(); titulo = titulo[:1].upper() + titulo[1:] or "Meu site"; src = "/" + (entra[len(raiz) + 1:] if raiz else entra)
    novos[(raiz + "/" if raiz else "") + "index.html"] = f'<!doctype html>\n<html lang="pt-BR">\n  <head>\n    <meta charset="UTF-8" />\n    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n    <title>{titulo}</title>\n  </head>\n  <body>\n    <div id="root"></div>\n    <script type="module" src="{src}"></script>\n  </body>\n</html>\n'
    return novos, raiz, casa

def sem_pagina(base):
    """Projeto em React, dos que precisam de uma página, e não tem nenhuma."""
    pj = _pacote(base); ds = {**(pj.get("dependencies") or {}), **(pj.get("devDependencies") or {})} if all(isinstance(pj.get(k) or {}, dict) for k in ("dependencies", "devDependencies")) else {}
    return "react" in ds and not _OUTRO_JEITO & set(ds) and not pasta.pagina(pathlib.Path(base))

# ---------- importou um arquivo que ninguém criou ----------
_IMPORTA = re.compile(r"""(?m)^[ \t]*(?:import|export)\b[^'"\n;]*?(?:\bfrom\s*)?['"]((?:\.{1,2}|@|~)/[^'"\n]+)['"]|^[ \t]*[^'"\n;]*\}\s*from\s*['"]((?:\.{1,2}|@|~)/[^'"\n]+)['"]""")
_FINS = ("", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".json", ".css", ".scss", ".svg", ".png", ".jpg", ".webp", ".d.ts", "/index.jsx", "/index.tsx", "/index.js", "/index.ts")
def sem_arquivo(base, nome, texto):
    """Os caminhos que este arquivo importa e que não existem no projeto."""
    if not nome.lower().endswith((".jsx", ".tsx", ".js", ".ts", ".mjs")): return []
    b = pathlib.Path(base).resolve(); casa = nome.split("src/")[0] + "src" if "src/" in nome else ""; falta = []; todos = None
    for q in dict.fromkeys(a or c for a, c in _IMPORTA.findall(re.sub(r"/\*.*?\*/", "", texto, flags=re.S))):
        x = q.split("?")[0]; de = [b / casa / x[2:], b / x[2:]] if x[0] in "@~" else [(b / nome).parent / x]
        if any(pathlib.Path(str(d) + f).is_file() for d in de for f in _FINS): continue
        if x[0] in "@~":  # o atalho pode levar a outra pasta: só falta mesmo se não tem em lugar nenhum
            todos = todos if todos is not None else ["/" + pasta.curto(b, p) for p in pasta.arquivos(b, 5000)]
            if not casa or any(n.endswith("/" + x[2:] + f) for n in todos for f in _FINS): continue
        falta.append(q)
    return falta
def onde_criar(nome, q):
    """O arquivo que falta, com a terminação certa: "./lib/useCart" pedido pelo src/App.jsx -> src/lib/useCart.jsx"""
    x = q.split("?")[0]; casa = nome.split("src/")[0] + "src" if "src/" in nome else ""; p = os.path.normpath((casa + "/" + x[2:]) if x[0] in "@~" else os.path.join(os.path.dirname(nome), x)).replace("\\", "/"); f = p.rsplit("/", 1)[-1]
    if re.search(r"\.(?:jsx?|tsx?|mjs|json|s?css|svg|png|jpe?g|webp|gif)$", f): return p
    ts = nome.endswith((".ts", ".tsx")); so_dado = re.search(r"(?:^|/)(?:data|lib|utils?|helpers|constants|config|services|api)/", p) and not re.match(r"[A-Z]|use[A-Z]", f); return p + ((".ts" if ts else ".js") if so_dado else ".tsx" if ts else ".jsx")
def o_que_usa(texto, q):
    """Os nomes que o import espera deste arquivo: "useCart, e o export default como Cart"."""
    m = re.search(r"import\s+([^'\";]*?)\s*from\s*['\"]" + re.escape(q) + r"['\"]", texto)
    if not m: return ""
    d = re.match(r"\s*([\w$]+)\s*(?:,|$)", m.group(1)); n = re.search(r"\{([^}]*)\}", m.group(1)); nomes = [x.split(" as ")[0].strip() for x in n.group(1).split(",") if x.strip()] if n else []
    return ", e ".join(x for x in (("export default " + d.group(1)) if d else "", "export { " + ", ".join(nomes) + " }" if nomes else "") if x)

# ---------- o servidor respondeu? ----------
def no_ar(url):
    """O número que o servidor deste PC devolve na página (200, 404...). None se não tem ninguém lá."""
    m = re.match(r"(https?)://localhost(?::(\d+))?(/\S*)?$", url)
    if not m: return None
    if m.group(1) == "https":
        try: socket.create_connection(("localhost", int(m.group(2) or 443)), 3).close(); return 200  # certificado feito em casa: só dá pra saber que tem alguém
        except OSError: return None
    c = http.client.HTTPConnection("localhost", int(m.group(2) or 80), timeout=6)
    try: c.request("GET", (m.group(3) or "/").split("#")[0], headers={"Accept": "text/html,*/*"}); return c.getresponse().status
    except (OSError, http.client.HTTPException): return None
    finally: c.close()
SERVE = re.compile(r"(?i)^\s*(?:(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:dev|start|serve|preview)(?::\w+)?\b|(?:npx\s+(?:-y\s+|--yes\s+)?)?(?:vite(?!\s+(?:build|optimize|--version))|next\s+dev|serve|http-server|live-server|nodemon)\b|(?:python|py)\s+-m\s+http\.server\b|flask\s+run\b|uvicorn\b|(?:python|py)\s+\S*manage\.py\s+runserver\b)(?!.*--help)")  # estes ligam e não terminam

# ---------- "cadê a prévia?" ----------
_ENFEITE = r"(?:(?:jarvis|mano|cara|vei|velho|po|poxa|porra|caralho|ei|e|ue|uai|oxe|mas|entao|ta|ok|beleza|blz|agora|opa|oi|ai|nao|vc|voce|me|pode|podes|consegue|da pra|por favor|pfv|pf)\W+)*?"
_ALVO = r"(?:(?:o|a|os|as|esse|essa|este|esta|meu|minha|no|na|do|da|um|uma)\s+)*(?:preview|previews|preveiw|previu|previa|previas|pre ?visualizacao|visualizacao|site|pagina|tela|loja|projeto|app|aplicativo|resultado|sistema|landing(?: page)?|ecommerce|e-commerce|html)(?:\s+(?:do|da|de|dele|dela|disso|em)\b(?:\s+(?:site|projeto|pagina|loja|app|code|ecommerce|tela|previa|preview))?)?"
_FIM = r"(?:\W+(?:ai|aqui|agora|pra mim|para mim|pra eu ver|para eu ver|pra ver|po|porra|mano|cara|vei|velho|jarvis|por favor|pfv|pf|ja|de novo|dnv|do lado|ao lado|no navegador|na previa|ao vivo|entao|nao|nada|funcionando|rodando|pronto|pronta|mesmo|ainda|que (?:tu|voce|vc) (?:fez|criou)|ta|esta|sumiu|viu|como (?:ta|esta|ficou)))*\W*"
_VER = re.compile(rf"\W*{_ENFEITE}(?:(?:cade|kd|cad|quede|onde (?:esta|ta|fica|foi|vejo|eu vejo|foi parar|aparece))\s+{_ALVO}|(?:mostr[ae]r?|abr[ae]|abrir|abre|carreg[ae]r?|exib[aei]r?|rod[ae]r?|ver|ve|deixa eu ver|quero (?:ver|abrir)|queria ver|posso ver|preciso ver|gostaria de ver|como (?:eu )?(?:vejo|abro|faco pra ver))\s+{_ALVO}|(?:mostr[ae]r?|ver|deixa eu ver|quero ver|queria ver)\s+como\s+(?:ta|esta|ficou|saiu|vai)(?:\s+ficando)?(?:\s+{_ALVO})?|(?:abr[ae]|mostr[ae])(?=\W+(?:ai|aqui|no navegador|do lado|ao lado|pra (?:eu|mim))\b)|(?:[oa]\s+)?(?:preview|previa)){_FIM}")
_BRANCO = re.compile(rf"\W*{_ENFEITE}(?:{_ALVO}\s+)?(?:(?:ta|esta|ficou|continua|veio|abriu|abre|aparece|apareceu|segue|deu|da|(?:(?:ta|esta) )?dando|so (?:aparece|tem|vejo))\s+)?(?:(?:tudo|toda|todo|ainda|so|uma?|a|tela|pagina|coisa|em)\s+)*(?:branc[oa]|vazi[oa]|pret[oa]|sem nada|sumiu|404|erro 404){_FIM}|\W*{_ENFEITE}(?:ta |esta |continua |ficou |veio )?sem (?:a |o )?(?:preview|previa|pagina|site){_FIM}"
                     rf"|\W*{_ENFEITE}(?:{_ALVO}\s+)?(?:nada (?:aparece|apareceu|abre|abriu|carrega|carregou)|(?:nao|n)\s+(?:(?:ta|esta|to|estou|consigo|tem|da pra)\s+)?(?:abr\w+|aparec\w+|carreg\w+|mostr\w+|rod(?:a|ou|ando)|funcion\w+|vejo|vi|ver|vendo|no ar|ligad[oa]|(?:o |a )?(?:preview|previa|pagina|site))(?:\s+(?:nada|{_ALVO}))?){_FIM}")
_NEGA = re.compile(rf"\W*(?:(?:jarvis|mano|cara|vei|velho|po|porra|ue|uai|oxe|mas|e|que)\W+)*(?:(?:ta|esta|foi|abriu|apareceu|rodou|funcionou|carregou)(?: (?:rodando|abrindo|aparecendo|funcionando|pronto|aberto|aberta|no ar))? (?:nao|nada)|(?:nao|n) (?:ta|esta|tava|foi|rodou|abriu|apareceu|funcionou|carregou|deu)(?: (?:nao|nada|certo|rodando|abrindo|aparecendo|funcionando|pronto|aberto|aberta|no ar))*|nao|mentira|que nada|ainda nao|nada(?: ainda)?|(?:continua|ta|esta) (?:igual|(?:n?a )?mesma(?: coisa)?|do mesmo jeito|nao)|(?:a )?mesma coisa|nem (?:abriu|rodou|apareceu)|cade)(?:\W+(?:mano|cara|vei|velho|po|porra|jarvis|ainda|nao|aqui|ai))*\W*")
def quer_ver(texto):
    """"cadê o preview?", "mostra o site", "tela branca": a pessoa quer ver a página, e mais nada. -> "ver", "branco" ou "" """
    t = _sa(texto)
    if not t or len(t) > 90: return ""
    return "ver" if _VER.fullmatch(t) else "branco" if _BRANCO.fullmatch(t) else ""
def negou(texto): return bool(len(_sa(texto)) <= 60 and _NEGA.fullmatch(_sa(texto)))
