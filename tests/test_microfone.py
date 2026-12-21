"""Issue 31: o microfone parou e o Jarvis ficava surdo até reiniciar. Microfone e relógio falsos: nada abre o microfone de verdade."""
import os, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np, ouvir

class Sd:
    """sounddevice de mentira: dispositivos, stream que entrega blocos quando mandam, e contagem de reinícios."""
    def __init__(s, nomes=("Microfone (Realtek Audio)", "Fone (HyperX Cloud II Wireless)"), falha=0):
        s.nomes = list(nomes); s.abertos = []; s.reinicios = 0; s.falha = falha
    def query_devices(s, kind=None):
        if kind: return {"name": s.nomes[0]}
        return [{"name": n, "max_input_channels": 1} for n in s.nomes]
    def InputStream(s, **k):
        if s.falha: s.falha -= 1; raise OSError("Error opening InputStream: Unanticipated host error")
        sd = s
        class St:
            def __init__(t): t.k = k; t.fechado = False; sd.abertos.append(t)
            def start(t): pass
            def abort(t): pass
            def close(t): t.fechado = True
            def manda(t): t.k["callback"](np.zeros((1280, 1), np.int16))
        return St()
    def _terminate(s): s.reinicios += 1
    def _initialize(s): pass

class Relogio:
    def __init__(s): s.t = 1000.0
    def __call__(s): return s.t

def mic(cfg="", **k):
    sd, r, chegou = Sd(**k), Relogio(), []; m = ouvir.Microfone(sd, cfg, chegou.append, r); return m, sd, r, chegou

class Microfone(unittest.TestCase):
    def test_escolhe_o_configurado_e_mostra_o_nome_inteiro(s):
        m, sd, *_ = mic("hyperx"); m.abrir(); s.assertEqual((sd.abertos[0].k["device"], m.nome), (1, "HyperX Cloud II Wireless"))
        m, sd, *_ = mic(""); m.abrir(); s.assertIsNone(sd.abertos[0].k["device"])  # padrão do Windows
        m, sd, *_ = mic("usb que sumiu"); m.abrir(); s.assertEqual((sd.abertos[0].k["device"], m.nome), (None, "não achei"))
    def test_parou_reabre_e_conta_que_voltou(s):
        m, sd, r, chegou = mic()
        with m:
            sd.abertos[-1].manda(); s.assertEqual(len(chegou), 1); s.assertFalse(m.chegou())
            r.t += 2; s.assertIsNone(m.cuida())  # 2 s: ainda é cedo
            r.t += 2; s.assertEqual(m.cuida(), "tentando"); s.assertEqual(len(sd.abertos), 2); s.assertTrue(sd.abertos[0].fechado); s.assertEqual(sd.reinicios, 0)
            r.t += 1; s.assertIsNone(m.cuida())  # tenta de 5 em 5 s, não sem parar
            r.t += 5; m.cuida(); s.assertEqual((len(sd.abertos), sd.reinicios), (3, 1))  # 2a vez: relê a lista de microfones do Windows
            r.t += 5; m.cuida(pode_reiniciar=False); s.assertEqual(sd.reinicios, 1)  # falando: não corta o som
            sd.abertos[-1].manda(); s.assertTrue(m.chegou()); s.assertFalse(m.chegou()); s.assertEqual(m.vezes, 0)
        s.assertTrue(sd.abertos[-1].fechado)
    def test_sem_microfone_na_hora_de_abrir_nao_derruba(s):
        m, sd, r, _ = mic(falha=2)
        with m:
            s.assertTrue(m.caido); r.t += 5; m.cuida(); s.assertEqual(len(sd.abertos), 0)  # ainda falhando: não quebra
            r.t += 5; m.cuida(); s.assertEqual(len(sd.abertos), 1); sd.abertos[0].manda(); s.assertTrue(m.chegou())

if __name__ == "__main__": unittest.main()
