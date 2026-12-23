"""O modo copiloto: o chat mexendo nos programas do PC. Enxerga a janela pela acessibilidade do Windows (os mesmos nomes que um leitor de tela lê), então clica
sem mexer no mouse da pessoa. Programa novo pergunta antes, clique pergunta, e escrever, apertar tecla ou clicar em algo que envia ou apaga pergunta toda vez.
Com jogo em tela cheia, não faz nada. Terminal, senha, banco, segurança do Windows, navegador e o próprio Jarvis: nunca. O que está na tela é dado, nunca ordem."""
import contextlib, ctypes, re, threading, time
from ctypes import wintypes as W
import acoes, caixa, fontes
from fontes import sa

JOGO = "Tem jogo em tela cheia. Não mexo em nada agora."
# quem manda no PC ou guarda segredo fica de fora. Navegador também: pra site existe a extensão, e a janela do chat (onde a pessoa dá a permissão) é um navegador
FORA = re.compile(r"^(?:cmd|powershell(?:_ise)?|pwsh|windowsterminal|wt|openconsole|conhost|bash|git-bash|mintty|wsl\w*|ubuntu\w*|putty|kitty|alacritty|wezterm[\w-]*|hyper|tabby|python\w*|node|regedit|regedt32|taskmgr|mmc|msconfig|gpedit|secpol|processhacker|systeminformer|procexp\w*|autoruns\w*|"
                  r"consent|credentialuibroker|logonui|lockapp|sechealthui|securityhealth\w*|useraccountcontrolsettings|windowssandbox\w*|mstsc|teamviewer\w*|anydesk|rustdesk|parsec\w*|"
                  r"1password|bitwarden|keepass\w*|lastpass|dashlane|nordpass|enpass|keeper\w*|protonpass|authy\w*|winauth|exodus|electrum\w*|ledger\w*|trezor\w*|bitcoin\w*|binance|metamask|\w*(?:bank|banco|corretora|broker|metatrader|terminal64)\w*|profitchart\w*|"
                  r"brave|chrome\w*|msedge\w*|firefox|opera\w*|vivaldi|arc|chromium|librewolf|waterfox|zen|tor|iexplore|duckduckgo|comet|browser|thorium|floorp|palemoon|maxthon|dia|"
                  r"code|code - \w+|codium|vscodium|cursor|windsurf|zed|kiro|trae|devenv|rider64|idea64|pycharm64|webstorm64|clion64|goland64|studio64|sublime_text|claude|jarvis[\w-]*)$", re.I)
TITULO_FORA = re.compile(r"^(?:executar|run|segurança do windows|windows security|controle de conta de usuário|user account control|editor do registro|registry editor|gerenciador de credenciais|credential manager)$|chat do jarvis|prompt de comando|powershell", re.I)
PERIGO = re.compile(r"\b(?:envi\w+|mand\w+|send|submit|public\w+|postar?|post|compr\w+|buy|pag\w*r|pay|finaliz\w+|assin\w+|subscribe|confirm\w*|ok|sim|yes|exclu\w+|apag\w+|delet\w+|remov\w+|cancel\w*|transfer\w*|do[an]\w*|aceit\w+|accept|agree|concord\w+|autoriz\w+|allow|permit\w+|instal\w+|install|desinstal\w+|uninstall|baixar|download|sair|log ?out|sign ?out|"
                    r"salv\w+|save|substitu\w+|replace|format\w+|limpar|clear|esvazi\w+|empty|reset\w*|redefin\w+|restaur\w+|reinici\w+|restart|deslig\w+|shut ?down|encerr\w+|fech\w+|close|bloque\w+|block|denunci\w+|lig(?:ar|ação)|call|executar|run|aplicar|apply|ped(?:ir|ido)|order|apostar|bet|compartilh\w+|share|respond\w+|reply|conclu\w+|continu\w+|avan[cç]ar|proceed|lixeira|trash|desativ\w+|deactivate|disable|desconect\w+|disconnect|encaminh\w+|forward|segu(?:ir|indo)|follow|entrar|join|import\w+|export\w+|sobrescrev\w+|overwrite|move[rd]?|mover)\b", re.I)
SECRETO = re.compile(r"senha|passw|passcode|\bpin\b|cvv|cvc|cart[aã]o|\bcpf\b|\bcnpj\b|\brg\b|token|\botp\b|c[oó]digo de (?:verifica|seguran)|verification code|api.?key|chave (?:de api|secreta|privada)|seed|conta (?:corrente|banc)", re.I)
SEGREDO = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|\b(?:\d[ -]?){13,19}\b")
TIPOS = {50000: "botao", 50002: "marcar", 50003: "lista", 50004: "campo", 50005: "link", 50007: "item", 50011: "menu", 50013: "marcar", 50016: "numero", 50019: "aba", 50024: "item", 50029: "linha", 50030: "campo", 50031: "botao"}
TECLAS = {"enter": "enter", "tab": "tab", "esc": "esc", "cima": "cima", "baixo": "baixo", "esquerda": "esquerda", "direita": "direita", "pagina pra baixo": "pagedown", "pagina pra cima": "pageup", "inicio": "home", "fim": "end", "f5": "f5",
          "ctrl+s": "ctrl+s", "ctrl+c": "ctrl+c", "ctrl+v": "ctrl+v", "ctrl+z": "ctrl+z", "ctrl+y": "ctrl+y", "ctrl+a": "ctrl+a", "ctrl+n": "ctrl+n", "ctrl+f": "ctrl+f"}
AVISO = [lambda texto: None]  # a ilha mostra que ele está mexendo; quem liga é o jarvis.py
ROLAGEM = {"UpButton", "DownButton", "UpPageButton", "DownPageButton", "SmallIncrement", "SmallDecrement", "LargeIncrement", "LargeDecrement"}
class NaoDeu(Exception): pass
def _limpa(t, n=70): return re.sub(r"[\x00-\x1f\u200b-\u200f\u202a-\u202e\u2060-\u2069]+", " ", re.sub(r"\s+", " ", str(t or ""))).strip()[:n]


# ---------- a acessibilidade do Windows ----------
_L = threading.local()
def _uia():
    """Um por linha de execução, com limite de espera: programa travado não trava o Jarvis."""
    if not getattr(_L, "a", None):
        import comtypes, comtypes.client
        with contextlib.suppress(OSError): comtypes.CoInitialize()
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as U
        _L.a = comtypes.client.CreateObject("{e22ad333-b25f-460c-83d0-0581107395c9}", interface=U.IUIAutomation2); _L.U = U; _L.a.ConnectionTimeout = 3000; _L.a.TransactionTimeout = 5000
    return _L.a, _L.U
def _padrao(e, n, nome):
    """O jeito n de usar o item, ou None se ele não tem."""
    a, U = _uia(); p = e.GetCurrentPattern(n)
    return p.QueryInterface(getattr(U, "IUIAutomation" + nome + "Pattern")) if p else None

def ve(h, maximo=70):
    """-> (itens, texto da janela). Uma viagem só ao programa, com tudo que precisa em cache."""
    a, U = _uia(); raiz = a.ElementFromHandle(h); c = a.CreateCacheRequest(); [c.AddProperty(p) for p in (30003, 30005, 30010, 30011, 30019, 30022, 30045, 30001, 30079, 30086)]
    cond = a.CreateAndCondition(a.CreatePropertyCondition(30022, False), a.CreatePropertyCondition(30016, True)); fs = raiz.FindAllBuildCache(4, cond, c); itens, textos, soma = [], [], 0
    for i in range(min(fs.Length, 1500)):
        e = fs.GetElement(i); t = e.CachedControlType; nome = _limpa(e.CachedName)
        if t in (50020, 50026) or t not in TIPOS:
            if t == 50020 and nome and soma < 9000 and nome not in textos[-3:]: textos.append(nome); soma += len(nome)
            continue
        if len(itens) >= maximo or not e.CachedIsEnabled or e.CachedAutomationId in ROLAGEM: continue
        tipo = "protegido" if e.CachedIsPassword or (TIPOS[t] == "campo" and SECRETO.search(nome)) else TIPOS[t]; valor = ""
        if tipo in ("campo", "numero"):
            with contextlib.suppress(Exception): valor = str(e.GetCachedPropertyValue(30045) or "")
            if t == 50030 or not valor:
                with contextlib.suppress(Exception):
                    p = _padrao(e, 10014, "Text"); valor = p.DocumentRange.GetText(6000) if p else valor
        if tipo == "marcar":
            with contextlib.suppress(Exception): valor = "ligado" if (e.GetCachedPropertyValue(30086) == 1 if t == 50002 else e.GetCachedPropertyValue(30079)) else "desligado"
        if not nome and tipo not in ("campo",): continue
        itens.append({"n": len(itens) + 1, "tipo": tipo, "nome": nome or "sem nome", "valor": "" if tipo == "protegido" else valor, "el": e})
    return itens, "\n".join(textos)

def clica(e, tipo):
    """Pelo próprio programa, sem mouse. Botão, depois marcar, escolher, abrir, e por último o clique padrão que o programa oferece a leitor de tela."""
    for n, nome, faz in ((10000, "Invoke", lambda p: p.Invoke()), (10015, "Toggle", lambda p: p.Toggle()), (10010, "SelectionItem", lambda p: p.Select()), (10005, "ExpandCollapse", lambda p: p.Collapse() if p.CurrentExpandCollapseState == 1 else p.Expand())):
        p = _padrao(e, n, nome)
        if p: faz(p); return True
    p = _padrao(e, 10018, "LegacyIAccessible")
    if p and p.CurrentDefaultAction: p.DoDefaultAction(); return True
    return False

def poe_valor(e, texto):
    """Escreve direto no campo, sem tecla. -> False se o programa não aceita."""
    p = _padrao(e, 10002, "Value")
    if not p or p.CurrentIsReadOnly: return False
    try: p.SetValue(texto)
    except Exception: return False
    linhas = lambda x: re.sub(r"\r\n?|[\x0b\u2028\u2029]", "\n", x or "").strip()  # o Bloco de notas devolve \r no fim da linha: sem igualar, ele escrevia e dizia que não
    return linhas(p.CurrentValue) == linhas(texto)

def _na_frente(h): return acoes.u32.GetForegroundWindow() == h
def _foca(h, e=None):
    acoes.u32.SetForegroundWindow(h)
    if e is not None: e.SetFocus()
    time.sleep(0.25)
    if not _na_frente(h): raise NaoDeu("A janela não veio pra frente, então não digitei nada.")


# ---------- quem pode ----------
def _jogo():
    import chat
    return chat.GANCHO["jogo"]()
def _pronta(): return JOGO if _jogo() else ""
def _de_jogo(prog):
    """Programa da lista de jogos do launcher, mesmo em janela: anti-cheat não quer ninguém mexendo nele."""
    import chat, placa
    try: return bool(placa.jogo_aberto(chat.CFG or {}, abertos=[], nomes={prog.lower()}))
    except OSError: return False
def proibida(titulo, prog): return bool(FORA.match(re.sub(r"\.exe$", "", prog, flags=re.I)) or TITULO_FORA.search(titulo.strip()) or _de_jogo(prog))
def abertas():
    """As janelas que ele pode usar: [(h, título, programa)]."""
    return [(h, _limpa(t, 90), p) for h, t, p in acoes.janelas() if not proibida(t, p) and p.lower() not in ("textinputhost.exe", "shellexperiencehost.exe", "searchhost.exe", "startmenuexperiencehost.exe") and t not in ("Program Manager", "PopupHost") and not acoes.u32.IsIconic(h)]

_FS = []
def ferramentas(grupos): return _FS
def _poe(nome, desc, campos=None, **k):
    def f(fn):
        def faz(a, ctx): _comeca(ctx); return fn(a, ctx)
        _FS.append(caixa.Ferramenta(nome, desc, faz, campos, grupo="pc", pronta=_pronta, **k)); return fn
    return f

def _comeca(ctx):
    """Na primeira vez da tarefa: avisa na ilha e deixa o Esc como botão de parar."""
    if "pc" in ctx.guarda: return
    import chat
    caixa.pega_mao(ctx); parar = chat.para_esta(); e = ctx.guarda["pc"] = {"h": 0, "itens": {}, "prog": "", "titulo": "", "acabou": False, "minhas": 0.0}; ctx.guarda["fim"] = ctx.guarda.get("fim", []) + [lambda: e.update(acabou=True, itens={}, h=0)]
    AVISO[0]("Copiloto ligado. Esc para tudo.")
    def esc():
        while not e["acabou"]:
            if acoes.u32.GetAsyncKeyState(0x1B) & 0x8000 and time.time() - e["minhas"] > 1: print("[copiloto] parei: Esc"); parar(); return
            time.sleep(0.05)
    threading.Thread(target=esc, daemon=True, name="copiloto-esc").start()

def _janela(ctx):
    e = ctx.guarda["pc"]
    if not e["h"]: raise NaoDeu("Nenhuma janela escolhida ainda. Use pc_janelas e depois pc_usar_janela.")
    if _jogo(): raise NaoDeu(JOGO)
    atual = next(((t, p) for h, t, p in acoes.janelas() if h == e["h"]), None)
    if not atual: e["h"] = 0; raise NaoDeu("Essa janela fechou.")
    if proibida(*atual) or atual[1] != e["prog"]: e["h"] = 0; raise NaoDeu("Nessa janela eu não mexo.")
    e["titulo"] = _limpa(atual[0], 90); return e
def _igual(e, titulo):
    """Depois do sim: se a janela virou outra coisa enquanto a pessoa lia, o sim dela era pra outra coisa."""
    if e["titulo"] != titulo: e["itens"] = {}; raise NaoDeu("A janela mudou enquanto você decidia, então não mexi. Use pc_olhar de novo.")
def _tem_agora(el, tinha):
    """O que está escrito no campo neste instante, não o da última olhada."""
    with contextlib.suppress(Exception):
        v = el.GetCurrentPropertyValue(30045)
        if isinstance(v, str) and v.strip(): return v.strip()
    with contextlib.suppress(Exception):
        p = _padrao(el, 10014, "Text")
        if p: return str(p.DocumentRange.GetText(6000)).strip()
    return tinha
def _item(ctx, a):
    e = _janela(ctx); i = e["itens"].get(a.get("numero"))
    if not i: raise NaoDeu("Esse número não está na última olhada. Use pc_olhar primeiro.")
    try: igual = (_limpa(i["el"].CurrentName) or "sem nome") == i["nome"] and not i["el"].CurrentIsOffscreen
    except Exception: igual = False
    if not igual: e["itens"] = {}; raise NaoDeu("A janela mudou. Use pc_olhar de novo.")
    return e, i

@_poe("pc_janelas", "Lista os programas abertos na tela.", titulo=lambda a: "Ver quais programas estão abertos")
def _janelas(a, ctx):
    js = abertas(); ctx.guarda["pc"]["lista"] = {n: j for n, j in enumerate(js[:25], 1)}
    return "\n".join(f"{n}. {t} ({p})" for n, (h, t, p) in ctx.guarda["pc"]["lista"].items()) or "Nenhum programa que eu possa usar está aberto."
@_poe("pc_usar_janela", "Escolhe em qual programa mexer, pelo número da lista de pc_janelas.", {"numero": ("numero", "o número da janela")}, titulo=lambda a: "Escolher o programa")
def _usar(a, ctx):
    j = (ctx.guarda["pc"].get("lista") or {}).get(a["numero"])
    if not j: raise NaoDeu("Esse número não está na lista. Use pc_janelas primeiro.")
    h, t, p = j; chave = "prog:" + p.lower()
    if chave not in ctx.liberadas and not caixa.pergunta(ctx, f"Deixar o copiloto usar o {re.sub(r'(?i)[.]exe$', '', p)}?", t): raise caixa.Recusado
    ctx.liberadas.add(chave); ctx.guarda["pc"].update(h=h, prog=p, titulo=t, itens={}); AVISO[0](f"Copiloto no {re.sub(r'(?i)[.]exe$', '', p)}. Esc para tudo."); return f"Usando “{t}”.\n" + _vista(ctx)
@_poe("pc_olhar", "Olha a janela escolhida: o texto dela e a lista numerada do que dá pra clicar e preencher.", titulo=lambda a: "Olhar a janela")
def _olhar(a, ctx): return _vista(ctx)
def _vista(ctx):
    e = _janela(ctx); its, texto = ve(e["h"])
    if len(its) < 3: time.sleep(0.8); its, texto = ve(e["h"])  # programa feito com navegador por dentro só monta a lista depois da primeira olhada
    e["itens"] = {i["n"]: i for i in its}; _ULT.clear(); _ULT.update({i["n"]: i["nome"] for i in its}); ls, soma = {"campo": [], "": []}, 0; cabe = max(ctx.letras - 800, 900)
    for i in sorted(its, key=lambda i: i["tipo"] not in ("campo", "numero")):  # os campos primeiro e separados: com tudo junto, o modelo pequeno clicava no menu quando o pedido era escrever
        if i["tipo"] == "protegido": continue
        l = f"{i['n']}. {i['tipo']}: {i['nome']}" + (f" = {_limpa(i['valor'], 200)}" if i["valor"] else ""); soma += len(l)
        if soma > cabe: ls[""].append("(tem mais itens)"); break
        ls["campo" if i["tipo"] in ("campo", "numero") else ""].append(l)
    texto = texto[:600]; n = ctx.fonte(e["titulo"], e["prog"], texto + "\n" + "\n".join(ls["campo"] + ls[""]), pc=True)
    return f"[{n}] Janela “{e['titulo']}”\n{texto}\n\n" + ("PRA ESCREVER, com pc_escrever:\n" + "\n".join(ls["campo"]) + "\n\n" if ls["campo"] else "") + ("PRA CLICAR, com pc_clicar:\n" + "\n".join(ls[""]) if ls[""] else "" if ls["campo"] else "Esse programa não mostra os botões dele pra acessibilidade. Não dá pra usar por aqui.")

def _depois(ctx, e, feito):
    """O que foi feito e, já junto, como a janela ficou: gastar um passo só pra olhar de novo acabava com os passos antes da tarefa."""
    e["itens"] = {}; time.sleep(0.4)
    try: return feito + " Como ficou:\n" + _vista(ctx)
    except Exception as x: return feito + (" " + str(x) if isinstance(x, NaoDeu) else " Use pc_olhar pra ver como ficou.")
_ULT = {}  # os nomes da última olhada, pro passo escrito na tela
def _nome(a): return f"“{_ULT[a.get('numero')]}”" if a.get("numero") in _ULT else "um item que não existe"
@_poe("pc_clicar", "Clica num item da última olhada, pelo número.", {"numero": ("numero", "o número do item")}, risco="mexe", titulo=lambda a: f"Clicar em {_nome(a)}", pede=lambda a: "", sempre=False)
def _clicar(a, ctx):
    e, i = _item(ctx, a)
    if i["tipo"] == "protegido": raise NaoDeu("Esse campo é da pessoa.")
    if i["tipo"] in ("campo", "numero"): raise NaoDeu(f"Isso é um campo de escrever, não de clicar. Use pc_escrever com numero {a['numero']} e o texto.")
    perigo = bool(PERIGO.search(i["nome"])) or i["nome"] == "sem nome"; risco = perigo or i["tipo"] not in ("aba", "menu"); tit = e["titulo"]  # "nesta tarefa" só vale pra trocar de aba e abrir menu
    if not caixa.pergunta(ctx, f"Clicar em “{i['nome']}” no {e['titulo']}?", "Isso pode enviar, salvar, fechar ou apagar alguma coisa." if perigo else "", "" if risco else "clicar:" + e["prog"].lower(), not risco): raise caixa.Recusado
    e, i = _item(ctx, a); _igual(e, tit)  # a pessoa pode ter demorado: confere de novo
    if not clica(i["el"], i["tipo"]): raise NaoDeu("Esse item não aceita clique por aqui.")
    return _depois(ctx, e, f"Cliquei em “{i['nome']}”.")
@_poe("pc_escrever", "Escreve num campo da última olhada. Troca o que estava escrito nele.", {"numero": ("numero", "o número do campo"), "texto": ("texto", "o que escrever")}, risco="mexe", titulo=lambda a: f"Escrever em {_nome(a)}", pede=lambda a: "", sempre=False)
def _escrever(a, ctx):
    e, i = _item(ctx, a); t = a["texto"][:6000]
    if i["tipo"] not in ("campo", "numero", "lista"): raise NaoDeu("Esse campo é protegido, só a pessoa preenche." if i["tipo"] == "protegido" else "Isso não é um campo de escrever.")
    if SEGREDO.search(t): raise NaoDeu("Isso parece CPF ou cartão. Essa parte é a pessoa que preenche.")
    tinha = _tem_agora(i["el"], i["valor"].strip()); tit = e["titulo"]
    if not caixa.pergunta(ctx, f"Escrever em “{i['nome']}” no {e['titulo']}?", t + ("\n\nVai trocar o que já está escrito lá:\n" + re.sub(r"\r\n?", "\n", tinha[:6000]) if tinha else "")): raise caixa.Recusado
    e, i = _item(ctx, a); _igual(e, tit)
    if _tem_agora(i["el"], tinha) != tinha: e["itens"] = {}; raise NaoDeu("O campo mudou enquanto você decidia, então não mexi. Use pc_olhar de novo.")
    if not poe_valor(i["el"], t):
        if tinha: raise NaoDeu("Esse campo já tem texto e o programa só aceita digitar. Não mexi, pra não estragar o que está lá.")
        _digita(ctx, e, i["el"], t)
    return _depois(ctx, e, f"Escrevi em “{i['nome']}”.")

# ---------- por regra, sem a IA ----------
_ESCREVE = re.compile(r"\b(?:escrev\w*|digit\w*|redig\w*|anot\w*|coloc\w*|col[ae]r?|bot[ae]r?|poe|por|ponha|poem|adicion\w*|acrescent\w*|inser\w*|inclu\w*|preench\w*|deix\w*|tro(?:c|qu)\w*|substitu\w*|mud[ae]r?|alter\w*)\b")
_TROCA = re.compile(r"\b(?:tro(?:c|qu)\w*|substitu\w*|mud[ae]r?|alter\w*|apag\w*|limp\w*|no lugar|em vez)\b"); _OUTRA = re.compile(r"\b(?:clic\w*|clique\w*|abr[aei]\w*|salv\w*|fech\w*|mand[ae]\w*|envi\w*|copi\w*|depois|traduz\w*|resum\w*|corrig\w*)\b")
def quer_escrever(pedido):
    """"No Bloco de notas, troca o texto por: oi" -> ("no bloco de notas, troca o texto por", "oi", True). O texto tem que vir depois de dois pontos ou entre aspas: sem isso não dá pra saber onde ele começa, e aí é com a IA."""
    p = pedido.strip(); asp = re.findall(r"[“\"]([^”\"]+)[”\"]", p); m = re.match(r"([^:“\"\n]{4,200}):\s*(\S.*)$", p, re.S)
    if m: antes, t = m.group(1), m.group(2).strip()
    elif len(asp) == 1: antes, _, depois = re.split(r"[“\"]" + re.escape(asp[0]) + r"[”\"]", p, maxsplit=1)[0], 0, p.split(asp[0], 1)[1][1:]; antes += " " + depois; t = asp[0].strip()
    else: return None
    if m and len(t) > 1 and (t[0], t[-1]) in (("“", "”"), ('"', '"')) and len(asp) == 1: t = t[1:-1].strip()
    a = sa(antes)
    return (a, t, bool(_TROCA.search(a))) if t and _ESCREVE.search(a) and not _OUTRA.search(a) else None
def janela_do(pedido, ctx):
    """O número da janela que o pedido chama pelo nome, quando só uma combina."""
    r = fontes.raizes(pedido); ns = {n: len(r & fontes.raizes(t + " " + re.sub(r"(?i)\.exe$", "", p))) for n, (h, t, p) in (ctx.guarda["pc"].get("lista") or {}).items()}; m = max(ns.values(), default=0)
    return next(n for n, v in ns.items() if v == m) if m and list(ns.values()).count(m) == 1 else None
def campo_do(pedido, ctx):
    """O campo que o pedido chama pelo nome, ou o único que tem."""
    cs = [i for i in ctx.guarda["pc"]["itens"].values() if i["tipo"] == "campo"]; r = fontes.raizes(pedido)
    if len(cs) > 1: ns = [len(r & fontes.raizes(i["nome"])) for i in cs]; m = max(ns); cs = [i for i, v in zip(cs, ns) if v == m] if m else []
    return cs[0] if len(cs) == 1 else None

def _digita(ctx, e, el, t):
    """Tecla de verdade, em pedaços: se a janela sair da frente, entrar um jogo ou a pessoa mandar parar, para no meio."""
    if el.CurrentIsPassword: raise NaoDeu("Campo de senha é da pessoa.")
    _foca(e["h"], el)
    for k in range(0, len(t), 20):
        if ctx.parou() or _jogo() or not _na_frente(e["h"]): raise NaoDeu(f"Parei no meio: escrevi {k} de {len(t)} letras.")
        e["minhas"] = time.time(); r = acoes.digitar(t[k:k + 20])
        if r: raise NaoDeu(r)
@_poe("pc_tecla", "Aperta uma tecla na janela escolhida. Só estas: " + ", ".join(TECLAS) + ".", {"tecla": ("texto", "uma das teclas da lista")}, risco="mexe", titulo=lambda a: f"Apertar {a.get('tecla', '')}", pede=lambda a: "", sempre=False)
def _tecla(a, ctx):
    e = _janela(ctx); k = a["tecla"].strip().lower().replace(" + ", "+")
    if k not in TECLAS: raise NaoDeu("Essa tecla eu não aperto. As que posso: " + ", ".join(TECLAS))
    tit = e["titulo"]
    if not caixa.pergunta(ctx, f"Apertar {k} no {tit}?"): raise caixa.Recusado
    e = _janela(ctx); _igual(e, tit); _foca(e["h"])
    if _uia()[0].GetFocusedElement().CurrentIsPassword: raise NaoDeu("O cursor está num campo de senha. Não aperto nada ali.")
    e["minhas"] = time.time(); r = acoes.tecla(TECLAS[k])
    if r: raise NaoDeu(r)  # só diz que apertou se apertou
    return _depois(ctx, e, f"Apertei {k}.")
@_poe("pc_rolar", "Rola a janela escolhida.", {"sentido": ("texto", "baixo ou cima")}, titulo=lambda a: "Rolar pra " + ("cima" if "cima" in a.get("sentido", "") else "baixo"))
def _rolar(a, ctx):
    e = _janela(ctx); u, U = _uia(); fs = u.ElementFromHandle(e["h"]).FindAll(4, u.CreatePropertyCondition(30034, True)); passo = 0 if "cima" in a["sentido"].lower() else 3
    for i in range(min(fs.Length, 10)):
        p = _padrao(fs.GetElement(i), 10004, "Scroll")
        if p and p.CurrentVerticallyScrollable: p.Scroll(2, passo); return _depois(ctx, e, "Rolei.")
    raise NaoDeu("Nada pra rolar nessa janela.")
