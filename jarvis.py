"""Jarvis: fala "Ei Jarvis" e o comando. Modo texto, sem microfone: python jarvis.py --texto"""
import ctypes, datetime, json, pathlib, queue, re, subprocess, sys, threading, time
import psutil
import caminhos
from versao import VERSAO
AQUI, DADOS = caminhos.CODIGO, caminhos.DADOS; CFG = caminhos.config()
TEXTO = "--texto" in sys.argv; CALIBRAR = "--calibrar" in sys.argv or "--calibrar-json" in sys.argv; CALIBRAR_JSON = "--calibrar-json" in sys.argv
SEM_JANELA = sys.stdout is None or "--sem-janela" in sys.argv  # aberto pelo pythonw (atalho Jarvis): sem console, só a ilha
if SEM_JANELA:  # o que ia pro cmd vai pro jarvis.log (zera quando passa de 2 MB)
    LOG = DADOS / "jarvis.log"
    sys.stdout = sys.stderr = open(LOG, "w" if LOG.exists() and LOG.stat().st_size > 2_000_000 else "a", encoding="utf-8", buffering=1)
    if __name__ == "__main__": print(f"\n===== {time.strftime('%d/%m %H:%M:%S')} Jarvis abrindo =====")  # o processo de voz também carrega este arquivo: não é o Jarvis reabrindo
import os, ouvir; ouvir.ambiente_da_voz(CFG)  # o processo de voz herda isso
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)  # o jogo sempre ganha a disputa pela CPU
import abertura, acoes, agente, captura, cerebro, chat_jarvis, clipe, lugar, nome_usuario, pesquisa, relogio, resumo_dia, tela, notas, relato, transferencia, diario, sensores, mensagem, spike, telemetria, vigia
from comandos import interpretar, nivel, norm, tira_wake
import comandos

fila, trava, voz, ilha, nucleo = queue.Queue(), threading.RLock(), None, None, None
CONTEXTO = {"acao": None, "args": {}}
# Interromper: o pedido roda numa thread; chamar "Ei Jarvis" no meio (ou "esquece", "para de falar") muda a GERAÇÃO,
# e tudo da geração velha (fala, ações, resposta da IA que ainda vai chegar) é descartado.
GERACAO = [0]; _local = threading.local(); PEDIDO = [None]; FALANDO = threading.Event(); CONFIRMANDO = threading.Event(); SAIDA = [None]
def _valido(): return getattr(_local, "gen", GERACAO[0]) == GERACAO[0]
def interromper(motivo):
    """Para a fala na hora e descarta o que estava pensando/fazendo (a IA em segundo plano do agente continua: só "cancela" para ela)."""
    GERACAO[0] += 1
    try:
        import sounddevice as sd; sd.stop()
    except Exception: pass
    print(f"[interrompi] {motivo}")  # o que está sendo feito agora: a ilha escolhe o ícone da resposta por isso

class _Telas:
    """Manda cada aviso (ouvindo, nível do mic, resposta, erro...) pra ilha E pro núcleo, cada um usa o que quiser."""
    def __init__(s, *alvos): s.alvos = [a for a in alvos if a]
    def __getattr__(s, nome):
        def chama(*a, **k):
            for x in s.alvos:
                f = getattr(x, nome, None)
                if f:
                    try: f(*a, **k)
                    except Exception as e: print(f"[tela] {nome}: {e!r}")
        return chama

# ---------- cartões dos apps na ilha (ilha_apps) ----------
def _som_agora():
    """O que o Windows diz que o Spotify está tocando. None se não for o Spotify."""
    try: i = acoes.musica_info()
    except Exception: return None
    return i if i and "spotify" in i.get("fonte", "") and not i.get("sem_nome") else None
def _com_capa(dados):
    """{"capa", "cor"} prontos pra ilha a partir dos bytes da capa."""
    import icones, ilha_apps
    img = icones.de_bytes(dados, 160) if dados else None
    return {"capa": icones.arredonda(img, 160 * 0.12), "cor": ilha_apps.cor_da_capa(img)} if img is not None else {"capa": None, "cor": None}
def _campos_do_som(i): return {"titulo": i["titulo"], "artista": i.get("artista") or "", "pos": i.get("pos") or 0, "fim": i.get("fim") or 0, "tocando": bool(i.get("tocando")), "quando": time.time(), **_com_capa(i.get("capa"))}
def info_som(d):
    """Com o cartão aberto, 1x por segundo: só devolve o que mudou (trocou de música, pausou, a pessoa pulou um pedaço)."""
    i = _som_agora()
    if not i or d.get("fase"): return None
    if i["titulo"] != d.get("titulo"):
        if i["titulo"] == d.get("antes") and time.time() - d.get("aberto", 0) < 4: return None  # o Windows ainda não viu a troca
        return {**_campos_do_som(i), "curtiu": d.get("curtiu") if d.get("rotulo") else None, "vol": d.get("vol")}
    agora = (d.get("pos") or 0) + (time.time() - d.get("quando", 0) if d.get("tocando") else 0); m = {}
    if bool(i.get("tocando")) != bool(d.get("tocando")) and time.time() - d.get("aberto", 0) > 1.5: m["tocando"] = bool(i.get("tocando"))
    if i.get("fim") and (m or abs((i.get("pos") or 0) - agora) > 6 or not d.get("fim")): m.update(pos=i.get("pos") or 0, fim=i["fim"], quando=time.time())
    if d.get("capa") is None and i.get("capa"): m.update(_com_capa(i["capa"]))
    return m or None

def _cartao(acao, args, r, antes):
    """("som"|"call", dados) se a resposta desse comando merece o cartão do app; None = resposta comum. antes: a música que tocava."""
    if str(r or "").startswith(ERRO + ("Abri ", "Falta", "Não ")): return None
    if acao == "discord": import discord_local; return ("call", dict(discord_local.CARTAO)) if discord_local.CARTAO else None
    if acao == "tocar" and CFG.get("spotify_client_id"):
        import spotify
        capa = spotify.capa(1.2); it = spotify.CAPA["item"] or {}; cur = args.get("tipo") == "curtidas"; base = {"aberto": time.time(), "antes": antes, "curtiu": True if cur else None, "rotulo": "Das suas curtidas" if cur else None}
        if it.get("type") == "track" or (it and cur): return "som", {**base, "titulo": it["name"], "artista": ", ".join(a["name"] for a in it.get("artists", [])[:2]), "pos": 0, "fim": (it.get("duration_ms") or 0) / 1000, "tocando": True, "quando": time.time(), **_com_capa(capa)}
        if it: return "som", {**base, "titulo": it.get("name") or "", "artista": {"playlist": "Playlist", "album": "Álbum", "artist": "Mais tocadas"}.get(it.get("type"), ""), "tocando": True, "quando": time.time(), **_com_capa(capa)}
    spot = acao == "volume" and "spotify" in norm(str(args.get("app") or "")); v = re.search(r"\bem (\d+)", str(r or ""))
    if not (spot and v) and not (acao == "spotify" and args.get("cmd") in ("curtir", "descurtir", "inicio", "pular_segundos", "aleatorio", "sem_aleatorio")) and acao not in ("midia", "tocando_agora") and acao != "tocar": return None
    troca = acao == "midia" and args.get("cmd") in ("proxima", "anterior"); i = _som_agora()
    if troca:  # espera o Windows ver a música nova (senão mostrava a velha)
        for _ in range(12):
            if i and i["titulo"] != antes: break
            time.sleep(0.12); i = _som_agora()
    if not i: return None
    d = {**_campos_do_som(i), "aberto": time.time(), "antes": antes if troca else None}
    if acao == "midia" and args.get("cmd") in ("pausar", "tocar"): d["tocando"] = args["cmd"] == "tocar"
    if spot: d["vol"] = int(v.group(1))
    if acao == "spotify" and args.get("cmd") in ("curtir", "descurtir"): d["curtiu"] = args["cmd"] == "curtir"
    if acao == "spotify" and args.get("cmd") == "inicio": d["pos"] = 0
    return "som", d

def _icone_clima(texto):
    """Ícone e número do clima. "Sem chuva prevista" e chance baixa não são chuva; amanhã mostra a máxima."""
    t = re.sub(r"sem chuva\w*|\bcom ([1-4]?\d) por cento de chance de chuva", " ", norm(texto)); m = re.search(r"maxima de (\d+)", t) if t.startswith(("amanha", "depois de amanha")) else re.search(r"(\d+) graus", t)
    ic = "tempestade" if re.search(r"trovo|tempestade", t) else "chuva" if re.search(r"chuv|garoa|chuvisco", t) else "sol_nuvem" if "parcial" in t else "nuvem" if re.search(r"nublad|encoberto|nuvens|nevoa|neblina", t) else "sol"
    return {"icone": ic, "grande": f"{m.group(1)}°" if m else None}

PORTA = [None]  # abertura.Porta: a ilha vira um portão enquanto o programa abre
def _porta(acao, args, r, antes):
    """O cartão de abrir (luz da cor do ícone, só escancara quando a janela aparece) e o de fechar."""
    import icones, ilha_abrir
    if acao == "abrir":
        app, acoes.ULTIMO_APP, nome = acoes.ULTIMO_APP, None, acoes.ULTIMO_NOME
        if not app or not antes or not re.match(r"Abrindo|O .+ já está aberto", str(r)): return
    else:
        m = re.fullmatch(r"(?:Fechando|Finalizei) (.+)\.", str(r)); a = acoes.acha_app(norm(m.group(1))) if m else None
        if not a: return
        nome, app = a[0], a[1]
    try: img = icones.do_app(app, 128)
    except Exception: img = None
    c = {"nome": nome, "img": img, "cor": ilha_abrir.cor_do_icone(img), "quando": time.time()}
    if acao == "fechar": CONTEXTO["cartao"] = ("abrir", {**c, "fase": "fechado", "e": nome, "d": "Fechado"}); PORTA[0].vez += 1; threading.Timer(2.6, lambda: ilha and ilha.fecha_clipe(0)).start(); return
    if "já está aberto" in str(r): PORTA[0].vez += 1; CONTEXTO["cartao"] = ("abrir", {**c, "fase": "ja", "e": nome, "d": "Já aberto", "ss": "Já estava aberto"}); return
    CONTEXTO["cartao"] = ("abrir", {**c, "fase": "abrindo", "e": "Abrindo", "d": nome})
    PORTA[0].comeca(c, *antes, riot=acoes._jogo_riot(nome), jogo="://" in app, espera=True)

def _detalhes(texto):
    """Ícone, imagem (ícone real do app) e número em destaque pra resposta na ilha."""
    acao, args = CONTEXTO["acao"], CONTEXTO["args"] or {}; t = norm(texto); grande = None
    m = re.search(r"(\d+(?:[.,]5)?) graus", texto)
    if acao == "clima":
        return _icone_clima(texto)
    if acao == "ar":
        cmd, val = args.get("cmd"), args.get("valor")
        ic = {"HEAT": "sol", "FAN": "vento", "AIR_DRY": "gota"}.get(val, "power" if cmd in ("ligar", "desligar") else "relogio" if cmd and ("_em" in cmd or "_as" in cmd or "timer" in cmd) else "vento" if cmd and cmd.startswith("vento") else "floco")
        return {"icone": ic, "grande": f"{m.group(1)}°" if m and cmd in ("temp", "mais", "menos", "status") else None}
    if acao == "abrir":
        try:
            import icones
            img = icones.do_app(acoes.ULTIMO_APP, 64) if acoes.ULTIMO_APP and str(args.get("nome", "")).lower()[:3] in texto.lower() else None
        except Exception: img = None
        acoes.ULTIMO_APP = None
        return {"img": img, "icone": "janela"}
    if acao in ("tocar", "spotify", "tocando_agora", "midia") and re.match(r"(?:tocando|isso [eé]|essa [eé]|t[aá] tocando)", t):
        dados = None
        try:
            import spotify, icones
            if acao in ("tocar", "spotify"): dados = spotify.capa(1.2)
            if not dados and acao == "tocando_agora":  # música reconhecida pelo som: a capa vem do reconhecimento
                import reconhecer
                u = reconhecer.ULTIMA
                if u.get("titulo") and norm(u["titulo"])[:12] in t:
                    if u.get("capa") is None and u.get("capa_url"): u["capa"] = reconhecer.capa(u["capa_url"]) or b""
                    dados = u.get("capa") or None
            if not dados:  # sem a capa da busca: a que o Windows mostra, se for a música da resposta
                info = acoes.musica_info() or {}
                if info.get("capa") and info.get("titulo") and norm(info["titulo"])[:12] in t: dados = info["capa"]
            img = icones.de_bytes(dados, 96) if dados else None
            if img is not None: print("[ilha] capa da música mostrada"); return {"img": icones.arredonda(img, 96 * 0.18), "capa": True}
        except Exception as e: print("[ilha] capa:", repr(e))
        print("[ilha] sem capa: mostrei o ícone de música")
        return {"icone": "nota"}
    if acao == "volume":
        v = re.search(r"(\d+)", texto); return {"icone": "falante", "grande": f"{v.group(1)}%" if v else None}
    if acao == "reuniao": return {"icone": "alerta" if t.startswith(("abri", "reuniao criada, mas")) else "camera"}
    if acao == "sensor_alerta": return {"icone": "alerta"}
    if acao == "atalho":
        return {"icone": "gravar" if re.search(r"clip|grav|replay", norm(str(args.get("nome", "")) + " " + t)) else "teclado"}
    return {"icone": {"tocar": "nota", "spotify": "nota", "midia": "nota", "tocando_agora": "nota", "mudo": "falante", "lembrete": "relogio", "relogio": "relogio", "diario": "relogio", "nota": "teclado", "ditado": "teclado", "mensagem": "teclado", "area": "check", "arquivo": "janela", "sensor": "estrela", "spike": "alerta", "hora": "relogio", "data": "relogio",
                      "print": "camera", "pesquisar": "globo", "site": "globo", "youtube": "play", "fechar": "x", "desligar": "power", "reiniciar": "power", "bloquear": "power",
                      "agente": "estrela", "nucleo": "estrela", "dormir": "lua", "cotacao": "globo"}.get(acao, "check")}

def muta_call(ligar):
    """Muta/desmuta a call (tecla do Discord) e avisa na ilha enquanto ela está mutada."""
    acoes.mudo_chamada(ligar)
    if ilha: ilha.mudo(bool(ligar and CFG.get("mutar_chamada", True) and CFG.get("mutar_chamada_teclas")))
ERRO = ("Deu erro", "Deu ruim", "Não consegui", "O Spotify recusou", "O Spotify deu erro", "O Spotify demorou", "Não achei", "Não tem nada", "Não conheço", "Não entendi")

def texto_da_ilha(t, grande):
    """O número grande já está na ilha ("20°"): tira ele do texto pra não repetir. A voz continua falando a frase inteira.
    "Liguei o ar e deixei em 20 graus." -> "Liguei o ar."; "Volume em 30." -> "Volume"; "Agora faz 24 graus, chuva fraca. ..." -> "Chuva fraca. ..." """
    if not grande: return t
    m = re.match(r"\d+(?:[.,]\d+)?", str(grande))
    if not m: return t
    v = float(m.group().replace(",", ".")); n = rf"{int(v)}(?:[.,]5| e meio)" if v != int(v) else str(int(v))
    s = re.sub(rf"^Agora((?: em [^,]+?)?) faz {n} graus, (\w)", lambda x: x.group(2).upper(), t, count=1)
    if s == t: s = re.sub(rf"(?:,\s*|\s+)(?:e\s+)?(?:deixei\s+|fica\s+|ficou\s+|est[aá]\s+)?(?:em|a|com|no|pra)\s+{n}(?:\s*graus|\s*%|\s+por cento)?(?=[\s.,!?]|$)", "", t, count=1)
    s = re.sub(r"\s+([.,!?])", r"\1", s).strip().lstrip(",").strip()
    if len(s.rstrip(".").split()) == 1: s = s.rstrip(".")  # sobrou só "Volume": vira rótulo do número
    return s or t

def _cartao_msg(**d):
    """O cartão da mensagem: aparece enquanto escreve, fica na tela esperando o "sim" e termina em enviada ou cancelada."""
    if not ilha or not _valido(): return
    d["autor"] = nome_usuario.nome(CFG) or "Você"
    if d["fase"] == "escrevendo": ilha.cartao("msg", **d)
    else: CONTEXTO["cartao"] = ("msg", d)  # vai junto com a fala ("Mando?", "Mandei.")

def _mostra_cartao(cartao, t=""):
    ilha.cartao(cartao[0], **cartao[1]); CONTEXTO["tempo"] = 7
    if cartao[0] == "abrir" and PORTA[0]: PORTA[0].visto.set()  # agora sim dá pra mudar ou fechar esse cartão
    if cartao[1].get("fase") == "ja": ilha.atualiza("abrir", fase="aberto", quando=time.time()); ilha.fecha_clipe(2.6)
    if nucleo and t: nucleo.resposta(t)

PERGUNTOU = [""]  # a última fala foi uma pergunta que ninguém respondeu ainda: o microfone tem que abrir
def falar(t):
    if not t or not _valido(): return  # pedido interrompido: a resposta dele não é falada
    if IA_INI[0]: VIGIA.pedido.soma("ia", time.time() - IA_INI[0]); IA_INI[0] = 0.0
    PERGUNTOU[0] = t if re.search(r"\?\s*$|Fala o nome\.$", t) else ""
    print("Jarvis:", t)
    if not t.startswith(("O que está copiado é:", "Antes você copiou:")): transferencia.ULTIMA_FALA[0] = t  # "copia o que você falou"
    if ilha:
        cartao = CONTEXTO.pop("cartao", None)
        if cartao: _mostra_cartao(cartao, t)
        elif t.startswith(ERRO): ilha.erro(t)
        else:
            try: d = _detalhes(t)
            except Exception as e: print("[ilha] detalhes:", repr(e)); d = {}
            ilha.resposta(texto_da_ilha(t, d.get("grande")), d.get("icone"), d.get("img"), d.get("grande"), d.get("capa", False))
    if TEXTO: VIGIA.respondeu(); return
    import sounddevice as sd
    import numpy as np
    with trava:  # gera a frase seguinte enquanto a atual toca: a fala começa logo, sem esperar o texto todo
        frases = [f for f in re.split(r"(?<=[.!?…])\s+", t.strip()) if f] or [t]
        t_voz = time.time(); prox = voz.audio(frases[0]); VIGIA.pedido.soma("voz", time.time() - t_voz); VIGIA.respondeu(cerebro.MEDIDA.get("onde", "cpu"), cerebro.medidas()); FALANDO.set()
        try:
          for i in range(len(frases)):
              a, prox = prox, None
              if not _valido(): break  # chamou "Ei Jarvis" no meio: para de falar
              if a:
                  sd.wait(); ultima = i == len(frases) - 1
                  if not _valido(): break
                  if nucleo: nucleo.fala(a[0], a[1])  # a esfera pulsa com o volume desta frase
                  sd.play(a[0] if ultima else np.concatenate([a[0], np.zeros(int(a[1] * 0.22), np.float32)]), a[1])  # respiro entre frases
              if i + 1 < len(frases) and _valido(): prox = voz.audio(frases[i + 1])
          if _valido(): sd.wait()
        finally: FALANDO.clear()
        esvaziar()

def falar_partes(partes):
    """Uma fala de vários assuntos (o "bom dia"): a ilha muda junto com cada um, e o próximo é preparado enquanto o atual toca."""
    dito = []
    def linhas():
        for texto, tela in partes:
            if not _valido(): return
            dito.append(texto); print("Jarvis:", texto)
            for i, f in enumerate([f for f in re.split(r"(?<=[.!?…])\s+", texto.strip()) if f]): yield f, (texto, tela) if i == 0 else None
    def mostra(x):
        if ilha and x: ilha.resposta(texto_da_ilha(x[0], x[1].get("grande")), x[1].get("icone"), None, x[1].get("grande"))
    if TEXTO:
        for _, x in linhas(): mostra(x)
    else:
        import sounddevice as sd, numpy as np
        with trava:
            it = linhas(); FALANDO.set()
            try:
                f = next(it, None); a = voz.audio(f[0]) if f else None
                while f and _valido():
                    mostra(f[1])
                    if a:
                        if nucleo: nucleo.fala(a[0], a[1])
                        sd.play(np.concatenate([a[0], np.zeros(int(a[1] * 0.2), np.float32)]), a[1])
                    f = next(it, None); a = voz.audio(f[0]) if f and _valido() else None
                    if _valido(): sd.wait()
            finally: FALANDO.clear()
            esvaziar()
    r = " ".join(dito); transferencia.ULTIMA_FALA[0] = r or transferencia.ULTIMA_FALA[0]; return r

def _bom_dia(tudo=False):
    def descreve(a): return relogio._descreve(a, True)
    def avisos():
        with relogio._T: return [dict(a) for a in relogio.AVISOS]
    def hora(): a = datetime.datetime.now(); return ("É " if a.hour in (0, 1, 12, 13) else "São ") + relogio.fala_hora(a.hour, a.minute) + "."
    return falar_partes(resumo_dia.partes(CFG, {"hora": hora, "data": acoes.data, "nome": lambda: nome_usuario.nome(CFG), "clima": acoes.clima, "icone_clima": _icone_clima, "avisos": avisos, "descreve": descreve,
                                                "dolar": lambda: acoes.FUNCOES["cotacao"]("USD"), "temps": sensores.temperaturas, "diario": lambda: diario.resumo("hoje", "pc")}, tudo))

def toque():
    """Três notas subindo, antes de falar o aviso do timer/alarme."""
    if TEXTO: return
    import numpy as np, sounddevice as sd
    sr = 24000; x = np.arange(int(sr * 0.16)) / sr; pausa = np.zeros(int(sr * 0.05), np.float32)
    notas = [np.concatenate([(0.22 * np.sin(2 * np.pi * f * x) * np.exp(-x * 9)).astype(np.float32), pausa]) for f in (784, 988, 1175)]
    sd.play(np.concatenate(notas * 2 + [np.zeros(int(sr * 0.1), np.float32)]), sr); sd.wait()

def aviso_relogio(texto):
    """O timer/alarme/lembrete venceu: som + fala, com o ícone de relógio na ilha."""
    with trava:
        CONTEXTO.update(acao="relogio", args={})
        try: toque()
        except Exception as e: print("[relogio] som:", repr(e))
        falar(texto)

FIM_DITADO = re.compile(r"(?:^|(?<=[.!?,])\s*)(?:pronto|terminei|acabou|fim do ditado|para de escrever|pode parar|chega)[.!]?\s*$", re.I)
def ditar(limite=600):
    """"Ei Jarvis, escreve": digita tudo que você falar, frase por frase, onde estiver o cursor, até "pronto". "Apaga isso" desfaz a última frase; "nova linha" pula linha."""
    if acoes.em_jogo(): falar("Tem jogo na tela, não digito por causa do anti-cheat."); return "jogo"
    falar("Pode falar, eu escrevo onde estiver o cursor. Pra terminar, diz pronto.")
    CONFIRMANDO.set(); escritas, vazios, fim = [], 0, time.time() + limite
    try:
        while time.time() < fim and _valido():
            if TEXTO: f = input("Ditado: ")
            else:
                esvaziar()
                if ilha: ilha.ouvindo()
                import numpy as np
                def ler():
                    b = bloco_do_mic()
                    if ilha: ilha.nivel(float(np.sqrt(np.mean((b.astype(np.float32) / 32768) ** 2))))
                    return b
                r = voz.ouvir(ler, max(1.0, CFG.get("segundos_silencio_fim_da_fala", 0.6) + 0.4), None, {"correcoes": None, "atalhos": None, "sim_nao": False, "cedo": False})
                f = r[0] if isinstance(r, list) else r
            f = (f or "").strip()
            if not f:
                vazios += 1
                if vazios >= 3: break  # uns 30 s calado: acabou
                continue
            vazios = 0; n = norm(f)
            if re.fullmatch(r"(?:apaga|apague|desfaz|desfaca|tira)(?: (?:isso|essa|a ultima(?: frase)?|o ultimo|o que eu falei))?", n):
                if escritas:
                    if acoes.em_jogo(): break
                    for _ in range(len(escritas.pop())): acoes.tecla("backspace")
                continue
            if re.fullmatch(r"(?:nova linha|pula (?:uma )?linha|proxima linha|novo paragrafo|paragrafo|enter)", n):
                if acoes.em_jogo(): break
                acoes.tecla("enter"); escritas.append(""); continue
            parar = FIM_DITADO.search(f)
            if parar: f = f[:parar.start()].strip().rstrip(",").strip()
            if f:
                if acoes.em_jogo(): falar("Entrou jogo na tela, parei de escrever."); return "jogo"
                txt = ("" if not escritas or escritas[-1] == "" else " ") + f
                acoes.digitar(txt); escritas.append(txt)
                if ilha: ilha.entendi(f)
            if parar: break
    finally: CONFIRMANDO.clear()
    n = len([e for e in escritas if e])
    r = f"Pronto, escrevi {n} frase{'s' if n != 1 else ''}." if n else "Não escrevi nada."
    falar(r); return r

def fala_spike(t, so_cache=False):
    """Modo spike: fala curta NA HORA, sem mexer na ilha (ela está mostrando o tempo). As frases ficam no cache de voz."""
    if TEXTO or not voz: print("[spike]", t); return
    try:
        a = voz.audio(t, guardar=True)
        if so_cache or not a: return
        import sounddevice as sd; print("[spike]", t); sd.play(a[0], a[1])
    except Exception as e: print("[spike] fala:", repr(e))

def _salva_modo_spike(v):
    global _versao, _visto
    caminhos.salvar_config(modo_spike=bool(v)); CFG["modo_spike"] = bool(v); _versao, _visto = None, 0; codigo_mudou()  # mudança nossa: não reinicia por isso

def _abre_launcher(*pagina):
    lanc = pathlib.Path(os.environ.get("JARVIS_LAUNCHER") or DADOS.parent / "Jarvis-Launcher.exe")
    if lanc.exists(): subprocess.Popen([str(lanc), *pagina], cwd=str(lanc.parent), creationflags=0x00000008 | 0x00000200)
    else: print("[bandeja] não achei o Jarvis-Launcher.exe")

SURDO = threading.Event()  # "Parar de ouvir" no menu do ícone: o microfone continua aberto, mas nada do que chega é olhado
_SURDO_EV = [None]
def _surdo(liga):
    import bandeja
    SURDO.set() if liga else SURDO.clear()
    if _SURDO_EV[0]: ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(_SURDO_EV[0])); _SURDO_EV[0] = None
    if liga: k = ctypes.WinDLL("kernel32"); k.CreateEventW.restype = ctypes.c_void_p; _SURDO_EV[0] = k.CreateEventW(None, True, False, "Local\\JarvisSurdo")  # o launcher olha isto pra não dizer "fale Ei Jarvis"
    print("[ouvir]", "parado pelo menu do ícone" if liga else "voltou a ouvir"); bandeja.estado("parado de ouvir" if liga else "ouvindo")

def _reinicia_pelo_menu():
    global _versao, _visto
    print("Reiniciando pelo menu do ícone."); _versao, _visto = -1.0, 0  # o laço principal vê e reinicia do jeito de sempre

def _sinaliza(nome):
    """Cutuca uma janela do Jarvis que escuta esse evento. Se ela não está aberta, o evento nem existe."""
    k = ctypes.WinDLL("kernel32"); k.OpenEventW.restype = ctypes.c_void_p; h = k.OpenEventW(0x0002, False, nome + os.environ.get("JARVIS_LAUNCHER_EVENTO", ""))
    if h: k.SetEvent(ctypes.c_void_p(h)); k.CloseHandle(ctypes.c_void_p(h))
    return bool(h)

def _fecha_pelo_menu():
    """"Fechar o Jarvis" fecha tudo: ele, a janela do launcher (com o chat) e a pergunta rápida."""
    print("Fechando pelo ícone da bandeja."); _sinaliza("Local\\JarvisLauncherFecha"); _sinaliza("Local\\JarvisRapido"); SAIR.set()

def _atalho_bonito(t): return "+".join(p.strip().capitalize() for p in str(t or "").split("+") if p.strip())

def itens_do_icone():
    """O menu do clique direito no ícone: o que abrir, como ele está agora, e o que fazer com ele."""
    import chat_servidor
    ia = "IA desligada" if CFG.get("cerebro") == "nenhum" else "IA: Claude" if CFG.get("cerebro") == "claude" else f"IA: {cerebro.nome_modelo(CFG)}, " + ("na placa de vídeo" if cerebro.usa_gpu(CFG) else "no processador")
    at = _atalho_bonito(CFG.get("chat_atalho", "ctrl+alt+j"))
    return [("Abrir o Jarvis", _abre_launcher), ("Abrir o chat", lambda: chat_jarvis._seguro(chat_servidor.abrir)), ("Acesso remoto (celular)", lambda: chat_jarvis._seguro(lambda: chat_servidor.abrir("remoto"))), ("Pergunta rápida" + (f"\t{at}" if at else ""), lambda: chat_jarvis._seguro(chat_jarvis.rapido)), None,
            ("Não estou ouvindo" if SURDO.is_set() else 'Ouvindo, fale "Ei Jarvis"', None), (ia, None), *([("Jogo aberto: a placa é dele", None)] if acoes.em_jogo() else []), None,
            ("Voltar a ouvir", lambda: _surdo(False)) if SURDO.is_set() else ("Parar de ouvir", lambda: _surdo(True)), ("Configurações", lambda: _abre_launcher("/config")), ("Contar um problema", lambda: _abre_launcher("/contar")), None,
            ("Reiniciar o Jarvis", _reinicia_pelo_menu), ("Fechar o Jarvis", _fecha_pelo_menu)]

def _salva_tempo_spike(medidas):
    global _versao, _visto
    caminhos.salvar_config(spike_medidas=list(medidas)); CFG["spike_medidas"] = list(medidas); _versao, _visto = None, 0; codigo_mudou()  # mudança nossa: não reinicia por isso

def aviso_temperatura(texto):
    with trava:
        CONTEXTO.update(acao="sensor_alerta", args={}); falar(texto)
    def recolhe():  # aviso que não veio de um pedido: ninguém mais manda a ilha sair, então ela sai sozinha depois da fala
        time.sleep(0.3)
        while FALANDO.is_set(): time.sleep(0.1)
        if ilha: ilha.ocioso(4)
    threading.Thread(target=recolhe, daemon=True).start()

MIC = [None]  # o microfone do laço que ouve (ouvir.Microfone)
def bloco_do_mic():
    """Um bloco de 80 ms. Antes era fila.get() sem limite: com o microfone caído no meio de um pedido, travava pra sempre.
    Agora tenta reabrir e, sem som, devolve silêncio: a gravação acaba sozinha como se a pessoa não tivesse falado."""
    import numpy as np
    try: return fila.get(timeout=1)
    except queue.Empty:
        if MIC[0] is not None: MIC[0].cuida(pode_reiniciar=False)  # no meio de um pedido pode estar falando: só fecha e abre de novo
        return np.zeros(1280, np.int16)
def esvaziar():
    while not fila.empty(): fila.get_nowait()
def bip(f=880):
    import numpy as np, sounddevice as sd
    sd.play(0.15 * np.sin(2 * np.pi * f * np.arange(1600) / 16000).astype("float32"), 16000)
def escutar(pre=None, confirmacao=False, espera=None, grava=None):
    if TEXTO: return input("Você: ")
    import numpy as np
    def ler():  # passa o áudio pro reconhecimento e o volume pras barrinhas da ilha
        b = bloco_do_mic(); ULT_LER[0] = time.time(); VIGIA.pulsos.bate("o laço que ouve")
        if grava is not None: grava.append(b)
        if ilha: ilha.nivel(float(np.sqrt(np.mean((b.astype(np.float32) / 32768) ** 2))))
        return b
    regras = {"correcoes": CFG.get("correcoes_de_fala"), "atalhos": captura.como_atalhos(CFG), "sim_nao": confirmacao, "cedo": CFG.get("terminar_cedo", True), "espera": espera}
    r = voz.ouvir(ler, CFG.get("segundos_silencio_fim_da_fala", 0.6), pre, regras)
    if not isinstance(r, list): return r
    sem, com = r[0], tira_wake(r[1])  # fica com a versão que a regra entende; empate: a sem áudio de antes
    for t in (sem, com, tira_wake(sem)):
        if t and interpretar(t, CFG["correcoes_de_fala"]): return t
    return sem or com

def perguntar(pergunta):
    """Pergunta em voz alta e devolve o que a pessoa respondeu, do jeito que foi falado ("" = nada)."""
    if not _valido(): return ""
    CONFIRMANDO.set()  # o laço principal para de ler o microfone: a resposta é toda desta pergunta
    try:
        falar(pergunta)
        if not TEXTO: esvaziar(); muta_call(True); bip()
        try: r = escutar(confirmacao=True) or ""
        finally: muta_call(False)  # a call não ouve o "sim"/"não"
    finally: CONFIRMANDO.clear(); PERGUNTOU[0] = ""
    print("Você:", r); return r

def confirmar(pergunta):
    if not _valido(): return False
    r = norm(perguntar(pergunta))
    return bool(re.search(r"\b(?:sim|confirm\w*|pode|manda|isso|claro|com certeza|vai)\b", r)) and not re.search(r"\b(?:nao|cancel\w*|para|deixa)\b", r)

def _contexto_tecnico():
    """Vai junto do relato: só a situação do programa, nada da pessoa."""
    import placa
    try: return f"{placa.modo(CFG)} · {'com' if placa.estado() else 'sem'} placa NVIDIA · {'jogo aberto' if acoes.em_jogo() or placa.jogo_aberto(CFG) else 'sem jogo'} · {_ram_gb():.1f} GB de RAM"
    except Exception: return ""

def _ram_gb():
    """RAM do Jarvis inteiro (ele, o ouvido, a voz e a IA que ele abriu)."""
    return sum(b for b, _ in vigia.le_processos().values()) / 1e9

def _vram_da_ia():
    """GB da placa ocupados pela IA que o Jarvis abriu."""
    try: import requests; return sum(m.get("size_vram") or 0 for m in requests.get(cerebro.OLLAMA + "/api/ps", timeout=1).json().get("models", [])) / 1e9
    except Exception: return 0.0

def _situacao():
    import placa
    return {"modo": placa.modo(CFG), "jogo": bool(acoes.em_jogo() or placa.jogo_aberto(CFG)), "vram": _vram_da_ia(), "ia_fica": cerebro.fica_de_proposito(CFG)}

def _avisa_ia(carregada):
    """O porquê da espera, na ilha, na hora: a primeira pergunta carrega a IA, e com o PC no talo tudo dela demora."""
    if not ilha: return
    cheio = VIGIA.pc >= 90
    if not carregada: ilha.pensando("Carregando a IA", "PC no limite: pode demorar bastante" if cheio else "a primeira pergunta demora mais")
    elif cheio: ilha.pensando("Pensando", "PC no limite: pode demorar")
cerebro.AVISA[0] = _avisa_ia

VIGIA = vigia.Vigia(lambda *a, **k: telemetria.sinal(*a, **k), norm, _situacao, vigia.Sessao(DADOS / "sessao.json"))
ULT_LER, IA_INI = [0.0], [0.0]  # quando chegou o último áudio da fala; quando a IA começou a pensar
FALHAS = ("Não consegui", "O Spotify recusou", "O Spotify deu erro", "O Spotify demorou", "O Discord não deixou")
def executar(acao, args, quieto=False):
    if not _valido(): return "interrompido"  # chamou de novo no meio: o pedido velho não faz mais nada
    if acao == "parar":  # "esquece", "para de falar", "deixa pra lá": o "Ei Jarvis" já cortou a fala; aqui para a IA que está executando
        r = "Alarme desligado." if relogio.silenciar() else ""
        if PORTA[0]: PORTA[0].cancela()
        if agente.ocupado(): agente.cancelar(); r = "Parei a IA."
        if r: falar(r)
        elif ilha: ilha.resposta("Beleza, parei.", "x")
        return r or "parei"
    if acao == "dormir":  # encerra só o Jarvis; o jarvis.bat fecha a janela (saída 4)
        if quieto: return "dormir só vale por regra"  # a IA não põe o Jarvis pra dormir sozinha
        falar(nome_usuario.na_frase("Indo dormir. Até mais.", nome_usuario.vez(CFG)))
        if voz: voz.desligar()
        if ilha: time.sleep(1.2)  # dá tempo da ilha mostrar
        sys.exit(4)
    if acao == "nucleo":  # esfera de rede neural na área de trabalho
        CONTEXTO.update(acao=acao, args=args)
        r = nucleo.abrir() if args.get("abrir", True) else nucleo.fechar()
        if not quieto: falar(r)
        return r
    if acao == "chat":  # a janela do chat (e "guarda na memória que...")
        if quieto: return "o chat só abre por pedido de voz"
        CONTEXTO.update(acao=acao, args=args); r = chat_jarvis.comando(**args)
        if r: falar(r)
        elif ilha: ilha.resposta("Feito")
        return r
    if acao == "atualizar_jarvis":  # abre o launcher no modo atualizar; ele fecha este Jarvis com segurança e abre de novo
        if quieto: return "atualizar só vale por regra"
        lanc = pathlib.Path(os.environ.get("JARVIS_LAUNCHER") or DADOS.parent / "Jarvis-Launcher.exe")
        if not lanc.exists(): falar("A atualização é feita pelo Jarvis-Launcher, e não achei ele aqui."); return "sem launcher"
        falar("Abrindo o atualizador."); subprocess.Popen([str(lanc), "/atualizar"], cwd=str(lanc.parent), creationflags=0x00000008); return ""
    if acao == "agente":  # a IA configurada executa a tarefa (plano -> confirmação por voz -> execução em segundo plano)
        if quieto: return "mandar a IA executar só vale por pedido de voz"
        return agente.fazer(args.get("tarefa", ""), args.get("ia", ""), CFG, falar, confirmar, lambda t: ilha.entendi(t) if ilha else None)
    if acao == "cancelar" and agente.ocupado():
        agente.cancelar(); falar("Parei a IA."); return "parei"
    if acao == "ditado":
        if quieto: return "ditado só vale por pedido de voz"
        return ditar()
    if acao == "relato":
        if quieto: return "contar um problema só vale por pedido de voz"
        CONTEXTO.update(acao=acao, args=args)
        r = relato.executa(args.get("texto", ""), args.get("tipo", "problema"), perguntar, confirmar, lambda t, c: telemetria.relato(t, c, "voz", _contexto_tecnico()))
        falar(r); return r
    if acao == "mensagem":
        if quieto: return "mensagem só vale por pedido de voz"  # a IA nunca manda mensagem sozinha
        CONTEXTO.update(acao=acao, args=args); quem = (args.get("app", "discord"), args.get("nome", ""), args.get("texto", ""))
        if not all(quem) and not acoes.em_jogo(): quem = mensagem.completa(*quem, perguntar)
        if not quem: falar("Beleza, não mandei nada."); return "desistiu"
        r = mensagem.enviar(*(quem[0] or "discord", *quem[1:]), confirmar, acoes.em_jogo, acoes.janelas, acoes.digitar, acoes.tecla, mostra=_cartao_msg)
        falar(r); return r
    if acao == "reuniao" and not quieto: CONTEXTO.update(acao=acao, args=args); falar("Criando a reunião.")  # leva uns segundos: avisa já, em vez de ficar calado
    if acao == "calcular":  # a IA monta a conta, aqui calcula com precisão e fala (mesmo vindo da IA: é a resposta)
        import conta
        r = conta.resolve(args.get("expressao", ""), PEDIDO_TEXTO[0])
        falar(r if not r[:1].isdigit() and not r.startswith("-") else f"Dá {r}.")
        return r
    if acao == "bom_dia":
        if quieto: return "o resumo do dia só vale por pedido de voz"
        CONTEXTO.update(acao=acao, args=args); return _bom_dia(bool(args.get("tudo")))
    if acao == "responder":
        if not quieto: falar(args.get("texto", ""))
        return args.get("texto", "")
    if acao == "pesquisar" and args.get("onde", "google") == "google" and not quieto and CFG.get("pesquisa_escondida", True) and pesquisa.escondida(norm(PEDIDO_TEXTO[0])):
        CONTEXTO.update(acao=acao, args=args); q = args.get("texto") or ""
        r = pesquisa.responde(q, CFG, lambda **d: ilha and _valido() and ilha.cartao("busca", **d)) if q else ""
        if not _valido(): return "interrompido"
        if r: CONTEXTO["cartao"] = ("busca", dict(pesquisa.CARTAO)); falar(r); return r
        if acoes.em_jogo(): cerebro.OFERTA.update(busca=q, quando=time.time()); falar("Não achei isso por trás. Quer que eu abra no navegador?"); return ""
    if acao == "atalho" and args.get("clipe") and not quieto:  # clipe, marcador e gravação: a ilha do app mostra o que está acontecendo
        CONTEXTO.update(acao=acao, args=args)
        if VIGIA_CLIPE[0]: VIGIA_CLIPE[0].fez(args["clipe"], da_voz=True)
        r = acoes.atalho(args.get("teclas", ""), args.get("nome", ""))
        if r: falar(r)
        elif not VIGIA_CLIPE[0] and ilha: ilha.resposta({"clipar": "Clipado", "marcar": "Marquei", "gravar": "Gravando", "parar": "Parei de gravar"}[args["clipe"]], "gravar")
        return r
    if acao == "gasto": g = cerebro.gasto(); r = f"Hoje foram {g['chamadas']} chamadas e {g['tokens']} tokens."
    elif acao not in acoes.FUNCOES: r = f"ação desconhecida: {acao}"
    else:
        CONTEXTO.update(acao=acao, args=args)
        p = acoes.pergunta_antes(acao, args, do_cerebro=quieto)
        if p:
            if acao == "powershell": print("\n>>> COMANDO:", args.get("comando"), "\n")
            if not confirmar(p): falar("Beleza, não fiz nada."); return "o usuário recusou"
        antes = None
        if ilha and acao in ("tocar", "midia"):
            antes = (_som_agora() or {}).get("titulo")
            if acao == "tocar" and not quieto and CFG.get("spotify_client_id"): ilha.cartao("som", fase="achando")
        porta = PORTA[0].antes() if PORTA[0] and acao == "abrir" and not quieto else None
        t_acao = time.time()
        try: r = _qual_musica() if acao == "tocando_agora" else acoes.FUNCOES[acao](**args)
        except Exception as e: print(f"[erro] {acao}: {e!r}"); telemetria.erro(e, f"ação {acao}"); r = f"Deu erro em {acao}."
        VIGIA.pedido.soma("agir", time.time() - t_acao)
    c = None
    if ilha and not quieto and acao in ("tocar", "spotify", "midia", "tocando_agora", "volume", "discord"):
        try: c = _cartao(acao, args, r, locals().get("antes"))
        except Exception as e: print("[ilha] cartão:", repr(e))
        if c and r: CONTEXTO["cartao"] = c
    if not quieto and isinstance(r, str) and r.startswith(FALHAS): telemetria.sinal("Ação falhou", f"{acao}: {next(f for f in FALHAS if r.startswith(f))}", area="falhou", causa="o programa ou serviço não aceitou o pedido")  # só o tipo, nunca o texto (tem nome de música, de pessoa...)
    if ilha and not quieto and acao == "spike" and str(r).startswith("Modo spike"): d, f = spike.CFG["spike_defuse"], spike.CFG["spike_folga"]; CONTEXTO["cartao"] = ("armar", {"fase": "ligou" if "desligado" not in r else "desligou", "inteiro": d + f, "meia": d / 2 + f})
    if PORTA[0] and not quieto and acao in ("abrir", "fechar"):
        try: _porta(acao, args, r, locals().get("porta"))
        except Exception as e: print("[abrir] cartão:", repr(e))
    if not quieto or (r and r.startswith(("Não", "Deu erro", "Tem jogo"))): falar(r)
    if c and not r: _mostra_cartao(c)
    elif not r and not quieto and ilha: ilha.resposta(FEITO.get(args.get("cmd") or args.get("tipo") or acao, "Feito"))  # comando silencioso: só mostra
    return r

def _qual_musica():
    """"Qual música é essa?": o nome que o Windows mostra quando sabe (Spotify, YouTube...). Senão ouve o som do PC e o
    microfone e reconhece (reconhecer.py: só a impressão digital do som sai do PC)."""
    import queue, numpy as np, reconhecer
    try: info = acoes.musica_info() or {}
    except Exception: info = {}
    if info.get("tocando") and info.get("titulo") and not info.get("sem_nome"): return acoes.tocando_agora()
    if not CFG.get("reconhecer_musica", True) or not reconhecer.disponivel(): return acoes.tocando_agora()
    falar("Deixa eu ouvir.")
    while FALANDO.is_set(): time.sleep(0.05)
    if ilha: ilha.ouvindo()
    def ler_mic(seg):
        if TEXTO: return None
        CONFIRMANDO.set()  # o laço do "Ei Jarvis" solta o microfone enquanto isso
        try:
            esvaziar(); blocos = []; fim = time.time() + seg
            while time.time() < fim:
                try: blocos.append(fila.get(timeout=1))
                except queue.Empty: pass
            return np.concatenate(blocos).astype(np.float32) / 32768 if blocos else None
        finally: CONFIRMANDO.clear()
    try: r, onde = reconhecer.reconhecer(ler_mic, CFG.get("segundos_reconhecer_musica", 9))
    except Exception as e: print("[música] reconhecer:", repr(e)); return "Não consegui falar com o reconhecimento de música agora."
    if not r: return "Não reconheci essa música." if onde else "Não ouvi nenhuma música tocando."
    print(f"[música] reconheci pelo {'som do PC' if onde == 'pc' else 'microfone'}")
    return f"Essa é {r['titulo']}, de {r['artista']}." if r["artista"] else f"Essa é {r['titulo']}."

FEITO = {"pausar": "Pausado", "tocar": "Tocando", "proxima": "Próxima", "anterior": "Anterior", "retomar": "Tocando", "mudo": "Mudo", "inicio": "Do começo",
         "pular_segundos": "Pulei", "bloquear": "Bloqueado", "digitar": "Digitado", "tecla": "Feito", "janela": "Feito"}

PEDIDO_TEXTO = [""]  # o que a pessoa falou (a conta da IA precisa saber se era em graus)
ENCERRA_INICIO = re.compile(r"^(?:(?:ta|ok|beleza|blz|show|massa|top|entao)\s+)?(?:valeu|vlw|obrigad\w*|brigad\w*|tchau|falou|flw|chega|para|pare|so isso|e so|era isso|e isso|nada|deixa|esquece|tmj|fechou|tranquilo|boa noite)\b")
ENCERRA_QUALQUER = re.compile(r"\b(?:tchau|ate mais|ate logo|ate amanha|pode parar|para de falar|chega de papo|valeu jarvis|obrigado jarvis|ir embora)\b")  # no meio do papo, "pode ir embora" encerra o papo (não desliga o Jarvis)
_CHAMA = re.compile(r"\b(?:mano|cara|parceiro|irmao|velho|mestre|chefe|meu (?:amigo|rei|parceiro)|po)\b")
def encerra_papo(texto):
    """"valeu", "tchau", "beleza, valeu", "chega"...: encerra. "para onde eu vou viajar?" não (fala curta só)."""
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", norm(texto))).strip()
    t = re.sub(r"\s+", " ", _CHAMA.sub(" ", t)).strip()  # "beleza, mano. valeu" = "beleza valeu"
    return bool(ENCERRA_QUALQUER.search(t) or re.fullmatch(r"(?:beleza|blz|ta bom|ok|show|massa|demoro|firmeza)(?: jarvis)?", t) or (ENCERRA_INICIO.match(t) and len(t.split()) <= 4))
AVISOU_EXCLUSIVA = [False]  # aviso da tela cheia exclusiva: uma vez por sessão
LOCUTOR = [None]  # a voz do dono (o laço do "Ei Jarvis" preenche): no modo conversa, só ele continua o papo

def _papo():
    """Modo conversa: depois de um bate-papo com a IA, continua ouvindo SEM "Ei Jarvis" até a pessoa ficar quieta, encerrar
    ("valeu", "tchau", "chega"...) ou pedir um comando. Fala de outra pessoa (call) é ignorada pela voz do dono."""
    import numpy as np
    sem_resposta = 0
    for _ in range(CFG.get("papo_max_trocas", 10)):
        if not _valido() or SAIR.is_set(): return
        while FALANDO.is_set(): time.sleep(0.05)
        CONFIRMANDO.set(); audio = []
        try:
            esvaziar(); muta_call(True)
            if ilha: ilha.ouvindo()
            try: f = escutar(espera=CFG.get("papo_segundos", 7), grava=audio)
            finally: muta_call(False)
        finally: CONFIRMANDO.clear()
        if not f: break  # ficou quieto: acabou o papo
        loc = LOCUTOR[0]
        if loc is not None and audio:
            p = loc.parecido(np.concatenate(audio[-40:]).astype(np.float32) / 32768)
            if p < loc.limite:
                print(f"[papo] não era a sua voz (parece {p:.2f}): ignorei"); sem_resposta += 1
                if sem_resposta >= 2: break
                continue
        print("Você:", f); sem_resposta = 0
        if ilha: ilha.entendi(f)  # sem isto a ilha seguia em "ouvindo" enquanto a IA pensava
        if cerebro.OFERTA.get("busca") is None and interpretar(f, CFG["correcoes_de_fala"]) == [("parar", {})]: cerebro.esquece(); executar("parar", {}); break  # "nada", "deixa quieto", "chega": encerra calado
        if encerra_papo(f): cerebro.esquece(); falar(nome_usuario.na_frase("Falou! Qualquer coisa, me chama.", nome_usuario.vez(CFG))); break  # encerrou: a próxima conversa começa do zero
        if interpretar(f, CFG["correcoes_de_fala"]): atender(f, papo=True); break  # pediu um comando: faz e sai do papo
        atender(f, papo=True)
    PERGUNTOU[0] = ""  # o papo já ficou ouvindo
    if ilha: ilha.ocioso(2)

def _ouve_resposta():
    """Ele acabou de perguntar: abre o microfone na hora, sem "Ei Jarvis". "" se ficou quieto ou se a voz não é do dono."""
    import numpy as np
    while FALANDO.is_set(): time.sleep(0.05)
    CONFIRMANDO.set(); audio = []
    try:
        esvaziar(); muta_call(True); bip()
        if ilha: ilha.ouvindo()
        try: f = escutar(espera=CFG.get("papo_segundos", 7), grava=audio)
        finally: muta_call(False)
    finally: CONFIRMANDO.clear()
    if not f: print("[resposta] fiquei ouvindo e não veio nada"); return ""
    loc = LOCUTOR[0]
    if loc is not None and audio and (p := loc.parecido(np.concatenate(audio[-40:]).astype(np.float32) / 32768)) < loc.limite: print(f"[resposta] não era a sua voz (parece {p:.2f}): ignorei"); return ""
    print("Você:", f)
    if ilha: ilha.entendi(f)  # sem isto a ilha seguia em "ouvindo" enquanto a IA pensava
    return f

TENTATIVA = [0]  # quantas vezes seguidas ele já pediu pra repetir
def atender(frase, papo=False):
    """Atende e, se ele terminou com uma pergunta ("Fala de novo?", "Abrir o quê?"), já fica ouvindo a resposta."""
    TENTATIVA[0] = 0; PERGUNTOU[0] = ""
    _atende(frase, papo)
    while not papo and not TEXTO and PERGUNTOU[0] and TENTATIVA[0] < 3 and _valido() and not SAIR.is_set():
        q, PERGUNTOU[0] = PERGUNTOU[0], ""; TENTATIVA[0] += 1; f = _ouve_resposta()
        if not f or not _valido(): return
        if cerebro.OFERTA.get("busca") is None and interpretar(f, CFG["correcoes_de_fala"]) == [("parar", {})]: executar("parar", {}); return  # desistiu: não responde nada
        if encerra_papo(f) and cerebro.OFERTA.get("busca") is None: falar("Beleza."); return
        if q.startswith("Abrir o quê") and not interpretar(f, CFG["correcoes_de_fala"]): f = "abre " + f
        if q.startswith("Organizar qual") and not interpretar(f, CFG["correcoes_de_fala"]): f = "organiza a pasta " + f
        _atende(f, papo)

def _atende(frase, papo=False):
    PEDIDO_TEXTO[0] = frase; t_ini = time.time(); IA_INI[0] = 0.0; diario.pedido()
    if not papo: VIGIA.comeca(min(30.0, t_ini - ULT_LER[0]) if ULT_LER[0] and t_ini - ULT_LER[0] < 30 else 0.0)
    CONTEXTO.pop("cartao", None); CONTEXTO.pop("tempo", None); CONTEXTO.update(acao=None, args={})  # pedido novo: nada do anterior decide o ícone
    at = comandos.atalho_de_voz(frase, captura.como_atalhos(CFG), acoes.em_jogo())  # atalho cadastrado e clipe vêm antes de tudo: têm que ser instantâneos
    if at: executar(*at); return
    falta = captura.falta_tecla(CFG, clipe.acao(norm(comandos.sem_nome(frase)), acoes.em_jogo()))  # "clipa isso" com um app que não tem (ou não cadastrou) essa tecla
    if falta: falar(falta); return
    busca = cerebro.resposta_da_oferta(frase)  # "Quer que eu pesquise no Google?" -> "sim, quero": pesquisa de verdade
    if busca: executar("pesquisar", {"texto": busca, "onde": "google"}); return
    if busca is False: falar("Beleza."); return
    if pesquisa.abre_a_ultima(frase): falar("Abri a página."); return  # "abre aí" depois de uma pesquisa escondida
    cmds = interpretar(frase, CFG["correcoes_de_fala"])
    if cmds is None:  # "Música. Parar música.": palavra solta atrapalha a regra; tenta cada frase antes de chamar a IA (bem mais lenta)
        for parte in reversed([p for p in re.split(r"[.!?;]+", frase) if p.strip()]):
            c = interpretar(parte, CFG["correcoes_de_fala"])
            if c: cmds = c; break
    if cmds is None:  # "vai tomar no... não, brincadeira, Jarvis dormir": vale o que vem depois do último "Jarvis"
        m = re.search(r"(?i)\bjarvis\b[\s,.!]*(?!.*\bjarvis\b)(.+)$", frase)
        if m and re.search(r"\w", m.group(1)): cmds = interpretar(m.group(1), CFG["correcoes_de_fala"])
    cmds = _continua(frase, cmds); VIGIA.entendeu(frase, cmds, time.time() - t_ini)  # "aumenta mais" logo depois de "aumenta o Spotify": continua no Spotify
    if cmds == []: telemetria.nao_entendi(frase); falar("Não entendi. Fala de novo?" if TENTATIVA[0] < 2 else "Não peguei. Me chama de novo quando quiser."); return
    if cmds:
        for a, g in cmds:
            executar(a, g)
            if a in ("volume", "ar"): ULTIMO_AJUSTE.update(acao=a, args=dict(g), quando=time.time())
        return
    if not papo and encerra_papo(frase): falar(nome_usuario.na_frase("Falou!", nome_usuario.vez(CFG))); return  # "valeu", "nada", "beleza" fora do papo: não é pergunta pra IA
    if not papo and comandos.fragmento(frase):  # "meu Deus.", "seis vezes.", "Fiz. Cal": pedaço solto, a IA inventava assunto
        print("[ignorei] pedaço de frase sem pedido"); falar("Não entendi. Fala de novo?" if TENTATIVA[0] < 2 else "Não peguei. Me chama de novo quando quiser."); return
    if not comandos.parece_pedido(frase):  # conversa com outra pessoa que acordou ele: fica quieto em vez de a IA inventar resposta
        print("[ignorei] não parece um pedido pra mim"); ilha and ilha.resposta("Não era comigo?", "x"); return
    if CFG.get("cerebro") not in ("local", "claude") or cerebro.VERBO_ACAO.match(comandos.norm(frase)): telemetria.nao_entendi(frase)  # nenhuma regra serviu a um pedido de ação (ou não tem cérebro pra tentar)
    IA_INI[0] = time.time(); cerebro.pensar(frase, nivel(frase), CFG, executar, falar, _valido); IA_INI[0] = 0.0
    if not papo and not TEXTO and CFG.get("modo_conversa", True) and CFG.get("cerebro") in ("local", "claude") and not cerebro.VERBO_ACAO.match(comandos.norm(frase)) and _valido():
        _papo()  # bate-papo: continua ouvindo sem "Ei Jarvis"

def _pergunta_telemetria(espera=90):
    """Uma vez só (pra quem instalou agora e pra quem já tinha): pode mandar os erros e os pedidos não entendidos?
    Espera o Jarvis abrir e ninguém estar jogando; a resposta fica salva (dá pra mudar no launcher)."""
    time.sleep(espera)
    while acoes.em_jogo() or FALANDO.is_set(): time.sleep(30)
    sim = ctypes.windll.user32.MessageBoxW(None, TEXTO_TELEMETRIA, "Jarvis", 0x4 | 0x20 | 0x40000 | 0x10000) == 6  # Sim/Não, pergunta, na frente, com foco
    _salva_telemetria(sim)

def _pergunta_frases(espera=120):
    """Quem já tinha dito Sim disse pra erros e pedidos NÃO entendidos. Pedido entendido ERRADO é outra coisa: pergunta, uma vez só."""
    time.sleep(espera)
    while acoes.em_jogo() or FALANDO.is_set(): time.sleep(30)
    global _versao, _visto
    sim = ctypes.windll.user32.MessageBoxW(None, "Você já ajuda a melhorar o Jarvis. Valeu!\n\nPosso mandar também o texto dos pedidos que ele entendeu ERRADO? Por exemplo: você pediu uma coisa e ele abriu o Spotify, ou você precisou repetir.\n\n"
                                           "Só o texto daquele pedido, sem áudio, com nomes de usuário, e-mails, links e números longos apagados.", "Jarvis", 0x4 | 0x20 | 0x40000 | 0x10000) == 6
    caminhos.salvar_config(telemetria_frases=bool(sim)); CFG["telemetria_frases"] = telemetria._E["frases"] = bool(sim); _versao, _visto = None, 0; codigo_mudou()

TEXTO_TELEMETRIA = ("Ajudar a melhorar o Jarvis?\n\n"
                    "Se você deixar, ele manda pro criador do Jarvis:\n"
                    "  • os erros do programa;\n"
                    "  • o texto dos pedidos que ele não entendeu, ou entendeu errado;\n"
                    "  • quando algo vai mal (demorou, falhou, travou na tela, gastou memória demais).\n\n"
                    "Nunca manda gravação de voz nem o resto do que você pede. Seu nome de usuário, e-mails, links e números longos "
                    "são apagados antes de sair do PC. Dá pra mudar quando quiser no launcher, em Configurações.")

def _salva_telemetria(sim):
    global _versao, _visto
    caminhos.salvar_config(telemetria=bool(sim), telemetria_frases=bool(sim)); CFG["telemetria"] = bool(sim); CFG["telemetria_frases"] = telemetria._E["frases"] = bool(sim); _versao, _visto = None, 0; codigo_mudou()  # mudança nossa: não reinicia por isso
    telemetria.ligar(sim); print("[telemetria]", "ligada" if sim else "a pessoa preferiu não mandar")

ULTIMO_AJUSTE = {"acao": None, "args": {}, "quando": 0.0}  # o último volume/ar mexido: "mais", "de novo" continuam nele

def _continua(frase, cmds):
    """Pedido curto de continuação ("aumenta mais", "mais um pouco", "abaixa", "de novo", "menos") até 90 s depois de um ajuste
    vale pro MESMO alvo: o volume do Spotify continua sendo do Spotify; o ar continua sendo o ar."""
    u = ULTIMO_AJUSTE
    if not u["acao"] or time.time() - u["quando"] > 90: return cmds
    t = comandos.tira_enrolacao(norm(frase))
    if u["acao"] == "ar" and (cmds is None or cmds and cmds[0][0] == "clima"):  # acabou de mexer no ar: "mais frio", "gela mais", "tá muito calor"
        m = re.fullmatch(r"(?:ainda )?(?:ta|esta|to|estou|ficou|continua)(?: com)?(?: muito| meio| bem| ainda| um pouco)*(?: (fri\w+|gelad\w+)| (quente|calor))(?: demais| aqui| ainda)*", t)
        r = ("ar", {"cmd": "mais" if m.group(1) else "menos"}) if m else comandos.ar_sobe_desce("o ar " + comandos.verbo_base(t)) if cmds is None else None
        if r: return [r]
    m = re.fullmatch(r"(?:(aument\w*|sob\w*|mais alto|abaix\w*|diminu\w*|baix\w*|mais baixo)\s*)?(?:(?:o |a )?(?:volume|som))?\s*(mais|menos|um pouco|um pouco mais|mais um pouco|um pouquinho|de novo|outra vez|ainda mais|mais ainda)?(?: (?:o |a )?(?:volume|som))?", t)
    if not m or not (m.group(1) or m.group(2)) or (m.group(1) is None and m.group(2) is None): return cmds
    verbo, quanto = m.group(1) or "", m.group(2) or ""
    sobe = bool(re.match(r"aument|sob|mais alto", verbo)) or (not verbo and quanto != "menos")
    if re.match(r"abaix|diminu|baix|mais baixo", verbo) or quanto == "menos": sobe = False
    if not verbo and quanto in ("de novo", "outra vez"):  # repete o último no mesmo sentido
        sobe = (u["args"].get("delta") or 1) > 0 if u["acao"] == "volume" else u["args"].get("cmd") != "menos"
    if u["acao"] == "volume": return [("volume", {"delta": 10 if sobe else -10, "app": u["args"].get("app")})]
    if u["acao"] == "ar" and u["args"].get("cmd") in ("temp", "mais", "menos", "ligar", "modo"): return [("ar", {"cmd": "mais" if sobe else "menos"})]
    return cmds

# ---------- placa de vídeo: jogo abriu, o Jarvis sai dela na hora ----------
def vigia_placa(intervalo=10):
    """Misto: a IA e a voz da placa ficavam carregadas na placa (até 10 min) quando um jogo abria, porque só o PRÓXIMO pedido ia pra CPU.
    A cada 10 s: com jogo da lista, jogo em tela cheia ou outra IA (se a opção pede), tira a IA da placa (pelo servidor dela). Leve."""
    import placa
    while not SAIR.is_set():
        time.sleep(intervalo)
        try:
            cfg = CFG
            modo = placa.modo(cfg); motivo = modo == "misto" and (acoes.em_jogo() and "jogo em tela cheia" or placa.jogo_aberto(cfg) or placa.outra_ia(cfg))
            if not motivo:  # sem jogo, ou modo só CPU: a IA que ficou porque sobrava RAM sai se a RAM apertar
                if modo != "gpu" and not cerebro.fica_de_proposito(cfg) and cerebro.soltar_placa(cfg, so_ram=True): print("[ram] tirei a IA da memória: a RAM apertou, ou você desligou essa opção (ela volta quando você perguntar algo)")
                continue
            if cerebro.soltar_placa(cfg): print(f"[placa] {motivo if isinstance(motivo, str) else 'jogo'} aberto: tirei a IA da memória (ela volta quando você perguntar algo, pela CPU)")
            # a voz da placa se fecha sozinha, dentro do processo da voz (ouvir._vigia_placa)
        except Exception as e: print("[placa] vigia:", repr(e))

# ---------- um Jarvis só ----------
_MUTEX = None
def um_jarvis_so():
    """Só pode existir UM Jarvis de voz. Se já tem um, avisa ele (a ilha mostra "Já estou rodando") e esta cópia sai."""
    global _MUTEX
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = k.CreateEventW.restype = k.OpenEventW.restype = ctypes.c_void_p
    for _ in range(60 if "--reiniciando" in sys.argv else 1):  # reiniciando: espera a cópia antiga largar
        h = k.CreateMutexW(None, True, "Local\\JarvisAssistenteVoz")
        if ctypes.get_last_error() != 183: _MUTEX = h; break  # 183 = já existe
        k.CloseHandle(ctypes.c_void_p(h)); time.sleep(0.25)
    else:
        ev = k.OpenEventW(0x0002, False, "Local\\JarvisAssistenteMostrar")
        if ev: k.SetEvent(ctypes.c_void_p(ev))
        print("Já tem um Jarvis rodando. Esta cópia vai fechar."); sys.exit(0)
    ev = k.CreateEventW(None, False, False, "Local\\JarvisAssistenteMostrar")
    def espera():
        while True:
            k.WaitForSingleObject(ctypes.c_void_p(ev), 0xFFFFFFFF)
            if ilha: ilha.online(["Já estou rodando"])
    threading.Thread(target=espera, daemon=True).start()

SAIR = threading.Event()
def _roda_pedido(f, gen):
    """Executa o pedido em paralelo: o laço principal continua ouvindo e pode interromper (chamar de novo, "esquece")."""
    _local.gen = gen
    try: atender(f)
    except SystemExit as e: SAIDA[0] = e.code if e.code is not None else 0  # "dormir": o laço principal fecha
    except Exception as e: print("[erro]", repr(e)); telemetria.erro(e, "pedido"); falar("Deu ruim aqui, olha o jarvis.log." if SEM_JANELA else "Deu ruim aqui, olha a tela.")
    finally:
        if _valido() and ilha: ilha.ocioso(CONTEXTO.pop("tempo", 3))

def _ouve_evento(nome, faz):
    """Botão do launcher que mexe no Jarvis já aberto: chega por um evento com nome (um sinal = uma vez)."""
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateEventW.restype = ctypes.c_void_p
    ev = k.CreateEventW(None, False, False, nome)  # auto-reset
    def espera():
        while True:
            k.WaitForSingleObject(ctypes.c_void_p(ev), 0xFFFFFFFF)
            try: print(f"[{nome}]", faz())
            except Exception as e: print(f"[{nome}]", repr(e))
    threading.Thread(target=espera, daemon=True).start()
def ouve_pedido_do_nucleo(): _ouve_evento("Local\\JarvisNucleo", lambda: nucleo.alternar())  # o botão "Ver o núcleo"

def ouve_do_chat():
    """O microfone da janela do chat: escuta uma fala e devolve o texto, sem executar nada."""
    if not voz or CONFIRMANDO.is_set() or (PEDIDO[0] and PEDIDO[0].is_alive()): return ""
    while FALANDO.is_set(): time.sleep(0.05)
    CONFIRMANDO.set()  # o laço principal solta o microfone
    try:
        voz.preparar(); esvaziar(); muta_call(True); bip()
        try: return escutar(espera=8) or ""
        finally: muta_call(False)
    finally: CONFIRMANDO.clear()

# ---------- a conversa ao vivo do chat e do Code: o microfone aberto e a voz por cima (quem decide o que fazer com cada fala é o conversa_voz.py) ----------
_SOBRA = []  # o começo da fala de quem interrompeu ele no meio
_RABO, _PISO = [], __import__("collections").deque(maxlen=120)  # o fim da escuta anterior, se a pessoa estava começando a falar bem na virada; e o som do ambiente
def viva_abre():
    if not voz: raise chat_jarvis.erro_do_chat("Ainda estou ligando o microfone. Tenta de novo em alguns segundos.")
    if SURDO.is_set(): raise chat_jarvis.erro_do_chat("O Jarvis está com os ouvidos desligados. Liga de novo no ícone dele, perto do relógio.")
    fim = time.time() + 12
    while (FALANDO.is_set() or (PEDIDO[0] and PEDIDO[0].is_alive() and not CONFIRMANDO.is_set())) and time.time() < fim: time.sleep(0.05)  # quem pediu por voz ainda está ouvindo o "Bora"
    if CONFIRMANDO.is_set() or (PEDIDO[0] and PEDIDO[0].is_alive()): raise chat_jarvis.erro_do_chat("Estou te atendendo por voz agora. Termina lá e clica de novo.")
    CONFIRMANDO.set(); _SOBRA.clear(); _RABO.clear()  # o laço principal solta o microfone
    try: voz.preparar(); muta_call(True); bip(); esvaziar()
    except Exception: viva_fecha(); raise
def viva_fecha():
    try: muta_call(False)
    finally: esvaziar(); CONFIRMANDO.clear()
def viva_ouve(espera, nivel, parou, entendendo):
    """Uma fala da conversa ao vivo -> (texto, "outro" se não é a voz do dono). Volta vazio se em `espera` segundos ninguém começou a falar."""
    import numpy as np
    com_som, falou, ult, chega = [], [0], [], [False]
    def alto(v): return v > max(0.008, 2.5 * float(np.percentile(_PISO, 20)) if len(_PISO) > 20 else 0)  # mais alto que a música ou o ventilador do fundo
    def ler():
        p = parou(); chega[0] = chega[0] or p is True or (p == "leve" and not _RABO and not any(alto(v) for _, v in ult[-10:]))  # tem o que dizer, mas não corta quem está falando
        if chega[0]: return np.zeros(1280, np.int16)
        b = _RABO.pop(0) if _RABO else bloco_do_mic(); VIGIA.pulsos.bate("o laço que ouve")
        if FALANDO.is_set(): b = np.zeros(1280, np.int16)  # um alarme ou aviso dele mesmo: não é a pessoa
        v = float(np.sqrt(np.mean((b.astype(np.float32) / 32768) ** 2))); nivel(v); _PISO.append(v); ult.append((b, v)); del ult[:-10]
        if v > 0.004: falou[0] += 1; com_som.append(b); del com_som[:-75]
        return b
    pre = _SOBRA[:]; _SOBRA.clear()
    r = voz.ouvir(ler, CFG.get("segundos_silencio_fim_da_fala", 0.6) + 0.35, pre or None, {"correcoes": None, "atalhos": None, "sim_nao": False, "cedo": False, "cola": True, "espera": espera, "maximo": 40}, lambda: entendendo() if falou[0] > 4 else None)
    f = ((r[1] if isinstance(r, list) else r) or "").strip()
    if pre and not f: f = voz.transcrever(pre).strip(); com_som = pre  # "para!" coube inteiro no pedaço em que ele ainda falava
    if not f:
        if parou() is not True and any(alto(v) for _, v in ult[-5:]): _RABO[:] = [b for b, _ in ult[-7:]]  # começou a falar bem na virada: a próxima escuta continua daqui, sem perder o começo da palavra
        return "", ""
    if relogio.silenciar(): print("[relogio] falou na conversa: parei o toque")
    loc = LOCUTOR[0]
    if loc is not None and com_som:
        a = np.concatenate(com_som).astype(np.float32) / 32768; p = loc.parecido(a)
        if p < loc.limite * (1 if len(a) > 19200 else 0.6): print(f"[conversa] não era a sua voz (parece {p:.2f}): deixei passar"); return f, "outro"  # "sim" e "para" têm pouca voz pra comparar: aí a régua é mais baixa
    return f, "dono" if loc is not None else ""
def viva_fala(t, cala):
    """Fala e continua ouvindo: se a pessoa (a voz do dono) falar por cima, ele para na hora e escuta. Medido: a voz do próprio Jarvis, voltando pela caixa de som, parece no máximo 0,10 com a do dono. -> True se falou tudo"""
    import collections, numpy as np, sounddevice as sd
    loc = LOCUTOR[0]; corta, vezes = loc.limite + 0.04 if loc is not None else None, 0; frases = [f for f in re.split(r"(?<=[.!?…])\s+", t.strip()) if f] or [t]
    with trava:
        FALANDO.set(); esvaziar(); janela, n = collections.deque(maxlen=20), 0
        try:
            prox = voz.audio(frases[0])
            for i in range(len(frases)):
                a, prox = prox, None
                if cala(): return False
                if a:
                    if nucleo: nucleo.fala(a[0], a[1])
                    sd.play(a[0], a[1]); fim = time.time() + len(a[0]) / a[1] + 0.18
                if i + 1 < len(frases): prox = voz.audio(frases[i + 1])  # a próxima fica pronta enquanto esta toca
                while a and time.time() < fim:
                    if cala(): sd.stop(); return False
                    try: b = fila.get(timeout=0.1)
                    except queue.Empty: continue
                    VIGIA.pulsos.bate("o laço que ouve"); janela.append(b); n += 1
                    if corta is None or n % 4 or len(janela) < 20: continue
                    x = np.concatenate(janela).astype(np.float32) / 32768
                    p = loc.parecido(x) if float(np.sqrt(np.mean(x[-10240:] ** 2))) > 0.008 else 0; vezes = vezes + 1 if p >= corta else 0
                    if p >= max(corta, loc.QUASE_VOZ) or vezes > 1: sd.stop(); _SOBRA[:] = list(janela)[-14:]; print("[conversa] falou por cima: parei de falar"); return False
            return True
        finally:
            FALANDO.clear()
            if not _SOBRA: esvaziar()
VIVA = {"dono": lambda: LOCUTOR[0] is not None, "abre": viva_abre, "fecha": viva_fecha, "ouve": viva_ouve, "fala": viva_fala}

def ouve_pedido_de_sair():
    """O launcher pede pra fechar (antes de atualizar ou calibrar) por um evento com nome: fecha limpo, sem matar no meio."""
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateEventW.restype = ctypes.c_void_p
    ev = k.CreateEventW(None, True, False, "Local\\JarvisAssistenteSair")
    def espera(): k.WaitForSingleObject(ctypes.c_void_p(ev), 0xFFFFFFFF); print("O launcher pediu pra fechar."); SAIR.set()
    threading.Thread(target=espera, daemon=True).start()

def trabalhando():
    """O chat ou o Code está no meio de uma resposta?"""
    m = sys.modules.get("chat"); return bool(m and m.ocupado())

def vigia_atualizacao():
    """A cada 15 min confere se saiu versão nova (sem seguir o redirecionamento do GitHub). Sem internet, só tenta de novo depois."""
    import requests
    avisada = None; time.sleep(60)
    while True:
        try:
            r = requests.get(caminhos.REPO + "/releases/latest", allow_redirects=False, timeout=8)
            m = re.search(r"/tag/v?([\d.]+)", r.headers.get("Location", ""))
            if m and versao_maior(m.group(1), VERSAO) and m.group(1) != avisada:
                lanc = pathlib.Path(os.environ.get("JARVIS_LAUNCHER") or DADOS.parent / "Jarvis-Launcher.exe")
                if CFG.get("atualizar_sozinho", True) and lanc.exists():
                    while acoes.em_jogo() or trabalhando(): time.sleep(60)  # nunca no meio de um jogo em tela cheia, nem com o chat ou o Code fazendo alguma coisa
                    print(f"Versão nova: {m.group(1)}. Atualizando em segundo plano.")
                    subprocess.Popen([str(lanc), "/atualizar", "/silencioso"], cwd=str(lanc.parent), creationflags=0x00000008 | 0x00000200)  # o launcher fecha este Jarvis e abre o novo
                    return
                avisada = m.group(1); print(f"Versão nova disponível: {avisada}")
                if ilha: ilha.online([f"Versão {avisada} disponível. Fale: Ei Jarvis, atualiza"])
        except Exception: pass
        time.sleep(15 * 60)

def versao_maior(a, b):
    """Compara número por número: 1.10 > 1.9."""
    pa, pb = [int(x) for x in a.split(".")], [int(x) for x in b.split(".")]
    n = max(len(pa), len(pb)); return pa + [0] * (n - len(pa)) > pb + [0] * (n - len(pb))

def reiniciar_jarvis():
    """Código mudou. No cmd, o jarvis.bat reabre (saída 3). Sem janela, ele mesmo sobe a cópia nova e sai."""
    if voz: voz.desligar()
    if not SEM_JANELA: tela.aviso("Código ou config mudou, reiniciando o Jarvis..."); sys.exit(3)
    print("Código ou config mudou, reiniciando o Jarvis...")
    if _MUTEX: ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(_MUTEX))
    args = [a for a in sys.argv if a not in ("--reiniciando", "--sem-ouvir")] + ["--reiniciando"] + ["--sem-ouvir"] * SURDO.is_set()  # mandou parar de ouvir: reiniciar não faz ele voltar a ouvir
    subprocess.Popen([sys.executable, *args], cwd=AQUI, creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    sys.exit(0)

_versao, _visto = None, 0.0
VIGIA_CLIPE = [None]  # captura.Vigia: mostra na ilha o que o app de clipe favorito está fazendo
ILHA_VIVA = [None]  # a ilha de verdade (sem o _Telas): opções dela mudam na hora

def _aplica_ilha(attr, valor):
    i = ILHA_VIVA[0]
    if i is not None: setattr(i, attr, valor)

# Opções que entram na hora, sem reiniciar (cada reinício mostrava "Jarvis online" e o launcher piscava "dormindo"):
# o Jarvis lê estas da CFG a cada uso; as que têm função ainda avisam quem guardou o valor na abertura.
AO_VIVO = {
    "jogos": None, "modelos_baixados": None, "confirmar_desligar": None, "atualizar_sozinho": None, "telemetria": None, "telemetria_frases": None,
    "outra_ia": None, "ia_com_ram_sobrando": None, "leituras_temp": None, "nome_usuario": None, "clipe_app": None, "clipe_teclas": None, "clipe_so_o_favorito": None, "clipe_desligados": None, "atalhos_voz": None, "cidade": None, "cidade_ponto": None,
    "chat_memoria": None, "chat_memoria_sozinho": None, "chat_voz": None, "chat_recomenda_skill": None, "chat_modo": None, "chat_atalho": chat_jarvis.atalho_mudou, "acesso_remoto": lambda v: chat_jarvis.ponte_mudou(),
    "volume_voz": lambda v: os.environ.__setitem__("JARVIS_VOZ_VOLUME", str(v)),
    "tema_ilha": lambda v: _aplica_ilha("tema", v),
    "ilha_em_jogo": lambda v: _aplica_ilha("mostrar_em_jogo", bool(v)),
    "ilha_musica": lambda v: ILHA_VIVA[0] is not None and ILHA_VIVA[0].musica_fixa(v, acoes.musica_info),
}
SEM_REINICIO = set(AO_VIVO)
_versao_cfg = None

def codigo_mudou():
    """Confere a cada 3 s se algum .py ou o config.json mudou desde que o Jarvis abriu. Na config, só reinicia se mudou algo
    que pede reinício: a lista de jogos e os modelos baixados (que o launcher grava sozinho) entram na hora, sem reiniciar."""
    global _versao, _visto, _versao_cfg
    if time.time() - _visto < 3: return False
    _visto = time.time(); v = max(p.stat().st_mtime for p in [*AQUI.glob("*.py"), AQUI / "config.padrao.json"] if p.exists())
    c = caminhos.CONFIG_USUARIO.stat().st_mtime if caminhos.CONFIG_USUARIO.exists() else 0.0
    if _versao is None: _versao, _versao_cfg = v, c
    if v != _versao: return True
    if c == _versao_cfg: return False
    _versao_cfg = c
    try: novo = caminhos.config()
    except Exception: return False
    for k in SEM_REINICIO:
        if k in novo and novo[k] != CFG.get(k):
            CFG[k] = novo[k]
            try:
                if AO_VIVO.get(k): AO_VIVO[k](novo[k]); print(f"[config] {k} mudou: aplicado sem reiniciar")
            except Exception as e: print(f"[config] {k}: {e}")
    mudou = sorted(k for k in set(novo) | set(CFG) if k not in SEM_REINICIO and novo.get(k) != CFG.get(k))
    if mudou: print("[config] mudou:", ", ".join(mudou[:6]))
    return bool(mudou)

def status(n_apps, mic_nome):
    """Linhas do painel de abertura: (rótulo, valor, ok)."""
    import shutil
    c = CFG["cerebro"]; exe_ollama = shutil.which("ollama") or (pathlib.Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")).exists())
    cerebro_ok = (c == "local" and bool(exe_ollama)) or (c == "claude" and bool(shutil.which("claude")))
    cid = CFG.get("spotify_client_id"); token = (DADOS / "spotify_token.json").exists()
    return [("Programas indexados", n_apps, n_apps > 0),
            ("Microfone", mic_nome, mic_nome != "não achei"),
            ("Wake word", f'"Ei Jarvis" · sensib. {CFG["sensibilidade"]}', True),
            ("Cérebro", {"local": f"local · {CFG['modelo_local']}", "claude": "Claude Code", "nenhum": "desligado"}.get(c, c), cerebro_ok),
            ("Spotify", "conectado" if cid and token else "falta login" if cid else "só abre a busca", bool(cid and token)),
            ("Voz", "Jarvis" + (" (placa de vídeo quando livre)" if (caminhos.MODELOS / "voz_placa" / "modelo" / "model.safetensors").exists() and __import__("placa").modo(CFG) != "cpu" else ""), True),
            ("Prioridade", "abaixo do normal", psutil.Process().nice() == psutil.BELOW_NORMAL_PRIORITY_CLASS)]

def calibrar_json(wake):
    """--calibrar-json: usado pelo launcher. Escreve PRONTO e depois uma linha "NOTA x" por "Ei Jarvis" ouvido. Roda até ser fechado."""
    import collections, numpy as np
    from ouvir import Locutor
    loc = Locutor() if Locutor.MODELO.exists() else None; janela = collections.deque(maxlen=20); melhor = None; impressoes = []
    print("PRONTO", flush=True); pico, ultimo = 0.0, 0.0
    if not loc: print("SEMVOZ", flush=True)
    while True:
        try: b = fila.get(timeout=1)
        except queue.Empty: continue
        janela.append(b); n = wake.passo(b)
        if n > 0.05:
            if n > pico: melhor = np.concatenate(janela).astype(np.float32) / 32768  # o áudio do "Ei Jarvis" (1,6 s até o pico), igual ao que o Jarvis compara
            pico = max(pico, n); ultimo = time.time()
        elif pico and time.time() - ultimo > 0.6:
            print(f"NOTA {pico:.3f}", flush=True)
            if loc and pico >= 0.15 and melhor is not None:  # impressão de voz: a partir de 3 "Ei Jarvis", vale (quando o launcher salvar)
                try:
                    impressoes.append(loc.impressao(melhor))
                    if len(impressoes) >= 3: Locutor.guardar(impressoes); print(f"VOZ {len(impressoes)}", flush=True)
                except Exception as e: loc = None; print("SEMVOZ", repr(e), flush=True)  # sem a impressão de voz, a calibragem ainda vale pela sensibilidade
            pico = 0.0; melhor = None; wake.reset()

def calibrar(wake):
    """--calibrar: mostra a nota de cada "Ei Jarvis" e sugere o limite pra sua voz. Não executa nada."""
    print(); print(tela.c('  CALIBRAR: fala "Ei Jarvis" umas 6 vezes, com uma pausa entre elas. Testa também com música tocando.', 51, True))
    print(tela.c("  Ctrl+C quando terminar.", 244)); print()
    notas, pico, ultimo = [], 0.0, 0.0
    try:
        while True:
            try: n = wake.passo(fila.get(timeout=1))
            except queue.Empty: continue
            if n > 0.05: pico = max(pico, n); ultimo = time.time()
            elif pico and time.time() - ultimo > 0.6:
                notas.append(pico); barra = "█" * round(pico * 30)
                print(f"  tentativa {len(notas):2}: {tela.c(f'{pico:.2f}', 46 if pico >= CFG['sensibilidade'] else 214, True)} {tela.c(barra, 39)}")
                pico = 0.0; wake.reset()
    except KeyboardInterrupt: pass
    if not notas: print("\n  Não ouvi nada parecido com \"Ei Jarvis\". Confere se o microfone certo está no dados/config.json."); return
    boas = [n for n in notas if n >= 0.15]; fracas = len(notas) - len(boas)  # abaixo de 0.15 quase sempre é outro som, não um "Ei Jarvis"
    print(f"\n  Ouvi {len(boas)} \"Ei Jarvis\"" + (f" e {fracas} som(ns) parecido(s) que não contei" if fracas else "") + ". Se você falou mais vezes, as outras eu nem percebi: chega mais perto ou baixa a música.")
    if not boas: return
    q = sorted(boas)[len(boas) // 4]  # a nota que 75% das tentativas passam
    sugerido = 0.3 if q >= 0.45 else max(0.25, round(q * 0.7, 2))
    print(f"  Notas de {min(boas):.2f} a {max(boas):.2f}  |  limite atual: {CFG['sensibilidade']}  |  sugiro: {sugerido} (dados/config.json, campo \"sensibilidade\")")
    print("  Em teste com mais de 1600 frases que não eram \"Ei Jarvis\", nenhuma passou de 0.21; abaixo de 0.25 pode começar a ativar sozinho.")

def main():
    global voz, ilha
    codigo_mudou()  # marca a versão do código que está rodando
    if not TEXTO and not CALIBRAR: um_jarvis_so(); ouve_pedido_de_sair(); threading.Thread(target=vigia_atualizacao, daemon=True).start(); threading.Thread(target=vigia_placa, daemon=True, name="vigia-placa").start(); threading.Thread(target=VIGIA.roda, args=(SAIR,), daemon=True, name="vigia").start()
    n_apps = acoes.iniciar(CFG, falar) if not CALIBRAR else 0  # calibrar não precisa da lista de programas
    if n_apps and (novo := captura.migra(CFG, list(acoes.APPS))):  # 1ª vez: o app de clipe favorito e as teclas (as que a pessoa já usava, ou as do próprio app)
        global _versao, _visto
        caminhos.salvar_config(**novo); CFG.update(novo); _versao, _visto = None, 0; codigo_mudou()  # a config mudou por nós: não reiniciar por isso
        print(f"[clipe] favorito: {captura.APPS[novo['clipe_app']]['nome']} | " + ", ".join(f"{a} = {t or 'falta'}" for a, t in captura.teclas(CFG).items()))
    if not CALIBRAR and not TEXTO: lugar.comeca(CFG, caminhos.salvar_config)
    global nucleo
    if not CALIBRAR:
        from nucleo import Nucleo
        nucleo = Nucleo(tamanho={"pequena": 0.8, "grande": 1.25, "enorme": 1.5}.get(CFG.get("tamanho_ilha"), 1.0))
        Nucleo.ARQ[0] = DADOS / "nucleo_estado.txt"; nucleo._anota()  # o launcher mostra o núcleo com o estado de verdade
        chat_jarvis.ligar(CFG, DADOS, acoes.em_jogo, None if TEXTO else ouve_do_chat, nucleo, lambda t: (ilha.resposta(t), ilha.ocioso(4)) if ilha else None, None if TEXTO else VIVA, lambda b: voz.transcrever(b) if voz else "", lambda t: voz.audio(t) if voz else None, _abre_launcher)
        if not TEXTO: ouve_pedido_do_nucleo(); chat_jarvis.ouve_o_launcher(_ouve_evento); chat_jarvis.atalho(acoes.vks); chat_jarvis._seguro(lambda: chat_jarvis.liga_a_ponte(CFG, DADOS, acoes.em_jogo, lambda t: (ilha.resposta(t), ilha.ocioso(6)) if ilha else print(t)))
    if CFG.get("ilha", True) and not CALIBRAR:
        from ilha import Ilha
        # a ilha só aparece quando você fala com ele; música fixa no topo é opcional (ilha_musica) e vem desligada
        musica = CFG.get("ilha_musica", False)
        ilha = Ilha(em_jogo=acoes.em_jogo, mostrar_em_jogo=CFG.get("ilha_em_jogo", False), info_musica=acoes.musica_info if musica else None, musica_sempre=musica, tamanho=CFG.get("tamanho_ilha", "normal"), tema=CFG.get("tema_ilha", "escuro"),
                    logos=acoes.logo, medidor=acoes.medidor_do_spotify, info_som=info_som, contagem=lambda: spike.estado() or (relogio.contagem() if CFG.get("contagem_na_ilha", True) else None) or (VIGIA_CLIPE[0].contagem() if VIGIA_CLIPE[0] else None))
        spike.COBERTA[0] = lambda i=ilha: i.visivel  # a ilha aberta no topo tapa o ícone da spike: aí ele lê a janela do jogo
        ILHA_VIVA[0] = ilha
        if not TEXTO: PORTA[0] = abertura.Porta(ilha, acoes.janelas, acoes.processos, norm, acoes.u32.GetForegroundWindow)
        if not TEXTO: VIGIA_CLIPE[0] = captura.Vigia(CFG, ilha, acoes.vks, lambda: diario.nome_app(acoes.exe_da_frente()) if acoes.em_jogo() else "", acoes.logo_do_clipe).comeca()
    if nucleo: ilha = _Telas(ilha, nucleo)  # a ilha (se ligada) e o núcleo recebem os mesmos avisos
    if CFG.get("icone_bandeja", True) and not CALIBRAR and not TEXTO:  # o ícone do Jarvis perto do relógio
        try:
            import bandeja
            ico = next((p for p in (AQUI / "launcher" / "Jarvis.ico", DADOS.parent / "Jarvis.ico") if p.exists()), None)
            bandeja.iniciar(ico, "Jarvis", _abre_launcher, itens_do_icone, "ouvindo")
            if "--sem-ouvir" in sys.argv: _surdo(True)
        except Exception as e: print("[bandeja]", repr(e))
    if not CALIBRAR:
        relogio.iniciar(DADOS / "relogio.json", aviso_relogio)  # timers e alarmes (os marcados antes de fechar voltam)
        notas.iniciar(DADOS / "notas.json"); transferencia.iniciar(acoes.copiar, acoes.colado)
        diario.iniciar(DADOS / "diario", acoes.em_jogo, acoes.musica_info); sensores.vigiar(CFG, aviso_temperatura)
        spike.iniciar(CFG, fala_spike, CFG.get("modo_spike", False), DADOS / "spike"); spike.SALVAR[0] = _salva_modo_spike; spike.SALVAR_TEMPO[0] = _salva_tempo_spike
        import resolvidos; threading.Thread(target=lambda: resolvidos.confere(DADOS, VERSAO, lambda f: interpretar(f, CFG["correcoes_de_fala"])), daemon=True, name="resolvidos").start()
        import ilha as _ilha; _ilha.PRESO[0] = lambda e: telemetria.sinal("Cartão preso na ilha", e, area="travou", causa="o pedido morreu no meio e ninguém mandou o cartão sair")
        VIGIA.pulsos.registra("a ilha", 20); _dono = [None]
        def _bate():
            if _dono[0] is None: _dono[0] = threading.get_ident(); VIGIA.pulsos.p["a ilha"]["id"] = _dono[0]
            VIGIA.pulsos.bate("a ilha")
        _ilha.PULSO[0] = _bate if ilha else None
        if not ilha: VIGIA.pulsos.tira("a ilha")
        telemetria._E["frases"] = CFG.get("telemetria_frases") is True; telemetria.iniciar(CFG.get("telemetria") is True, DADOS / "telemetria.json", VERSAO)
        if not TEXTO:
            import atexit, psutil
            caiu = VIGIA.sessao.abre(VERSAO, psutil.boot_time()); atexit.register(VIGIA.sessao.fecha)
            if caiu: telemetria.sinal("Fechou sozinho", caiu["fazendo"] or "parado, sem pedido", area="travou", causa="morreu sem se despedir (queda do processo ou alguém forçou)", numeros={"Ficou aberto": f"{caiu['min']:.0f} min", "Versão que caiu": caiu["versao"]})
        if CFG.get("telemetria") is True and CFG.get("telemetria_frases") is None: threading.Thread(target=_pergunta_frases, daemon=True, name="pergunta-frases").start()
        if CFG.get("telemetria") is None: threading.Thread(target=_pergunta_telemetria, daemon=True, name="pergunta-telemetria").start()
    if TEXTO:
        tela.banner(itens := status(n_apps, "modo texto"), "Modo texto. Digita o comando, Ctrl+C pra sair.")
        if ilha: ilha.online([f"{r}: {v}" for r, v, ok in itens if not ok])
        while True:
            try: f = input("Você: ")
            except (EOFError, KeyboardInterrupt): return
            if f.strip():
                if ilha: ilha.entendi(f)
                atender(f)
                if ilha: ilha.ocioso(3)
    import sounddevice as sd
    from ouvir import Wake, Voz, BLOCO, parece_jarvis, Insistindo
    wake, voz = Wake(CFG.get("limite_jarvis_pt", 0.95), CFG.get("seguidas_jarvis_pt", 2)), Voz()
    if not CFG.get("chamar_jarvis_pt", True): wake.pt = None
    if wake.pt is not None: print('[wake] detector de "Jarvis" em português ligado (Olá/Fala/Eaê Jarvis, Djárvis, Járvis...)')
    from ouvir import Microfone
    microfone = MIC[0] = Microfone(sd, CFG["microfone"], fila.put)
    with microfone:
        mic_nome = microfone.nome
        if CALIBRAR: return calibrar_json(wake) if CALIBRAR_JSON else calibrar(wake)
        itens = status(n_apps, mic_nome[:30]); tela.banner(itens)
        aviso = os.environ.get("JARVIS_AVISO")  # o launcher avisa, por exemplo, que estava sem internet
        if ilha: ilha.online([f"{r}: {v}" for r, v, ok in itens if not ok] + ([aviso] if aviso else []))
        import collections; recentes = collections.deque(maxlen=8)  # 0,64 s de áudio antes do disparo
        janela = collections.deque(maxlen=20)  # 1,6 s: o "Ei Jarvis" inteiro, pra conferir de quem é a voz
        recentes_pt = collections.deque(maxlen=27)  # 2,2 s: pra transcrever e confirmar o "Jarvis" em português
        import numpy as np
        from ouvir import Locutor, Chamado, Quase
        locutor = Locutor(); LOCUTOR[0] = locutor if locutor.pronto() and CFG.get("so_minha_voz", True) else None
        chamado = None
        if CFG.get("chamar_qualquer_frase", True) and Chamado.disponivel():
            try: chamado = Chamado(CFG.get("limite_chamado", 0.2)); print('[wake] também ouve "Jarvis" em qualquer frase (Eaê, Olá, Fala Jarvis...)')
            except Exception as e: print("[wake] detector de Jarvis não abriu:", repr(e))
        so_dono = CFG.get("so_minha_voz", True) and locutor.pronto()
        if so_dono: print(f"[voz] só a voz do dono ativa (precisa parecer {locutor.limite:.2f})")
        insiste, insiste_pt = Insistindo(), Insistindo()
        def nao_reconheci(p):
            """3 chamados recusados em 1 min: explica na ilha, sem falar em voz alta (pode ser um vídeo). Medido: o dono, mesmo longe e com ruído,
            fica abaixo de 0,20 em 6% das vezes; outra pessoa, em 81%."""
            insiste.avisou = insiste_pt.avisou = True; print("[voz] 3 chamados recusados em 1 min: avisei")
            telemetria.sinal("Não reconheceu a voz", "3 chamados seguidos recusados em 1 minuto", area="microfone", causa="a voz não parece a do dono: outra pessoa, um vídeo ou calibragem feita por outra pessoa" if p < 0.2 else "calibragem fraca ou outro microfone (fone bluetooth, por exemplo)", numeros={"Parecida com a do dono": f"{p:.2f} (precisa {locutor.limite:.2f})"})
            if ilha and not acoes.em_jogo(): ilha.erro("Ouvi me chamarem, mas não reconheci a voz. Se for você, refaça a calibragem no launcher."); ilha.ocioso(6)
        quase = Quase(CFG.get("quase_com_voz", 0.24) if so_dono else 0)  # quase-acerto + voz do dono = atende
        VIGIA.pulsos.registra("o laço que ouve", 45)
        while True:
            if SAIR.is_set(): voz.desligar(); print("Fechando a pedido do launcher."); sys.exit(0)
            VIGIA.pulsos.bate("o laço que ouve")
            if CONFIRMANDO.is_set(): time.sleep(0.03); continue  # não disputa o microfone com a pergunta "Posso?"
            try: b = fila.get(timeout=1); VIGIA.microfone(True)
            except queue.Empty:
                VIGIA.microfone(False); VIGIA.pulsos.bate("o laço que ouve")
                microfone.cuida(pode_reiniciar=not FALANDO.is_set()); continue
            if microfone.chegou(): VIGIA.microfone_voltou()
            if SAIDA[0] is not None: voz.desligar(); sys.exit(SAIDA[0])  # o pedido pediu pra dormir/fechar
            if CONFIRMANDO.is_set(): continue  # quem lê o microfone agora é a pergunta "Posso?" (ela limpa a fila antes de ouvir)
            if SURDO.is_set():  # a pessoa mandou parar de ouvir: joga fora o que chegou
                while SURDO.is_set() and not SAIR.is_set() and not codigo_mudou():
                    VIGIA.pulsos.bate("o laço que ouve")
                    try: fila.get(timeout=1); VIGIA.microfone(True)
                    except queue.Empty: microfone.cuida(pode_reiniciar=False)
                    voz.descarregar_se_parado(CFG["minutos_para_descarregar_voz"]); locutor.descarregar_se_parado(CFG["minutos_para_descarregar_voz"])
                    if SAIDA[0] is not None: break
                for x in (recentes, janela, recentes_pt): x.clear()
                wake.reset()
                if SURDO.is_set() and not SAIR.is_set() and SAIDA[0] is None: reiniciar_jarvis()
                continue
            recentes.append(b); janela.append(b); recentes_pt.append(b); nota = wake.passo(b); via, nota_ei = "ei", nota
            if nota < CFG["sensibilidade"] and wake.ouviu_pt() and not FALANDO.is_set():
                # primeiro de quem é a voz (0,02 s): se não é do dono, seria recusado lá embaixo de qualquer jeito, e assim nem liga o ouvido (800 MB)
                p_pt = locutor.parecido(np.concatenate(janela).astype(np.float32) / 32768) if so_dono else None
                if p_pt is not None and p_pt < locutor.limite:
                    disse = False
                    if insiste_pt.recusou(time.time()) and not acoes.em_jogo():  # 3 em 1 min: só agora vale ligar o ouvido e ver se disseram "Jarvis" mesmo
                        try: disse = parece_jarvis(voz.transcrever(list(recentes_pt)[-27:]))
                        except Exception as e: print("[wake] conferir:", repr(e))
                        if disse: nao_reconheci(p_pt)
                        else: insiste_pt.folga(time.time())
                    telemetria.chamado("pt", wake.nota_pt, p_pt, disse=disse)
                else:
                    try: txt = voz.transcrever(list(recentes_pt)[-27:])  # ~2,2 s: o "Olá Jarvis" inteiro
                    except Exception as e: txt = ""; print("[wake] conferir:", repr(e))
                    if parece_jarvis(txt): print(f'[wake] ouvi "Jarvis" em português (nota {wake.nota_pt:.2f})'); nota, via, nota_ei = 1.0, "pt", wake.nota_pt
                    else: print(f'[wake] o detector em português disparou, mas a fala não parecia "Jarvis": ignorei'); telemetria.chamado("pt", wake.nota_pt, p_pt, quase=True); VIGIA.disparou_a_toa()
            if chamado and nota < CFG["sensibilidade"] and not FALANDO.is_set() and chamado.passo(b): print('[wake] ouvi "Jarvis" no meio da frase'); nota, via = 1.0, "frase"  # "Eaê Jarvis", "Olá Jarvis" (falando, ele mesmo diz "Jarvis")
            conferido = None
            if nota < CFG["sensibilidade"]:
                mostrar, audio = quase.passo(nota, janela, time.time())  # chegou perto do "Ei Jarvis"?
                if mostrar: tela.quase(mostrar, CFG["sensibilidade"]); telemetria.chamado("ei", mostrar, None, quase=True)  # mostra uma vez, quando a fala acaba
                if audio and not FALANDO.is_set():
                    conferido = locutor.parecido(np.concatenate(audio).astype(np.float32) / 32768)
                    if conferido >= max(locutor.limite, locutor.QUASE_VOZ): print(f'[wake] quase ({quase.nota:.2f}), mas é a sua voz (parece {conferido:.2f}): atendi'); nota, via, nota_ei = 1.0, "quase", quase.nota
            if nota < CFG["sensibilidade"]:
                voz.descarregar_se_parado(CFG["minutos_para_descarregar_voz"]); locutor.descarregar_se_parado(CFG["minutos_para_descarregar_voz"])
                if codigo_mudou(): reiniciar_jarvis()
                continue
            print(f"[wake] ouvi \"Ei Jarvis\" com nota {nota:.2f} (limite {CFG['sensibilidade']})")
            if FALANDO.is_set() and not so_dono:  # sem a voz do dono gravada, não dá pra saber se foi você ou a voz dele mesmo
                print("[wake] ignorei: ele estava falando e não tem voz do dono pra conferir"); wake.reset(); continue
            if so_dono:
                p = conferido if conferido is not None else locutor.parecido(np.concatenate(janela).astype(np.float32) / 32768)
                telemetria.chamado(via, nota_ei, p, aceito=p >= locutor.limite)
                if p < locutor.limite:
                    print(f"[voz] não é a voz do dono (parece {p:.2f}, precisa {locutor.limite:.2f}): ignorei"); wake.reset()
                    if insiste.recusou(time.time()): nao_reconheci(p)  # está tentando e ele parece surdo
                    if chamado: chamado.reset()
                    continue
                insiste.atendeu(); insiste_pt.atendeu(); print(f"[voz] é você (parece {p:.2f})")  # pra investigar disparo à toa
            if relogio.silenciar(): print("[relogio] chamou: parei o toque")  # alarme tocando e a pessoa falou com ele
            if PEDIDO[0] and PEDIDO[0].is_alive(): interromper("chamou de novo enquanto ele pensava/falava")
            quase.zera(); muta_call(True); bip(); pre = list(recentes); recentes.clear()  # a call para de ouvir até ele entender o pedido
            if ilha: ilha.ouvindo()
            if ilha and not AVISOU_EXCLUSIVA[0] and acoes.tela_cheia_exclusiva():  # a ilha não consegue aparecer: explica uma vez, sem atrapalhar o jogo
                AVISOU_EXCLUSIVA[0] = True; print("[ilha] jogo em tela cheia exclusiva: a ilha não aparece por cima (a voz funciona normal)")
                try: bandeja.aviso("A ilha não aparece nesse modo", "O jogo está em tela cheia exclusiva. Pra ver a ilha por cima, use \"Tela cheia em janela\" (sem bordas) nas opções de vídeo do jogo. A voz funciona normal.")
                except Exception: pass
            if not TEXTO:  # enquanto a pessoa fala: voz e IA já vão carregando (a resposta não espera modelo)
                try: voz.preparar()
                except Exception as e: print("[voz] preparar:", repr(e))
                cerebro.aquecer(CFG)
            f = ""
            try:
                try: f = escutar(pre)
                finally: muta_call(False)  # entendeu o pedido: a call volta a ouvir antes dele executar e responder
                print("Você:", f if f else "(nada: disparo à toa ou fala muito baixa)")
            except Exception as e: print("[erro] ouvindo:", repr(e)); telemetria.erro(e, "ouvindo")
            if f:
                if ilha: ilha.entendi(f)
                PEDIDO[0] = threading.Thread(target=_roda_pedido, args=(f, GERACAO[0]), daemon=True, name="pedido"); PEDIDO[0].start()  # o laço volta a ouvir na hora
            else:
                VIGIA.nao_ouviu()
                if ilha: ilha.ocioso(3)
            esvaziar(); wake.reset()
            if chamado: chamado.reset()

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: pass
