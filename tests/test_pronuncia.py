"""Quais trechos da fala vão com a voz inglesa."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pronuncia
en = lambda f: [t for l, t in pronuncia.separa(f) if l == "en"]

class Ingles(unittest.TestCase):
    def test_nomes_em_ingles(self):
        self.assertEqual(en("Tocando Shape of You, de Ed Sheeran."), ["Shape of You", "Ed Sheeran"])
        self.assertEqual(en("Tocando Eye of the Tiger, de Survivor."), ["Eye of the Tiger"])
        self.assertEqual(en("Abrindo League of Legends."), ["League of Legends"])
        self.assertEqual(en("Volume do Discord em 20."), ["Discord"])
        self.assertEqual(en("Tocando Billie Jean, de Michael Jackson."), ["Billie Jean", "Michael Jackson"])

    def test_portugues_fica(self):
        for f in ["Amanhã: máxima de 26 graus e 81% de chance de chuva.", "Beleza, te aviso em 15 minutos.", "Abrindo YouTube.", "Spotify em 30.",
                  "Abrindo CASIMIRO REAGE: o menino-imã.", "Me lembra de tirar a pizza.", "Não achei nenhum programa parecido com banco do brasil.",
                  "Hoje está nublado com vento fraco.", "Processador em 16%, placa de vídeo em 51 graus."]:
            self.assertEqual(en(f), [], f)

    def test_arquivo_e_site_ficam(self):
        self.assertNotIn("lista.txt", en("O Claude quer criar o arquivo lista.txt. Posso?"))

    def test_texto_inteiro_preservado(self):
        f = "Tocando Shape of You, de Ed Sheeran."
        self.assertEqual("".join(t for _, t in pronuncia.separa(f)).replace(" ", ""), f.replace(" ", ""))

if __name__ == "__main__": unittest.main()
