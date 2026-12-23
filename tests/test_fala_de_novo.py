"""20/12/2026: "aumente o ar-condicionado" -> "Não entendi. Fala de novo?" e ele NÃO ouviu a resposta. Sem som, sem microfone, sem ar de verdade."""
import pathlib, sys, time, unittest
from unittest import mock
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI)); sys.argv = ["jarvis.py", "--texto"]
import comandos, jarvis as J, lg

MAIS = """aumente o ar-condicionado|aumenta o ar-condicionado|aumenta o ar|aumente o ar|aumente o ar condicionado por favor|pode aumentar o ar|você pode aumentar o ar?|aumentar o ar-condicionado|suba o ar|sobe o ar|suba a temperatura do ar|aumente a temperatura do ar-condicionado|aumenta a temperatura|aumente um pouco o ar|aumenta o ar um pouquinho|aumenta mais o ar|aumenta o ar aí|Jarvis, aumente o ar
esquenta o ar|esquente o ar|esquenta um pouco o ar|deixa o ar mais quente|deixe o ar-condicionado mais quente|coloca o ar mais quente|bota o ar mais quentinho|quero o ar mais quente|deixa o ar menos frio|deixa o ar menos gelado|sobe um grau|aumenta um grau|aumente um grau no ar|mais um grau no ar|eleva a temperatura do ar""".replace("\n", "|").split("|")
MENOS = """abaixe o ar-condicionado|abaixa o ar|abaixa o ar-condicionado|baixa o ar|diminua o ar|diminui o ar-condicionado|diminuir o ar|pode diminuir o ar|reduza o ar|reduz a temperatura do ar|abaixe a temperatura|diminua um pouco o ar|esfria o ar|esfrie o ar|esfria mais o ar|gela o ar|gela mais o ar|deixa o ar mais frio|deixe o ar mais gelado|deixa o ar-condicionado mais geladinho
coloca o ar mais fresco|bota o ar mais frio|quero o ar mais gelado|deixa o ar menos quente|aumenta o frio do ar|abaixa um grau|desce um grau|diminua um grau no ar|menos um grau no ar|abaixa o ar um pouquinho aí""".replace("\n", "|").split("|")
COM_GRAU = {"aumenta o ar em 2 graus": ("mais", 2), "aumente dois graus no ar": ("mais", 2), "sobe três graus": ("mais", 3), "abaixa 2 graus": ("menos", 2), "diminua dois graus o ar-condicionado": ("menos", 2), "mais dois graus no ar": ("mais", 2), "abaixe o ar em 3 graus": ("menos", 3), "aumenta o ar pra 25": ("temp", 25), "abaixa o ar pra 20 graus": ("temp", 20)}
VENTO = {"aumenta o vento do ar": "vento_mais", "aumente a velocidade do ar": "vento_mais", "deixa o ar mais forte": "vento_mais", "aumente a ventilação do ar-condicionado": "vento_mais", "abaixa o vento do ar": "vento_menos", "diminua a força do ar": "vento_menos", "deixa o ar mais fraco": "vento_menos", "reduza a ventilação do ar": "vento_menos"}
VOLUME = {"suba o volume": 10, "sobe o volume": 10, "aumente o volume": 10, "pode aumentar o volume": 10, "subir o volume": 10, "abaixe o volume": -10, "diminua o volume": -10, "reduza o volume": -10, "diminuir o som": -10, "aumente o Spotify": 10, "suba o Spotify": 10, "abaixe o Discord": -10}
OUTROS = {"qual a temperatura da placa": "sensor", "coloca o ar em 22": "ar", "toca ar livre": "tocar", "vento forte hoje": "clima", "como tá a temperatura hoje": "clima", "qual a temperatura em Curitiba": "clima", "desliga o ar em 20 minutos": "ar", "aumenta o som do jogo": "volume"}

class OAr(unittest.TestCase):
    def test_aumentar_e_diminuir(s):
        s.assertGreaterEqual(len(MAIS), 30); s.assertGreaterEqual(len(MENOS), 30)
        for l, c in ((MAIS, "mais"), (MENOS, "menos")):
            for f in l:
                with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("ar", {"cmd": c})])
    def test_com_grau(s):
        for f, (c, v) in COM_GRAU.items():
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("ar", {"cmd": c, "valor": v})])
    def test_vento(s):
        for f, c in VENTO.items():
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("ar", {"cmd": c})])
    def test_volume_no_imperativo(s):  # "suba o volume" ABAIXAVA
        for f, d in VOLUME.items():
            with s.subTest(f): r = comandos.interpretar(f); s.assertEqual((r[0][0], r[0][1]["delta"]), ("volume", d))
    def test_o_que_nao_e(s):
        for f, a in OUTROS.items():
            with s.subTest(f): r = comandos.interpretar(f); s.assertEqual(r[0][0], a); s.assertNotIn(r[0][1].get("cmd"), ("mais", "menos"))
        for f in ("não aumenta o ar", "ele aumentou o ar ontem", "o ar tá caro", "aumenta o brilho", "subiu o dólar"):
            with s.subTest(f): r = comandos.interpretar(f); s.assertFalse(r and r[0][0] == "ar", r)
    def test_continua_no_ar(s):
        with mock.patch.dict(J.ULTIMO_AJUSTE, {"acao": "ar", "args": {"cmd": "ligar"}, "quando": time.time()}):
            for f, c in {"aumenta": "mais", "mais frio": "menos", "gela mais": "menos", "esquenta um pouco": "mais", "tá muito frio": "mais", "ainda tá muito calor": "menos", "tá quente ainda": "menos", "mais quente": "mais", "sobe mais": "mais"}.items():
                with s.subTest(f): s.assertEqual(J._continua(f, comandos.interpretar(f)), [("ar", {"cmd": c})])
        with mock.patch.dict(J.ULTIMO_AJUSTE, {"acao": None, "args": {}, "quando": 0}): s.assertNotEqual((J._continua("tá muito frio", comandos.interpretar("tá muito frio")) or [("", "")])[0][0], "ar")

class NaLG(unittest.TestCase):
    def roda(s, cmd, valor=None, alvo=23, vento="MID"):
        e = {"operation": {"airConOperationMode": "POWER_ON"}, "airConJobMode": {"currentJobMode": "COOL"}, "temperature": {"targetTemperature": alvo, "coolTargetTemperature": alvo, "minTargetTemperature": 16, "maxTargetTemperature": 30, "unit": "C"}, "airFlow": {"windStrength": vento}}; m = []
        with mock.patch.object(lg, "estado", lambda d: e), mock.patch.object(lg, "_temp_atual", lambda x: e["temperature"]), mock.patch.object(lg, "_manda", lambda d, c: m.append(c)), mock.patch.object(lg, "_aceita", lambda *a: ["LOW", "MID", "HIGH"]), mock.patch.object(lg, "_chave_temperatura", lambda *a: "targetTemperature"), mock.patch.object(lg, "_liga_se_desligado", lambda d: False), mock.patch.object(lg, "aparelho", lambda *a: {"deviceId": "x"}, create=True), mock.patch.object(lg, "_aparelho", lambda *a: {"deviceId": "x"}, create=True): return lg.controle(cmd, valor), m
    def test_graus(s):
        for c, v, e in (("mais", None, 24), ("mais", 2, 25), ("menos", 3, 20), ("menos", None, 22)):
            with s.subTest((c, v)): r, m = s.roda(c, v); s.assertEqual(r, f"Ar em {e} graus."); s.assertEqual(m[-1]["temperature"]["targetTemperature"], e)
    def test_vento(s):
        s.assertEqual(s.roda("vento_mais")[1], [{"airFlow": {"windStrength": "HIGH"}}]); s.assertEqual(s.roda("vento_menos")[0], "Ventilação baixa."); r, m = s.roda("vento_mais", vento="HIGH"); s.assertIn("já está no máximo", r); s.assertEqual(m, [])

class FalaDeNovo(unittest.TestCase):
    def conversa(s, frase, respostas, **k):
        """Roda um pedido com o falar de verdade (voz muda) e as respostas da pessoa numa fila."""
        ditas, feitas, fila = [], [], list(respostas); voz = mock.Mock(); voz.audio.return_value = None; real = J.falar; ouviu = []
        def falar(t): ditas.append(t); real(t)
        def ouve(): ouviu.append(1); return fila.pop(0) if fila else ""
        with mock.patch.object(J, "TEXTO", False), mock.patch.object(J, "ilha", mock.Mock(), create=True), mock.patch.object(J, "voz", voz, create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(J, "esvaziar", lambda: None, create=True), mock.patch.object(J, "falar", falar), \
             mock.patch.object(J, "_ouve_resposta", ouve), mock.patch.object(J, "executar", lambda a, g, quieto=False: feitas.append((a, g))), mock.patch.object(J.telemetria, "nao_entendi", lambda *a: None), mock.patch.object(J.cerebro, "pensar", lambda *a: ditas.append("IA")), mock.patch.dict(J.CFG, {"modo_conversa": False}): J.atender(frase)
        return ditas, feitas, len(ouviu)
    def test_ouve_a_resposta(s):
        d, f, n = s.conversa("meu Deus.", ["aumente o ar-condicionado"]); s.assertEqual(d, ["Não entendi. Fala de novo?"]); s.assertEqual(f, [("ar", {"cmd": "mais"})]); s.assertEqual(n, 1)
    def test_insiste_no_maximo_duas_vezes(s):
        d, f, n = s.conversa("meu Deus.", ["seis vezes.", "ah tá.", "abre o Discord"]); s.assertEqual(d, ["Não entendi. Fala de novo?", "Não entendi. Fala de novo?", "Não peguei. Me chama de novo quando quiser."]); s.assertEqual((f, n), ([], 2))
    def test_ficou_quieto(s): d, f, n = s.conversa("meu Deus.", [""]); s.assertEqual((len(d), f, n), (1, [], 1))
    def test_desistiu(s): d, f, n = s.conversa("meu Deus.", ["valeu, tchau"]); s.assertEqual((d[-1], f, n), ("Beleza.", [], 1))
    def test_nada_e_nao_respondeu(s):
        for r in ("Nada.", "pra nada", "você nada", "nada não", "deixa quieto", "esquece"): d, f, n = s.conversa("meu Deus.", [r]); s.assertEqual((d, f, n), (["Não entendi. Fala de novo?"], [("parar", {})], 1), r)
    def test_comando_normal_nao_abre_o_microfone(s): d, f, n = s.conversa("aumenta o volume", ["x"]); s.assertEqual((f[0][0], n), ("volume", 0))
    def test_abrir_o_que(s):
        def ex(a, g, quieto=False): J.falar("Abrir o quê? Fala o nome.") if g.get("nome") in ("o programa", "programa", "") else feito.append((a, g))
        feito = []
        with mock.patch.object(J, "TEXTO", False), mock.patch.object(J, "ilha", mock.Mock(), create=True), mock.patch.object(J, "voz", mock.Mock(audio=mock.Mock(return_value=None)), create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(J, "esvaziar", lambda: None, create=True), mock.patch.object(J, "_ouve_resposta", lambda: "o Discord"), mock.patch.object(J, "executar", ex): J.atender("abre o programa")
        s.assertEqual(feito, [("abrir", {"nome": "discord"})])
    def test_organizar_qual_pasta(s):
        feito = []
        def ex(a, g, quieto=False): J.falar("Organizar qual pasta?") if g.get("pasta") == "" else feito.append((a, g))
        with mock.patch.object(J, "TEXTO", False), mock.patch.object(J, "ilha", mock.Mock(), create=True), mock.patch.object(J, "voz", mock.Mock(audio=mock.Mock(return_value=None)), create=True), mock.patch.object(J, "nucleo", None, create=True), mock.patch.object(J, "esvaziar", lambda: None, create=True), \
             mock.patch.object(J, "_ouve_resposta", lambda: "a downloads"), mock.patch.object(J, "executar", ex): J.atender("organiza uma pasta")
        s.assertEqual(feito, [("organizar", {"pasta": "downloads"})])
    def test_acao_inventada_nao_conta_como_feita(s):
        """23/12/2026: a IA criou uma ação que não existe, prometeu "vou ver o que tem na pasta e te conto" e nada aconteceu."""
        ditas = []; feitas = []
        def local(conversa, nivel, cfg, ao_acao, ao_fala): ao_acao("listar_pasta", {"nome": "downloads"}); ao_fala("Cara, eu vou ver o que tem na sua pasta e te conto."); return {"fala": "", "acoes": [], "continuar": False, "nivel": 1, "ao_vivo": True}
        def ex(a, g, quieto=False): feitas.append(a); return f"ação desconhecida: {a}"
        with mock.patch.object(J.cerebro, "local", local), mock.patch.object(J.cerebro, "_papo_em_texto", lambda: ""): J.cerebro._pensar("organiza a minha coleção", 1, {"cerebro": "local"}, ex, ditas.append, lambda: True)
        s.assertEqual((ditas, feitas), (["Isso eu ainda não sei fazer."], ["listar_pasta"]))
        for f in ("Cara, eu vou ver o que tem na sua pasta de downloads e te conto.", "Vou organizar isso pra você.", "Deixa eu ver aqui.", "Já organizei tudo."): s.assertTrue(J.cerebro.MENTIRA.search(f), f)
        for f in ("O verão começa em dezembro.", "Dá pra ver melhor de noite.", "Eu iria de pizza, curto mais.", "Organizar por tipo costuma ajudar."): s.assertFalse(J.cerebro.MENTIRA.search(f), f)
    def test_microfone(s):
        """_ouve_resposta: segura o laço principal, muta a call, ouve e solta tudo."""
        passos = []
        def escutar(espera=None, grava=None): passos.append(("ouvindo", J.CONFIRMANDO.is_set())); return "aumente o ar"
        ilha = mock.Mock()
        with mock.patch.object(J, "ilha", ilha, create=True), mock.patch.object(J, "esvaziar", lambda: None, create=True), mock.patch.object(J, "bip", lambda *a: passos.append("bip")), mock.patch.object(J, "muta_call", lambda l: passos.append(l)), mock.patch.object(J, "escutar", escutar): s.assertEqual(J._ouve_resposta(), "aumente o ar")
        s.assertEqual([c[0] for c in ilha.method_calls], ["ouvindo", "entendi"])  # 23/12/2026: a ilha ficava em "ouvindo" enquanto a IA pensava na resposta
        s.assertEqual(passos, [True, "bip", ("ouvindo", True), False]); s.assertFalse(J.CONFIRMANDO.is_set())

if __name__ == "__main__": unittest.main()
