"""Calibragem da voz (21/12/2026: "pós calibrar, continua dizendo pendente"): a gravação é inteira ou nada, e o launcher só libera o Salvar depois dela."""
import contextlib, io, os, pathlib, queue, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.argv = ["jarvis.py", "--texto"]
import numpy as np
import jarvis as J, ouvir

class Fim(Exception): pass

class Calibrar(unittest.TestCase):
    def roda(s, locutor):
        """5 "Ei Jarvis" de mentira passam pelo --calibrar-json. Devolve as linhas que o launcher lê."""
        notas = iter(([0.9, 0.0] * 5)); t = [0.0]
        class Wake:
            def passo(w, b): t[0] += 1.0; return next(notas)
            def reset(w): pass
        class Fila:
            n = 0
            def get(f, timeout=1):
                f.n += 1
                if f.n > 10: raise Fim
                return np.ones(1280, np.int16)
        o = io.StringIO()
        with mock.patch.object(J, "fila", Fila()), mock.patch.object(ouvir, "Locutor", locutor), mock.patch.object(J.time, "time", lambda: t[0]), contextlib.redirect_stdout(o), s.assertRaises(Fim): J.calibrar_json(Wake())
        return o.getvalue().split("\n")[:-1]
    def locutor(s, existe=True, erro=None):
        class L:
            MODELO = mock.Mock(exists=lambda: existe); guardados = []
            def impressao(l, a):
                if erro: raise erro
                return np.ones(4)
            @classmethod
            def guardar(c, i): c.guardados.append(len(i))
        return L
    def test_voz_so_avisa_depois_de_gravar(s): L = s.locutor(); r = s.roda(L); s.assertEqual(r[0], "PRONTO"); s.assertEqual([x for x in r if x.startswith("VOZ")], ["VOZ 3", "VOZ 4", "VOZ 5"]); s.assertEqual(L.guardados, [3, 4, 5])
    def test_sem_modelo_nao_trava_a_pessoa(s): r = s.roda(s.locutor(existe=False)); s.assertIn("SEMVOZ", r); s.assertEqual(sum(x.startswith("NOTA") for x in r), 5)
    def test_erro_na_impressao_nao_derruba(s): r = s.roda(s.locutor(erro=RuntimeError("x"))); s.assertTrue(any(x.startswith("SEMVOZ") for x in r)); s.assertEqual(sum(x.startswith("NOTA") for x in r), 5)
    def test_gravacao_de_uma_vez(s):
        with tempfile.TemporaryDirectory() as d:
            arq = pathlib.Path(d) / "voz_dono.novo.npz"; E = np.random.default_rng(1).normal(size=(4, 8)) * 0.05 + 1; ouvir.Locutor.guardar(E / np.linalg.norm(E, axis=1, keepdims=True), arq)
            s.assertEqual([p.name for p in pathlib.Path(d).iterdir()], ["voz_dono.novo.npz"]); z = np.load(arq); s.assertEqual(int(z["n"]), 4); z.close()
            with mock.patch.object(ouvir.np, "savez", side_effect=OSError("fechado no meio")), s.assertRaises(OSError): ouvir.Locutor.guardar(E, arq)
            z = np.load(arq); s.assertEqual(int(z["n"]), 4); z.close()  # a que valia continua inteira
if __name__ == "__main__": unittest.main()
