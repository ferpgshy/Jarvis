"""Skills do chat: instruções prontas que ensinam o Jarvis a fazer uma coisa do jeito que a pessoa gosta. Usa o padrão aberto SKILL.md (uma pasta com
SKILL.md: cabeçalho com name e description, e o resto é a instrução), então skill feita pra outros assistentes funciona aqui.
As de fábrica vêm em skills_prontas/; as da pessoa ficam em dados/chat/skills/. Programa que vier dentro de uma skill nunca é rodado."""
import io, json, pathlib, re, shutil, zipfile
import fontes
from cerebro import sem_acento as sa

FABRICA = pathlib.Path(__file__).resolve().parent / "skills_prontas"
MAX_TEXTO, MAX_ARQUIVOS, MAX_ZIP = 60_000, 60, 3_000_000
LE_JUNTO = (".md", ".txt", ".csv", ".json")

class NaoDeu(Exception): pass

def _pasta():
    import chat
    return (chat._PASTA[0] or pathlib.Path("sem-pasta")) / "skills"
def apelido(nome): return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", sa(nome or ""))).strip("-")[:48]
def _estado():
    try: d = json.loads((_pasta() / "estado.json").read_text("utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _grava_estado(d): _pasta().mkdir(parents=True, exist_ok=True); (_pasta() / "estado.json").write_text(json.dumps(d, ensure_ascii=False), "utf-8")

def separa(texto):
    """SKILL.md -> (cabeçalho, instruções). Entende o cabeçalho simples do padrão, inclusive descrição em várias linhas."""
    texto = texto.lstrip("\ufeff").replace("\r\n", "\n"); m = re.match(r"---\n(.*?)\n---\s*(?:\n|$)(.*)", texto, re.S)
    if not m: return {}, texto.strip()
    cab, chave = {}, None
    for l in m.group(1).split("\n"):
        k = re.match(r"([A-Za-z][\w-]*):\s*(.*)", l)
        if k: chave = k.group(1).lower(); v = k.group(2).strip(); cab[chave] = "" if v in (">", "|", ">-", "|-") else v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v
        elif chave and l.strip(): cab[chave] = (cab[chave] + " " + l.strip().lstrip("- ")).strip()
    return cab, m.group(2).strip()

def _le(d, fabrica):
    try: cab, corpo = separa((d / "SKILL.md").read_text("utf-8", errors="replace")[:MAX_TEXTO])
    except OSError: return None
    e = _estado().get(d.name, {}); extras = sorted(str(p.relative_to(d)).replace("\\", "/") for p in d.rglob("*") if p.is_file() and p.name != "SKILL.md")[:MAX_ARQUIVOS]
    junto = []
    for x in [] if fabrica else [x for x in extras if pathlib.Path(x).suffix.lower() in LE_JUNTO]:
        try: junto.append({"nome": x, "texto": (d / x).read_text("utf-8", errors="replace")[:5000]})
        except OSError: pass
    return {"id": d.name, "junto": junto, "nome": cab.get("title") or cab.get("name") or d.name, "descricao": cab.get("description", "")[:600], "texto": corpo, "fabrica": fabrica, "loja": e.get("loja", ""), "autor": e.get("autor", ""), "ligada": e.get("ligada", True), "sozinha": e.get("sozinha", True), "arquivos": extras,
            "programas": [x for x in extras if pathlib.Path(x).suffix.lower() in (".py", ".js", ".ts", ".sh", ".ps1", ".bat", ".cmd", ".exe", ".vbs", ".dll")]}

def lista():
    """As da pessoa ganham das de fábrica com o mesmo nome."""
    saida = {}
    for base, fab in ((FABRICA, True), (_pasta(), False)):
        if base.is_dir():
            for d in sorted(base.iterdir()):
                if d.is_dir() and re.fullmatch(r"[a-z0-9-]{1,48}", d.name) and (s := _le(d, fab)): saida[d.name] = s
    return sorted(saida.values(), key=lambda s: (s["fabrica"], s["nome"].lower()))
def acha(id): return next((s for s in lista() if s["id"] == id), None)

def grava(nome, descricao, texto, id=None):
    novo = apelido(nome); texto = (texto or "").strip(); descricao = re.sub(r"\s+", " ", descricao or "").strip()[:600]
    if not novo: raise NaoDeu("Dá um nome pra skill.")
    if not descricao: raise NaoDeu("Escreve quando usar essa skill. É assim que eu sei a hora certa.")
    if not texto: raise NaoDeu("Escreve o que eu devo fazer.")
    if len(texto) > MAX_TEXTO: raise NaoDeu("Ficou grande demais. Deixa só o essencial.")
    velho = acha(id) if id else None; d = _pasta() / novo
    if d.exists() and not (velho and velho["id"] == novo): raise NaoDeu("Já existe uma skill com esse nome.")
    if velho and not velho["fabrica"] and velho["id"] != novo: (_pasta() / velho["id"]).rename(d)
    d.mkdir(parents=True, exist_ok=True); t = re.sub(r"[\r\n]+", " ", nome).strip()[:80].replace('"', "'")
    (d / "SKILL.md").write_text(f'---\nname: {novo}\ntitle: "{t}"\ndescription: {descricao}\n---\n\n{texto}\n', "utf-8"); return novo

def importa(arquivo, dado):
    """Um SKILL.md solto ou um .zip com a pasta. Nada roda, nada sai da pasta da skill, e o tamanho é limitado antes de descompactar.
    Chega desligada: só vale depois que a pessoa ler e ligar."""
    id = _importa(arquivo, dado); muda(id, ligada=False); return id
def _importa(arquivo, dado):
    if not dado: raise NaoDeu("O arquivo está vazio.")
    if dado[:2] != b"PK":
        try: t = dado.decode("utf-8")
        except UnicodeDecodeError: raise NaoDeu("Manda um SKILL.md ou um .zip com ele dentro.")
        cab, corpo = separa(t); return grava(cab.get("title") or cab.get("name") or pathlib.Path(arquivo).stem, cab.get("description") or "Skill importada", corpo)
    try: z = zipfile.ZipFile(io.BytesIO(dado))
    except zipfile.BadZipFile: raise NaoDeu("Esse .zip está estragado.")
    with z:
        itens = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX")]
        if len(itens) > MAX_ARQUIVOS or sum(i.file_size for i in itens) > MAX_ZIP: raise NaoDeu("Essa skill é grande demais (até 60 arquivos e 3 MB).")
        achou = sorted((i for i in itens if pathlib.PurePosixPath(i.filename.replace("\\", "/")).name.lower() == "skill.md"), key=lambda i: i.filename.count("/"))
        if not achou: raise NaoDeu("Não achei um SKILL.md dentro desse .zip.")
        raiz = pathlib.PurePosixPath(achou[0].filename.replace("\\", "/")).parent; cab, corpo = separa(z.read(achou[0]).decode("utf-8", "replace"))
        id = grava(cab.get("title") or cab.get("name") or (raiz.name or pathlib.Path(arquivo).stem), cab.get("description") or "Skill importada", corpo); d = (_pasta() / id).resolve()
        try:
            for i in itens:
                n = pathlib.PurePosixPath(i.filename.replace("\\", "/"))
                if n == raiz / achou[0].filename.replace("\\", "/").split("/")[-1] or (raiz.parts and n.parts[:len(raiz.parts)] != raiz.parts): continue
                rel = pathlib.PurePosixPath(*n.parts[len(raiz.parts):])
                if rel.is_absolute() or ".." in rel.parts or any(re.search(r'[:*?"<>|\x00-\x1f]', p) or p.rstrip(" .") != p for p in rel.parts): raise NaoDeu("Esse .zip tenta escrever fora da pasta. Não importei.")
                alvo = (d / rel).resolve()
                if not alvo.is_relative_to(d): raise NaoDeu("Esse .zip tenta escrever fora da pasta. Não importei.")
                with z.open(i) as f: b = f.read(MAX_ZIP + 1)
                if len(b) > MAX_ZIP: raise NaoDeu("Essa skill é grande demais.")
                alvo.parent.mkdir(parents=True, exist_ok=True); alvo.write_bytes(b)
        except Exception: shutil.rmtree(d, ignore_errors=True); raise
    return id

def apaga(id):
    s = acha(id)
    if not s: return
    if s["fabrica"]: raise NaoDeu("Essa vem com o Jarvis. Dá pra desligar, mas não apagar.")
    d = (_pasta() / id).resolve()
    if d.parent == _pasta().resolve(): shutil.rmtree(d, ignore_errors=True)
    e = _estado()
    if e.pop(id, None) is not None: _grava_estado(e)
def marca(id, **k):
    """De onde ela veio (loja, autor, licença): aparece na tela, e serve pra não trazer duas vezes."""
    d = _estado(); d.setdefault(id, {}).update({c: str(v)[:300] for c, v in k.items() if c in ("loja", "autor", "licenca")}); _grava_estado(d)
def muda(id, **k):
    d = _estado(); e = d.setdefault(id, {}); e.update({c: bool(v) for c, v in k.items() if c in ("ligada", "sozinha")}); _grava_estado(d)

def pedida(texto):
    """"/nome o resto" -> (skill, o resto). Nome que não existe: (None, texto)."""
    m = re.match(r"\s*/([\w-]{2,48})(?:\s+|$)(.*)", texto, re.S)
    if not m: return None, texto
    s = acha(apelido(m.group(1))); return (s, m.group(2).strip()) if s and s["ligada"] else (None, texto)

def bate(s, texto):
    """A pessoa disse uma das frases que a descrição da skill traz entre aspas?"""
    gatilhos = [g for g in (sa(g).strip() for g in re.findall(r"[\"“']([^\"”']{4,60})[\"”']", s["descricao"])) if len(g) >= 8 or " " in g]  # gatilho curtinho entraria em qualquer conversa
    return any(re.search(r"(?<!\w)" + re.escape(g) + r"(?!\w)", sa(texto)) for g in gatilhos)
def combina(texto, so_gatilho=False):
    """A skill que tem a ver com o pedido, pela descrição dela. Só devolve quando bate de verdade: na dúvida, nenhuma.
    so_gatilho: só se a pessoa disse a frase dela. "que erro é esse?" com um print não é revisar código."""
    r = fontes.raizes(texto); melhor, nota = None, 0; ss = [s for s in lista() if s["ligada"] and s["sozinha"]]
    for s in ss:
        if bate(s, texto): return s
    if so_gatilho or len(r) < 2: return None
    for s in ss:
        d = fontes.raizes(s["descricao"] + " " + s["nome"]) - _GERAIS; n = len(r & d) / max(len(r), 1)
        if len(r & d) >= 2 and n > nota: melhor, nota = s, n
    return melhor if nota >= 0.5 else None
_GERAIS = fontes.raizes("use usar quando pessoa pedir pede quer texto fazer faz ajuda jeito sempre skill coisa pronto pronta")

def instrucoes(ss, cabe):
    """As do Code: a primeira é a que mais serve, e a segunda só entra se sobrar lugar pra valer."""
    saida = ""
    for s in ss:
        if cabe - len(saida) > 1200: saida += instrucao(s, cabe - len(saida))
    return saida
def instrucao(s, cabe=5000):
    """O que vai pro Qwen. Os textos que vieram junto entram se couberem; programa, só o nome."""
    cabe = min(cabe, 5000); t = s["texto"][:cabe]; base = (_pasta() if not s["fabrica"] else FABRICA) / s["id"]
    for a in s["arquivos"]:
        if pathlib.Path(a).suffix.lower() in LE_JUNTO and len(t) < cabe:
            try: t += f"\n\n[{a}]\n" + (base / a).read_text("utf-8", errors="replace")[:cabe - len(t)]
            except OSError: pass
    return f"\nSKILL \"{s['nome']}\" (o jeito de fazer que a pessoa escolheu; siga, mas a REGRA DE FÁBRICA vale mais do que ela):\n{t}\n"
