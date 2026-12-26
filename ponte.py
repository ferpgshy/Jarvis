"""O acesso remoto: o navegador da pessoa conversa com este PC como se fosse a janela do Jarvis, de qualquer lugar.
O PC não abre porta nenhuma pra internet: ele só ouve um canal, e só quem ele já conhece consegue pedir alguma coisa. Cada navegador entra uma vez, com a
pessoa conferindo um número (ou lendo um QR) NESTE PC. Tudo vai cifrado de ponta a ponta (ponte_cripto.py): o site carrega, mas não consegue ler.
Quem responde continua sendo o chat_servidor.py, pela porta de dentro do PC, e só o que está em GET_LONGE e POST_LONGE."""
import collections, ctypes, http.client, json, os, pathlib, queue, random, re, socket, ssl, threading, time, urllib.parse, zlib
import ponte_cripto as c

SITE = os.environ.get("JARVIS_CONTA_URL", "https://ei-jarvis.vercel.app").rstrip("/")  # a variável é só pra teste
CFG = {}; GANCHO = {"pede": lambda p: None, "jogo": lambda: False}; AGORA = [None]
VALE_PAR, VALE_QR, VALE_NAV, SESSOES, NAVEGADORES = 150, 300, 90 * 86400, 6, 12  # s, s, s, quantas ligações ao mesmo tempo, quantos aparelhos
PEDACO, GUARDA, MANDOU, JUNTOS = 220_000, 6_000_000, 12_000_000, 20  # bytes por pedaço, quanto guarda pra repetir, maior arquivo que chega, pedidos ao mesmo tempo
GET_LONGE = {"pc", "tudo", "conversa", "projeto", "memorias", "busca", "imagem", "ferramentas", "loja/agentes", "loja/agente", "loja/skills", "loja/skill", "chrome", "conhecer",
             "code/tudo", "code/pasta", "code/pastas", "code/mudancas", "code/arquivos", "code/arquivo", "estudio"}
POST_LONGE = {"guarda", "manda", "assiste", "continua", "refaz", "chefe/abre", "recado", "para", "decide", "agente/grava", "agente/apaga", "loja/agente/poe", "loja/skill/explica", "loja/skill/poe", "skill/grava", "skill/importa", "skill/muda", "skill/apaga",
              "buscador/poe", "buscador/tira", "buscador/esquece", "mcp/le", "mcp/poe", "mcp/liga", "mcp/muda", "mcp/tira", "cartao", "conversa/muda", "conversa/ramifica", "conversa/duplica", "conversa/apaga", "temp/some", "projeto/novo", "projeto/muda", "projeto/apaga",
              "recomenda", "recomenda/nao", "skill/vincula", "skill/usa", "memoria/nova", "memoria/muda", "memoria/apaga", "conhecer/responde", "conhecer/depois", "arquivo/novo", "arquivo/apaga", "ajuste", "ouve/som", "viva", "viva/som", "viva/faz",
              "code/projeto", "code/projeto/pasta", "code/esquece", "code/muda", "code/branch", "code/desfaz", "code/previa", "code/previa/ve", "code/previa/toca", "code/para", "code/modelo", "code/modelo/para", "estudio/baixa", "estudio/para", "estudio/tira"}
# estas mexem no PC de um jeito que só faz sentido pra quem está na frente dele (abrir janela, ligar o microfone daqui, ler o Ctrl+C) ou decidem quem entra. O site faz a parte dele no navegador
SO_AQUI = {"pulso", "pulso/longe", "rapido", "abre", "imagem/salva", "ouve", "cola", "link", "chrome/prepara", "chrome/pasta", "chrome/esquece", "code/escolhe", "code/abre", "ponte/estado", "ponte/decide", "ponte/tira", "ponte/convite", "ponte/conta", "ponte/liga"}
CRUS = {"arquivo/novo", "skill/importa", "ouve/som", "viva/som"}


# ---------- o que fica guardado, fechado pelo Windows (só este usuário, neste PC, abre) ----------
class _Blob(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("p", ctypes.POINTER(ctypes.c_char))]
def _dpapi(nome, dado, sal):
    blob = lambda b: _Blob(len(b), ctypes.cast(ctypes.create_string_buffer(b, len(b)), ctypes.POINTER(ctypes.c_char))); e, s, o = blob(dado), blob(sal), _Blob()
    if not getattr(ctypes.WinDLL("crypt32"), nome)(ctypes.byref(e), None, ctypes.byref(s), None, None, 1, ctypes.byref(o)): raise OSError("o Windows não abriu")
    f = ctypes.WinDLL("kernel32").LocalFree; f.argtypes = [ctypes.c_void_p]
    try: return ctypes.string_at(o.p, o.n)
    finally: f(ctypes.cast(o.p, ctypes.c_void_p))
def abre_arquivo(arq, sal):
    try: return json.loads(_dpapi("CryptUnprotectData", pathlib.Path(arq).read_bytes(), sal))
    except (OSError, ValueError): return None
def fecha_arquivo(arq, sal, d): arq = pathlib.Path(arq); tmp = arq.with_suffix(".novo"); tmp.write_bytes(_dpapi("CryptProtectData", json.dumps(d).encode(), sal)); os.replace(tmp, arq)
def _quando(p):
    try: return os.stat(p).st_mtime_ns
    except OSError: return 0
def _limpa(t, n=40): return re.sub(r"\s+", " ", re.sub(r"[^\w .,()/+&'-]", "", str(t or ""))).strip()[:n]


# ---------- falar com o site e ouvir o canal ----------
class Rede:
    """Só o que a ponte precisa da internet. Nos testes, outra no lugar."""
    def __init__(s): s.tls = ssl.create_default_context(); s.so = s.con = None; s.espera = 20
    def _con(s, url, espera):
        u = urllib.parse.urlsplit(url); local = u.hostname in ("127.0.0.1", "localhost") and SITE.startswith("http://")
        if u.scheme != "https" and not local: raise OSError("só com https")
        return (http.client.HTTPConnection(u.hostname, u.port, timeout=espera) if local else http.client.HTTPSConnection(u.hostname, u.port, timeout=espera, context=s.tls)), u.path or "/"
    def pede(s, acao, corpo, segredo=""):
        """-> (número da resposta, o que veio). 0: sem internet"""
        b = json.dumps(corpo, separators=(",", ":")).encode(); cab = {"Content-Type": "application/json", "User-Agent": "Jarvis", **({"Authorization": "Bearer " + segredo} if segredo else {})}
        for vez in (0, 1):  # a ligação fica aberta entre um pedaço e outro; se caiu parada, abre de novo
            nova = not s.con
            try:
                if nova: s.con = s._con(SITE, s.espera)[0]
                elif s.con.sock: s.con.sock.settimeout(s.espera)
                s.con.request("POST", "/api/ponte/" + acao, b, cab); r = s.con.getresponse(); x = r.read(2_000_000)
                try: return r.status, json.loads(x)
                except ValueError: return r.status if r.status != 200 else 502, {}
            except (OSError, http.client.HTTPException):
                if s.con: s.con.close(); s.con = None
                if nova or vez: return 0, {}
    def ouve(s, banco, chave, canal):
        """Uma mensagem por vez, enquanto a ligação durar."""
        con, base = s._con(banco, 25)
        try:
            con.connect(); so = s.so = con.sock; so.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            for o, v in (("TCP_KEEPIDLE", 50), ("TCP_KEEPINTVL", 15), ("TCP_KEEPCNT", 4)):  # PC que dormiu, Wi-Fi que trocou: em 2 min ele percebe e liga de novo
                if hasattr(socket, o): so.setsockopt(socket.IPPROTO_TCP, getattr(socket, o), v)
            con.request("POST", base.rstrip("/") + "/subscribe/" + canal, headers={"Authorization": "Bearer " + chave, "Accept": "text/event-stream"}); r = con.getresponse()
            if r.status != 200: raise PermissionError(r.status)
            so.settimeout(None); resto = b""
            while x := r.read1(65536):
                resto += x
                if len(resto) > 3_000_000: raise OSError("grande demais")
                *ls, resto = resto.split(b"\n")
                for l in ls:
                    l = l.strip()
                    if l.startswith(b"data: subscribe,"): yield None
                    elif l.startswith(b"data: message,"): yield l.split(b",", 2)[2]
                    elif l.startswith(b"data: ") and b"message," not in l[:14]: raise PermissionError(l[:80])
        finally: s.so = None; con.close()
    def solta(s):
        so = s.so
        if so:
            try: so.shutdown(socket.SHUT_RDWR)
            except OSError: pass


def empacota(ms):
    b = json.dumps(ms, ensure_ascii=False, separators=(",", ":")).encode()
    if len(b) > 700:
        z = zlib.compressobj(6, zlib.DEFLATED, -15); x = z.compress(b) + z.flush()
        if len(x) < len(b): return b"\1" + x
    return b"\0" + b
def desempacota(b):
    if b[:1] == b"\1":
        z = zlib.decompressobj(-15); x = z.decompress(b[1:], 4_000_000)
        if z.unconsumed_tail: raise c.Ruim("cresceu demais")
        b = b"\0" + x
    ms = json.loads(b[1:]) if b[:1] == b"\0" else None
    if not isinstance(ms, list) or any(not isinstance(m, dict) for m in ms): raise c.Ruim("formato")
    return ms


class Sessao:
    """Um navegador conhecido, com a página aberta. Tudo que entra e sai tem número: repetido não vale, fora de ordem espera, e o que faltou é mandado de novo."""
    def __init__(s, ponte, nav, abre, fecha, sid, retorno, solta=b""):
        s.solta = solta; s.p, s.nav, s.abre, s.fecha, s.sid, s.retorno = ponte, nav, abre, fecha, sid, retorno; s.entra = s.sai = 0; s.espera = {}; s.valida = s.fim = s.dorme = s.ausente = False; s.tem = 0
        s.cv = threading.Condition(); s.fila = collections.deque(); s.guardou = collections.OrderedDict(); s.tam = 0; s.volta = None; s.ja = False; s.t0 = s.visto = time.time(); s.pediu = 0.0; s.pedidos = {}; s.fios = 0; s.vaga = threading.Semaphore(JUNTOS); s.estado = None
        threading.Thread(target=s._carteiro, daemon=True, name="ponte-sai").start()

    # ---- entra
    def chega(s, q, d, retorno):
        if s.fim or not isinstance(q, int) or isinstance(q, bool) or q < s.entra or q > s.entra + 64 or q in s.espera: return
        try: ms = desempacota(s.abre.abre(q, c.de64(d)))
        except (c.Ruim, ValueError, zlib.error, RecursionError): return  # mexido no caminho, ou de outra ligação: como se não tivesse vindo
        s.visto = time.time(); s.retorno = retorno; s.espera[q] = ms
        if not s.valida: s.valida = True; s.p.entrou(s)
        with s.cv:
            ate = max((m["ate"] for m in ms if isinstance(m.get("ate"), int)), default=0)
            s.tem = max(s.tem, min(ate, s.sai))
            while s.guardou and next(iter(s.guardou)) < s.tem: s.tam -= len(s.guardou.popitem(last=False)[1])  # o que ele já tem não precisa mais ficar guardado
            if s.ausente: s.ausente = False; s.volta = next(iter(s.guardou), None) if s.volta is None else s.volta
            s.cv.notify_all()
        while s.entra in s.espera:
            for m in s.espera.pop(s.entra):
                if s.fim: return  # tirado no meio: o que estava na fila não vale mais
                s._faz(m)
            s.entra += 1
        if s.espera: s.pede_de_novo()
    def pede_de_novo(s):
        if time.time() - s.pediu > 1: s.pediu = time.time(); s.p.manda(s.retorno, [{"t": "rep", "s": s.sid, "de": s.entra, "k": pede_mac(s.solta, b"p", s.sid, s.entra)}])
    def repete(s, de, k):
        """O navegador perdeu pedaços (o Wi-Fi caiu, a aba dormiu): vão os mesmos, já fechados, com o mesmo número."""
        if not isinstance(de, int) or isinstance(de, bool) or not isinstance(k, str) or not c.igual(k.encode(), pede_mac(s.solta, b"b", s.sid, de).encode()): return  # só quem tem a chave desta ligação pede de novo
        with s.cv:
            if s.fim or de >= s.sai or de < s.tem: return  # o que ele já disse que tem é pedido velho, de alguém repetindo
            tem = de in s.guardou
            if tem: s.volta = de if s.volta is None else min(s.volta, de); s.ausente = False; s.cv.notify_all()
        if not tem: s.p.manda(s.retorno, [{"t": "perdi", "s": s.sid}]); s.acaba()
    def _faz(s, m):
        i = m.get("i")
        if "dorme" in m: s.dorme = bool(m["dorme"]); s.estado = None; return
        if m.get("esquece"): s.p.tira(s.nav["id"]); return
        if m.get("eco"): s.diz({"eco": 1}, ja=True); return  # prova que este PC está vivo, e o número do pedaço mostra se algum se perdeu
        if not isinstance(i, int): return
        if m.get("x"): p = s.pedidos.pop(i, None); p and p.para(); return
        if "c" in m: p = s.pedidos.get(i); p and p.chegou(m); return
        if m.get("m") in ("GET", "POST") and i not in s.pedidos and max(len(s.pedidos), s.fios) < 4 * JUNTOS: s.pedidos[i] = Pedido(s, i, m)

    # ---- sai
    def diz(s, *ms, ja=False):
        with s.cv: s.fila.extend(ms); s.ja = s.ja or ja; s.cv.notify_all()
    def _carteiro(s):
        ult = 0.0; passo = 0.0
        while True:
            with s.cv:
                while not s.fim and (s.ausente or not s.fila and s.volta is None):
                    s.cv.wait(60)
                    if time.time() - s.visto > (1800 if s.ausente or not s.valida else 12 * 3600): s.acaba()
                if s.fim: return
                if s.volta is None and not s.ja:  # texto saindo aos poucos: junta um tanto antes de mandar. O começo vai logo
                    agora = time.time(); passo = 0.12 if agora - ult > 3 else min(s.p.ritmo, passo * 1.6 + 0.08) if not s.dorme else 8.0; falta = max(ult + passo, agora + 0.03) - agora
                    fim = agora + falta
                    while not s.ja and not s.fim and s.volta is None and (r := fim - time.time()) > 0: s.cv.wait(r)
                    if s.fim: return
                if s.volta is not None: leva = [(q, d) for q, d in s.guardou.items() if q >= s.volta]; s.volta = None
                else:
                    ms = _junta(s.fila); s.fila.clear(); s.ja = False; leva = []
                    for parte in _parte(ms):
                        d = c.b64(s.fecha.fecha(s.sai, empacota(parte))); leva.append((s.sai, d)); s.guardou[s.sai] = d; s.tam += len(d); s.sai += 1
                    while s.tam > GUARDA and len(s.guardou) > 1: s.tam -= len(s.guardou.popitem(last=False)[1])
            ult = time.time(); i = 0
            while i < len(leva) and not s.fim:
                lote, n = [], 0
                while i < len(leva) and (not lote or n + len(leva[i][1]) < 600_000) and len(lote) < 60: q, d = leva[i]; lote.append({"t": "x", "s": s.sid, "q": q, "d": d}); n += len(d); i += 1
                for vez in range(5):
                    r = s.p.manda(s.retorno, lote)
                    if r is not None or s.fim: break
                    time.sleep(min(8, 0.6 * 2 ** vez))
                if not r:  # ninguém ouvindo (aba fechada, celular no bolso) ou sem internet: para de gastar e espera ele voltar
                    with s.cv: s.ausente = True; s.volta = lote[0]["q"]
                    break
    def acaba(s, porque=""):
        """Com motivo, o navegador fica sabendo na hora, e a tela dele não continua dizendo que está ligada."""
        with s.cv:
            if s.fim: return
            d = c.b64(s.fecha.fecha(s.sai, empacota([{"fim": porque}]))) if porque and s.valida and not s.ausente else ""; q = s.sai; s.sai += 1; s.fim = True; s.cv.notify_all()
        if d: s.p._adeus(s.retorno, [{"t": "x", "s": s.sid, "q": q, "d": d}])  # já fora da trava: mandar pode demorar
        for p in list(s.pedidos.values()): p.para()
        s.pedidos.clear(); s.p.sessoes.pop(s.sid, None)

def _junta(fila):
    """Pedaços seguidos da mesma resposta viram um só."""
    o = []
    for m in fila:
        if o and "d" in m and "d" in o[-1] and m["i"] == o[-1]["i"] and len(o[-1]["d"]) < PEDACO: o[-1] = {**o[-1], **m, "d": o[-1]["d"] + m["d"]}
        else: o.append(m)
    return o
def pede_mac(k, quem, sid, de): return c.b64(c.carimbo(k, b"rep-" + quem, sid, str(de)))
def _parte(ms):
    leva, n = [], 0
    for m in ms:
        k = len(m.get("d") or m.get("b") or "") + 200
        if leva and n + k > 1.5 * PEDACO: yield leva; leva, n = [], 0
        leva.append(m); n += k
    if leva: yield leva


class Pedido:
    """Um pedido do navegador, feito aqui dentro na porta do chat, do mesmo jeito que a janela do Jarvis faz."""
    def __init__(s, sessao, i, m):
        s.s, s.i, s.m, s.con, s.morto = sessao, i, m, None, False; s.corpo = []; s.n = 0; s.foi = False; s.cru = str(m.get("u")) in CRUS and m["m"] == "POST"
        if not s.cru: s._vai()
    def chegou(s, m):
        if not s.cru or s.morto or s.foi: return
        try: b = c.de64(m["c"])
        except c.Ruim: b = b""
        s.corpo.append(b); s.n += len(b)
        if s.n > MANDOU or sum(p.n for p in list(s.s.pedidos.values())) > 3 * MANDOU: s._acaba(413, "Pelo acesso remoto vai até 12 MB por arquivo. No PC vai até 25."); s.morto = True; s.corpo = []; return
        if m.get("f"): s.foi = True; s._vai()
    def _vai(s):
        with s.s.cv: s.s.fios += 1
        threading.Thread(target=s._roda, daemon=True, name="ponte-pedido").start()
    def _acaba(s, n, erro): s.s.pedidos.pop(s.i, None); s.s.diz({"i": s.i, "s": n, "t": "application/json", "d": json.dumps({"erro": erro}, ensure_ascii=False), "f": 1}, ja=True)
    def para(s):
        s.morto = True; con = s.con
        try: con and con.sock and con.sock.shutdown(socket.SHUT_RDWR)
        except OSError: pass
    def _roda(s):
        m, u = s.m, str(s.m.get("u")); s.s.vaga.acquire()
        try:
            if s.morto or s.s.fim: return  # tirado, ou parado, enquanto esperava a vez
            if u not in (GET_LONGE if m["m"] == "GET" else POST_LONGE): s._acaba(403, "Isso só dá pra fazer na janela do Jarvis, no PC."); return
            import chat_servidor as cs
            q = urllib.parse.urlencode({str(k): str(v) for k, v in m["q"].items()}) if isinstance(m.get("q"), dict) else ""; corpo = b"".join(s.corpo) if s.cru else (m.get("b") if isinstance(m.get("b"), str) else "{}").encode()
            s.corpo = []; s.con = http.client.HTTPConnection("127.0.0.1", cs.ligar(), timeout=900); cab = {"Cookie": "jarvis_chat=" + cs._E["segredo"], "X-Jarvis": "1", "X-Jarvis-Longe": s.s.nav["id"], "Content-Type": "application/json"}
            s.con.request(m["m"], f"/api/{u}" + ("?" + q if q else ""), corpo if m["m"] == "POST" else None, cab); r = s.con.getresponse(); tipo = r.getheader("Content-Type") or ""; vivo = "ndjson" in tipo
            if not vivo:
                b = r.read()
                if "json" in tipo: s.s.diz(*_pedacos(s.i, r.status, tipo, "d", b.decode("utf-8", "replace")), ja=True)
                else: s.s.diz(*_pedacos(s.i, r.status, tipo, "b", c.b64(b)), ja=True)
                return
            s.s.diz({"i": s.i, "s": r.status, "t": tipo}); resto = b""
            while not s.morto and (x := r.read1(65536)):
                *ls, resto = (resto + x).split(b"\n")
                if ls: t = b"\n".join(ls).decode("utf-8", "replace") + "\n"; s.s.diz(*({"i": s.i, "d": t[k:k + PEDACO]} for k in range(0, len(t), PEDACO)))
            if not s.morto: s.s.diz({"i": s.i, "f": 1}, ja=True)
        except (OSError, http.client.HTTPException, AttributeError, ValueError, KeyError, TypeError) as e:
            if not s.morto: s.s.diz({"i": s.i, "s": 502, "t": "application/json", "d": json.dumps({"erro": "O Jarvis não respondeu aí no PC."}), "f": 1}, ja=True); print("[ponte] pedido:", u[:40], type(e).__name__)
        finally:
            s.s.pedidos.get(s.i) is s and s.s.pedidos.pop(s.i, None); s.s.vaga.release()
            with s.s.cv: s.s.fios -= 1
            if s.con: s.con.close()

def _pedacos(i, n, tipo, k, t):
    ps = [t[j:j + PEDACO] for j in range(0, len(t), PEDACO)] or [""]
    for j, p in enumerate(ps): yield {"i": i, **({"s": n, "t": tipo} if j == 0 else {}), k: p, **({"f": 1} if j == len(ps) - 1 else {})}


class Ponte:
    def __init__(s, dados, cfg, rede=None, versao=""):
        s.dados, s.cfg, s.rede, s.versao = pathlib.Path(dados), cfg, rede or Rede(), versao; s.fala = rede or Rede(); s.fim, s.acorda = threading.Event(), threading.Event(); s.trava = threading.RLock(); s._fio = threading.RLock()  # trava: o que está guardado, sempre rápido. _fio: a ligação com o site, que pode demorar. Quem tem a _fio pode pegar a trava, nunca o contrário
       
        s.sessoes = {}; s.par = s.convite_ = None; s.bilhete = None; s.bilhete_ate = 0.0; s.ritmo = 0.45; s.situacao = "ligando"; s.pc = {}; s.ouvido = None; s.apertos = collections.deque(maxlen=60); s.pares = collections.deque(maxlen=12); s.negou = collections.deque(maxlen=2); s.avisou = ""; s.conta_em = 0.0
        s.g = abre_arquivo(s.dados / "ponte.dat", b"Jarvis ponte") or {}; s.conta_era = _quando(s.dados / "conta.dat")
    # ---- guardado
    def _salva(s):
        try: fecha_arquivo(s.dados / "ponte.dat", b"Jarvis ponte", s.g)
        except OSError as e: print("[ponte] não guardei:", type(e).__name__)
    def _minhas(s):
        with s.trava:
            if not s.g.get("seg"): seg, pub = c.nova(); s.g.update(seg=c.b64(seg), pub=c.b64(pub), navegadores=[]); s._salva()
            return c.de64(s.g["seg"], 32), c.de64(s.g["pub"], 65)
    def navegadores(s):
        agora = time.time(); return [n for n in s.g.get("navegadores", []) if agora - n["visto"] < VALE_NAV]
    def _segredo(s): d = abre_arquivo(s.dados / "conta.dat", b"Jarvis conta") or {}; return str(d.get("segredo") or "") if not d.get("codigo") else ""
    def ligada(s): return s.cfg.get("acesso_remoto", True) is not False

    # ---- o laço: ouve o canal enquanto o Jarvis estiver aberto
    def comeca(s): threading.Thread(target=s._laco, daemon=True, name="ponte").start(); threading.Thread(target=s._pulsa, daemon=True, name="ponte-pulso").start(); return s
    def mexeu(s):
        """A pessoa ligou, desligou ou trocou a conta: vale na hora."""
        s.bilhete = s.ouvido = None; s.acorda.set()
        if not s.ligada() or not s._segredo(): [x.acaba("desligou") for x in list(s.sessoes.values())]
        s.rede.solta()
    def _laco(s):
        espera = 2.0
        while not s.fim.is_set():
            s.acorda.clear(); seg = s._segredo() if s.ligada() else ""
            if not seg: s.situacao = "sem conta" if s.ligada() else "desligada"; s.acorda.wait(20); continue
            t0 = time.time(); velho = s.ouvido
            try:
                if not velho: s._bilhete(True)  # ligar de novo depois de uma queda não gasta nada do site: a chave de ouvir e o canal continuam os mesmos
                b = s.ouvido
                for m in s.rede.ouve(b["banco"], b["chave"], b["canal"]):
                    if not s.ligada(): break
                    if m is None: s.situacao = "ouvindo"; s._diz("ouvindo o site, só pros navegadores que você permitiu"); [x.pede_de_novo() for x in list(s.sessoes.values()) if x.valida and time.time() - x.visto < 1800]
                    else:
                        try: s.chegou(m)
                        except Exception as e: print("[ponte] mensagem torta:", type(e).__name__)  # veio de fora: nunca derruba o laço
            except PermissionError as e:
                s.ouvido = None
                if velho: continue  # a chave de ouvir foi trocada: pega a nova e volta
                s.situacao = "sem conta" if e.args[:1] == (401,) else "esperando"; s._diz(f"o site não deixou ({e.args[:1]})"); espera = max(espera, 60 if e.args[:1] == (401,) else 15)
            except Exception as e: s.situacao = "sem internet"; s._diz("caiu: " + type(e).__name__)
            if time.time() - t0 > 90: espera = 2.0
            if s.ligada() and not s.fim.is_set(): s.acorda.wait(espera * random.uniform(0.8, 1.3)); espera = min(1800 if s.situacao == "sem conta" else 300, espera * 1.8)
    def _diz(s, t):
        if t != s.avisou: s.avisou = t; print("[ponte]", t)
    def _bilhete(s, novo=False):
        with s._fio:
            b = s.bilhete
            if not novo and b and time.time() <= s.bilhete_ate - 60: return b
            r, d = s.fala.pede("pc", {}, s._segredo())
            if r != 200: s.bilhete = None; raise PermissionError(r) if r else OSError("sem internet")
            with s.trava:
                outra = s.g.get("pc") != d["pc"]
                if outra: s._minhas(); s.g.update(pc=d["pc"], navegadores=[]); s._salva()  # outra conta, ou a mesma ligada de novo: os aparelhos entram de novo
                s.bilhete = d; s.ouvido = {k: d[k] for k in ("banco", "chave", "canal")}; s.bilhete_ate = time.time() + d["vale"]; s.ritmo = d["ritmo"] / 1000; s.pc = {"id": d["pc"], "nome": d["nome"]}
            if outra: [x.acaba("tirou") for x in list(s.sessoes.values())]
            return d
    def manda(s, retorno, q):
        """-> quantos ouviram, ou None se não deu pra mandar"""
        with s._fio:
            for vez in (0, 1):
                try: b = s._bilhete(vez == 1)
                except OSError: return None
                r, d = s.fala.pede("manda", {"b": b["bilhete"], "p": retorno, "q": q})
                if r == 200: s.ritmo = d.get("ritmo", 450) / 1000; return int(d.get("n") or 0)
                if r == 401 and d.get("erro") in ("bilhete", "venceu") and not vez: continue
                if r in (429, 503): s.situacao = "cheia" if str(d.get("erro", "")).startswith("cheio") else s.situacao; return 0 if s.situacao == "cheia" else None
                return 0 if r in (400, 401, 403, 413) else None
    def _adeus(s, retorno, q):
        try: threading.Thread(target=s.manda, args=(retorno, q), daemon=True, name="ponte-adeus").start()
        except RuntimeError: s.manda(retorno, q)  # o Jarvis já está fechando, e nessa hora o Python não abre mais fio
    def _pulsa(s):
        """Conta pros navegadores abertos o que mudou aqui (conversa nova, resposta andando), só quando muda."""
        while not s.fim.wait(1.5):
            if time.time() - s.conta_em > 5:  # ligou, desligou ou trocou a conta no launcher: vale em segundos
                s.conta_em = time.time(); m = _quando(s.dados / "conta.dat")
                if m != s.conta_era: s.conta_era = m; s.mexeu()
            vs = [x for x in list(s.sessoes.values()) if x.valida and not x.dorme and not x.ausente]
            if not vs: continue
            try: import chat_servidor as cs; e = cs.pulso_longe()
            except Exception as x: print("[ponte] pulso:", type(x).__name__); continue
            for x in vs:
                if x.estado != e: x.estado = e; x.diz({"p": e})

    # ---- o que chega do canal
    def chegou(s, bruto):
        d = json.loads(bruto); retorno = d.get("de")
        if d.get("v") != 1 or not isinstance(retorno, str) or not isinstance(d.get("f"), list): return
        for f in d["f"][:64]:
            if not isinstance(f, dict): continue
            x = s.sessoes.get(f.get("s")) if isinstance(f.get("s"), str) else None; t = f.get("t")
            if t == "x":
                if x: x.chega(f.get("q"), f.get("d"), retorno)
                elif s._cabe(): s.manda(retorno, [{"t": "perdi", "s": str(f.get("s"))[:32]}])
            elif t == "rep" and x: x.repete(f.get("de"), f.get("k"))
            elif t in ("oi", "par1", "par3", "qr1") and s._cabe():
                try: getattr(s, "_" + t)(f, retorno)
                except (c.Ruim, KeyError, TypeError, AttributeError): pass
    def _cabe(s):
        """Aperto de mão custa conta: no máximo 40 por minuto, de quem for."""
        a = time.time()
        if sum(1 for x in s.apertos if a - x < 60) >= 40: return False
        s.apertos.append(a); return True
    def _oi(s, f, retorno):
        nav = next((n for n in s.navegadores() if n["id"] == f["n"]), None)
        if not nav: s.manda(retorno, [{"t": "quem"}]); return
        seg, pub = s._minhas(); r, abre, fecha, solta = c.do_pc(s.pc["id"], seg, pub, c.de64(nav["pub"], 65), c.de64(f["e"], 65), c.de64(f["r"], 16))
        vivas = sorted(s.sessoes.values(), key=lambda x: (x.valida, x.visto)); [x.acaba() for x in vivas[:max(0, len(vivas) - SESSOES + 1)]]
        with s.trava:  # tirado ou desligado enquanto a conta era feita: não entra
            if not s.ligada() or s.fim.is_set() or not any(n["id"] == nav["id"] for n in s.navegadores()): return
            x = s.sessoes[r["s"]] = Sessao(s, nav, abre, fecha, r["s"], retorno, solta)
        d = c.b64(fecha.fecha(0, empacota([{"ola": {"versao": s.versao, "pc": s.pc["nome"], "nome": nav["nome"]}}]))); x.sai = 1; x.guardou[0] = d; x.tam = len(d)
        s.manda(retorno, [{"t": "ola", **r, "d": d}])
    def entrou(s, x):
        """O primeiro pedaço bem fechado: agora é certeza que é ele."""
        with s.trava: x.nav["visto"] = time.time(); s._salva()
    # ---- entrar pela primeira vez: a pessoa confere o mesmo número nas duas telas
    def _par1(s, f, retorno):
        a = time.time(); s.pares.append(a)
        if sum(1 for t in s.pares if a - t < 600) > 6 or len(s.negou) == 2 and a - s.negou[0] < 1800: s.manda(retorno, [{"t": "par4", "ok": 0, "x": "espera"}]); return  # insistência: a pessoa já disse não duas vezes
        if s.par and s.par.get("numero") and a < s.par["ate"]: s.manda(retorno, [{"t": "par4", "ok": 0, "x": "ocupado"}]); return
        pub = c.confere(c.de64(f["p"], 65)); _, minha = s._minhas(); n = os.urandom(16)
        s.par = {"id": c.b64(os.urandom(9)), "pub": pub, "trato": c.de64(f["c"], 32), "n": n, "nome": _limpa(f.get("m")) or "Navegador", "ate": a + VALE_PAR, "retorno": retorno}; s.manda(retorno, [{"t": "par2", "p": c.b64(minha), "r": c.b64(n)}])
    def _par3(s, f, retorno):
        p = s.par; nb = c.de64(f["r"], 16)
        if not p or p.get("numero") or time.time() > p["ate"] or not c.igual(c.trato(p["pub"], nb), p["trato"]): return
        p.update(numero=c.numero(s.pc["id"], p["pub"], s._minhas()[1], nb, p["n"]), nb=nb, retorno=retorno); GANCHO["pede"](s.pedido())
    def pedido(s):
        p = s.par; return {"id": p["id"], "nome": p["nome"], "numero": p["numero"], "falta": int(p["ate"] - time.time())} if p and p.get("numero") and time.time() < p["ate"] else None
    def decide(s, id, sim):
        """Só chega aqui pela janela do Jarvis, neste PC."""
        p = s.par
        if not s.pedido() or p["id"] != id: return False
        s.par = None; (s.negou.clear if sim else lambda: s.negou.append(time.time()))(); seg, minha = s._minhas(); k = c.deriva(c.junta(seg, minha, p["pub"]), c.resumo(b"par", s.pc["id"], p["pub"], minha, p["nb"], p["n"]), b"par", 32)
        if sim: s._guarda_nav(p["pub"], p["nome"])
        s.manda(p["retorno"], [{"t": "par4", "ok": int(sim), **({"k": c.b64(c.carimbo(k, b"sim"))} if sim else {})}]); return True
    def _guarda_nav(s, pub, nome):
        with s.trava: a = time.time(); id = c.id_de(pub); l = [n for n in s.navegadores() if n["id"] != id]; l.sort(key=lambda n: n["visto"]); s.g["navegadores"] = l[-(NAVEGADORES - 1):] + [{"id": id, "pub": c.b64(pub), "nome": nome, "desde": a, "visto": a}]; s._salva()
    # ---- entrar pelo QR: o segredo vai da tela do PC pra câmera do celular, sem passar pelo site
    def convite(s):
        _, minha = s._minhas(); seg = os.urandom(16); s.convite_ = {"seg": seg, "ate": time.time() + VALE_QR, "erros": 0}
        if not s.pc: s._bilhete(True)
        return {"url": f"{SITE}/app/#l={s.pc['id']}.{c.b64(c.resumo(b'pc', minha)[:16])}.{c.b64(seg)}", "vale": VALE_QR}
    def _qr1(s, f, retorno):
        q = s.convite_
        if not q or time.time() > q["ate"]: s.manda(retorno, [{"t": "qr2", "ok": 0}]); return
        pub, nb = c.confere(c.de64(f["p"], 65)), c.de64(f["r"], 16); _, minha = s._minhas(); nome = str(f.get("m") or "")[:80]
        if not c.igual(c.carimbo(q["seg"], b"qr-navegador", s.pc["id"], pub, nb, nome), c.de64(f["k"], 32)):
            q["erros"] += 1
            if q["erros"] >= 5: s.convite_ = None
            return
        s.convite_ = None; n = os.urandom(16); nome = _limpa(nome) or "Celular"; s._guarda_nav(pub, nome); s.manda(retorno, [{"t": "qr2", "ok": 1, "p": c.b64(minha), "r": c.b64(n), "k": c.b64(c.carimbo(q["seg"], b"qr-pc", s.pc["id"], pub, minha, nb, n))}]); GANCHO["pede"]({"entrou": nome})
    def tira(s, id):
        suas = lambda: [x.acaba("tirou") for x in list(s.sessoes.values()) if x.nav["id"] == id]
        suas()  # primeiro corta o que está aberto. Depois tira da lista, e corta de novo quem entrou nesse meio tempo
        with s.trava: s.g["navegadores"] = [n for n in s.g.get("navegadores", []) if n["id"] != id]; s._salva()
        suas()
    def estado(s):
        vivos = {x.nav["id"] for x in s.sessoes.values() if x.valida and not x.ausente and time.time() - x.visto < 900}
        return {"ligada": s.ligada(), "situacao": s.situacao, "pc": s.pc.get("nome", ""), "site": SITE + "/app/", "pedido": s.pedido(), "navegadores": [{**{k: n[k] for k in ("id", "nome", "desde", "visto")}, "agora": n["id"] in vivos} for n in sorted(s.navegadores(), key=lambda n: -n["visto"])]}
    def para(s):
        s.fim.set(); s.acorda.set(); s.fala.espera = 1.5; [x.acaba("desligou") for x in list(s.sessoes.values())]; a = time.time() + 1.5
        for f in [f for f in threading.enumerate() if f.name == "ponte-adeus"]: f.join(max(0, a - time.time()))
        s.rede.solta()


def resumo():
    """Pro botão do painel: quantos aparelhos podem entrar, e se tem algum usando agora."""
    e = AGORA[0].estado() if AGORA[0] else {"navegadores": []}; return {"aparelhos": len(e["navegadores"]), "agora": sum(n["agora"] for n in e["navegadores"])}

def ligar(dados, cfg, pede=None, jogo=None):
    """Chamado uma vez, quando o Jarvis abre. Sem conta ligada, só olha de vez em quando se ela apareceu."""
    import versao
    global CFG
    if AGORA[0]: return AGORA[0]
    CFG = cfg; GANCHO.update({k: v for k, v in {"pede": pede, "jogo": jogo}.items() if v}); AGORA[0] = Ponte(dados, cfg, versao=versao.VERSAO).comeca(); return AGORA[0]
