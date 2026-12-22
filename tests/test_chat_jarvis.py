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
          "me lembra que eu tenho dentista amanhã às 9|me lembra de pagar a luz às 18 horas|anota que eu preciso comprar ração|o que eu anotei?|o que você sabe sobre buraco negro?|o que você sabe fazer?|conversa comigo|vamos conversar|quero falar com o João|escreve|abre o jogo|abre o gerenciador de tarefas").split("|")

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
    def test_guardar_na_memoria(self):
        for f, tem in GUARDAR.items():
            with self.subTest(f): self.assertEqual(_cmd(f), "guardar", interpretar(f, None)); self.assertIn(tem.lower(), interpretar(f, None)[0][1]["texto"].lower())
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
    def test_guardar_por_voz(self):
        d = pathlib.Path(tempfile.mkdtemp())
        with mock.patch.object(chat, "_PASTA", [d]), mock.patch.object(chat, "DISCO", [None]), mock.patch.object(cj, "CFG", {}):
            self.assertIn("Guardei", cj.comando("guardar", "eu detesto fila")); self.assertIn("Não guardo", cj.comando("guardar", "minha senha é abc")); self.assertIn("Guardar o quê", cj.comando("guardar", "")); self.assertEqual([m["texto"] for m in chat.disco().memorias()], ["Você disse: eu detesto fila"]); chat.disco().fecha()
    def test_papo_por_voz_avisa_o_chat_e_nunca_quebra_a_voz(self):
        with mock.patch.object(cerebro, "AO_LEMBRAR", [mock.Mock(side_effect=OSError)]), mock.patch.object(cerebro, "PAPO", []): cerebro.lembra("oi", "opa"); cerebro.AO_LEMBRAR[0].assert_called_once_with("oi", "opa"); self.assertEqual(cerebro.PAPO, [("oi", "opa")])
    def test_teclas_do_atalho(self):
        v = acoes.vks; self.assertEqual(cj._mods("ctrl+alt+j", v), (3, ord("J"))); self.assertEqual(cj._mods("win+shift+f8", v)[0], 12)
        for ruim in ("", "j", "ctrl", "ctrl+j+k", "ctrl+xyz", None): self.assertIsNone(cj._mods(ruim, v), ruim)

if __name__ == "__main__": unittest.main()
