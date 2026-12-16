"""Área de transferência por voz: "lê o que eu copiei", "o que eu copiei antes?", "copia de novo o anterior", "copia isso", "copia o que você falou".
O histórico (10 últimos textos) fica SÓ na memória, nunca no disco nem no log. Gerenciador de senha que marca a cópia como privada é ignorado."""
import ctypes, re, threading, time
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.GetClipboardSequenceNumber.restype = wintypes.DWORD
u32.RegisterClipboardFormatW.restype = wintypes.UINT; u32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
u32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
HIST = []; MAX = 10; _T = threading.Lock(); ULTIMA_FALA = [""]
_PRIVADO = [u32.RegisterClipboardFormatW(n) for n in ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")]
copiar = colado = None  # vêm do acoes (iniciar)

def iniciar(f_copiar, f_colado, vigiar=True):
    global copiar, colado
    copiar, colado = f_copiar, f_colado
    if vigiar: threading.Thread(target=_vigia, daemon=True, name="transferencia").start()

def _privado():
    return any(f and u32.IsClipboardFormatAvailable(f) for f in _PRIVADO)  # senha copiada do gerenciador: não guarda

def _guarda(txt):
    if not txt or not txt.strip(): return
    txt = txt[:5000]
    with _T:
        if txt in HIST: HIST.remove(txt)
        HIST.append(txt); del HIST[:-MAX]

def _vigia():
    """Só abre a área de transferência quando ela muda (o número de sequência do Windows): não fica lendo à toa."""
    seq = None
    while True:
        try:
            s = u32.GetClipboardSequenceNumber()
            if s != seq:
                seq = s
                if not _privado(): _guarda(colado())
        except Exception: pass
        time.sleep(1)

def _resumo(txt, max_palavras=40):
    p = txt.split()
    if len(p) <= max_palavras: return txt.strip()
    return " ".join(p[:max_palavras]) + f"... e mais {len(p) - max_palavras} palavras"

def ler():
    t = colado()
    if t is None: return "O que está copiado não é texto, ou não tem nada copiado."
    if not t.strip(): return "Não tem nada copiado."
    if re.fullmatch(r"https?://\S+", t.strip()):
        site = re.sub(r"^https?://(?:www\.)?", "", t.strip()).split("/")[0]; return f"É um link: {site}."
    return f"O que está copiado é: {_resumo(t)}"

def anterior():
    atual = colado()
    with _T: antes = [h for h in HIST if h != atual]
    if not antes: return "Não lembro de nada copiado antes disso."
    return f"Antes você copiou: {_resumo(antes[-1])}"

def restaurar():
    atual = colado()
    with _T: antes = [h for h in HIST if h != atual]
    if not antes: return "Não lembro de nada copiado antes disso."
    return "Pronto, copiei de novo o anterior. É só colar." if copiar(antes[-1]) else "Não consegui mexer na área de transferência."

def copiar_selecao(em_jogo, aperta_ctrl_c):
    if em_jogo(): return "Tem jogo na tela, não mexo no teclado por causa do anti-cheat."
    antes = u32.GetClipboardSequenceNumber(); aperta_ctrl_c()
    for _ in range(20):
        time.sleep(0.05)
        if u32.GetClipboardSequenceNumber() != antes: break
    else: return "Não tinha nada selecionado pra copiar."
    t = colado(); return f"Copiei: {_resumo(t, 12)}" if t else "Copiei."

def copiar_fala():
    f = ULTIMA_FALA[0]
    if not f: return "Eu ainda não falei nada pra copiar."
    return "Copiei o que eu falei. É só colar." if copiar(f) else "Não consegui mexer na área de transferência."

def limpar():
    with _T: HIST.clear()
    return "Área de transferência limpa." if copiar("") else "Não consegui mexer na área de transferência."

TRANSF = r"(?:area de transferencia|clipboard|ctrl c|control c)"
def regra(t):
    if re.search(rf"\b(?:limp|apag|esvazi|zer)\w*\b.*\b{TRANSF}", t): return ("area", {"cmd": "limpar"})
    if re.search(r"\b(?:copi|coloc|volt|bot|poe|recuper|restaur|devolv)\w*\b.*\b(?:anterior|de antes|que eu tinha copiado|copiado antes|copiei antes)\b", t) and re.search(rf"\bcopi\w*|{TRANSF}", t): return ("area", {"cmd": "restaurar"})
    if re.search(rf"\b(?:copiei|copiado|copiada|copiados|{TRANSF})\b", t) and re.search(r"\b(?:le|ler|leia|lê|fala|diz|diga|mostra|qual|que|o que|ve|ver|tem|tinha)\b", t):
        return ("area", {"cmd": "anterior" if re.search(r"\b(?:antes|anterior|penultim\w*)\b", t) else "ler"})
    if re.fullmatch(r"(?:copi\w*) (?:o que (?:voce|vc) (?:falou|disse|respondeu)|isso que (?:voce|vc) (?:falou|disse)|(?:a )?(?:sua )?resposta|o resultado|essa resposta)", t): return ("area", {"cmd": "copiar_fala"})
    if re.fullmatch(r"(?:copi[ae]|copiar|copia ai|ctrl c)(?: (?:isso|esse texto|o texto|o que (?:ta|esta) selecionado|a selecao|o selecionado|o que eu selecionei|esse trecho|ai|pra mim))*", t): return ("area", {"cmd": "copiar_selecao"})
    return None
