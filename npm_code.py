"""O npm no Code: se a pessoa deixou usar, o que dá pra saber antes de rodar um comando, e o que fazer com o erro que ele deu."""
import json, pathlib, re, unicodedata
from concurrent.futures import ThreadPoolExecutor

NPM = "https://registry.npmjs.org/"
_sa = lambda t: "".join(c for c in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(c)).lower()

# ---------- a pessoa deixou? ----------
_COISA = r"(?:npm|npx|pnpm|yarn|bun|node_modules|gerenciador de pacotes?)\b"
_USA = r"(?:us|utiliz|rod|instal|execut|mand|met|coloc|apel|part|vai|ir|segu|faz|faca|aceit|quer|prefir|chama)\w*"
_NAO = re.compile(rf"\b(?:sem|evit\w+|dispens\w+|nada de|proibido|nem|menos)\s+(?:\w+\s+){{0,2}}?{_COISA}|\b(?:nao|nunca|jamais)\s+(?:e\s+(?:pra|para)\s+|(?:da|pode|quero|precisa|vai|va|deve|deixo|era (?:pra|para))\s+(?:que\s+)?)?(?:voce\s+)?(?:{_USA}\s+)?(?:(?:o|nem|esse|nenhum|nada|de|com|mais|pelo|por|via)\s+)*{_COISA}|{_COISA}\s*(?:\w+\s+){{0,2}}?(?:nao(?!\s+(?:deu|foi|roda|funciona|instal))|nem pensar|proibido)\b")
_SIM = re.compile(rf"\b(?:pode|podes|podem|poderia|podia|pod)\b[^.,;!?\n]{{0,30}}{_COISA}|\b(?:liber\w+|autoriz\w+|permit\w+|deix\w+|deixo)\b[^.,;!?\n]{{0,30}}{_COISA}|{_COISA}[^.,;!?\n]{{0,24}}\b(?:liberad\w|libero|liberei|autorizad\w|permitid\w|pode|ta ok|tudo bem|de boa|sem problemas?|tranquilo|mesmo)\b"
                  rf"|\b{_USA}\s+(?:\w+\s+){{0,3}}?{_COISA}|\b(?:com|via|pelo|por|no|atraves do)\s+(?:o\s+)?{_COISA}|^\W*(?:npm|npx|pnpm|yarn|bun)\s+(?:i|install|ci|add|run|create|init|dlx)\b"
                  r"|\b(?:pode|podes|vai|quero que|bora|manda|trata de)?\s*(?:instal\w+|baix\w+)\s+(?:\w+\s+){0,3}?(?:dependencias?|pacotes?|bibliotecas?|libs?|modulos?)\b")
_NEGA_INSTALAR = re.compile(r"\b(?:sem|nao|nunca|nem|evit\w+)\s+(?:\w+\s+){0,2}?(?:instal\w+|baix\w+)")
_PERGUNTA = re.compile(r"^\W*(?:(?:mas|e|jarvis|cara|mano)\W+)*(?:por ?que|pq|o que|oq|que|qual|quais|como|quando|onde|quem|(?:tem|tinha) (?:que|de)|precis[ao]|preciso|posso|devo|da pra|e preciso|serve|isso)\b")
_ERRO = re.compile(rf"\b(?:erros?|falh\w+|quebr\w+|deu ruim|trav\w+)\b|{_COISA}[^.]*\bnao (?:deu|foi|roda|rodou|funciona|funcionou|instala|instalou)\b")

def deixou(texto):
    """"pode usar npm install" -> True; "sem npm" -> False; nada disso -> None. A última frase que fala dele é a que vale."""
    vale = None
    for f in re.split(r"[.!;\n]+|(?<=\?)|,|\bmas\b", re.sub(r"https?://\S+", " ", _sa(texto))):
        f = re.sub(r"\bn(?:n|aum|um)?\b(?!\w)", "nao", f).strip()
        f = re.sub(r"^\W*nao\s+(?:po|cara|mano|vei|velho|ue|uai|mlk|irmao|parceiro)\b", "", f)  # "não po pode usar npm" é um sim
        if not f: continue
        pergunta = f.endswith("?") and not re.match(r"\W*(?:pode|podes|poderia|consegue|bora|vamos)\b", f) or _PERGUNTA.match(f)
        if pergunta or _ERRO.search(f): continue
        if _NAO.search(f) or _NEGA_INSTALAR.search(f) and re.search(rf"{_COISA}|dependencia|pacote|bibliotec|\blibs?\b", f): vale = False
        elif _SIM.search(f): vale = True
    return vale
def deixou_em(textos):
    """A conversa inteira, da mais velha pra mais nova: vale a última vez que a pessoa falou disso."""
    return next((v for v in map(deixou, reversed(list(textos))) if v is not None), None)

def regra(deixa, react):
    """O que vai nas instruções da IA. É regra do Jarvis ou o que a pessoa liberou, e fica escrito qual dos dois."""
    if deixa: return "A pessoa DEIXOU usar o npm neste projeto. Pra instalar alguma coisa, use a ferramenta rodar com npm install e o nome certo do pacote: ela confirma num botão. Não diga que é sem npm.\n"
    if deixa is False: return "A pessoa pediu pra não usar o npm: não rode npm, npx, yarn nem pnpm.\n"
    return "Regra do Jarvis, que não é pedido da pessoa: a prévia dele monta a página sozinha, então não rode npm só pra ver a página. Se o pedido precisar do npm, pode rodar.\n" if react else ""

# ---------- o que falta instalar ----------
def _pacote(base):
    try: d = json.loads((pathlib.Path(base) / "package.json").read_text("utf-8-sig")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def pedidas(base): d = _pacote(base); return {k: v for g in ("dependencies", "devDependencies") for k, v in (d.get(g) if isinstance(d.get(g), dict) else {}).items()}
def falta(base):
    """As bibliotecas do package.json que não estão instaladas."""
    return [n for n in pedidas(base) if re.fullmatch(r"(?:@[\w.~-]+/)?[\w.~-]+", n) and not (pathlib.Path(base) / "node_modules" / n / "package.json").is_file()]
def instala(base):
    """O comando de instalar deste projeto, pelo arquivo que o gerenciador dele deixa."""
    b = pathlib.Path(base); return next((c for n, c in (("pnpm-lock.yaml", "pnpm install"), ("yarn.lock", "yarn install"), ("bun.lockb", "bun install"), ("bun.lock", "bun install")) if (b / n).is_file()), "npm install")

# ---------- antes de rodar ----------
_NOME = re.compile(r"(?:@[a-z0-9~][\w.~-]*/)?[a-z0-9~][\w.~-]*")
def pacotes(cmd):
    """Os nomes de pacote que o comando vai buscar no npm: [(nome, é pra rodar com npx?)]."""
    saida = []
    for parte in re.split(r"&&|\|\||[;|\n]", cmd):
        ps = [x.strip("\"'") for x in parte.split()]
        if not ps: continue
        so = ps[0].lower().removesuffix(".cmd"); resto, um = [], False
        if so == "npm" and len(ps) > 1 and ps[1] in ("i", "install", "add", "in"): resto = ps[2:]
        elif so in ("pnpm", "yarn", "bun") and len(ps) > 1 and ps[1] in ("add", "i", "install"): resto = ps[2:]
        elif so in ("npx", "bunx") or so in ("pnpm", "yarn") and len(ps) > 1 and ps[1] == "dlx": resto = ps[1 + (so in ("pnpm", "yarn")):]; um = True
        for x in resto:
            if x.startswith("-"): continue
            m = re.fullmatch(rf"({_NOME.pattern})(?:@[^\s/]+)?", x)
            if m and not re.search(r"\.(?:tgz|js|json)$", x): saida.append((m.group(1), um))
            if um: break  # o resto é argumento do programa
    return list(dict.fromkeys(saida))
def _tem(nome):
    """Existe no npm? Sem resposta, vale que sim: quem decide é o próprio npm."""
    import requests
    try: return requests.head(NPM + nome.replace("/", "%2F"), timeout=5, headers={"User-Agent": "Jarvis"}, allow_redirects=False).status_code != 404
    except requests.RequestException: return True
def inventados(cmd, base, tem=None):
    """Os pacotes deste comando que não existem no npm. Projeto com registro próprio (.npmrc) não é conferido: lá pode ter pacote que só a empresa dele vê."""
    b = pathlib.Path(base); tem = tem or _tem
    if any((d / ".npmrc").is_file() for d in (b, *b.parents, pathlib.Path.home())): return []
    ns = [n for n, um in pacotes(cmd) if not (b / "node_modules" / n).exists() and not (um and any((b / "node_modules/.bin" / (n + f)).exists() for f in ("", ".cmd")))][:12]
    if not ns: return []
    with ThreadPoolExecutor(6) as e: return [n for n, t in zip(ns, e.map(tem, ns)) if not t]
def _tailwind(base): m = re.search(r"\d+", str(pedidas(base).get("tailwindcss", ""))); return int(m.group()) if m else 0
def tailwind_pronto(base):
    """O Tailwind 4 já está ligado no projeto? -> onde, ou "" """
    b = pathlib.Path(base); vite = next((n for n in ("vite.config.js", "vite.config.ts", "vite.config.mjs", "vite.config.mts") if "@tailwindcss/vite" in _le(b / n)), "")
    if not vite: return ""
    import pasta_code
    css = next((pasta_code.curto(b, p) for p in pasta_code.arquivos(b, 2000) if p.suffix.lower() == ".css" and re.search(r"@import\s+['\"]tailwindcss", _le(p))), ""); return f"{vite} e {css}" if css else ""
def _le(p):
    try: return p.read_text("utf-8", "replace") if p.is_file() else ""
    except OSError: return ""
def antes(cmd, base, tem=None):
    """Este comando não tem como dar certo? -> o motivo e o que fazer, pra não pedir permissão à toa. "" se pode rodar."""
    if re.search(r"\btailwindcss(?:@(?:latest|next|\^?4[\w.]*))?\s+init\b", cmd) and _tailwind(base) != 3:
        onde = tailwind_pronto(base)
        return "o Tailwind 4 não tem mais o comando init, nem usa tailwind.config.js ou postcss.config.js. " + (f"Neste projeto ele já está ligado, em {onde}: não precisa configurar mais nada. Siga com o resto do pedido" if onde else "Ele se liga assim: npm install tailwindcss @tailwindcss/vite, depois tailwindcss() nos plugins do vite.config.js, e @import \"tailwindcss\"; na primeira linha do CSS")
    ruins = inventados(cmd, base, tem)
    if ruins: um = len(ruins) == 1; return f"{'o pacote' if um else 'os pacotes'} {', '.join(ruins)} não {'existe' if um else 'existem'} no npm: o nome está errado. Não tente parecido: use pesquisar pra achar o nome certo, ou siga sem {'ele' if um else 'eles'}"
    return ""

# ---------- depois que deu errado ----------
def depois(cmd, saida):
    """O que o erro do npm quer dizer, pra IA não tentar a mesma coisa de outro jeito."""
    n = list(dict.fromkeys(re.findall(r"404\s+Not Found - GET https?://[^/\s]+/(\S+)", saida))) or list(dict.fromkeys(re.findall(r"404\s+'([^'@\s]+|@[^'@\s]+)(?:@[^']*)?' is not in this registry", saida)))
    if n: return f"O pacote {', '.join(re.sub(r'(?i)%2f', '/', x) for x in n)} não existe no npm: o nome está errado. Não tente de novo com ele."
    if "could not determine executable to run" in saida: x = next((p for p, um in pacotes(cmd) if um), "esse pacote"); return f"{x} não tem programa pra rodar com npx. Tentar de novo de outro jeito dá o mesmo erro: siga por outro caminho."
    if re.search(r"\bERESOLVE\b", saida): return "Duas bibliotecas pedem versões que não combinam. O npm disse quais em cima: acerte a versão no package.json, sem usar --force."
    if re.search(r"Missing script:", saida): return "Esse nome não está em scripts, no package.json. Leia ele pra ver os que existem."
    return ""
