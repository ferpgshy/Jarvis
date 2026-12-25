"""Testes do comandos.py (só regra, sem microfone e sem executar nada).
Rodar na pasta do Jarvis:  .venv\\Scripts\\python -m unittest discover -s tests -v
Casos em FALHAS_CONHECIDAS são erros de verdade ainda não corrigidos: aparecem como "expected failure".
Quando um deles for corrigido, o unittest avisa "unexpected success" e é só mover pra CASOS."""
import json, pathlib, sys, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
from comandos import interpretar, nivel, norm, numero, segundos

import caminhos; CORRECOES = caminhos.config()["correcoes_de_fala"]

# frase -> lista de (acao, args) esperada. None = vai pro cérebro. [] = ignora (ruído).
CASOS = {
    # apps e pastas
    "abre o spotify": [("abrir", {"nome": "spotify"})],
    "abrir o steam": [("abrir", {"nome": "steam"})],
    "abre o vs code por favor": [("abrir", {"nome": "vs code"})],
    "abre o diabo 4": [("abrir", {"nome": "diablo 4"})],  # correcoes_de_fala
    "abre a pasta downloads": [("abrir", {"nome": "downloads"})],
    "ei jarvis abre o steam": [("abrir", {"nome": "steam"})],
    "jarvis abre o steam": [("abrir", {"nome": "steam"})],
    "fecha o discord": [("fechar", {"nome": "discord", "forcar": False})],
    "força o fechamento do chrome": [("fechar", {"nome": "chrome", "forcar": True})],
    "fecha essa janela": [("janela", {"cmd": "fechar"})],
    # combinados
    "abre o youtube e pesquisa receita de bolo": [("pesquisar", {"onde": "youtube", "texto": "receita de bolo"})],
    "abre o spotify e toca matuê": [("tocar", {"busca": "matuê", "tipo": "track"})],
    "abre o valorant e aumenta o volume": [("abrir", {"nome": "valorant"}), ("volume", {"delta": 10, "app": None})],
    # música
    "toca ai eu tenho a senha do joao gomes": [("tocar", {"busca": "eu tenho a senha do joao gomes", "tipo": "track"})],  # Parakeet costuma pôr "aí"
    "toca eu tenho a senha do joão gomes": [("tocar", {"busca": "eu tenho a senha do joão gomes", "tipo": "track"})],
    "bota pra tocar numb do linkin park": [("tocar", {"busca": "numb do linkin park", "tipo": "track"})],
    "toca a playlist de rock": [("tocar", {"busca": "rock", "tipo": "playlist"})],
    "coloca o álbum nevermind": [("tocar", {"busca": "nevermind", "tipo": "album"})],
    "toca o artista linkin park": [("tocar", {"busca": "linkin park", "tipo": "artist"})],
    "pausa": [("midia", {"cmd": "pausar"})],
    "pausa a música": [("midia", {"cmd": "pausar"})],
    "continua a música": [("tocar", {"busca": "", "tipo": "retomar"})],  # retomar pelo Spotify funciona até com ele fechado
    "próxima música": [("midia", {"cmd": "proxima"})],
    "pula essa": [("midia", {"cmd": "proxima"})],
    "música anterior": [("midia", {"cmd": "anterior"})],
    "volta a música": [("midia", {"cmd": "anterior"})],
    "que música é essa": [("tocando_agora", {})],
    # spotify
    "Minhas músicas curtidas.": [("tocar", {"busca": "", "tipo": "curtidas"})],
    "toca minhas curtidas": [("tocar", {"busca": "", "tipo": "curtidas"})],
    "toca minhas músicas": [("tocar", {"busca": "", "tipo": "curtidas"})],
    "toca as músicas que eu curti": [("tocar", {"busca": "", "tipo": "curtidas"})],
    "modo aleatório": [("spotify", {"cmd": "aleatorio"})],
    "embaralha as músicas": [("spotify", {"cmd": "aleatorio"})],
    "desliga o aleatório": [("spotify", {"cmd": "sem_aleatorio"})],
    "repete essa música": [("spotify", {"cmd": "repetir"})],
    "para de repetir": [("spotify", {"cmd": "sem_repetir"})],
    "curte essa música": [("spotify", {"cmd": "curtir"})],
    "dá like nessa música": [("spotify", {"cmd": "curtir"})],
    "coloca numb do linkin park na fila": [("spotify", {"cmd": "fila", "busca": "numb do linkin park"})],
    "adiciona na fila cabelo de sol": [("spotify", {"cmd": "fila", "busca": "cabelo de sol"})],
    # pedido vago continua de onde parou, em vez de buscar a palavra "spotify"
    "Tocar Spotify.": [("tocar", {"busca": "", "tipo": "retomar"})],
    "toca uma música": [("tocar", {"busca": "", "tipo": "retomar"})],
    "bota um som": [("tocar", {"busca": "", "tipo": "retomar"})],  # antes virava volume 1
    "toca": [("tocar", {"busca": "", "tipo": "retomar"})],
    "abre o spotify e toca": [("tocar", {"busca": "", "tipo": "retomar"})],
    "volume do som em 20": [("volume", {"valor": 20, "app": None})],
    "Deixar o Spotify em 10% de som.": [("volume", {"valor": 10, "app": "spotify"})],  # antes mexia no volume do Windows
    "abaixa o spotify": [("volume", {"delta": -10, "app": "spotify"})],
    "aumenta o discord em 20": [("volume", {"delta": 20, "app": "discord"})],
    "abaixa o spotify pra 30": [("volume", {"valor": 30, "app": "spotify"})],
    "salva esse arquivo": None,  # "salva" sem ser música não vira curtir
    # volume
    "aumenta o volume": [("volume", {"delta": 10, "app": None})],
    "abaixa o volume um pouco": [("volume", {"delta": -10, "app": None})],
    "volume em 30": [("volume", {"valor": 30, "app": None})],
    "volume pra cinquenta": [("volume", {"valor": 50, "app": None})],
    "volume no máximo": [("volume", {"valor": 100, "app": None})],
    "volume do spotify em 40": [("volume", {"valor": 40, "app": "spotify"})],
    "abaixa o volume do discord": [("volume", {"delta": -10, "app": "discord"})],
    "muta o som": [("mudo", {"ligar": True})],
    "coloca no mudo": [("mudo", {"ligar": True})],
    "tira o mudo": [("mudo", {"ligar": False})],
    "aumenta o volume em 20": [("volume", {"delta": 20, "app": None})],
    "abaixa o volume em 5": [("volume", {"delta": -5, "app": None})],
    "aumenta o volume pra 80": [("volume", {"valor": 80, "app": None})],
    "Abaixa o volume do Spotify para 30%.": [("volume", {"valor": 30, "app": "spotify"})],
    # verbo mal reconhecido, mas sobrou app + porcentagem: resolve por regra, sem IA
    "A produção do Spotify para 30%.": [("volume", {"valor": 30, "app": "spotify"})],
    "spotify em 30%": [("volume", {"valor": 30, "app": "spotify"})],
    "abaixa o spotify pra 30 por cento": [("volume", {"valor": 30, "app": "spotify"})],
    "deixa o discord em 20%": [("volume", {"valor": 20, "app": "discord"})],
    "pesquisa desconto de 50%": [("pesquisar", {"onde": "google", "texto": "desconto de 50%"})],  # porcentagem em busca continua busca
    # busca
    "pesquisa preço da rtx 5070": [("pesquisar", {"onde": "google", "texto": "preço da rtx 5070"})],
    "pesquisa no youtube gameplay de valorant": [("pesquisar", {"onde": "youtube", "texto": "gameplay de valorant"})],
    "procura elden ring na steam": [("pesquisar", {"onde": "steam", "texto": "elden ring"})],
    "pesquisa sobre buracos negros": [("pesquisar", {"onde": "google", "texto": "buracos negros"})],
    # perguntas rápidas
    "que horas são": [("hora", {})],
    "que dia é hoje": [("data", {})],
    "como tá o pc": [("status_pc", {})],
    "temperatura da gpu": [("sensor", {"cmd": "temperatura"})], "como tá o pc": [("status_pc", {})],
    "quantos tokens eu gastei hoje": [("gasto", {})],
    "Qual a previsão do tempo hoje?": [("clima", {"quando": "hoje", "cidade": ""})],
    "vai chover amanhã?": [("clima", {"quando": "amanha", "cidade": ""})],
    "como tá o tempo em São Paulo": [("clima", {"quando": "hoje", "cidade": "são paulo"})],
    "previsão do tempo para curitiba amanhã": [("clima", {"quando": "amanha", "cidade": "curitiba"})],
    "quantos graus tá fazendo": [("clima", {"quando": "hoje", "cidade": ""})],
    "Verifique o clima para mim.": [("clima", {"quando": "hoje", "cidade": ""})],  # "mim" não é cidade
    "como tá o tempo pra mim amanhã": [("clima", {"quando": "amanha", "cidade": ""})],
    "previsão do tempo aqui": [("clima", {"quando": "hoje", "cidade": ""})],
    "abre o spotify para mim": [("abrir", {"nome": "spotify"})],
    # janelas e tela
    "minimiza tudo": [("janela", {"cmd": "minimizar_tudo"})],
    "mostra a área de trabalho": [("janela", {"cmd": "minimizar_tudo"})],
    "maximiza essa janela": [("janela", {"cmd": "maximizar"})],
    "tira um print": [("print", {})],
    # timer
    "me lembra de tirar a pizza em 15 minutos": [("relogio", {"cmd": "lembrete", "segundos": 900, "texto": "tirar a pizza", "con": "de"})],
    "timer de 5 minutos": [("relogio", {"cmd": "timer", "segundos": 300, "nome": "", "art": ""})],
    "coloca um timer de meia hora": [("relogio", {"cmd": "timer", "segundos": 1800, "nome": "", "art": ""})],
    # sistema (só a interpretação; a confirmação é testada no acoes.pergunta_antes)
    "desliga o pc": [("desligar", {"segundos": None})],
    "desliga o computador daqui a 30 minutos": [("desligar", {"segundos": 1800})],
    "reinicia o pc": [("reiniciar", {"segundos": None})],
    "reinicia o compudador": [("reiniciar", {"segundos": None})],  # erro de reconhecimento, cai no parecido()
    "cancela o desligamento": [("cancelar", {})],
    "não desliga": [("cancelar", {})],
    "bloqueia o pc": [("bloquear", {})],
    "coloca o pc pra dormir": [("suspender", {})],
    "sai da conta": [("sair_da_conta", {})],
    "esvazia a lixeira": [("esvaziar_lixeira", {})],
    # teclado
    "digita Olá Mundo": [("digitar", {"texto": "Olá Mundo"})],  # mantém maiúscula e acento
    "aperta ctrl c": [("tecla", {"combo": "ctrl+c"})],
    "aperta alt f4": [("tecla", {"combo": "alt+f4"})],
    # cérebro e ruído
    "qual a capital da frança": None,
    "me explica o que é um buraco negro": None,
    "desliga": None,  # sem dizer o quê, não desliga nada por regra
    "": [],
    "?": [],
}

FALHAS_CONHECIDAS = {
    "mata o processo do discord": [("fechar", {"nome": "discord", "forcar": True})],  # hoje o nome fica "processo do discord"
}

def _como_lista(r): return None if r is None else [(a, {k: v for k, v in g.items() if k != "dito"}) for a, g in r]  # "dito" é auxiliar da busca (teste próprio)

# os argumentos voltam com o acento falado (a resposta lê "Abrindo área de trabalho", não "area")
class Interpretar(unittest.TestCase):
    def test_casos(self):
        for frase, quer in CASOS.items():
            with self.subTest(frase=frase): self.assertEqual(_como_lista(interpretar(frase, CORRECOES)), quer)

    def test_regra_nunca_desliga_sem_alvo(self):
        for frase in ["desliga a luz", "desliga o som do discord", "reinicia a música"]:
            with self.subTest(frase=frase):
                r = interpretar(frase, CORRECOES) or []
                self.assertNotIn("desligar", [a for a, _ in r]); self.assertNotIn("reiniciar", [a for a, _ in r])

def _falha_conhecida(frase, quer):
    @unittest.expectedFailure
    def t(self): self.assertEqual(_como_lista(interpretar(frase, CORRECOES)), quer)
    return t
for i, (f, q) in enumerate(FALHAS_CONHECIDAS.items()): setattr(Interpretar, f"test_falha_conhecida_{i}", _falha_conhecida(f, q))

class Auxiliares(unittest.TestCase):
    def test_norm(self):
        self.assertEqual(norm("Ei, Jarvis! Abre o Spotify."), "ei jarvis abre o spotify")
        self.assertEqual(norm("Ação  É   ÓTIMA"), "acao e otima")
        self.assertEqual(norm("1.000 reais"), "1000 reais")
    def test_numero(self):
        self.assertEqual(numero("volume 35"), 35); self.assertEqual(numero("vinte e cinco"), 25); self.assertIsNone(numero("nada"))
    def test_segundos(self):
        self.assertEqual(segundos("10 minutos"), 600); self.assertEqual(segundos("meia hora"), 1800)
        self.assertEqual(segundos("uma hora e meia"), 5400); self.assertEqual(segundos("30 segundos"), 30)

class Nivel(unittest.TestCase):
    def test_niveis(self):
        self.assertEqual(nivel("qual a capital da frança"), 1)
        self.assertEqual(nivel("rapidinho, analisa esse código e compara com o outro"), 1)
        self.assertEqual(nivel("pensa bem e me diz qual a capital da frança"), 3)
        self.assertEqual(nivel("cria um script que organiza minha pasta de downloads"), 2)
        longo = "analisa e compara " + "palavra " * 30
        self.assertEqual(nivel(longo), 3)



class ComoTaOPc(unittest.TestCase):
    """Sem regra, "como é que tá a memória do pc" ia pra IA, e ela inventava "40% usada"."""
    SIM = (
        "como é que tá a memória do pc|como tá a memória|como está a memória do computador|como anda a memória do meu pc|como que tá a memória ram|jarvis, como é que tá a ram"
        "|quanto de ram tá usando|quanto de memória tá sendo usada|quanta memória tá usando agora|quanta memória livre eu tenho|tem memória sobrando?|tem memória livre no pc?"
        "|a memória tá cheia?|minha memória tá cheia?|a ram tá lotada?|quantos por cento de ram tá usando|quantos por cento da memória tá ocupada|qual o uso da memória"
        "|qual é o uso da cpu agora|uso da cpu|me fala o uso do processador|me diz como tá o processador|como tá o processador|como tá a cpu|como anda o processador"
        "|quanto da cpu tá sendo usado|quanto o processador tá usando|qual a porcentagem da cpu|como tá a placa de vídeo|como é que tá a placa|quanto a placa de vídeo tá usando"
        "|quanto da gpu tá em uso|qual o uso da gpu|o pc tá pesado?|o computador tá muito pesado?|a máquina tá sobrecarregada?|como tá o pc|como está o meu pc|como tá o computador"
        "|como tá a máquina|como que anda o pc hoje|status do pc|status da máquina|status do computador|me mostra o status do pc|qual a situação do pc|mano, como tá a memória aí"
        "|cara, quanto de memória tem livre|vê aí quanto de ram tá usando|dá pra ver? como tá a memória|confere o uso da memória pra mim|olha como tá a ram por favor"
        "|quero saber como tá a memória do pc|pode me dizer quanto de memória tá usando|tá sobrando memória?").split("|")
    NAO = (
        "o que é memória ram|quanta memória tem a rtx 4060|quanto de memória o valorant usa|limpa a memória|quanta memória ram eu preciso pra jogar|qual a melhor placa de vídeo"
        "|como tá o preço da placa de vídeo|quanto custa uma cpu|como funciona a memória ram|como tá a memória do meu avô|como tá a máquina de lavar|desliga o computador"
        "|bloqueia o pc|abre o gerenciador de tarefas|como tá o tempo|como você tá|guarda na memória que eu gosto de pizza|o que você tem na memória|apaga a memória do chat"
        "|qual processador o steam deck usa|como tá a placa mãe do meu amigo|qual a diferença entre cpu e gpu|como tá o dólar|quanto tá o euro|a memória do celular tá cheia"
        "|reinicia o pc|como tá a bateria do mouse|coloca o pc pra dormir|como melhorar o uso da memória|por que a memória fica cheia").split("|")
    def test_mede_em_vez_de_perguntar_pra_ia(self):
        self.assertGreater(len(self.SIM), 50)
        for f in self.SIM:
            with self.subTest(f): self.assertEqual((interpretar(f) or [("nada",)])[0][0], "status_pc")
    def test_parecidas_nao_caem_nela(self):
        for f in self.NAO:
            with self.subTest(f): self.assertNotEqual((interpretar(f) or [("nada",)])[0][0], "status_pc")


if __name__ == "__main__": unittest.main()

class Acentos(unittest.TestCase):
    def test_argumentos_com_acento(self):
        from comandos import interpretar
        for f, k, v in [("abre a área de trabalho", "nome", "área de trabalho"), ("me lembra de ligar pra mãe em 10 minutos", "texto", "ligar pra mãe"),
                        ("toca Pássaro de Fogo", "busca", "pássaro de fogo"), ("abre o Discord", "nome", "discord")]:
            self.assertEqual(interpretar(f)[0][1][k], v, f)


class Dito(unittest.TestCase):  # "toca Ai Calica": o "ai" sai da busca, mas a busca também tenta como foi dito
    def test_dito(self):
        self.assertEqual(interpretar("Tocar ai Kalica.")[0][1].get("dito"), "ai kalica")
        self.assertIsNone(interpretar("toca a musica Numb")[0][1].get("dito"))
    def test_som(self):
        import spotify
        self.assertEqual(spotify.som("ai kalica"), spotify.som("Ai Calica")); self.assertNotEqual(spotify.som("calica"), spotify.som("ai calica"))


class Parar(unittest.TestCase):  # comandos de cancelar o que ele está fazendo (fala, IA)
    def test_parar(self):
        for t in ["esquece", "esquece isso", "deixa pra lá", "para de falar", "cala a boca", "silêncio", "chega", "nada não", "cancela isso", "para o que você está fazendo", "Ei Jarvis, esquece", "deixa quieto"]:
            self.assertEqual(interpretar(t), [("parar", {})], t)
        self.assertEqual(interpretar("cancela")[0][0], "cancelar"); self.assertEqual(interpretar("para a música")[0][0], "midia")


class VolumeSemObjeto(unittest.TestCase):
    """"Aumenta mais" ia pra IA (segundos); "aumenta o volume do spotify" tocava a música "Volume"."""
    def test_regra(self):
        casos = {"aumenta mais": ("volume", {"delta": 10, "app": None}), "abaixa um pouco": ("volume", {"delta": -10, "app": None}),
                 "aumenta o volume do spotify": ("volume", {"delta": 10, "app": "spotify"}), "abaixa o som do discord": ("volume", {"delta": -10, "app": "discord"}),
                 "deixa o spotify em 30": ("volume", {"valor": 30, "app": "spotify"})}
        for frase, esperado in casos.items():
            with self.subTest(frase=frase): self.assertEqual(interpretar(frase), [esperado])


class NaoEraComVoce(unittest.TestCase):
    """"Faça nada" ia pra IA e demorava pra responder "não farei nada"."""
    def test_parar(self):
        for frase in ["faça nada", "não faz nada", "faz nada não", "nada", "não era com você", "não tô falando com você", "foi sem querer", "te chamei sem querer", "pode voltar a dormir"]:
            with self.subTest(frase=frase): self.assertEqual(interpretar(frase), [("parar", {})])
        self.assertEqual(interpretar("dormir"), [("dormir", {})])  # "dormir" sozinho continua fechando o Jarvis


class MusicaComVolume(unittest.TestCase):
    """"toque A Lot de 21 Savage com 15% de altura": o volume virava parte do nome da música."""
    def test_volume_separado(self):
        r = interpretar("toque a lote de twin one savage com 15% de altura")
        self.assertEqual([c for c, _ in r], ["tocar", "volume"]); self.assertEqual(r[1][1], {"valor": 15, "app": "spotify"})
        self.assertNotIn("15", r[0][1]["busca"])
        for frase, v in (("toca numb com volume em 20", 20), ("toca numb no volume 30", 30), ("toca numb a 50%", 50)):
            with self.subTest(frase=frase): self.assertEqual(interpretar(frase)[-1], ("volume", {"valor": v, "app": "spotify"}))
        self.assertEqual(interpretar("toca 15 anos"), [("tocar", {"busca": "15 anos", "tipo": "track"})])  # número sem "%"/"volume" é nome

    def test_numero_em_ingles(self):
        import spotify
        self.assertEqual(spotify.numeros_en("lote de twin one savage"), "lote de 21 savage")
        self.assertEqual(spotify.numeros_en("in da club do fifty cent"), "in da club do 50 cent")
        self.assertEqual(spotify.numeros_en("twin peaks"), "twin peaks")
        for f in ("a lot de twan one savage", "a lot de tuan one savage", "a lot de tween one savage", "a lot de twenty one savage"): self.assertEqual(spotify.numeros_en(f), "a lot de 21 savage", f)
        self.assertEqual(spotify.numeros_en("tuan"), "tuan")


class DoSeuRegistro(unittest.TestCase):
    """Frases reais que caíam na IA (lenta, e às vezes inventava: "sei lá, faça alguma coisa" abria o Google)."""
    def test_regras(self):
        self.assertEqual(interpretar("Que não"), [("parar", {})])
        self.assertEqual(interpretar("nao quero que voce faca nada"), [("parar", {})])
        self.assertEqual(interpretar("Olá, Jarvis. Fala, Jarvis. Bom dia, Jarvis. Ou só Jarvis.")[0][0], "responder")
        self.assertEqual(interpretar("Sei lá, faça alguma coisa.")[0][0], "responder")

    def test_clipe(self):
        from comandos import atalho_de_voz
        at = [{"frase": "clipa|clipe|salva o clipe", "teclas": "alt+f8"}]
        for f in ("Novo clipe.", "mais um clipe", "clipa de novo", "clipe isso."):
            with self.subTest(f=f): self.assertEqual(atalho_de_voz(f, at)[0], "atalho")

    def test_conversa_nao_vai_pra_ia(self):
        from comandos import parece_pedido
        for f in ("mas e um nome americano nao e", "Ele vai trazer qualquer um. Dormir ouviado.", "mas não falou alguna aqui, nada.", "tipo, sabe aquele filme", "o Jarvis é muito bom né", "esse jarvis é doido"):
            with self.subTest(f=f): self.assertFalse(parece_pedido(f))
        for f in ("qual a capital da Austrália", "explica o que é um buraco negro", "e amanhã, vai chover?", "eu quero saber quem ganhou o jogo", "conta uma piada", "isso aí é verdade?", "quem descobriu o Brasil", "Como você criaria um agente, supondo que você fosse um criador de personagens do Valorant, né?"):
            with self.subTest(f=f): self.assertTrue(parece_pedido(f))


class Contas(unittest.TestCase):
    """"Quanto é 32 vezes 1 milhão..." ia pra IA, que dizia "não consigo calcular"."""
    def test_regra(self):
        casos = {"quanto que é 32 vezes 1 milhão 932.01010?": "32.029.824,32", "quanto é 15% de 200": "dá 30.", "raiz quadrada de 144": "dá 12.",
                 "quanto é seno de 30": "dá 0,5.", "fatorial de 5": "dá 120.", "2 mais 2": "dá 4.", "quanto é 10 dividido por 0": "dividir por zero"}
        for frase, trecho in casos.items():
            with self.subTest(frase=frase): self.assertIn(trecho, interpretar(frase)[0][1]["texto"])
        for frase in ("quanto é o dólar", "toca 15 anos", "volume em 30"):
            with self.subTest(frase=frase): self.assertNotEqual((interpretar(frase) or [("", {})])[0][0], "responder")

    def test_motor_da_ia(self):
        import conta
        casos = {"raizes(x**2-5*x+6)": "As soluções são 2, 3.", "solve(2*x+3-7, x)": "A solução é 2.", "deriva(x**3, 2)": "12", "integrate(x**2, (x, 0, 3))": "9",
                 "comb(10,3)": "120", "combin(10, 3)": "120", "limite(lambda x: sin(x)/x, 0)": "1", "juros_compostos(1000, 0.01, 12)": "1.126,83", "raizes(x**2+1)": "Não tem solução real."}
        for e, r in casos.items():
            with self.subTest(e=e): self.assertEqual(conta.resolve(e), r)
        self.assertEqual(conta.resolve("sin(45)*sqrt(2)", "seno de 45 graus vezes raiz de 2"), "1")
        for e in ('__import__("os")', "(lambda: 1)()", "open('x')", "10**10**10"):
            with self.subTest(e=e): self.assertFalse(conta.resolve(e)[:1].isdigit())


class VideoNoYoutube(unittest.TestCase):
    """"Pesquisa um vídeo pra mim no YouTube por favor sobre carros" ia pro Google com a frase inteira (e "procura um vídeo..." virava busca de arquivo)."""
    def test_variacoes(self):
        for f, busca in (("Pesquisa um vídeo pra mim no YouTube por favor de sobre carros.", "carros"), ("pesquisa um vídeo pra mim no youtube por favor sobre carros", "carros"),
                         ("pesquisa um vídeo no youtube sobre carros", "carros"), ("procura um vídeo de carros no youtube", "carros"), ("pesquisa vídeos de carros", "carros"),
                         ("pesquisa um vídeo pra mim de como trocar pneu", "como trocar pneu"), ("procura no youtube por favor vídeo de carros esportivos", "carros esportivos"),
                         ("procura o vídeo da formatura", "formatura"), ("busca um vídeo sobre a segunda guerra pra mim por favor", "a segunda guerra")):
            r = interpretar(f); self.assertEqual(r[0][0], "pesquisar", f); self.assertEqual(r[0][1]["onde"], "youtube", f); self.assertEqual(norm(r[0][1]["texto"]), norm(busca), f)
    def test_google_e_arquivo_continuam(self):
        self.assertEqual(interpretar("pesquisa vídeos de carros no google")[0][1]["onde"], "google")
        self.assertEqual(interpretar("pesquisa preço da rtx")[0][1]["onde"], "google")
        self.assertEqual(interpretar("procura o vídeo da formatura no meu pc")[0][0], "arquivo")

