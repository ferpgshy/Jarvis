"""O switch "Mutar a call enquanto falo" (mutar_chamada): desligado, nenhuma tecla é apertada e a ilha não diz que mutou."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import acoes, jarvis as J
acoes.COMO_ESTA[0] = None  # o teste nunca pergunta pro Discord de verdade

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
    def test_quem_ja_estava_mudo_continua_mudo(s):
        """A tecla do Discord INVERTE: com a pessoa já muda, o "Ei Jarvis" abria o microfone dela na call."""
        for antes in (True, False):
            real = {"mudo": antes, "teclas": 0}
            def tecla(v, solta): real["teclas"] += 1; real["mudo"] = real["mudo"] ^ (not solta)
            with mock.patch.dict(acoes.CFG, {"mutar_chamada_teclas": "f13", "mutar_chamada_modo": "alternar", "mutar_chamada": True}), mock.patch.object(acoes, "_manda_tecla", tecla), mock.patch.object(acoes, "COMO_ESTA", [lambda: real["mudo"]]), \
                 mock.patch.object(acoes, "_MUDO", {"teclas": [], "timer": None, "alternou": False, "atexit": True}), mock.patch.object(acoes.time, "sleep", lambda x: None):
                for _ in range(3):
                    acoes.mudo_chamada(True); s.assertTrue(real["mudo"]); acoes.mudo_chamada(False); s.assertEqual(real["mudo"], antes)
                s.assertEqual(real["teclas"], 0 if antes else 12)
    def test_abriu_o_microfone_no_meio(s):
        """A pessoa apertou o botão dela enquanto falava: no fim ele não inverte de novo."""
        real = [False]; t = []
        with mock.patch.dict(acoes.CFG, {"mutar_chamada_teclas": "f13", "mutar_chamada_modo": "alternar", "mutar_chamada": True}), mock.patch.object(acoes, "_manda_tecla", lambda v, solta: t.append(v)), mock.patch.object(acoes, "COMO_ESTA", [lambda: real[0]]), \
             mock.patch.object(acoes, "_MUDO", {"teclas": [], "timer": None, "alternou": False, "atexit": True}), mock.patch.object(acoes.time, "sleep", lambda x: None):
            acoes.mudo_chamada(True); real[0] = False; acoes.mudo_chamada(False); s.assertEqual(len(t), 2); acoes.mudo_chamada(True); real[0] = True; acoes.mudo_chamada(False); s.assertEqual(len(t), 6)
    def test_discord_lento_nao_atrasa_o_pode_falar(s):
        import time
        with mock.patch.dict(acoes.CFG, {"mutar_chamada_teclas": "f13", "mutar_chamada_modo": "alternar", "mutar_chamada": True}), mock.patch.object(acoes, "_manda_tecla", lambda *a: None), mock.patch.object(acoes, "COMO_ESTA", [lambda: time.sleep(1)]), \
             mock.patch.object(acoes, "_MUDO", {"teclas": [], "timer": None, "alternou": False, "atexit": True}):
            t0 = time.time(); acoes.mudo_chamada(True); s.assertLess(time.time() - t0, 0.7); acoes._MUDO_TRAVA.acquire(); acoes._MUDO_TRAVA.release(); acoes._MUDO["timer"] and acoes._MUDO["timer"].cancel()
    def test_sem_tecla(s): s.assertEqual(s.roda(mutar_chamada=True, mutar_chamada_teclas=""), (0, 0, False))
if __name__ == "__main__": unittest.main()
