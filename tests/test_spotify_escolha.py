"""Escolha da faixa entre os resultados da busca (sem internet: resultados de mentira)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spotify

def faixa(nome, artista, pop): return {"name": nome, "artists": [{"name": artista}], "popularity": pop, "uri": nome}

class Escolha(unittest.TestCase):
    def escolhe(self, busca, itens):
        velho = spotify._procura; spotify._procura = lambda cid, q, tipo: list(itens)
        try: return spotify._buscar("x", busca, "track")["uri"]
        finally: spotify._procura = velho
    def test_nao_pega_slowed_que_nao_foi_pedida(self):
        itens = [faixa("Revenge - Super Slowed", "Fulano", 40), faixa("Revenge", "Banda", 70), faixa("Calm Down", "Outra", 85)]
        self.assertEqual(self.escolhe("calm revenge", itens), "Revenge")
    def test_exato_prefere_original(self):
        itens = [faixa("Numb - Slowed + Reverb", "X", 50), faixa("Numb", "Linkin Park", 85)]
        self.assertEqual(self.escolhe("numb", itens), "Numb")
    def test_slowed_quando_pedida(self):
        itens = [faixa("Numb", "Linkin Park", 85), faixa("Numb - Slowed", "X", 50)]
        self.assertEqual(self.escolhe("numb slowed", itens), "Numb - Slowed")

if __name__ == "__main__": unittest.main()
