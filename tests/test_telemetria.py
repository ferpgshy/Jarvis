"""Telemetria: só com autorização, limpa o que identifica a pessoa, junta erros iguais e respeita o limite do dia. Sem internet (envio falso)."""
import os, pathlib, sys, tempfile, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import telemetria as T

class Limpeza(unittest.TestCase):
    def test_tira_o_que_identifica(s):
        home = str(pathlib.Path.home()); u = os.environ.get("USERNAME", "fulano")
        t = T.limpa(f'File "{home}\\\\AppData\\\\x.py" manda pra joao.silva@gmail.com o https://site.com/a?b=1 cpf 12345678900 do {u}')
        s.assertNotIn(home, t); s.assertNotIn("joao.silva@gmail.com", t); s.assertNotIn("https://", t); s.assertNotIn("12345678900", t)
        if len(u) >= 3: s.assertNotIn(u.lower(), t.lower())
        s.assertIn("<email>", t); s.assertIn("<link>", t); s.assertIn("<numero>", t)
    def test_corta_o_tamanho(s):
        s.assertLessEqual(len(T.limpa("a" * 9000)), 3000)

class Fila(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.TemporaryDirectory(); T._E.update(ligada=False, arq=pathlib.Path(s.d.name) / "t.json", versao="9.9.9", fila=[], vistos=set())
    def tearDown(s): T._E.update(ligada=False, fila=[], vistos=set()); s.d.cleanup()
    def test_desligada_nao_guarda_nada(s):
        s.assertFalse(T.nao_entendi("abre usas configuracoes")); s.assertEqual(T._E["fila"], [])
    def test_erro_igual_mesma_assinatura(s):
        T._E["ligada"] = True
        def falha():
            def dentro(): raise KeyError("x")
            dentro()
        sig = []
        for _ in range(2):
            try: falha()
            except KeyError as e: sig.append(T._assinatura_erro(e, e.__traceback__))
        s.assertEqual(sig[0], sig[1])
        try: falha()
        except KeyError as e: s.assertTrue(T.erro(e, "teste")); s.assertFalse(T.erro(e, "teste"))  # o mesmo erro só uma vez por sessão
        ev = T._E["fila"][0]; s.assertEqual(ev["tipo"], "erro"); s.assertIn("KeyError", ev["detalhe"])
    def test_envia_junto_e_respeita_o_limite(s):
        T._E["ligada"] = True; enviados = []
        for i in range(40): T.nao_entendi(f"pedido estranho {chr(97 + i % 26)}{chr(97 + i // 26)}")  # 40 textos diferentes (números não contam na assinatura)
        n = T.enviar_agora(post=lambda p: enviados.append(p) or True)
        s.assertEqual(n, T.LIMITE_DIA); s.assertEqual(len(enviados[0]["eventos"]), T.LIMITE_DIA)
        p = enviados[0]; s.assertEqual(p["versao"], "9.9.9"); s.assertEqual(len(p["id"]), 32)
        for i in range(5): T.nao_entendi(f"mais um {i}")
        s.assertEqual(T.enviar_agora(post=lambda p: True), 0)  # já mandou 30 hoje
    def test_sem_internet_guarda_pra_depois(s):
        T._E["ligada"] = True; T.nao_entendi("toca a lot do twan one savage")
        s.assertEqual(T.enviar_agora(post=lambda p: False), 0); s.assertEqual(len(T._E["fila"]), 1)
        s.assertEqual(T.enviar_agora(post=lambda p: True), 1); s.assertEqual(T._E["fila"], [])

class Chamados(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.TemporaryDirectory(); T._E.update(ligada=True, arq=pathlib.Path(s.d.name) / "t.json", versao="9.9.9", fila=[], vistos=set()); T._CH.update(n=0, por={})
    def tearDown(s): T._E.update(ligada=False, fila=[], vistos=set()); T._CH.update(n=0, por={}); s.d.cleanup()
    def test_junta_e_resume_so_numeros(s):
        for i in range(30): T.chamado("ei", 0.45, 0.6, aceito=True)
        for i in range(20): T.chamado("frase", 1.0, 0.2)  # voz recusada
        for i in range(10): T.chamado("ei", 0.27, None, quase=True)
        s.assertEqual(len(T._E["fila"]), 1)  # 60 tentativas: um resumo só
        d = T._E["fila"][0]["dados"]["por"]
        s.assertEqual((d["ei"]["tentativas"], d["ei"]["atendeu"], d["ei"]["quase"]), (40, 30, 10))
        s.assertEqual((d["frase"]["voz_recusou"], d["frase"]["voz"][2]), (20, 20))
        s.assertNotIn("texto", T._E["fila"][0])  # nada do que a pessoa falou
    def test_diz_ha_quanto_tempo_atendeu(s):
        for i in range(60): T.chamado("pt", 1.0, 0.1, disse=i == 7)
        d = T._E["fila"][0]["dados"]; s.assertIsNone(d["atendeu_ha_h"]); s.assertEqual(d["por"]["pt"]["disse_jarvis"], 1)
        T.chamado("ei", 0.5, 0.6, aceito=True); [T.chamado("ei", 0.2, None, quase=True) for _ in range(59)]; s.assertEqual(T._E["fila"][1]["dados"]["atendeu_ha_h"], 0.0)
        [T.chamado("pt", 1.0, 0.1) for _ in range(60)]; s.assertEqual(T._E["fila"][2]["dados"]["atendeu_ha_h"], 0.0)  # lembra entre um resumo e outro
    def test_desligada_nao_conta(s):
        T._E["ligada"] = False; T.chamado("ei", 0.5, 0.5, aceito=True); s.assertEqual(T._CH["n"], 0)

if __name__ == "__main__": unittest.main()
