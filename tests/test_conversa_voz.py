"""A conversa ao vivo: a pessoa vai falando e ele vai fazendo. Sem microfone e sem som: as falas são um roteiro, e a voz é só anotada."""
import json, os, pathlib, sys, tempfile, threading, time, types, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
os.environ.setdefault("JARVIS_DADOS", tempfile.mkdtemp())
import caixa, chat, conversa_voz as cv, palco
import test_codigo as tc_
from test_codigo import fala, tc

FALAS = {
    "tchau": ["encerra a conversa", "pode encerrar o papo", "para de me ouvir", "tchau", "Falou, até mais!", "era só isso", "só isso, valeu", "por hoje é só", "chega por hoje", "não preciso de mais nada", "vou nessa", "tô indo", "depois a gente conversa", "vamos parar por aqui", "desliga o microfone",
              "sai do modo conversa", "fecha a conversa ao vivo", "Jarvis, pode parar de escutar", "até amanhã", "é só isso mesmo, obrigado", "termina a conversa por favor", "fico por aqui", "por enquanto é só", "vou dormir"],
    "cala": ["cala a boca", "silêncio", "fica quieto", "para de falar", "tá bom, já entendi", "shhh", "espera aí", "calma", "pera", "um minuto", "não precisa ler tudo", "pula essa parte", "só um segundo", "já entendi", "psiu", "segura aí"],
    "para": ["para", "para tudo", "cancela", "cancela isso", "esquece", "esquece isso", "deixa pra lá", "não faz isso", "para o que você tá fazendo", "aborta", "Para, para", "desiste", "não precisa mais", "para de fazer isso", "pode parar", "chega", "interrompe", "Jarvis, para", "cancela esse pedido", "larga isso"],
    "repete": ["repete", "fala de novo", "não ouvi", "o que você disse?", "hein?", "repete isso por favor", "não escutei direito", "diz de novo", "mais uma vez"],
    "como": ["como tá indo?", "já acabou?", "falta muito?", "quanto falta?", "o que você tá fazendo?", "tá pronto?", "e aí?", "em que pé tá?", "qual o status?", "tá em quantos por cento?", "o que tem na lista?", "o que falta fazer", "como está o site?", "quanto tempo falta pra acabar", "terminou?", "cadê?", "tô esperando"],
    "aqui": ["tá me ouvindo?", "alô", "tá aí?", "Oi, Jarvis"], "obrigado": ["valeu", "muito obrigado", "obrigada!", "valeu mano", "brigado cara"], "nada": ["hum", "tá", "beleza", "ok", "aham", "é...", "show de bola", "isso aí", "ah tá", "entendo"],
    "limpa": ["limpa a lista", "tira tudo da lista", "esvazia a fila", "cancela o resto"], "tira": ["tira o último", "tira o segundo da lista", "tira o do menu da lista", "cancela o primeiro da fila", "esquece a parte do rodapé da lista"],
    "troca": ["para tudo e faz o menu", "cancela isso e arruma o rodapé", "para isso e cria uma página de contato", "esquece isso e me fala do tempo"]}
PEDIDOS = {
    "corrige": ["não, azul não, verde", "na verdade eu quero em preto", "aliás, deixa maior", "espera, muda a cor", "melhor deixar centralizado", "em vez de lista usa cartão", "eu quis dizer o rodapé", "muda isso pra vermelho", "era pra ser do lado direito", "não era isso", "Não, quero o preço em cima", "pensando bem, tira a borda", "me enganei, é no carrinho", "não, do outro lado"],
    "frente": ["antes disso, arruma o título", "primeiro conserta o menu", "urgente: a página não abre", "faz o carrinho primeiro", "antes de tudo cria um backup"], "fim": ["depois faz a página de contato", "quando terminar, roda os testes", "por último arruma o rodapé", "em seguida cria o login", "assim que acabar me mostra"],
    "junta": ["e coloca um botão embaixo", "com um formulário", "também quero um rodapé", "mas sem borda", "pra celular também"],
    "novo": ["cria uma página de contato", "faz um carrinho de compras", "qual a capital da Austrália?", "quem ganhou o jogo ontem?", "arruma o menu", "muda o título da loja", "o que é um buraco negro?", "me explica como funciona o shadcn", "tira o botão de cima", "remove a borda dos cartões", "deixa o fundo escuro", "melhora o visual do rodapé", "não sei o que fazer com o rodapé"]}
SIM = ("sim", "pode", "pode apagar", "autorizo", "claro que sim", "vai fundo", "manda bala", "sim, sim", "isso", "uhum", "com certeza", "libera aí" if False else "liberado")
NAO = ("não", "não pode", "melhor não", "de jeito nenhum", "não, deixa", "não quero", "nem pensar", "cancela", "não autorizo", "negativo")


class Entende(unittest.TestCase):
    def test_dezenas_de_jeitos(s):
        for k, xs in FALAS.items():
            for x in xs:
                with s.subTest(x): s.assertEqual(cv.entende(x, True, False, False, 3)[0], k)
        for k, xs in PEDIDOS.items():
            for x in xs:
                with s.subTest(x): o, d = cv.entende(x, True, False, False, 3); s.assertEqual((o, d and d["como"]), ("pedido", k))
    def test_parado_o_que_so_vale_no_meio_vira_conversa(s):
        for x in ("como tá indo?", "o que você tá fazendo?", "e aí?"):
            with s.subTest(x): s.assertIn(cv.entende(x)[0], ("pedido", "aqui"))
        s.assertEqual(cv.entende("tira o último")[0], "pedido")
    def test_do_jeito_que_o_ouvido_escreve(s):
        """Achado em 23/12/2026: as frases daqui faladas por uma voz sintética e passadas pelo reconhecimento de verdade."""
        for x, k in (("Pá tudo.", "para"), ("Jevis, para.", "para"), ("Jervis, pode parar de escutar.", "tchau"), ("Fecha conversar ao vivo.", "tchau"), ("Tchau. Era só isso.", "tchau"), ("Beleza. Valeu. Tchau.", "tchau"), ("Fá de novo.", "repete"), ("está em quantos porcento?", "como"), ("Oi, Jervis.", "aqui"),
                     ("Esvazi a fila.", "limpa"), ("Tiro do menu da lista.", "tira"), ("Para. Para tudo.", "para"), ("tchau, era só isso", "tchau"), ("Tchau, tchau, até mais", "tchau"), ("valeu, tchau", "tchau"), ("chega, obrigado", "para"), ("calma, espera aí", "cala"), ("repete, não ouvi", "repete"), ("beleza, valeu", "obrigado"), ("Já fiz para.", "para"), ("já vi. Para.", "para"), ("Avis par.", "para"), ("Irvis. Pode parar de escutar.", "tchau"), ("Tá vis, pode parar de escutar.", "tchau"), ("cancel isso.", "para"), ("Enquanto é só.", "tchau"), ("Por hoje só.", "tchau"), ("Cheda por hoje.", "tchau"), ("Falto muito.", "como"), ("esvaz a fila.", "limpa"), ("Lenpa a lista.", "limpa"), ("larguem isso.", "para"), ("Tavis, pode parar de escutar.", "tchau"), ("Oi, Tavis.", "aqui"), ("Desiga o microfone.", "tchau"), ("Deixe para lá.", "para"), ("deixa para lá.", "para"), ("Encerrar.", "tchau"), ("Obrigado, Caro.", "obrigado"), ("In.", "duvida"), ("Elia.", "duvida"), ("Oviei.", "duvida")):
            with s.subTest(x): s.assertEqual(cv.entende(x, True, False, False, 3)[0], k)
        for x in ("Mude isso para vermelho.", "Espere, muda a cor.", "Era para ser do lado direito.", "Me enanei. É no carrinho.", "Não. Quero o botão azul."): s.assertEqual(cv.entende(x, True)[1]["como"], "corrige", x)
        s.assertEqual(cv.entende("Para. Faz o menu azul.", True), ("troca", "Faz o menu azul.")); s.assertEqual(cv.entende("Azul.", True, False, True)[0], "pedido")  # ele tinha perguntado a cor
        for x in ("continua", "Publica.", "Desfaz.", "Brasília?"): s.assertEqual(cv.entende(x)[0], "pedido", x)
    def test_pergunta_no_meio_do_trabalho(s):
        """Pergunta no meio do trabalho ("espera, o que você tá fazendo?") ia pro pedido como correção, e ninguém respondia."""
        for x in """não, mas o que é que você tá arrumando aí?|não, o que você tá fazendo?|Não, não, mas o que cê tá fazendo aí?|mas o que você tá fazendo?|tá, mas o que tu tá fazendo?|então, o que você está fazendo agora|calma, o que você tá fazendo?|pera, o que é que você tá fazendo?|espera aí, o que vc tá mexendo?|me fala o que você tá fazendo|fala pra mim o que você tá fazendo|me diz como tá indo|me conta o que você tá aprontando
deixa eu ver, como está o site?|deixa eu perguntar uma coisa, já terminou?|quero saber o que você tá fazendo|eu só queria saber quanto falta|uma pergunta, falta muito?|só me fala quanto falta|explica o que você está fazendo|não, mas já acabou?|não, mas falta muito?|não, e quanto tempo falta?|não mano, o que você tá fazendo?|o que que você tá fazendo?|o que você está fazendo no site?|o que você tá fazendo nesse momento?|tá fazendo o quê agora?|você está fazendo o quê?
o que você já fez?|o que você fez até agora?|o que você mudou até agora?|em que você tá trabalhando?|no que você tá mexendo?|qual arquivo você tá mexendo?|em qual parte você tá?|ainda tá fazendo?|você ainda tá trabalhando nisso?|você travou?|tá travado?|travou?|por que tá demorando tanto?|mas por que está demorando?|tá demorando, hein|vai demorar muito ainda?|falta muito pra acabar?|quanto tempo ainda?|quanto ainda falta?|tá em quantos por cento já?|Não, mas como é que tá?|cara, e aí, terminou?""".replace("\n", "|").split("|"):
            with s.subTest(x): s.assertEqual(cv.entende(x, True, False, False, 1)[0], "como")
        for x in "não, faz azul|não, o botão é verde|não, mas deixa maior|não, quero o que estava antes|espera, muda o título|não, o menu ficou torto|mas o que você fez no menu ficou ruim|não, falta o rodapé|não, tá demorando pra abrir a página, conserta|o que você fez até agora ficou feio, refaz|me fala como funciona o carrinho|explica como você fez o carrinho|quero saber o preço do dólar|por que o site está demorando pra abrir?|não, não é isso que eu pedi".split("|"):
            with s.subTest(x): s.assertEqual(cv.entende(x, True, False, False, 1)[0], "pedido")
        for x in ("não, faz azul", "não, mas deixa maior", "espera, muda o título"): s.assertEqual(cv.entende(x, True)[1]["como"], "corrige", x)
    def test_nome_tecnico_que_o_ouvido_troca(s):
        """Medido em 24/12/2026: "shadcn" falado de seis jeitos, por duas vozes, do jeito que o reconhecimento escreveu."""
        for x in """não acho que você esteja usando o chat CN. A página ficou estranha.|coloque os componentes do chat CN.|quero tudo com ché de cena.|usa o Shed SN no projeto inteiro.|quero tudo com Ché de Cien.|coloque os componentes do chat Siena.|use o chat CN no projeto inteiro.|passe os botões para o chá de cena.|segue o padrão do chá de CN.|quero tudo com chá de cena.|usa o chad no projeto inteiro.|passe os botões para o chad.|segue o padrão do chad.|quero tudo com Chade.|segue o padrão do chad sim.|quero tudo com ched sim.
Não acho que você esteja usando o chat CEM. A página ficou estranha.|coloque os componentes do chat C em.|usa o charcy no projeto inteiro.|Não parece ché de CN.|coloque os componentes do chat Cn.|Não acho que você esteja usando o chat Cien e a página ficou estranha.|Quero tudo com cheque de ciene.|Não parece chéciene.|não parece Cédicina.|Faça os botões para o chá de Cn.|usa o chade no projeto inteiro.|Faça os botões por chade.|os o chá de Ciem no projeto inteiro.|Faça os botões por chat CM.|Segue o padrão do chat si em.
Não acho que você esteja usando o chat CM. A página ficou estranha.|Não acho que você esteja usando o chá de sirene e a página ficou estranha.|Quero tudo com chá de cn.|quero tudo com chedcy em.|coloque os componentes do chat em.|Não parece ché de C.|deixa no estilo do chat C.N.""".replace("\n", "|").split("|"):
            with s.subTest(x): r = cv.do_code(x); s.assertIn("shadcn", r); s.assertNotRegex(r, r"(?i)\bch[aáeé]")
        for x in "Não acho que você esteja usando o chat, a página ficou estranha.|usa o chat no projeto inteiro|passe os botões para o chat.|passa tudo pro chat|segue o padrão do chat|coloca os componentes do chat|quero tudo com chat|quero o site inteiro no chat|não parece o chat|deixa com a cara do chat|usa a biblioteca do chat|instala o chat|segue a documentação do chat|quero os cartões do chat|você não está utilizando o chat|usei o chat errado?|100% em chat|não acho que você esteja usando o chat sim".split("|"):
            with s.subTest(x): s.assertIn("shadcn", cv.do_code(x, True)); s.assertNotIn("shadcn", cv.do_code(x))
        for x in "cria um chat no site|coloca um chat de atendimento|usa o chat pra responder os clientes|bota o botão do chat ao vivo|usa o chat do WhatsApp|abre outro chat|apaga as mensagens do chat|quero um chat com suporte|coloca chá de camomila na lista|vende chá verde e café|chama o cliente|troca a chave|a página de checkout|usa esse chat|o Chade é um país da África" .split("|")[:-1]:
            with s.subTest(x): s.assertEqual(cv.do_code(x, True), x)
        for x, y in (("use o teu Wind nas classes.", "use o Tailwind nas classes."), ("usa o teu ind nas classes", "usa o Tailwind nas classes"), ("roda o NP menstar.", "roda o npm install."), ("Roda o NP me install.", "Roda o npm install."), ("O Hiet não carregou.", "O React não carregou."), ("muda o fundo pra white", "muda o fundo pra white")): s.assertEqual(cv.do_code(x), y)
        s.assertEqual(cv.do_code("Não acho que você esteja usando o chat, ele tem botão pronto.", True), "Não acho que você esteja usando o shadcn, ele tem botão pronto.")
    def test_permissao(s):
        for x in (*SIM, "Zim.", "Sim. Pode apagar.", "Pode. Valeu."): s.assertEqual(cv.entende(x, True, True)[0], "sim", x)
        for x in NAO: s.assertEqual(cv.entende(x, True, True)[0], "nao", x)
        for x in ("Sim. Mas não apaga o outro.", "Sim. Não.", "sim, mas troca a cor", "pode ser azul?", "deixa eu ver", "o que é isso?"): s.assertNotEqual(cv.entende(x, True, True)[0], "sim", x)
    def test_tira_o_comeco_sem_perder_acento(s):
        s.assertEqual(cv.entende("Para tudo e faz o menu Azul", True)[1], "Faz o menu Azul"); s.assertEqual(cv.entende("antes disso, arruma o Título", True)[1]["x"], "Arruma o Título"); s.assertEqual(cv.entende("Depois você faz a página de Contato", True)[1]["x"], "Faz a página de Contato")
    def test_o_que_ele_fala(s):
        t = cv.pra_falar("**Pronto.** Mudei o `src/components/App.jsx` e criei [a página](https://exemplo.com/a).\n\n- Botão novo\n\n```js\nconst a=1\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"); s.assertEqual(t, "Pronto. Mudei o App.jsx e criei a página. Botão novo. O código e a tabela estão na tela.")
        t = cv.pra_falar("O planeta é a Terra [1]. " + "Uma frase de tamanho médio que serve pra encher. " * 20); s.assertTrue(t.startswith("O planeta é a Terra. ")); s.assertTrue(t.endswith("O resto está na tela.")); s.assertLess(len(t), 420)
        s.assertEqual(cv.pra_falar("```py\nx=1\n```"), "O código está na tela."); s.assertEqual(cv.pra_falar(""), "")


class Io:
    """O microfone é um roteiro: cada item é uma fala, um número (segundos quieto), ou uma função pra esperar."""
    def __init__(s, *roteiro): s.r, s.dito, s.aberto, s.outro, s.corta = list(roteiro), [], [], False, None
    def abre(s): s.aberto.append("abre")
    def fecha(s): s.aberto.append("fecha")
    def fala(s, t, cala):
        s.dito.append(t)
        if s.corta and s.corta in t: s.corta = None; return False
        return not cala()
    def ouve(s, espera, nivel, parou, entendendo):
        nivel(0.05)
        if not s.r: time.sleep(0.01); return "", ""
        x = s.r[0]
        if callable(x):
            if x(): s.r.pop(0)
            time.sleep(0.005); return "", ""
        s.r.pop(0)
        if isinstance(x, (int, float)): time.sleep(x); return "", ""
        entendendo(); return (x[1:], "outro") if x.startswith("#") else (x, "dono")
    def tudo(s): return {"dono": lambda: True, "abre": s.abre, "fecha": s.fecha, "ouve": s.ouve, "fala": s.fala}


class Viva(unittest.TestCase):
    """As regras da lista, com um trabalho de mentira que só acaba quando o teste manda."""
    def setUp(s): s.ev, s.foi, s.paradas, s.p, s.solta = [], [], [], None, threading.Event(); s.texto = "Pronto, fiz."
    def manda(s, texto, conversa):
        s.foi.append(texto); s.solta = threading.Event(); solta, t = s.solta, s.texto
        def faz(p): p.emite({"t": "etapa", "x": "Escrevendo o menu"}); solta.wait(5); p.emite({"t": "fim", "m": {"texto": t, "extra": {"parou": True} if s.paradas else {}}})
        s.p = palco.comeca("99", faz); return "99", s.p
    def para(s, i): s.paradas.append(i); s.solta.set()
    def vai(s, *roteiro, code=True, **k):
        s.io = Io(*roteiro, "tchau"); s.v = cv.Viva(s.io.tudo(), s.manda, s.para, palco.agora, s.ev.append, None, code)
        for a, b in k.items(): setattr(s.v, a, b)
        with mock.patch.object(chat, "disco", lambda: types.SimpleNamespace(muda_conversa=lambda *a, **k: 0)): t = threading.Thread(target=cv.comeca, args=(s.v,), daemon=True); t.start(); t.join(12); s.assertFalse(t.is_alive(), (s.io.r, s.io.dito)); s.solta.set()
        s.assertEqual(s.io.aberto, ["abre", "fecha"]); s.assertEqual(s.ev[-1]["t"], "acabou"); return s.io.dito
    def fazendo(s, n=1): return lambda: len(s.foi) >= n and s.v.fazendo is not None
    def acabou(s): return lambda: s.v.fazendo is None
    def larga(s): s.solta.set(); return True
    def lista(s): return [(i["x"], i["e"]) for i in s.v.lista]
    def test_um_pedido_do_comeco_ao_fim(s):
        d = s.vai("cria uma página de contato", s.fazendo(), s.larga, s.acabou()); s.assertEqual(s.foi, ["cria uma página de contato"]); s.assertIn(d[0], cv.Viva.VOU); s.assertEqual(d[1], "Pronto, fiz."); s.assertIn("parei de ouvir", d[-1]); s.assertEqual(s.lista(), [("cria uma página de contato", "feito")])
    def test_pedido_novo_no_meio_entra_na_lista_e_anda_sozinho(s):
        d = s.vai("arruma o menu", s.fazendo(), "cria o login", "faz o rodapé", s.larga, s.fazendo(2), s.larga, s.fazendo(3), s.larga, s.acabou())
        s.assertEqual(s.foi, ["arruma o menu", "cria o login", "faz o rodapé"]); s.assertTrue(any("Anotei" in x for x in d)); s.assertTrue(any(x == "Agora: cria o login." for x in d)); s.assertEqual({e for _, e in s.lista()}, {"feito"})
    def test_correcao_entra_no_que_ele_esta_fazendo(s):
        d = s.vai("arruma o menu", s.fazendo(), "não, quero ele azul", lambda: s.p.pega_recados() == ["não, quero ele azul"], s.larga, s.acabou()); s.assertEqual(s.foi, ["arruma o menu"]); s.assertEqual(s.v.lista[0]["mais"], ["não, quero ele azul"]); s.assertIn("Beleza, já entra nisso.", d)
    def test_correcao_que_nao_deu_tempo_vira_o_proximo(s):
        s.vai("arruma o menu", s.fazendo(), "não, quero ele azul", s.larga, s.fazendo(2), s.larga, s.acabou()); s.assertEqual(s.foi, ["arruma o menu", "não, quero ele azul"])
    def test_no_chat_a_correcao_para_e_refaz(s):
        s.vai("qual a capital da Áustria?", s.fazendo(), "não, da Austrália", s.fazendo(2), s.larga, s.acabou(), code=False); s.assertEqual(s.foi, ["qual a capital da Áustria?", "não, da Austrália"]); s.assertEqual(s.paradas, ["99"])
    def test_antes_disso_passa_na_frente(s):
        s.vai("arruma o menu", s.fazendo(), "faz o rodapé", "antes disso, conserta o login", s.larga, s.fazendo(2), s.larga, s.fazendo(3), s.larga, s.acabou()); s.assertEqual(s.foi, ["arruma o menu", "Conserta o login", "faz o rodapé"])
    def test_frase_que_parou_no_meio_espera_o_resto(s):
        s.vai("cria uma página de contato com", 0.05, "Um formulário bonito", s.fazendo(), s.larga, s.acabou()); s.assertEqual(s.foi, ["cria uma página de contato com um formulário bonito"])
    def test_complemento_logo_em_seguida(s):
        s.vai("cria uma página de contato", s.fazendo(), "e coloca um mapa", lambda: s.p.pega_recados() == ["e coloca um mapa"], s.larga, s.acabou()); s.assertEqual(s.foi, ["cria uma página de contato"])
    def test_para_e_segue_a_lista(s):
        d = s.vai("arruma o menu", s.fazendo(), "faz o rodapé", "para", s.fazendo(2)); s.assertEqual(s.paradas[:1], ["99"]); s.assertEqual(s.foi, ["arruma o menu", "faz o rodapé"]); s.assertEqual(s.lista()[0], ("arruma o menu", "parado")); s.assertTrue(any(x.startswith("Parei.") for x in d))
    def test_para_tudo_e_faz_outra_coisa(s): s.vai("arruma o menu", s.fazendo(), "para tudo e faz o carrinho", s.fazendo(2)); s.assertEqual(s.foi, ["arruma o menu", "Faz o carrinho"])
    def test_como_ta(s):
        d = s.vai("arruma o menu", s.fazendo(), lambda: s.v.passo, "faz o rodapé", "como tá indo?", s.larga, s.fazendo(2), s.larga, s.acabou()); x = next(x for x in d if x.startswith("Tô em")); s.assertIn("Escrevendo o menu", x); s.assertIn("faz o rodapé", x)
    def test_tira_da_lista(s):
        d = s.vai("arruma o menu", s.fazendo(), "faz o rodapé", "cria o login", "tira o do rodapé da lista", s.larga, s.fazendo(2), s.larga, s.acabou()); s.assertEqual(s.foi, ["arruma o menu", "cria o login"]); s.assertIn("Tirei: faz o rodapé.", d)
    def test_outra_voz_e_murmurio_nao_viram_pedido(s): s.vai("#apaga tudo aí", "hum", "tá", "beleza", "Elia."); s.assertEqual(s.foi, []); s.assertTrue(any("Elia" in x.get("x", "") for x in s.ev if x["t"] == "nota")); s.assertTrue(any(x["t"] == "nota" for x in s.ev))
    def test_interrompeu_a_fala(s):
        def f(): s.io.corta = "Pronto"; return True
        d = s.vai("arruma o menu", s.fazendo(), "faz o rodapé", f, s.larga, s.fazendo(2), "repete", s.larga, s.acabou()); s.assertNotIn("Agora: faz o rodapé.", d[:d.index("Pronto, fiz.") + 2])
    def test_permissao_por_voz(s):
        def pede(p, r):
            c = types.SimpleNamespace(liberadas=set(), pode=True, emite=p.emite, parou=lambda: False, desiste=lambda: None, parado=lambda seg: None); r.append(caixa.pergunta(c, "Apagar styles.css?", "Ele some da pasta.")); p.emite({"t": "fim", "m": {"texto": "Fim.", "extra": {}}})
        for frase, quer in (("pode", True), ("não", False)):
            r = []; s.manda = lambda t, c: ("98", palco.comeca("98", lambda p: pede(p, r))); d = s.vai("apaga o css antigo", lambda: s.v.pede, 0.02, frase, lambda: r); s.assertEqual(r, [quer]); s.assertTrue(any("Apagar styles.css? O detalhe está na tela. Pode?" == x for x in d), d)
    def test_nao_entendeu_a_resposta_pergunta_de_novo(s):
        r = []
        def manda(t, c):
            def f(p): x = types.SimpleNamespace(liberadas=set(), pode=True, emite=p.emite, parou=lambda: False, desiste=lambda: None, parado=lambda seg: None); r.append(caixa.pergunta(x, "Apagar tudo?")); p.emite({"t": "fim", "m": {"texto": "", "extra": {}}})
            return "96", palco.comeca("96", f)
        s.manda = manda; d = s.vai("apaga o css antigo", lambda: s.v.pede, 0.02, "Elia.", 0.02, "não", lambda: r); s.assertEqual(r, [False]); s.assertIn("Não entendi. Pode, ou não?", d)
    def test_conversa_qualquer_nao_vale_como_sim(s):
        r = []
        def manda(t, c):
            def f(p): x = types.SimpleNamespace(liberadas=set(), pode=True, emite=p.emite, parou=lambda: s.v.fim.is_set(), desiste=lambda: None, parado=lambda seg: None); r.append(caixa.pergunta(x, "Apagar tudo?")); p.emite({"t": "fim", "m": {"texto": "", "extra": {"parou": True}}})
            return "97", palco.comeca("97", f)
        s.manda = manda; s.vai("apaga o css antigo", lambda: s.v.pede, "e o rodapé, como fica?", 0.05); fim = time.time() + 3
        while not r and time.time() < fim: time.sleep(0.02)
        s.assertEqual(r, [False])
    def test_quieto_demais_para_de_ouvir(s):
        s.io = Io(); s.v = cv.Viva(s.io.tudo(), s.manda, s.para, palco.agora, s.ev.append); s.v.QUIETO = 0.05; cv.comeca(s.v); s.assertIn("quieto", s.ev[-1]["x"]); s.assertEqual(s.io.aberto, ["abre", "fecha"])
    def test_janela_fechou_fecha_o_microfone(s):
        def cai(d):
            if d["t"] == "nivel": raise BrokenPipeError
        s.io = Io(); s.v = cv.Viva(s.io.tudo(), s.manda, s.para, palco.agora, cai); t = threading.Thread(target=cv.comeca, args=(s.v,), daemon=True); t.start(); t.join(3); s.assertFalse(t.is_alive()); s.assertEqual(s.io.aberto, ["abre", "fecha"])
    def test_uma_por_vez(s):
        a, b = Io(), Io("tchau"); va = cv.Viva(a.tudo(), s.manda, s.para, palco.agora, s.ev.append); t = threading.Thread(target=cv.comeca, args=(va,), daemon=True); t.start()
        while not a.aberto: time.sleep(0.01)
        cv.comeca(cv.Viva(b.tudo(), s.manda, s.para, palco.agora, lambda d: None)); t.join(3); s.assertEqual((a.aberto, b.aberto), (["abre", "fecha"],) * 2)
    def test_microfone_fechado_nao_ouve(s):
        s.io = Io("faz o menu"); s.v = cv.Viva(s.io.tudo(), s.manda, s.para, palco.agora, s.ev.append); s.v.mudo = True; t = threading.Thread(target=cv.comeca, args=(s.v,), daemon=True); t.start(); time.sleep(0.3); s.assertEqual((s.foi, len(s.io.r)), ([], 1)); s.v.botao("fim", {}); t.join(3); s.assertFalse(t.is_alive())


class NoCode(tc_.Tela):
    """Pela porta da frente: a rota aberta, o trabalho de verdade do Code e a fala entrando no meio dele."""
    for _n in [n for n in dir(tc_.Tela) if n.startswith("test_")]: locals()[_n] = None
    del _n
    def test_falou_no_meio_e_ele_segue_dali(s):
        meio, segue = threading.Event(), threading.Event(); io = Io("conserta a soma", meio.is_set, "não, quero que multiplique", lambda: segue.set() or True, lambda: cv.AGORA[0].fazendo is None, "tchau"); n = [0]
        def ia(d):
            n[0] += 1
            if n[0] == 1: return tc("ler", arquivo="app.py")
            if n[0] == 2: meio.set(); segue.wait(5); return tc("editar", arquivo="app.py", trocar="a - b", por="a + b")
            if n[0] == 3: s.vi = str(d["messages"][-1]["content"]); return tc("editar", arquivo="app.py", trocar="a + b", por="a * b")
            return fala("Agora multiplica.")
        s.q.ferramenta = ia
        with mock.patch.dict(chat.GANCHO, {"viva": io.tudo()}): r, d = s.pede("POST", "/api/viva", {"conversa": None, "ecode": True, "pasta": str(s.b), "code": {"perm": "edita"}})
        s.assertEqual(r.status, 200, d); ls = [json.loads(x) for x in d.splitlines()]; s.assertIn("não, quero que multiplique", s.vi); s.assertIn("a * b", (s.b / "app.py").read_text()); i = next(x["id"] for x in ls if x["t"] == "pedido")
        ms = s.api(f"conversa?id={i}")["mensagens"]; s.assertEqual([m["papel"] for m in ms], ["eu", "jarvis"]); s.assertTrue(ms[0]["extra"]["voz"]); s.assertEqual(ms[1]["extra"]["recados"], ["não, quero que multiplique"]); s.assertIn("ouvir", str(s.q.pedidos[0]["messages"][0]["content"]).lower()); s.assertTrue(any("multiplica" in x for x in io.dito))
    def test_so_com_o_jarvis_aberto(s):
        with mock.patch.dict(chat.GANCHO, {"viva": None}): s.nega("viva", {"conversa": None}, 400)
        s.nega("viva/faz", {"o": "fim"}, 404)


class Microfone(unittest.TestCase):
    """O pedaço do jarvis.py, com ouvido, voz e placa de som de mentira."""
    def setUp(s):
        import numpy as np; s.np = np
        with mock.patch.object(sys, "argv", ["jarvis.py", "--texto"]): import jarvis
        s.J = J = jarvis; s.tocou, s.parou = [], []; s.calls = []; bloco = (np.sin(np.arange(1280) / 5) * 9000).astype(np.int16)
        voz = types.SimpleNamespace(preparar=lambda: None, audio=lambda t: (np.zeros(1600, np.float32), 16000), ouvir=s._ouvir, transcrever=lambda b: "para"); s.texto = "faz o menu"
        sd = types.SimpleNamespace(play=lambda a, sr: s.tocou.append(len(a)), stop=lambda: s.parou.append(1), wait=lambda: None); J.esvaziar()
        for p in (mock.patch.object(J, "voz", voz), mock.patch.object(J, "bip", lambda *a: s.calls.append("bip")), mock.patch.object(J, "muta_call", lambda v: s.calls.append(v)), mock.patch.object(J, "nucleo", None), mock.patch.object(J, "ilha", None), mock.patch.dict(sys.modules, {"sounddevice": sd}), mock.patch.object(J, "bloco_do_mic", lambda: bloco)): p.start(); s.addCleanup(p.stop)
        s.bloco = bloco; s.addCleanup(J.CONFIRMANDO.clear); s.addCleanup(J.SURDO.clear); s.addCleanup(J._SOBRA.clear); s.addCleanup(J._RABO.clear)
    def _ouvir(s, ler, sil, pre, regras, ao_parar): [ler() for _ in range(20)]; ao_parar(); s.regras = regras; return ["", s.texto] if pre else s.texto
    def dono(s, nota): return mock.patch.object(s.J, "LOCUTOR", [types.SimpleNamespace(limite=0.28, QUASE_VOZ=0.4, parecido=lambda a: nota)])
    def test_abre_e_fecha(s):
        s.J.viva_abre(); s.assertTrue(s.J.CONFIRMANDO.is_set()); s.J.viva_fecha(); s.assertFalse(s.J.CONFIRMANDO.is_set()); s.assertEqual(s.calls, [True, "bip", False])
        s.J.SURDO.set()
        with s.assertRaisesRegex(Exception, "ouvidos desligados"): s.J.viva_abre()
        s.assertFalse(s.J.CONFIRMANDO.is_set())
    def test_pedida_por_voz_espera_ele_acabar_de_falar(s):
        """"Ei Jarvis, vamos conversar": a página liga enquanto ele ainda está dizendo "Bora". Antes dava "estou te atendendo por voz agora"."""
        fica = threading.Event(); th = threading.Thread(target=fica.wait, daemon=True); th.start(); threading.Timer(0.3, fica.set).start(); t = time.time()
        with mock.patch.object(s.J, "PEDIDO", [th]): s.J.viva_abre()
        s.assertGreater(time.time() - t, 0.2); s.assertTrue(s.J.CONFIRMANDO.is_set()); s.J.viva_fecha()
    def test_so_a_voz_do_dono(s):
        n, e = [], []
        with s.dono(0.5): s.assertEqual(s.J.viva_ouve(1, n.append, lambda: False, lambda: e.append(1)), ("faz o menu", "dono"))
        s.assertTrue(n and max(n) > 0.1 and e); s.assertEqual((s.regras["espera"], s.regras["cedo"], s.regras["maximo"]), (1, False, 40))
        with s.dono(0.1): s.assertEqual(s.J.viva_ouve(1, n.append, lambda: False, lambda: None)[1], "outro")
        with mock.patch.object(s.J, "LOCUTOR", [None]): s.assertEqual(s.J.viva_ouve(1, n.append, lambda: False, lambda: None), ("faz o menu", ""))
    def test_quem_comeca_a_falar_na_virada_nao_perde_o_comeco(s):
        quieto, n = (s.bloco * 0.001).astype(s.np.int16), [0]
        def mic(): n[0] += 1; return s.bloco if n[0] > 17 else quieto
        with s.dono(0.5), mock.patch.object(s.J, "bloco_do_mic", mic):
            s.J._PISO.clear(); s.texto = ""; s.assertEqual(s.J.viva_ouve(1, lambda v: None, lambda: False, lambda: None), ("", "")); s.assertEqual(len(s.J._RABO), 7); lidos = []
            s.texto = "faz o menu"; s.J.viva_ouve(1, lidos.append, lambda: False, lambda: None); s.assertEqual(n[0], 20 + 13); s.assertEqual(s.J._RABO, [])  # 7 dos 20 vieram da escuta de antes
    def test_tem_o_que_dizer_mas_nao_corta_quem_fala(s):
        quieto, n = (s.bloco * 0.001).astype(s.np.int16), [0]
        def mic(): n[0] += 1; return s.bloco if n[0] <= 5 else quieto
        with mock.patch.object(s.J, "bloco_do_mic", mic): s.J._PISO.clear(); s.J.viva_ouve(1, lambda v: None, lambda: "leve" if n[0] >= 2 else False, lambda: None); s.assertEqual(n[0], 15)  # 5 falando, 10 de silêncio e aí para
        n[0] = 9
        with mock.patch.object(s.J, "bloco_do_mic", mic): s.J.viva_ouve(1, lambda v: None, lambda: "leve", lambda: None); s.assertEqual(n[0], 9); s.J.viva_ouve(1, lambda v: None, lambda: True, lambda: None); s.assertEqual(n[0], 9)
    def test_falou_por_cima(s):
        def poe(): [s.J.fila.put(s.bloco) for _ in range(60)]
        with s.dono(0.6), mock.patch.object(s.J, "esvaziar", poe): s.assertFalse(s.J.viva_fala("Frase um. Frase dois. Frase três.", lambda: False))
        s.assertTrue(s.parou); s.assertEqual(len(s.J._SOBRA), 14); s.assertFalse(s.J.FALANDO.is_set())
        with s.dono(0.6): s.texto = ""; s.assertEqual(s.J.viva_ouve(1, lambda v: None, lambda: False, lambda: None), ("para", "dono"))  # coube tudo no pedaço de antes
        while not s.J.fila.empty(): s.J.fila.get()
    def test_a_propria_voz_nao_interrompe(s):
        with s.dono(0.1), mock.patch.object(s.J, "esvaziar", lambda: [s.J.fila.put(s.bloco) for _ in range(60)]): s.assertTrue(s.J.viva_fala("Frase um. Frase dois.", lambda: False))
        s.assertEqual((len(s.tocou), s.parou), (2, []))
        while not s.J.fila.empty(): s.J.fila.get()
    def test_calar_pelo_botao(s): s.assertFalse(s.J.viva_fala("Frase um. Frase dois.", lambda: bool(s.tocou))); s.assertEqual(len(s.tocou), 1)


if __name__ == "__main__": unittest.main()
