"""Anotações por voz: "anota: comprar ração", "o que eu anotei?", "apaga a última". Ficam em dados/notas.json, só no seu PC."""
import datetime, json, pathlib, re, threading, time

ARQ = [None]; _T = threading.Lock(); ULTIMA = [0.0]  # quando mexeu nas notas por último ("apaga a última" logo depois vale pra nota)

def iniciar(arquivo): ARQ[0] = pathlib.Path(arquivo)
_MEM = {"notas": [], "apagadas": []}  # sem arquivo (testes): fica na memória
def _dados():
    if not ARQ[0]: return _MEM
    try: return json.loads(ARQ[0].read_text("utf-8"))
    except (OSError, ValueError): return {"notas": [], "apagadas": []}
def _salva(d):
    if not ARQ[0]: return
    tmp = ARQ[0].with_suffix(".tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8"); tmp.replace(ARQ[0])

def anotar(texto):
    texto = texto.strip().rstrip(".")
    if not texto: return "Anotar o quê? Fala: anota, e o que é."
    with _T:
        d = _dados(); d["notas"].append({"texto": texto[0].upper() + texto[1:], "quando": datetime.datetime.now().isoformat(timespec="minutes")}); _salva(d); n = len(d["notas"])
    ULTIMA[0] = time.time()
    return f"Anotado. Você tem {n} anotaç{'ão' if n == 1 else 'ões'}."

def _quando(iso):
    try: d = datetime.datetime.fromisoformat(iso)
    except ValueError: return ""
    dias = (datetime.date.today() - d.date()).days
    return "hoje" if dias == 0 else "ontem" if dias == 1 else f"dia {d.day}"

def ler(quantas=5):
    with _T: notas = _dados()["notas"]
    ULTIMA[0] = time.time()
    if not notas: return "Você não tem nenhuma anotação."
    if quantas == 1: n = notas[-1]; return f"A última, de {_quando(n['quando'])}: {n['texto']}."
    ult = notas[-quantas:][::-1]
    cab = f"Você tem {len(notas)} anotaç{'ão' if len(notas) == 1 else 'ões'}" + (f". As {len(ult)} mais novas" if len(notas) > quantas else "")
    return cab + ": " + "; ".join(n["texto"] for n in ult) + "."

def apagar(qual="ultima", texto=""):
    with _T:
        d = _dados(); notas = d["notas"]
        if not notas: return "Não tem nenhuma anotação pra apagar."
        if qual == "todas": tiradas = list(notas); notas.clear()
        elif texto:
            import unicodedata
            def n(x): return "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")
            achou = [x for x in notas if n(texto) in n(x["texto"])]
            if not achou: return f"Não achei anotação sobre {texto}."
            tiradas = [achou[-1]]; notas.remove(achou[-1])
        else: tiradas = [notas.pop(0 if qual == "primeira" else -1)]
        d.setdefault("apagadas", []).extend(tiradas); d["apagadas"] = d["apagadas"][-50:]  # dá pra recuperar no arquivo
        _salva(d)
    ULTIMA[0] = time.time()
    if qual == "todas": return f"Apaguei as {len(tiradas)} anotações."
    return f"Apaguei: {tiradas[0]['texto']}."

def comando(cmd, **k): return {"anotar": anotar, "ler": ler, "apagar": apagar}[cmd](**k)

ANOTA = r"(?:anot\w*|anote|toma nota|tome nota|faz uma nota|faca uma nota|cria uma nota|crie uma nota|nova nota|salva uma nota|registra|guarda essa|guarda isso|guarda ai)"
def regra(t):
    m = re.match(rf"^(?:(?:jarvis|me)\s+)?{ANOTA}(?:\s+(?:ai|isso|pra mim|uma nota|uma anotacao|a nota|essa|nas notas|ai pra mim))*[:,]?\s+(?:(?:que|de que|o seguinte|isso)\s*[:,]?\s+)?(.+)$", t)
    if m and not re.fullmatch(r"(?:ai|isso|essa|pra mim)", m.group(1)): return ("nota", {"cmd": "anotar", "texto": m.group(1)})
    if re.search(r"\b(?:apag|exclu|remov|delet|risc|tir)\w*\b", t):
        if re.search(r"\b(?:anotac\w*|notas?)\b", t) or (time.time() - ULTIMA[0] < 120 and re.fullmatch(r"(?:apag|exclu|remov|delet|risc|tir)\w* (?:a )?(?:ultima|primeira)(?: que eu fiz)?", t)):
            if re.search(r"\btod[oa]s\b|\btudo\b", t): return ("nota", {"cmd": "apagar", "qual": "todas"})
            m = re.search(r"\b(?:anotac\w*|nota)\s+(?:de|do|da|sobre|que fala de|que fala do|que fala da)\s+(.+)$", t)
            if m and not re.match(r"(?:hoje|ontem)$", m.group(1)): return ("nota", {"cmd": "apagar", "texto": m.group(1)})
            return ("nota", {"cmd": "apagar", "qual": "primeira" if "primeira" in t else "ultima"})
    if re.search(r"\bo que (?:eu )?(?:anotei|tinha anotado|tenho anotado)\b|\b(?:le|ler|leia|fala|diz|diga|mostra|quais sao|quais|qual|lista|ve|ver|repete)\w*\b.*\b(?:anotacoes|notas|anotacao|nota)\b|^(?:minhas )?(?:anotacoes|notas)$|\btenho (?:alguma )?(?:anotacao|nota)\b", t):
        return ("nota", {"cmd": "ler", "quantas": 1 if re.search(r"\bultima\b", t) else 5})
    return None
