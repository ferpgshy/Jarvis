"""Abertura do Jarvis no terminal: nome em blocos com degradê e painel de status. Sem cor quando a saída não é um console."""
import ctypes, sys, time

LETRAS = {  # bloco sólido: fica limpo em qualquer fonte de terminal
    "J": ["     ██", "     ██", "     ██", "██   ██", " █████ "],
    "A": [" █████ ", "██   ██", "███████", "██   ██", "██   ██"],
    "R": ["██████ ", "██   ██", "██████ ", "██   ██", "██   ██"],
    "V": ["██    ██", "██    ██", "██    ██", " ██  ██ ", "  ████  "],
    "I": ["██", "██", "██", "██", "██"],
    "S": ["███████", "██     ", "███████", "     ██", "███████"],
}
DEGRADE = [51, 45, 39, 33, 27]  # ciano -> azul (cores 256 do terminal)

def _liga_cores():
    """O cmd do Windows só entende cor ANSI depois de ligar o modo de terminal virtual."""
    if not sys.stdout.isatty(): return False
    try:
        k = ctypes.windll.kernel32; h = k.GetStdHandle(-11); m = ctypes.c_uint32()
        return bool(k.GetConsoleMode(h, ctypes.byref(m)) and k.SetConsoleMode(h, m.value | 0x0004))
    except (AttributeError, OSError): return False
COR = _liga_cores()

def c(texto, cor=None, negrito=False):
    if not COR or cor is None: return texto
    return f"\033[{'1;' if negrito else ''}38;5;{cor}m{texto}\033[0m"

def _linha(t, atraso=0.012):
    print(t, flush=True)
    if COR: time.sleep(atraso)  # efeito de "boot" rapidinho, só no console

def banner(itens, rodape='Ouvindo. Fala "Ei Jarvis". Ctrl+C pra sair.'):
    """itens: lista de (rótulo, valor, ok). ok=True [OK] verde, False [--] amarelo."""
    print()
    for i in range(5): _linha("  " + c(" ".join(LETRAS[l][i] for l in "JARVIS"), DEGRADE[i], True))
    try:
        import caminhos, placa; onde = {"cpu": "zero VRAM", "gpu": "placa de vídeo"}.get(placa.modo(caminhos.config()), "placa quando livre")
    except Exception: onde = "local"
    _linha("  " + c("  assistente de voz  ·  local  ·  " + onde, 244))
    print()
    largura = max(len(r) for r, _, _ in itens) + 4; valor_max = max(len(str(v)) for _, v, _ in itens); total = largura + valor_max + 9
    titulo = " SISTEMA ONLINE "
    _linha("  " + c("┌─" + titulo + "─" * (total - len(titulo) - 1) + "┐", 39))
    for rotulo, valor, ok in itens:
        marca = c("[OK]", 46, True) if ok else c("[--]", 214, True)
        pontos = " " + "." * (largura - len(rotulo)) + " "
        _linha("  " + c("│", 39) + f" {marca} {rotulo}{c(pontos, 238)}{c(str(valor), 255 if ok else 214)}" + " " * (valor_max - len(str(valor)) + 1) + c("│", 39))
    _linha("  " + c("└" + "─" * total + "┘", 39))
    if rodape: print("  " + c("> ", 46, True) + c(rodape, 255)); print()

def aviso(texto): print("\n  " + c(">> ", 214, True) + c(texto, 214) + "\n", flush=True)

def quase(nota, limite):
    print("  " + c(f"(quase ouvi \"Ei Jarvis\": {nota:.2f} de {limite}) fala mais perto, ou \"Rêi Djárvis\" com o h puxado", 240), flush=True)
