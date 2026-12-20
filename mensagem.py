"""Mandar mensagem por voz no Discord ou no WhatsApp (os apps do PC, com a sua conta).
Seguro: com jogo em tela cheia não faz nada; ele abre a conversa, ESCREVE sem mandar e pergunta "Mando?". Só aperta Enter depois do seu "sim".
No Discord ele confere pelo título da janela se abriu a conversa certa; no WhatsApp confere se o cursor está na busca antes de digitar o nome."""
import ctypes, os, re, time, unicodedata
from ctypes import wintypes

u32 = ctypes.windll.user32
APPS = {"discord": ({"discord.exe"}, "discord://-/channels/@me"), "whatsapp": ({"whatsapp.exe", "whatsapp.root.exe"}, "whatsapp://")}
NOME_APP = {"discord": "Discord", "whatsapp": "WhatsApp"}

def _n(t): return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")).strip()

def janela(exes, janelas):
    """A maior janela visível do app (janelas = acoes.janelas: [(hwnd, título, exe)])."""
    achadas = [(h, t) for h, t, e in janelas() if e.lower() in exes and t.strip()]
    if not achadas: return None, ""
    def area(h):
        r = wintypes.RECT(); u32.GetWindowRect(h, ctypes.byref(r)); return (r.right - r.left) * (r.bottom - r.top)
    return max(achadas, key=lambda x: area(x[0]))

def mesma_conversa(nome, titulo):
    """A conversa aberta é a da pessoa pedida? Aceita o usuário no lugar do nome que aparece ("nossogrupo22" e "@Nosso Grupo - Discord")."""
    alvo, tit = _n(nome).split(), _n(re.sub(r"\s*[-|]\s*Discord\s*$", "", titulo))
    if not alvo or not tit or tit == "discord": return False
    if alvo[0] in tit.split() or (len(alvo[0]) >= 3 and alvo[0] in tit): return True
    junto = lambda x: re.sub(r"\d+$", "", x.replace(" ", ""))
    a, b = junto(" ".join(alvo)), junto(tit); return len(a) >= 5 and a == b

def focar(h):
    if u32.IsIconic(h): u32.ShowWindow(h, 9)  # SW_RESTORE
    u32.keybd_event(0x12, 0, 0, 0); u32.keybd_event(0x12, 0, 2, 0)  # Alt solto: o Windows deixa trocar a janela da frente
    u32.SetForegroundWindow(h); time.sleep(0.35)
    return u32.GetForegroundWindow() == h

def _focado_uia():
    """(nome, tipo) do campo com o cursor, pela Automação da Interface do Windows (só lê)."""
    try:
        import comtypes, comtypes.client
        comtypes.CoInitialize()
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen.UIAutomationClient import CUIAutomation, IUIAutomation
        ui = comtypes.client.CreateObject(CUIAutomation, interface=IUIAutomation); e = ui.GetFocusedElement()
        return (e.CurrentName or ""), e.CurrentControlType
    except Exception: return "", 0

def completa(app, nome, texto, perguntar):
    """Pergunta só o que faltou: pra quem, o quê e em qual app. None = a pessoa não respondeu ou desistiu."""
    for falta, p in ((nome, "Pra quem?"), (texto, "O que eu escrevo?"), (app, "No Discord ou no WhatsApp?")):
        if falta: continue
        r = (perguntar(p) or "").strip(" .!,")
        if not r or re.fullmatch(r"(?:nao|nada|esquece|cancela|deixa|deixa pra la|ninguem)(?: .*)?", _n(r)): return None
        if p.startswith("Pra"): nome = re.sub(r"(?i)^(?:(?:pro|pra|para|ao)\s+)?(?:(?:o|a)\s+)?", "", r)
        elif p.startswith("O que"): texto = re.sub(r"(?i)^(?:escreve|diz|fala|manda)\s+(?:que\s+)?", "", r)
        else:
            app = "discord" if re.search(r"disc|dis cord", _n(r)) else "whatsapp" if re.search(r"zap|whats|uats|wpp", _n(r)) else ""
            if not app: return None
    return app, nome, texto

def enviar(app, nome, texto, confirmar, em_jogo, janelas, digitar, tecla, espera=0.9, mostra=lambda **d: None):
    """mostra(fase, ...): o cartão da ilha (escrevendo, pronta, enviada, cancelada)."""
    if em_jogo(): return "Tem jogo na tela. Mensagem só fora do jogo, porque eu teria que mexer no teclado."
    if not nome or not texto: return "Fala pra quem e o quê. Por exemplo: manda no Discord pro João, tô chegando."
    exes, url = APPS[app]; h, titulo = janela(exes, janelas)
    if not h:
        os.startfile(url)
        for _ in range(30):
            time.sleep(0.5); h, titulo = janela(exes, janelas)
            if h: break
        else: return f"O {NOME_APP[app]} não abriu."
        time.sleep(2.5)
    if not focar(h): return f"Não consegui trazer o {NOME_APP[app]} pra frente. Não mandei nada."
    if app == "discord":
        tecla("ctrl+k"); time.sleep(0.5); digitar(nome); time.sleep(espera); tecla("enter"); time.sleep(1.0)
        _, titulo = janela(exes, janelas)
        if not mesma_conversa(nome, titulo):
            tecla("esc"); return f"Não achei a conversa com {nome} no Discord. Não mandei nada."
        conversa = re.sub(r"\s*[-|]\s*Discord\s*$", "", titulo).strip(" @#") or nome
    else:
        tecla("ctrl+f"); time.sleep(0.6)
        campo, tipo = _focado_uia()
        if not re.search(r"(?i)pesquis|search|busca", campo):
            tecla("esc"); return "Não consegui abrir a busca do WhatsApp. Não mandei nada."
        digitar(nome); time.sleep(espera + 0.6); tecla("enter"); time.sleep(1.0)
        campo, tipo = _focado_uia()
        if re.search(r"(?i)pesquis|search|busca", campo):  # o cursor continuou na busca: não abriu conversa nenhuma
            tecla("esc"); return f"Não achei {nome} no WhatsApp. Não mandei nada."
        conversa = nome
    cartao = dict(app=app, quem=conversa, onde=f"no {NOME_APP[app]}", hora=time.strftime("%H:%M"))
    mostra(fase="escrevendo", **cartao, texto=texto); digitar(texto)
    fim = "" if texto.rstrip().endswith(("?", "!", ".")) else "."
    mostra(fase="pronta", **cartao, texto=texto)
    if confirmar(f"Escrevi pra {conversa} no {NOME_APP[app]}: {texto}{fim} Mando?"):
        if u32.GetForegroundWindow() != h: return "A janela mudou antes de mandar. Deixei a mensagem escrita lá, sem mandar."
        tecla("enter"); mostra(fase="enviada", **cartao, texto=texto); return "Mandei."
    mostra(fase="cancelada", **cartao, texto="")
    return "Beleza, não mandei. A mensagem ficou escrita lá, é só apagar ou mandar você mesmo."

APP_RE = r"\b(?:n[oa]|pelo|pela|via|no meu|lá no)\s+(discord|whatsapp|whats app|whats|zap zap|zapzap|zap|wpp|uats|uatsap)\b"
PARA = r"(?:pro|pra|para o|para a|para|ao)"
# sem dizer o app ("manda mensagem pro Pedro dizendo que..."): o Jarvis pergunta qual. Só com jeito claro de mensagem e um nome que seja de gente.
NAO_GENTE = re.compile(r"\b(?:mim|me|nos|gente|ele|ela|eles|elas|voce|vc|ia|claude|codex|copilot|antigravity|chatgpt|gpt|gemini|google|youtube|spotify|steam|netflix|jarvis|pc|computador|note|notebook|lixeira|lixo|"
                       r"tela|monitor|janela|aba|lado|esquerda|direita|tras|frente|baixo|cima|pasta|area|nuvem|drive|downloads?|impressora|tv|musica|tudo|todos|isso|isto|call|chamada|jogo|ar|cada|amanha|hoje|depois|"
                       r"agora|daqui|quando|email|fila|playlist|site|navegador|volume|som|horas?|minutos?|segundos?|dia|sempre|casa|banho|cama)\b|\d")
NAO_RECADO = re.compile(r"\b(?:prints?|arquivos?|fotos?|videos?|musicas?|audios?|links?|email|e-mail|codigo|script|planilha|documento|pdf|pasta|janela|texto|toque|jogo|timer|alarme|sinal)\b")
def sem_app(t):
    s = re.sub(r"^(?:jarvis )?(?:(?:eu )?(?:quero|queria|preciso|vou)(?: que voce)? )?", "", t).strip(); m = None
    R = r"(?:(?:uma?|essa|outra) )?(?:mensagem|mensagi|msg|recado)"; DIZ = r"(?:dizendo|falando|escrevendo|avisando|perguntando se|perguntando|com o texto|que diga|que|se)"; P = r"(?:pro|pra|para o|para a|para|ao|no nome d[oa])"
    if re.search(r" perguntando se .+[^?]$", s): s += "?"
    for p in (rf"(?:mand|envi|escrev|deix|pass)\w* {R} {P} (?P<c>.+?) {DIZ} (?P<t>.+)", rf"(?:mand|envi|escrev|deix|pass)\w* {R}(?: {P} (?P<c>\S+(?: \S+)?))?", rf"(?:mand|envi|escrev|deix|pass)\w* {R} {DIZ} (?P<t>.+) {P} (?P<c>\S+)", rf"(?:mand|envi|escrev|deix|pass)\w* {R} {P} (?P<c>\S+) (?P<t>.+)",
              rf"(?:mand|envi|escrev)\w* {P} (?P<c>.+?) {DIZ} (?P<t>.+)", rf"(?:avis|fal|diz|dig|cont|pergunt|respond)\w* {P} (?P<c>.+?) {DIZ} (?P<t>.+)", rf"(?:avis|respond)\w* (?:o |a )?(?P<c>.+?) {DIZ} (?P<t>.+)",
              rf"(?:pro|pra|ao) (?P<c>\S+) (?:que|se) (?P<t>.+)", rf"(?:mand|envi)\w* (?:um|uma) (?P<t>.+?) {P} (?P<c>\S+(?: \S+)?)"):
        m = re.fullmatch(p, s)
        if m: break
    if not m: return None
    g = m.groupdict(); c = re.sub(r"^(?:o|a|meu|minha) | (?:ai|la|ali)$", "", (g.get("c") or "").strip()); txt = re.sub(r"^que ", "", (g.get("t") or "").strip())
    if c and (len(c.split()) > 3 or NAO_GENTE.search(c)): return None
    if not re.search(r"\b(?:mensagem|mensagi|msg|recado)\b", s) and NAO_RECADO.search(txt.split(" pra ")[0] if p.startswith("(?:mand|envi)\\w* (?:um") else ""): return None
    if txt and s.startswith("pergunt") and not txt.endswith("?"): txt += "?"
    return ("mensagem", {"app": "", "nome": c, "texto": txt})

def regra(t):
    m = re.search(APP_RE, t)
    if not m: return sem_app(t)
    app = "discord" if m.group(1) == "discord" else "whatsapp"
    s = re.sub(r"\s+", " ", (t[:m.start()] + " " + t[m.end():])).strip()
    s = re.sub(r"^(?:jarvis\s+)?", "", s)
    pads = [
        rf"^(?:mand|envi|mand)\w*\s+(?:uma?\s+)?(?:mensagem|msg|mensagi|recado|zap)\s+{PARA}\s+(?P<c>.+?)\s+(?:dizendo|falando|escrevendo|com o texto|que)\s+(?P<t>.+)$",
        rf"^(?:mand|envi|escrev)\w*\s+{PARA}\s+(?P<c>.+?)\s+(?:dizendo|falando|escrevendo|a mensagem|uma mensagem|que)\s+(?P<t>.+)$",
        rf"^(?:fal|diz|dig|avis|cont|pergunt)\w*\s+{PARA}\s+(?P<c>.+?)\s+(?:que|se)\s+(?P<t>.+)$",
        r"^(?:avis|respond|cham)\w*\s+(?:o |a |meu |minha |pro |pra |ao )?(?P<c>\S+(?: (?!dizendo|falando|que|pra)\S+)?)\s+(?:dizendo que|dizendo|falando que|falando|que|pra)\s+(?P<t>.+)$",  # "avisa a Ana no WhatsApp que já cheguei"
        rf"^pergunt\w*\s+{PARA}\s+(?P<c>\S+)\s+(?P<t>.+)$",  # "pergunta pro Pedro no WhatsApp: bora jogar hoje?"
        rf"^{PARA}\s+(?P<c>.+?)\s+(?:que|se)\s+(?P<t>.+)$",  # "fala" some na limpeza da enrolação ("fala pro Pedro no Discord que...")
        rf"^(?:respond\w*|responda)\s+(?:o |a |pro |pra |ao )?(?P<c>.+?)\s+(?:dizendo|falando|com|que|escrevendo)\s+(?P<t>.+)$",
        rf"^(?:mand|envi)\w*\s+(?:um|uma)\s+(?P<t>.+?)\s+{PARA}\s+(?P<c>\S+(?:\s+\S+)?)$",
        rf"^(?:mand|envi)\w*\s+(?:uma?\s+)?(?:mensagem|msg|recado)?\s*{PARA}\s+(?P<c>\S+)\s+(?P<t>.+)$",
    ]
    for p in pads:
        x = re.match(p, s)
        if x:
            c = re.sub(r"^(?:o|a|meu|minha|o meu|a minha)\s+|\s+(?:ai|la|ali)$", "", x.group("c")).strip(); txt = re.sub(r"^que\s+", "", x.group("t").strip())
            if s.startswith("pergunt") and not txt.endswith("?"): txt += "?"
            if c and txt: return ("mensagem", {"app": app, "nome": c, "texto": txt})
    if re.match(r"^(?:mand|envi|respond|escrev)\w*", s): return ("mensagem", {"app": app, "nome": "", "texto": ""})
    return None
