"""Relógio: timer, alarme, lembrete, soneca e cronômetro. Regra (frase -> comando) e o funcionamento com um relógio falso.
Não toca som nem fala: o aviso vai pra uma lista."""
import datetime, pathlib, sys, tempfile, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import relogio
from comandos import interpretar

def R(cmd, **k): return ("relogio", {"cmd": cmd, **k})

# frase -> (cmd, campos que precisam bater). None = não é do relógio (outra regra ou a IA).
CASOS = {
    # timer
    "timer de 5 minutos": R("timer", segundos=300), "coloca um timer de 10 minutos": R("timer", segundos=600), "põe um timer pra 30 segundos": R("timer", segundos=30),
    "coloque um time de 5 minutos": R("timer", segundos=300), "timer de uma hora e meia": R("timer", segundos=5400), "timer de 1h30": R("timer", segundos=5400),
    "timer de 2 minutos e 30 segundos": R("timer", segundos=150), "timer de um minuto e meio": R("timer", segundos=90), "temporizador de 45 segundos": R("timer", segundos=45),
    "faz uma contagem regressiva de 10 segundos": R("timer", segundos=10), "marca 5 minutos": R("timer", segundos=300), "conta 3 minutos": R("timer", segundos=180),
    "cronometra 5 minutos": R("timer", segundos=300), "5 minutos de timer": R("timer", segundos=300), "coloca um timer de meia hora": R("timer", segundos=1800),
    "timer de vinte e cinco minutos": R("timer", segundos=1500), "timer de 1 hora e 20 minutos": R("timer", segundos=4800), "timer de 2 minutos e 15": R("timer", segundos=135),
    "timer de 5min": R("timer", segundos=300), "timer de 30s": R("timer", segundos=30), "inicia um timer de 15 minutos": R("timer", segundos=900),
    "ei jarvis coloca um timer de 5 minutos por favor": R("timer", segundos=300), "bota um timer de 3 minutos aí": R("timer", segundos=180),
    "timer de 3 minutos pro miojo": R("timer", segundos=180, nome="miojo", art="o"), "timer do miojo de 3 minutos": R("timer", segundos=180, nome="miojo", art="o"),
    "timer de 20 minutos pra pizza": R("timer", segundos=1200, nome="pizza"), "timer de 40 minutos da lasanha": R("timer", segundos=2400, nome="lasanha", art="a"),
    "me avisa em 10 minutos": R("timer", segundos=600), "me chama daqui a 20 minutos": R("timer", segundos=1200),
    "me acorda daqui a 20 minutos": R("timer", segundos=1200, acordar=True), "me acorda em meia hora": R("timer", segundos=1800, acordar=True),
    # lembrete com prazo
    "me lembra de tirar a pizza em 15 minutos": R("lembrete", segundos=900, texto="tirar a pizza"), "lembrete pra daqui 20 min de tirar a pizza": R("lembrete", segundos=1200, texto="tirar a pizza"),
    "me lembra daqui a uma hora de ligar pro joão": R("lembrete", segundos=3600, texto="ligar pro joão"), "me lembra que eu tenho reunião daqui a 30 minutos": R("lembrete", segundos=1800, texto="eu tenho reunião", con="que"),
    "daqui 10 minutos me lembra de olhar o forno": R("lembrete", segundos=600, texto="olhar o forno"), "me avisa em 5 minutos pra desligar o fogo": R("lembrete", segundos=300, texto="desligar o fogo"),
    "lembra de beber água em 1 hora": R("lembrete", segundos=3600, texto="beber água"),
    # alarme
    "me acorda às 7": R("alarme", h=7, m=0, acordar=True, livre=False), "me acorda amanhã às 6 e meia": R("alarme", h=6, m=30, dia=1),
    "alarme pras 7 da manhã": R("alarme", h=7, m=0, livre=False), "coloca um alarme para as 18h30": R("alarme", h=18, m=30, texto=""), "despertador às 6:15": R("alarme", h=6, m=15),
    "alarme 6 e meia": R("alarme", h=6, m=30), "alarme pro meio-dia": R("alarme", h=12, m=0, texto=""), "alarme pra meia-noite": R("alarme", h=0, m=0, texto=""),
    "me acorda quinze pras sete": R("alarme", h=6, m=45), "alarme às 7 da noite": R("alarme", h=19, livre=False), "me acorda às 5 da madrugada": R("alarme", h=5),
    "alarme às sete e quinze": R("alarme", h=7, m=15), "alarme às 6 30": R("alarme", h=6, m=30), "alarme às 22 horas": R("alarme", h=22, livre=False),
    "coloca um alarme todo dia às 7": R("alarme", h=7, dias=[0, 1, 2, 3, 4, 5, 6]), "alarme de segunda a sexta às 6": R("alarme", h=6, dias=[0, 1, 2, 3, 4]),
    "alarme nos dias úteis às 6 e meia": R("alarme", h=6, m=30, dias=[0, 1, 2, 3, 4]), "alarme toda segunda e quarta às 8": R("alarme", h=8, dias=[0, 2]),
    "alarme nos fins de semana às 10": R("alarme", h=10, dias=[5, 6]), "alarme na sexta às 9": R("alarme", h=9, dia="s4"), "alarme depois de amanhã às 8": R("alarme", h=8, dia=2),
    "alarme pras 7 pra ir na academia": R("alarme", h=7, texto="ir na academia"), "me acorda amanhã à noite às 9": R("alarme", h=21, dia=1),
    # lembrete com hora
    "me lembra às 3 de ligar pro joão": R("lembrete", h=3, texto="ligar pro joão", livre=True), "às 15 horas me lembra de buscar o carro": R("lembrete", h=15, texto="buscar o carro"),
    "me lembra amanhã às 9 da noite de tomar o remédio": R("lembrete", h=21, dia=1, texto="tomar o remédio"), "me avisa às 5 da tarde pra sair": R("lembrete", h=17, texto="sair"),
    "me lembra todo dia às 8 de tomar remédio": R("lembrete", h=8, texto="tomar remédio", dias=[0, 1, 2, 3, 4, 5, 6]), "me lembra de ligar o ar às 7": R("lembrete", h=7, texto="ligar o ar"),
    "lembrete às 14h de pagar a conta": R("lembrete", h=14, texto="pagar a conta"), "me lembra ao meio-dia de almoçar": R("lembrete", h=12, texto="almoçar"),
    # quanto falta / lista
    "quanto falta pro timer": R("falta", tipo="timer"), "quanto tempo falta": R("falta", tipo=None, nome=""), "quanto falta": R("falta"), "quanto tempo ainda tem no timer": R("falta", tipo="timer"),
    "quanto falta pro alarme": R("falta", tipo="alarme", nome=""), "que horas toca o alarme": R("falta", tipo="alarme"), "como tá o timer": R("falta", tipo="timer"),
    "quanto tempo falta pro timer acabar": R("falta", tipo="timer", nome=""), "quando toca o alarme": R("falta", tipo="alarme"),
    "quais timers eu tenho": R("lista", tipo="timer"), "tenho algum alarme": R("lista", tipo="alarme"), "lista os alarmes": R("lista", tipo="alarme"),
    "quais são meus lembretes": R("lista", tipo="lembrete"), "tem algum timer rodando": R("lista", tipo="timer"), "quais alarmes tem amanhã": R("lista", tipo="alarme"),
    # cancelar / parar / pausar / mais
    "cancela o timer": R("cancelar", tipo="timer"), "para o timer": R("parar", tipo="timer"), "cancela todos os timers": R("cancelar", tipo="timer", todos=True),
    "cancela o alarme": R("cancelar", tipo="alarme"), "cancela o alarme das 7": R("cancelar", tipo="alarme", h=7), "desliga o alarme": R("parar", tipo="alarme"),
    "tira o lembrete": R("cancelar", tipo="lembrete"), "cancela o timer do miojo": R("cancelar", tipo="timer", nome="miojo"), "apaga o despertador": R("cancelar", tipo="alarme"),
    "pausa o timer": R("pausar"), "continua o timer": R("continuar"), "retoma o timer": R("continuar"),
    "adiciona 5 minutos no timer": R("mais", segundos=300, solto=False), "mais 5 minutos": R("mais", segundos=300, solto=True), "me dá mais 5 minutos": R("mais", segundos=300, solto=True),
    "tira 1 minuto do timer": R("mais", segundos=-60), "aumenta o timer em 2 minutos": R("mais", segundos=120),
    "soneca": R("soneca", segundos=300), "mais cinco minutinhos": R("soneca", segundos=300), "adia o alarme": R("soneca"), "soneca de 10 minutos": R("soneca", segundos=600),
    # cronômetro
    "inicia o cronômetro": R("crono", acao="iniciar"), "começa o cronômetro": R("crono", acao="iniciar"), "cronometra aí": R("crono", acao="iniciar"),
    "começa a contar o tempo": R("crono", acao="iniciar"), "liga o cronômetro": R("crono", acao="iniciar"), "cronômetro": R("crono", acao="iniciar"),
    "quanto tempo passou": R("crono", acao="ver"), "quanto tempo deu": R("crono", acao="ver"), "quanto tá o cronômetro": R("crono", acao="ver"),
    "para o cronômetro": R("crono", acao="parar"), "pausa o cronômetro": R("crono", acao="pausar"), "continua o cronômetro": R("crono", acao="continuar"),
    "zera o cronômetro": R("crono", acao="zerar"), "reinicia o cronômetro": R("crono", acao="reiniciar"), "para de contar": R("crono", acao="parar"),
    "desliga o cronômetro": R("crono", acao="parar"), "marca uma volta no cronômetro": R("crono", acao="volta"), "volta a contar": R("crono", acao="continuar"),
    # não é do relógio
    "desliga o ar daqui a 2 horas": ("ar", {"cmd": "desligar_em"}), "cancela o timer do ar": ("ar", {"cmd": "cancelar_timer"}), "liga o ar às 7 da manhã": ("ar", {"cmd": "ligar_as"}),
    "quanto falta pro natal": None, "quanto falta pra acabar a música": None, "cancela": ("cancelar", {}), "que horas são": ("hora", {}),
    "desliga o pc em 10 minutos": ("desligar", {"segundos": 600}), "quanto tempo faz que eu não jogo": None, "marca uma reunião às 3": None,
    "toca a música 5 minutos": ("tocar", {}), "aumenta mais um pouco": ("volume", {"delta": 10}), "ok": ("responder", {}), "me lembra": None,
}

def confere(s, frase, esperado):
    r = interpretar(frase)
    if esperado is None: s.assertTrue(r is None or r[0][0] != "relogio", f"{frase!r} -> {r}"); return
    s.assertTrue(r and len(r) == 1, f"{frase!r} -> {r}")
    a, g = r[0]; s.assertEqual(a, esperado[0], f"{frase!r} -> {r}")
    for k, v in esperado[1].items(): s.assertEqual(g.get(k), v, f"{frase!r} campo {k} -> {r}")

class Regra(unittest.TestCase):
    def setUp(s): _limpa()
    def test_frases(s):
        for f, e in CASOS.items():
            with s.subTest(f=f): confere(s, f, e)
    def test_volta_com_cronometro_rodando(s):
        relogio.CRONO["inicio"] = relogio.agora(); confere(s, "marca uma volta", R("crono", acao="volta"))
    def test_ok_desliga_o_toque(s):
        relogio.ULTIMO_TOQUE.update(quando=relogio.agora(), aviso={"id": 1, "tipo": "alarme"})
        for f in ("ok", "valeu", "já acordei", "beleza jarvis", "ok já levantei"): confere(s, f, R("silenciar"))
        relogio.ULTIMO_TOQUE.update(quando=relogio.agora() - 600)
        confere(s, "ok", ("responder", {}))  # muito depois: volta a ser cumprimento
    def test_falta_por_nome(s):
        relogio.timer(180, "miojo", "o"); confere(s, "quanto falta pro miojo", R("falta", nome="miojo"))

# ---------- funcionamento com relógio falso ----------
class Falso:
    def __init__(s, dt): s.t = dt.timestamp()
    def __call__(s): return s.t
    def anda(s, seg): s.t += seg; return relogio.passo(s.t)

def _limpa():
    relogio.AVISOS.clear(); relogio.TOCANDO.clear(); relogio.CRONO.update(inicio=None, acumulado=0.0, voltas=[])
    relogio.ULTIMO_TOQUE.update(quando=0.0, aviso=None); relogio._ARQ[0] = None; relogio.agora = __import__("time").time

class Funciona(unittest.TestCase):
    def setUp(s):
        _limpa(); s.ditos = []; relogio._AVISAR[0] = s.ditos.append; relogio.SINCRONO[0] = True
        s.r = Falso(datetime.datetime(2026, 12, 16, 15, 0, 0)); relogio.agora = s.r  # quarta-feira, 15h
    def tearDown(s): _limpa(); relogio.SINCRONO[0] = False

    def test_timer_toca_repete_e_para(s):
        s.assertEqual(relogio.timer(300), "Timer de 5 minutos, valendo.")
        s.assertEqual(s.r.anda(120), []); s.assertEqual(relogio.falta(), "Faltam 3 minutos.")
        s.assertEqual(s.r.anda(180), ["Acabou o timer de 5 minutos."]); s.assertEqual(relogio.AVISOS, [])
        s.assertEqual(s.r.anda(20), ["Acabou o timer de 5 minutos."])  # repete
        s.assertTrue(relogio.silenciar()); s.assertEqual(s.r.anda(60), [])
    def test_timer_com_nome(s):
        s.assertEqual(relogio.timer(180, "miojo", "o"), "Timer do miojo: 3 minutos, valendo.")
        s.assertEqual(relogio.falta(nome="miojo"), "Faltam 3 minutos pro timer do miojo.")
        s.assertEqual(s.r.anda(180), ["Acabou o timer do miojo."])
    def test_dois_timers_lista_e_cancela_por_nome(s):
        relogio.timer(180, "miojo", "o"); relogio.timer(600)
        s.assertIn("Tem 2 timers", relogio.lista()); s.assertIn("timer do miojo: faltam 3 minutos", relogio.lista())
        s.assertEqual(relogio.cancelar("timer", "miojo"), "Timer do miojo cancelado."); s.assertEqual(len(relogio.AVISOS), 1)
        s.assertEqual(relogio.cancelar("timer"), "Timer cancelado."); s.assertEqual(relogio.cancelar("timer"), "Não tem nenhum timer pra cancelar.")
    def test_pausa_continua_e_mais(s):
        relogio.timer(300); s.r.anda(60)
        s.assertEqual(relogio.pausar(), "Timer pausado. Faltam 4 minutos."); s.assertEqual(s.r.anda(600), [])
        s.assertEqual(relogio.continuar(), "Timer continuando. Faltam 4 minutos.")
        s.assertEqual(relogio.mais(120), "Mais 2 minutos. Faltam 6 minutos.")
        s.assertEqual(relogio.mais(-60), "Menos 1 minuto. Faltam 5 minutos.")
        s.assertEqual(s.r.anda(300), ["Acabou o timer de 6 minutos."])
    def test_parar_enquanto_toca_so_silencia(s):
        relogio.timer(10); s.r.anda(10)
        s.assertEqual(relogio.parar("timer"), "Timer desligado."); s.assertEqual(s.r.anda(30), [])
    def test_soneca_depois_do_alarme(s):
        relogio.alarme(15, 30, acordar=True); s.assertEqual(s.r.anda(1800), ["Ei, hora de acordar. São 3 e meia da tarde."])
        s.assertEqual(relogio.mais(300, solto=True), "Soneca de 5 minutos.")
        s.assertEqual(s.r.anda(300), ["Ei, hora de acordar."])
    def test_alarme_escolhe_manha_ou_tarde(s):  # agora: quarta 15h
        s.assertEqual(relogio.alarme(7, acordar=True), "Pronto, alarme pras 7 da manhã de amanhã, daqui a 16 horas.")
        s.assertEqual(relogio.alarme(7, livre=True), "Pronto, alarme pras 7 da noite, daqui a 4 horas.")  # "alarme pras 7" às 15h: o próximo 7
        s.assertEqual(relogio.alarme(6, livre=True, dia=1), "Pronto, alarme pras 6 da manhã de amanhã, daqui a 15 horas.")
        s.assertEqual(relogio.alarme(12), "Pronto, alarme pro meio-dia de amanhã, daqui a 21 horas.")
        s.assertEqual(relogio.alarme(9, livre=True, dia="s4"), "Pronto, alarme pras 9 da manhã de sexta.")
        s.assertIn("pras 7 da manhã", relogio.alarme(7, livre=True, dias=[0, 1, 2, 3, 4]))
    def test_lembrete_escolhe_tarde(s):
        s.assertEqual(relogio.lembrete("ligar pro João", h=3, livre=True, dia=1), "Beleza, às 3 da tarde de amanhã te lembro de ligar pro João.")
        s.assertEqual(relogio.lembrete("almoçar", h=12), "Beleza, ao meio-dia de amanhã te lembro de almoçar.")
        s.assertEqual(relogio.lembrete("tenho reunião", segundos=1800, con="que"), "Beleza, daqui a 30 minutos te lembro que tenho reunião.")
        s.assertEqual(s.r.anda(1800), ["Ei, lembrete: tenho reunião."])
    def test_alarme_de_todo_dia_continua(s):
        relogio.alarme(16, dias=list(range(7))); s.assertEqual(s.r.anda(3600), ["Deu a hora do alarme das 4 da tarde."])
        s.assertEqual(len(relogio.AVISOS), 1); s.assertEqual(datetime.datetime.fromtimestamp(relogio.AVISOS[0]["fim"]).day, 17)
        s.assertEqual(relogio.parar("alarme"), "Alarme desligado."); s.assertEqual(len(relogio.AVISOS), 1)  # silenciar não apaga o de amanhã
    def test_dias_uteis_pula_fim_de_semana(s):
        relogio.alarme(7, dias=list(range(5))); s.r.anda(2 * 86400)  # sexta 15h
        prox = datetime.datetime.fromtimestamp(relogio.AVISOS[0]["fim"]); s.assertEqual((prox.weekday(), prox.hour), (0, 7))
    def test_cancela_solto_nao_tira_alarme(s):
        relogio.timer(300); relogio.lembrete("x", segundos=60); relogio.alarme(7, acordar=True)
        s.assertEqual(relogio.cancelar_curtos(), 2); s.assertEqual([a["tipo"] for a in relogio.AVISOS], ["alarme"])
    def test_cancela_alarme_pela_hora(s):
        relogio.alarme(7, acordar=True); relogio.alarme(9, acordar=True)
        s.assertEqual(relogio.cancelar("alarme", h=9), "Alarme das 9 da manhã cancelado."); s.assertEqual(relogio.AVISOS[0]["h"], 7)
    def test_salva_e_volta_depois_de_fechar(s):
        with tempfile.TemporaryDirectory() as d:
            arq = pathlib.Path(d) / "relogio.json"; relogio._ARQ[0] = arq
            relogio.timer(300, "bolo", "o"); relogio.alarme(7, acordar=True); relogio.crono("iniciar")
            relogio.AVISOS.clear(); relogio.CRONO.update(inicio=None, acumulado=0.0)
            s.r.t += 60; relogio._carrega()
            s.assertEqual(len(relogio.AVISOS), 2); s.assertEqual(relogio.falta(nome="bolo"), "Faltam 4 minutos pro timer do bolo.")
            s.assertEqual(relogio.crono("ver"), "1 minuto.")
            relogio.AVISOS.clear(); s.r.t += 3600; relogio._carrega()  # passou do timer com o Jarvis fechado: não toca atrasado demais
            s.assertEqual([a["tipo"] for a in relogio.AVISOS], ["alarme"])
    def test_cronometro(s):
        s.assertEqual(relogio.crono("ver"), "O cronômetro não está ligado. Fala: inicia o cronômetro.")
        s.assertEqual(relogio.crono("iniciar"), "Pronto, o cronômetro está valendo."); s.r.t += 5.25
        s.assertEqual(relogio.crono("ver"), "5,2 segundos.")
        s.r.t += 40; s.assertEqual(relogio.crono("volta"), "Volta 1, 45 segundos. Total 45 segundos.")
        s.r.t += 30; s.assertEqual(relogio.crono("volta"), "Volta 2, 30 segundos. Total 1 minuto e 15 segundos.")
        s.assertEqual(relogio.crono("pausar"), "Pausei em 1 minuto e 15 segundos."); s.r.t += 100
        s.assertEqual(relogio.crono("ver"), "Parado em 1 minuto e 15 segundos.")
        s.assertEqual(relogio.crono("iniciar"), "Pronto, o cronômetro continuou de 1 minuto e 15 segundos."); s.r.t += 3600
        s.assertEqual(relogio.crono("parar"), "Parei em uma hora, 1 minuto e 15 segundos.")
        s.assertEqual(relogio.crono("zerar"), "Pronto, o cronômetro voltou pro zero. Deu uma hora, 1 minuto e 15 segundos.")
        s.assertEqual(relogio.crono("reiniciar"), "Pronto, o cronômetro voltou do zero e está valendo.")
    def test_frases_faladas(s):
        s.assertEqual(relogio.fala_tempo(5400), "uma hora e 30 minutos"); s.assertEqual(relogio.fala_tempo(7261), "duas horas, 1 minuto e 1 segundo")
        s.assertEqual(relogio.fala_hora(13, 5), "uma e 5 da tarde"); s.assertEqual(relogio.fala_hora(0, 30), "meia-noite e meia")
        s.assertEqual(relogio.as_hora(1, 0), "à uma da madrugada"); s.assertEqual(relogio.pras_hora(14, 0), "pras duas da tarde")

class RecadoLimpo(unittest.TestCase):
    """20/12/2026: "Me lembra de. Faz um lembrete aí pra mim. Eu quero pegar as meias daqui a uma hora." virou "te lembro de faz um lembrete aí pra mim eu quero pegar as meias"."""
    MEIAS = """Me lembra de. Faz um lembrete aí pra mim. Eu quero pegar as meias daqui a uma hora. | Faz um lembrete aí pra mim, eu quero pegar as meias daqui a uma hora. | Me lembra daqui a uma hora que eu quero... me lembra de pegar as meias. | Cria um lembrete pra mim de pegar as meias daqui a uma hora
        Me lembra de pegar as meias daqui a uma hora | Me faz um lembrete pra daqui a uma hora pra pegar as meias | Daqui a uma hora me lembra que eu tenho que pegar as meias, me lembra de pegar as meias | Bota um lembrete aí, eu preciso pegar as meias daqui a uma hora | Daqui a uma hora me lembra de pegar as meias
        Coloca um lembrete aí pra mim daqui a uma hora pra eu pegar as meias | Me avisa daqui a uma hora pra pegar as meias | Quero um lembrete de pegar as meias daqui a uma hora | Jarvis, me lembra. Me lembra de pegar as meias daqui a uma hora | Faz um lembrete. Pegar as meias daqui a uma hora
        Me lembra de pegar as meias daqui a uma hora, por favor | Marca um lembrete pra daqui a uma hora, quero pegar as meias | Mano, faz um lembrete pra mim aí, pegar as meias daqui a uma hora | Cria um lembrete, me lembra de pegar as meias daqui a uma hora | Me lembra de, é, faz um lembrete pra eu pegar as meias daqui a uma hora
        Eu quero que você me lembre de pegar as meias daqui a uma hora | Você pode me lembrar de pegar as meias daqui a uma hora? | Me dá um lembrete de pegar as meias daqui a uma hora | Programa um lembrete de pegar as meias daqui a uma hora | Agenda um lembrete pra pegar as meias daqui a uma hora"""
    def test_sobra_so_o_recado(s):
        fs = [f.strip() for f in s.MEIAS.replace("\n", "|").split("|") if f.strip()]; s.assertGreaterEqual(len(fs), 24)
        for f in fs:
            with s.subTest(f): r = interpretar(f); s.assertEqual((r[0][1]["cmd"], r[0][1]["segundos"], r[0][1]["texto"]), ("lembrete", 3600, "pegar as meias"))
    def test_nao_estraga_recado_normal(s):
        for f, e in (("me lembra de avisar o Pedro daqui a uma hora", "avisar o pedro"), ("me lembra de chamar a Ana em 10 minutos", "chamar a ana"), ("me lembra que eu tenho reunião daqui a 30 minutos", "eu tenho reunião"), ("me lembra de criar um lembrete pro João em 5 minutos", "criar um lembrete pro joão"),
                     ("me lembra de ver se quero pizza em 20 minutos", "ver se quero pizza"), ("me lembra de colocar o aviso na porta em 1 hora", "colocar o aviso na porta"), ("me lembra da reunião em 10 minutos", "reunião")):
            with s.subTest(f): s.assertEqual(interpretar(f)[0][1]["texto"], e)
    def test_lembrete_ja_marcado_se_arruma(s): s.assertEqual(relogio._recado("faz um lembrete aí pra mim eu quero pegar as meias"), ("pegar as meias", "de"))


if __name__ == "__main__": unittest.main()
