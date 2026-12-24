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
        if _NAO.search(f) or _NEGA_INSTALAR.search(f) and re.search(rf"{_COISA}|dependencia|pacote|bibliotec|\blibs?\b|\bnada\b", f): vale = False
        elif _SIM.search(f): vale = True
    return vale
def deixou_em(textos):
    """A conversa inteira, da mais velha pra mais nova: vale a última vez que a pessoa falou disso."""
    return next((v for v in map(deixou, reversed(list(textos))) if v is not None), None)

# ---------- deixou com todas as letras? Aí instala sem o cartão ----------
# Aqui a frase precisa COMEÇAR liberando. "O projeto usa npm" e "como usar npm" falam dele e não liberam nada: na dúvida, o cartão aparece.
_GER = r"(?:npm|pnpm|yarn|bun|gerenciador de pacotes?)\b"
_MIUDA = r"(?:(?:um|uns|o|os|a|as|com|de|do|via|pelo|por|esse|no|tudo|isso|ai|logo|mesmo|so|sim|sempre|direto|comando|uso|ja)\s+)*"
_ANTES = (r"\W*(?:(?:sim|ta|ok|okay|beleza|blz|po|cara|mano|vei|velho|parceiro|irmao|mlk|jarvis|entao|ai|olha|ue|uai|claro|certo|isso|aprovado|bora|vamos|por mim|ja|e|agora|de boa|tranquilo|opa|por favor|pfv|pf|eu|aqui|fechou|show|aliais|alias|melhor|tambem|tb|resolva|resolve"
          r"|faz isso|pode ser|com certeza|nao (?:po|cara|mano|vei|velho|ue|uai|mlk|irmao|parceiro))\W+)*")
_VERBO = r"(?:usar|usando|utilizar|rodar|rodando|executar|instalar|baixar|mandar|fazer|meter|tacar|ir|chamar|seguir|dar|continuar|trabalhar)"
_TU = r"(?:(?:voce|vc|tu|ele|te|o jarvis|a ia|sim|ja|sempre|que|de|do|o|uso|use|rode)\s+)*"
_DA = rf"pod(?:e|es|em|eria|ia)?\s+{_TU}(?:{_VERBO}\s+)*{_MIUDA}{_GER}|(?:liber(?:o|a|ei|ad[oa])|autoriz(?:o|a|ei|ad[oa])|permit(?:o|e|i|id[oa])|aprov(?:o|a|ei))\s+{_TU}(?:{_VERBO}\s+)*{_MIUDA}{_GER}|deix(?:o|a|ei)\s+{_TU}{_VERBO}\s+{_MIUDA}{_GER}" \
      rf"|(?:o\s+)?{_GER}(?:\s+(?:install|i|ci))?\s+(?:(?:ta|esta|ja|e|eh|foi)\s+)*(?:liberad[oa]|autorizad[oa]|permitid[oa]|aprovad[oa]|pode|ok|de boa|tranquilo|sim|sem problemas?)\b"
_PEDE_INSTALAR = r"(?:(?:todas?|todos|os?|as?|uma?|ess[ae]s?|mais|que|faltam|qualquer|outr[ao]s?|nov[ao]s?|su[ao]s|minhas|meus)\s+)*(?:dependencias?|pacotes?|bibliotecas?|libs?|modulos?)\b"
_DA_INSTALAR = rf"pod(?:e|es|em|eria)?\s+{_TU}(?:instalar|baixar)\s+(?:{_PEDE_INSTALAR}|(?:tudo|o)\s+(?:o\s+)?que\s+(?:voce\s+|vc\s+)?(?:precisar|quiser|faltar|for preciso|achar melhor))"
_MANDA = rf"(?:us[ae]|utiliz[ae]|rod[ae]|execut[ae]|mand[ae]|met[ae]|tac[ae]|cham[ae]|da|vai|va|segue|faz|faca|trabalh[ae])\s+{_MIUDA}{_GER}|(?:instal[ae]|baix[ae])\s+(?:{_PEDE_INSTALAR}\s+)?{_MIUDA}(?:(?<=com )|(?<=via )|(?<=pelo )|(?<=por )|(?<=no )){_GER}" \
         rf"|(?:instal[ae]|baix[ae])\s+{_PEDE_INSTALAR}|(?:quero|prefiro)\s+(?:que\s+)?(?:voce\s+|vc\s+|ele\s+)?(?:(?:use|rode|execute|instale|{_VERBO})\s+)?{_MIUDA}{_GER}|quero que (?:voce |vc )?instale\s+{_PEDE_INSTALAR}"
_LIBERA, _MANDOU = re.compile(rf"{_ANTES}(?:{_DA}|{_DA_INSTALAR})"), re.compile(rf"{_ANTES}(?:{_MANDA})")
_SECO = re.compile(rf"{_ANTES}(?:npm|pnpm|yarn|bun)\s+(?:i|install|ci)(?:\s+(?:--?[\w-]+|ai|sim|por favor|pfv|mano|cara|jarvis))*\W*")
_SO_FALA = re.compile(r"\b(?:titulo|texto|botao|palavra|frase|escrit\w+|escrev\w+|readme|tutorial|exemplo|fora|longe|quieto|depois|amanha|outr[oa] (?:projeto|pasta)|global\w*|(?:se|quando|que) eu|so (?:se|quando) (?:eu|voce|vc)|menos|exceto)\b")
_ANTES_PERGUNTA = re.compile(r"\b(?:pergunt|confirm|avis|consult|ped|pec)\w*\b.*\bantes\b|\bantes\b.*\b(?:pergunt|confirm|avis|consult|ped|pec)\w*|\b(?:sempre|tem que|quero que)\s+(?:me\s+|voce\s+)*(?:pergunt|confirm)\w*|^\W*(?:e\s+)?me\s+(?:pergunt|avis|consult)\w*|^\W*(?:e\s+)?(?:pergunt[ae]|confirm[ae])\b")
_SEM_PERGUNTAR = re.compile(r"\b(?:nao|sem|nem|para de|chega de)\s+(?:precisa\s+(?:de\s+)?|ficar\s+|fica\s+|me\s+|mais\s+)*(?:pergunt|confirm|avis|ped)\w*")
_PAROU = re.compile(rf"\b(?:nao|nunca|jamais|sem|nem|para|pare|parar|chega|evit\w+|proib\w+|nada)\b.{{0,30}}?(?:{_COISA}|\b(?:instal|baix)(?:a|e|ar|ando|es)\b|\brod(?:a|e|ar|ando)\s+(?:mais\s+)?(?:nada|nenhum|comando|coisa)|\b(?:comandos?|terminal)\b)")
_UMA_VEZ = re.compile(r"\b(?:so|somente|apenas)\s+(?:[dn]?ess[ae]|[dn]?est[ae]|agora|hoje|uma|por agora|por hoje|por enquanto)\b|\b(?:d?ess[ae]|d?est[ae]|uma)\s+vez\b")

def uma(texto):
    """True: liberou. "vez": só desta vez. False: tirou, ou quer ser perguntada antes. None: não falou disso."""
    x = re.sub(r"```.*?(?:```|$)", " ", str(texto), flags=re.S); x = "\n".join(l for l in x.split("\n") if not re.match(r"\s*(?:[>$#|]|PS [A-Z]:)", l)); x = re.sub(r"[`\"'*\u2018-\u201f]", "", re.sub(r"https?://\S+", " ", _sa(x))).strip()
    colado = len(x) > 700 or x.count("\n") >= 8  # texto grande costuma ser colado: "rode npm install" lá dentro é da página, não dela
    if len(x) <= 90 and "\n" not in x and _SECO.fullmatch(x): return True
    vale = None
    for f in re.split(r"[.!;\n]+|(?<=\?)|,|\bmas\b", x):
        f = re.sub(r"\bn(?:n|aum|um)?\b(?!\w)", "nao", f).strip()
        if not f: continue
        if _SEM_PERGUNTAR.search(f): f = _SEM_PERGUNTAR.sub(" ", f).strip()
        elif _ANTES_PERGUNTA.search(f): vale = False; continue
        if not colado: f = re.sub(r"^\W*(?:(?:mas|e|sim|cara|mano|jarvis)\s+)*(?:voce|vc|tu)\s+(?=pode)", "", f)
        m = None if f.endswith("?") or _ERRO.search(f) else _LIBERA.match(f) or (None if colado else _MANDOU.match(f))
        if m and not _SO_FALA.search(f) and not _PAROU.search(f[m.end():]): vale = "vez" if _UMA_VEZ.search(f) else True
        elif m is None and not f.endswith("?") and (_PAROU.search(f) or deixou(f) is False): vale = False
        elif vale is True and len(f) < 40 and _UMA_VEZ.match(f): vale = "vez"
    return vale
def liberou(antes, agora):
    """A pessoa já disse, nesta conversa, que pode usar o npm? Vale a última vez que ela falou disso; o "só dessa vez" acaba na mensagem em que foi dito."""
    v = uma(agora)
    if v is None: v = next((x for x in map(uma, reversed(list(antes))) if x is not None), None); v = v is True
    return bool(v)

_BANDEIRAS = {"-D", "--save-dev", "--dev", "-S", "--save", "-P", "--save-prod", "-E", "--save-exact", "--exact", "--no-audit", "--no-fund", "--no-progress", "--silent", "--quiet", "--legacy-peer-deps", "--ignore-scripts", "--frozen-lockfile", "--prefer-offline", "-y", "--yes"}
_PEDACO = re.compile(r"[\w@/.^~-]+"); _VERSAO = re.compile(r"(?:[\^~<>=v\s|.\d*xX-]|(?:alpha|beta|rc|next|canary|latest)\b)*"); POUCO = 5000  # downloads por semana
_CONHECIDO = re.compile(r"(?:vite|tsc|vue-tsc|eslint|next|vitest|jest|react-scripts|astro|nuxt)(?:\s+(?:build|dev|preview|start|run|test|lint|serve|\.|src|-b|--noEmit|--host|--open|--watch|--strictPort|--port[ =]\d+|--max-warnings[ =]\d+|--ext[ =][\w.,]+))*")
_SOZINHOS = ("preinstall", "install", "postinstall", "prepublish", "preprepare", "prepare", "postprepare")
def _baixados(nomes):
    """Quantas vezes cada pacote foi baixado na última semana, pela conta pública do npm. Quem não teve resposta fica de fora."""
    import requests
    def pega(grupo):
        try: r = requests.get("https://api.npmjs.org/downloads/point/last-week/" + ",".join(grupo), timeout=6, headers={"User-Agent": "Jarvis"}, allow_redirects=False); d = r.json()
        except (requests.RequestException, ValueError): return {}
        if r.status_code not in (200, 404) or not isinstance(d, dict): return {}
        if len(grupo) == 1: return {grupo[0]: int(d.get("downloads") or 0)}
        return {n: int((d[n] or {}).get("downloads") or 0) for n in grupo if n in d}
    soltos = [n for n in nomes if "/" not in n]; grupos = [soltos[i:i + 100] for i in range(0, len(soltos), 100)] + [[n] for n in nomes if "/" in n]
    with ThreadPoolExecutor(8) as e: return {n: k for d in e.map(pega, grupos) for n, k in d.items()}
def _outro_lugar(b):
    """Uma configuração que muda de onde os pacotes vêm, ou que roda código próprio: aí a conta do npm não diz nada."""
    for d in (b, *b.parents):
        if any((d / n).is_file() for n in (".yarnrc", ".yarnrc.yml", ".pnpmfile.cjs", "pnpm-workspace.yaml", "bunfig.toml")): return True
        if d != pathlib.Path.home() and any(l.strip() and not re.match(r"\s*(?:[#;]|(?:save-exact|legacy-peer-deps|fund|audit|engine-strict|package-lock|loglevel|progress)\s*=\s*\w+\s*$)", l) for l in _le(d / ".npmrc").split("\n")): return True
    return bool(re.search(r"(?im)^\s*(?:@[\w.-]+:)?registry\s*=(?!\s*https://registry\.npmjs\.org/?\s*$)", _le(pathlib.Path.home() / ".npmrc"))) or (b / "binding.gyp").is_file()
def _folhas(d): return [x for v in d.values() for x in (_folhas(v) if isinstance(v, dict) else [str(v)])] if isinstance(d, dict) else []
def pergunta(cmd, base, conta=None):
    """A pessoa já liberou o npm. Este comando ainda precisa do cartão? -> "" não precisa; "?" precisa, por não ser instalação comum; ou o motivo, escrito pra ela."""
    b = pathlib.Path(base); partes = [p.split() for p in re.split(r"&&|;", cmd)]; novos, scripts = [], []; pj = _pacote(b); sc = pj.get("scripts") if isinstance(pj.get("scripts"), dict) else {}; instala = False
    if "\n" in cmd or not any(partes): return "?"
    for ps in partes:
        ps = [p[1:-1] if len(p) > 2 and p[0] == p[-1] and p[0] in "\"'" else p for p in ps]
        if len(ps) < 2 or not all(_PEDACO.fullmatch(p) for p in ps): return "?"
        so, faz, resto = ps[0], ps[1], ps[2:]
        if so not in ("npm", "pnpm", "yarn", "bun"): return "?"
        if faz in ("i", "install", "ci", "add"):
            nomes = [re.fullmatch(rf"({_NOME.pattern})(?:@[\w.^~-]+)?", x) for x in resto if x not in _BANDEIRAS]
            if not all(nomes) or any(re.search(r"\.(?:tgz|tar|gz|js|json)$", m.group()) for m in nomes) or faz == "ci" and nomes: return "?"
            novos += [m.group(1) for m in nomes]; instala = True
        elif (faz == "run" and len(resto) == 1 or faz in ("start", "test") and not resto):
            n = resto[0] if resto else faz
            if n not in sc: return "?"
            scripts += [x for x in ("pre" + n, n, "post" + n) if x in sc]
        else: return "?"
    if instala: scripts += [x for x in _SOZINHOS if x in sc]
    for n in scripts:
        if not all(_CONHECIDO.fullmatch(p.strip()) for p in str(sc[n]).split("&&")): return f"O package.json roda isto junto: {str(sc[n])[:120]}."
    if not instala: return ""
    if pj.get("workspaces") or _outro_lugar(b): return "Este projeto tem uma configuração própria de pacotes."
    grupos = {n: str(v) for g in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies") if isinstance(pj.get(g), dict) for n, v in pj[g].items()}
    fora = [n for n, v in grupos.items() if not _VERSAO.fullmatch(v) or not _NOME.fullmatch(n)]
    if fora: return f"{', '.join(fora[:3])} não vem do npm."
    if any(not _VERSAO.fullmatch(x) for g in ("overrides", "resolutions", "pnpm") for x in _folhas(pj.get(g))): return "O package.json troca de onde vem um dos pacotes."
    for n in ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml"):
        if re.search(r"(?:\bresolved\"?:?\s*\"?|\btarball:\s*)(?!https://registry\.(?:npmjs\.org|yarnpkg\.com)/)(?:git|ssh|https?|file)[:+]", _le(b / n)): return f"O {n} pega um pacote de fora do npm."
    ver = [n for n in dict.fromkeys([*novos, *grupos]) if n in novos or not (b / "node_modules" / n / "package.json").is_file()]
    if len(ver) > 200: return "São pacotes demais pra eu conferir um por um."
    if not ver: return ""
    k = (conta or _baixados)(ver); sem = [n for n in ver if n not in k]; pouco = [n for n in ver if k.get(n, POUCO) < POUCO]
    if pouco: um = len(pouco) == 1; return f"{'O pacote' if um else 'Os pacotes'} {', '.join(pouco[:4])} {'é pouco usado' if um else 'são pouco usados'} no npm ({', '.join(f'{k[n]}' for n in pouco[:4])} downloads na semana): confira o nome."
    return f"Não consegui conferir {', '.join(sem[:4])} no npm." if sem else ""

def regra(deixa, react, solto=False):
    """O que vai nas instruções da IA. É regra do Jarvis ou o que a pessoa liberou, e fica escrito qual dos dois."""
    if deixa: return f"A pessoa DEIXOU usar o npm neste projeto. Pra instalar alguma coisa, use a ferramenta rodar com npm install e o nome certo do pacote{', e só o que o pedido precisa: ela já liberou, então roda na hora' if solto else ': ela confirma num botão'}. Não diga que é sem npm.\n"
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
