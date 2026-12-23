"""O laço que ouve, de verdade (o código do jarvis.py, não uma cópia), com microfone, detector e ouvido falsos. Issue 48: quem fala "Jarvis"
em português e tem a voz recusada era ignorado calado; e conversa em volta não pode virar aviso nem ligar o ouvido (800 MB) toda hora."""
import collections, os, pathlib, sys, tempfile, textwrap, unittest
from unittest import mock
RAIZ = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RAIZ))
os.environ.setdefault("JARVIS_DADOS", tempfile.mkdtemp()); sys.argv = ["jarvis.py", "--texto"]
import numpy as np, jarvis as J, ouvir

FONTE = (RAIZ / "jarvis.py").read_text("utf-8")
INI = FONTE.index("        import collections; recentes = collections.deque(maxlen=8)"); FIM = FONTE.index("\ndef ", INI) if "\ndef " in FONTE[INI:] else FONTE.index("\nif __name__", INI)
LACO = compile(textwrap.dedent(FONTE[INI:FIM]), "laco", "exec")

def roda(voz_nota, texto, disparos=3, via="pt", em_jogo=False):
    """Cada disparo é um bloco de microfone; devolve (avisos na ilha, sinais, vezes que ligou o ouvido, chamados contados)."""
    avisos, sinais, ouvidas, contados = [], [], [], []; f = J.queue.Queue(); [f.put(np.ones(1280, np.int16)) for _ in range(disparos)]
    class Fila:
        def get(s, timeout=None):
            if f.empty(): raise SystemExit(0)
            return f.get()
    class Wake:
        pt = object(); nota_pt = 0.97
        def passo(s, b): return 0.9 if via == "ei" else 0.0
        def ouviu_pt(s): return via == "pt"
        def reset(s): pass
    class Loc:
        limite, QUASE_VOZ = 0.28, 0.4
        def pronto(s): return True
        def parecido(s, a): return voz_nota
        def descarregar_se_parado(s, m): pass
    class Ilha:
        def erro(s, t): avisos.append(t)
        def __getattr__(s, n): return lambda *a, **k: None
    v = mock.Mock(); v.transcrever.side_effect = lambda a: ouvidas.append(1) or texto
    class Mic:
        def cuida(s, pode_reiniciar=True): pass
        def chegou(s): return False
    g = dict(vars(J)); g.update(microfone=Mic(), fila=Fila(), wake=Wake(), voz=v, ilha=Ilha(), parece_jarvis=ouvir.parece_jarvis, Insistindo=ouvir.Insistindo, codigo_mudou=lambda: False, CFG={**J.CFG, "so_minha_voz": True, "sensibilidade": 0.3})
    with mock.patch.object(ouvir, "Locutor", Loc), mock.patch.object(ouvir.Chamado, "disponivel", staticmethod(lambda: False)), mock.patch.object(J.acoes, "em_jogo", lambda: em_jogo), \
         mock.patch.object(J.telemetria, "sinal", lambda n, *a, **k: sinais.append((n, k.get("causa", "")))), mock.patch.object(J.telemetria, "chamado", lambda *a, **k: contados.append((a, k))):
        try: exec(LACO, g)
        except SystemExit: pass
    return avisos, sinais, len(ouvidas), contados

class Laco(unittest.TestCase):
    def test_disse_jarvis_em_portugues_e_avisado(s):
        a, si, ouv, c = roda(0.24, "Olá Jarvis"); s.assertEqual((len(a), len(si), ouv, len(c)), (1, 1, 1, 3)); s.assertIn("calibragem fraca", si[0][1]); s.assertEqual([k["disse"] for _, k in c], [False, False, True])
    def test_conversa_em_volta_nao_avisa(s): s.assertEqual(roda(0.08, "então eu falei pra ela", 30)[:3], ([], [], 1))  # 30 disparos seguidos: liga o ouvido uma vez só
    def test_avisa_uma_vez_so(s): a, si, ouv, _ = roda(0.24, "Olá Jarvis", 12); s.assertEqual((len(a), len(si), ouv), (1, 1, 1))
    def test_em_jogo_nem_liga_o_ouvido(s): s.assertEqual(roda(0.24, "Olá Jarvis", 6, em_jogo=True)[:3], ([], [], 0))
    def test_parar_de_ouvir_joga_tudo_fora(s):
        J.SURDO.set()
        try: s.assertEqual(roda(0.24, "Olá Jarvis", 12), ([], [], 0, []))
        finally: J.SURDO.clear()
        s.assertEqual(roda(0.24, "Olá Jarvis")[2], 1)  # voltou a ouvir: atende de novo
    def test_microfone_caido_e_cuidado_e_avisa_quando_volta(s):
        cuidou, voltou = [], []; f = J.queue.Queue(); seq = [None, None, np.ones(1280, np.int16)]
        class Fila:
            def get(s, timeout=None):
                if not seq: raise SystemExit(0)
                b = seq.pop(0)
                if b is None: raise J.queue.Empty
                return b
        class Mic:
            def cuida(s, pode_reiniciar=True): cuidou.append(pode_reiniciar)
            def chegou(s): return len(cuidou) == 2
        class Wake:
            pt = None
            def passo(s, b): return 0.0
            def ouviu_pt(s): return False
        g = dict(vars(J)); g.update(microfone=Mic(), fila=Fila(), wake=Wake(), voz=mock.Mock(), ilha=None, Insistindo=ouvir.Insistindo, parece_jarvis=ouvir.parece_jarvis, codigo_mudou=lambda: False, CFG={**J.CFG, "so_minha_voz": False, "sensibilidade": 0.3})
        with mock.patch.object(ouvir.Chamado, "disponivel", staticmethod(lambda: False)), mock.patch.object(J.VIGIA, "microfone_voltou", lambda: voltou.append(1)):
            try: exec(LACO, g)
            except SystemExit: pass
        s.assertEqual((cuidou, voltou), ([True, True], [1]))
    def test_ei_jarvis_recusado_continua_avisando(s): a, si, _, _ = roda(0.05, "", 4, via="ei"); s.assertEqual((len(a), len(si)), (1, 1)); s.assertIn("outra pessoa", si[0][1])

if __name__ == "__main__": unittest.main()
