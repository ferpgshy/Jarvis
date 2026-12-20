"""Sabe a hora em que o programa abriu de verdade: compara as janelas de antes e depois (e, na Riot, espera o jogo nascer). A ilha_abrir desenha."""
import ctypes, re, threading, time

SO_LOJA = {"steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "explorer.exe", "applicationframehost.exe", "textinputhost.exe", "shellexperiencehost.exe", "searchhost.exe"}
def _limpo(t): return re.sub(r"[^a-z0-9]", "", t)
def tamanho_janela(h):
    class R(ctypes.Structure): _fields_ = [(c, ctypes.c_long) for c in ("e", "t", "d", "b")]
    r = R(); ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r)); return r.d - r.e, r.b - r.t

def e_dele(nome, titulo, exe, norm):
    """Essa janela é do programa pedido? Pelo nome no título ou no .exe ("Visual Studio Code" / Code.exe)."""
    n, t, x = norm(nome), _limpo(norm(titulo)), _limpo(norm(exe.lower().removesuffix(".exe"))); j = _limpo(n)
    if not j: return False
    if j in t or (len(x) >= 3 and (x in j or j in x)): return True
    ps = [p for p in re.findall(r"[a-z0-9]+", n) if len(p) >= 3 and p not in ("microsoft", "player", "client", "launcher", "game", "studio", "the")]
    return bool(ps) and all(p in t or p in x for p in ps)

class Porta:
    CALMA, CALMA_RIOT, DESISTE = 12, 9, 120  # s: depois disso a ilha sai da frente, mas ele continua de olho e avisa quando abrir
    def __init__(s, ilha, janelas, processos, norm, frente=lambda: 0, tam=tamanho_janela, dorme=time.sleep):
        s.ilha, s.janelas, s.processos, s.norm, s.frente, s.tam, s.dorme, s.vez = ilha, janelas, processos, norm, frente, tam, dorme, 0
        s.visto = threading.Event(); s.visto.set()  # o cartão "Abrindo" já apareceu na ilha?
    def antes(s):
        """Chamar ANTES de mandar abrir."""
        return {h for h, *_ in s.janelas()}, time.time()
    def abriu(s, nome, velhas, jogo, desde):
        """A janela do programa já está na tela? Nova e dele; ou a que já existia e veio pra frente."""
        fr = s.frente()
        for h, t, exe in s.janelas():
            if exe.lower() in SO_LOJA and not e_dele(nome, "", exe, s.norm): continue
            if not e_dele(nome, t, exe, s.norm) and not (jogo and h not in velhas and h == fr): continue
            if h in velhas and h != fr: continue
            w, a = s.tam(h)
            if (w >= 480 and a >= 300) or (time.time() - desde > 4 and w > 150 and a > 100): return True  # janelinha de "carregando" não conta logo de cara
        return False
    def cancela(s):
        """"Nada", "esquece": some da tela e não volta quando o programa abrir."""
        s.vez += 1; s.ilha.fecha_clipe(0)
    def comeca(s, cartao, velhas, t0, riot=None, jogo=False, espera=False):
        """espera=True: o cartão ainda vai aparecer (quem mostra avisa com visto.set()). Sem isso, um programa já aberto mandava fechar antes de o cartão subir, e ele ficava preso."""
        s.visto = threading.Event(); None if espera else s.visto.set()
        s.vez += 1; threading.Thread(target=s._roda, args=(dict(cartao), velhas, t0, riot, jogo, s.vez), daemon=True, name="abertura").start()
    def _roda(s, c, velhas, t0, riot, jogo, vez):
        visto = s.visto
        try:
            sumiu = False; avisou = False
            while time.time() - t0 < (300 if riot else s.DESISTE):
                if vez != s.vez: return
                ok = bool(s.processos() & {r.lower() for r in riot}) if riot else s.abriu(c["nome"], velhas, jogo, t0)
                if ok:
                    seg = time.time() - t0
                    if not visto.wait(20) or vez != s.vez: return
                    fim = {**c, "fase": "aberto", "quando": time.time(), "ss": "Bom jogo" if riot or jogo else f"Aberto em {seg:.1f} s".replace(".", ",") if seg < 60 else "Aberto"}
                    s.ilha.cartao("abrir", **fim) if sumiu else s.ilha.atualiza("abrir", **fim)
                    s.ilha.fecha_clipe(2.3); print(f"[abrir] {c['nome']}: na tela em {seg:.1f} s"); return
                if visto.is_set() and riot and not avisou and time.time() - t0 > 2.2: avisou = True; s.ilha.atualiza("abrir", fase="falta", e=c["nome"], es="no Riot Client", d="Clica em Jogar", ds="a Riot só abre com o clique", quando=time.time())
                if visto.is_set() and not sumiu and time.time() - t0 > (s.CALMA_RIOT if riot else s.CALMA): sumiu = True; s.ilha.fecha_clipe(0)
                s.dorme(0.5 if riot else 0.15 if time.time() - t0 < 10 else 0.5)
            print(f"[abrir] {c['nome']}: não vi a janela")
            if not sumiu: s.ilha.fecha_clipe(0)
        except Exception as e: print("[abrir]", repr(e)); s.ilha.fecha_clipe(0)
