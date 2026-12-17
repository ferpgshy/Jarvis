"""O Jarvis não inventa: cotação vem de fonte de verdade, valor do dia não vai pra IA, a IA não promete nem diz que pesquisou,
pergunta de fato só com texto da Wikipédia, e o "sim" depois de "Quer que eu pesquise?" pesquisa de verdade."""
import os, sys, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cambio, cerebro, comandos


class Cotacao(unittest.TestCase):
    def test_regra(self):
        self.assertEqual(comandos.interpretar("Quanto que tá o dólar hoje?"), [("cotacao", {"moeda": "USD", "valor": None, "inverso": False})])
        self.assertEqual(cambio.regra("100 dólares em reais")[1], {"moeda": "USD", "valor": 100.0, "inverso": False})
        self.assertEqual(cambio.regra("R$ 50 em euro")[1], {"moeda": "EUR", "valor": 50.0, "inverso": True})
        self.assertEqual(cambio.regra("quanto tá o bitcoin")[1]["moeda"], "BTC")
        for f in ("por que o dólar subiu?", "quem inventou o dólar?", "quanto custa um iphone em dólar", "quantos quilos tem uma libra", "toca dólar do 21 savage", "eu ganho em dólar"):
            self.assertIsNone(cambio.regra(f), f)

    def test_fala(self):
        r = mock.Mock(); r.json.return_value = {"USDBRL": {"bid": "5.6673", "pctChange": "-1.63", "timestamp": str(int(time.time()))}}
        with mock.patch("requests.get", return_value=r):
            self.assertEqual(cambio.cotacao("USD"), "O dólar tá em 5 reais e 67 centavos, caindo 1,6 por cento hoje.")
            self.assertEqual(cambio.cotacao("USD", 100), "100 dólares dão 566 reais e 73 centavos.")
            self.assertEqual(cambio.cotacao("USD", 50, True), "50 reais dão 8 dólares e 82 centavos.")

    def test_sem_internet_nao_chuta(self):
        with mock.patch("requests.get", side_effect=OSError("sem rede")):
            self.assertIn("Não consegui ver a cotação", cambio.cotacao("USD"))


class NadaInventado(unittest.TestCase):
    def test_valor_do_dia_nao_vai_pra_ia(self):
        ditos = []
        with mock.patch("requests.post", side_effect=AssertionError("não pode chamar a IA")):
            cerebro._conversa("quanto tá a gasolina hoje?", {"cerebro": "local"}, ditos.append, lambda: True)
        self.assertEqual(ditos, ["Essa muda toda hora e eu não tenho o número certo aqui. Quer que eu pesquise no Google?"])
        self.assertEqual(cerebro.resposta_da_oferta("sim, quero"), "quanto tá a gasolina hoje")
        self.assertIsNone(cerebro.resposta_da_oferta("sim"))  # a oferta vale uma vez só

    def test_nao_quer(self):
        cerebro.OFERTA.update(busca="x", quando=time.time()); self.assertIs(cerebro.resposta_da_oferta("não, deixa"), False)

    def test_corta_promessa_e_pesquisa_falsa(self):
        for f in ("Quer que eu te avise quando ele cair pro bolso?", "Me avisa se quer que eu busque no Google", "Pesquisei aqui e deu 5,01", "Posso abrir pra você"):
            self.assertTrue(cerebro.MENTIRA.search(f), f)
        for f in ("Vou te contar uma piada.", "Eu iria de pizza, curto mais."):
            self.assertFalse(cerebro.MENTIRA.search(f), f)

    def test_fato_sem_texto_nao_responde(self):
        ditos = []
        with mock.patch.object(cerebro, "wiki", return_value=""), mock.patch("requests.post", side_effect=AssertionError("não pode chamar a IA")):
            cerebro._conversa("quem é o prefeito de Matão?", {"cerebro": "local"}, ditos.append, lambda: True)
        self.assertEqual(ditos, ["Não sei essa com certeza. Quer que eu pesquise no Google?"])

    def test_pedaco_solto(self):
        for f in ("meu Deus.", "seis vezes.", "Fiz. Cal"): self.assertTrue(comandos.fragmento(f), f)
        for f in ("bom dia", "me conta uma piada", "Pizza?", "obrigado", "valeu"): self.assertFalse(comandos.fragmento(f), f)


if __name__ == "__main__": unittest.main()
