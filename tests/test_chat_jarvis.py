"""Abrir o chat falando (dezenas de jeitos), o que NÃO é o chat, as ações com desfazer e o papo por voz entrando na lista."""
import pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import acoes, cerebro, chat, chat_jarvis as cj, notas, relogio
from comandos import interpretar

ABRIR = """abre o chat|abre o chat aí|abre aí o chat|abre o seu chat|abre o teu chat|abre o chat do Jarvis|abre a janela do chat|abre a janela de conversa|abre o bate-papo|abre o bate papo|abre nosso chat|Jarvis, abre o chat por favor|pode abrir o chat|mostra o chat|me mostra o chat|mostra as conversas|abre minhas conversas|abre as conversas antigas|mostra o histórico de conversas
abre as nossas conversas|chama o chat|puxa o chat|traz o chat|bota o chat na tela|coloca o chat na tela|quero abrir o chat|quero ver o chat|quero usar o chat|quero ir pro chat|vamos pro chat|bora pro chat|vai pro chat|entra no chat|entrar no chat|me leva pro chat|deixa eu ver o chat|cadê o chat|chat|o chat|chat do Jarvis|quero o chat|preciso do chat|abre a tela de conversa|inicia o chat|abre um chat
quero digitar|quero teclar com você|prefiro digitar|posso digitar?|vou digitar|quero falar por texto|quero conversar por texto|quero conversar com você por texto|vamos conversar por escrito|bora trocar ideia por texto|prefiro falar por escrito|quero falar com você digitando|dá pra conversar por texto?|quero conversar pelo chat""".replace("\n", "|").split("|")
RAPIDO = "abre o chat rápido|chat rápido|abre o chatinho|abre a janelinha do chat|abre a janelinha|pergunta rápida|quero fazer|mostra a janelinha do Jarvis".replace("quero fazer|", "").split("|")
MEMORIA = "abre a memória|mostra a sua memória|abre a tua memória|o que você sabe de mim?|o que você sabe sobre mim|mostra o que você sabe de mim|o que você já guardou sobre mim|o que você lembra de mim|quero ver a sua memória|mostra as memórias|abre as lembranças".split("|")
FECHAR = "fecha o chat|fechar o chat|pode fechar o chat|esconde o chat|tira o chat|fecha a janela do chat|minimiza o chat|encerra o chat|fecha o bate-papo|fecha o chat por favor".split("|")
GUARDAR = {"guarda na memória que eu detesto fila": "detesto fila", "guarda isso na memória: meu time é o Coritiba": "Coritiba", "salva na sua memória que eu prefiro andar a pé": "andar a pé", "anota na memória que minha prova é dia 30": "dia 30", "lembra que eu detesto coentro": "coentro", "memoriza que meu cachorro se chama Thor": "Thor", "lembra sempre que eu sou canhoto": "canhoto", "grava na memória que a gente viaja em julho": "julho"}
OUTROS = ("abre o chat do Discord|abre o ChatGPT|abre o chat gpt|abre o chat da Twitch|abre o WhatsApp|abre a conversa com o João|abre a conversa do João no Discord|manda no chat do Discord que eu cheguei|abre o Spotify|abre o Bloco de Notas|fecha o Chrome|quanto de memória tá usando?|como tá a memória RAM|limpa a memória|"
          "me lembra que eu tenho dentista amanhã às 9|me lembra de pagar a luz às 18 horas|anota que eu preciso comprar ração|o que eu anotei?|o que você sabe sobre buraco negro?|o que você sabe fazer?|quero falar com o João|escreve|abre o jogo|abre o gerenciador de tarefas").split("|")

VIVO = ("vamos conversar|Vamos conversar?|bora conversar|vamo conversar|quero conversar|quero conversar com você|queria conversar contigo|conversa comigo|converse comigo|conversa comigo um pouco|vamos bater um papo|bora bater um papo|quero bater um papo com você|vamos bater papo|bate um papo comigo|bora trocar uma ideia"
        "|vamos trocar uma ideia|quero trocar uma ideia com você|troca uma ideia comigo|vamos trocar ideia|bora papear|vamos papear|podemos conversar?|posso conversar com você?|dá pra conversar?|dá pra conversar com você?|a gente pode conversar?|que tal a gente conversar|tô a fim de conversar|preciso conversar|vem conversar comigo"
        "|vem bater um papo|vamos levar um papo|quero um bate-papo|quero uma conversa com você|modo conversa|ativa o modo conversa|liga o modo conversa|entra no modo conversa|entrar em modo conversa|coloca no modo conversa|bota no modo conversa|modo de conversa|modo bate-papo|modo papo|ativar modo conversação|vai pro modo conversa"
        "|modo conversa ligado|conversa ao vivo|abre a conversa ao vivo|liga a conversa ao vivo|inicia a conversa ao vivo|começa a conversa ao vivo|ativa a conversa ao vivo|quero a conversa ao vivo|quero conversar ao vivo|vamos conversar ao vivo|bora conversar ao vivo|modo conversa ao vivo|bate-papo ao vivo|abre o bate-papo ao vivo"
        "|chat por voz|abre o chat por voz|liga o chat de voz|chat ao vivo|conversa por voz|quero conversar por voz|quero conversar falando|conversar|bater papo|trocar uma ideia|quero falar com você|preciso falar com você|vamos falar ao vivo|quero falar com você ao vivo|fala comigo ao vivo|fica me ouvindo|fica me escutando"
        "|continua me ouvindo|fica me ouvindo sem parar|me ouve sem parar|me escuta direto|pode ligar a conversa ao vivo|pode abrir a conversa ao vivo por favor|liga aí a conversa ao vivo|Jarvis, vamos conversar um pouco|vamos conversar mano|cara, vamos conversar|vamos conversar agora|então vamos conversar|bora ficar conversando").split("|")
VIVO_CODE = ("vamos conversar no code|bora conversar no code|quero conversar no Code|conversa ao vivo no code|liga a conversa ao vivo no code|abre a conversa ao vivo no code|modo conversa no code|ativa o modo conversa no code|vamos programar conversando|bora programar falando|quero programar por voz|vamos codar por voz|bora codar ao vivo"
        "|vamos trabalhar no projeto conversando|quero mexer no site falando|vamos conversar aqui no code|bate um papo comigo no code|conversa ao vivo do code").split("|")
VIVO += ("Vamos tocar uma ideia.|Vamos tocar ideia.|Quero tocar uma ideia com você.|Tocar uma ideia.|Baixe um papo comigo.|Boa conversar ao vivo.|Quero a conversar ao vivo.|Vai para o modo conversa.|Coloque no modo convete.|Modo converse ao vivo.|Conversa com vós.|Quero conversar por vós."
         "|Quer falar com você?|Precis falar com você.|Abri o bate-papo vivo.|Tchete ao vivo.|Pode ligar a convete ao vivo.|Quer uma conversa com você.|Entrar em modo converso.|Liga o chete de voz.").split("|")  # do jeito que o ouvido escreveu, com três vozes de teste
VIVO_CODE += "Quero conversar no Coach.|Bora acodar ao vivo.|Bora conversar no Kude.|Ativa o modo conversa no CUD.".split("|")
NAO_VIVO = ("vamos tocar uma música|toca ideia|toca Ideias Trocadas|quer falar com a Ana|quer conversar com a Ana|quer uma pizza|quero falar com a Ana ao vivo|preciso falar com o João|procura um coach|boa noite|boa|bola|bola ao vivo|jogo ao vivo|coloca o jogo ao vivo|quero ver o jogo ao vivo|baixa o papo|modo avião|vai para o modo jogo|toca uma música ao vivo|toca Legião Urbana ao vivo|vamos conversar sobre futebol|vamos conversar amanhã|quero conversar com a Ana|quero conversar com a Ana no Discord|abre a conversa com o João|abre a conversa do João no Discord|manda mensagem pra Ana vamos conversar|manda no discord pro João bora conversar|toca vamos conversar|toca a música vamos conversar|quero falar com o João"
        "|quero falar com a minha mãe|fala comigo|liga pro João|liga a música|liga o microfone do discord|fala mais alto|fecha a conversa|quero ouvir música|abre o jogo|modo jogo|modo valorant|fala pro João que vamos conversar depois|me lembra de conversar com o chefe às 18 horas|anota que eu preciso conversar com a Ana"
        "|pesquisa como conversar melhor|a gente conversou ontem?|o que a gente conversou?|quem inventou a conversa ao vivo?|traduz vamos conversar|troca de música|troca a música|como conversar com cliente|tira do mudo|para de me ouvir|para de ouvir|quero programar um lembrete|vamos programar um despertador pras 7").split("|")
REMOTO = ("abre o acesso remoto|acesso remoto|abre o acesso remoto do jarvis|abre aí o acesso remoto|mostra o acesso remoto|liga o acesso remoto|ativa o acesso remoto|desliga o acesso remoto|desativa o acesso remoto|quero ver o acesso remoto|quero abrir o acesso remoto|cadê o acesso remoto|entra no acesso remoto|vai pro acesso remoto"
          "|abre a tela do acesso remoto|abre a página de acesso remoto|abre a parte do acesso remoto|como funciona o acesso remoto|como eu uso o acesso remoto|como ligo o acesso remoto|configura o acesso remoto|configurar acesso remoto|quero o acesso remoto|abre o acesso à distância|abre o acesso pelo celular|abre o controle remoto do chat|controle remoto do jarvis|abre o chat no celular"
          "|abre o chat no meu celular|quero usar o chat no celular|quero usar o jarvis no celular|quero usar o chat pelo celular|quero te usar no celular|queria usar você no celular|como eu uso o chat no celular|como uso o jarvis pelo celular|como abro o chat no celular|como acesso o chat pelo celular|como que eu entro no chat pelo celular|como faço pra usar o jarvis no celular|dá pra usar o chat no celular|dá pra usar o jarvis de longe"
          "|posso usar o chat de outro computador|tem como usar o chat no celular|quero acessar o jarvis de longe|quero acessar o chat fora de casa|quero falar com você pelo celular|quero entrar pelo celular|quero conversar com você de longe|quero usar o code no celular|quero acessar o chat pela internet|como acesso o chat pelo site|quero usar o chat em outro computador|conecta meu celular no jarvis|conecta o celular com você|conecta o celular no chat"
          "|liga meu celular no chat|vincula meu celular ao jarvis|adiciona meu celular no jarvis|libera o celular pra usar o chat|permite outro aparelho no chat|mostra o QR code|mostra o QR|abre o QR code do celular|mostra o QR do acesso remoto|me mostra o QR code pra entrar no chat|quero ver o QR code|abre o QR code do chat|abre o jarvis no celular|abre o jarvis no meu tablet"
          "|abre o acesso remoto por favor|agora abre o acesso remoto|pode abrir o acesso remoto|me mostra o acesso remoto aí|abre o acesso remoto pra mim").split("|")
NAO_REMOTO = ("abre o chat|abre a área de trabalho remota|abre a conexão de área de trabalho remota|abre o AnyDesk|abre o TeamViewer|liga o controle remoto|cadê o controle remoto|liga pro meu celular|liga o celular|conecta o bluetooth|conecta meu fone no bluetooth|manda mensagem pelo celular|abre o WhatsApp no celular|abre o navegador"
          "|abre o computador|abre o YouTube no celular|quero ver um vídeo no celular|quanto custa um celular|pesquisa acesso remoto no windows|o que é acesso remoto|procura um celular bom|me lembra de carregar o celular às 18 horas|quero usar o code|vamos conversar|fala comigo|abre o meu computador|desliga o computador|liga o computador"
          "|quero falar com você|quero conversar com você|toca controle remoto|anota que preciso trocar de celular|abre o code|abre as configurações|abre a conta|quero ver o jogo no celular|abre o jogo|gera um QR code|faz um QR code do meu site|quero usar o computador|quero mexer no computador|abre o site"
          "|abre o navegador no outro lugar|quero abrir o chrome no notebook").split("|")

def _cmd(f): r = interpretar(f, None); return r[0][1].get("cmd") if r and r[0][0] == "chat" else None

class Falas(unittest.TestCase):
    def test_volta_com_a_janela_aberta(self):
        """Atualizou com o chat aberto: a janela ficava falando sozinha."""
        import pathlib, chat_servidor as cs, time
        for aberta, ja_usou, n in ((5, True, 1), (0, True, 0), (5, False, 0)):
            d = pathlib.Path(tempfile.mkdtemp()); (d / "chat").mkdir()
            if ja_usou: (d / "chat" / "porta.json").write_text("{}")
            with mock.patch.object(cs, "janela", return_value=aberta), mock.patch.object(cs, "ligar") as l, mock.patch.object(chat, "iniciar"), mock.patch.dict(chat.GANCHO), mock.patch.dict(cj._E), mock.patch.object(cj, "CFG", {}), mock.patch.object(cerebro, "AO_LEMBRAR", [None]):
                cj.ligar({}, d, lambda: False, None); fim = time.time() + 1
                while time.time() < fim and l.call_count < max(n, 1): time.sleep(0.02)
                self.assertEqual(l.call_count, n, (aberta, ja_usou))
    def test_hora_escrita(self):
        with mock.patch.object(cj, "datetime") as d:
            for h, m, s in ((17, 6, "São 17h06."), (1, 0, "É 1h00."), (0, 5, "São 0h05.")): d.datetime.now.return_value = mock.Mock(hour=h, minute=m); self.assertEqual(cj.executa("hora", {})["texto"], s)
    def test_dezenas_de_jeitos(self):
        for cmd, fs in (("abrir", ABRIR), ("rapido", RAPIDO), ("memoria", MEMORIA), ("fechar", FECHAR)):
            for f in fs:
                with self.subTest(f): self.assertEqual(_cmd(f), cmd, interpretar(f, None))
        self.assertGreater(len(ABRIR), 50)
    def test_acesso_remoto_de_dezenas_de_jeitos(self):
        for f in REMOTO:
            with self.subTest(f): self.assertEqual(interpretar(f, None), [("chat", {"cmd": "remoto"})])
        for f in NAO_REMOTO:
            with self.subTest(f): self.assertNotEqual(_cmd(f), "remoto")
        self.assertGreater(len(REMOTO), 70)
    def test_acesso_remoto_abre_a_pagina_dele(self):
        import chat_servidor as cs
        with mock.patch.object(cs, "abrir", return_value="") as a: cj.comando("remoto"); a.assert_called_once_with("remoto")
        self.assertIn("botão Acesso remoto", cj.executa("chat", {"cmd": "remoto"})["texto"])
        with mock.patch.object(cs, "de_longe", return_value="a" * 8): self.assertIn("Você já está usando", cj.executa("chat", {"cmd": "remoto"})["texto"])
    def test_guardar_na_memoria(self):
        for f, tem in GUARDAR.items():
            with self.subTest(f): self.assertEqual(_cmd(f), "guardar", interpretar(f, None)); self.assertIn(tem.lower(), interpretar(f, None)[0][1]["texto"].lower())
    def test_vamos_conversar_de_dezenas_de_jeitos(self):
        for onde, fs in (("", VIVO), ("code", VIVO_CODE)):
            for f in fs:
                with self.subTest(f): self.assertEqual(interpretar(f, None), [("chat", {"cmd": "vivo", "onde": onde})])
        for f in NAO_VIVO:
            with self.subTest(f): self.assertNotEqual(_cmd(f), "vivo", interpretar(f, None))
        self.assertGreater(len(VIVO), 80)
    def test_o_que_nao_e_o_chat(self):
        for f in OUTROS:
            with self.subTest(f): self.assertIsNone(_cmd(f), interpretar(f, None))

class Fazer(unittest.TestCase):
    def setUp(self):
        self.p = [mock.patch.object(relogio, "_ARQ", [None]), mock.patch.object(relogio, "AVISOS", []), mock.patch.object(notas, "ARQ", [None]), mock.patch.object(notas, "_MEM", {"notas": [], "apagadas": []})]; [p.start() for p in self.p]; acoes.CFG = {"confirmar_desligar": True}
    def tearDown(self): [p.stop() for p in self.p]
    def test_lembrete_e_nota_com_desfazer(self):
        r = cj.executa("relogio", interpretar("me lembra amanhã às 9 de comprar a passagem", None)[0][1]); self.assertEqual(len(relogio.AVISOS), 1); self.assertIn("Lembrete", r["cartao"]["titulo"]); self.assertTrue(cj.executa("_desfaz", r["cartao"]["desfaz"])["ok"]); self.assertEqual(relogio.AVISOS, []); self.assertFalse(cj.executa("_desfaz", r["cartao"]["desfaz"])["ok"])
        r = cj.executa("nota", {"cmd": "anotar", "texto": "ração"}); cj.executa("nota", {"cmd": "anotar", "texto": "leite"}); self.assertTrue(cj.executa("_desfaz", r["cartao"]["desfaz"])["ok"]); self.assertEqual([n["texto"] for n in notas._dados()["notas"]], ["Leite"])
    def test_perigoso_pergunta_e_nao_faz(self):
        fez = []
        with mock.patch.dict(acoes.FUNCOES, {k: (lambda k: lambda **a: fez.append(k) or "ok")(k) for k in ("desligar", "reiniciar", "esvaziar_lixeira", "fechar", "powershell", "tecla")}):
            for a, g in (("desligar", {}), ("reiniciar", {}), ("esvaziar_lixeira", {}), ("fechar", {"nome": "x", "forcar": True}), ("powershell", {"comando": "del x"}), ("tecla", {"combo": "alt+f4"})): self.assertIn("pergunta", cj.executa(a, g), a)
            self.assertEqual(fez, []); cj.executa("desligar", {}, True); self.assertEqual(fez, ["desligar"])
    def test_erro_nao_vira_feito(self):
        with mock.patch.dict(acoes.FUNCOES, {"volume": lambda **a: 1 / 0}): self.assertIn("não fiz", cj.executa("volume", {})["texto"])
    def test_com_jogo_nao_abre(self):
        with mock.patch.dict(cj._E, {"em_jogo": lambda: True}), mock.patch("subprocess.Popen") as p: self.assertEqual(cj.comando("abrir"), cj.JOGO); self.assertEqual(cj.comando("rapido"), cj.JOGO); self.assertEqual(cj.rapido(), cj.JOGO); p.assert_not_called()
    def test_vamos_conversar_abre_a_janela_e_manda_ligar(self):
        """A voz só pede: quem liga é a página, no próximo pulso, uma vez só, e nunca muito depois."""
        import chat_servidor as cs, time
        with mock.patch.dict(chat.GANCHO, {"viva": {"abre": 1}}), mock.patch.dict(cj._E, {"em_jogo": lambda: False}), mock.patch.dict(cs._E, {"vivo": None}), mock.patch.object(cs, "abrir") as ab, mock.patch.object(cs.palco, "andando", return_value=[]), mock.patch.object(cs, "_onde", return_value=""), mock.patch.object(chat, "disco"):
            self.assertIn("é só falar", cj.comando("vivo")); ab.assert_called_once(); self.assertEqual([cs._pulso({})["vivo"] for _ in range(2)], ["aqui", None])
            cj.comando("vivo", "", "code"); self.assertEqual(cs._pulso({})["vivo"], "code"); cj.comando("vivo"); cs._E["vivo"] = (cs._E["vivo"][0], time.time() - 41); self.assertIsNone(cs._pulso({})["vivo"])  # a janela só abriu bem depois: não liga o microfone de surpresa
            ab.reset_mock(); r = cj.executa("chat", {"cmd": "vivo", "onde": ""}); ab.assert_not_called(); self.assertIn("é só falar", r["texto"]); self.assertEqual(cs._pulso({})["vivo"], "aqui")
            with mock.patch("conversa_voz.AGORA", [object()]): self.assertIn("Já estamos", cj.executa("chat", {"cmd": "vivo"})["texto"])
            ab.reset_mock(); cj._E["em_jogo"] = lambda: True; self.assertEqual(cj.comando("vivo"), cj.JOGO); cj._E["em_jogo"] = lambda: False; chat.GANCHO["viva"] = None; self.assertIn("microfone", cj.comando("vivo")); ab.assert_not_called(); self.assertIsNone(cs._pulso({})["vivo"])
    def test_escrito_no_chat_vamos_conversar_e_so_papo(self):
        a = {"cmd": "vivo", "onde": ""}
        for f in ("vamos conversar", "conversa comigo", "bora trocar uma ideia"): self.assertTrue(chat._so_parece(f, "chat", a), f)
        for f in ("liga a conversa ao vivo", "modo conversa", "conversa por voz"): self.assertFalse(chat._so_parece(f, "chat", a), f)
    def test_guardar_por_voz(self):
        d = pathlib.Path(tempfile.mkdtemp())
        with mock.patch.object(chat, "_PASTA", [d]), mock.patch.object(chat, "DISCO", [None]), mock.patch.object(cj, "CFG", {}):
            self.assertIn("Guardei", cj.comando("guardar", "eu detesto fila")); self.assertIn("Não guardo", cj.comando("guardar", "minha senha é abc")); self.assertIn("Guardar o quê", cj.comando("guardar", "")); self.assertEqual([m["texto"] for m in chat.disco().memorias()], ["Você detesta fila"]); chat.disco().fecha()
    def test_papo_por_voz_avisa_o_chat_e_nunca_quebra_a_voz(self):
        with mock.patch.object(cerebro, "AO_LEMBRAR", [mock.Mock(side_effect=OSError)]), mock.patch.object(cerebro, "PAPO", []): cerebro.lembra("oi", "opa"); cerebro.AO_LEMBRAR[0].assert_called_once_with("oi", "opa"); self.assertEqual(cerebro.PAPO, [("oi", "opa")])
    def test_teclas_do_atalho(self):
        v = acoes.vks; self.assertEqual(cj._mods("ctrl+alt+j", v), (3, ord("J"))); self.assertEqual(cj._mods("win+shift+f8", v)[0], 12)
        for ruim in ("", "j", "ctrl", "ctrl+j+k", "ctrl+xyz", None): self.assertIsNone(cj._mods(ruim, v), ruim)

if __name__ == "__main__": unittest.main()
