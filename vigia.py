"""O Jarvis vigiando ele mesmo. Cada problema que ele percebe vira um sinal (telemetria.sinal), só de quem autorizou, e chega como issue:
travou (e em que linha), demorou (e por causa de quê), gastou demais (e qual parte), entendeu errado, microfone, fechou sozinho.
Aqui ficam as contas; quem chama é o jarvis.py. Nada aqui conserta nem muda o que o Jarvis faz: só olha."""
import collections, json, os, pathlib, re, sys, threading, time, traceback

# ---------- entendeu errado ----------
_COISA_DO_PC = re.compile(r"\b(?:windows|computador|pc|janelas?|abas?|call|microfone|mic|mudo|ar condicionado|timer|alarme|lembrete|prints?|pasta|arquivos?|reuniao|volume|brilho|clipe|monitor|teclado|mouse|discord|whatsapp|chrome|steam|jarvis|launcher|ilha|download\w*)\b")
_VERBO_DE_MUSICA = re.compile(r"^(?:(?:pode|quero|queria|deixa eu) )?(?:toc|ouv|escut|reproduz|play)")
_PONTA = re.compile(r"^(?:(?:em|no|na|pra|para|com|que|e|ou|se)\b(?! \w+ \w+)|de novo$)|\b(?:em|no|na|pra|para|com|de|do|da|que|e|ou|o|a|um|uma)$|^\d+$")
_ENROLA = re.compile(r"\b(?:pra mim|por favor|voce pode|vc pode|eu quero|quero que|queria|jarvis|pesquis\w*|procur\w*|no google|me diz|me fala|sabe me dizer)\b")
OQUE = {"spotify": "Mandou pro Spotify algo que não é música", "pesquisa": "Pesquisa não tirou a pergunta da frase", "abrir": "Tentou abrir algo que não existe", "cidade": "Clima de uma cidade que não faz sentido", "recado": "Recado com nome ou texto trocado"}

def suspeita(frase, cmds, norm):
    """A frase virou uma ação que quase com certeza está errada? Devolve (tipo, o que saiu) ou None. Na dúvida, None."""
    f = norm(frase)
    for a, g in cmds or []:
        if a == "tocar" and g.get("busca"):
            b = norm(g["busca"])
            if _PONTA.search(b) or (_COISA_DO_PC.search(b) and not _VERBO_DE_MUSICA.match(f)): return "spotify", f'procurou a música "{b}"'
        elif a == "pesquisar":
            b = norm(g.get("texto") or "")
            if not b or _PONTA.search(b) or _ENROLA.search(b) or len(b.split()) > 16: return "pesquisa", f'pesquisou "{b}"'
        elif a == "abrir":
            b = norm(g.get("nome") or "")
            if len(b.split()) > 5 or re.match(r"(?:que|se|quando|como|porque)\b", b): return "abrir", f'tentou abrir "{b}"'
        elif a == "clima" and len(norm(g.get("cidade") or "").split()) > 4: return "cidade", f'cidade "{norm(g["cidade"])}"'
        elif a == "mensagem" and (len(norm(g.get("nome") or "").split()) > 3 or re.match(r"(?:que|dizendo|falando)\b", norm(g.get("nome") or ""))): return "recado", f'pra "{norm(g["nome"])}"'
    return None

# ---------- a pessoa sofrendo ----------
PODE_REPETIR = {"volume", "midia", "spotify", "ar", "atalho", "tecla", "janela", "hora", "parar", "print", "digitar", "discord", "relato"}  # repetir isso é normal ("mais alto", "próxima")
DESFAZ = re.compile(r"(?:cancela|nao|para|pare|volta|desfaz|fecha(?: isso| essa janela)?|esquece|sai disso|tira isso)(?: (?:isso|jarvis|ai))*")

class Insatisfeito:
    """Pediu a mesma coisa de novo em menos de 45 s, ou desfez em menos de 10 s: provavelmente não saiu como queria."""
    def __init__(s): s.ult = None
    def passa(s, frase, cmds, norm, t):
        from rapidfuzz import fuzz
        f = norm(frase); a = cmds[0][0] if cmds else ""; u, s.ult = s.ult, (f, a, t)
        if not u or not u[1]: return None
        if t - u[2] < 10 and u[1] not in ("parar", "relogio", "dormir") and DESFAZ.fullmatch(f): return "desfez", u[1]
        if t - u[2] < 45 and a == u[1] and a not in PODE_REPETIR and fuzz.ratio(f, u[0]) >= 85: return "repetiu", a
        return None

class Contador:
    """Aconteceu `vezes` em `janela` segundos? True uma vez, depois recomeça."""
    def __init__(s, vezes, janela): s.vezes, s.janela, s.q = vezes, janela, collections.deque()
    def soma(s, t):
        s.q.append(t)
        while s.q and t - s.q[0] > s.janela: s.q.popleft()
        if len(s.q) >= s.vezes: s.q.clear(); return True
        return False

# ---------- lentidão, com a causa ----------
FASES = {"ouvir": "o reconhecimento da fala", "entender": "as regras de entender o pedido", "ia": "a IA pensando", "agir": "a ação em si", "voz": "gerar a voz da resposta"}
LENTO = 8.0  # s, do fim da fala até a resposta

class Pedido:
    """O cronômetro de um pedido: quanto cada fase levou até ele responder."""
    def __init__(s): s.zera()
    def zera(s): s.ini, s.f, s.acao = 0.0, {}, ""
    def comeca(s, ouvir=0.0): s.zera(); s.ini = time.time() - ouvir; s.f["ouvir"] = ouvir
    def soma(s, fase, seg):
        if s.ini: s.f[fase] = s.f.get(fase, 0.0) + max(0.0, seg)
    def fecha(s):
        """(total, fases) uma vez por pedido; None se já fechou."""
        if not s.ini: return None
        r = (time.time() - s.ini, dict(s.f)); s.ini = 0.0; return r

def causa_lenta(total, fases, pc, meu, onde_ia="cpu"):
    """Por que demorou, em português. pc e meu: % do processador do PC inteiro e só do Jarvis."""
    if pc >= 90 and meu < pc * 0.4: return "pc", f"o PC estava no limite: {pc:.0f}% de processador, e só {meu:.0f}% era do Jarvis"
    if not fases: return "?", "sem medida"
    k = max(fases, key=fases.get); onde = {"cpu": ", rodando no processador", "gpu": ", rodando na placa"}.get(onde_ia, "") if k == "ia" else ""
    if fases[k] < total * 0.4: return "soma", "nenhuma parte sozinha: foi a soma de todas"
    return k, f"{FASES[k]}{onde} ({fases[k]:.1f} s de {total:.1f} s)"

# ---------- recursos ----------
MEUS = {}  # pid -> parte, de quem o Jarvis liga e não dá pra reconhecer pelo nome (as ferramentas do chat)
def parte(nome, cmd, pai="Jarvis"):
    """De quem é este processo filho. None: é um programa que o Jarvis só abriu (Spotify, navegador, jogo) e a memória é dele, não do Jarvis.
    Sem isto, abrir o chat ou um jogo por voz virava "Memória vazando" e "RAM alta". Quem nasce da janela do chat, da IA ou de um programa de fora segue o pai."""
    n, c = (nome or "").lower(), (cmd or "").lower()
    if pai in (None, "IA local", "janela do chat", "ferramentas do chat"): return pai
    if "ollama" in n or "llama" in n: return "IA local"
    if (n == "jarvis-launcher.exe" and re.search(r"/(?:chat|rapido)\b", c)) or (n == "msedge.exe" and "--app=http://127.0.0.1" in c): return "janela do chat"
    if not n.startswith("python"): return None
    return "voz da placa" if "voz_placa" in c else "ouvido e voz leve" if "spawn_main" in c or "multiprocessing" in c else "ajudantes"

class Recursos:
    """RAM, processador e placa do Jarvis inteiro. `le()` devolve {parte: (bytes, segundos de CPU)}; tudo mais é conta, testável sem processo nenhum."""
    RAM, VAZA, CPU = 4.0, 0.5, 20  # GB no total; GB a mais só no processo principal; % do PC inteiro sem ninguém pedir nada
    def __init__(s, nucleos): s.n = max(1, nucleos); s.antes = None; s.base = None; s.alta = s.quente = s.placa = 0
    def passa(s, partes, t, parado, jogo, vram, modo, ia_fica=False):
        """parado: segundos desde o último pedido. vram: GB da placa com a IA do Jarvis. ia_fica: a IA está na RAM de propósito (sobra RAM). Devolve a lista de (nome, detalhe, causa, números)."""
        r = []; conta = {k: b for k, (b, _) in partes.items() if not (ia_fica and k == "IA local")}; tot = sum(conta.values()) / 1e9; cada = " · ".join(f"{k} {b / 1e9:.1f} GB" for k, (b, _) in sorted(partes.items(), key=lambda x: -x[1][0])); maior = max(conta, key=conta.get) if conta else "?"  # a culpa sai do que entrou na conta: a IA que fica na RAM de propósito não é a causa
        s.alta = s.alta + 1 if tot > s.RAM else 0
        if s.alta == 3: r.append(("RAM alta", f"mais de {s.RAM:.0f} GB por 10 minutos, {'com' if jogo else 'sem'} jogo", f"quem mais segura é: {maior}", {"RAM": f"{tot:.1f} GB", "Por parte": cada, "Modo": modo}))
        eu = partes.get("Jarvis", (0, 0))[0] / 1e9
        if s.base is None and parado > 60: s.base = eu
        elif s.base is not None and eu > s.base + s.VAZA: r.append(("Memória vazando", "o processo principal só cresce", "o Jarvis (fora a IA e a voz)", {"Quando abriu": f"{s.base:.2f} GB", "Agora": f"{eu:.2f} GB"})); s.base = eu
        cpu = {k: c for k, (_, c) in partes.items()}
        if s.antes and t > s.antes[0]:
            uso = {k: max(0.0, c - s.antes[1].get(k, c)) / (t - s.antes[0]) / s.n * 100 for k, c in cpu.items()}; soma = sum(uso.values())
            s.quente = s.quente + 1 if soma > s.CPU and parado > 180 else 0
            if s.quente == 2: q = max(uso, key=uso.get); r.append(("Processador alto parado", "gastando sem ninguém ter pedido nada", f"{q} usando {uso[q]:.0f}% do PC inteiro", {"Processador": f"{soma:.0f}%", "Por parte": " · ".join(f"{k} {v:.0f}%" for k, v in uso.items()), "Sem pedido há": f"{parado / 60:.0f} min"}))
        s.antes = (t, cpu)
        errado = vram > 0.3 and (modo == "cpu" or (modo == "misto" and jogo)); s.placa = s.placa + 1 if errado else 0
        if s.placa == 2: r.append(("Placa de vídeo ocupada sem dever", "modo só processador" if modo == "cpu" else "a IA continuou na placa com jogo aberto", "a IA local não saiu da placa", {"Memória da placa": f"{vram:.1f} GB", "Modo": modo}))
        return r

# ---------- travou ----------
class Pulsos:
    """Cada parte que não pode parar (o laço que ouve, a ilha) bate o ponto. Parou de bater: diz qual, há quanto tempo e em que linha do código está."""
    def __init__(s): s.p = {}; s.visto = time.time()
    def registra(s, nome, limite): s.p[nome] = {"t": time.time(), "lim": limite, "id": threading.get_ident(), "avisou": False}
    def bate(s, nome):
        x = s.p.get(nome)
        if x: x["t"] = time.time(); x["avisou"] = False
    def tira(s, nome): s.p.pop(nome, None)
    def confere(s, agora=None):
        """[(nome, segundos parado, onde)]. Se o próprio vigia ficou parado, o PC dormiu: recomeça a contar em vez de acusar todo mundo."""
        agora = agora or time.time(); dormiu = agora - s.visto > 30; s.visto = agora; r = []
        for n, x in list(s.p.items()):
            if dormiu: x["t"] = agora
            elif agora - x["t"] > x["lim"] and not x["avisou"]: x["avisou"] = True; r.append((n, agora - x["t"], onde_esta(x["id"])))
        return r

def onde_esta(tid, maximo=5):
    """Onde essa thread está agora: "ouvir (ouvir.py:453) < escutar (jarvis.py:378)". Só nome de função e linha."""
    f = sys._current_frames().get(tid)
    if f is None: return "a thread não existe mais"
    aqui = pathlib.Path(__file__).parent; ps = traceback.extract_stack(f); nossos = [p for p in ps if pathlib.Path(p.filename).parent == aqui] or ps[-1:]
    return " < ".join(f"{p.name} ({pathlib.Path(p.filename).name}:{p.lineno})" for p in reversed(nossos[-maximo:]))

# ---------- fechou sozinho ----------
class Sessao:
    """Um arquivo existe enquanto o Jarvis está aberto. Achou ele ao abrir, sem o PC ter reiniciado: da última vez ele morreu sem se despedir."""
    def __init__(s, arq): s.arq = pathlib.Path(arq)
    def abre(s, versao, ligou_em, agora=None):
        agora = agora or time.time(); r = None
        try:
            d = json.loads(s.arq.read_text("utf-8"))
            if d["ini"] > ligou_em and d.get("pid") != os.getpid(): r = {"versao": d.get("versao", "?"), "min": max(0, (d.get("vivo", d["ini"]) - d["ini"]) / 60), "fazendo": d.get("fazendo", "")}
        except (OSError, ValueError, KeyError, TypeError): pass
        s.d = {"ini": agora, "vivo": agora, "pid": os.getpid(), "versao": versao, "fazendo": ""}; s._salva(); return r
    def _salva(s):
        try: s.arq.write_text(json.dumps(s.d), "utf-8")
        except OSError: pass
    def vivo(s, fazendo=""): s.d.update(vivo=time.time(), fazendo=fazendo); s._salva()
    def fecha(s):
        try: s.arq.unlink()
        except OSError: pass

# ---------- quem junta tudo ----------
def so_dele(p):
    """RAM que só este processo segura (a que voltaria pro PC se ele fechasse). O número comum conta de novo o que é dividido com o Windows e com os outros processos."""
    import psutil
    try: return p.memory_full_info().uss
    except (psutil.Error, OSError, AttributeError): return p.memory_info().rss
def le_processos():
    """{parte: (bytes, segundos de CPU)} do Jarvis inteiro. "Jarvis" é só o processo principal: é nele que se procura vazamento."""
    import psutil
    r = {}; eu = psutil.Process(); de = {eu.pid: "Jarvis"}
    for p in [eu, *eu.children(recursive=True)]:  # o pai sempre vem antes do filho
        try:
            if p.pid != eu.pid: de[p.pid] = MEUS.get(p.pid) or parte(p.name(), " ".join(p.cmdline()), de.get(p.ppid()))
            k = de[p.pid]
            if k: t = p.cpu_times(); b, c = r.get(k, (0, 0.0)); r[k] = (b + so_dele(p), c + t.user + t.system)
        except psutil.Error: pass
    return r

class Vigia:
    """sinal(nome, detalhe, area=, causa=, frase=, numeros=): manda pra telemetria (que só envia com autorização).
    situacao(): {"modo", "jogo", "vram"} do momento. Qualquer erro aqui dentro é engolido: vigiar nunca pode atrapalhar o Jarvis."""
    A_CADA = 5; RECURSOS = 300
    def __init__(s, sinal, norm, situacao=lambda: {}, sessao=None, le=le_processos):
        s.sinal, s.norm, s.situacao, s.sessao, s.le = sinal, norm, situacao, sessao, le
        s.pulsos, s.pedido, s.insat, s.nada, s.atoa = Pulsos(), Pedido(), Insatisfeito(), Contador(3, 300), Contador(40, 3600)
        s.ultimo = time.time(); s.vazio = 0.0; s.mic_avisou = False; s.pc = s.meu = 0.0; s.antes = None; s.recursos = Recursos(os.cpu_count() or 1); s.fazendo = ""
    def _seguro(f):
        def g(s, *a, **k):
            try: return f(s, *a, **k)
            except Exception as e: print("[vigia]", repr(e))
        return g
    @_seguro
    def comeca(s, ouvir=0.0): s.ultimo = time.time(); s.pedido.comeca(ouvir); s.fazendo = "atendendo um pedido"
    @_seguro
    def entendeu(s, frase, cmds, seg=0.0):
        s.pedido.soma("entender", seg); s.pedido.acao = cmds[0][0] if cmds else "pergunta"
        r = suspeita(frase, cmds, s.norm)
        if r: s.sinal(OQUE[r[0]], "", area="entendeu errado", causa=r[1], frase=frase)
        i = s.insat.passa(frase, cmds, s.norm, time.time())
        if i: s.sinal("Precisou pedir duas vezes" if i[0] == "repetiu" else "Desfez logo depois de pedir", f"ação: {i[1]}", area="insatisfeito", causa="provavelmente não saiu como a pessoa queria", frase=frase)
    @_seguro
    def respondeu(s, onde_ia="cpu", partes=None):
        """partes: onde a IA gastou o tempo dela ({"Carregar a IA": "2.1 s"...}), pra issue dizer o que atacar."""
        r = s.pedido.fecha(); s.fazendo = ""
        if not r or r[0] < LENTO: return
        k, porque = causa_lenta(r[0], r[1], s.pc, s.meu, onde_ia); sit = s.situacao()
        s.sinal("Resposta demorou", f"culpa: {'PC no limite' if k == 'pc' else FASES.get(k, 'várias partes')}", area="lento", causa=porque, numeros={"Total": f"{r[0]:.1f} s", **{FASES[a][0].upper() + FASES[a][1:]: f"{v:.1f} s" for a, v in r[1].items() if v >= 0.1}, **((partes or {}) if r[1].get("ia") else {}), "Processador do PC": f"{s.pc:.0f}%", "Só do Jarvis": f"{s.meu:.0f}%", "Pedido": s.pedido.acao, "Modo": sit.get("modo", "?"), "Jogo aberto": "sim" if sit.get("jogo") else "não"})
    @_seguro
    def nao_ouviu(s):
        if s.nada.soma(time.time()): s.sinal("Acordou e não ouviu nada", "3 vezes em 5 minutos", area="microfone", causa="microfone baixo, longe, ou ele acordou à toa")
    @_seguro
    def disparou_a_toa(s):
        if s.atoa.soma(time.time()): s.sinal("Acorda à toa", "40 disparos sem ninguém chamar em 1 hora", area="microfone", causa="o detector de \"Jarvis\" confunde o som do ambiente")
    @_seguro
    def microfone(s, chegou):
        """Chamado a cada segundo sem som (chegou = False) e a cada bloco que chega (True)."""
        if chegou: s.vazio = 0.0; s.mic_avisou = False; return
        s.vazio = s.vazio or time.time()
        if time.time() - s.vazio > 15 and not s.mic_avisou: s.mic_avisou = True; s.sinal("Microfone parou", "o Windows parou de mandar som pro Jarvis", area="microfone", causa="microfone desconectado, em uso exclusivo por outro programa ou driver travado")
    def microfone_voltou(s):
        """Reabriu sozinho: se já tinha avisado que caiu, conta que voltou (a issue mostra que o conserto funcionou)."""
        if s.mic_avisou: s.sinal("Microfone voltou sozinho", "o Jarvis reabriu o microfone", area="microfone", causa="reabriu depois de parar")
        s.vazio = 0.0; s.mic_avisou = False
    @_seguro
    def passa(s, agora=None):
        """Uma volta do vigia (a cada 5 s)."""
        agora = agora or time.time()
        for nome, parado, onde in s.pulsos.confere(agora): s.sinal("Travou", nome, area="travou", causa=f"parado em {onde}", numeros={"Parado há": f"{parado:.0f} s", "Fazendo": s.fazendo or "esperando", "Processador do PC": f"{s.pc:.0f}%"})
    @_seguro
    def mede(s, agora=None):
        """O processador do PC e o do Jarvis neste momento (a cada 10 s): é o que diz de quem é a culpa da lentidão."""
        import psutil
        agora = agora or time.time(); s.pc = psutil.cpu_percent(None); p = s.le(); cpu = sum(c for _, c in p.values())
        if s.antes and agora > s.antes[0]: s.meu = max(0.0, cpu - s.antes[1]) / (agora - s.antes[0]) / (os.cpu_count() or 1) * 100
        s.antes = (agora, cpu); return p
    @_seguro
    def gasto(s, agora=None, partes=None):
        """RAM, processador e placa (a cada 5 min)."""
        agora = agora or time.time(); sit = s.situacao()
        for nome, det, causa, nums in s.recursos.passa(partes or s.le(), agora, agora - s.ultimo, sit.get("jogo", False), sit.get("vram", 0.0), sit.get("modo", "misto"), sit.get("ia_fica", False)): s.sinal(nome, det, area="consumo", causa=causa, numeros=nums)
    def roda(s, sair):
        n = 0
        while not sair.wait(s.A_CADA):
            n += 1; s.passa()
            if n % 2 == 0: s.mede()
            if n % 12 == 0 and s.sessao: s.sessao.vivo(s.fazendo)
            if n % (s.RECURSOS // s.A_CADA) == 0: s.gasto()
