"""Regra do projeto: dezenas de jeitos de pedir cada ação de captura, e as frases parecidas que NÃO podem apertar a tecla do clipe."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import clipe, comandos

AT = [{"frase": "clipa|clipe|salva o clipe", "teclas": "alt+f8"}, {"frase": "marca|marcador", "teclas": "f8"}, {"frase": "grava|começa a gravar|para de gravar", "teclas": "alt+f7"}]
SIM = {
    "clipar": """
        clipa | clipe | clip | clipar | clipa isso | clipe isso | clipa aí | clipa isso aí | clipa essa | clipa essa jogada | clipa esse lance | clipa essa kill | clipa esse round | clipa esse clutch | clipa tudo | clipa pra mim | clipa rápido | clipa agora mano
        clipa o que aconteceu | clipa o que acabou de acontecer | clipa os últimos 30 segundos | clipa os últimos trinta segundos | clipa o último minuto | clipa 30 segundos | clipa de novo | clipa no medal | pode clipar | quero clipar isso | dá pra clipar isso
        faz um clipe | faz um clipe disso | faz um clipe dessa jogada | faz um clipe dos últimos 30 segundos | faz clipe | tira um clipe | cria um clipe | cria um clipe novo | gera um clipe | dá uma clipada | dá um clip | mais um clipe | outro clipe | novo clipe | me dá um clipe
        salva o clipe | salva esse clipe | salva um clipe | salva clipe | salva o clipe aí | salva meu clipe | guarda esse clipe | pega esse clipe | captura esse clipe | salva o replay | salva replay | salva esse replay | salva o highlight | quero um clipe disso | quero esse clipe
        salva essa jogada | salva essa kill | salva esse lance | salva esse momento | salva esse ace | salva esse round | guarda essa jogada | guarda esse lance | captura essa jogada | captura isso | registra esse momento | pega essa jogada | salva minha jogada
        salva os últimos 30 segundos | salva os últimos segundos | salva os últimos dois minutos | salva o último minuto | guarda os últimos 15 segundos | grava os últimos 30 segundos | captura os últimos segundos | salva 30 segundos
        salva o que aconteceu | salva o que acabou de acontecer | grava o que acabou de acontecer | grava o que aconteceu | salva o que eu fiz | salva o que rolou
        essa merece clipe | essa merece um clipe | isso merece clipe | essa jogada merece um clipe | essa vale clipe | essa vai pro clipe | não perde esse clipe | não perde essa jogada
        que jogada absurda, clipa isso | caraca mano, clipa | nossa, clipa essa | não acredito, clipa isso aí | Ei Jarvis, clipa! | Jarvis, salva essa jogada | clip that | clip it | save the clip | save that clip | instant replay
        que para isso | faz um pipe | salvo pipe | novo peep | tira um pipe | salva-se a jogada | salvo os últimos 30 segundos""",
    "gravar": """
        grava | grave | gravar | grava a tela | grava minha tela | grava a partida | grava essa partida | grava a partida toda | grava minha gameplay | grava o jogo | grava meu jogo | grava tudo | grava aí | grava agora | filma | filma a tela | filma a partida | pode gravar
        começa a gravar | começa a gravação | começa a gravar a tela | começa a gravar a partida | começa a filmar | inicia a gravação | inicia gravação | iniciar gravação | liga a gravação | ativa a gravação | bota pra gravar | coloca pra gravar | põe pra gravar | deixa gravando
        volta a gravar | quero gravar a partida | quero gravar a tela | vai gravando | modo gravação | nova gravação | abre a gravação | Ei Jarvis, começa a gravar | start recording | record | record my screen | inicie a gravação | volta pra gravar | trava a partida""",
    "parar": """
        para de gravar | para a gravação | para gravação | pare de gravar | parar de gravar | parar a gravação | pode parar de gravar | já pode parar de gravar | para de gravar a tela | para de filmar | para a gravação da tela
        encerra a gravação | encerrar gravação | termina a gravação | termina de gravar | finaliza a gravação | finalizar gravação | acaba a gravação | acabou a gravação | chega de gravar | corta a gravação | interrompe a gravação | conclui a gravação
        desliga a gravação | desativa a gravação | fecha a gravação | cancela a gravação | salva a gravação | salva minha gravação | fim da gravação | já deu de gravar | stop recording | stop the recording | desenhe a gravação | para de gravar o jogo | termina a filmagem""",
    "marcar": """
        marca | marca isso | marca aí | marca aqui | marca esse momento | marca essa jogada | marca esse lance | marca essa kill | marca esse ponto | marca essa parte | marca o momento | marca na gravação | marca pra eu ver depois | marque isso | marque esse momento
        marcador | bookmark | coloca um marcador | coloca um marcador aqui | bota um marcador | põe um marcador | adiciona um marcador | cria um marcador | faz um marcador | crava um marcador | deixa um marcador | novo marcador | mais um marcador
        faz uma marcação | coloca uma marcação aqui | Ei Jarvis, marca. | marca esse momento por favor | mark that | add a bookmark | coloque uma cador"""}
NAO = """
    abre o Discord | marca uma reunião amanhã | marca uma volta | marca meia hora | marca um alarme pras 7 | marca no calendário | marca o médico pra terça | marca 10 minutos | qual a marca do carro | que marca é essa | toca clip de rap | toca clipe de Numb | abre o clipe | abre meus clipes | clipes do youtube
    grava um áudio pro meu pai | grava essa informação | grava um áudio | grava o número dele | grava na memória que eu gosto de café | trava a tela | trava o PC | bloqueia a tela | tira print | tira um print | captura de tela | salva o arquivo | salva a foto | salva isso | salva o documento
    para a música | para tudo | para | pausa | desliga a música | encerra a call | fecha a janela | fecha isso | cancela o timer | acabou a música | assiste o replay | passa o replay | bota o clipe da Anitta | coloca o clipe de Thriller | quero ver um clipe | quero ouvir o clipe | vídeo de clipes engraçados
    pesquisa clipe de Valorant | procura o clipe que eu salvei | onde ficam meus clipes | quantos clipes eu tenho | manda o clipe pro Léo | o que é um clipe | como faço um clipe | play | dá play | dá um play | lance | partida | momento | que momento | isso | essa | que isso | o que é isso | que pareça | tipo isso
    quero um lanche | salva esse contato | guarda segredo | pega leve | faz um pix | faz um favor | cria uma reunião | cria um arquivo | tira uma foto | pega o controle | anota: salvar o clipe | me lembra de salvar o clipe | escreve clipa isso aqui | digita clipe | keep | um marco | Felipe | salva o Felipe | não clipa isso | não clipa | não precisa clipar isso | não grava | não salva o clipe"""
def lista(t): return [f.strip() for f in t.replace("\n", "|").split("|") if f.strip()]


class JeitosDePedir(unittest.TestCase):
    def test_cada_acao(s):
        for acao, fs in SIM.items():
            for f in lista(fs):
                with s.subTest(f): s.assertEqual(clipe.acao(comandos.norm(f)), acao)
    def test_sao_dezenas(s): s.assertTrue(all(len(lista(f)) >= 35 for f in SIM.values()), {a: len(lista(f)) for a, f in SIM.items()})
    def test_parecidas_que_nao_sao(s):
        for f in lista(NAO):
            with s.subTest(f): s.assertIsNone(clipe.acao(comandos.norm(f))); s.assertIsNone(comandos.atalho_de_voz(f, AT))
    def test_aperta_a_tecla_que_a_pessoa_cadastrou(s):
        for acao, teclas in (("clipar", "alt+f8"), ("gravar", "alt+f7"), ("parar", "alt+f7"), ("marcar", "f8")):
            for f in lista(SIM[acao]):
                with s.subTest(f): s.assertEqual((comandos.atalho_de_voz(f, AT) or [0, {}])[1].get("teclas"), teclas)
    def test_so_com_jogo_na_tela(s):
        for f in ("salva isso", "salva isso aí", "salva essa", "guarda isso"):
            with s.subTest(f): s.assertIsNone(comandos.atalho_de_voz(f, AT)); s.assertEqual(comandos.atalho_de_voz(f, AT, jogo=True)[1]["teclas"], "alt+f8")
    def test_sem_a_tecla_nao_inventa(s):
        s.assertIsNone(comandos.atalho_de_voz("começa a gravar a partida", AT[:2])); s.assertIsNone(comandos.atalho_de_voz("clipa isso", []))


class CompletouOPedido(unittest.TestCase):
    """20/12/2026: "toca uma música pra mim. Toca minhas músicas curtidas" tocava uma música chamada "Minhas músicas curtidas"."""
    def test_vale_a_ultima(s):
        cur = [("tocar", {"busca": "", "tipo": "curtidas"})]
        for f in ("toca uma música pra mim. Toca minhas músicas curtidas do Spotify, por favor.", "Toca uma música. Toca minhas curtidas.", "Coloca uma música aí. Coloca minhas músicas curtidas.", "Toca um som. Quero ouvir minhas curtidas."):
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), cur)
        s.assertEqual(comandos.interpretar("Toca uma música pra mim. Toca Numb do Linkin Park.")[0][1]["busca"], "numb do linkin park")
    def test_dois_pedidos_diferentes(s):
        r = comandos.interpretar("Toca uma música. Abre o Discord."); s.assertEqual([a for a, _ in r], ["tocar", "abrir"])
    def test_ponto_no_meio_do_nome(s):
        s.assertEqual(comandos.interpretar("Toca Numb. Do Linkin Park.")[0][1]["busca"], "numb do linkin park"); s.assertEqual(comandos.interpretar("Toca Sr. Brasil")[0][1]["busca"], "sr brasil")


if __name__ == "__main__": unittest.main()
