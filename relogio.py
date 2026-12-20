"""Relógio do Jarvis: timer, alarme (despertador), lembrete com hora ou prazo, soneca e cronômetro. Tudo por regra, sem IA.
Os avisos pendentes e o cronômetro ficam em dados/relogio.json: fechar, reiniciar ou atualizar o Jarvis não perde o alarme."""
import datetime, json, pathlib, re, threading, time

agora = time.time  # os testes trocam por um relógio falso
_T = threading.RLock()
AVISOS = []  # {"id", "tipo": timer|alarme|lembrete, "fim", "dur", "nome", "art", "texto", "con", "pausa", "h", "m", "livre", "dias", "acordar", "curto"}
CRONO = {"inicio": None, "acumulado": 0.0, "voltas": []}
TOCANDO = []  # repetições pendentes do toque: {"aviso", "prox", "faltam", "texto"}
ULTIMO_TOQUE = {"quando": 0.0, "aviso": None}
_ARQ, _AVISAR, _LACO, _ID, SINCRONO = [None], [print], [None], [0], [False]
REPETE = {"timer": (3, 20), "alarme": (5, 60), "lembrete": (2, 60)}  # quantas vezes toca e de quantos em quantos segundos (até alguém falar com ele)
ATRASO_MAX = 600  # o Jarvis estava fechado quando devia tocar: até 10 min atrasado ainda toca; mais que isso, só registra

# ---------- números e tempo falado ----------
UNI = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9}
DEZ = {"dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezasseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19}
DEZENAS = {"vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90}
CENTENAS = {"cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300}
PALAVRAS = {**UNI, **DEZ, **DEZENAS, **CENTENAS}
UNIDADES = {"hora": 3600, "horas": 3600, "h": 3600, "hr": 3600, "hrs": 3600, "horinha": 3600, "horinhas": 3600,
            "minuto": 60, "minutos": 60, "minutinho": 60, "minutinhos": 60, "min": 60, "mins": 60, "m": 60,
            "segundo": 1, "segundos": 1, "segundinho": 1, "segundinhos": 1, "seg": 1, "segs": 1, "s": 1}
MENOR = {3600: 60, 60: 1, 1: 1}

def _num(tk, i):
    """Número que começa em tk[i] ("25", "1,5", "vinte e cinco", "cento e vinte") -> (valor, índice depois dele) ou (None, i)."""
    if i >= len(tk): return None, i
    w = tk[i]
    if re.fullmatch(r"\d+(?:[.,]\d+)?", w): return float(w.replace(",", ".")), i + 1
    if w not in PALAVRAS: return None, i
    v, j = PALAVRAS[w], i + 1
    while j + 1 < len(tk) and tk[j] == "e" and tk[j + 1] in PALAVRAS:  # "vinte e cinco", "cento e vinte": só junta o que completa o número
        prox = PALAVRAS[tk[j + 1]]
        if (v % 100 == 0 and prox < 100) or (v % 10 == 0 and v < 100 and prox < 10): v, j = v + prox, j + 2
        else: break
    return float(v), j

def _prepara(t):
    t = re.sub(r"\bmeio-dia\b", "meio dia", re.sub(r"\bmeia-noite\b", "meia noite", t))
    t = re.sub(r"(\d)\s*h\s*(\d{2})\s*(?:min|m)?\b", r"\1 h \2", t)  # 7h30, 1h30min
    t = re.sub(r"(\d)(h|hs|min|mins|seg|segs|s)\b", r"\1 \2", t)     # 5min, 30s, 2h
    return t

def duracao(t):
    """"5 minutos", "uma hora e meia", "1h30", "2 minutos e 30", "meia hora", "um minuto e meio" -> (segundos, início, fim) em tokens. None se não tiver."""
    tk = _prepara(t).split(); total, ini, fim, i = 0.0, None, None, 0
    while i < len(tk):
        if tk[i] == "meia" and i + 1 < len(tk) and tk[i + 1] in ("hora", "horinha"):
            total += 1800; ini = i if ini is None else ini; i += 2; fim = i; continue
        if tk[i] == "um" and tk[i + 1:i + 4] == ["quarto", "de", "hora"]:
            total += 900; ini = i if ini is None else ini; i += 4; fim = i; continue
        v, j = _num(tk, i)
        if v is not None and j < len(tk) and tk[j] in UNIDADES and not (tk[j] in ("m", "s", "h") and v > 999):
            u = UNIDADES[tk[j]]; total += v * u; ini = i if ini is None else ini; k = j + 1
            if tk[k:k + 2] in (["e", "meia"], ["e", "meio"]): total += u / 2; k += 2
            elif k < len(tk) and tk[k] == "e":  # "1 hora e 30" (sem dizer minutos), "2 minutos e 15"
                v2, k2 = _num(tk, k + 1)
                if v2 is not None and (k2 >= len(tk) or tk[k2] not in UNIDADES): total += v2 * MENOR[u]; k = k2
            elif u == 3600 and k < len(tk) and re.fullmatch(r"\d{1,2}", tk[k]) and (k + 1 >= len(tk) or tk[k + 1] not in UNIDADES):  # "1h30"
                total += int(tk[k]) * 60; k += 1
            i = fim = k
            if i < len(tk) and tk[i] == "e": i += 1  # "1 hora e 20 minutos"
            continue
        if ini is not None: break  # a duração acabou
        i += 1
    if not total: return None
    return int(round(total)), ini, fim

H = r"(?:\d{1,2}|zero|uma?|duas|dois|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|catorze|quatorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte(?: e (?:uma?|duas|dois|tres))?)"
M = r"(?:\d{1,2}|meia|um quarto|(?:vinte|trinta|quarenta|cinquenta)(?: e (?:um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove))?|dez|onze|doze|treze|catorze|quatorze|quinze|dezesseis|dezessete|dezoito|dezenove|cinco|um|dois|tres|quatro|seis|sete|oito|nove)"
PERIODO = r"(?:d[ae] manha|d[ae] tarde|d[ae] noite|d[ae] madrugada|em ponto)"
M2 = r"(?:\d{2}|(?:vinte|trinta|quarenta|cinquenta)(?: e (?:um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove))?|dez|quinze)"  # minuto sem "e": "7 30", "6 quinze"
_MIN = rf"(?:\s+e\s+(?P<m>{M})|\s+(?P<m2>{M2}))(?!\s*(?:segundos?|seg|horas?)\b)(?:\s+(?:min|minutos?)\b)?"
_FORTE = re.compile(rf"\b(?:as|pras|pra as|para as|ate as|a partir das|das|la pelas|pelas)\s+(?P<h>{H})(?:\s*(?:h|hs|horas?)\b)?(?:{_MIN})?(?:\s+(?P<p>{PERIODO}))?\b")
_FRACO = re.compile(rf"\b(?:pra|para|alarme(?: (?:de|pra|para))?|despertador(?: (?:de|pra|para))?|acord\w*|despert\w*)\s+(?P<h>{H})(?!\s*(?:min|minutos?|minutinhos?|segundos?|seg|s)\b)(?:\s*(?:h|hs|horas?)\b)?(?:{_MIN})?(?!\s*(?:min|minutos?|segundos?)\b)(?:\s+(?P<p>{PERIODO}))?\b")
_MEIO = re.compile(rf"\b(?:(?:as|ao|a|pro|pra|para o|para|pra o|ate o|ate a|da|do) )?(?P<x>meio dia|meia noite)(?: e (?P<m>{M}))?\b")
_PRAS = re.compile(rf"\b(?P<m>{M})\s+(?:minutos?\s+)?(?:pras|para as|pra)\s+(?P<h>{H})\b(?:\s+(?P<p>{PERIODO}))?")

def _n(s):
    if s is None: return 0
    if s == "meia": return 30
    if s == "um quarto": return 15
    v, _ = _num(s.split(), 0); return int(v) if v is not None else None

def horario(t):
    """"as 7", "às sete e meia da noite", "pras 6h30", "meio dia", "quinze pras oito", "alarme 6 e 15" -> (h, m, período, trecho) ou None."""
    t = _prepara(t)
    m = _PRAS.search(t)
    if m and _n(m.group("m")) and _n(m.group("m")) <= 30 and _n(m.group("h")) is not None and 1 <= _n(m.group("h")) <= 24:
        h = _n(m.group("h")) - 1; return (h % 24, 60 - _n(m.group("m")), _periodo(m.group("p")), m.group())
    m = _MEIO.search(t)
    if m: return (12 if m.group("x") == "meio dia" else 0, _n(m.group("m")), "fixo", m.group())
    for r in (_FORTE, _FRACO):
        m = r.search(t)
        if not m: continue
        h, mi = _n(m.group("h")), _n(m.group("m") or m.group("m2"))
        if h is None or mi is None or h > 24 or mi > 59: continue
        return (h % 24, mi, _periodo(m.group("p")), m.group())
    return None

def _periodo(p):
    if not p: return None
    return {"manha": "manha", "tarde": "tarde", "noite": "noite", "madrugada": "madrugada", "ponto": None}[p.split()[-1]]

def hora_final(h, p, acordar=False):
    """Aplica o período: "7 da noite" -> 19. Sem período (1 a 11h) fica "livre": o relógio escolhe manhã ou tarde na hora de marcar."""
    if p == "fixo": return h, False
    if p in ("tarde", "noite") and h < 12: return h + 12, False
    if p in ("manha", "madrugada") and h == 12: return 0, False
    if p: return h, False
    if acordar or h == 0 or h >= 12: return h, False
    return h, True

SEMANA = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
SEMANA_FALA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
_DIA_SEM = r"(segunda|terca|quarta|quinta|sexta|sabado|domingo)s?(?:[- ]feiras?)?"
def dias(t):
    """-> (dia, repete, trechos). dia: None, 0 (hoje), 1 (amanhã), 2 (depois de amanhã) ou "s0".."s6" (próxima segunda...). repete: lista de dias da semana."""
    trechos = []
    def tira(rx):
        m = re.search(rx, t)
        if m: trechos.append(m.group())
        return m
    if tira(r"\b(?:tod[oa]s? (?:os |as )?dias?|diariamente|tod[oa]s? (?:as )?(?:manhas?|noites?|tardes?))\b"): return None, list(range(7)), trechos
    if tira(r"\b(?:(?:n?os |em )?dias? (?:uteis|util|de semana)|de segunda a sexta(?:[- ]feira)?|durante a semana)\b"): return None, list(range(5)), trechos
    if tira(r"\b(?:tod[oa]s? (?:os )?|n?os |aos )fins? de semana\b|\btodo (?:sabado e domingo)\b"): return None, [5, 6], trechos
    m = tira(rf"\btod[oa]s? (?:as |os )?{_DIA_SEM}(?:(?:,| e) {_DIA_SEM})*")
    if m: return None, sorted({SEMANA.index(d) for d in re.findall(r"segunda|terca|quarta|quinta|sexta|sabado|domingo", m.group())}), trechos
    if tira(r"\bdepois de amanha\b"): return 2, [], trechos
    if tira(r"\bamanha\b"): return 1, [], trechos
    if tira(r"\bhoje(?: (?:a|de) (?:noite|tarde))?\b"): return 0, [], trechos
    m = tira(rf"\b(?:n[oa] |nesse |nessa |neste |nesta |esse |essa |proxim[oa] |n[oa] proxim[oa] )?{_DIA_SEM}(?! (?:vez|opcao|parte|musica))\b")
    if m: return "s" + str(SEMANA.index(re.search(r"segunda|terca|quarta|quinta|sexta|sabado|domingo", m.group()).group())), [], trechos
    if tira(r"\bn?o fim de semana\b"): return "s5", [], trechos
    return None, [], trechos

# ---------- fala ----------
def _hs(h): return "uma" if h == 1 else "duas" if h == 2 else str(h)
def fala_hora(h, m):
    base = "meia-noite" if h == 0 else "meio-dia" if h == 12 else _hs(h - 12 if h > 12 else h)
    per = "" if h in (0, 12) else " da madrugada" if h < 5 else " da manhã" if h < 12 else " da tarde" if h < 18 else " da noite"
    mm = "" if not m else " e meia" if m == 30 else f" e {m}"
    return base + mm + per
def das_hora(h, m):
    f = fala_hora(h, m); return ("do " if h == 12 else "da " if h in (0, 1, 13) else "das ") + f
def as_hora(h, m):
    f = fala_hora(h, m); return ("ao " if h == 12 else "à " if h in (0, 1, 13) else "às ") + f
def pras_hora(h, m):
    f = fala_hora(h, m); return ("pro " if h == 12 else "pra " if h in (0, 1, 13) else "pras ") + f

def fala_tempo(s, exato=True):
    """3725 -> "uma hora e 2 minutos" (aproximado) ou "uma hora, 2 minutos e 5 segundos" (exato)."""
    s = max(0, int(round(s)))
    if not exato and s >= 600: s = int(round(s / 60)) * 60
    h, r = divmod(s, 3600); m, sec = divmod(r, 60); p = []
    if h: p.append("uma hora" if h == 1 else "duas horas" if h == 2 else f"{h} horas")
    if m: p.append(f"{m} minuto{'s' if m > 1 else ''}")
    if sec or not p: p.append(f"{sec} segundo{'s' if sec != 1 else ''}")
    return p[0] if len(p) == 1 else ", ".join(p[:-1]) + " e " + p[-1]
def fala_crono(s):
    if s < 10: return f"{s:.1f}".replace(".", ",") + " segundos"
    return fala_tempo(s)
def _faltam(s):
    t = fala_tempo(s, exato=False); um = t.startswith(("uma hora", "1 minuto", "1 segundo"))
    return ("Falta " if um else "Faltam ") + t

def _dt(ts): return datetime.datetime.fromtimestamp(ts)
def _quando(ts):
    d = (_dt(ts).date() - _dt(agora()).date()).days
    if d <= 0: return ""
    if d == 1: return " de amanhã"
    if d < 7: return f" de {SEMANA_FALA[_dt(ts).weekday()]}"
    return f" do dia {_dt(ts).day}"
def _repete_fala(dias_):
    s = sorted(dias_)
    if s == list(range(7)): return "todo dia"
    if s == list(range(5)): return "nos dias úteis"
    if s == [5, 6]: return "nos fins de semana"
    nomes = [("todo " if i >= 5 else "toda ") + SEMANA_FALA[i] for i in s]
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]

# ---------- estado ----------
def _salva():
    if not _ARQ[0]: return
    try:
        tmp = _ARQ[0].with_suffix(".tmp")
        tmp.write_text(json.dumps({"avisos": AVISOS, "crono": CRONO}, ensure_ascii=False), "utf-8"); tmp.replace(_ARQ[0])
    except Exception as e: print("[relogio] não salvei:", repr(e))

def _carrega():
    try: d = json.loads(_ARQ[0].read_text("utf-8"))
    except Exception: return
    t = agora()
    with _T:
        for a in d.get("avisos", []):
            if a.get("pausa") is None and a["fim"] < t - ATRASO_MAX:
                if a.get("dias"): a["fim"] = _proximo(a, t)
                else: print(f"[relogio] passou com o Jarvis fechado: {a['tipo']} {a.get('nome') or a.get('texto') or ''}".rstrip()); continue
            if a.get("tipo") == "lembrete" and a.get("texto"): a["texto"], a["con"] = _recado(a["texto"], a.get("con") or "de")  # lembrete guardado com o pedido colado no recado
            AVISOS.append(a); _ID[0] = max(_ID[0], a.get("id", 0))
        c = d.get("crono") or {}
        CRONO.update(inicio=c.get("inicio"), acumulado=c.get("acumulado", 0.0), voltas=c.get("voltas", []))

def iniciar(arquivo, avisar):
    """Liga o relógio: lê o que estava marcado e começa a vigiar. avisar(texto) toca o som e fala."""
    _ARQ[0], _AVISAR[0] = pathlib.Path(arquivo), avisar; _carrega()
    if AVISOS: print(f"[relogio] {len(AVISOS)} aviso(s) marcado(s)")
    if not _LACO[0]:
        _LACO[0] = threading.Thread(target=_laco, daemon=True, name="relogio"); _LACO[0].start()

def _laco():
    while True:
        time.sleep(0.25)
        try: passo()
        except Exception as e: print("[relogio] erro:", repr(e))

def _texto_toque(a):
    if a["tipo"] == "timer":
        if a.get("acordar"): return "Ei, hora de acordar."
        return f"Acabou o timer {_do(a)}." if a.get("nome") else f"Acabou o timer de {fala_tempo(a['dur'])}."
    if a["tipo"] == "lembrete": return f"Ei, lembrete: {a.get('texto') or 'deu o tempo'}."
    if a.get("texto"): return f"Deu a hora: {a['texto']}."
    if a.get("acordar"): return f"Ei, hora de acordar. São {fala_hora(a['h'], a['m'])}." if a["h"] not in (0, 1, 12, 13) else f"Ei, hora de acordar. É {fala_hora(a['h'], a['m'])}."
    return f"Deu a hora do alarme {das_hora(a['h'], a['m'])}."
def _do(a):
    art = a.get("art") or ""
    return f"d{art} {a['nome']}" if art else f"de {a['nome']}"

def passo(t=None):
    """Toca o que venceu e as repetições. Chamado pelo laço a cada 0,25 s (e direto pelos testes)."""
    t = agora() if t is None else t; tocar = []
    with _T:
        mudou = False
        for a in list(AVISOS):
            if a.get("pausa") is None and a["fim"] <= t:
                AVISOS.remove(a); mudou = True
                if a.get("dias"): AVISOS.append({**a, "fim": _proximo(a, t + 61)})  # alarme que repete: já marca o próximo
                if t - a["fim"] <= ATRASO_MAX: tocar.append((a, _texto_toque(a)))
        for r in list(TOCANDO):
            if r["prox"] <= t:
                r["faltam"] -= 1; tocar.append((r["aviso"], r["texto"]))
                if r["faltam"] <= 0: TOCANDO.remove(r)
                else: r["prox"] = t + r["intervalo"]
        for a, txt in tocar:
            if not any(r["aviso"]["id"] == a["id"] for r in TOCANDO):
                n, iv = REPETE[a["tipo"]]
                if n > 1: TOCANDO.append({"aviso": a, "prox": t + iv, "faltam": n - 1, "intervalo": iv, "texto": txt})
            ULTIMO_TOQUE.update(quando=t, aviso=a)
        if mudou: _salva()
    for a, txt in tocar:
        if SINCRONO[0]: _AVISAR[0](txt)  # testes
        else: threading.Thread(target=_AVISAR[0], args=(txt,), daemon=True, name="relogio-toque").start()
    return [txt for _, txt in tocar]

def _relogio_curto(seg):
    seg = max(0, int(seg + 0.999)); h, r = divmod(seg, 3600); m, x = divmod(r, 60)
    return f"{h}:{m:02d}:{x:02d}" if h else f"{m}:{x:02d}"
def contagem():
    """Pra ilha: o timer mais perto de acabar (ou o cronômetro rodando), já formatado. None se não tem nada correndo."""
    with _T:
        t = agora()
        if TOCANDO and TOCANDO[0]["aviso"]["tipo"] == "timer":
            a = TOCANDO[0]["aviso"]; return {"texto": "0:00", "rotulo": a.get("nome") or "acabou", "fim": True}
        ts = [a for a in AVISOS if a["tipo"] == "timer"]
        if ts:
            a = min(ts, key=lambda x: x["pausa"] if x.get("pausa") is not None else x["fim"] - t)
            resto = a["pausa"] if a.get("pausa") is not None else max(0.0, a["fim"] - t)
            rot = a.get("nome") or ("pausado" if a.get("pausa") is not None else "")
            if len(ts) > 1: rot = (rot + " " if rot else "") + f"+{len(ts) - 1}"
            return {"texto": _relogio_curto(resto), "rotulo": rot, "prog": resto / max(1, a["dur"]), "pausado": a.get("pausa") is not None, "pouco": resto <= 10}
        if CRONO["inicio"]:
            seg = int(_crono_total()); h, r = divmod(seg, 3600); m, x = divmod(r, 60)
            return {"texto": f"{h}:{m:02d}:{x:02d}" if h else f"{m}:{x:02d}", "rotulo": "cronômetro", "crono": True}
    return None

def silenciar():
    """Para as repetições do toque (falou com ele, "para", "desliga o alarme"). True se estava tocando."""
    with _T:
        tinha = bool(TOCANDO); TOCANDO.clear(); return tinha
def tocou_ha(seg): return ULTIMO_TOQUE["aviso"] is not None and agora() - ULTIMO_TOQUE["quando"] <= seg
def tem_nome(nome):
    n = nome.strip()
    with _T: return bool(n) and any(n in (a.get("nome") or "") or n in (a.get("texto") or "") for a in AVISOS)

def _novo(**k):
    _ID[0] += 1; a = {"id": _ID[0], "criado": agora(), **k}
    with _T: AVISOS.append(a); _salva()
    return a

def _proximo(a, base):
    """Próxima vez que o alarme toca depois de base (timestamp)."""
    agora_dt = _dt(base); h, m = a["h"], a["m"]; dia = a.get("dia"); rep = a.get("dias") or []
    if a.get("livre"):
        if rep or dia not in (None, 0):  # dia marcado: alarme "às 6" é de manhã; lembrete "amanhã às 3" é de tarde
            horas = [h if h >= 4 else h + 12] if a["tipo"] == "alarme" else [h + 12 if h <= 6 else h]
        else: horas = [h, h + 12]  # "às 3" é o próximo 3 que vier
    else: horas = [h]
    for off in range(0, 15):
        d = agora_dt.date() + datetime.timedelta(days=off)
        if rep and d.weekday() not in rep: continue
        if isinstance(dia, int) and dia > 0 and off != dia: continue
        if isinstance(dia, str) and d.weekday() != int(dia[1:]): continue
        for hh in sorted(horas):
            dt = datetime.datetime.combine(d, datetime.time(hh % 24, m))
            if dt > agora_dt: return dt.timestamp()
    return (agora_dt + datetime.timedelta(days=1)).timestamp()

def _ativos(tipo=None, nome="", h=None, m=None):
    r = [a for a in AVISOS if (not tipo or a["tipo"] == tipo or (tipo == "alarme" and a["tipo"] == "timer" and a.get("acordar")))]
    if nome: r = [a for a in r if nome in (a.get("nome") or "") or nome in (a.get("texto") or "")]
    if h is not None: r = [a for a in r if a.get("h") is not None and (a["h"] % 12 == h % 12) and (m is None or a["m"] == m)]
    return sorted(r, key=lambda a: a["fim"] if a.get("pausa") is None else agora() + a["pausa"])

NOME_TIPO = {"timer": ("timer", "timers"), "alarme": ("alarme", "alarmes"), "lembrete": ("lembrete", "lembretes")}
def _descreve(a, curto=False):
    t = agora()
    if a["tipo"] == "timer":
        nome = f"timer {_do(a)}" if a.get("nome") else f"timer de {fala_tempo(a['dur'])}"
        if a.get("pausa") is not None: return f"o {nome} está pausado, com {fala_tempo(a['pausa'], False)}"
        return f"{nome}: {_faltam(a['fim'] - t).lower()}" if curto else f"{_faltam(a['fim'] - t)}{' pro ' + nome if a.get('nome') else ''}"
    if a["tipo"] == "lembrete":
        o = f"lembrete de {a['texto']}" if a.get("texto") else "lembrete"
        return f"{o} {as_hora(a['h'], a['m'])}{_quando(a['fim'])}" if a.get("h") is not None else f"{o}, daqui a {fala_tempo(a['fim'] - t, False)}"
    rep = f", {_repete_fala(a['dias'])}" if a.get("dias") else ""
    return f"alarme {as_hora(a['h'], a['m'])}{_quando(a['fim'])}{rep}"

# ---------- comandos ----------
def comando(cmd, **k):
    return {"timer": timer, "alarme": alarme, "lembrete": lembrete, "falta": falta, "lista": lista, "cancelar": cancelar, "parar": parar,
            "pausar": pausar, "continuar": continuar, "mais": mais, "soneca": soneca, "silenciar": silenciar_fala, "crono": crono}[cmd](**k)

def timer(segundos, nome="", art="", acordar=False):
    if segundos < 1: return "Esse timer ficou sem tempo."
    if segundos > 24 * 3600: return "O timer vai até 24 horas. Pra mais que isso, marca um alarme."
    a = _novo(tipo="timer", fim=agora() + segundos, dur=segundos, nome=nome, art=art, acordar=acordar, curto=True)
    if acordar: return f"Beleza, te acordo daqui a {fala_tempo(segundos)}."
    return f"Timer {_do(a)}: {fala_tempo(segundos)}, valendo." if nome else f"Timer de {fala_tempo(segundos)}, valendo."

def alarme(h, m=0, livre=False, dia=None, dias=None, texto="", acordar=False):
    a = {"tipo": "alarme", "h": h, "m": m, "livre": livre, "dia": dia, "dias": dias or [], "texto": texto, "acordar": acordar}
    a["fim"] = _proximo(a, agora()); a["h"] = _dt(a["fim"]).hour; a["livre"] = False  # a hora que valeu (manhã ou tarde)
    _novo(**a); falta_ = a["fim"] - agora()
    rep = _repete_fala(a["dias"]) + " " if a["dias"] else ""
    quando = "" if a["dias"] else _quando(a["fim"])
    perto = f", daqui a {fala_tempo(falta_, False)}" if falta_ < 24 * 3600 else ""
    if texto: return f"Beleza, {rep}{as_hora(a['h'], m)}{quando} te aviso: {texto}{perto}."
    return f"Pronto, alarme {rep}{pras_hora(a['h'], m)}{quando}{perto}."

def lembrete(texto="", segundos=None, h=None, m=0, livre=False, dia=None, dias=None, con="de"):
    texto = (texto or "").strip()
    if segundos is not None:
        if segundos < 1: return "Esse lembrete ficou sem tempo."
        _novo(tipo="lembrete", fim=agora() + segundos, dur=segundos, texto=texto, con=con, curto=True)
        return f"Beleza, daqui a {fala_tempo(segundos)} te lembro {con} {texto}." if texto else f"Beleza, te aviso daqui a {fala_tempo(segundos)}."
    a = {"tipo": "lembrete", "h": h, "m": m, "livre": livre, "dia": dia, "dias": dias or [], "texto": texto, "con": con}
    a["fim"] = _proximo(a, agora()); a["h"] = _dt(a["fim"]).hour; a["livre"] = False; _novo(**a)
    rep = _repete_fala(a["dias"]) + " " if a["dias"] else ""
    quando = "" if a["dias"] else _quando(a["fim"])
    return f"Beleza, {rep}{as_hora(a['h'], m)}{quando} te lembro {con} {texto}." if texto else f"Beleza, {rep}{as_hora(a['h'], m)}{quando} te aviso."

def falta(tipo=None, nome=""):
    with _T: r = _ativos(tipo, nome)
    if not r:
        if nome: return f"Não achei timer nem lembrete de {nome}."
        return {"alarme": "Não tem nenhum alarme marcado.", "lembrete": "Não tem nenhum lembrete marcado."}.get(tipo, "Não tem nenhum timer rodando.")
    if len(r) == 1:
        a = r[0]
        if a["tipo"] == "timer": d = _descreve(a); return d[0].upper() + d[1:] + "."
        if a["tipo"] == "alarme": return f"O alarme toca {as_hora(a['h'], a['m'])}{_quando(a['fim'])}, daqui a {fala_tempo(a['fim'] - agora(), False)}."
        return f"O lembrete{' de ' + a['texto'] if a.get('texto') else ''} é daqui a {fala_tempo(a['fim'] - agora(), False)}."
    return lista(tipo, nome)

def lista(tipo=None, nome=""):
    with _T: r = _ativos(tipo, nome)
    if not r: return {"timer": "Não tem nenhum timer.", "alarme": "Não tem nenhum alarme marcado.", "lembrete": "Não tem nenhum lembrete."}.get(tipo, "Não tem nenhum timer, alarme ou lembrete.")
    cont = {}
    for a in r: cont[a["tipo"]] = cont.get(a["tipo"], 0) + 1
    def qt(k, n): return f"{'um' if n == 1 else n} {NOME_TIPO[k][n > 1]}"
    partes = [qt(k, n) for k, n in cont.items()]
    cab = "Tem " + (partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1])
    itens = [_descreve(a, curto=True) for a in r[:5]]
    return f"{cab}: " + "; ".join(itens) + ("; e mais alguns." if len(r) > 5 else ".")

def cancelar(tipo=None, nome="", todos=False, h=None, m=None):
    silenciar()
    with _T:
        r = _ativos(tipo, nome, h, m)
        if not r: return {"timer": "Não tem nenhum timer pra cancelar.", "alarme": "Não tem nenhum alarme marcado.", "lembrete": "Não tem nenhum lembrete marcado."}.get(tipo, "Não tinha nada marcado.")
        for a in r: AVISOS.remove(a)
        _salva()
    if len(r) == 1:
        a = r[0]
        if a["tipo"] == "alarme": return f"Alarme {das_hora(a['h'], a['m'])} cancelado."
        if a["tipo"] == "timer" and a.get("nome"): return f"Timer {_do(a)} cancelado."
        return {"timer": "Timer cancelado.", "lembrete": "Lembrete cancelado."}[a["tipo"]]
    tipos = {a["tipo"] for a in r}
    return f"Cancelei os {len(r)} {NOME_TIPO[r[0]['tipo']][1]}." if len(tipos) == 1 else f"Cancelei {len(r)} avisos."

def parar(tipo=None, nome="", todos=False, h=None, m=None):
    """"Para o alarme", "desliga o timer": se está tocando, só silencia (o alarme de todo dia continua marcado); se não, cancela."""
    ult = ULTIMO_TOQUE["aviso"]
    if tocou_ha(120) and ult and (not tipo or ult["tipo"] == tipo or (tipo == "alarme" and ult["tipo"] == "timer" and ult.get("acordar"))):
        silenciar(); return "Alarme desligado." if ult["tipo"] == "alarme" else "Beleza." if ult["tipo"] == "lembrete" else "Timer desligado."
    return cancelar(tipo, nome, todos, h, m)

def silenciar_fala():
    return "Alarme desligado." if silenciar() or tocou_ha(120) else "Nada tocando."

def cancelar_curtos():
    """"Cancela" solto: cancela timers e lembretes por prazo (alarme marcado pra amanhã fica)."""
    silenciar()
    with _T:
        r = [a for a in AVISOS if a.get("curto")]
        for a in r: AVISOS.remove(a)
        if r: _salva()
    return len(r)

def pausar(tipo="timer", nome=""):
    with _T:
        r = [a for a in _ativos("timer", nome) if a.get("pausa") is None]
        if not r: return "Não tem timer rodando."
        for a in r: a["pausa"] = max(0.0, a["fim"] - agora())
        _salva()
    return f"Timer pausado. {_faltam(r[0]['pausa'])}." if len(r) == 1 else f"Pausei os {len(r)} timers."
def continuar(tipo="timer", nome=""):
    with _T:
        r = [a for a in _ativos("timer", nome) if a.get("pausa") is not None]
        if not r: return "Não tem timer pausado."
        for a in r: a["fim"] = agora() + a["pausa"]; a["pausa"] = None
        _salva()
    return f"Timer continuando. {_faltam(r[0]['fim'] - agora())}." if len(r) == 1 else f"Os {len(r)} timers continuaram."

def mais(segundos, nome="", solto=False):
    """"Mais 5 minutos" solto: logo depois de tocar é soneca; senão aumenta o timer que está rodando (negativo diminui)."""
    if solto and segundos > 0 and tocou_ha(600): return soneca(segundos)
    with _T:
        r = [a for a in _ativos("timer", nome)]
        if not r: return "Não tem timer rodando pra mudar."
        a = max(r, key=lambda x: x["criado"])
        if a.get("pausa") is not None: a["pausa"] = max(1.0, a["pausa"] + segundos); resto = a["pausa"]
        else: a["fim"] = max(agora() + 1, a["fim"] + segundos); resto = a["fim"] - agora()
        a["dur"] = a["dur"] + segundos; _salva()
    return f"{'Mais' if segundos > 0 else 'Menos'} {fala_tempo(abs(segundos))}. {_faltam(resto)}."

def soneca(segundos=300):
    silenciar(); ult = ULTIMO_TOQUE["aviso"]
    if ult and ult["tipo"] == "lembrete":
        _novo(tipo="lembrete", fim=agora() + segundos, dur=segundos, texto=ult.get("texto", ""), con=ult.get("con", "de"), curto=True)
        return f"Beleza, te lembro de novo daqui a {fala_tempo(segundos)}."
    _novo(tipo="timer", fim=agora() + segundos, dur=segundos, nome="", art="", acordar=bool(ult and (ult["tipo"] == "alarme" or ult.get("acordar"))), curto=True)
    return f"Soneca de {fala_tempo(segundos)}."

def _crono_total():
    return CRONO["acumulado"] + (agora() - CRONO["inicio"] if CRONO["inicio"] else 0.0)
def crono(acao="ver"):
    with _T:
        tot, rodando = _crono_total(), CRONO["inicio"] is not None
        if acao == "iniciar":
            if rodando: return f"O cronômetro já está rodando: {fala_crono(tot)}."
            CRONO["inicio"] = agora(); _salva()
            return f"Pronto, o cronômetro continuou de {fala_crono(tot)}." if tot else "Pronto, o cronômetro está valendo."
        if acao == "reiniciar":
            CRONO.update(inicio=agora(), acumulado=0.0, voltas=[]); _salva()
            return "Pronto, o cronômetro voltou do zero e está valendo."
        if acao == "zerar":
            CRONO.update(inicio=None, acumulado=0.0, voltas=[]); _salva()
            return f"Pronto, o cronômetro voltou pro zero. Deu {fala_crono(tot)}." if tot else "Pronto, o cronômetro voltou pro zero."
        if not rodando and not tot: return "O cronômetro não está ligado. Fala: inicia o cronômetro."
        if acao in ("parar", "pausar"):
            if not rodando: return f"O cronômetro já está parado em {fala_crono(tot)}."
            CRONO.update(inicio=None, acumulado=tot); _salva()
            return f"{'Parei' if acao == 'parar' else 'Pausei'} em {fala_crono(tot)}."
        if acao == "continuar":
            if rodando: return f"O cronômetro já está rodando: {fala_crono(tot)}."
            CRONO["inicio"] = agora(); _salva(); return f"Continuando de {fala_crono(tot)}."
        if acao == "volta":
            if not rodando: return f"O cronômetro está parado em {fala_crono(tot)}."
            antes = CRONO["voltas"][-1] if CRONO["voltas"] else 0.0
            CRONO["voltas"].append(tot); _salva()
            return f"Volta {len(CRONO['voltas'])}, {fala_crono(tot - antes)}. Total {fala_crono(tot)}."
        return (fala_crono(tot)[0].upper() + fala_crono(tot)[1:] + ".") if rodando else f"Parado em {fala_crono(tot)}."

# ---------- regra: frase (já normalizada, sem acento) -> ("relogio", args) ----------
TIMER = r"(?:timers?|temporizador(?:es)?|contagem(?: regressiva)?)"
ALARME = r"(?:alarmes?|despertador(?:es)?)"
LEMB = r"(?:lembretes?)"
CRONO_RE = r"(?:cronometro|cronometros|cronometragem)"
OK_TOCANDO = r"(?:ok|okay|beleza|blz|valeu|ta bom|ta|certo|entendi|ja vi|vi|obrigad[oa]|brigad[oa]|ja vou|to indo|ja (?:to )?(?:acordad[oa]|de pe)|acordei|ja acordei|levantei|ja levantei|to acordad[oa]|estou acordad[oa]|desliga|desligar|para|pare|parar|chega|cala a boca|silencio|ja deu|ok jarvis|beleza jarvis|valeu jarvis)"
_NAO_FALTA = r"\b(?:musica|video|filme|episodio|serie|download|baix\w*|jogo|partida|round|bateria|carreg\w*|atualiz\w*|instal\w*|natal|ano novo|aniversario|ferias|fim de semana|copa|show|viagem|pagamento|salario)\b"

def _tipo(t):
    for k, r in (("timer", TIMER), ("alarme", ALARME), ("lembrete", LEMB)):
        if re.search(rf"\b{r}\b", t): return k
    return None

def _nome(resto):
    """"pro miojo" -> ("miojo", "o"); "da pizza" -> ("pizza", "a"); "chamado bolo" -> ("bolo", "")."""
    resto = re.sub(r"^(?:(?:um|uma|o|a|novo|nova|ai|agora|ja|so|e)\s+)+", "", resto.strip()).strip()
    m = re.match(r"^(?:(pro|do|no|ao|pra o|para o)|(pra a|para a|da|na)|(?:pra|para|de|chamado|chamada|com o nome(?: de)?|com nome(?: de)?|nome))\s+(.+)$", resto)
    if not m: return "", ""
    nome = re.sub(r"\s+(?:ai|agora|ja|por favor|pra mim)$", "", m.group(3)).strip()
    if not nome or re.fullmatch(r"(?:mim|nos|a gente|agora|ja|ai|ele|ela|isso|tocar|acabar|terminar|comecar|valer)", nome): return "", ""
    return nome, ("o" if m.group(1) else "a" if m.group(2) else "")

def _sem(t, trechos):
    for x in trechos:
        if x: t = t.replace(x, " ", 1)
    return re.sub(r"\s+", " ", t).strip()

def _apos_tirar_tempo(t, d):
    """Tira a duração e a preposição que vem antes dela ("em", "daqui a", "pra daqui", "dentro de")."""
    tk = _prepara(t).split(); i0, i1 = d[1], d[2]
    while i0 > 0 and tk[i0 - 1] in ("em", "daqui", "a", "de", "pra", "para", "dentro", "por", "uns", "umas", "durante", "apos", "depois"): i0 -= 1
    return " ".join(tk[:i0] + tk[i1:])

_LEMBRA = r"\b(?:(?:me |nos |a gente )?(?:lembr\w*|avis\w*|cham\w*|alert\w*)(?: (?:me|eu|a gente|nos))?|(?:um |o )?lembrete)\b"
# quem recomeça a frase ("me lembra de... faz um lembrete aí pra mim, eu quero pegar o casaco") só quer o recado: "pegar o casaco"
_PEDIDO = (r"(?:(?:voce |vc )?(?:pode |consegue |da pra )?(?:me )?(?:faz|faca|cria|crie|bota|bote|poe|ponha|coloca|coloque|marca|marque|deixa|deixe|adiciona|anota|da|programa|agenda|quero|queria|preciso de)(?: ai| pra mim| pra eu)* (?:um |uma |o |outro |esse |mais um )?(?:lembrete|aviso)"
           r"|(?:pra |e pra )?(?:voce |vc )?(?:pode |consegue )?(?:me lembr\w*|me avis\w*|lembra eu|lembrar eu))")
_SOBRA = r"(?:(?:ai|la|aqui|entao|tipo|assim|mano|cara|vei|por favor|pfv|pra mim|para mim|pra gente|pra eu|jarvis|olha|ta|ok|beleza|ah|hm|eh|e|que|de|pra|para|sobre|dizendo|falando|com|do tipo|isso)\b ?)"
_QUERO = r"(?:(?:que )?(?:eu )?(?:quero|queria|preciso|precisava|tenho que|tenho de|tinha que|vou ter que|vou|tem que|gostaria de)(?: de| ir)? (?=\w+(?:ar|er|ir|or)\b))"
def _recado(txt, con="de"):
    """(recado, "de" ou "que") sem o pedido repetido no meio. Conta palavras: o texto com acento volta igual."""
    import unicodedata
    n = "".join(c for c in unicodedata.normalize("NFD", txt.lower()) if not unicodedata.combining(c)); n = re.sub(r"[^\w\s]", " ", n); pal = txt.split()
    if len(n.split()) != len(pal): return txt, con
    n = r = " ".join(n.split()); mexeu = False
    c = re.match(r"(?:(?:me (?:faz|da|cria|bota|marca|poe)|(?:me )?lembr\w*(?= (?:de|que|pra)\b)|mim|ai|aqui|pra mim|pra eu|pra gente)\b ?)+", r)  # resto do "faz um lembrete AÍ PRA MIM"
    if c and r[c.end():].strip(): r, mexeu = r[c.end():].strip(), True
    ms = list(re.finditer(rf"\b{_PEDIDO}\b", r))
    if ms:
        depois, antes = r[ms[-1].end():].strip(), r[:ms[0].start()].strip(); d2 = re.sub(rf"^{_SOBRA}+", "", depois).strip()
        if d2: r, mexeu = depois, True
        elif antes: return " ".join(pal[:len(antes.split())]), con  # "pegar o casaco, me lembra"
    if mexeu: r = re.sub(rf"^{_SOBRA}+", "", r).strip()
    if mexeu or con != "que": r = re.sub(rf"^{_QUERO}", "", r).strip()
    if not r or r == n or not n.endswith(r): return txt, con
    return " ".join(pal[-len(r.split()):]), "de" if re.match(r"\w+(?:ar|er|ir|or)\b", r) else con

def _texto_lembrete(resto):
    """O que sobrou depois de tirar tempo, dia e o "me lembra": "de tirar a pizza" -> ("tirar a pizza", "de")."""
    resto = re.sub(r"^(?:(?:cria|crie|coloca|bota|poe|faz|faca|marca|programa|agenda|seta|define|adiciona|adicione|registra|anota|quero|preciso de|um|uma|novo|nova)\s+)+", "", resto)
    resto = re.sub(_LEMBRA, " ", resto, count=1); resto = re.sub(r"\s+", " ", resto).strip()
    m = re.match(r"^(?:(?:de|pra|para|daqui|a|as|em)\s+)*(?:(que|de|pra|para|do|da)\b)?\s*(.*)$", resto)
    con = {"que": "que", None: "de"}.get(m.group(1), "de"); txt = m.group(2).strip()
    txt = re.sub(r"^(?:(?:de|pra|para|que|daqui|a)\s+)+", "", txt).strip()
    if re.fullmatch(r"(?:me|mim|eu|ai|isso|agora|ja|nada)?", txt): return "", "de"
    return _recado(txt, con)

def silencio(t):
    """Enquanto o alarme toca (ou logo depois), "ok", "valeu", "já acordei" desligam o toque em vez de virar cumprimento."""
    if (TOCANDO or tocou_ha(120)) and re.fullmatch(rf"(?:{OK_TOCANDO}\s*)+", " ".join(t.split())): return ("relogio", {"cmd": "silenciar"})
    return None

def regra(t):
    """Frase normalizada (sem acento, minúscula, sem "por favor") -> ("relogio", {...}) ou None."""
    t = " ".join(_prepara(t).split())
    if not t: return None
    if re.search(r"\b(?:d|n|pr|pel)?o ar\b|\bar\s*-?\s*condicionado\b", t) and not re.search(r"lembr|avis|alarme|despert|acord", t): return None  # timer do ar é do ar
    tipo = _tipo(t)
    c = _regra_crono(t)
    if c: return c
    d = duracao(t)
    hr = horario(t)
    # soneca
    if re.search(r"\bsoneca\b|\badi\w* (?:o |esse |a )?(?:alarme|despertador)\b|\bme deix\w* dormir mais\b|\bmais (?:cinco|5|dez|10|uns|um) minutinhos?\b", t):
        return ("relogio", {"cmd": "soneca", "segundos": d[0] if d else 300})
    # mais / menos tempo
    if d and tipo in (None, "timer") and not hr:
        menos = re.search(r"\b(?:tir\w*|diminu\w*|reduz\w*|menos|subtra\w*|desconta\w*)\b", t)
        so_mais = re.fullmatch(r"(?:(?:me )?(?:da|de|bota|coloca|poe|adiciona|acrescenta|deixa|mais)\s+)*(?:so\s+)?mais", _sem(_apos_tirar_tempo(t, d), []))
        if (tipo == "timer" and (menos or re.search(r"\b(?:adicion\w*|acrescent\w*|som\w*|aument\w*|mais|estend\w*|prolong\w*)\b", t))) or so_mais:
            if not re.search(r"\b(?:cria|crie|novo|nova|outro|outra|inicia|comeca)\b", t) or so_mais:
                return ("relogio", {"cmd": "mais", "segundos": -d[0] if menos else d[0], "solto": bool(so_mais)})
    # quanto falta
    if re.search(r"\bquanto (?:tempo )?(?:ainda )?(?:falta|faltam|resta|restam|sobra|sobrou)\b|\bfalta(?:m)? quanto\b|\bquanto tempo (?:ainda )?(?:tem|tenho)\b|\btempo restante\b|"
                 r"\bquando (?:toca|acaba|termina|vai tocar|vai acabar)\b|\b(?:que horas?|a que horas?) (?:toca|vai tocar|e|eh|esta marcado|ta marcado) o (?:meu )?(?:alarme|despertador)\b|\bcomo (?:ta|esta) (?:o |meu |a )(?:timer|alarme|lembrete|contagem)", t):
        if re.search(_NAO_FALTA, t) and not tipo: return None
        m = re.search(rf"\b(?:pro|pra|para o|para a|para|do|da|no|na)\s+(?:(?:o|a|meu|minha)\s+)?(?:{TIMER}|{ALARME}|{LEMB})?\s*(?:(?:do|da|de)\s+)?(.+)$", t)
        nome = m.group(1).strip() if m else ""
        nome = re.sub(rf"^(?:(?:acabar|tocar|terminar|o|a|meu|minha|{TIMER}|{ALARME}|{LEMB})(?:\s+|$))+", "", nome).strip()
        if re.fullmatch(rf"(?:{TIMER}|{ALARME}|{LEMB}|acabar|tocar|terminar)?", nome): nome = ""
        if nome and not tipo and not tem_nome(nome): return None  # "quanto falta pro natal": não é timer (a IA responde)
        return ("relogio", {"cmd": "falta", "tipo": tipo, "nome": nome})
    # lista
    if tipo and not d and not hr and re.search(rf"\b(?:quais|que|quantos|quantas)\b.*\b(?:{TIMER}|{ALARME}|{LEMB})\b|\b(?:tem|tenho|existe|ha|algum|alguns)\b.*\b(?:{TIMER}|{ALARME}|{LEMB})\b|"
                                              rf"\b(?:list\w*|mostr\w*|fala|diz|diga|ve|ver|le|leia|confer\w*|checa|consult\w*)\b.*\b(?:{TIMER}|{ALARME}|{LEMB})\b|^(?:(?:os |meus |minhas )?(?:timers|alarmes|lembretes))$", t) \
       and not re.search(r"\b(?:cria|crie|coloca|bota|poe|marca|programa|cancel\w*|tira|apaga|paus\w*|continu\w*)\b", t):
        return ("relogio", {"cmd": "lista", "tipo": tipo})
    # cancelar / parar / pausar / continuar
    if tipo and not d:
        if re.search(r"\b(?:paus\w*|congel\w*)\b", t) and tipo == "timer": return ("relogio", {"cmd": "pausar"})
        if re.search(r"\b(?:continu\w*|retom\w*|despaus\w*|descongel\w*)\b|\bvolt\w* (?:o|a) (?:rodar|contar)\b", t) and tipo == "timer": return ("relogio", {"cmd": "continuar"})
        v = re.search(r"\b(cancel\w*|tir\w*|remov\w*|apag\w*|exclu\w*|delet\w*|desativ\w*|desmarc\w*|esquec\w*|deslig\w*|para|pare|parar|cala|silenci\w*|chega|encerr\w*|zer\w*)\b", t)
        if v and not re.search(r"\b(?:cria|crie|coloca|bota|poe|marca)\b", t):
            parar_ = re.match(r"deslig|para|pare|cala|silenci|chega", v.group(1))
            nome = ""
            m = re.search(rf"\b(?:{TIMER}|{ALARME}|{LEMB})\s+(?:(pro|do|no|ao|pra o|para o)|(pra a|para a|da|na)|(?:de|pra|para|chamado))\s+(.+)$", t)
            if m and not hr: nome = m.group(3).strip()
            return ("relogio", {"cmd": "parar" if parar_ else "cancelar", "tipo": tipo, "nome": nome, "todos": bool(re.search(r"\btod[oa]s\b", t)),
                                "h": (hr[0] if hr else None), "m": (hr[1] if hr and hr[1] else None)})
    # criar
    acordar = bool(re.search(r"\bme (?:acord\w*|despert\w*)\b|\b(?:acord\w*|despert\w*) (?:eu|a gente|nos)\b|\bdespertador\b|\bpra (?:eu |me )?acordar\b", t))
    lembrar = bool(re.search(r"\blembr\w*\b|\blembrete\b", t))
    avisar = bool(re.search(r"\bme (?:avis\w*|cham\w*|alert\w*)\b|\bavis\w* (?:eu|a gente|nos)\b", t))
    timer_palavra = bool(re.search(rf"\b{TIMER}\b|\b{CRONO_RE}\b", t))
    timer_w = timer_palavra or bool(re.match(r"(?:conta|contar|marca|marcar|cronometra|cronometrar|faz uma contagem|faca uma contagem)\b", t))  # "marca 5 minutos" (só com duração)
    alarme_w = bool(re.search(rf"\b{ALARME}\b", t))
    forte = bool(hr) and bool(re.match(r"(?:as|pras|pra as|para as|ate as|a partir das|das|pelas|la pelas)\b", hr[3]) or re.search(r"meio dia|meia noite", hr[3]) or _PRAS.fullmatch(hr[3]))
    usa_hora = hr and (alarme_w or acordar or lembrar or avisar or timer_palavra) and (forte or not d or not re.search(r"\b(?:em|daqui|dentro de|de|por)\s+\S+\s+(?:min|minutos?|segundos?|horas?|h)\b", t))
    if usa_hora and not (timer_w and not forte and d):
        h, mi, p, trecho = hr
        if p is None:  # "amanhã à noite às 9", "hoje de tarde às 3"
            pm = re.search(r"\b(?:a|de|da) (noite|tarde|madrugada)\b|\b(?:de|da) (manha)\b", t)
            if pm: p = pm.group(1) or pm.group(2)
        dia, rep, tr_dias = dias(t)
        hh, livre = hora_final(h, p, acordar)
        resto = _sem(t, [trecho] + tr_dias)
        resto = re.sub(rf"\b(?:{PERIODO}|a noite|a tarde|de manha|cedo|em ponto|horas?|h)\b", " ", resto)
        args = {"h": hh, "m": mi, "livre": livre, "dia": dia, "dias": rep}
        if lembrar or (avisar and not alarme_w):
            txt, con = _texto_lembrete(resto)
            if txt or lembrar: return ("relogio", {"cmd": "lembrete", "texto": txt, "con": con, **args})
        txt = ""
        if alarme_w:
            m = re.search(rf"\b{ALARME}\b.*?\b(?:pra|para|de)\s+(?!(?:mim|a gente|nos|acordar|me acordar|eu acordar)\b)(.+)$", resto)
            if m: txt = re.sub(r"^(?:(?:o|a|de|pra|para)\s+)+", "", m.group(1)).strip()
            if re.fullmatch(r"(?:\d+|amanha|hoje|cedo|tarde|noite|manha|ai|agora|ja)?", txt): txt = ""
        return ("relogio", {"cmd": "alarme", "texto": txt, "acordar": acordar, **args})
    if d and (timer_w or alarme_w or lembrar or avisar or acordar):
        resto = _apos_tirar_tempo(t, d)
        if lembrar or avisar:
            txt, con = _texto_lembrete(resto)
            if txt: return ("relogio", {"cmd": "lembrete", "segundos": d[0], "texto": txt, "con": con})
        if acordar: return ("relogio", {"cmd": "timer", "segundos": d[0], "acordar": True})
        resto = re.sub(rf"^(?:(?:voce|vc|pode|quero que|coloca|coloque|colocar|bota|bote|botar|poe|ponha|por|cria|crie|criar|faz|faca|inicia|inicie|comeca|liga|ligue|ativa|marca|marque|conta|conte|programa|seta|define|dispara|aciona|cronometra|quero|preciso de|me da|um|uma|o|a|novo|nova|outro|outra|ai)\s+)*(?:{TIMER}|{ALARME}|{CRONO_RE})?(?:\s+(?:de|com))?\s*", "", resto)
        resto = re.sub(rf"\b(?:{TIMER}|{ALARME}|{CRONO_RE})\b", " ", resto); resto = re.sub(r"\s+", " ", resto).strip()
        nome, art = _nome(resto)
        return ("relogio", {"cmd": "timer", "segundos": d[0], "nome": nome, "art": art})
    return None

def _regra_crono(t):
    tem = re.search(rf"\b{CRONO_RE}\b", t)
    verbo = re.search(r"\bcronometr(?:a|e|ar|ando|ando)\b", t)
    conta = re.search(r"\b(?:comec\w*|inici\w*|volt\w*) a (?:contar|marcar|cronometrar)(?: o tempo)?\b|\b(?:conta|marca|contar|marcar|cronometra) o tempo\b|\bpara de contar\b|\bpara de cronometrar\b", t)
    pergunta = re.search(r"^(?:e )?quanto tempo (?:ja )?(?:passou|deu|faz|foi|marcou|ta|esta)\b(?! (?:que|desde|pra|para))", t)
    lap = re.search(r"\b(?:marca|nova|registra|anota|salva|outra|mais uma) (?:uma |a )?volta\b|^parcial$", t) and (CRONO["inicio"] or tem)
    if not (tem or verbo or conta or pergunta or lap): return None
    if duracao(t) and not re.search(r"\bvolta\b", t): return None  # "cronometra 5 minutos", "cronômetro de 10 minutos": é timer
    if re.search(r"\b(?:volta|voltas|parcial|lap)\b", t) and re.search(r"\b(?:mar(?:ca|car|que)|nova|registr(?:a|ar|e)|anot(?:a|ar|e)|salv(?:a|ar|e)|outra|mais uma)\b|^(?:volta|parcial)$", t): a = "volta"
    elif re.search(r"\b(?:reinici\w*|recomec\w*|do zero)\b|\bcomec\w* de novo\b|\bzer\w* e (?:comec|inici|lig)", t): a = "reiniciar"
    elif re.search(r"\b(?:zer\w*|reset\w*|limp\w*)\b", t): a = "zerar"
    elif re.search(r"\b(?:paus\w*|segur\w*|congel\w*)\b", t): a = "pausar"
    elif re.search(r"\b(?:continu\w*|retom\w*|despaus\w*|solt\w*)\b|\bvolt\w* a (?:contar|rodar|cronometrar|marcar)\b", t): a = "continuar"
    elif re.search(r"\b(?:para|pare|parar|paro|termin\w*|finaliz\w*|encerr\w*|deslig\w*|desativ\w*|stop|chega|acab\w*|fech\w*)\b", t): a = "parar"
    elif pergunta or re.search(r"\b(?:quanto|qual|como|fala|diz|diga|mostra|ve|ver|le|marcou|deu|passou|tempo (?:do|no))\b|\b(?:ta|esta) em quanto\b", t): a = "ver"
    elif re.search(r"\b(?:inici\w*|comec\w*|liga|ligue|ligar|ativ\w*|dispar\w*|start|abr\w*|bot\w*|coloc\w*|poe|ponha|aciona|cronometr\w*|conta|marca|roda|rode|rodar|valendo|vai|ja)\b", t) \
         or re.fullmatch(rf"(?:o |um )?{CRONO_RE}", t): a = "iniciar"
    else: return None
    return ("relogio", {"cmd": "crono", "acao": a})
