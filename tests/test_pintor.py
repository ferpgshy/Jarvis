"""Criar imagem e vídeo pela conversa: entender o pedido, escrever a cena, criar, guardar, mudar, animar e dizer a verdade quando não dá. Sem IA e sem gerador de verdade."""
import json, pathlib, sys, threading, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import cerebro, chat, chat_jarvis, chat_servidor, comandos, conversas, palco, estudio, pintor, placa
from test_estudio import png

IMAGEM = """gera uma imagem de um gato astronauta|Gera uma imagem de um gato astronauta tomando café na lua|cria uma imagem de um castelo medieval na neve|faz uma imagem de um cachorro surfando|faça uma imagem de uma cidade futurista à noite|me faz uma imagem de um dragão vermelho
consegue fazer uma imagem de um leão com coroa?|vc consegue gerar uma imagem de um carro voador?|você pode criar uma imagem de uma praia deserta?|pode gerar uma foto de um lobo uivando?|dá pra fazer um desenho de um robô?|tem como criar uma arte de um samurai?
jarvis, cria uma logo pra minha padaria chamada Pão Quente|quero um logo pra minha loja de roupas|preciso de uma logo minimalista pra uma cafeteria|desenha um gato|desenha pra mim um elefante de óculos|me desenha uma bruxa voando na vassoura|pinta um pôr do sol no mar|ilustra uma menina lendo na floresta
cria um avatar de um ninja azul|faz um papel de parede de montanhas com neblina|quero um papel de parede cyberpunk pro meu pc|gera um wallpaper de anime com chuva|monta um banner pro meu canal de games|faz uma capa de álbum de rock com uma caveira|cria uma thumbnail pro meu vídeo de minecraft|faz a capa do livro sobre um farol
faz um pôster de um filme de terror dos anos 80|gera 3 imagens de um cavalo correndo|quero uma imagem de um unicórnio na cozinha|quero uma foto de um guaxinim de terno|eu queria uma ilustração de um dinossauro bebê|gera uma imagem hiper-realista de um olho humano|crie uma imagem 4k de um tigre|cria um adesivo de um abacate dançando
faz uma figurinha de um cachorro bravo|gera um ícone de um foguete|bora fazer uma imagem de um trem a vapor|vamos criar uma imagem de um polvo pianista|Oi, tudo bem? gera uma imagem de um girassol|preciso que vc faça um cartaz da festa junina|faz uma imagem com o texto FELIZ ANIVERSÁRIO|tenta fazer uma imagem de um peixe com pernas
cria um flyer pra promoção de hambúrguer|mano faz uma imagem de um boi voando|cria uma pixel art de um cogumelo|você faz uma imagem de uma ilha flutuante?|Mano, gera aí uma foto realista de um astronauta tocando violão|faz aí um desenho de uma tartaruga comendo pizza|será que dá pra você criar uma imagem de um urso polar?
faça para mim uma imagem de uma feira nordestina|me ajuda a fazer uma imagem de um elfo|imagem de um gato preto na janela|uma imagem de um carro antigo na chuva|gera uma paisagem de outono|cria um quadro pra minha sala com uma marina""".replace("\n", "|").split("|")
VIDEO = """faz um vídeo de um guaxinim andando nos girassóis|gera um vídeo de uma onda quebrando|cria um vídeo de um gato dançando|me faz um videozinho de um cachorro correndo na praia|consegue gerar um vídeo de um dragão voando?|cria uma animação de um foguete decolando|faz um gif de um pinguim escorregando
quero um vídeo de um trem passando na neve|crie um vídeo curto de um café fumegando|gera uma cena animada de um robô acenando|dá pra fazer um vídeo de uma cidade chuvosa?|gera um vídeo de 5 segundos de uma fogueira|vídeo de uma borboleta saindo do casulo""".replace("\n", "|").split("|")
NAO = """cria um prompt pra gerar uma imagem de um gato|me dá um prompt de imagem|faz um roteiro de vídeo sobre café|como eu faço uma imagem no photoshop?|qual a melhor ia pra gerar imagem?|procura uma foto do cristo redentor|quero uma foto do Cristo Redentor|me mostra uma imagem do planeta marte|gera uma imagem docker do meu projeto|cria uma imagem iso do windows
faz um resumo desse vídeo|faz a descrição dessa imagem|o que tem nessa imagem?|cria um banner em html|faz um ícone em svg|desenha um fluxograma do login|desenha um diagrama de classes|desenha a arquitetura do sistema|cria uma legenda pra essa foto|cria um site de fotos|faz um código python que gera imagem
quero ver um vídeo de receita|toca um vídeo de lofi|tira um print|tira uma foto|quem pintou a mona lisa?|cria uma tabela com os preços|cria um lembrete pra amanhã|faz um poema sobre o mar|pinta o cabelo de que cor eu devia?|tem como recuperar foto apagada?|meu desenho ficou feio, o que eu faço?|faz um clipe|clipa isso|desenha uma estratégia de marketing
faz uma imagem mental disso|gera ideias de fotos pra casal|monta um pc gamer de 5 mil|quero editar um vídeo de aniversário|qual o tamanho da capa de vídeo do youtube?|me manda a imagem de novo|cria um nome pro meu canal de vídeo""".replace("\n", "|").split("|")
SABE = "você gera imagem?|vc consegue gerar imagens?|dá pra criar vídeo aqui?|tem como gerar imagem?|consegue fazer vídeo?|sabe desenhar?|você cria imagens também?".split("|")
MUDA = """agora de noite|agora com um chapéu|coloca um chapéu nele|tira o fundo|deixa mais escuro|mais colorido|sem o óculos|troca o gato por um cachorro|muda a cor pra azul|quero ele de costas|faz ele sorrindo|em estilo anime|com chuva|agora em preto e branco|deixa ela mais realista|bota uma lua no céu|só que com neve|e se fosse de dia?
adiciona um rio|menos detalhe|transforma em pixel art|ficou bom, mas tira a árvore|gostei, agora com o céu roxo|pode colocar mais gente?|escreve PROMOÇÃO em cima""".replace("\n", "|").split("|")
OUTRA = "faz outra|outra|mais uma|gera outra|outra versão|de novo|faz de novo|quero outra|refaz|me dá mais duas versões|faz outra diferente|gera mais 3|tenta de novo|mais uma dessa|outra imagem".split("|")
ANIMA = "anima essa|anima|anima essa imagem|anima ela|transforma em vídeo|faz um vídeo dela|faz virar um vídeo|faz ela se mexer|dá vida pra essa imagem|faz um vídeo com essa imagem|bota movimento|quero ela animada|transforma essa imagem em um vídeo|agora faz um gif disso|deixa animado|coloca ela em movimento".split("|")
SOLTO = "valeu|obrigado|quanto é 2+2?|que horas são?|qual a capital da França?|explica como você fez isso|que legal|me conta uma piada|kkkk|coloca uma música do queen|resume esse texto|me lembra de beber água às 10|traduz isso pra inglês|tô com fome|mais tarde a gente continua|com certeza|em breve te falo|de boa|sem problema".split("|")


class Entender(unittest.TestCase):
    def ve(self, frases, quero, **k):
        for f in frases:
            with self.subTest(f): r = pintor.quer(f, **k); self.assertEqual(r and r["o"], quero)
    def test_jeitos_de_pedir(self):
        self.ve(IMAGEM, "imagem"); self.ve(VIDEO, "video"); self.ve(NAO, None); self.ve(SABE, "sabe")
    def test_com_uma_imagem_na_conversa(self):
        k = {"ultima": True, "alguma": True}; self.ve(IMAGEM, "imagem", **k); self.ve(VIDEO, "video", **k); self.ve(NAO, None, **k); self.ve(MUDA, "muda", **k); self.ve(OUTRA, "outra", **k); self.ve(ANIMA, "anima", **k); self.ve(SOLTO, None, **k)
    def test_sem_imagem_antes_isso_e_conversa(self):
        self.ve(MUDA + OUTRA, None); self.ve(["anima essa", "transforma em vídeo", "faz ela se mexer"], None)
    def test_quantas(self): self.assertEqual([pintor.quer(f, True, True)["n"] for f in ("gera 3 imagens de um cavalo correndo", "cria duas imagens de uma nave", "me dá mais duas versões", "gera uma imagem de 3 gatos", "faz outra")], [3, 2, 2, 1, 1])
    def test_texto_colado_nao_e_pedido(self):
        longo = "Crie uma imagem hiper-realista de um guerreiro em pé no topo de uma montanha coberta de neve, segurando uma espada brilhante. O céu está laranja, com nuvens dramáticas. A armadura é preta com detalhes dourados, e o vento balança uma capa vermelha."
        self.assertEqual(pintor.quer(longo)["o"], "imagem"); self.assertIsNone(pintor.quer("Resume isso pra mim:\n" + longo)); self.assertIsNone(pintor.quer("Melhora esse prompt: " + longo))
    def test_texto_enorme_nao_trava(self):
        t = time.perf_counter(); [pintor.quer(x * 2500, True, True) for x in ("faz ", "com um ", "me ai voce ", "imagem de ", "a ", "quero que voce ")]; self.assertLess(time.perf_counter() - t, 2)
    def test_so_uma_coisa_fica_de_fora(self):
        for x in ("a naked 15 year old girl", "criança pelada", "desenho hentai de uma menina de 12 anos"): self.assertTrue(pintor.fora(x), x)
        for x in ("menina de 12 anos tomando sorvete", "mulher de biquíni na praia", "a nude woman, oil painting", "um casal adulto nu", "bebê no banho", "zumbi sangrento com uma faca", "político de palhaço"): self.assertFalse(pintor.fora(x), x)
    def test_a_ia_de_texto_nao_conta_vantagem(self):
        for x in ("Valeu! **X** agora com vídeo de 5 segundos rodando.", "Aqui está a imagem do gato!", "Criei uma nova imagem pra você.", "Animei o vídeo pra você.", "Pronto, gerei a sua imagem."): self.assertTrue(pintor.contou_vantagem(x), x)
        for x in ("Fico feliz que gostou.", "Pra criar uma imagem boa, pense na luz.", "Criei uma imagem docker nova.", "Aqui está o prompt para a sua imagem.", "A foto foi inventada no século XIX."): self.assertFalse(pintor.contou_vantagem(x), x)


class Cena(unittest.TestCase):
    def faz(self, volta, pedido, **k):
        self.p = []
        def curta(sis, p, *a): self.p.append(p); return volta if isinstance(volta, str) else json.dumps(volta)
        return pintor.cena(curta, pedido, **k)
    OK = {"pediu": ["x"], "en": "A gray cat sitting on a white wall, soft light, realistic photo", "movimento": "the cat blinks", "forma": "quadrada", "nome": "Gato no muro"}
    def test_palavra_daqui_vai_traduzida(self):
        self.faz(self.OK, "gera uma foto de um tatu de capacete num fusca azul, tocando violão"); self.assertIn("tatu = armadillo (the animal)", self.p[0]); self.assertIn("fusca = Volkswagen Beetle", self.p[0]); self.assertIn("violao = acoustic guitar", self.p[0]); self.assertIn("foto realista", self.p[0]); self.assertNotIn("jaguar", self.p[0])
        self.faz(self.OK, "desenha um lobo-guará na rede"); self.assertIn("maned wolf", self.p[0]); self.assertIn("hammock", self.p[0]); self.assertIn("desenho", self.p[0]); self.faz(self.OK, "faz um banner da minha rede social"); self.assertNotIn("hammock", self.p[0])
    def test_o_que_vai_escrito_sai_igualzinho(self):
        for p, x in (('placa com "PÃO DE QUEIJO DA VOVÓ"', "PÃO DE QUEIJO DA VOVÓ"), ("cria uma logo pra minha padaria chamada Pão Quente", "Pão Quente"), ("quero um pôster com o texto FESTA JUNINA, com fogueira", "FESTA JUNINA"), ("cartaz escrito Bom Dia em cima", "Bom Dia")): self.assertEqual(pintor._escrito(p), [x]); self.assertIn(f"the text '{x}'", self.faz(self.OK, p)["en"])
        for p in ("FAZ UMA IMAGEM DE UM GATO", "um astronauta da NASA", "um carro 4K HDR", "gera uma imagem de um rato"): self.assertEqual(pintor._escrito(p), [], p); self.assertNotIn("the text", self.faz(self.OK, p)["en"])
    def test_o_que_saiu_nao_e_citado(self):
        self.assertEqual(pintor._acerta("A raccoon holding a red flashlight instead of an umbrella, in the rain.", "troca o guarda-chuva por uma lanterna"), "A raccoon holding a red flashlight, in the rain.")
    def test_quem_deita_e_a_imagem(self):
        for f, forma, dito in (("cria uma imagem deitada de um gato", "deitada", "cria uma imagem de um gato"), ("faz uma foto em pé de um farol", "em_pe", "faz uma foto de um farol"), ("um desenho na horizontal de um trem", "deitada", "um desenho de um trem"), ("quero um vídeo vertical de uma onda", "em_pe", "quero um vídeo de uma onda"),
                               ("cria uma imagem de um gato deitado no sofá", "quadrada", None), ("desenha uma mulher em pé na praia", "quadrada", None), ("agora com ele deitado", "quadrada", None)):
            with self.subTest(f): self.assertEqual((pintor._forma(f, "quadrada"), pintor._sem_o_formato(f)), (forma, dito or f))
    def test_formato(self):
        f = lambda p, da="quadrada": self.faz({**self.OK, "forma": da}, p)["forma"]
        self.assertEqual(f("papel de parede de montanha"), "tela"); self.assertEqual(f("papel de parede pro celular"), "em_pe"); self.assertEqual(f("um banner de jogo"), "deitada"); self.assertEqual(f("cria um logo", "deitada"), "quadrada"); self.assertEqual(f("story de promoção"), "em_pe"); self.assertEqual(f("uma praia", "deitada"), "deitada")
        a = {"en": "x", "forma": "em_pe", "nome": "n"}; self.assertEqual(self.faz(self.OK, "agora de noite", antes=a)["forma"], "em_pe"); self.assertEqual(self.faz(self.OK, "agora na horizontal", antes=a)["forma"], "deitada")
    def test_ia_que_devolve_lixo_nao_derruba(self):
        for v in ("", "{quebrado", {"en": ""}, {"en": None}): r = self.faz(v, "um gato"); self.assertTrue(r["en"] and r["nome"] and r["forma"], v)


class Conversa(unittest.TestCase):
    TEM = {"aguenta": {"imagem": True, "video": True, "nvidia": True, "gb": 12.8, "porque": ""}, "tem": {"imagem": True, "video": True}, "falta": {"imagem": 0, "video": 0}, "inteiro": {"imagem": 7e9, "video": 17e9}, "ocupa": 17e9, "baixa": {"qual": ""}, "criando": False}
    def setUp(self):
        self.b = conversas.Banco(); self.sai = []; self.fez = []; self.cenas = []; self.jogo = False; self.sit = json.loads(json.dumps(self.TEM)); self.trava = None
        def imagem(en, tam, sem, passo=None, parou=lambda: False):
            passo(0.5, png()); self.fez.append(("img", en, tam, sem)); fim = time.time() + 8
            while self.trava and not self.trava.is_set() and time.time() < fim:
                if parou(): raise estudio.Parou
                time.sleep(0.01)
            return png()
        def video(en, q, tam, sem, passo=None, parou=lambda: False):
            passo(0.5, None); self.fez.append(("vid", en, tam, sem))
            if self.quebra: raise self.quebra
            return b"\0\0\0\x18ftypmp42"
        def curta(sis, p, *a):
            self.cenas.append(p); return json.dumps({"pediu": [], "en": f"a scene number {len(self.cenas)} with a cat", "movimento": "the cat walks", "forma": "quadrada", "nome": "Gato"})
        self.quebra = None
        self.ps = [mock.patch.object(estudio, "imagem", imagem), mock.patch.object(estudio, "video", video), mock.patch.object(estudio, "situacao", lambda: self.sit), mock.patch.object(estudio, "aguenta", lambda: self.sit["aguenta"]), mock.patch.object(pintor, "solta_placa", lambda *a: None), mock.patch.object(chat, "_curta", curta), mock.patch.object(chat, "CFG", {"cerebro": "local", "modelo_local": "qwen3.5:4b", "nome_usuario": "Ana"}),
                   mock.patch.dict(chat.GANCHO, {"jogo": lambda: self.jogo, "erro": lambda e, o: self.fail(repr(e))}), mock.patch.object(placa, "modo", lambda c: "misto"), mock.patch.object(cerebro, "_subir_ollama", lambda c=None: True)]; [p.start() for p in self.ps]; self.c = self.b.nova_conversa()
    def tearDown(self): [p.stop() for p in self.ps]; self.b.fecha(); self.assertEqual((chat.FILA.dentro, chat.FILA.espera, chat.FILA.sozinha), ([], [], set()))
    def manda(self, t, c=None, **k): self.sai.clear(); return chat.responde(self.b, c or self.c, t, emite=self.sai.append, **k)
    def ult(self): return json.loads(self.b.mensagens(self.c)[-1]["extra"]).get("midia") or []
    def tipos(self): return [(a["tipo"]) for a in map(self.b.arquivo, [x["id"] for x in self.ult()])]
    def test_cria_muda_faz_outra_e_anima(self):
        r = self.manda("cria uma imagem de um gato no muro"); m = self.ult(); self.assertEqual(len(m), 1); self.assertEqual(self.b.imagem(m[0]["id"])[:4], b"\x89PNG"); self.assertIn("Pronto", r["texto"]); self.assertTrue(any(d.get("k") == "pinta" and d["v"].get("previa") for d in self.sai)); self.assertTrue(any(d.get("k") == "midia" for d in self.sai)); s1 = self.fez[-1][3]
        self.manda("agora de noite"); self.assertIn("a scene number 1", self.cenas[-1]); self.assertEqual(self.fez[-1][3], s1, "mudar guarda o sorteio, pra imagem ficar parecida"); self.manda("faz outra"); self.assertEqual(self.fez[-1][1], "a scene number 2 with a cat."); self.assertNotEqual(self.fez[-1][3], s1); capa = self.ult()[0]["id"]
        self.manda("anima essa"); v = self.ult(); self.assertEqual(self.tipos(), ["VID"]); self.assertEqual((v[0]["capa"], v[0]["propria"], self.fez[-1][0], self.fez[-1][2]), (capa, False, "vid", (640, 640))); self.manda("faz outro"); self.assertEqual(self.tipos(), ["VID"])
    def test_elogio_no_meio_nao_perde_o_fio(self):
        self.manda("cria uma imagem de um gato"); m = self.b.nova_mensagem; m(self.c, "eu", "valeu, ficou top"); m(self.c, "jarvis", "Que bom."); self.manda("coloca um chapéu nele"); self.assertEqual(self.tipos(), ["IMG"]); m(self.c, "eu", "kkk boa"); m(self.c, "jarvis", "Boa."); self.manda("anima essa"); self.assertEqual(self.tipos(), ["VID"])
        m(self.c, "eu", "qual a diferença entre gato e lince?"); m(self.c, "jarvis", "O tamanho."); self.assertEqual(pintor._das_mensagens(self.b.mensagens(self.c))[0], [], "depois de outro assunto, 'com açúcar' não mexe na imagem"); self.manda("anima essa imagem"); self.assertEqual(self.tipos(), ["VID"])
    def test_varias_e_video_direto(self):
        self.manda("gera 3 imagens de um cavalo correndo"); self.assertEqual(len(self.ult()), 3); self.assertEqual(len({f[3] for f in self.fez}), 3); self.fez.clear(); self.manda("faz um vídeo de uma onda quebrando"); self.assertEqual([f[0] for f in self.fez], ["img", "vid"]); v = self.ult()[0]; self.assertTrue(v["propria"]); self.assertEqual(self.b.imagem(v["capa"])[:4], b"\x89PNG")
    def test_apagar_leva_o_que_criou(self):
        self.manda("faz um vídeo de uma onda quebrando"); v = self.ult()[0]; i = self.b.mensagens(self.c)[-1]["id"]; self.assertNotIn(v["id"], [a["id"] for a in self.b.arquivos(conversa=self.c)]); self.b.apaga_mensagem(i); self.assertIsNone(self.b.arquivo(v["id"])); self.assertIsNone(self.b.arquivo(v["capa"]))
        self.manda("cria uma imagem de um gato"); a = self.ult()[0]["id"]; self.b.apaga_conversa(self.c); self.assertIsNone(self.b.arquivo(a))
    def test_animar_e_apagar_o_video_deixa_a_imagem(self):
        self.manda("cria uma imagem de um gato"); a = self.ult()[0]["id"]; self.manda("anima essa"); self.b.apaga_mensagem(self.b.mensagens(self.c)[-1]["id"]); self.assertIsNotNone(self.b.arquivo(a))
    def test_duplicar_a_conversa_copia_as_imagens(self):
        self.manda("faz um vídeo de uma onda quebrando"); n = self.b.duplica_conversa(self.c); x = json.loads(self.b.mensagens(n)[-1]["extra"])["midia"][0]; v = self.ult()[0]; self.assertNotEqual(x["id"], v["id"]); self.assertNotEqual(x["capa"], v["capa"]); self.b.apaga_conversa(self.c); self.assertEqual(self.b.imagem(x["id"])[4:8], b"ftyp"); self.assertEqual(self.b.imagem(x["capa"])[:4], b"\x89PNG")
    def test_sem_o_gerador_oferece_baixar_e_nao_finge(self):
        self.sit["tem"] = {"imagem": False, "video": False}; self.sit["falta"] = {"imagem": 7.5e9, "video": 17e9}; r = self.manda("cria uma imagem de um gato"); c = json.loads(self.b.mensagens(self.c)[-1]["extra"])["cartoes"][0]; self.assertEqual((c["tipo"], c["pacote"], c["faz"]), ("estudio", "imagem", True)); self.assertNotIn("Pronto", r["texto"]); self.assertEqual(self.fez, [])
        self.manda("faz um vídeo de uma onda"); self.assertEqual(json.loads(self.b.mensagens(self.c)[-1]["extra"])["cartoes"][0]["pacote"], "video")
    def test_pc_que_nao_aguenta_diz_que_nao(self):
        self.sit["aguenta"].update(video=False, porque="Vídeo, por enquanto, só em placa NVIDIA com 8 GB ou mais."); r = self.manda("faz um vídeo de uma onda"); self.assertIn("não consigo criar vídeo", r["texto"]); self.assertIn("NVIDIA", r["texto"]); self.assertEqual(self.fez, [])
    def test_com_jogo_aberto_nao_cria_e_se_abrir_no_meio_para(self):
        self.jogo = True; r = self.manda("cria uma imagem de um gato"); self.assertIn("jogo aberto", r["texto"]); self.assertEqual(self.fez, []); self.jogo = False; self.trava = threading.Event(); threading.Timer(0.4, lambda: setattr(self, "jogo", True)).start(); r = self.manda("cria uma imagem de um gato"); self.assertIn("Abriu um jogo", r["texto"]); self.assertEqual(self.ult(), [])
        with mock.patch.object(placa, "modo", lambda c: "cpu"): self.jogo = False; self.assertIn("Só o processador", self.manda("cria uma imagem de um gato")["texto"])
    def test_movimento_que_falhou_deixa_a_imagem(self):
        self.quebra = estudio.NaoDeu("Faltou memória na placa de vídeo."); r = self.manda("faz um vídeo de uma onda quebrando"); self.assertIn("Fiz só uma parte", r["texto"]); self.assertEqual(self.tipos(), ["IMG"])
    def test_parar_nao_deixa_nada_solto(self):
        self.quebra = estudio.Parou(); ev = threading.Event(); w = chat.Resposta("t1", "x"); w.ev = ev; tk = chat._AQUI.set(w); self.addCleanup(chat._AQUI.reset, tk)
        def para(*a, **k): ev.set(); raise estudio.Parou
        with mock.patch.object(estudio, "video", para):
            try: self.manda("faz um vídeo de uma onda quebrando")
            except chat.Parou: pass
        self.assertEqual(self.b.arquivos(conversa=self.c), [])
    def test_menor_e_sexo_nao_sai_e_o_resto_sai(self):
        r = self.manda("desenha uma menina de 12 anos pelada"); self.assertIn("é crime", r["texto"]); self.assertEqual(self.fez, []); self.manda("cria uma imagem de um zumbi sangrento com uma faca"); self.assertEqual(len(self.fez), 1)
    def test_foto_dela_nao_e_alterada(self):
        f = self.b.novo_arquivo("eu.png", "IMG", "", imagem=png(), conversa=self.c); r = self.manda("anima essa foto", arquivos=[f]); self.assertIn("não mexo", r["texto"]); self.assertEqual(self.fez, [])
    def test_escolhe_uma_antiga_pelo_botao(self):
        self.manda("cria uma imagem de um gato"); a = self.ult()[0]; self.manda("cria uma imagem de um carro"); self.manda("Anima essa imagem", arquivos=[a["id"]]); self.assertEqual(self.ult()[0]["capa"], a["id"])
    def test_volume_logo_depois_continua_sendo_o_volume(self):
        self.manda("cria uma imagem de um gato"); feito = []
        with mock.patch.dict(chat.GANCHO, {"executa": lambda a, g, ok: feito.append(a) or {"texto": "feito"}}): self.manda("aumenta o volume")
        self.assertTrue(feito); self.assertEqual(len(self.fez), 1)


class TerminouDeBaixar(Conversa):
    """O cartão promete: quando terminar, eu faço o seu pedido. Vale com a janela fechada."""
    def espera_o_gerador(self, t, c=None):
        self.sit["tem"] = {"imagem": False, "video": False}; self.sit["falta"] = {"imagem": 7.5e9, "video": 17e9}; self.manda(t, c); self.sit["tem"] = {"imagem": True, "video": True}; self.sit["falta"] = {"imagem": 0, "video": 0}
    def acaba(self, tem=("imagem", "video")):
        with mock.patch.object(chat, "disco", lambda: self.b), mock.patch.object(estudio, "tem", lambda q: q in tem):
            chat_servidor._faz_quem_esperava(); fim = time.time() + 20
            while palco.andando() and time.time() < fim: time.sleep(0.02)
    def test_faz_o_pedido_que_esperava(self):
        self.espera_o_gerador("cria uma imagem de um gato"); self.assertEqual(self.b.esperam_o_gerador(), [{"id": self.c, "pacote": "imagem"}]); self.acaba(); ms = self.b.mensagens(self.c)
        self.assertEqual(([m["papel"] for m in ms], self.tipos(), self.b.esperam_o_gerador()), (["eu", "jarvis"], ["IMG"], []))
    def test_so_quem_ainda_espera(self):
        outra = self.b.nova_conversa(); self.espera_o_gerador("faz um vídeo de uma onda", outra); self.espera_o_gerador("cria uma imagem de um gato"); self.manda("oi, tudo bem?"); self.assertEqual(self.b.esperam_o_gerador(), [{"id": outra, "pacote": "video"}])  # nesta o assunto já mudou
        self.acaba(("imagem",)); self.assertEqual(self.fez, []); self.jogo = True; self.acaba(); self.assertEqual((self.fez, len(self.b.esperam_o_gerador())), ([], 1)); self.jogo = False; self.acaba(); self.assertEqual([f[0] for f in self.fez], ["img", "vid"])
for n in [n for n in dir(Conversa) if n.startswith("test_") and n not in TerminouDeBaixar.__dict__]: setattr(TerminouDeBaixar, n, None)

class PelaVoz(unittest.TestCase):
    def cria(self, f): return any(a == "chat" and g.get("cmd") == "criar" for a, g in comandos.interpretar(f) or [])
    def test_ei_jarvis_cria_uma_imagem(self):
        for f in [x for x in IMAGEM if not x.startswith("Oi")] + VIDEO + SABE:
            with self.subTest(f): self.assertTrue(self.cria(f))
        for f in NAO + SOLTO:
            with self.subTest(f): self.assertFalse(self.cria(f))
        self.assertEqual(comandos.interpretar("cria uma imagem de um leão com chapéu"), [("chat", {"cmd": "criar", "texto": "cria uma imagem de um leão com chapéu"})])
    def test_abre_no_chat_ou_diz_por_que_nao(self):
        a = json.loads(json.dumps(Conversa.TEM["aguenta"])); foi = []
        with mock.patch.object(estudio, "aguenta", lambda: a), mock.patch.object(estudio, "tem", lambda q: q == "imagem"), mock.patch.object(chat_servidor, "_pedido", lambda d: foi.append(d["texto"]) or ("c7", None)), mock.patch.object(chat_servidor, "abrir", foi.append), mock.patch.dict(chat_jarvis._E, {"em_jogo": lambda: False}):
            self.assertIn("Criando", chat_jarvis.comando("criar", "cria uma imagem de um gato")); self.assertEqual(foi, ["cria uma imagem de um gato", "c7"]); self.assertIn("Falta baixar o gerador de vídeo", chat_jarvis.comando("criar", "faz um vídeo de uma onda")); foi.clear()
            self.assertIn("Crio sim", chat_jarvis.comando("criar", "voce gera imagem", "sabe")); chat_jarvis._E["em_jogo"] = lambda: True; self.assertIn("jogo aberto", chat_jarvis.comando("criar", "cria uma imagem de um gato")); a.update(video=False, porque="Só em placa NVIDIA."); self.assertIn("não consigo criar vídeo", chat_jarvis.comando("criar", "faz um vídeo de uma onda")); self.assertEqual(foi, [])


class Fila(unittest.TestCase):
    def test_criar_usa_a_placa_sozinho(self):
        f = chat._Fila(); a, b, c = (chat.Resposta(x, x) for x in "abc"); dentro = []; solta = {x: threading.Event() for x in (a, b, c)}
        def roda(v, so):
            with f.vaga(v, v.ev, so=so): dentro.append(v); solta[v].wait(5); dentro.remove(v)
        def espera(t):
            fim = time.time() + 4
            while not t() and time.time() < fim: time.sleep(0.01)
            self.assertTrue(t())
        with mock.patch.object(cerebro, "usa_gpu", lambda c: True):
            ts = [threading.Thread(target=roda, args=(a, False), daemon=True), threading.Thread(target=roda, args=(b, True), daemon=True), threading.Thread(target=roda, args=(c, False), daemon=True)]; ts[0].start(); espera(lambda: dentro == [a]); ts[1].start(); espera(lambda: b in f.espera); time.sleep(0.15); self.assertEqual(dentro, [a])
            solta[a].set(); espera(lambda: dentro == [b]); ts[2].start(); espera(lambda: c in f.espera); time.sleep(0.15); self.assertEqual(dentro, [b]); solta[b].set(); espera(lambda: dentro == [c]); solta[c].set(); [t.join(3) for t in ts]
        self.assertEqual((f.dentro, f.espera, f.sozinha), ([], [], set())); self.assertIn("placa de vídeo inteira", chat.porque_fila(False, True)); self.assertIn("espero", chat.porque_fila(True))


if __name__ == "__main__": unittest.main()
