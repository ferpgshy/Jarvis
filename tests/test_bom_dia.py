""""Bom dia, Jarvis": a saudação com o resumo do dia. Nada de internet nem de som: as fontes são de mentira."""
import datetime, pathlib, sys, time, unittest
from unittest import mock
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI)); sys.argv = ["jarvis.py", "--texto"]
import comandos, jarvis as J, resumo_dia as R

SAUDACOES = """bom dia|Bom dia, Jarvis.|Jarvis, bom dia!|Ei Jarvis, bom dia|opa, bom dia|bom dia, meu parceiro|bom dia mano|bom diaaa|muito bom dia|bom dia bom dia|bom dia, tudo bem?|bom dia Jarvis, como você tá?|bom dia, dormiu bem?|bondia|Bom dia, chefe|e aí, bom dia|fala Jarvis, bom dia
boa tarde|boa tarde, Jarvis|Jarvis, boa tarde|boa tarde, cara|opa boa tarde|boa tarde, tudo certo?|boa tarde meu querido|olá, boa tarde|boa tarde pra você
boa noite|boa noite, Jarvis|Jarvis, boa noite|boa noite, meu amigo|opa, boa noite|boa noite, tudo bem?|boa noite, parceiro|salve, boa noite|good morning|good evening Jarvis|papai chegou|Jarvis, papai chegou|acorda Jarvis, o papai chegou|cheguei em casa|Jarvis, cheguei|voltei, Jarvis|tô em casa|Jarvis, tô de volta""".replace("\n", "|").split("|")
PEDIDOS = """me atualiza|me atualiza aí|Jarvis, me atualiza do dia|me situa|me dá o briefing|faz o briefing do dia|faz aquela intro|solta a intro|faz a intro famosa|me dá as novidades do dia|quais as novidades de hoje|o que tem pra hoje|o que eu tenho pra hoje|o que a gente tem pra hoje|como tá o meu dia|como vai ser meu dia hoje|fala sobre o meu dia|me dá o resumo da manhã|o que eu tenho hoje|me deixa a par de tudo""".split("|")
OUTROS = {"bom dia, abre o Discord": "abrir", "bom dia Jarvis, como tá o tempo?": "clima", "boa noite Jarvis, desliga o PC": "desligar", "manda um bom dia pra Maria no discord": "mensagem", "escreve bom dia pessoal": "digitar", "toca bom dia do Nando Reis": "tocar", "vai dormir": "dormir", "tchau Jarvis": "dormir",
          "boa tarde, toca Numb": "tocar", "oi Jarvis": "responder", "olá": "responder", "resumo do dia": "diario", "bom dia, que horas são?": "hora"}

class OQueEleEntende(unittest.TestCase):
    def test_saudacoes(s):
        s.assertGreaterEqual(len(SAUDACOES), 40)
        for f in SAUDACOES:
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("bom_dia", {"tudo": False})])
    def test_pedir_o_resumo(s):
        for f in PEDIDOS:
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("bom_dia", {"tudo": True})])
    def test_o_que_nao_e(s):
        for f, a in OUTROS.items():
            with s.subTest(f): r = comandos.interpretar(f); s.assertTrue(r and r[0][0] == a, r)
        for f in ("acordei cedo hoje e tô cansado", "voltei a estudar", "como foi o dia das mães", "bom dia é uma expressão de que língua"):
            with s.subTest(f): r = comandos.interpretar(f); s.assertFalse(r and r[0][0] == "bom_dia", r)

def fontes(**k):
    f = {"hora": lambda: "São 8 da manhã.", "data": lambda: "segunda, 21 de dezembro.", "nome": lambda: "Ana", "clima": lambda q: "Agora em Curitiba faz 20 graus, ensolarado. Hoje máxima de 28 e mínima de 17, sem chuva prevista." if q == "hoje" else "Amanhã em Curitiba: máxima de 30 e mínima de 18 graus, sem chuva prevista.",
         "icone_clima": J._icone_clima, "avisos": lambda: [], "descreve": lambda a: a["nome"], "dolar": lambda: "O dólar tá em 5 reais e 40 centavos.", "temps": lambda: (45, 50), "diario": lambda: "Hoje você ficou 3 horas usando o PC."}
    return {**f, **k}
def em(h, d=21): return datetime.datetime(2026, 12, d, h, 5)

class OResumo(unittest.TestCase):
    def setUp(s): R._ULT.update(per=None, quando=0.0)
    def fala(s, h, f=None, **k): return [t for t, _ in R.partes({}, f or fontes(), agora=em(h), **k)]
    def test_manha(s):
        with mock.patch.object(R.shutil, "disk_usage", return_value=mock.Mock(free=200 * 2 ** 30)): l = s.fala(8)
        s.assertEqual(l, ["Bom dia, Ana. São 8 da manhã. Hoje é segunda, 21 de dezembro.", "Agora em Curitiba faz 20 graus, ensolarado. Hoje máxima de 28 e mínima de 17, sem chuva prevista.", "Você não marcou nenhum alarme nem lembrete pra hoje.",
                          "O dólar tá em 5 reais e 40 centavos.", "O PC está tranquilo, com placa de vídeo em 45 graus e 200 giga livres no disco.", "Tudo pronto por aqui. É só pedir."])
    def test_tarde_e_noite(s):
        t = " ".join(s.fala(15)); s.assertTrue(t.startswith("Boa tarde, Ana.")); s.assertIn("3 horas usando o PC", t); s.assertNotIn("dólar", t)
        n = " ".join(s.fala(22)); s.assertTrue(n.startswith("Boa noite, Ana.")); s.assertIn("Amanhã em Curitiba", n); s.assertIn("pra amanhã", n); s.assertIn("vai dormir", n)
        s.assertTrue(" ".join(s.fala(1)).startswith("Boa noite")); s.assertIn("Agora em Curitiba", " ".join(s.fala(2, tudo=True)))
    def test_fonte_que_falha_fica_de_fora(s):
        def cai(*a): raise OSError("sem rede")
        l = s.fala(8, fontes(clima=cai, dolar=cai, temps=lambda: (None, None))); t = " ".join(l); s.assertNotIn("graus", t); s.assertNotIn("dólar", t); s.assertTrue(l[-1].startswith("Tudo pronto"))
        def lenta(*a): time.sleep(1.5); return "Agora faz 99 graus, nada."
        R._ULT["per"] = None; t0 = time.time(); t = " ".join(s.fala(8, fontes(clima=lenta), limite=0.3)); s.assertNotIn("99", t); s.assertLess(time.time() - t0, 1.2)
    def test_comeca_sem_esperar_a_internet(s):
        def lenta(*a): time.sleep(0.6); return "Agora faz 20 graus, sol."
        t0 = time.time(); g = R.partes({}, fontes(clima=lenta), agora=em(8)); s.assertTrue(next(g)[0].startswith("Bom dia")); s.assertLess(time.time() - t0, 0.3); g.close()
    def test_agenda(s):
        b = em(8).timestamp(); a = [{"tipo": "alarme", "fim": b + 7200, "nome": "alarme às 10"}, {"tipo": "lembrete", "fim": b + 3600, "nome": "lembrete de pegar o casaco às 9"}, {"tipo": "timer", "fim": b + 60, "nome": "timer"}, {"tipo": "alarme", "fim": b + 86400, "nome": "alarme de amanhã"}]
        s.assertEqual(R.agenda(a, em(8), "manha", lambda x: x["nome"]), "Você tem lembrete de pegar o casaco às 9 e alarme às 10."); s.assertIn("alarme de amanhã", R.agenda(a, em(22, 21), "noite", lambda x: x["nome"]))
    def test_de_novo_nao_repete_tudo(s):
        s.fala(8); l = s.fala(9); s.assertEqual(len(l), 1); s.assertIn("de novo, Ana", l[0]); s.assertGreater(len(s.fala(9, tudo=True)), 4); s.assertGreater(len(s.fala(14)), 3)
    def test_pc(s): s.assertIn("Fica de olho", R.pc((86, 60), 100)); s.assertIn("quase cheio", R.pc((50, 50), 6)); s.assertEqual(R.pc((None, None), None), "")
    def test_feriado(s):
        d = datetime.date
        for x, e in ((d(2026, 12, 25), "Natal"), (d(2026, 4, 3), "Sexta-feira Santa"), (d(2026, 6, 4), "Corpus Christi"), (d(2027, 3, 26), "Sexta-feira Santa"), (d(2026, 12, 21), "")):
            with s.subTest(x): s.assertEqual(R.feriado(x), e)

class IconeDoClima(unittest.TestCase):
    """20/12/2026: "sem chuva prevista" mostrava ícone de chuva em dia de sol."""
    def test_icones(s):
        for t, i, g in (("Agora em Curitiba faz 28 graus, ensolarado. Hoje máxima de 30 e mínima de 19, sem chuva prevista.", "sol", "28°"), ("Agora faz 22 graus, parcialmente nublado. Hoje máxima de 30 e mínima de 19, com 30 por cento de chance de chuva.", "sol_nuvem", "22°"),
                        ("Agora faz 22 graus, nublado. Hoje máxima de 30 e mínima de 19, com 80 por cento de chance de chuva.", "chuva", "22°"), ("Amanhã em Curitiba: máxima de 31 e mínima de 22 graus, com 60 por cento de chance de chuva.", "chuva", "31°"), ("Amanhã: máxima de 31 e mínima de 22 graus, sem chuva prevista.", "sol", "31°"),
                        ("Agora faz 20 graus, tempestade. Hoje máxima de 25 e mínima de 18, com 90 por cento de chance de chuva.", "tempestade", "20°"), ("Agora faz 20 graus, céu com nuvens. Hoje máxima de 25 e mínima de 18, sem chuva prevista.", "nuvem", "20°"), ("Agora faz 18 graus, garoa. Hoje máxima de 25 e mínima de 18, com 40 por cento de chance de chuva.", "chuva", "18°")):
            with s.subTest(t): s.assertEqual(J._icone_clima(t), {"icone": i, "grande": g})

class NoJarvis(unittest.TestCase):
    def test_caminho_inteiro(s):
        ilha = mock.Mock(); R._ULT.update(per=None, quando=0.0)
        with mock.patch.object(J, "ilha", ilha, create=True), mock.patch.object(J.acoes, "clima", lambda q="hoje": "Agora em Curitiba faz 20 graus, ensolarado. Hoje máxima de 28 e mínima de 17, sem chuva prevista."), mock.patch.dict(J.acoes.FUNCOES, {"cotacao": lambda m: "O dólar tá em 5 reais."}), mock.patch.object(J.sensores, "temperaturas", lambda: (40, 40)):
            r = J.executar("bom_dia", {"tudo": True})
        s.assertIn("20 graus", r); s.assertGreaterEqual(ilha.resposta.call_count, 4); s.assertIn(("Ensolarado. Hoje máxima de 28 e mínima de 17, sem chuva prevista.", "sol", None, "20°") if datetime.datetime.now().hour < 18 else mock.ANY, [c.args for c in ilha.resposta.call_args_list])
        s.assertIn("só vale por pedido de voz", J.executar("bom_dia", {}, quieto=True))

if __name__ == "__main__": unittest.main()
