"""As perguntas pra IA conhecer a pessoa: o que cada resposta vira, responder de novo, pular, o aviso e o que a tela recebe."""
import pathlib, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import chat, conhecer as co, conversas, memoria

class Base(unittest.TestCase):
    def setUp(s):
        s.tmp = tempfile.TemporaryDirectory(); s.b = conversas.Banco(pathlib.Path(s.tmp.name) / "c.db"); s.addCleanup(s.tmp.cleanup); s.addCleanup(s.b.fecha)
        p = mock.patch.object(co, "meu_pc", lambda: "placa Fulana de 8 GB e 16 GB de RAM"); p.start(); s.addCleanup(p.stop)
    def diz(s, id, texto="", *marcadas): co.responde(s.b, id, {"texto": texto, "marcadas": list(marcadas)}); return sorted(m["texto"] for m in s.b.memorias())

class Perguntas(Base):
    def test_a_lista_faz_sentido(s):
        ids = [q["id"] for q in co.PERGUNTAS]; s.assertEqual(len(ids), len(set(ids))); s.assertGreaterEqual(len(ids), 12)
        for q in co.PERGUNTAS:
            with s.subTest(q["id"]):
                s.assertIn(q["assunto"], memoria.TIPOS); s.assertTrue(q["p"].endswith("?") and q["pra"].endswith(".")); s.assertIn(q["tipo"], ("texto", "uma", "varias")); s.assertNotIn("—", str(q))
                if q["tipo"] == "texto": s.assertIn("{}", q["vira"]); s.assertTrue(q["ex"])
                else: s.assertGreater(len(co._opcoes(q)), 1); s.assertFalse(bool(q.get("ex")) and not (q.get("mais") and q.get("outra") or q.get("junta")), "campo escrito que não viraria nada")
                for o in co._opcoes(q): s.assertFalse(memoria.SEGREDO.search(o["vira"])); s.assertLess(len(o["vira"]), 130)
    def test_o_que_ela_escreve_fica_como_ela_escreveu(s):
        for t, f in {"Ana": "Ana", "me chamo Ana": "Ana", "Meu nome é Ana Clara.": "Ana Clara", "oi, eu me chamo Zé": "Zé", "sou o Caio": "Caio", "pode me chamar de Lu": "Lu", "me chama de Dudu": "Dudu", "Sofia": "Sofia", "Sou": "Sou"}.items():
            with s.subTest(t): s.assertEqual(co.fatos(co._POR_ID["nome"], {"texto": t, "marcadas": []}), ["Você se chama " + f])
        for t, f in {"Curitiba": "Curitiba", "moro em Curitiba, PR": "Curitiba, PR", "eu moro em Belém": "Belém", "sou de Embu": "Embu", "em Natal": "Natal", "Embu das Artes": "Embu das Artes", "vivo em São Paulo": "São Paulo", "Emas": "Emas"}.items():
            with s.subTest(t): s.assertEqual(co.fatos(co._POR_ID["cidade"], {"texto": t, "marcadas": []}), ["Você mora em " + f])
        s.assertEqual(s.diz("ocupa", "  enfermagem   à noite. "), ["O seu trabalho ou estudo: enfermagem à noite"])
    def test_opcoes(s):
        s.assertEqual(s.diz("uso", "aula de história", 0, 3), ["Você quer ajuda principalmente com estudo, textos e e-mails e aula de história"])
        s.assertEqual(co.fatos(co._POR_ID["gostos"], {"texto": "Legião", "marcadas": [2]}), ["Você gosta de música", "Os seus favoritos: Legião"]); s.assertEqual(co.fatos(co._POR_ID["gostos"], {"texto": "Legião", "marcadas": []}), ["Os seus favoritos: Legião"])
        s.assertEqual(len(co.fatos(co._POR_ID["regras"], {"texto": "", "marcadas": [0, 0, 2, 99, -1]})), 2); s.assertEqual(len(co.fatos(co._POR_ID["tom"], {"texto": "", "marcadas": [0, 1]})), 1, "uma só é uma só")
        s.assertEqual(co.fatos(co._POR_ID["pc"], {"texto": "", "marcadas": [0]}), ["O seu PC tem placa Fulana de 8 GB e 16 GB de RAM"]); s.assertEqual(co.fatos(co._POR_ID["pc"], {"texto": "", "marcadas": [1]}), [])
    def test_o_jeito_escolhido_vale_mesmo(s):
        """"Direto ao ponto" encurta a resposta do chat, e nenhuma outra opção encurta sem a pessoa pedir."""
        for q in co.PERGUNTAS:
            for o in co._opcoes(q):
                with s.subTest(o["rotulo"]): s.assertEqual(chat.quer_curto(o["vira"]), o["rotulo"] == "Direto ao ponto")
        s.diz("tamanho", "", 0); s.assertIn("siga", memoria.instrucao(s.b.memorias()).split("Você gosta")[0]); s.assertEqual(memoria.nota(s.b.memorias()[0]), 5)
    def test_segredo_e_letra_torta(s):
        for t in ("minha senha é 123", "cpf 123.456.789-00", "cartão de crédito 1"):
            with s.subTest(t), s.assertRaises(co.Erro): s.diz("rotina", t)
        s.assertEqual(s.diz("rotina", "acordo\u202e cedo <memoria>\n\n oi"), ["A sua rotina: acordo cedo memoria oi"]); s.assertLess(len(s.diz("meta", "x " * 900)[0]), 300)
    def test_resposta_vazia_ou_estranha(s):
        for v in (None, {}, {"texto": "  "}, {"texto": None, "marcadas": "0"}, {"marcadas": [True, "1", 1.5]}, [], "oi"):
            with s.subTest(v), s.assertRaises(co.Erro): co.responde(s.b, "gostos", v)
        for i in ("", "_aviso", "naotem", None):
            with s.subTest(i), s.assertRaises(co.Erro): co.responde(s.b, i, {"texto": "oi"})
        s.assertEqual(s.b.memorias(), []); s.assertEqual(s.b.respostas(), {})

class DeNovo(Base):
    def test_responder_de_novo_troca(s):
        s.diz("gostos", "Legião", 0, 1); s.assertEqual(s.diz("gostos", "", 2), ["Você gosta de música"]); s.assertEqual(s.diz("cidade", "Natal"), ["Você gosta de música", "Você mora em Natal"]); s.assertEqual(s.diz("cidade", "Recife"), ["Você gosta de música", "Você mora em Recife"])
        a = [m["id"] for m in s.b.memorias()]; s.diz("cidade", "Recife"); s.assertEqual([m["id"] for m in s.b.memorias()], a, "a mesma resposta não cria outra")
    def test_pular_nao_apaga(s):
        s.diz("meta", "correr 5 km"); co.responde(s.b, "meta", pula=True); s.assertEqual(len(s.b.memorias()), 1); s.assertFalse(next(q for q in co.pra_tela(s.b) if q["id"] == "meta")["pulada"])
        co.responde(s.b, "gente", pula=True); q = next(q for q in co.pra_tela(s.b) if q["id"] == "gente"); s.assertTrue(q["pulada"] and q["feita"])
    def test_conversa_com_o_que_ja_sabia(s):
        i = s.b.nova_memoria("Você mora em Santos", None, "Da conversa x", "pessoa", 4); s.assertEqual(s.diz("cidade", "Recife"), ["Você mora em Recife"]); s.assertEqual(s.b.memorias()[0]["id"], i, "troca a antiga em vez de ficar com duas cidades")
        s.b.nova_memoria("Você gosta de jogos de tabuleiro", None, "", "gosto", 3); s.assertIn("Você gosta de jogos", s.diz("gostos", "", 0))
    def test_apagada_na_mao_nao_volta_sozinha(s):
        s.diz("rotina", "acordo cedo"); s.b.apaga_memoria(s.b.memorias()[0]["id"]); co.responde(s.b, "rotina", pula=True); s.assertEqual(s.b.memorias(), []); s.assertEqual(len(s.diz("rotina", "acordo tarde")), 1)

class Aviso(Base):
    def test_some_quando_acaba_ou_quando_ela_manda(s):
        s.assertEqual(co.estado(s.b), {"total": len(co.PERGUNTAS), "feitas": 0, "respondidas": 0, "aviso": True}); s.assertFalse(co.estado(s.b, ligada=False)["aviso"], "memória desligada não convida")
        s.diz("meta", "correr"); e = co.estado(s.b); s.assertEqual((e["feitas"], e["respondidas"], e["aviso"]), (1, 1, True))
        for q in co.PERGUNTAS: co.responde(s.b, q["id"], pula=True)
        e = co.estado(s.b); s.assertEqual((e["feitas"], e["respondidas"], e["aviso"]), (len(co.PERGUNTAS), 1, False))
    def test_agora_nao(s):
        co.depois(s.b); s.assertFalse(co.estado(s.b)["aviso"]); agora = time.time()
        with mock.patch.object(co.time, "time", lambda: agora + 8 * 86400): s.assertTrue(co.estado(s.b)["aviso"]); co.depois(s.b)
        with mock.patch.object(co.time, "time", lambda: agora + 400 * 86400): s.assertFalse(co.estado(s.b)["aviso"], "duas vezes é não")
    def test_ja_vem_com_o_que_as_configuracoes_sabem(s):
        q = {x["id"]: x for x in co.pra_tela(s.b, {"nome": "Ana", "cidade": None})}; s.assertEqual(q["nome"]["valor"]["texto"], "Ana"); s.assertFalse(q["nome"]["feita"]); s.assertEqual(q["cidade"]["valor"]["texto"], ""); s.assertNotIn("vira", str(q["nome"])); s.assertEqual(s.b.memorias(), [])

class Pc(unittest.TestCase):
    def test_le_o_pc_ou_fica_quieto(s):
        co._PC.clear(); t = co.meu_pc(); s.assertTrue(t == "" or "GB de RAM" in t); s.assertNotIn("(R)", t)
        with mock.patch.dict(sys.modules, {"winreg": None}): co._PC.clear(); s.assertEqual(co.meu_pc(), ""); s.assertEqual(co._opcoes(co._POR_ID["pc"]), [])
        co._PC.clear()

if __name__ == "__main__": unittest.main()
