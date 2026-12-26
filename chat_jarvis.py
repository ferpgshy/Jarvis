"""A ponte entre o Jarvis e o chat: abrir por voz, bandeja, launcher e atalho; o que o chat pede pra fazer no PC (sempre por regra, com desfazer);
o microfone da janela; e o chat rápido com o texto marcado. As regras de fala são leves: o motor do chat só carrega quando alguém usa."""
import ctypes, datetime, os, pathlib, re, subprocess, sys, threading, time

# ---------- o que a pessoa fala ----------
_ANTES = r"(?:(?:ai|agora|entao|por favor|pode|poderia|consegue|da pra|voce pode|me|por gentileza|ja)\s+)*"
_DEPOIS = r"(?:\s+(?:ai|agora|por favor|pra mim|pra gente|de novo|rapidinho|jarvis|mano|cara|na tela|aqui|entao|por gentileza))*"
_ART = r"(?:(?:o|a|os|as|meu|minha|meus|minhas|nosso|nossa|nossas|seu|sua|teu|tua|esse|essa|aquele|um|uma|todas?)\s+)*"
_DELE = r"(?:\s+(?:do jarvis|com (?:o )?jarvis|com voce|com a ia|contigo|de texto|por texto|escrito|por escrito|da ia|do qwen|com a gente|antig[ao]s?|anterior(?:es)?|salv[ao]s?|guardad[ao]s?|passad[ao]s?))*"
_CHAT = rf"{_ART}(?:chat|chats|bate ?-?papo|conversas?|historico d[aeo]s? (?:conversas?|chat)|(?:janela|tela|parte|aba) d[aeo]s? (?:chat|bate ?-?papo|conversas?)){_DELE}"
_ABRE = (r"(?:abr\w*|mostr\w*|cham\w*|pux\w*|traz\w*|traga|exib\w*|inici\w*|carreg\w*|bot\w*|coloc\w*|poe|acess\w*|entr\w* (?:n[oa]s?|em)|vai (?:pr[oa]s?|n[oa]s?|para o)|vamos (?:pr[oa]s?|n[oa]s?)|bora (?:pr[oa]s?|n[oa]s?)|me leva (?:pr[oa]s?|n[oa]s?|ate)|"
         r"quero (?:abrir|ver|usar|acessar|ir (?:pr[oa]s?|n[oa]s?)|entrar (?:n[oa]s?|em)|o|a)|queria (?:abrir|ver|usar)|preciso (?:d[oa]s?|abrir|ver|usar)|deixa eu (?:ver|abrir|usar)|cade|ver)")
ABRIR = re.compile(rf"{_ANTES}{_ABRE}\s+(?:ai\s+)?{_CHAT}{_DEPOIS}|(?:o\s+)?chat(?: do jarvis)?{_DEPOIS}")
ESCREVER = re.compile(rf"{_ANTES}(?:quero|queria|prefiro|vou|posso|da pra|vamos|bora|quero te|gostaria de)\s+(?:te\s+)?(?:digitar|teclar)(?: (?:com|pra) (?:voce|o jarvis|vc))?{_DEPOIS}|{_ANTES}(?:(?:quero|queria|prefiro|vou|posso|vamos|bora|gostaria de)\s+)?(?:(?:falar|conversar|papear|trocar ideia|bater papo|perguntar)(?: (?:com|contigo|pra)(?: (?:voce|o jarvis|vc))?)? (?:por texto|por escrito|digitando|escrevendo|no teclado|pelo teclado|no chat|pelo chat|por mensagem)){_DEPOIS}")
FECHAR = re.compile(rf"{_ANTES}(?:fech\w*|escond\w*|tir\w*|sai\w* d[oa]|minimiz\w*|some com|encerr\w*)\s+{_CHAT}{_DEPOIS}")
RAPIDO = re.compile(rf"{_ANTES}(?:{_ABRE}\s+)?{_ART}(?:chat rapido|chatinho|janelinha(?: d[oe] (?:chat|jarvis|conversa))?|pergunta rapida|bate ?-?papo rapido){_DEPOIS}")
MEMORIA = re.compile(rf"{_ANTES}(?:{_ABRE}\s+{_ART}(?:memorias?|lembrancas?)(?: d[oa] (?:jarvis|chat))?|(?:{_ABRE}\s+)?(?:o\s+)?que (?:e que )?(?:voce|vc|o jarvis|tu) (?:ja )?(?:sabe|lembra|guardou|aprendeu|decorou|conhece) (?:de|sobre|a respeito de) mim){_DEPOIS}")
GUARDA = re.compile(r"(?:(?:guard|salv|grav|registr|bot|coloc|poe|anot)\w*\s+(?:(?:isso|ai|essa)\s+)*na (?:sua |tua |minha )?memoria|(?:lembr|decor|memoriz)\w*\s+(?:(?:sempre|pra sempre|isso|ai|bem)\s+)*(?=que (?:eu (?!tenho que|preciso|vou)|meu|minha|meus|minhas|nosso|nossa)\b))(?:\s*[:,]?\s*(?:que|o seguinte|isso))*\s*[:,]?\s*(.*)")

# a conversa ao vivo: "vamos conversar", "liga a conversa ao vivo", "bora trocar uma ideia no code"
_BORA = r"(?:(?:vamos|vamo|vamu|vambora|bora|boa|bola|simbora|partiu|quero|quer|queria|gostaria de|t?o querendo|estou querendo|(?:t?o|estou|ta) a ?fim de|precis[oa]?|posso|podemos|(?:a gente )?pode(?:ria)?|da pra|vem|que tal|topa|e hora de|hora de)\s+(?:a gente\s+)?(?:ficar\s+)?(?:a (?=conversar))?)"
_COMIGO = r"(?:com (?:voce|vc|vce|o jarvis|a ia)|contigo|comigo|com a gente)"
_PAPEAR = r"(?:conversar?|conversando|papear|prosear|bater (?:um |uns |o )?(?:bate ?-?)?papos?|levar (?:um |uma )(?:papo|ideia|prosa)|t(?:r)?ocar (?:uma |umas |um )?(?:ideias?|papo)|ter (?:uma conversa|um papo))"
_PAPEIA = r"(?:conversa|converse|papeia|proseia|ba(?:t[ae]|ixe) (?:um )?papo|tr?oca (?:uma |umas )?ideias?|troque (?:uma |umas )?ideias?|lev[ae] (?:um papo|uma ideia))"
_FALANDO = r"(?:ao vivo|a vivo|por vo[zs]|de vo[zs]|com vos|na voz|com a voz|vivo|por fala|falando|conversando|falad[ao]|em tempo real|sem parar|direto|continu[ao])"
_SOLTO = rf"(?:\s+(?:{_COMIGO}|{_FALANDO}|a gente|(?:so )?nos dois|juntos|um pouco|um pouquinho|um bocado|de boa|hoje|ligad[ao]|ativad[ao]|ai|agora|entao|aqui|por favor|por gentileza|pra mim|rapidinho|de novo|jarvis|mano|cara))*"
_CODE = r"(?:code|cod|coude?|kode?|codigo|modo code|coach|couch|[kc]ude?)"
_ONDE = rf"(?:\s+(?P<code>(?:la |aqui )?(?:no|pelo|dentro do|com o|do|n[ao] (?:aba|janela|parte|tela) d[oe]) {_CODE}))?"
_LIGA = r"(?:(?:abr|lig|ativ|inici|comec|entr|coloc|bot|habilit|acion|cham|pux|volt|mostr)\w*|poe|quero|quer|queria|preciso d[ao]|(?:vamos|bora|vai) (?:pr[ao]|para [oa])|pode (?:abrir|ligar|ativar|iniciar|comecar))"
_AVIVO = rf"(?:(?:modo (?:de )?)?(?:convers[ae]r?|convete|conversacao|bate ?-?papo|papo|chat|t?chete?|microfone) {_FALANDO}|modo (?:de )?(?:convers[aeo]r?|convete|conversacao|bate ?-?papo|papo)|(?<=um )(?:bate ?-?papo|papo)|(?<=uma )conversa(?= {_COMIGO}))"
VIVO = re.compile(rf"{_ANTES}(?:{_BORA}?{_PAPEAR}{_SOLTO}|{_PAPEIA}\s+(?:{_COMIGO}|{_FALANDO}){_SOLTO}|{_BORA}(?:te )?falar\s+(?:{_COMIGO}|ao vivo){_SOLTO}|quer falar com (?:voce|vc){_SOLTO}|(?:(?:fala|fale|falar)(?:\s+{_COMIGO})?|{_COMIGO})\s+ao vivo{_SOLTO}"
                  rf"|(?:{_LIGA}\s+(?:ai\s+)?)?(?:(?:o|a|um|uma|no|na|em|esse|essa|nosso|nossa)\s+)*{_AVIVO}{_SOLTO}"
                  rf"|(?:(?:fica|fique|continu[ae]|segue|siga)\s+(?:so )?(?:me )?(?:ouvindo|escutando)|me (?:ouve|ouca|escuta|escute)\s+(?:sem parar|direto|o tempo todo))(?:\s+(?:sem parar|direto|o tempo todo|sempre|eu falar|o que eu (?:falo|falar|disser)))?{_SOLTO}"
                  rf"){_ONDE}{_SOLTO}")
VIVO_CODE = re.compile(rf"{_ANTES}{_BORA}?(?:programar|a?codar|codificar|desenvolver|mexer|trabalhar)(?:\s+(?:n[oa]s?|em) (?:(?:meu|nosso|seu|esse|um) )?(?:{_CODE}|projeto|site|programa|app))?\s+{_FALANDO}{_SOLTO}{_ONDE}{_SOLTO}")

# o acesso remoto: "abre o acesso remoto", "quero usar o chat no celular", "mostra o QR do celular"
_NOCEL = r"(?:n[oa]|pel[oa]|com o|do|em|num|de) (?:(?:meu|minha|outro|outra|seu|um|uma) )?(?:celular|telefone|smartphone|iphone|android|tablet|ipad|note(?:book)?|laptop|pc|computador|aparelho|navegador|lugar)"
_LONGE = rf"(?:de longe|a distancia|remot(?:o|amente)|(?:de )?fora de casa|na rua|{_NOCEL.replace('|pc|computador', '')}|(?:n|d|pel)?(?:o|um|em|e) outro (?:pc|computador|aparelho|lugar)|pelo site|pela (?:web|internet))"
_ISTO = r"(?:o (?:meu |seu )?(?:chat|jarvis|code)(?: do jarvis)?|n?o (?:chat|jarvis|code)|voce|vc|te)"
_FAZER = r"(?:us(?:o|ar)|abr(?:o|ir)|acess(?:o|ar)|entr(?:o|ar)|bot(?:o|ar)|coloc(?:o|ar)|ve(?:jo|r)|mex(?:o|er)|fal(?:o|ar)|convers(?:o|ar)|cham(?:o|ar)|control(?:o|ar)|conect(?:o|ar)|lig(?:o|ar))"
REMOTO = re.compile(rf"{_ANTES}(?:(?:(?:{_ABRE}|{_LIGA}|(?:des)?(?:lig|ativ|habilit)\w*|config\w*|quero|queria|como (?:funciona|(?:eu )?(?:us|abr|lig|acess|ativ|config)\w*))\s+(?:ai\s+)?)?{_ART}(?:(?:pagina|tela|parte|aba|janela) d[oe] )?(?:acesso (?:remoto|a distancia|de longe|pelo celular|no celular)|controle remoto d[oe] (?:chat|jarvis|code))(?: d[oe] (?:jarvis|chat|code|celular))?"
                    rf"|(?:(?:como (?:e que )?(?:eu |que eu |faco pra |faz pra |da pra )?|quero (?:te )?|queria (?:te )?|da pra (?:te )?|posso (?:te )?|preciso (?:te )?|tem como (?:te )?)){_FAZER}\s+(?:{_ISTO}\s+)?(?:com (?:voce|o jarvis|a ia) )?{_LONGE}"
                    rf"|{_FAZER}\s+{_ISTO}\s+{_LONGE}"
                    rf"|{_ABRE}\s+(?:ai\s+)?(?:o (?:meu |seu )?)?(?:chat|jarvis|code)(?: do jarvis)? {_LONGE}"
                    rf"|(?:conect\w*|lig\w*|vincul\w*|pare\w*|adicion\w*|coloc\w*|permit\w*|libera?\w*) {_ART}(?:outro |novo )?(?:celular|telefone|iphone|tablet|aparelho|notebook)(?: novo)? (?:n?o (?:jarvis|chat)|a?o jarvis|com (?:voce|o jarvis)|pra (?:usar|entrar|acessar) (?:n?o |pelo )?(?:chat|jarvis))"
                    rf"|{_ABRE}\s+(?:ai\s+)?{_ART}qr(?: ?code| ?cod)?(?: (?:d[oe]|pr[ao]|para o) (?:meu )?(?:celular|telefone|chat|jarvis|acesso remoto|entrar|entrar no chat))?){_DEPOIS}")

def regra(t):
    t = t.strip(" .!?")
    if REMOTO.fullmatch(t): return ("chat", {"cmd": "remoto"})
    if RAPIDO.fullmatch(t): return ("chat", {"cmd": "rapido"})
    if ABRIR.fullmatch(t) or ESCREVER.fullmatch(t): return ("chat", {"cmd": "abrir"})
    m = VIVO.fullmatch(t)
    if m or VIVO_CODE.fullmatch(t): return ("chat", {"cmd": "vivo", "onde": "code" if not m or m.group("code") else ""})
    if MEMORIA.fullmatch(t): return ("chat", {"cmd": "memoria"})
    if FECHAR.fullmatch(t): return ("chat", {"cmd": "fechar"})
    m = GUARDA.fullmatch(t)
    if m: return ("chat", {"cmd": "guardar", "texto": m.group(1).strip()})
    if _DE_CRIAR.search(t):  # "cria uma imagem de um gato astronauta": ele faz no chat, que é onde dá pra ver
        import pintor
        q = pintor.quer(t)
        if q and q["o"] in ("imagem", "video", "sabe", "vazio"): return ("chat", {"cmd": "criar", "texto": t, **({"onde": "sabe"} if q["o"] == "sabe" else {})})
    return None
_DE_CRIAR = re.compile(r"\b(?:cri[ae]\w*|ger[ae]\w*|fa[zcç]\w*|desenh\w*|pint[ae]\w*|ilustr\w*|mont[ae]\w*|quer\w*|precis\w*|consegue|pode|sabe|tem como|da pra|imagin\w*)\b|^(?:uma? )?(?:imagem|foto|desenho|video|animacao) de um")


# ---------- o que a fala faz ----------
CFG = {}; _E = {"dados": None, "em_jogo": lambda: False, "thread": 0}
JOGO = "Tem jogo em tela cheia. Não abro o chat agora pra não te tirar da partida. Sai dele e me pede de novo."

def comando(cmd="abrir", texto="", onde=""):
    if cmd == "guardar":
        import chat
        if not texto: return "Guardar o quê? Fala assim: guarda na memória que eu prefiro andar a pé."
        if chat.SEGREDO.search(texto): return "Isso parece senha ou documento. Não guardo esse tipo de coisa."
        f = chat.como_fato(texto)
        import memoria; chat.disco().nova_memoria(f, None, "Você pediu por voz", memoria.quem_e_o_assunto(f), 5); return "Guardei na memória. " + f
    if cmd == "fechar": return "" if fechar_janela() else "O chat não tá aberto."
    if cmd == "criar": return criar(texto, onde == "sabe")
    if _E["em_jogo"](): return JOGO
    if cmd == "rapido": return rapido()
    if cmd == "vivo": return ao_vivo(onde)
    import chat_servidor
    return chat_servidor.abrir(cmd if cmd in ("memoria", "remoto") else "")

def criar(texto, pergunta=False):
    """"Ei Jarvis, cria uma imagem de...": vira uma conversa no chat, que abre já com ela se formando."""
    import estudio, pintor
    q = pintor.quer(texto) or {}; qual = "video" if q.get("o") == "video" or q.get("video") else "imagem"; a = estudio.aguenta(); coisa = "vídeo" if qual == "video" else "imagem"
    if not a[qual]: return f"Aqui no seu PC eu não consigo criar {coisa}. " + a["porque"]
    if pergunta: return "Crio sim, " + ("imagem e vídeo." if a["video"] else "imagem.") + " Fala assim: cria uma imagem de um gato na lua."
    if q.get("o") == "vazio": return "De quê? Fala assim: cria uma imagem de um gato na lua."
    if _E["em_jogo"](): return "Tem jogo aberto, e criar isso usa a placa de vídeo inteira. Sai dele e me pede de novo."
    import chat_servidor
    c, _ = chat_servidor._pedido({"texto": texto}); chat_servidor.abrir(c)
    return ("Criando. Vai aparecer no chat." if estudio.tem(qual) else f"Falta baixar o gerador de {coisa}. Abri o chat, é só clicar em baixar.")

def ao_vivo(onde="", abre=True):
    """"Vamos conversar": a janela abre (ou vem pra frente) e a página liga a conversa ao vivo sozinha, na conversa que estiver nela. O microfone só abre depois que ele acaba de falar."""
    import chat, chat_servidor
    if not chat.GANCHO["viva"]: return "Agora eu não estou usando o microfone, então não dá pra conversar ao vivo."
    if abre: chat_servidor.abrir()
    chat_servidor._E["vivo"] = (onde or "aqui", time.time()); return "Bora. Depois do apito, é só falar."

def fechar_janela():
    import chat_servidor
    h = chat_servidor.janela()
    if h: ctypes.WinDLL("user32").PostMessageW(ctypes.c_void_p(h), 0x0010, 0, 0)  # WM_CLOSE: igual clicar no X
    return bool(h)


# ---------- o que o chat pede pra fazer no PC ----------
FONTES = {"clima": ("Open-Meteo", "https://open-meteo.com/", "Previsão do tempo consultada agora."), "cotacao": ("AwesomeAPI (câmbio)", "https://docs.awesomeapi.com.br/api-de-moedas", "Cotação consultada agora.")}
FEITO = {"pausar": "Pausei.", "tocar": "Tocando.", "proxima": "Passei pra próxima.", "anterior": "Voltei uma.", "retomar": "Tocando de novo.", "abrir": "Abri.", "site": "Abri no navegador.", "youtube": "Abri no YouTube.", "volume": "Volume ajustado.", "fechar": "Fechei."}

def executa(acao, args, confirmado=False):
    """Roda uma ação que a REGRA entendeu (nunca a IA). O que é perigoso volta como pergunta; só roda se a pessoa clicar em Confirmar."""
    import acoes, chat_servidor, notas, relogio, telemetria
    if chat_servidor.de_longe() and (acao == "area" or acao == "chat" and args.get("cmd") == "vivo"):  # ouvir a sala e ler o que foi copiado é de quem está na frente do PC
        return {"texto": "O que foi copiado no PC eu não mostro no acesso remoto. Isso só dá pra ver lá." if acao == "area" else "No acesso remoto, a conversa ao vivo começa no botão de onda, aqui embaixo. Assim quem ouve é o microfone deste aparelho, e não o do PC."}
    if acao == "_desfaz": return {"ok": _desfaz(args)}
    if acao == "chat" and args.get("cmd") == "vivo":
        import conversa_voz
        return {"texto": "Já estamos conversando. É só falar." if conversa_voz.AGORA[0] else ao_vivo(args.get("onde") or "", abre=False)}
    if acao == "chat": return {"texto": "Você já tá nele." if args.get("cmd") in ("abrir", "rapido") else "Tá no botão Memória, aí do lado." if args.get("cmd") == "memoria" else ("Você já está usando ele agora. Quem entra e quem sai fica em Acesso remoto, na janela do Jarvis, no PC." if chat_servidor.de_longe() else "É no botão Acesso remoto, aí do lado: tem o QR pro celular, o endereço pra outro computador e quem já pode entrar.") if args.get("cmd") == "remoto" else "É só trocar de página no menu da esquerda, ou fechar a janela."}
    if acao == "responder": return {"texto": args.get("texto", "")}
    if acao == "hora": a = datetime.datetime.now(); return {"texto": f"{'É' if a.hour == 1 else 'São'} {a.hour}h{a.minute:02d}."}  # escrito, "17 e 06" fica estranho
    if acao not in acoes.FUNCOES: return {"texto": "Isso só dá pra pedir por voz."}
    p = acoes.pergunta_antes(acao, args, do_cerebro=True)
    if p and not confirmado: return {"pergunta": p}
    antes = {a["id"] for a in relogio.AVISOS}; n = len(notas._dados()["notas"])
    try: r = acoes.FUNCOES[acao](**args) or ""
    except Exception as e: print(f"[chat] {acao}: {e!r}"); telemetria.erro(e, f"chat: ação {acao}"); return {"texto": "Deu erro e eu não fiz isso."}
    novos = [a["id"] for a in relogio.AVISOS if a["id"] not in antes]
    if acao == "relogio" and novos: return {"texto": r, "cartao": {"titulo": {"timer": "Timer ligado", "alarme": "Alarme marcado"}.get(args.get("cmd"), "Lembrete criado no Jarvis"), "detalhe": r, "icone": "relogio", "desfaz": {"relogio": novos}}}
    notas_ = notas._dados()["notas"]
    if acao == "nota" and len(notas_) > n: return {"texto": r, "cartao": {"titulo": "Anotado", "detalhe": notas_[-1]["texto"], "icone": "nota", "desfaz": {"nota": notas_[-1]}}}
    d = {"texto": r or FEITO.get(args.get("cmd")) or FEITO.get(acao, "Feito.")}
    if acao in FONTES and r and not r.startswith(("Não", "Deu")): s, u, t = FONTES[acao]; d["fonte"] = {"titulo": s, "site": s, "url": u, "trecho": t + "\n" + r}
    return d

def _desfaz(o):
    import notas, relogio
    if o.get("relogio"):
        with relogio._T: tem = [a for a in relogio.AVISOS if a["id"] in o["relogio"]]; [relogio.AVISOS.remove(a) for a in tem]; relogio._salva()
        return bool(tem)
    if o.get("nota"):
        with notas._T:
            d = notas._dados(); i = next((k for k in range(len(d["notas"]) - 1, -1, -1) if d["notas"][k] == o["nota"]), None)
            if i is None: return False
            d["notas"].pop(i); notas._salva(d); return True
    return False


# ---------- o texto marcado em outro programa ----------
def marcado():
    """O texto que a pessoa selecionou no programa da frente, pela acessibilidade do Windows: não aperta tecla nenhuma nem mexe no Ctrl+C dela."""
    saida = [""]
    def f():
        try:
            import comtypes, comtypes.client
            comtypes.CoInitialize(); comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen import UIAutomationClient as U
            a = comtypes.client.CreateObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=U.IUIAutomation); e = a.GetFocusedElement(); anda = a.ControlViewWalker
            for _ in range(6):
                if not e: return
                if e.CurrentIsPassword: return  # campo de senha: nem olha
                p = e.GetCurrentPattern(10014)  # TextPattern
                if p:
                    s = p.QueryInterface(U.IUIAutomationTextPattern).GetSelection(); t = "\n".join(s.GetElement(i).GetText(6000) for i in range(s.Length)).strip()
                    if t: saida[0] = t; return
                e = anda.GetParentElement(e)
        except Exception as x: print("[chat] texto marcado:", type(x).__name__)
    t = threading.Thread(target=f, daemon=True); t.start(); t.join(1.2); return saida[0][:6000]


# ---------- chat rápido ----------
def _launcher(): p = pathlib.Path(os.environ.get("JARVIS_LAUNCHER") or _E["dados"].parent / "Jarvis-Launcher.exe"); return p if p.exists() else None

def rapido():
    """A janelinha no alto da tela. O convite vai pela variável de ambiente do processo (não aparece na lista de tarefas)."""
    import chat_servidor
    if _E["em_jogo"](): return JOGO
    t = marcado(); lanc = _launcher()
    if not lanc: return chat_servidor.abrir()
    chat_servidor._E["marcado"] = t; base = chat_servidor.endereco()
    subprocess.Popen([str(lanc), "/rapido"], cwd=str(lanc.parent), env={**os.environ, "JARVIS_CHAT": base}, creationflags=0x00000008); return ""

def _mods(teclas, vks):
    """"ctrl+alt+j" -> (modificadores, tecla) do RegisterHotKey."""
    ps = [p.strip() for p in str(teclas or "").lower().split("+") if p.strip()]; m = {"alt": 1, "ctrl": 2, "control": 2, "shift": 4, "win": 8}
    mod = sum(m[p] for p in dict.fromkeys(ps) if p in m); resto = [p for p in ps if p not in m]; v = vks(resto[0]) if len(resto) == 1 else None
    return (mod, v[0]) if mod and v else None

def atalho(vks):
    """O atalho do chat rápido (padrão Ctrl+Alt+J). Trocar no launcher vale na hora."""
    u = ctypes.WinDLL("user32", use_last_error=True); from ctypes import wintypes as W
    def laco():
        _E["thread"] = ctypes.windll.kernel32.GetCurrentThreadId(); msg = W.MSG(); u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0); marcou = False
        def marca():
            nonlocal marcou
            if marcou: u.UnregisterHotKey(None, 1); marcou = False
            k = _mods(CFG.get("chat_atalho", "ctrl+alt+j"), vks)
            if k: marcou = bool(u.RegisterHotKey(None, 1, k[0] | 0x4000, k[1])); print("[chat] atalho", CFG.get("chat_atalho"), "ligado" if marcou else "já é de outro programa: escolhe outro no launcher")
        marca()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0400 + 7: marca()
            elif msg.message == 0x0312:  # WM_HOTKEY
                if _E["em_jogo"](): print("[chat] atalho com jogo na tela: não abri"); continue
                threading.Thread(target=_seguro, args=(rapido,), daemon=True).start()
    threading.Thread(target=laco, daemon=True, name="atalho-chat").start()
def atalho_mudou(*_):
    if _E["thread"]: ctypes.WinDLL("user32").PostThreadMessageW(_E["thread"], 0x0400 + 7, 0, 0)
def _seguro(f):
    try: return f()
    except Exception as e: print("[chat]", repr(e)); import telemetria; telemetria.erro(e, "chat: abrir")


# ---------- ligar ----------
def erro_do_chat(t):
    import chat_servidor
    return chat_servidor.Erro(t, 409)
def ligar(cfg, dados, em_jogo, ouve, nucleo=None, avisa=None, viva=None, transcreve=None, audio=None, launcher=None):
    """Chamado uma vez, na abertura. Não sobe servidor nem abre arquivo: isso só na primeira vez que o chat é usado."""
    import cerebro, chat, telemetria
    global CFG
    CFG = cfg; _E.update(dados=dados, em_jogo=em_jogo); chat.iniciar(dados / "chat", cfg)
    def faz(acao, args, confirmado=False):
        if acao == "nucleo" and nucleo: return {"texto": (nucleo.abrir() if args.get("abrir", True) else nucleo.fechar()) or "Feito."}
        return executa(acao, args, confirmado)
    chat.GANCHO.update(executa=faz, ouve=ouve, viva=viva, erro=telemetria.erro, jogo=em_jogo, transcreve=transcreve, audio=audio, launcher=launcher or (lambda *p: None)); cerebro.AO_LEMBRAR[0] = chat.da_voz
    if (dados / "chat" / "chrome.json").exists():  # a pessoa ligou o Chrome: a extensão reconecta sozinha
        import navegador
        threading.Thread(target=_seguro, args=(navegador.ligar,), daemon=True).start()
    def volta():
        import chat_servidor
        if chat_servidor.janela(): chat_servidor.ligar()
    if (dados / "chat" / "porta.json").exists(): threading.Thread(target=_seguro, args=(volta,), daemon=True).start()  # o Jarvis atualizou ou reiniciou com o chat aberto: a janela volta a responder sozinha
    if avisa: import copiloto; copiloto.AVISO[0] = avisa  # a ilha mostra quando ele está mexendo no PC

def liga_a_ponte(cfg, dados, em_jogo, avisa):
    """O acesso remoto: este PC passa a ouvir os navegadores que a pessoa permitiu. Precisa da conta ligada no launcher; sem ela, não faz nada."""
    import ponte
    def pede(p):
        """Um navegador novo quer entrar. O número só pode ser conferido na janela do chat, então ela abre; com jogo na tela, só um aviso."""
        if p.get("entrou"): avisa(p["entrou"] + " entrou pelo acesso remoto"); return
        if em_jogo(): avisa("Tem um aparelho pedindo pra entrar pelo acesso remoto. Pra ver, abre o chat do Jarvis."); return
        import chat_servidor
        threading.Thread(target=_seguro, args=(chat_servidor.abrir,), daemon=True).start()
    import atexit; atexit.register(ponte.ligar(dados, cfg, pede, em_jogo).para)  # fechou o Jarvis: quem está no site fica sabendo na hora

def ponte_mudou():
    p = sys.modules.get("ponte"); p and p.AGORA[0] and p.AGORA[0].mexeu()

def ouve_o_launcher(evento):
    """O botão Chat do launcher avisa por um evento com nome."""
    import chat_servidor
    evento("Local\\JarvisChat", lambda: _seguro(chat_servidor.abrir)); evento("Local\\JarvisChatEdge", lambda: _seguro(chat_servidor._pelo_edge))  # o segundo: a página não abriu dentro do launcher
