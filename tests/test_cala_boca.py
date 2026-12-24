"""Mandar ele calar, o nome no fim da frase ("abre o Spotify, Jarvis!") e o "por que" que virava música."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("JARVIS_DADOS", tempfile.mkdtemp()); sys.argv = ["jarvis.py", "--texto"]
import cerebro, comandos, conversa_voz, jarvis as J, telemetria

CALA = """cala a boca|cala a boca, Jarvis!|Jarvis, cala a boca|cala boca|cale a boca|cala essa boca|cala a tua boca, Jarvis|cala a boca aí mano|cala a boca, por favor|cala a boca de uma vez|cala a boca, porra|que saco, cala a boca|aff, cala a boca, Jarvis|calaboca|cale-se|cala-te|se cala|calado|calada, Jarvis|fica calado|fica quieto|fica quietinho aí|fique quieto, Jarvis
quieto|quieto, Jarvis!|silêncio|silêncio, Jarvis|faz silêncio|shhh|shh, Jarvis|psiu|xiu|fecha a boca|fecha essa boca, Jarvis|fecha o bico|fecha a matraca|bico calado|bico fechado|boca fechada, Jarvis|para de falar|para de falar, Jarvis|pare de falar|para de responder|para de responder, Jarvis|para de se meter|para de tagarelar|para de falar sozinho|chega de papo|chega de falar, Jarvis
não fala nada|não responde|não responde nada, Jarvis|não precisa responder|não precisava ter falado|não era pra responder|não era pra você responder, Jarvis|ninguém te chamou|ninguém te chamou, Jarvis|ninguém te perguntou nada|ninguém falou com você|ninguém tá falando com você|ninguém pediu sua opinião|quem te chamou?|quem te chamou, Jarvis?|quem falou com você?|quem perguntou?|eu não te chamei|não te perguntei nada|não pedi sua opinião|não é da sua conta
não falei com você|eu não falei com você, Jarvis|não tô falando contigo|não era com você, cala a boca|não foi com você|isso não é com você|por que você respondeu?|por que você tá falando?|por que você respondeu, Jarvis?|por que você acordou sozinho?|por que você tá falando sozinho?|por que você respondeu se eu não te chamei?|pq vc respondeu?|por que você se meteu?|fica na sua|fica na tua, Jarvis|fica de boa|fica de bico fechado|cala a boca, ninguém te chamou|cala a boca, você é muito chato
Por que eu falei outra coisa e o Jarvis respondeu? Cala a boca, Jarvis!|Eu tava falando com a minha irmã. Fica quieto.|Você fala demais. Cala a boca!|Mano, por que ele respondeu? Fica quieto, Jarvis.|Ninguém te chamou. Cala a boca.|Eu falei com o meu amigo, cala a boca, Jarvis|você respondeu do nada, fica quieto|cala a boca e fica quieto""".replace("\n", "|").split("|")
# parecidas, mas são outra coisa
NAO_CALA = """toca a música cala a boca|toca Cala a Boca do Mc Teteu|pesquisa cala a boca já morreu|o que significa cala a boca?|quem canta cala a boca?|como se diz cala a boca em inglês?|traduz cala a boca pra inglês|manda cala a boca pro João|escreve cala a boca|ele falou: cala a boca|ela disse "cala a boca"|para de falar, abre o Discord|cala a boca e abre o Spotify|fica quieto, muda a cor do botão pra azul|muda o menu de lugar e não fala nada|eu quero o botão azul, fica quieto
fecha a janela|fecha o Discord|fecha o bico do gás|para a música|para de tocar|para de repetir|para de gravar|silencia o Discord|fala mais baixo|não fala nada pro João|quem te criou?|quem é você?|quem descobriu o Brasil?|por que você é azul?|por que você respondeu isso daquele jeito na pergunta do planeta?|por que você ligou o ar?|a resposta saiu pela metade, calada|ela ficou calada na reunião|me lembra de ficar quieto às 8|qual a capital da França?|chega mais cedo amanhã|abre o Spotify, Jarvis""".replace("\n", "|").split("|")

class MandarCalar(unittest.TestCase):
    def test_dezenas_de_jeitos(self):
        self.assertGreater(len(CALA), 90)
        for x in CALA:
            with self.subTest(x): self.assertEqual(comandos.interpretar(x), [("parar", {})])
    def test_parecidas_nao(self):
        for x in NAO_CALA:
            with self.subTest(x): self.assertFalse(comandos.manda_calar(x)); self.assertNotEqual(comandos.interpretar(x), [("parar", {})])
    def test_na_conversa_ao_vivo(self):
        """Era pedido novo pro Code: "ninguém te chamou" punha a IA pra trabalhar."""
        for x in CALA:
            for ocupado in (False, True):
                with self.subTest(x, ocupado=ocupado): self.assertIn(conversa_voz.entende(x, ocupado)[0], ("cala", "para", "nada"))
        for x in ("fica quieto, muda a cor do botão pra azul", "muda o menu de lugar e não fala nada", "eu quero o botão azul, fica quieto", "por que você ligou o menu na direita?", "esse botão não fala nada, troca o texto", "quem perguntou o preço tem que ver o valor na hora"):
            with self.subTest(x): self.assertEqual(conversa_voz.entende(x)[0], "pedido")

class NomeNoFim(unittest.TestCase):
    PEDIDOS = """abre o Spotify|fecha o Discord|aumenta o volume|pausa a música|pause essa música|próxima música|que horas são|toca Jorge e Mateus|toca blinding lights|cancela|desliga o PC|liga o ar|coloca o ar em 23 graus|tira um print|como tá o PC|me lembra de beber água em 10 minutos|coloca um timer de 5 minutos|pesquisa receita de bolo|deixa pra lá|quanto é 32 vezes 4|vai chover hoje|anota comprar pão|esquece|abre o YouTube e pesquisa gatos|minimiza tudo|bloqueia o PC|curte essa música|deixa um recado pro Pedro dizendo que cheguei|organiza meus downloads|abre a calculadora|aumenta o som do Spotify|chega, obrigado|começa de novo essa música|que música é essa""".split("|")
    def test_vale_igual_com_e_sem_o_nome(self):
        """"abre o Spotify, Jarvis!" procurava "spotify jarvis"; "cancela, Jarvis" não fazia nada."""
        for x in self.PEDIDOS:
            limpo = comandos.interpretar(x); self.assertTrue(limpo, x)
            for fim in (", Jarvis", ", Jarvis!", ", jarvis.", " , Jarvis...", ". Jarvis!"):
                with self.subTest(x + fim): self.assertEqual(comandos.interpretar(x + fim), limpo)
        for x in ("abre o Spotify", "toca blinding lights", "aumenta o volume", "pesquisa receita de bolo", "cala a boca", "toca matuê", "abre o calendário de abril"):  # o ouvido nem sempre põe a vírgula
            with self.subTest(x): self.assertEqual(comandos.interpretar(x + " Jarvis"), comandos.interpretar(x))
    def test_quando_o_nome_faz_parte(self):
        for x in ("desliga o Jarvis", "abre a pasta Jarvis", "pesquisa sobre o Jarvis", "toca a música do Jarvis", "manda mensagem pro Jarvis", "bom dia, Jarvis", "voltei, Jarvis", "desliga, Jarvis", "tchau, Jarvis", "quem é o Jarvis?", "atualiza o Jarvis", "digita oi, Jarvis", "abre o site do Jarvis", "Jarvis", ""):
            with self.subTest(x): self.assertEqual(comandos.sem_nome(x), x)
        self.assertEqual(comandos.interpretar("desliga, Jarvis"), [("dormir", {})]); self.assertEqual(comandos.interpretar("voltei, Jarvis")[0][0], "bom_dia")
        self.assertEqual(comandos.sem_nome("quem descobriu o Brasil, Jarvis?"), "quem descobriu o Brasil?")

class PorQue(unittest.TestCase):
    def test_por_que_nao_toca_musica(self):
        """"por que o céu é azul?" tocava uma música chamada "que o céu é azul"."""
        for x in ("por que o céu é azul?", "por que o gato mia?", "por que a internet caiu?", "por que você não abriu?", "por quê?", "porque o céu é azul?", "por que nada funciona", "por que os gatos ronronam?", "por que ele fez isso?", "por que o céu é azul, Jarvis?", "por quanto tempo cozinha o ovo?", "por onde eu começo?", "por qual motivo chove?", "por favor", "por mim tanto faz", "por exemplo", "por enquanto não", "por acaso hoje é feriado?", "por isso eu falei", "por hoje é só", "por que parou?", "por que choveu tanto ontem?"):
            with self.subTest(x): self.assertNotIn("tocar", [a for a, _ in comandos.interpretar(x) or []])
    def test_por_de_colocar_continua(self):
        for x, b in (("por uma playlist de rock", "rock"), ("por jorge e mateus pra tocar", "jorge e mateus"), ("toca por enquanto", "por enquanto"), ("toca por você", "por você"), ("toca por onde andei", "por onde andei"), ("bota por que choras pra tocar", "por que choras")):
            with self.subTest(x): r = comandos.interpretar(x); self.assertEqual(r[0][0], "tocar"); self.assertEqual(r[0][1]["busca"], b)

class Caminho(unittest.TestCase):
    """O caminho de verdade da voz: o que ele faz e o que ele fala."""
    def faz(self, x):
        fez = []
        with mock.patch.object(J, "executar", lambda a, g, quieto=False: fez.append(a) or "ok"), mock.patch.object(J, "falar", lambda t, *a, **k: fez.append("falou: " + t)), mock.patch.object(telemetria, "nao_entendi", lambda f: fez.append("issue")), \
             mock.patch.object(cerebro, "pensar", lambda f, *a, **k: fez.append("IA")), mock.patch.dict(J.CFG, {"cerebro": "local"}), mock.patch.dict(J.CONTEXTO), mock.patch.dict(J.ULTIMO_AJUSTE), mock.patch.object(J, "VIGIA"), mock.patch.object(J.diario, "pedido"): J._atende(x)
        return fez
    def test_calar_e_calado(self):
        """Ele respondia "Não entendi. Fala de novo?" pra quem tinha acabado de mandar calar."""
        for x in ("Cala a boca, Jarvis!", "Por que eu falei outra coisa e o Jarvis respondeu? Cala a boca, Jarvis!", "Quem te chamou, Jarvis?", "Não era com você. Fica quieto, Jarvis."):
            with self.subTest(x): self.assertEqual(self.faz(x), ["parar"])
    def test_pergunta_com_o_nome_no_fim_e_respondida(self):
        for x in ("Quem descobriu o Brasil, Jarvis?", "Me explica a fotossíntese, Jarvis.", "Por que o céu é azul, Jarvis?", "Por que o céu é azul?", "Qual a diferença entre sapo e rã, Jarvis?"):
            with self.subTest(x): self.assertEqual(self.faz(x), ["IA"])
    def test_pedido_com_o_nome_no_fim(self):
        self.assertEqual(self.faz("Abre o Spotify, Jarvis!"), ["abrir"]); self.assertEqual(self.faz("Aumenta o volume, Jarvis."), ["volume"])

if __name__ == "__main__": unittest.main()
