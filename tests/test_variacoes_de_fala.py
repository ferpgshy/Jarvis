"""Regra do projeto: cada comando entende dezenas de jeitos de falar. Aqui cada lista é um comando e todas as frases têm que cair nele."""
import os, pathlib, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import comandos, discord_local, mensagem

E = lambda n="", sv="": ("discord", {"cmd": "entrar", "nome": n, "servidor": sv})
D = lambda c, **k: ("discord", {"cmd": c, **k})
CASOS = {
    "curtidas do zero": (("tocar", {"busca": "", "tipo": "curtidas", "do_zero": True}), """
        inicie minhas músicas curtidas do início | toque minhas músicas curtidas do início | toca minhas curtidas do zero | toca do zero minhas curtidas | inicia do zero as músicas curtidas
        começa minhas músicas curtidas do começo | começa do começo minhas músicas curtidas | coloca minhas músicas curtidas do começo | bota minhas curtidas do zero | põe as curtidas do início
        reinicia minhas curtidas | reinicie as minhas músicas curtidas | recomeça as músicas curtidas | recomece minhas curtidas | recomeçar as curtidas do zero | toca as curtidas de novo do começo
        toca minhas músicas curtidas desde o início | toca minhas curtidas desde o começo | toca minhas curtidas a partir do começo | toca as curtidas tudo de novo | toca minhas curtidas da primeira
        toca minhas curtidas a partir da primeira música | coloca minhas curtidas começando da primeira | toca minhas curtidas começando do zero | toca minhas músicas curtidas pela primeira
        mano, toca minhas curtidas do zero | toca minhas curtidas do zero aí | toca minhas curtidas do zero por favor | toca pra mim minhas curtidas do zero | Jarvis, inicia minhas curtidas do zero
        você pode tocar minhas curtidas do começo | quero ouvir minhas curtidas do zero | quero minhas músicas curtidas do início | volta minhas curtidas pro começo | volta pro começo das minhas curtidas
        volta pro início das músicas curtidas | vai pro começo das minhas curtidas | reproduz minhas curtidas do início | roda minhas curtidas do zero | solta minhas curtidas do começo
        tocar músicas curtidas do zero | iniciar músicas curtidas do zero | começar minhas curtidas do zero | dá play nas minhas curtidas do zero | dá play nas curtidas do começo
        toca minhas favoritas do zero | toca minhas músicas favoritas do começo | toca minha playlist de curtidas do zero | minhas curtidas do zero | músicas curtidas do início
        reseta minhas curtidas | reseta as músicas curtidas e toca | toca as curtidas na ordem do começo | toca minhas curtidas em ordem desde o início | toca minhas curtidas do inicio ao fim"""),
    "curtidas normal": (("tocar", {"busca": "", "tipo": "curtidas"}), """
        toca minhas curtidas | toque minhas músicas curtidas | coloca minhas músicas curtidas | bota minhas curtidas | inicia minhas músicas curtidas | começa minhas curtidas | tocar minhas músicas curtidas
        põe minhas curtidas aí | toca as músicas que eu curti | quero ouvir minhas curtidas | coloque umas músicas curtidas para tocar | toca minha playlist de curtidas | dá play nas minhas curtidas | solta minhas curtidas"""),
    "entrar na call casa": (E("casa"), """
        entra na call casa | entre na call casa | entrar na call casa | entra na minha call casa | me coloca na call casa | me bota na call casa | me põe na call casa | coloca eu na call casa
        me conecta na call casa | conecta na call casa | conecte na call casa | entra na chamada casa | entra na call da casa | entra na call chamada casa | entra no canal de voz casa | entra na sala de voz casa
        vai pra call casa | vai na call casa | muda pra call casa | troca pra call casa | troque para a call casa | me muda pra call casa | me leva pra call casa | me move pra call casa | me joga na call casa
        mano, entra na call casa | entra na call casa aí | entra na call casa por favor | entra na call casa pra mim | você pode entrar na call casa | quero entrar na call casa | entra lá na call casa
        bora pra call casa | volta pra call casa | entra na call casa do discord | entra na call casa no discord | no discord entra na call casa | entra aí na call casa | cola na call casa"""),
    "entrar na call casa do servidor": (E("casa", "the shy"), """
        entra na call casa do The shy | entra na call casa no The shy | entra na call casa do servidor The shy | entra na call casa no servidor The shy | entra na casa do The shy no discord
        me coloca na call casa do The shy | vai pra call casa lá do The shy | conecta na call casa do The shy"""),
    "sair da call": (D("sair"), """
        sai da call | saia da call | sair da call | sai da chamada | me tira da call | me tire da call | tira eu da call | desconecta da call | me desconecta da call | desliga a call | desligar a call
        desliga a chamada | encerra a call | encerra a chamada | cai da call | larga a call | sai da call aí | mano sai da call | sai da call por favor | quero sair da call | sai dessa call | sai do canal de voz
        pode sair da call | sai da call pra mim | sai da call do discord | me desliga da call | sai da minha call"""),
    "quem está na call": (D("quem"), """
        quem tá na call | quem está na call | quem que tá na call | quem tá aí na call | quem tá na call agora | quem tá na call comigo | quem tem na call | quem são as pessoas na call | quantas pessoas tem na call
        quantos tão na call | quem entrou na call | tem alguém na call | quem tá na chamada | quem mais tá na call | me fala quem tá na call | me diz quem tá na call | quem tá comigo na call | quem é que tá na call"""),
    "me muta": (D("mudo", valor=True), """
        me muta | me mute | me mutar | me silencia | me deixa mudo | me deixa mutado | me coloca no mudo | me põe no mudo | fica mudo | muta meu microfone | muta meu mic | muta o microfone | fecha meu microfone
        fecha o microfone | desliga meu microfone | desliga o microfone | desativa meu microfone | corta meu microfone | me muta na call | me muta no discord | muta meu microfone no discord | me muta aí | mano me muta"""),
    "me desmuta": (D("mudo", valor=False), """
        me desmuta | me desmute | me tira do mudo | me tira do mute | sai do mudo | desmuta meu microfone | desmuta o microfone | abre meu microfone | abre o microfone | liga meu microfone | liga o microfone
        ativa meu microfone | reativa meu microfone | me desmuta na call | me desmuta no discord | me desmuta aí"""),
    "surdo": (D("surdo", valor=True), """
        fica surdo | me deixa surdo | me ensurdece | muta a call | muta o som da call | silencia a call | muta todo mundo na call | não quero ouvir a call | desliga o som da call | muta a chamada"""),
    "ouvir de novo": (D("surdo", valor=False), """
        sai do surdo | me tira do surdo | desmuta a call | volta o som da call | liga o som da call | desmuta todo mundo na call | desmuta a chamada | quero ouvir a call"""),
}
NAO_E_DISCORD = """muta | muta o som | desmuta | silencia | aumenta o volume do discord | abaixa o discord pra 30 | abre o discord | fecha o discord | cria uma call | cria uma reunião | entra no youtube | entra no google
    sai do jogo | desliga o pc | desliga o monitor | liga o ar | muta o spotify | vai pra próxima | volta a música | troca de música | coloca numb | quem canta essa | quem foi tesla | abre o chrome | me lembra da call às 5
    toca call me maybe | pesquisa call of duty | abre o call of duty | volta pro começo da música | abre a sala de jogos"""
NAO_E_DO_ZERO = """reinicia a música | toca do começo | volta pro começo da música | reinicia o pc | começa a gravar | inicia o discord | toca do zero ao topo | toca a música começo do fim | inicia um timer de 5 minutos | recomeça o cronômetro"""
frases = lambda t: [f.strip() for l in t.splitlines() for f in l.split("|") if f.strip()]


class Variacoes(unittest.TestCase):
    def setUp(s): p = mock.patch.object(discord_local, "ARQ", pathlib.Path("nao-existe.json")); p.start(); s.addCleanup(p.stop)
    def test_todas(s):
        erros = [(nome, f, comandos.interpretar(f)) for nome, (certo, t) in CASOS.items() for f in frases(t) if comandos.interpretar(f) != [certo]]
        s.assertEqual(erros, [], "\n" + "\n".join(f"{n}: {f!r} -> {r}" for n, f, r in erros))
    def test_nao_rouba(s):
        for f in frases(NAO_E_DISCORD): r = comandos.interpretar(f); s.assertNotEqual(r and r[0][0], "discord", f)
        for f in frases(NAO_E_DO_ZERO): r = comandos.interpretar(f); s.assertFalse(r and r[0][1].get("do_zero"), f)

class MensagemSemDizerOApp(unittest.TestCase):
    """"Manda mensagem pro Léo dizendo que..." sem falar o app caía na IA, que dizia "Mandei pra ele" sem mandar nada."""
    SIM = """manda mensagem pro Léo dizendo que eu vou sair agora e tô de noite pra jogar|manda mensagem pro Bia.|manda uma mensagem pra Maria falando que eu já vou|envia uma mensagem para o Pedro dizendo que tô chegando|mandar mensagem pro Pedro que eu já vou|manda msg pro Pedro que já vou|manda um recado pro Pedro dizendo que vou atrasar
manda pro Pedro que eu já vou|avisa o Pedro que eu vou atrasar|avisa pro Pedro que eu vou atrasar|avisa a Maria que eu cheguei|avise o Pedro que eu vou atrasar|fala pro Pedro que eu vou atrasar|diz pro Pedro que eu já vou|diga pro Pedro que eu já vou|pergunta pro Pedro se ele vem hoje|pergunte pra Maria se ela vem hoje
manda um oi pro Pedro|manda um bom dia pra Maria|manda um beijo pra Maria|responde o Pedro dizendo beleza|responde pro Pedro que sim|escreve uma mensagem pro Pedro dizendo que tô indo|escreve pro Pedro que eu tô indo|quero mandar uma mensagem pro Pedro|quero mandar uma mensagem pro Pedro dizendo que tô indo
manda uma mensagem|mandar mensagem|envia mensagem pro Pedro|mano manda mensagem pro Pedro dizendo que já vou|você pode mandar mensagem pro Pedro dizendo que já vou|Jarvis, manda mensagem pro Pedro dizendo que já vou|manda mensagem pro meu pai dizendo que cheguei|manda mensagem pro João Pedro dizendo que cheguei|por favor manda mensagem pro Pedro dizendo que cheguei|manda uma mensagem dizendo que já vou pro Pedro|deixa um recado pro Pedro dizendo que liguei|conta pro Pedro que eu passei|manda mensagem pra minha mãe que eu cheguei|manda mensagem pro Pedro perguntando se ele vem"""
    NAO = """me avisa em 10 minutos|me avisa quando der 5 horas|fala pra mim que horas são|me diz que horas são|manda o Claude organizar os downloads|manda o Codex criar um script que renomeia as fotos|pede pro Claude organizar os downloads|manda isso pra lixeira|manda essa janela pro outro monitor|pergunta pro Google se vai chover|manda um print|tira um print
para a música que tá tocando|para tudo que tá tocando|escreve um texto|escreve bom dia pessoal|anota que eu tenho que ligar pro João|me lembra de mandar mensagem pro João às 5|me lembra de ligar pro João|toca a música manda um oi|avisa quando terminar|o que é um recado|quem inventou a mensagem de texto|deixa o Spotify em 30|deixa o ar em 22|passa essa música|passa pra próxima|responde uma coisa|responde rápido quanto é 2 mais 2|conta uma piada pra mim|conta uma história pra gente|fala pra mim que dia é hoje|diz pra mim se vai chover|manda ver|manda bala|manda a ver|manda a IA descobrir por que o PC tá lento|abre o Discord|entra na call casa|fala que nem o Mickey|avisa que eu cheguei"""
    def test_vira_mensagem_e_o_jarvis_pergunta_o_app(s):
        for f in s.SIM.replace("\n", "|").split("|"):
            with s.subTest(f):
                r = comandos.interpretar(f); s.assertTrue(r and r[0][0] == "mensagem", r); s.assertEqual(r[0][1]["app"], "")
    def test_parecidas_que_nao_sao_mensagem(s):
        for f in s.NAO.replace("\n", "|").split("|"):
            with s.subTest(f): r = comandos.interpretar(f); s.assertFalse(r and r[0][0] == "mensagem", r)
    def test_separa_pessoa_e_texto(s):
        for f, n, t in (("manda mensagem pro Léo dizendo que eu vou sair agora", "Léo", "eu vou sair agora"), ("pergunta pro Pedro se ele vem hoje", "Pedro", "ele vem hoje?"), ("manda um bom dia pra Maria", "Maria", "bom dia"),
                        ("quero mandar uma mensagem pro Pedro", "Pedro", ""), ("manda uma mensagem", "", ""), ("manda uma mensagem dizendo que já vou pro Pedro", "Pedro", "já vou")):
            with s.subTest(f): s.assertEqual(comandos.interpretar(f)[0][1], {"app": "", "nome": n, "texto": t})
    def test_pergunta_so_o_que_faltou(s):
        def roda(quem, *respostas):
            feitas, fila = [], list(respostas); r = mensagem.completa(*quem, lambda p: feitas.append(p) or fila.pop(0)); return r, feitas
        s.assertEqual(roda(("", "Léo", "oi"), "No Discord."), (("discord", "Léo", "oi"), ["No Discord ou no WhatsApp?"]))
        s.assertEqual(roda(("", "", ""), "Pro Léo.", "Diz que eu já vou", "no zap"), (("whatsapp", "Léo", "eu já vou"), ["Pra quem?", "O que eu escrevo?", "No Discord ou no WhatsApp?"]))
        for resposta in ("", "deixa pra lá", "não", "sei lá"): s.assertIsNone(roda(("", "Léo", "oi"), resposta)[0])


class IaNaoDizQueMandou(unittest.TestCase):
    def test_corta_a_mentira(s):
        import cerebro
        for f in ("Mandei pra ele.", "Já mandei!", "Mensagem enviada com sucesso.", "Avisei o Léo.", "Enviei a mensagem pra Maria.", "Sua mensagem foi enviada.", "Recado mandado pra ela.", "Pronto, ele já foi avisado.", "Falei pro Léo que você vai sair."):
            with s.subTest(f):
                ditos = []
                with mock.patch.object(cerebro, "_pensar", lambda p, n, c, e, falar, v: (falar(f), falar(f))): cerebro.pensar("x", 1, {}, None, ditos.append)
                s.assertEqual(ditos, [cerebro.NAO_MANDEI])
        for f in ("Pizza, sem dúvida.", "Mandei bem nessa, hein?", "O correio entregava cartas a cavalo.", "Você pode mandar pelo Discord.", "Fala com ele amanhã."):
            with s.subTest(f): s.assertFalse(cerebro.DISSE_QUE_MANDOU.search(f))


class OuviuErrado(unittest.TestCase):
    """Transcrições de verdade do reconhecimento que não viravam comando (frases faladas, 19/12/2026)."""
    def test_conserta(s):
        zero = ("tocar", {"busca": "", "tipo": "curtidas", "do_zero": True})
        for f, e in (("Em cedo zero as músicas curtidas.", zero), ("Incido, zero as músicas curtidas.", zero), ("Incedo zero as músicas curtidas.", zero), ("Toque as minhas cutilhas do zero.", zero), ("Coloque nas curtidas do começo.", zero), ("Coloquem nas curtidas do começo.", zero),
                     ("Toca nem as curtidas do zero.", zero)):
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [e])
        for f, a in (("Esquisa o que é fotossíntese.", "pesquisar"), ("Desliga o P sem uma hora.", comandos.interpretar("desliga o PC em uma hora")[0][0])):
            with s.subTest(f): s.assertEqual(comandos.interpretar(f)[0][0], a)
        s.assertEqual(comandos.interpretar("Desliga o P sem uma hora."), comandos.interpretar("desliga o PC em uma hora"))


if __name__ == "__main__": unittest.main()
