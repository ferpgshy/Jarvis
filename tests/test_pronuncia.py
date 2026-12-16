"""Quais trechos da fala vão com a voz inglesa."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pronuncia
en = lambda f: [t for l, t in pronuncia.separa(f) if l == "en"]

class Numeros(unittest.TestCase):
    def test_extenso(self):
        for n, e in [(0, "zero"), (24, "vinte e quatro"), (100, "cem"), (101, "cento e um"), (1000, "mil"), (1001, "mil e um"), (1500, "mil e quinhentos"), (2026, "dois mil e vinte e seis"), (2000000, "dois milhões")]:
            self.assertEqual(pronuncia.extenso(n), e)
    def test_frase(self):
        f = pronuncia.numeros_por_extenso
        self.assertEqual(f("Agora faz 24 graus."), "Agora faz vinte e quatro graus.")
        self.assertEqual(f("em 16%"), "em dezesseis por cento")
        self.assertEqual(f("27,5 graus"), "vinte e sete vírgula cinco graus")
        for fica in ["versão 1.0.27", "IP 192.168.0.1", "São 20:45."]: self.assertEqual(f(fica), fica)

class Lexico(unittest.TestCase):
    def test_nomes(self):
        self.assertEqual(pronuncia.lexico("O Jarvis-Launcher abriu."), "O Djárvis-Lâuntcher abriu.")
        self.assertEqual(pronuncia.lexico("Parei a IA."), "Parei a i á.")
        self.assertEqual(pronuncia.lexico("Ele ia sair."), "Ele ia sair.")  # verbo ir fica
    def test_kokoro(self):
        self.assertEqual(pronuncia.lexico("Abri o Spotify no wi-fi.", "kokoro"), "Abri o Spótifai no Uái-fái.")
        self.assertEqual(pronuncia.lexico("O Claude Code quer criar.", "kokoro"), "O Clód Côud quer criar.")
        self.assertEqual(pronuncia.lexico("Abri o Spotify.", "piper"), "Abri o Spotify.")  # no Piper o Spotify já saía certo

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
