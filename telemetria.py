"""Telemetria (só com autorização): manda pro site do Jarvis os ERROS do programa e os PEDIDOS QUE ELE NÃO ENTENDEU,
pra corrigir o que acontece com todo mundo. Nunca manda áudio, nunca manda o que ele entendeu e fez, e só liga se a pessoa
disser "Sim" na pergunta (config "telemetria": true). Antes de sair do PC, tira o nome de usuário dos caminhos, e-mails,
links e números longos. Vai em segundo plano, junto, no máximo 30 por dia."""
import hashlib, json, os, pathlib, platform, re, sys, threading, time, traceback, uuid

URL = os.environ.get("JARVIS_TELEMETRIA_URL") or "https://ei-jarvis.vercel.app/api/telemetria"
LIMITE_DIA = 30
_E = {"ligada": False, "arq": None, "versao": "?", "fila": [], "vistos": set(), "thread": None, "frases": False}
_T = threading.Lock()

def _home():
    try: return str(pathlib.Path.home())
    except Exception: return ""

def limpa(txt, n=3000):
    """Tira o que identifica a pessoa: pasta do usuário (e o nome dele), e-mail, link, número longo."""
    t = str(txt or "")
    h = _home(); usuario = os.environ.get("USERNAME") or (pathlib.Path(h).name if h else "")
    if h: t = t.replace(h, "~").replace(h.replace("\\", "/"), "~")
    if usuario and len(usuario) >= 3: t = re.sub(re.escape(usuario), "<usuario>", t, flags=re.I)
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", t)
    t = re.sub(r"https?://\S+|www\.\S+", "<link>", t)
    t = re.sub(r"\d{5,}", "<numero>", t)
    return t[:n]

def assinatura(*partes):
    return hashlib.sha1("|".join(str(p) for p in partes).encode("utf-8", "ignore")).hexdigest()[:10]

def _assinatura_erro(e, tb):
    """O mesmo erro em PCs diferentes dá a mesma assinatura: tipo do erro + último lugar no código do Jarvis."""
    nosso = [f for f in traceback.extract_tb(tb) if "jarvis" in f.filename.lower() or "/app/" in f.filename.replace("\\", "/").lower()] or traceback.extract_tb(tb)
    f = nosso[-1] if nosso else None
    return assinatura(type(e).__name__, pathlib.Path(f.filename).name if f else "", f.name if f else "")

def iniciar(ligada, arq, versao):
    """ligada: a pessoa disse Sim. arq: dados/telemetria.json (id anônimo da instalação e a conta do dia)."""
    _E.update(ligada=bool(ligada), arq=pathlib.Path(arq) if arq else None, versao=versao)
    if _E["ligada"] and not _E["thread"]:
        _E["thread"] = threading.Thread(target=_laco, daemon=True, name="telemetria"); _E["thread"].start()
        sys.excepthook = _gancho(sys.excepthook)
        threading.excepthook = _gancho_thread(threading.excepthook)

def ligar(sim): iniciar(sim, _E["arq"], _E["versao"])

def _estado():
    try: return json.loads(_E["arq"].read_text("utf-8")) if _E["arq"] and _E["arq"].exists() else {}
    except (OSError, ValueError): return {}

def _salva(d):
    if not _E["arq"]: return
    try: _E["arq"].parent.mkdir(parents=True, exist_ok=True); _E["arq"].write_text(json.dumps(d), "utf-8")
    except OSError: pass

def _id():
    d = _estado()
    if not d.get("id"): d["id"] = uuid.uuid4().hex; _salva(d)  # anônimo: só pra contar quantas instalações têm o mesmo erro
    return d["id"]

def _poe(ev):
    if not _E["ligada"]: return False
    with _T:
        if ev["sig"] in _E["vistos"] or len(_E["fila"]) >= 50: return False  # o mesmo erro só uma vez por sessão
        _E["vistos"].add(ev["sig"]); _E["fila"].append(ev)
    return True

def erro(e, onde=""):
    """Um erro do programa (com o traceback limpo)."""
    try:
        tb = e.__traceback__
        detalhe = limpa("".join(traceback.format_exception(type(e), e, tb)[-12:]))
        return _poe({"tipo": "erro", "sig": _assinatura_erro(e, tb), "onde": limpa(onde, 80), "detalhe": detalhe, "quando": int(time.time())})
    except Exception: return False

def nao_entendi(frase):
    """Um pedido que nenhuma regra entendeu (o texto, limpo e curto)."""
    t = limpa(re.sub(r"\s+", " ", str(frase or "")).strip().lower(), 160)
    if len(t) < 3: return False
    return _poe({"tipo": "nao_entendi", "sig": assinatura("ne", re.sub(r"<numero>|\d+", "#", t)), "texto": t, "quando": int(time.time())})

def sinal(nome, detalhe="", area="sinal", causa="", frase="", numeros=None):
    """Um problema que o próprio Jarvis percebeu (cartão preso, resposta lenta, RAM alta, ação que falhou). Vai o tipo, a causa e os números.
    A frase (de um pedido que ele entendeu errado) só vai se a pessoa também deixou isso (config "telemetria_frases"); senão nem a causa, que repete a frase."""
    if frase and not _E["frases"]: frase = causa = ""
    d = limpa(detalhe, 160); return _poe({"tipo": "sinal", "sig": assinatura("sinal", nome, re.sub(r"\d+", "#", d), frase.strip().lower() if area == "entendeu errado" else ""), "nome": limpa(nome, 60), "detalhe": d, "area": limpa(area, 24), "causa": limpa(causa, 400), "frase": limpa(re.sub(r"\s+", " ", frase).strip().lower(), 160), "numeros": {limpa(k, 40): limpa(v, 120) for k, v in list((numeros or {}).items())[:14]}, "quando": int(time.time())})

def relato(texto, classe="problema", origem="voz", contexto="", post=None):
    """O que a pessoa contou e mandou enviar. Vai na hora e não depende do "Ajudar a melhorar": quem confirmou foi ela. True = chegou."""
    t = limpa(re.sub(r"\s+", " ", str(texto or "")).strip(), 1500)
    if len(t) < 4: return False
    ev = {"tipo": "relato", "sig": assinatura("relato", _id(), t), "texto": t, "classe": classe, "origem": origem, "contexto": limpa(contexto, 300), "quando": int(time.time())}
    try:
        if post: return bool(post(pacote([ev])))
        import requests; return requests.post(URL, json=pacote([ev]), timeout=8).status_code < 300
    except Exception: return False

# ---------- tentativas de chamar ("Ei Jarvis", "Jarvis" no meio da frase, quase-acerto) ----------
# Só números: a nota do chamado, a nota da voz e se atendeu. Junta tudo e manda um resumo a cada 6 horas ou 60 tentativas.
_CH = {"inicio": time.time(), "n": 0, "por": {}}
def _hist(v): return min(9, max(0, int(float(v) * 10)))
def chamado(via, nota, voz=None, aceito=False, quase=False, disse=False):
    """via: "ei", "pt", "frase" ou "quase". aceito: ele atendeu. quase: chegou perto e não atendeu. disse: transcreveu e era "Jarvis" mesmo.
    Disparo não é tentativa: conversa e vídeo perto do microfone também entram na conta."""
    if not _E["ligada"]: return
    with _T:
        d = _CH["por"].setdefault(via, {"tentativas": 0, "atendeu": 0, "voz_recusou": 0, "quase": 0, "notas": [0] * 10, "voz": [0] * 10})
        d["tentativas"] += 1; d["notas"][_hist(nota)] += 1
        if voz is not None: d["voz"][_hist(voz)] += 1
        if disse: d["disse_jarvis"] = d.get("disse_jarvis", 0) + 1
        if aceito: d["atendeu"] += 1; _CH["atendeu_em"] = time.time()
        elif quase: d["quase"] += 1
        else: d["voz_recusou"] += 1
        _CH["n"] += 1
        if _CH["n"] >= 60: _fecha_chamados()

def _fecha_chamados():
    """(com a trava) Põe o resumo na fila e começa outro."""
    if not _CH["n"]: return
    horas = round((time.time() - _CH["inicio"]) / 3600, 1)
    e = _estado(); agora = time.time(); e.setdefault("chamados_desde", _CH["inicio"]); e["atendeu_em"] = _CH.get("atendeu_em") or e.get("atendeu_em"); _salva(e)
    sem = round((agora - e["atendeu_em"]) / 3600, 1) if e["atendeu_em"] else None  # None: nunca atendeu desde que começou a contar
    _E["fila"].append({"tipo": "chamados", "sig": assinatura("chamados", _E["versao"]), "dados": {"horas": horas, "por": _CH["por"], "atendeu_ha_h": sem, "contando_ha_h": round((agora - e["chamados_desde"]) / 3600, 1)}, "quando": int(agora)})
    _CH.update(inicio=agora, n=0, por={}, atendeu_em=None)

def _gancho(antigo):
    def h(tipo, valor, tb):
        try: erro(valor.with_traceback(tb), "não tratado")
        except Exception: pass
        antigo(tipo, valor, tb)
    return h

def _gancho_thread(antigo):
    def h(args):
        try: erro(args.exc_value.with_traceback(args.exc_traceback), f"thread {getattr(args.thread, 'name', '')}")
        except Exception: pass
        antigo(args)
    return h

def pacote(eventos):
    return {"id": _id(), "versao": _E["versao"], "windows": limpa(platform.platform(), 60), "eventos": eventos}

def enviar_agora(post=None):
    """Manda o que estiver na fila (respeitando o limite do dia). Devolve quantos foram."""
    with _T: fila, _E["fila"] = _E["fila"], []
    if not fila: return 0
    d = _estado(); hoje = time.strftime("%Y-%m-%d")
    if d.get("dia") != hoje: d.update(dia=hoje, enviados=0)
    cabe = max(0, LIMITE_DIA - d.get("enviados", 0)); fila = fila[:cabe]
    if not fila: return 0
    try:
        if post is None:
            import requests; r = requests.post(URL, json=pacote(fila), timeout=6); ok = r.status_code < 300
        else: ok = post(pacote(fila))
    except Exception: ok = False
    if ok: d["enviados"] = d.get("enviados", 0) + len(fila); _salva(d); return len(fila)
    with _T: _E["fila"][:0] = fila[:50]  # sem internet: tenta depois
    return 0

def _laco():
    while True:
        time.sleep(60)
        if _E["ligada"]:
            with _T:
                if _CH["n"] and time.time() - _CH["inicio"] > 6 * 3600: _fecha_chamados()
            try: enviar_agora()
            except Exception: pass
