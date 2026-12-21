"""O switch "Mutar a call enquanto falo" (mutar_chamada): desligado, nenhuma tecla é apertada e a ilha não diz que mutou."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import acoes, jarvis as J

class Mudo(unittest.TestCase):
    def roda(s, **cfg):
        t = []; i = mock.Mock()
        with mock.patch.dict(acoes.CFG, {"mutar_chamada_teclas": "f13", **cfg}), mock.patch.dict(J.CFG, {"mutar_chamada_teclas": "f13", **cfg}), mock.patch.object(acoes, "_manda_tecla", lambda v, solta: t.append((v, solta))), \
             mock.patch.object(acoes, "_MUDO", {"teclas": [], "timer": None, "alternou": False, "atexit": True}), mock.patch.object(acoes.time, "sleep", lambda x: None), mock.patch.object(J, "ilha", i, create=True):
            J.muta_call(True); meio = len(t); J.muta_call(False)
        return meio, len(t), i.mudo.call_args_list[0].args[0]
    def test_ligado(s):
        for modo, quer in (("alternar", (2, 4, True)), ("segurar", (1, 2, True))): s.assertEqual(s.roda(mutar_chamada=True, mutar_chamada_modo=modo), quer, modo)
    def test_config_antiga_continua_mutando(s): s.assertEqual(s.roda(mutar_chamada_modo="alternar"), (2, 4, True))
    def test_desligado(s):
        for modo in ("alternar", "segurar"): s.assertEqual(s.roda(mutar_chamada=False, mutar_chamada_modo=modo), (0, 0, False), modo)
    def test_sem_tecla(s): s.assertEqual(s.roda(mutar_chamada=True, mutar_chamada_teclas=""), (0, 0, False))
if __name__ == "__main__": unittest.main()
