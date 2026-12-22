"""Clima: a cidade em qualquer lugar da frase, o dia certo, e o site de fora do ar ou sem conhecer a cidade. Sem internet: respostas de mentira."""
import datetime, pathlib, sys, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import acoes, jarvis, requests
from comandos import interpretar, norm

def I(f): return interpretar(f, {}) or [("", {})]
def cid(f): a, g = I(f)[0]; return norm(g["cidade"]) if a == "clima" else f"virou {a or 'nada'}"

COM = ["qual o clima {em}", "como tá o clima {em}", "como que tá o clima aqui {em}", "previsão do tempo {em}", "qual a previsão do tempo {em} hoje", "me fala o clima {em} por favor", "quero saber o clima {em}",
       "vê o clima {em} pra mim", "vai chover {em}", "vai chover {em} hoje à noite", "tá chovendo {em}", "tá chovendo {em} agora", "quantos graus {em}", "quantos graus tá fazendo {em}", "temperatura {em} agora",
       "qual a temperatura {em}", "tá frio {em}", "vai fazer calor {em} hoje", "{em}, como tá o clima", "{em} como que tá o clima", "{em}, qual o clima", "{em}. Qual o clima?", "{em} vai chover", "{em} tá chovendo",
       "lá {em} tá chovendo", "e {em}, vai chover", "e {em}, como tá o tempo", "tô {em}, qual a previsão do tempo", "eu moro {em}, como tá o clima", "{em} qual a temperatura", "{em} tá quantos graus", "{em} chove hoje",
       "jarvis, {em}, qual o clima hoje", "mano, {em} vai chover hoje", "vou precisar de guarda-chuva {em}", "aqui {em} vai fazer frio hoje", "hoje {em} vai chover", "sabe se vai chover {em}"]
CIDADES = [("em Curitiba", "curitiba"), ("em São José do Rio Preto", "sao jose do rio preto"), ("no Rio de Janeiro", "rio de janeiro"), ("em Santa Rita do Passa Quatro", "santa rita do passa quatro"), ("em Gaspar", "gaspar"), ("na Bahia", "bahia")]
SEM = ["qual o clima", "como tá o clima hoje", "qual o clima na minha cidade", "qual o clima da minha região", "clima no meu bairro", "na minha área, qual o clima", "exatamente na minha área, como tá o clima", "como tá o tempo lá fora",
       "tô na praia, como tá o clima", "vai chover de manhã", "vai chover de noite", "vai chover na sexta", "vai chover no domingo", "previsão do tempo pra segunda", "previsão do tempo para sábado", "clima pra amanhã", "previsão do tempo da semana",
       "dá pra lavar roupa hoje? como tá o clima", "vai chover na hora do almoço", "preciso de casaco hoje", "como tá o clima agora no momento", "tá frio aqui em casa", "a previsão do tempo pra hoje à tarde", "vou pra academia, vai chover hoje"]

class Cidade(unittest.TestCase):
    def test_em_qualquer_lugar_da_frase(s):
        for m in COM:
            for em, c in CIDADES:
                f = m.format(em=em)
                with s.subTest(f): s.assertEqual(cid(f), c)
    def test_sem_cidade_e_a_da_pessoa(s):
        for f in SEM:
            with s.subTest(f): s.assertEqual(cid(f), "")
    def test_solta(s):
        for f, c in (("clima curitiba", "curitiba"), ("previsão do tempo recife", "recife"), ("o clima de Salvador", "salvador"), ("me fala o clima de Belo Horizonte", "belo horizonte"), ("clima de hoje em Maceió", "maceio"),
                     ("exatamente na minha área, vila das flores. qual o clima?", "vila das flores"), ("na cidade de Campinas, como tá o clima", "campinas"), ("clima bom", ""), ("clima atual", "")):
            with s.subTest(f): s.assertEqual(cid(f), c)
    def test_nunca_engole_o_pedido(s):
        for m in COM:
            for em, _ in CIDADES: s.assertNotRegex(cid(m.format(em=em)), r"\b(?:qual|como|clima|tempo|chover|graus|vai)\b")

class Dia(unittest.TestCase):
    def test_dia(s):
        for f, d in (("vai chover amanhã", "amanha"), ("vai chover depois de amanhã", "depois"), ("vai chover na sexta", "sexta"), ("vai chover na sexta-feira em Santos", "sexta"), ("previsão do tempo pra sábado", "sabado"),
                     ("como tá o clima", "hoje"), ("clima em Quinta do Sol", "hoje"), ("vai chover no domingo de manhã", "domingo"), ("previsão do tempo da próxima terça", "terca")):
            with s.subTest(f): s.assertEqual((I(f)[0][0], I(f)[0][1].get("quando")), ("clima", d))

DIA = lambda n: {"maxtempC": str(30 + n), "mintempC": "20", "hourly": [{"chanceofrain": "0"}]}
BOM = {"weather": [DIA(0), DIA(1), DIA(2)], "current_condition": [{"temp_C": "25", "weatherDesc": [{"value": "Sunny"}]}]}
def R(d=None, txt=""):
    r = mock.Mock(text=txt); r.json.side_effect = None if d else requests.exceptions.JSONDecodeError("Expecting value", "", 0); r.json.return_value = d; return r

class Site(unittest.TestCase):
    def pede(s, *respostas, **k):
        with mock.patch.dict(acoes.CFG, {"cidade": "Curitiba", "cidade_ponto": "-25.4,-49.2"}), mock.patch("requests.get", side_effect=list(respostas)) as g, mock.patch("time.sleep"): return acoes.clima(**k), g.call_count
    def test_cidade_que_nao_existe(s):
        f, n = s.pede(R(txt="location not found: upstream error"), cidade="xablau"); s.assertEqual(n, 1); s.assertTrue(f.startswith("Não achei a cidade xablau"))
    def test_site_engasgou_uma_vez(s): f, n = s.pede(R(txt="<html>502"), R(BOM)); s.assertEqual(n, 2); s.assertIn("faz 25 graus", f)
    def test_site_fora_do_ar(s):
        for r in ([R(txt=""), R(txt="")], [requests.ConnectionError(), requests.Timeout()], [R({"weather": []}), R({})]):
            f, n = s.pede(*r); s.assertEqual(n, 2); s.assertTrue(f.startswith("Não consegui ver o clima"), f)
    def test_dias(s):
        s.assertTrue(s.pede(R(BOM), quando="amanha")[0].startswith("Amanhã em Curitiba: máxima de 31"))
        f = s.pede(R(BOM), quando="depois")[0]; s.assertTrue(f.startswith("Depois de amanhã em Curitiba: máxima de 32")); s.assertEqual(jarvis._icone_clima(f)["grande"], "32°")
        hoje = datetime.date.today().weekday(); D = acoes.DIAS_CLIMA
        s.assertIn("faz 25 graus", s.pede(R(BOM), quando=D[hoje])[0]); s.assertTrue(s.pede(R(BOM), quando=D[(hoje + 1) % 7])[0].startswith("Amanhã"))
        s.assertIn("até depois de amanhã", s.pede(R(BOM), quando=D[(hoje + 4) % 7])[0])

class ForaDaIA(unittest.TestCase):
    """Isto ia pra IA pensar por segundos à toa: uma regra resolve na hora."""
    def test_ar_ligado(s):
        for ar in ("meu ar-condicionado", "o ar-condicionado", "o ar", "meu ar", "o ar do quarto", "o ar condicionado da sala"):
            for m in ("{} tá ligado?", "{} está ligado?", "{} tá desligado?", "{} ainda tá ligado?", "jarvis, {} está ligado", "vê se {} tá ligado", "me diz se {} tá ligado", "{} tá ligado ou não", "{} ficou ligado?", "deixei {} ligado?", "será que {} tá ligado", "{} tá funcionando?"):
                f = m.format(ar)
                with s.subTest(f): s.assertEqual(I(f), [("ar", {"cmd": "status"})])
    def test_ar_nao(s):
        for f in ("liga o ar", "desliga o ar", "deixa o ar ligado", "o ar tá muito frio", "desliga o ar se ele tá ligado", "o som do ar tá alto", "coloca o ar em 22"):
            with s.subTest(f): s.assertNotEqual(I(f), [("ar", {"cmd": "status"})])
    def test_nada(s):
        for f in ("nada", "nada não", "Daí nada.", "Eu nada.", "ah nada", "é nada", "não é nada", "nada, nada", "nada. Nada.", "ai nada não", "mas nada", "então nada", "nada mano", "ah, nada demais", "hum nada", "nada mesmo", "oi, nada", "não, nada", "tá, nada", "nada jarvis"):
            with s.subTest(f): s.assertEqual(I(f), [("parar", {})])
    def test_nada_de_dezenas_de_jeitos(s):
        """"pra nada" e "você nada" iam pra IA, que puxava assunto: "Pode ser pra nada", "você disse que eu não existo"."""
        for f in ('pra nada|para nada|Você nada.|vc nada|e você nada|falei nada|eu falei nada|eu não falei nada|não falei nada|disse nada|eu disse nada|eu não disse nada|não disse nada não|falei que não é nada|não é nada não|não era nada|não foi nada|foi nada não|era nada|de nada|por nada|quero nada|não quero nada|eu não quero nada não|não quero mais nada|mais nada|mais nada não|não preciso de nada|não precisa de nada|não preciso de mais nada|não tô precisando de nada|não pedi nada|eu não pedi nada mano|não tô falando nada|tô falando nada|nada agora|agora nada|por enquanto nada|nada por enquanto|nada hoje|só nada|na verdade nada|ih, nada|opa, nada não|ops, nada|né nada|já disse nada|já falei nada|eu já disse que não é nada|nada, tá|nada pô|nada véi|nada não, cara|nada com você|não quero nada de você|na da|olha, nada|Jarvis, nada|Ei Jarvis, nada|Nada. Nada. Nada.' "|" 'não falei com você|eu não falei com você|não falei contigo|não era contigo|não é com você|não é contigo|não foi com você|não tô falando com você não|não tava falando contigo|não te chamei|eu não te chamei não|não chamei você|não chamei ninguém|tô falando sozinho|tava falando sozinha|tô falando com outra pessoa|tô falando com minha mãe|tava falando com o meu amigo|estou falando com alguém|deixa|deixa aí|deixa vai|deixa assim mesmo|deixa quieto|deixa queto|deixe pra lá').split("|"):
            with s.subTest(f): s.assertEqual(I(f), [("parar", {})])
    def test_nada_que_nao_e_dispensa(s):
        for f in 'toca nada sei|toca nada mais importa|por que nada|pra que nada|o que é o nada|você não fez nada|você não falou nada|não entendi nada|não ouvi nada|nada funciona aqui|quem nada mais rápido, o peixe ou o golfinho|como se nada|o peixe nada|não tem nada pra assistir|quero nada menos que a verdade|deixa o som em 30|deixa a tela mais clara|deixa o ar em 22|não falei com a Maria ainda|pesquisa nada consta'.split("|"):
            with s.subTest(f): s.assertNotEqual(I(f), [("parar", {})])
    def test_nada_nao_cala_pedido(s):
        for f in ("toca nada sei", "nada pra fazer hoje, me dá uma ideia", "não tem nada pra assistir", "o que é o nada", "por que nada funciona"):
            with s.subTest(f): s.assertNotEqual(I(f), [("parar", {})])

if __name__ == "__main__": unittest.main()
