"""Controla o Spotify pelo Web API (precisa de Premium). Sem client_id, só abre a busca no app.
Termos do Spotify: nada daqui vai pra IA (ver cerebro.SO_LOCAL)."""
import base64, hashlib, http.server, json, os, pathlib, re, secrets, threading, time, urllib.parse, webbrowser
import requests
from rapidfuzz import fuzz
from comandos import norm
import caminhos
ARQ = caminhos.DADOS / "spotify_token.json"; VOLTA = "http://127.0.0.1:8888/callback"; API = "https://api.spotify.com/v1"
ESCOPOS_BASE = "user-modify-playback-state user-read-playback-state user-library-modify playlist-read-private"
ESCOPOS = ESCOPOS_BASE + " user-library-read"  # ler as curtidas: pra sortear a "música aleatória" (pedida só quando precisa)

def login(cid):
    v = secrets.token_urlsafe(64); st = secrets.token_urlsafe(16); pego = {}
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip("=")
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(s):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(s.path).query))
            if q.get("state") == st: pego.update(q)
            s.send_response(200); s.send_header("Content-Type", "text/html; charset=utf-8"); s.end_headers(); s.wfile.write("Pronto, pode fechar essa aba.".encode())
        def log_message(s, *a): pass
    srv = http.server.HTTPServer(("127.0.0.1", 8888), H); srv.timeout = 5
    webbrowser.open("https://accounts.spotify.com/authorize?" + urllib.parse.urlencode({"client_id": cid, "response_type": "code", "redirect_uri": VOLTA, "state": st, "code_challenge_method": "S256", "code_challenge": ch, "scope": ESCOPOS}))
    fim = time.time() + 180
    while "code" not in pego and "error" not in pego and time.time() < fim: srv.handle_request()
    srv.server_close()
    if "code" not in pego: raise RuntimeError("login do Spotify não concluído")
    return _salva(requests.post("https://accounts.spotify.com/api/token", data={"client_id": cid, "grant_type": "authorization_code", "code": pego["code"], "redirect_uri": VOLTA, "code_verifier": v}, timeout=15))
def _salva(r, velho=None):
    r.raise_for_status(); t = r.json(); t.setdefault("refresh_token", (velho or {}).get("refresh_token")); t.setdefault("scope", (velho or {}).get("scope", "")); t["exp"] = time.time() + t["expires_in"] - 60
    ARQ.write_text(json.dumps(t)); return t["access_token"]
def token(cid, renovar=False):
    if not ARQ.exists(): return login(cid)
    t = json.loads(ARQ.read_text())
    if set(ESCOPOS_BASE.split()) - set(t.get("scope", "").split()): return login(cid)  # permissão nova: pede autorização uma vez
    if t["exp"] > time.time() and not renovar: return t["access_token"]
    r = requests.post("https://accounts.spotify.com/api/token", data={"client_id": cid, "grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, timeout=15)
    return _salva(r, t) if r.ok else login(cid)

def _api(cid, metodo, caminho, **kw):
    """Chama a API com nova tentativa em token vencido (401), limite (429) e falha do Spotify (5xx)."""
    for tentativa in range(3):
        r = requests.request(metodo, API + caminho, headers={"Authorization": "Bearer " + token(cid, renovar=tentativa > 0 and r.status_code == 401)}, timeout=10, **kw)
        if r.status_code not in (401, 429, 500, 502, 503): return r
        time.sleep(min(float(r.headers.get("Retry-After", 1)), 3))
    return r

def _dispositivo(cid):
    """Id do Spotify deste PC. Se o app estiver fechado, abre e espera ele aparecer."""
    def acha():
        ds = _api(cid, "GET", "/me/player/devices").json().get("devices", [])
        return next((d["id"] for d in ds if d["type"] == "Computer" and d["name"].lower() == os.environ.get("COMPUTERNAME", "").lower()), None) or next((d["id"] for d in ds if d["type"] == "Computer"), None)
    d = acha()
    if d: return d
    if time.time() - _ABRIU[0] > 20: _ABRIU[0] = time.time(); os.startfile("spotify:")  # o _acorda já pode ter aberto, lá no começo do pedido
    fim = _ABRIU[0] + 20
    while time.time() < fim:  # de 0,4 em 0,4 s: esperava 1 s inteiro entre uma olhada e outra
        time.sleep(0.4); d = acha()
        if d: return d

_ABRIU = [0.0]  # quando mandou abrir o Spotify pela última vez
def _acorda():
    """Pediu música e o Spotify está fechado: já manda abrir, enquanto procura a música. Antes a busca (2 a 4 s) e a abertura (4 a 6 s) eram uma depois da outra."""
    try:
        import psutil
        if time.time() - _ABRIU[0] < 20 or any((p.info["name"] or "").lower() == "spotify.exe" for p in psutil.process_iter(["name"])): return
        _ABRIU[0] = time.time(); os.startfile("spotify:")
    except Exception as e: print("[spotify] abrir antes:", type(e).__name__)

def _tocando(cid):
    r = _api(cid, "GET", "/me/player/currently-playing")
    return r.json().get("item") if r.status_code == 200 and r.content else None

def _erro(r):
    if r.status_code == 403: return "O Spotify recusou. Esse comando precisa de conta Premium."
    if r.status_code == 404: return "O Spotify não achou um aparelho tocando. Abre o Spotify e pede de novo."
    return None if r.ok else f"O Spotify deu erro {r.status_code}."

VARIANTE = re.compile(r"slowed|sped ?up|speed ?up|nightcore|reverb|\b8d\b|remix|karaok|instrumental|\bcover\b|lo-?fi|bass ?boost|tiktok", re.I)

def som(t):
    """Escrita "pelo som", pra comparar o que o reconhecimento escreveu com o nome da música: Kalica = Calica, Yasmin = Iasmin."""
    t = norm(t); t = re.sub(r"ph", "f", t); t = re.sub(r"k|qu(?=[ei])", "c", t); t = t.replace("y", "i").replace("w", "u").replace("z", "s").replace("ç", "s")
    t = re.sub(r"\bh", "", t); return re.sub(r"(\w)\1+", r"\1", t)

_LETRA = {"b": "be", "c": "ce", "d": "de", "f": "efe", "g": "ge", "j": "jota", "k": "ca", "l": "ele", "m": "eme", "n": "ene", "p": "pe",
          "q": "que", "r": "erre", "s": "esse", "t": "te", "v": "ve", "x": "xis", "z": "ze"}

def _artista_som(t):
    """Artista pelo som, sem o "MC"/"Menor" do funk e com as letras soletradas: o reconhecimento escreve "MC TT" ou "MCT" pra
    "MC Teteu", e no Spotify ele é "Menor Teteu" -> "tete", "te" e "teteu"."""
    t = re.sub(r"\bmc(?=[b-df-hj-np-tv-z]{1,3}\b)", "mc ", norm(t))  # "mct" -> "mc t"
    t = re.sub(r"^(?:mc|menor|mc menor)\s+", "", t)
    t = " ".join("".join(_LETRA.get(c, c) for c in w) if len(w) <= 3 and not re.search(r"[aeiouy]", w) else w for w in t.split())
    return som(t).strip()

def _mesmo_artista(dito, nome):
    """"mc tt" é "Menor Teteu"? Pelo som, ou o nome dele começa com o que foi soletrado. "21 savage e metro booming": vale qualquer um dos dois."""
    if re.search(r" (?:e|com|and|feat|ft) ", dito) and fuzz.ratio(som(dito), som(nome)) < 80:
        return any(_mesmo_artista(d, nome) for d in re.split(r" (?:e|com|and|feat|ft) ", dito) if d.strip())
    a, b = _artista_som(dito), _artista_som(nome)
    if not a or not b: return False
    return fuzz.ratio(a, b) >= 80 or (len(a) >= 2 and b.replace(" ", "").startswith(a.replace(" ", ""))) or a in b.split()

def _mesmo_nome(a, b):
    """Nome da música pelo som, com e sem espaço ("jingobel" ~ "jingle bell")."""
    x, y = som(a), som(b)
    return max(fuzz.ratio(x, y), fuzz.ratio(x.replace(" ", ""), y.replace(" ", "")))

def _nota_faixa(q, i):
    """Quanto a faixa bate com o pedido: nome (e artista) parecido + popularidade. Versão slowed/remix/cover só se foi pedida."""
    t = som(i["name"]); art = " ".join(som(a["name"]) for a in i.get("artists", [])); qs = som(q)  # pelo som: "kalica" não ganha de "Calica" só pela letra
    n = max(fuzz.token_set_ratio(qs, t), fuzz.token_set_ratio(qs, f"{t} {art}"))
    pediu, tem = VARIANTE.search(q), VARIANTE.search(i["name"])
    if len(i["name"]) > 60: n -= 25  # título com a letra inteira dentro: é upload de fã, não a música
    if tem and not pediu: n -= 40
    elif pediu and tem and pediu.group().lower() in i["name"].lower(): n += 30  # pediu "slowed" e esta é a slowed
    return n + 0.3 * (i.get("popularity") or 0)

def _buscar(cid, busca, tipo, dito=None):
    """Melhor resultado: nas suas playlists primeiro, depois na busca do Spotify (que já ordena por popularidade)."""
    if tipo == "curtidas": return {"uri": f"spotify:user:{_api(cid, 'GET', '/me').json()['id']}:collection", "name": "suas músicas curtidas"}
    if tipo == "playlist":
        # nota pelas palavras que IMPORTAM ("black sabbath"), não por "melhores"/"musicas": senão "melhores do Black Sabbath" virava "João Gomes - As Melhores"
        chave = som(re.sub(rf"\b(?:{GENERICAS})\b", " ", norm(busca))).strip() or som(busca)
        nota = lambda p: fuzz.token_set_ratio(chave, som(re.sub(rf"\b(?:{GENERICAS})\b", " ", norm(p["name"]))))
        minhas = [p for p in _api(cid, "GET", "/me/playlists", params={"limit": 50}).json().get("items", []) if p]
        melhor = max(minhas, key=nota, default=None)
        if melhor and nota(melhor) >= 85: return melhor
        achadas = [p for p in _procura(cid, busca, "playlist") if p]
        boa = max(achadas, key=nota, default=None)
        if boa and nota(boa) >= 75: return boa
        m = re.search(r"\bd[aeo]s? (.+)$", norm(busca))  # "melhores do black sabbat": nenhuma playlist bate -> as mais famosas do artista
        alvo = m.group(1) if m else chave; art = _procura(cid, alvo, "artist")
        art = [a for a in art if _mesmo_artista(alvo, a["name"]) or fuzz.ratio(som(alvo), som(norm(a["name"]))) >= 80]  # "mct" não é Tate McRae
        return art[0] if art else (boa or None)
    if numeros_en(norm(busca)) != norm(busca): busca = numeros_en(norm(busca))
    itens = _procura(cid, busca, tipo)
    if tipo != "track" or not itens: return itens[0] if itens else None
    q = norm(busca); titulo = lambda i: norm(re.split(r" - | \(", i["name"])[0])
    if dito and norm(dito) != q:  # "toca Ai Calica": o "ai" saiu da busca; procura também como foi dito e fica com o que bate pelo som
        ditos = _procura(cid, dito, tipo); uris = {i["uri"] for i in itens}
        itens = ditos + [i for i in itens if i["uri"] not in {d["uri"] for d in ditos}]
        exato = [i for i in itens if som(titulo(i)) == som(dito)]
        if exato: return max(exato, key=lambda i: _nota_faixa(q, i))
        if ditos and fuzz.ratio(som(dito), som(titulo(ditos[0]))) >= 90 and not VARIANTE.search(ditos[0]["name"]):
            return ditos[0]  # "a calica" (o reconhecimento comeu o "i"): o 1º do Spotify pro que foi dito é quase igual ("Ai Calica")
    exatos = [i for i in itens if som(titulo(i)) == som(q)]  # "ai calica": prefere quem se chama exatamente assim (a original antes da slowed)
    if exatos: return max(exatos, key=lambda i: _nota_faixa(q, i))
    m = re.match(r"(.+) (?:de|do|da|dos|das) (.+)$", q)  # "ai calica de jhow": música + artista
    if m:
        nome, art = m.groups(); bate_art = lambda i: any(art in norm(a["name"]) or fuzz.ratio(art, norm(a["name"])) >= 85 or _mesmo_artista(art, a["name"]) for a in i["artists"])
        for i in _procura(cid, f'track:"{nome}" artist:"{art}"', "track") + itens:
            if _mesmo_nome(nome, titulo(i)) >= 80 and bate_art(i) and len(i["name"]) <= 60: return i
    comeca = [i for i in itens if titulo(i).startswith(q)]
    return max(comeca or itens, key=lambda i: _nota_faixa(q, i))  # antes: o 1º da lista, que às vezes era uma versão slowed de artista desconhecido

_UNI = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
_DEZ = {"twenty": 20, "twin": 20, "twen": 20, "twan": 20, "tuan": 20, "tuin": 20, "tween": 20, "tuenti": 20, "tuenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60}
_SO_COM_UNIDADE = ("twin", "twen", "twan", "tuan", "tuin", "tween")  # sozinhas são palavras ("twin peaks"); só viram 20 antes de "one", "two"...
def numeros_en(t):
    """Número falado em inglês vira algarismo: "twin one savage" (21 Savage mal ouvido) -> "21 savage", "fifty cent" -> "50 cent"."""
    def n(m):
        d, u = m.group(1), m.group(2)
        if d in _SO_COM_UNIDADE and not u: return m.group(0)  # "twin" sozinho é palavra
        return str(_DEZ[d] + (_UNI[u] if u else 0))
    return re.sub(rf"\b({'|'.join(_DEZ)})(?:[ -]({'|'.join(_UNI)}))?\b", n, t)

def _bate_de(busca, it, titulo):
    """"X de ARTISTA": a faixa achada se chama X e é desse artista?"""
    m = re.match(r"(.+) (?:de|do|da|dos|das|by) (.+)$", numeros_en(norm(busca)))
    if not m: return False
    nome, art = m.groups()
    return _mesmo_nome(nome, norm(titulo)) >= 80 and any(fuzz.ratio(som(art), som(norm(a["name"]))) >= 80 or art in norm(a["name"]) or _mesmo_artista(art, a["name"]) for a in it.get("artists", []))

def _por_artista(cid, busca, dito=None):
    """"X de ARTISTA" quando a busca normal não bateu: o que vem depois do "de" é um artista de verdade?"""
    for alvo in dict.fromkeys(numeros_en(norm(x)) for x in (dito, busca) if x):
        m = re.match(r"(.+) (?:de|do|da|dos|das|by) (.+)$", alvo)
        achou = m and _musica_do_artista(cid, *m.groups())
        if achou: return achou
    return None

def _musica_do_artista(cid, nome, art):
    """"a lote de 21 savage": acha o artista primeiro e, nas músicas dele, a que mais soa como o nome pedido."""
    artistas = [a for a in _procura(cid, art, "artist")[:3] if fuzz.ratio(som(art), som(norm(a["name"]))) >= 80 or _mesmo_artista(art, a["name"])]
    if not artistas: return None
    a = artistas[0]; nomes = {nome, re.sub(r"^(?:a|o|the) ", "", nome)}
    qs = (f'{nome} artist:"{a["name"]}"', f'artist:"{a["name"]}"'); [_procura_ja(cid, q, "track") for q in qs]
    itens = [i for q in qs for i in _procura(cid, q, "track") if any(x["id"] == a["id"] for x in i["artists"])]
    titulo = lambda i: norm(re.split(r" - | \(", i["name"])[0])
    nota = lambda i: max(fuzz.ratio(som(x), som(titulo(i))) for x in nomes)
    boa = max(itens, key=lambda i: (nota(i), -bool(VARIANTE.search(i["name"]))), default=None)
    if boa and nota(boa) >= 70: boa = dict(boa); boa["_certo"] = True; return boa  # bateu artista + nome parecido: não troca por playlist de tema
    return None

GENERICAS = r"as|os|a|o|de|do|da|dos|das|melhores|maiores|sucessos|hits|top|musicas|musica|playlist|classicos|mais|tocadas|ouvidas|so|pra|para|e"

_BUSCAS = {}  # (q, tipo) -> (quando, Future): a mesma busca no mesmo pedido não vai duas vezes pro Spotify
_POOL = None
def _procura_ja(cid, q, tipo):
    """Começa a busca em segundo plano (várias ao mesmo tempo); _procura pega o resultado."""
    global _POOL
    import concurrent.futures as cf
    if _POOL is None: _POOL = cf.ThreadPoolExecutor(6)
    k = (q, tipo); v = _BUSCAS.get(k)
    if v and time.time() - v[0] < 60: return v[1]
    if len(_BUSCAS) > 200: _BUSCAS.clear()
    def vai():
        r = _api(cid, "GET", "/search", params={"q": q, "type": tipo, "limit": 10}); r.raise_for_status()  # sem market: vale o país da conta
        return [i for i in r.json()[tipo + "s"]["items"] if i]
    f = _POOL.submit(vai); _BUSCAS[k] = (time.time(), f); return f

def _procura(cid, q, tipo):
    try: return _procura_ja(cid, q, tipo).result(15)
    except Exception: _BUSCAS.pop((q, tipo), None); raise

def _adianta(cid, busca, tipo, dito=None):
    """Dispara juntas as buscas que o pedido pode precisar ("X de ARTISTA": a música, o artista, a música do artista)."""
    if tipo != "track" or not busca: return
    for q in dict.fromkeys(x for b in (busca, dito) if b for x in (b, numeros_en(norm(b)))):
        _procura_ja(cid, q, "track")
        m = re.match(r"(.+) (?:de|do|da|dos|das|by) (.+)$", q)
        if m: _procura_ja(cid, m.group(2), "artist"); _procura_ja(cid, f'track:"{m.group(1)}" artist:"{m.group(2)}"', "track")

SEM_PREMIUM = False  # vira True no primeiro "precisa de Premium": daí em diante vai direto pelo app do PC

def _no_app(uri):
    """Sem Premium: abre a música no Spotify do PC (no computador a conta grátis escolhe qualquer música) e espera tocar.
    O Spotify pula pra frente ao abrir o link; o foco volta pra janela que estava na frente (ex.: o jogo). Devolve True se tocou."""
    import asyncio, ctypes, acoes
    u32 = ctypes.windll.user32; antes = u32.GetForegroundWindow()
    os.startfile(uri)
    async def tocando():
        sess = await acoes._sessao()
        return sess is not None and int(sess.get_playback_info().playback_status) == 4
    ok = False
    for _ in range(16):
        time.sleep(0.5)
        try: ok = acoes.midia_do_windows(tocando)
        except Exception: ok = False
        if ok: break
    import psutil
    def e_spotify(h):
        pid = ctypes.c_ulong(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        try: return psutil.Process(pid.value).name().lower() == "spotify.exe"
        except psutil.Error: return False
    fim = time.time() + 2.5  # o Spotify se puxa pra frente de novo logo depois de começar a tocar: vigia um pouco e devolve sempre
    while antes and time.time() < fim:
        h = u32.GetForegroundWindow()
        if h != antes and e_spotify(h):
            u32.SetForegroundWindow(antes)
            if u32.GetForegroundWindow() != antes: u32.ShowWindow(h, 6)  # o Windows nem sempre deixa devolver o foco: minimizar devolve pra janela de trás
        time.sleep(0.1)
    return ok

def _retomar_sem_premium():
    import asyncio, acoes
    async def go():
        sess = await acoes._sessao()
        if not sess: os.startfile("spotify:"); return False
        await sess.try_play_async(); return True
    return acoes.midia_do_windows(go)

CAPA = {"pronta": threading.Event(), "dados": None, "item": None}  # capa da última música/álbum pedido (a ilha mostra na resposta)

def _baixa_capa(it):
    """Baixa a capa (o Spotify manda o link junto com a busca) em segundo plano, enquanto a música começa."""
    CAPA["dados"] = None; CAPA["item"] = it; CAPA["pronta"].clear()
    imgs = (it.get("album") or {}).get("images") or it.get("images") or []
    url = next((i["url"] for i in sorted(imgs, key=lambda i: i.get("width") or 0) if (i.get("width") or 0) >= 128), imgs[0]["url"] if imgs else None)
    def baixa():
        try: CAPA["dados"] = requests.get(url, timeout=3).content if url else None
        except Exception: CAPA["dados"] = None
        CAPA["pronta"].set()
    threading.Thread(target=baixa, daemon=True).start()

_PLAYLISTS = [0.0, []]
def _minha_playlist(cid, busca, parcial=False):
    """Playlist da própria pessoa com esse nome (pelo som): ganha de música/artista com nome parecido.
    parcial: vale também se o pedido for PARTE do nome ("negões" numa playlist de 3 palavras)."""
    try:
        if time.time() - _PLAYLISTS[0] > 600:
            _PLAYLISTS[:] = [time.time(), [p for p in _api(cid, "GET", "/me/playlists", params={"limit": 50}).json().get("items", []) if p]]
        q = som(busca); limpo = lambda x: som(re.sub(rf"\b(?:{GENERICAS})\b", " ", norm(x))).strip(); ql = limpo(busca)
        for p in _PLAYLISTS[1]:
            n = som(p.get("name", ""))
            if n and (n == q or (len(q) >= 4 and fuzz.ratio(n, q) >= 90)): return p
        if parcial and len(ql) >= 4:
            boas = [p for p in _PLAYLISTS[1] if fuzz.token_set_ratio(ql, limpo(p.get("name", ""))) >= 95]
            if boas: return boas[0]
    except Exception as e: print("[spotify] playlists:", repr(e))
    return None

def _aleatoria(cid):
    """"Toca uma música aleatória": sorteia uma das suas curtidas, começa por ela e liga o aleatório (as próximas também saem sorteadas)."""
    global SEM_PREMIUM
    import random
    if ARQ.exists() and "user-library-read" not in json.loads(ARQ.read_text()).get("scope", ""):
        print("[spotify] pedindo permissão pra ler as curtidas (uma vez só)")
        try: login(cid)
        except Exception as e: print("[spotify] autorização:", repr(e)); return "Pra sortear das suas curtidas, o Spotify precisa da sua autorização. Abri a página: aceita lá e pede de novo."
    r = _api(cid, "GET", "/me/tracks", params={"limit": 1})
    if r.status_code == 403: return "O Spotify não deixou ler as suas curtidas. Pede de novo e aceita a autorização na página que abrir."
    total = (r.json() or {}).get("total") or 0
    if not total: return tocar("top brasil", "playlist", cid)  # sem curtidas: uma playlist popular
    it = None
    for _ in range(3):
        itens = _api(cid, "GET", "/me/tracks", params={"limit": 1, "offset": random.randrange(total)}).json().get("items") or []
        it = (itens[0] or {}).get("track") if itens else None
        if it and it.get("uri", "").startswith("spotify:track:"): break
    if not it: return tocar("", "curtidas", cid)
    _baixa_capa(it); nome = f"{it['name']}, de {it['artists'][0]['name']}"
    d = _dispositivo(cid)
    if not d: return "O Spotify demorou pra abrir. Pede de novo."
    if not SEM_PREMIUM:
        _api(cid, "PUT", "/me/player/shuffle", params={"state": "true", "device_id": d})
        colecao = f"spotify:user:{_api(cid, 'GET', '/me').json()['id']}:collection"
        r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}, json={"context_uri": colecao, "offset": {"uri": it["uri"]}})
        if r.status_code != 403:
            if not r.ok: r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}, json={"uris": [it["uri"]]})  # sem contexto: pelo menos a sorteada
            return _erro(r) or f"Tocando {nome}, sorteada das suas curtidas."
        SEM_PREMIUM = True; print("[spotify] conta sem Premium: tocando pelo app do PC")
    return f"Tocando {nome}, sorteada das suas curtidas." if _no_app(it["uri"]) else f"Abri {nome} no Spotify. Dá o play nele."

def capa(espera=1.0):
    """Bytes da capa do último pedido (ou None), esperando no máximo `espera` segundos."""
    return CAPA["dados"] if CAPA["pronta"].wait(espera) else None

def _curtidas(cid, do_zero):
    """Toca as curtidas. do_zero: da 1ª (a curtida mais recente), em ordem, com o aleatório desligado. Mostra a capa do que começou."""
    uri = f"spotify:user:{_api(cid, 'GET', '/me').json()['id']}:collection"; d = _dispositivo(cid)
    if not d: return "O Spotify demorou pra abrir. Pede de novo."
    corpo = {"context_uri": uri}; it = None
    if do_zero:
        r = _api(cid, "GET", "/me/tracks", params={"limit": 1})
        it = ((r.json().get("items") or [{}])[0] or {}).get("track") if r.ok else None
        _api(cid, "PUT", "/me/player/shuffle", params={"state": "false", "device_id": d})
        corpo.update({"offset": {"uri": it["uri"]}, "position_ms": 0} if it else {"position_ms": 0})
    r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}, json=corpo)
    if r.status_code == 403: return None  # sem Premium: segue pelo caminho de sempre
    if not r.ok and do_zero and it: r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}, json={"context_uri": uri})
    if not r.ok: return _erro(r)
    if not it:  # qual começou? (pra capa e o nome na ilha)
        for _ in range(3):
            time.sleep(0.35); it = _tocando(cid)
            if it: break
    if it: _baixa_capa(it)
    return "Suas curtidas, do começo." if do_zero else "Tocando suas músicas curtidas."

def tocar(busca, tipo, cid, dito=None, do_zero=False):
    global SEM_PREMIUM
    CAPA["dados"] = CAPA["item"] = None; CAPA["pronta"].set()  # pedido novo: nada da música anterior
    if not cid:
        if tipo == "curtidas": os.startfile("spotify:collection:tracks"); return "Abri suas curtidas no Spotify. Pra eu dar o play sozinho falta configurar o client id."
        if tipo == "retomar": os.startfile("spotify:"); return "Abri o Spotify. Pra eu dar o play sozinho falta configurar o client id."
        if tipo == "aleatoria": os.startfile("spotify:collection:tracks"); return "Abri suas curtidas no Spotify. Liga o aleatório e dá o play; pra eu sortear sozinho falta configurar o client id."
        os.startfile("spotify:search:" + urllib.parse.quote(busca)); return "Abri a busca no Spotify. Pra eu dar o play sozinho falta configurar o client id."
    threading.Thread(target=_acorda, daemon=True).start()
    if tipo == "aleatoria": return _aleatoria(cid)
    if tipo == "curtidas" and not SEM_PREMIUM:
        r = _curtidas(cid, do_zero)
        if r: return r
    if tipo == "retomar":  # "toca spotify", "bota um som": continua de onde parou; sem nada pra continuar, toca as curtidas
        d = _dispositivo(cid)
        if not d: return "O Spotify demorou pra abrir. Pede de novo."
        r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}) if not SEM_PREMIUM else None  # tenta continuar o que estava tocando, mesmo com o Spotify parado há tempo
        if r is None or r.status_code == 403:
            SEM_PREMIUM = True; return "" if _retomar_sem_premium() else "Abri o Spotify. Dá o play nele e eu cuido do resto."
        if r.ok:
            time.sleep(0.8); estado = _api(cid, "GET", "/me/player")
            it = estado.json().get("item") if estado.status_code == 200 and estado.content else None
            if it:  # diz o que está tocando e mostra a capa, como nos outros pedidos
                _baixa_capa(it); quem = (it.get("artists") or [{}])[0].get("name") or (it.get("show") or {}).get("name")
                return f"Tocando {it['name']}, de {quem}." if quem else f"Tocando {it['name']}."
        return tocar("", "curtidas", cid)
    if tipo in ("artista_atual", "album_atual"):  # "toca mais desse artista", "toca o álbum dessa música"
        atual = _tocando(cid)
        if not atual: return "Não tem nada tocando no Spotify pra eu saber de quem é."
        it = atual["artists"][0] if tipo == "artista_atual" else atual["album"]; tipo = "artist" if tipo == "artista_atual" else "album"
    else:
        _adianta(cid, busca, tipo, dito)  # as buscas no Spotify já vão saindo enquanto confere as suas playlists
        it = _minha_playlist(cid, busca, parcial=tipo in ("artist", "playlist")) if busca and tipo in ("track", "artist", "album", "playlist") else None
        if not it:
            _adianta(cid, busca, tipo, dito)
            it = _buscar(cid, busca, tipo, dito)
            titulo = (it or {}).get("name", "").split(" - ")[0].split(" (")[0]
            if it and tipo == "track" and _bate_de(busca, it, titulo): it = dict(it); it["_certo"] = True  # "numb de linkin park" achou Numb do Linkin Park: está certo
            if busca and tipo == "track" and not (it or {}).get("_certo") and (not it or fuzz.ratio(som(busca), som(titulo)) < 80):
                it = _por_artista(cid, busca, dito) or it  # "a lote de twin one savage": a música "A Lot" do 21 Savage
            if busca and tipo in ("track", "artist") and not (it or {}).get("_certo") and (not it or fuzz.ratio(som(busca), som(titulo)) < 80):
                # nenhuma música/artista com esse nome ("músicas de negões"): é um TEMA -> playlist sua, senão a playlist que mais bate
                it = _minha_playlist(cid, busca, parcial=True) or _buscar(cid, busca, "playlist") or it
    if not it: return f"Não achei {busca} no Spotify."
    _baixa_capa(it)
    tipo = it.get("type") or tipo  # "playlist de melhores do X" sem playlist boa vira o artista X
    d = _dispositivo(cid)
    if not d: return "O Spotify demorou pra abrir. Pede de novo."
    curto = it["name"].split(" - ")[0] if len(it["name"]) > 40 else it["name"]  # nunca ler a letra que vem no título
    nome = curto + (f", de {it['artists'][0]['name']}" if tipo == "track" else "") if tipo != "artist" else f"as mais tocadas de {it['name']}"
    if not SEM_PREMIUM:
        if do_zero and tipo in ("playlist", "album"): _api(cid, "PUT", "/me/player/shuffle", params={"state": "false", "device_id": d})
        r = _api(cid, "PUT", "/me/player/play", params={"device_id": d}, json={"uris": [it["uri"]]} if tipo == "track" else {"context_uri": it["uri"], **({"offset": {"position": 0}, "position_ms": 0} if do_zero else {})})
        if r.status_code != 403: return _erro(r) or f"Tocando {nome}."
        SEM_PREMIUM = True; print("[spotify] conta sem Premium: tocando pelo app do PC")
    uri = it["uri"]
    try:  # pelo link, só música toca sozinha (álbum e artista só abrem a página): toca a 1ª do álbum / a mais tocada do artista
        if tipo == "album": uri = _api(cid, "GET", f"/albums/{it['id']}/tracks", params={"limit": 1}).json()["items"][0]["uri"]
        elif tipo == "artist": uri = _api(cid, "GET", f"/artists/{it['id']}/top-tracks").json()["tracks"][0]["uri"]
    except (KeyError, IndexError, ValueError): pass
    return f"Tocando {nome}." if _no_app(uri) else f"Abri {nome} no Spotify. Dá o play nele."

def volume(cid, valor=None, delta=None):
    """Mexe no slider do próprio Spotify (não no mixer do Windows)."""
    estado = _api(cid, "GET", "/me/player")
    if estado.status_code != 200 or not estado.content: return None  # nada ativo: quem chamou usa o mixer do Windows
    atual = (estado.json().get("device") or {}).get("volume_percent")
    if atual is None: return None
    novo = max(0, min(100, round(valor if valor is not None else atual + delta)))
    return _erro(_api(cid, "PUT", "/me/player/volume", params={"volume_percent": novo})) or f"Spotify em {novo}."

def controle(cmd, busca, cid):
    """fila, aleatorio, sem_aleatorio, repetir, sem_repetir, curtir."""
    if not cid: return "Pra isso falta configurar o client id do Spotify."
    tipos = {"tocar": "track", "play": "track", "musica": "track", "track": "track", "playlist": "playlist", "artista": "artist", "artist": "artist", "album": "album"}
    if cmd in tipos and busca: return tocar(busca, tipos[cmd], cid)  # a IA às vezes manda "tocar a playlist X" por aqui
    if cmd == "fila":
        it = _buscar(cid, busca, "track")
        if not it: return f"Não achei {busca} no Spotify."
        return _erro(_api(cid, "POST", "/me/player/queue", params={"uri": it["uri"]})) or f"{it['name']} entrou na fila."
    if cmd in ("aleatorio", "sem_aleatorio"):
        return _erro(_api(cid, "PUT", "/me/player/shuffle", params={"state": "true" if cmd == "aleatorio" else "false"})) or ("Modo aleatório ligado." if cmd == "aleatorio" else "Modo aleatório desligado.")
    if cmd in ("repetir", "repetir_tudo", "sem_repetir"):
        estado = {"repetir": "track", "repetir_tudo": "context", "sem_repetir": "off"}[cmd]
        return _erro(_api(cid, "PUT", "/me/player/repeat", params={"state": estado})) or {"track": "Repetindo essa música.", "context": "Repetindo a playlist.", "off": "Repetição desligada."}[estado]
    if cmd in ("curtir", "descurtir"):
        item = _tocando(cid)
        if not item: return "Não tem nada tocando no Spotify."
        r = _api(cid, "PUT" if cmd == "curtir" else "DELETE", "/me/library", params={"uris": item["uri"]})
        return _erro(r) or (f"Curti {item['name']}." if cmd == "curtir" else f"Tirei {item['name']} das curtidas.")
    if cmd in ("inicio", "pular_segundos"):
        r = _api(cid, "GET", "/me/player")
        if r.status_code != 200 or not r.content: return "Não tem nada tocando no Spotify."
        pos = 0 if cmd == "inicio" else max(0, r.json().get("progress_ms", 0) + int(float(busca or 0) * 1000))
        return _erro(_api(cid, "PUT", "/me/player/seek", params={"position_ms": pos})) or ""
    return "Não conheço esse comando do Spotify."
