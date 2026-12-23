"""Controla o Discord do PC pelo canal local oficial dele (RPC por pipe): entrar e sair de call, mudo, surdo, volume de cada pessoa.
Sem abrir janela, sem teclado e sem mexer na conta por fora: funciona com jogo aberto. Precisa do ID de um app criado pela própria
pessoa no site de desenvolvedores do Discord (grátis); a autorização aparece dentro do Discord, uma vez só. Não usa chave secreta."""
import base64, ctypes, hashlib, json, re, secrets, struct, threading, time, unicodedata, uuid
from ctypes import wintypes as W
import caminhos

ARQ = caminhos.DADOS / "discord_token.json"
PIPE = r"\\.\pipe\discord-ipc-"
TOKEN = "https://discord.com/api/oauth2/token"
ESCOPOS = ["identify", "rpc", "rpc.voice.read", "rpc.voice.write"]
VOZ, PALCO = 2, 13  # tipos de canal em que dá pra entrar

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = W.HANDLE; k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
k32.PeekNamedPipe.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.c_void_p, ctypes.POINTER(W.DWORD), ctypes.c_void_p]
k32.ReadFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.c_void_p]
k32.WriteFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [W.HANDLE]
INVALIDO = W.HANDLE(-1).value


class Erro(Exception):
    """O Discord recusou ou não respondeu. codigo: o número que ele mandou (0 = nem chegou nele)."""
    def __init__(s, texto, codigo=0): super().__init__(texto); s.codigo = codigo


class Canal:
    """O pipe do Discord. Só lê depois de ver que tem dado (Peek): nunca fica preso esperando uma resposta que não vem."""
    def __init__(s, prefixo=None):
        s.h = None
        for i in range(10):
            h = k32.CreateFileW((prefixo or PIPE) + str(i), 0xC0000000, 0, None, 3, 0, None)  # leitura e escrita, só se já existe
            if h and h != INVALIDO: s.h = h; return
        raise Erro("O Discord não está aberto.")

    def manda(s, op, dado):
        b = json.dumps(dado).encode("utf-8"); b = struct.pack("<II", op, len(b)) + b; n = W.DWORD()
        if not s.h or not k32.WriteFile(s.h, b, len(b), ctypes.byref(n), None) or n.value != len(b): raise Erro("O Discord fechou a ligação.")

    def _le(s, quanto, fim):
        out = b""
        while len(out) < quanto:
            tem = W.DWORD()
            if not s.h or not k32.PeekNamedPipe(s.h, None, 0, None, ctypes.byref(tem), None): raise Erro("O Discord fechou a ligação.")
            if not tem.value:
                if time.time() > fim: raise Erro("O Discord não respondeu a tempo.")
                time.sleep(0.008); continue
            n = min(tem.value, quanto - len(out)); buf = ctypes.create_string_buffer(n); lido = W.DWORD()
            if not k32.ReadFile(s.h, buf, n, ctypes.byref(lido), None): raise Erro("O Discord fechou a ligação.")
            out += buf.raw[:lido.value]
        return out

    def recebe(s, limite):
        """(código, dado) do próximo quadro."""
        fim = time.time() + limite; op, n = struct.unpack("<II", s._le(8, fim))
        return op, json.loads(s._le(n, max(fim, time.time() + 2)).decode("utf-8") or "{}")

    def fecha(s):
        h, s.h = s.h, None
        if h: k32.CloseHandle(h)


class Discord:
    def __init__(s): s.canal = None; s.cid = ""; s.eu = None; s.trava = threading.RLock(); s._lista = (0.0, [])

    # ---------- ligação ----------
    def _pede(s, cmd, args=None, limite=8.0, **extra):
        nonce = str(uuid.uuid4()); s.canal.manda(1, {"cmd": cmd, "args": args or {}, "nonce": nonce, **extra}); fim = time.time() + limite
        while True:
            op, d = s.canal.recebe(max(0.05, fim - time.time()))
            if op == 3: s.canal.manda(4, d); continue  # ping -> pong
            if op == 2: raise Erro(str(d.get("message") or "O Discord fechou a ligação."), int(d.get("code") or 0))
            if d.get("nonce") != nonce: continue  # aviso ou resposta velha
            if d.get("evt") == "ERROR": e = d.get("data") or {}; raise Erro(str(e.get("message") or "erro"), int(e.get("code") or 0))
            return d.get("data")

    def _abre(s, cid):
        s.fecha(); s.canal = Canal(); s.canal.manda(0, {"v": 1, "client_id": str(cid)})
        op, d = s.canal.recebe(6)
        if op == 2: cod = int(d.get("code") or 0); s.fecha(); raise Erro("O Discord não reconheceu o ID do app." if cod == 4000 else str(d.get("message") or "O Discord recusou."), cod)
        s.cid = str(cid)

    def liga(s, cid):
        """Deixa pronto pra usar: abre o pipe e entra com a autorização guardada (renova se venceu). Sem autorização -> Erro 401."""
        with s.trava:
            if s.canal and s.eu and s.cid == str(cid): return s
            t = _token(cid)
            if not t: raise Erro("Falta conectar o Discord no launcher.", 401)
            s._abre(cid)
            try: s.eu = (s._pede("AUTHENTICATE", {"access_token": t}) or {}).get("user") or {"id": ""}
            except Erro as e:
                s.fecha()
                if e.codigo == 4009: ARQ.unlink(missing_ok=True); raise Erro("A autorização do Discord venceu. Conecta de novo no launcher.", 401)
                raise
            return s

    def autoriza(s, cid, limite=180):
        """Primeira vez: o Discord mostra a janela dele perguntando se o app pode. Guarda a autorização. Devolve o nome da conta."""
        import requests
        ver = secrets.token_urlsafe(64); des = base64.urlsafe_b64encode(hashlib.sha256(ver.encode()).digest()).decode().rstrip("=")
        with s.trava:
            s._abre(cid)
            cod = (s._pede("AUTHORIZE", {"client_id": str(cid), "scopes": ESCOPOS, "code_challenge": des, "code_challenge_method": "S256"}, limite) or {}).get("code")
            r = requests.post(TOKEN, data={"client_id": str(cid), "grant_type": "authorization_code", "code": cod, "code_verifier": ver}, timeout=15)
            if not r.ok: s.fecha(); raise Erro(f"O Discord não liberou o acesso ({r.status_code}: {_motivo(r)}).", r.status_code)
            _guarda(cid, r.json()); s.fecha(); s.liga(cid)
            return s.eu.get("global_name") or s.eu.get("username") or "sua conta"

    def fecha(s):
        c, s.canal, s.eu = s.canal, None, None
        if c: c.fecha()

    def pede(s, cid, cmd, args=None, limite=8.0):
        """Um comando, religando uma vez se o Discord foi fechado e aberto no meio."""
        with s.trava:
            for vez in range(2):
                novo = not (s.canal and s.eu); s.liga(cid)
                try: return s._pede(cmd, args, limite)
                except Erro as e:
                    if e.codigo: raise
                    s.fecha()
                    if novo or vez: raise

    # ---------- o que existe ----------
    def calls(s, cid):
        """[(id, nome, servidor)] de todas as calls dos seus servidores. Guardado por 2 min (são muitas perguntas)."""
        if time.time() - s._lista[0] < 120: return s._lista[1]
        l = []
        for g in (s.pede(cid, "GET_GUILDS") or {}).get("guilds") or []:
            for c in (s.pede(cid, "GET_CHANNELS", {"guild_id": g["id"]}) or {}).get("channels") or []:
                if c.get("type") in (VOZ, PALCO): l.append((c["id"], c.get("name") or "", g.get("name") or ""))
        s._lista = (time.time(), l); return l

    def atual(s, cid): return s.pede(cid, "GET_SELECTED_VOICE_CHANNEL")

    def pessoas(s, cid, canal=None):
        """[{id, nome, volume, mudo, eu}] de quem está na call."""
        c = canal or s.atual(cid) or {}; out = []
        for v in c.get("voice_states") or []:
            u = v.get("user") or {}; est = v.get("voice_state") or {}
            out.append({"id": u.get("id"), "nome": v.get("nick") or u.get("global_name") or u.get("username") or "", "usuario": u.get("username") or "", "volume": v.get("volume", 100),
                        "mudo": bool(est.get("mute") or est.get("self_mute")), "eu": bool(s.eu and u.get("id") == s.eu.get("id"))})
        return out


def _motivo(r):
    try: d = r.json(); return str(d.get("error_description") or d.get("error") or d.get("message") or "sem motivo")[:120]
    except ValueError: return "sem motivo"
def _guarda(cid, t): ARQ.write_text(json.dumps({"cid": str(cid), "access_token": t["access_token"], "refresh_token": t.get("refresh_token"), "exp": time.time() + int(t.get("expires_in") or 604800) - 120}), "utf-8")
def microfone_mudo(cid):
    """O microfone está mudo no Discord agora? (quem está surdo também está mudo). None: sem o Discord conectado, não dá pra saber."""
    if not cid or not ARQ.exists(): return None
    try: v = D.pede(cid, "GET_VOICE_SETTINGS", {}, 1.5) or {}
    except (Erro, OSError, ValueError): return None  # requests.RequestException é um OSError
    return bool(v.get("mute") or v.get("deaf")) if "mute" in v else None

def _token(cid):
    """A autorização guardada desse app, renovada se venceu. None = tem que autorizar de novo."""
    try: t = json.loads(ARQ.read_text("utf-8"))
    except (OSError, ValueError): return None
    if t.get("cid") != str(cid): return None
    if t.get("exp", 0) > time.time(): return t["access_token"]
    if not t.get("refresh_token"): return None
    import requests
    r = requests.post(TOKEN, data={"client_id": str(cid), "grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, timeout=12)
    if not r.ok: print("[discord] não renovou:", r.status_code, _motivo(r)); return None
    _guarda(cid, r.json()); return r.json()["access_token"]


def conectar_pelo_launcher():
    """O botão Conectar do launcher: autoriza e imprime "DISCORD <conta>" (ou o motivo, com código de saída 1)."""
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    try: nome = Discord().autoriza(_cid(caminhos.config()))
    except Erro as e: print("DISCORD " + ({4000: "O Discord não reconheceu esse ID do aplicativo. Copie de novo.", 5000: "A autorização foi recusada no Discord. Tente de novo e clique em Autorizar."}.get(e.codigo) or str(e))); sys.exit(1)
    except Exception as e: print("DISCORD Não deu pra conectar: " + type(e).__name__); sys.exit(1)
    print("DISCORD " + nome)

# ---------- nomes falados ----------
def limpa(nome):
    """"🎶・cmd-musica" e "𝕔𝕒𝕤𝕒" viram "cmd musica" e "casa": sem emoji, letra enfeitada nem acento."""
    t = unicodedata.normalize("NFKD", re.sub("[çÇ]", "ss", nome or "")).lower()  # "caça" soa "cassa": sem isso virava "caca"
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in t if not unicodedata.combining(c)))).strip()

def parecido(dito, itens, nome=lambda i: i, minimo=78):
    """O item cujo nome mais soa como o que foi dito. None se nenhum chega perto ou se dois empatam com nomes diferentes."""
    from rapidfuzz import fuzz
    from spotify import som
    d = som(limpa(dito)).replace(" ", "")
    if not d: return None
    notas = sorted(((max(fuzz.ratio(d, som(n).replace(" ", "")), 92 if len(d) >= 3 and d in [som(p) for p in n.split()] else 0), -len(n), k) for k, i in enumerate(itens) if (n := limpa(nome(i)))), reverse=True)
    if not notas or notas[0][0] < minimo: return None
    return itens[notas[0][2]]


D = Discord()
CARTAO = {}  # o que a ilha mostra do último comando (jarvis._cartao)
AVISO = [None]  # função que mostra "Entrando na..." na hora, antes de o Discord responder
def _cartao_da_call(canal, servidor="", **extra):
    CARTAO.clear()
    servidor = servidor or next((c[2] for c in D._lista[1] if canal and c[0] == canal.get("id")), "")
    if canal: CARTAO.update({"canal": canal.get("name") or "call", "servidor": servidor, "gente": sorted(D.pessoas("", canal), key=lambda p: p["eu"]), "mudo": any(p["eu"] and p["mudo"] for p in D.pessoas("", canal)), **extra})
def _cid(cfg): return re.sub(r"\D", "", str(cfg.get("discord_client_id") or ""))
def configurado(cfg): return bool(_cid(cfg)) and ARQ.exists()

def _lista_fala(nomes):
    nomes = [n for n in nomes if n]
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1] if nomes else ""

def comando(cfg, cmd, nome="", servidor="", valor=None, delta=None):
    """Faz e devolve a frase pra falar. Nunca levanta erro: o motivo vira a frase."""
    cid = _cid(cfg)
    if not cid: return "Falta conectar o Discord. É no launcher, em Conexões."
    CARTAO.clear()
    try: return _faz(cid, cmd, nome, servidor, valor, delta)
    except Erro as e:
        print("[discord]", cmd, e.codigo, e)
        return str(e) if e.codigo in (0, 401) else f"O Discord não deixou: {e}."

def _faz(cid, cmd, nome, servidor, valor, delta):
    if cmd == "entrar":
        calls = D.calls(cid)
        if servidor:
            sv = parecido(servidor, sorted({c[2] for c in calls}))
            if sv: calls = [c for c in calls if c[2] == sv]
            else:  # nome de servidor em inglês sai errado ("The Shy" vira "deixe"): se só um servidor tem essa call, é ele
                x = nome and parecido(nome, calls, lambda c: c[1])
                if not x or sum(limpa(c[1]) == limpa(x[1]) for c in calls) != 1: return f"Não achei o servidor {servidor}."
        if not nome:
            if len(calls) != 1: return "Qual call? Fala o nome dela."
            alvo = calls[0]
        else: alvo = parecido(nome, calls, lambda c: c[1])
        if not alvo: return f"Não achei a call {nome}."
        agora = D.atual(cid)
        if agora and agora.get("id") == alvo[0]: _cartao_da_call(agora, alvo[2]); return f"Você já está na {alvo[1]}."
        if AVISO[0]: AVISO[0](alvo[1])
        novo = D.pede(cid, "SELECT_VOICE_CHANNEL", {"channel_id": alvo[0], "timeout": 10, "force": bool(agora)}, 14)  # force: a pessoa pediu pra trocar de call
        for _ in range(8):  # a resposta chega antes de você aparecer na lista: sem esperar, o cartão saía sem ninguém
            if any(p["eu"] for p in D.pessoas(cid, novo or {})): break
            time.sleep(0.12); novo = D.atual(cid) or novo
        _cartao_da_call(novo or {"name": alvo[1]}, alvo[2])
        return f"Entrei na {alvo[1]}."
    if cmd == "sair":
        agora = D.atual(cid)
        if not agora: return "Você não está em nenhuma call."
        D.pede(cid, "SELECT_VOICE_CHANNEL", {"channel_id": None}, 10); CARTAO.update(fase="saiu", canal=agora.get("name") or "call"); return f"Saí da {agora.get('name') or 'call'}."
    if cmd in ("mudo", "surdo"):
        D.pede(cid, "SET_VOICE_SETTINGS", {"mute" if cmd == "mudo" else "deaf": bool(valor)})
        _cartao_da_call(D.atual(cid))
        if CARTAO and cmd == "mudo": CARTAO["mudo"] = bool(valor)
        return {("mudo", True): "Você tá mudo na call.", ("mudo", False): "Microfone aberto na call.", ("surdo", True): "Você não ouve mais a call.", ("surdo", False): "Voltou a ouvir a call."}[cmd, bool(valor)]
    agora = D.atual(cid)
    if not agora: return "Você não está em nenhuma call."
    gente = D.pessoas(cid, agora); outros = [p for p in gente if not p["eu"]]
    _cartao_da_call(agora)
    if cmd == "quem":
        if not outros: return f"Só você na {agora.get('name')}."
        return f"Na {agora.get('name')}: {_lista_fala([p['nome'] for p in outros])}."
    p = parecido(nome, outros, lambda x: x["nome"], 70) or parecido(nome, outros, lambda x: x["usuario"], 70)
    if not p: return f"Não achei {nome} na call."
    if cmd == "pessoa_mudo":
        D.pede(cid, "SET_USER_VOICE_SETTINGS", {"user_id": p["id"], "mute": bool(valor)}); return f"{p['nome']} {'mutado só pra você' if valor else 'com som de novo'}."
    if cmd == "pessoa_volume":
        v = int(max(0, min(200, valor if valor is not None else round(p["volume"]) + (delta or 0))))
        D.pede(cid, "SET_USER_VOICE_SETTINGS", {"user_id": p["id"], "volume": v}); CARTAO["vol"] = (p["nome"], v); return f"{p['nome']} em {v} por cento."
    return "Esse eu ainda não sei fazer no Discord."


# ---------- frases ----------
_NAO_PESSOA = re.compile(r"\b(?:som|volume|musica|som do pc|pc|computador|microfone|mic|spotify|youtube|discord|brave|chrome|navegador|firefox|edge|steam|whatsapp|vlc|jogo|windows|tudo|tela|janela|ar|brilho|luz|grave|agudo|valorant|jarvis|voz)\b")
def na_call(nome):
    """Tem alguém com esse nome na call agora? Só aí "muta o Léo" é do Discord (senão a regra roubaria os outros pedidos)."""
    cid = _cid(__import__("caminhos").config())
    if not cid or not ARQ.exists(): return False
    try: g = [p for p in D.pessoas(cid) if not p["eu"]]
    except Exception: return False
    return bool(parecido(nome, g, lambda x: x["nome"], 70) or parecido(nome, g, lambda x: x["usuario"], 70))

def tem_call(nome):
    """Existe uma call sua com esse nome? Só consulta o Discord se ele já está conectado."""
    cid = _cid(__import__("caminhos").config())
    if not cid or not ARQ.exists(): return False
    try: return bool(parecido(nome, D.calls(cid), lambda c: c[1]))
    except Exception: return False
def _nome_de_call(*nomes):
    """O primeiro jeito de ler o nome que bate com uma call sua. "caca" também é lido "cassa": aqui a cedilha já se perdeu."""
    for n in nomes:
        for v in (n, re.sub(r"(?<=[aeiou])c(?=a)", "ss", n)):
            if len(v) >= 3 and tem_call(v): return v
    return ""

# O reconhecimento quase nunca escreve "call": em 396 frases faladas, saiu "cor", "qual", "co", "cola", "com"... Aqui volta pra "call", só em frase com jeito de call.
_OUVIU = r"(?:co|col|coll|cola|cole|colo|cor|core|com|con|como|coma|coca|cal|qual|qua|quar|kol|cou|cow|gol)"
_VERBO_ENTRA = r"(?:me )?(?:entr\w*|conect\w*|coloc\w*|coloqu\w*|bot\w*|poe|ponh\w*|volt\w*|troc\w*|troqu\w*|toca|toque|mud\w*|vai|foi|vamos|bora|lev\w*|mov\w*|jog\w*)"
def conserta_call(t):
    if re.search(r"\bcall\b", t): return t
    t = re.sub(r"^(?:(?:por favor|pfv|mano|cara|ai|jarvis|(?:(?:voce|vc) )?(?:pode|poderia|consegue)|(?:eu )?(?:quero|queria) que (?:voce|vc)) )+|(?: (?:por favor|pfv|agora|ai|mano|cara|jarvis|pra mim|rapidinho|entao))+$", "", t)
    f = lambda p: re.fullmatch(p, t); O = _OUVIU
    if f(rf"(?:pode )?(?:sai|saia|sair|sais) (?:d[ao]|dess[ae]) {O}") or f(rf"(?:saiba|saia) {O}"): return "sai da call"
    if f(rf"(?:me tir\w*|mentira|me tiro) (?:d[ao]|na) (?:{O}|conta)") or f(rf"me tirada {O}(?: a)?"): return "me tira da call"
    if f(rf"(?:me )?(?:des[ck]?on[ei]?[ck]?t\w*|desconect\w*|tir\w*|larg\w*|ca(?:i|ia|ir)|fech\w*) (?:me )?(?:d?[ao]|dess[ae]) {O}") or f(r"me desconect\w*|desconect\w* me"): return "sai da call"  # 20/12/2026: "Desconecte da cal."
    if f(rf"(?:deslig\w*|encerr\w*|des(?!cr|enh|at|cu|liz)\w{{2,5}}|devi[dr]a|diziga) (?:d?a )?{O}"): return "desliga a call"
    if (m := re.fullmatch(rf"((?:quem|quant[oa]s|(?:tem|tenha|vem) (?:alg\w+|gente))\b.*?) n[ao] (?:{O}|conta)( agora| comigo)?", t)): return f"{re.sub(r'^(?:tenha|vem) alg.*|^tem alg.*', 'tem alguem', m.group(1))} na call{m.group(2) or ''}"
    if f(rf"quem dona {O}|quinta n[ao] {O}"): return "quem ta na call"
    if f(rf"(?:(?:me|nem|minha) )?(?:mut\w*|muda|multa|luta|monta|minuta|nemuta) (?:n[ao]|ma|uma) (?:{O}|conta)") or f(r"me muda|me multa|nem muta|minuta|nemuta|me mata"): return "me muta"
    if f(rf"me (?:desmut\w*|desmud\w*|desmult\w*)(?: n[ao] {O})?") or f(rf"(?:desmut\w*|desmud\w*) n[ao] {O}") or f(r"ninja smuta"): return "me desmuta"
    if f(rf"(?:mut[ao]|multa) (?:a )?{O}") or f(r"mu ?ta ?co(?:l|r|u)?"): return "muta a call"
    if f(rf"(?:desmut[ao]|desmuda) (?:a )?{O}"): return "desmuta a call"
    if f(r"sai\w* do mundo"): return "sai do mudo"
    if f(r"(?:fic\w*|me deix\w*|sai\w* do) surt[oa]"): return re.sub(r"surt[oa]$", "surdo", t)
    if f(r"multa (?:o |meu )?(?:microfone|mic)"): return t.replace("multa", "muta", 1)
    if (m := re.fullmatch(rf"({_VERBO_ENTRA}) (?:(n[ao]|pr[ao]|para(?: a| o)?|a) )?{O} (.+)", t)):  # "entra na qual casa", "vai pra co casa", "me coloca qual casa"
        nome = re.split(r" (?:que |do |da |no |na |o )?(?:servidor|server)\b", m.group(3))[0]; forte = m.group(2) and re.search(r" (?:co|col|coll|cal|qual|kol|coca) ", t) and not re.match(r"toc|toq|mud|foi", m.group(1))
        if not re.match(r"(?:que|e|foi|a|o)\b", nome) and (forte or _nome_de_call(nome)): return f"{re.sub(r'^foi', 'vai', re.sub(r'^to(?:ca|que)', 'troca', m.group(1)))} {'na' if not m.group(2) else m.group(2)} call {re.sub(r'^(.+?) (?:que )?o servidor', chr(92) + '1 do servidor', m.group(3))}"
    if (m := re.fullmatch(rf"({_VERBO_ENTRA}) (n[ao]|pr[ao]|para(?: a)?) ((?:co|qual)\w{{2,}})( d[oa] servidor .+)?", t)):  # grudado: "entra na cocasa", "vai pra qualca"
        g = m.group(3); n = _nome_de_call(*((g[4:], g[3:]) if g.startswith("qual") else (g[2:], g[3:], "c" + g[3:])))
        if n: return f"{re.sub(r'^foi', 'vai', re.sub(r'^to(?:ca|que)', 'troca', m.group(1)))} {m.group(2)} call {n}{m.group(4) or ''}"
    return t

CALL = r"(?:call|chamada|canal de voz|sala de voz|ligacao)"
_ENTRA = r"(?:entr\w*|conect\w*|coloc\w*|bot\w*|poe|ponh\w*|volt\w*|troc\w*|troqu\w*|mud\w*|vai|vamos|bora|lev\w*|mov\w*|jog\w*|joga|col\w*)"
_SAI = r"(?:sai\w*|desconect\w*|tir\w*|deslig\w*|encerr\w*|cai\w*|larg\w*|fech\w*)"
MIC = r"(?:microfone|mic|mike|micro)"
def regra(t):
    """Texto já sem acento -> ("discord", {...}) ou None. Olha o sentido (verbo + call/microfone/pessoa), não a frase exata."""
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s%]", " ", t)).strip(); no_dc = re.search(r" (?:no|do|pelo|la no) (?:meu )?discord\b", t)
    if no_dc: t = conserta_call((t[:no_dc.start()] + t[no_dc.end():]).strip()) + " no discord"  # "me muda no discord": o conserto de "muta" só olhava a frase inteira
    t = conserta_call(t); disc = bool(re.search(r"\b(?:no|do|pelo|meu) discord\b", t))
    s = re.sub(r"\b(?:no|do|pelo|meu) discord\b|\b(?:por favor|pfv|mano|cara|parceiro|jarvis|rapidinho|agora|pra mim|para mim|entao)\b", " ", t)
    s = re.sub(r"\b(?:ai|la|aqui)\b(?! d[ao]\b)", " ", s); s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^(?:(?:voce|vc|tu) )?(?:pode|consegue|poderia|eu quero|quero|queria|preciso) (?:que (?:voce|vc) )?(?=\w+(?:ar|er|ir)\b|me\b|(?:coloqu|bot|deix|ponh)e?m?\b|coloque\b|ponha\b)", "", s)
    s = re.sub(r"^(?:me )?(?:diz|fala|conta|mostra|ve|olha) (?=quem|quant|se tem)", "", s)
    if re.search(r"\b(?:cri\w+|marc\w+|agend\w+|meet|reuniao|link|lembr\w*|toc\w+|pesquis\w*|of duty|me maybe)\b", s): return None
    fala = lambda cmd, **k: ("discord", {"cmd": cmd, **k}); temcall = re.search(rf"\b{CALL}\b", s)
    # quem está na call
    if temcall and re.match(r"(?:quem|quant[oa]s|(?:se )?tem (?:alguem|gente))\b", s) and not re.search(r"\b(?:criou|inventou|marcou)\b", s): return fala("quem")
    # ouvir a call: antes de "desliga", que sem "som" quer dizer sair
    som = r"(?:o (?:som|audio) d[ao] |tod[oa]s? (?:mundo )?n[ao] |a |o )?"
    if re.fullmatch(rf"(?:desmut\w*|volt\w*|lig\w*|ativ\w*) (?:o (?:som|audio) d[ao] |todo mundo n[ao] ){CALL}|desmut\w* {som}{CALL}|(?:eu )?(?:quero |voltar a |volta a )?ouvir a {CALL}|(?:me )?(?:desensurdec\w*|tir\w* do surdo|sai\w* do surdo)(?: n[ao] {CALL})?", s): return fala("surdo", valor=False)
    if re.fullmatch(rf"(?:mut\w*|silenci\w*|cal\w*) {som}{CALL}|(?:deslig\w*|tir\w*|cort\w*) o (?:som|audio) d[ao] {CALL}|nao quero (?:mais )?ouvir a {CALL}|(?:me )?(?:ensurdec\w*|deix\w* surdo|fic\w* surdo|coloc\w* no surdo)(?: n[ao] {CALL})?", s): return fala("surdo", valor=True)
    # meu microfone
    na = rf"(?: n[ao] {CALL})?"; dono = rf"(?:o |meu |o meu )?{MIC}"
    if re.fullmatch(rf"me (?:desmut\w*|tir\w* do mu\w+)|sai\w* do mu(?:do|te)|(?:desmut\w*|abr\w*|lig\w*|ativ\w*|reativ\w*|volt\w*|destrav\w*) {dono}{na}|me desmut\w*{na}", s): return fala("mudo", valor=False)
    if re.fullmatch(rf"me (?:mut\w*|silenci\w*|cal\w*){na}|(?:me )?(?:deix\w*|fic\w*) (?:mudo|mutad[oa]|no mudo|no mute){na}|me (?:coloc\w*|bot\w*|poe|ponh\w*) (?:no|em) mu(?:do|te){na}|(?:mut\w*|silenci\w*|fech\w*|deslig\w*|desativ\w*|cort\w*|trav\w*) {dono}{na}", s): return fala("mudo", valor=True)
    # sair
    if re.fullmatch(rf"(?:me |eu )?{_SAI}(?: me| eu)? (?:d[ao]|a|o|dess[ae]|dest[ae]|essa|esta)(?: minha| meu)? {CALL}(?: de voz)?", s): return fala("sair")
    if re.fullmatch(rf"(?:deix|coloc|coloqu|bot|poe|ponh)\w* (?:a |minha )?{CALL} (?:no|em) mu(?:do|te)|(?:deix|coloc|coloqu|bot|poe|ponh)\w* (?:o )?(?:meu )?{MIC} (?:no|em) mu(?:do|te)", s): return fala("mudo", valor=True)  # "coloca a call no mudo" tentava entrar numa call chamada "no mudo"
    # entrar: "entra na call X (do servidor Y)"
    m = re.fullmatch(rf"(?:a gente )?(?:me |eu )?{_ENTRA}(?: me| eu| a gente)? (?:n[ao]|em|pr[ao]|para [ao]|para|de|a)(?: uma| minha| meu)? (?:{CALL}|(sala))(?: de voz)?(?: (.+))?", s)
    resto = None
    if m: resto = ("sala " if m.group(1) else "") + (m.group(2) or "")
    elif disc:
        m = re.fullmatch(rf"(?:me |eu )?{_ENTRA}(?: me| eu)? (?:n[ao]|em|pr[ao]|para [ao]|para) (.+)", s); resto = m.group(1) if m else None
    if resto is not None and not re.search(r"\b(?:jogos?|musica|proxima|inicio|comeco)\b", resto):
        resto = re.sub(r"^(?:la )?(?:d[ao]s?|de|chamad[ao]|que chama|a|o) (?=.)", "", resto.strip()); sv = ""
        x = re.match(r"(.+?) (?:la )?(?:d[oa]|n[oa])(?: meu)?(?: (?:servidor|server|grupo))? (.+)$", resto)
        if x: resto, sv = x.group(1), x.group(2)
        elif re.match(r"(?:servidor|server) ", resto): resto, sv = "", resto.split(" ", 1)[1]
        return fala("entrar", nome=resto, servidor=sv)
    # "baixa a voz do Portugal": falou em VOZ de alguém, é da call com certeza (se a pessoa não estiver lá, ele diz)
    m = re.fullmatch(rf"(aument\w*|sob\w*|sub\w*|abaix\w*|baix\w*|diminu\w*|reduz\w*|deix\w*|coloc\w*|bot\w*|poe|ponh\w*|mut\w*|silenci\w*|cal\w*|tir\w*|cort\w*|desmut\w*|volt\w*)(?: (?:um pouco|um pouquinho|mais|bem))? (?:a |com a )?voz(?: ai| la| ali)? d[oae] (?:o |a |meu |minha )?(.+?)"
                     rf"(?: (?:um pouco |um pouquinho |bem )?(mais baix\w*|mais alt\w*|um pouco|um pouquinho))?{na}(?: (?:pra|para|em|a|no|ate) (\d{{1,3}})(?: ?%| por cento)?)?{na}", s)
    if m:
        v, nome, jeito, n = m.group(1), m.group(2), m.group(3) or "", m.group(4)
        dois = re.fullmatch(r"(.+?) (?:que e|ou|vulgo|tambem conhecido como) (?:o |a )?(.+)", nome)  # "do Herreiro, que é o Portugal": vale o nome que está na call
        if dois: nome = next((x for x in dois.groups() if na_call(x)), dois.group(1))
        if not _NAO_PESSOA.search(nome) and not re.search(r"\b(?:videos?|filme|narrador|cantor|cantora|assistente|navegador|live|jogo|personagem)\b", nome) and len(nome.split()) <= 3:
            if re.match(r"mut|silenci|cal|tir|cort", v): return fala("pessoa_mudo", nome=nome, valor=True)
            if re.match(r"desmut|volt", v): return fala("pessoa_mudo", nome=nome, valor=False)
            if n: return fala("pessoa_volume", nome=nome, valor=int(n))
            if re.match(r"aument|sob|sub", v) or "alt" in jeito: return fala("pessoa_volume", nome=nome, delta=30)
            if re.match(r"abaix|baix|diminu|reduz", v) or "baix" in jeito: return fala("pessoa_volume", nome=nome, delta=-30)
    # uma pessoa da call: só se ela estiver lá agora
    m = re.fullmatch(rf"(aument\w*|sob\w*|abaix\w*|baix\w*|diminu\w*|deix\w*|coloc\w*|bot\w*|poe|mut\w*|silenci\w*|cal\w*|desmut\w*)(?: (?:o volume|o som|a voz|o audio|o microfone) d[oae])? (?:o |a )?(.+?){na}(?: (?:pra|para|em|a|no) (\d{{1,3}})(?: ?%| por cento)?)?{na}", s)
    if m and not _NAO_PESSOA.search(m.group(2)) and len(m.group(2).split()) <= 3 and (m.group(3) or not re.match(r"deix|coloc|bot|poe", m.group(1))) and na_call(m.group(2)):
        v, nome = m.group(1), m.group(2)
        if re.match(r"mut|silenci|cal|desmut", v): return fala("pessoa_mudo", nome=nome, valor=not v.startswith("desmut"))
        if m.group(3): return fala("pessoa_volume", nome=nome, valor=int(m.group(3)))
        return fala("pessoa_volume", nome=nome, delta=30 if re.match(r"aument|sob", v) else -30)
    return None
