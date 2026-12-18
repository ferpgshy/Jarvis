"""O Jarvis chama a pessoa pelo nome só de vez em quando: quem decide a vez é o código (no máximo 1 a cada 4 respostas, nunca seguidas)."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import nome_usuario as N


class Nome(unittest.TestCase):
    def setUp(self): N._CONTA.update(desde=N.ENTRE, quando=0.0)

    def test_limpa(self):
        self.assertEqual(N.nome({"nome_usuario": "  ana maria "}), "Ana Maria")
        self.assertEqual(N.nome({"nome_usuario": "DJ 123"}), "DJ")
        self.assertEqual(N.nome({}), "")

    def test_de_vez_em_quando(self):
        cfg, agora = {"nome_usuario": "Ana"}, [1000.0]
        with mock.patch.object(N.random, "random", return_value=0.0), mock.patch.object(N.time, "time", lambda: agora[0]):
            usos = []
            for _ in range(20): agora[0] += 30; usos.append(bool(N.vez(cfg)))
        self.assertTrue(usos[0]); self.assertLessEqual(sum(usos), 20 // (N.ENTRE + 1) + 1)
        self.assertFalse(any(a and b for a, b in zip(usos, usos[1:])))  # nunca em respostas seguidas

    def test_sem_nome_nada(self):
        self.assertEqual(N.vez({}), ""); self.assertEqual(N.instrucao({}), "")

    def test_na_frase(self):
        self.assertEqual(N.na_frase("Falou! Qualquer coisa, me chama.", "Ana"), "Falou, Ana! Qualquer coisa, me chama.")
        self.assertEqual(N.na_frase("Indo dormir. Até mais.", "Ana"), "Indo dormir. Até mais, Ana.")
        self.assertEqual(N.na_frase("Falou!", ""), "Falou!")

    def test_instrucao(self):
        with mock.patch.object(N.random, "random", return_value=0.0): self.assertIn("Ana", N.instrucao({"nome_usuario": "Ana"}))
        self.assertIn("não use o nome", N.instrucao({"nome_usuario": "Ana"}))  # logo em seguida: não


if __name__ == "__main__": unittest.main()
