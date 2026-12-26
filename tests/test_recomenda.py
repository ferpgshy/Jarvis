"""A skill certa pra cada tarefa: dezenas de jeitos de pedir, o que não é pedido fica quieto, e o que a pessoa dispensou não volta."""
import json, pathlib, shutil, tempfile, unittest
from unittest import mock
import chat, recomenda, skills

LOJA = {"react", "tailwind", "vite", "js"}
CODE = {
    "tela": ["faz uma página de produto mais bonita", "deixa a tela inicial mais bonita", "cria uma landing page", "melhora o visual do site", "quero um cabeçalho novo", "monta a home da loja", "o site tá muito feio", "dá um tapa no layout", "faz um banner no topo", "refaz a página inicial"],
    "checkout": ["cria o checkout", "coloca uma tela de pagamento com pix", "faz um formulário de contato", "melhora a finalização da compra", "arruma a tela de entrega", "adiciona o formulário do endereço"],
    "erro": ["tá dando erro no console", "o botão de comprar não funciona", "o menu tá quebrando no celular", "arruma o carrinho que não soma o frete", "a página não abre", "conserta esse bug", "deu undefined aqui", "a imagem não carrega", "corrige o filtro que parou de funcionar", "quebrou tudo", "o total está saindo errado quando clico duas vezes", "o preço tá errado", "a tela fica em branco"],
    "responsivo": ["deixa responsivo no celular", "arruma no celular", "ajusta a versão mobile", "os cartões estão desalinhados, arruma"],
    "animacao": ["bota uma animação nos cards", "coloca um efeito quando passar o mouse", "faz uma transição suave", "anima o menu"],
    "tema": ["faz o modo escuro", "cria um design system", "padroniza os botões"], "cores": ["muda as cores do site", "escolhe uma paleta melhor", "melhora o contraste"],
    "testes": ["escreve os testes que faltam", "cria testes pro carrinho", "faz os testes unitários"], "refatorar": ["refatora o App.jsx", "limpa esse código", "organiza o código", "tira o código duplicado"],
    "react": ["o site tá lento", "deixa o react mais rápido"], "seo": ["faz aparecer no google", "coloca as meta tags", "melhora o SEO"], "readme": ["escreve o readme", "documenta o projeto"], "texto": ["melhora os textos da home", "cria um slogan pra loja"],
    "jogo": ["cria um joguinho da cobrinha", "faz um jogo da velha"], "jogo3d": ["faz uma cena 3d no site"], "acessibilidade": ["deixa o site acessível", "faz funcionar com leitor de tela"], "backend": ["cria a api de pedidos", "faz a rota de login"], "banco": ["cria a tabela de pedidos no banco de dados"]}
CHAT = {
    "curriculo": ["me ajuda com meu currículo", "faz um currículo pra mim", "melhora meu cv", "quero fazer meu currículo"], "vaga": ["adapta meu currículo pra essa vaga"], "carta": ["escreve uma carta de apresentação"],
    "entrevista": ["tenho entrevista amanhã, me ajuda", "simula uma entrevista de emprego", "me prepara pra entrevista"], "apresentacao": ["faz uns slides sobre redes", "monta uma apresentação do tcc", "me ajuda com o power point"],
    "planilha": ["como faço procv no excel", "faz uma planilha de gastos", "me ajuda com essa fórmula do excel"], "treino": ["monta um treino pra mim", "faz uma ficha de academia", "quero começar a correr"],
    "cardapio": ["cardápio da semana barato", "monta um cardápio pra semana", "me ajuda com as marmitas da semana"], "anuncio": ["cria um anúncio pro instagram", "faz uma campanha no facebook ads"], "emailvenda": ["cria uma sequência de emails de boas vindas"],
    "swot": ["faz a swot da minha loja"], "negocio": ["monta um plano de negócio"], "ideia": ["quero abrir um negócio"], "idioma": ["treina inglês comigo", "quero aprender espanhol", "me ajuda a praticar inglês"],
    "viagem": ["roteiro de 5 dias em salvador", "planeja minha viagem pro chile", "monta um roteiro de viagem"], "livro": ["me ajuda a escrever um livro", "cria um personagem pro meu conto"], "estudo": ["preciso estudar pra prova de sexta", "faz um cronograma de estudos"], "marketing": ["quero divulgar minha loja", "como faço pra vender mais"]}
NADA_CHAT = ["quem ganhou o jogo ontem?", "qual a cotação do dólar", "quanto custa um ps5", "abre o spotify", "que horas são", "quem criou o python", "me conta uma piada", "hoje tô com fome", "quem foi o presidente em 1990", "o que é seo", "melhor jogo de 2025", "desliga o pc em 10 minutos",
             "toca henrique e juliano", "oi", "bom dia", "valeu", "vai chover amanhã?", "resume essa notícia", "traduz pra inglês: bom dia", "onde fica o rio amazonas", "me lembra de ligar pra minha mãe", "aumenta o volume", "fecha o chrome", "quantos gols o pelé fez"]
NADA_CODE = ["oi", "roda o projeto pra mim", "instala o axios", "qual versão do react a gente usa?", "comita isso", "Explica o que esse projeto faz e como roda", "sim", "pode continuar", "desfaz isso", "obrigado"]


class Regra(unittest.TestCase):
    def confere(s, casos, pilha):
        for a, ts in casos.items():
            for t in ts:
                for v in (t, t.upper(), "cara, " + t, t + " por favor"):
                    with s.subTest(pedido=v): s.assertIn(a, [x["id"] if isinstance(x, dict) else x for x in recomenda.atividades(v, pilha)][:2])
    def test_no_code(s): s.confere(CODE, LOJA)
    def test_no_chat(s): s.confere(CHAT, None)
    def test_quieta_quando_nao_e_tarefa(s):
        for ts, p in ((NADA_CHAT, None), (NADA_CODE, LOJA)):
            for t in ts:
                with s.subTest(fala=t): s.assertEqual([str(x) for x in recomenda.atividades(t, p)], [])
    def test_coisa_do_code_nao_sai_no_chat(s): s.assertEqual([str(x) for x in recomenda.atividades("melhora as cores do meu quarto", None)], [])
    def test_toda_skill_tem_texto_em_portugues(s):
        pt = json.loads((pathlib.Path(recomenda.__file__).parent / "skills_pt.json").read_text("utf-8"))
        for a in recomenda.LISTA:
            for k in a["skills"]: s.assertTrue(pt[k]["titulo"] and pt[k]["faz"] and pt[k]["frases"], k)
    def test_nao_trava_com_texto_enorme(s):
        import time; t0 = time.time()
        for x in ("faz " * 6000, "a" * 24000, "arruma " + "x " * 9000 + "que nao", "roteiro de " * 3000, "nao " * 7000): recomenda.atividades(x[:24000], LOJA)
        s.assertLess(time.time() - t0, 8)


class Escolha(unittest.TestCase):
    def setUp(s):
        s.d = pathlib.Path(tempfile.mkdtemp()); s.g = (chat._PASTA[0], skills._CASA[0] if hasattr(skills, "_CASA") else None); chat._PASTA[0] = s.d
    def tearDown(s): chat._PASTA[0] = s.g[0]; shutil.rmtree(s.d, ignore_errors=True)
    def test_mostra_a_ficha(s):
        r = recomenda.pra("me ajuda com meu currículo"); s.assertEqual(r["atividade"], "curriculo"); s.assertTrue(r["titulo"] and r["faz"] and r["pra"]); s.assertEqual(r["id"], recomenda.POR_ID["curriculo"]["skills"][0])
    def test_dispensou_some_e_volta_depois(s):
        r = recomenda.pra("me ajuda com meu currículo"); recomenda.dispensa(r["id"]); s.assertIsNone(recomenda.pra("me ajuda com meu currículo"))
        with mock.patch.object(recomenda.time, "time", return_value=recomenda.time.time() + 8 * 86400): s.assertEqual((recomenda.pra("me ajuda com meu currículo") or {}).get("id"), r["id"])
    def test_terceira_vez_e_pra_sempre(s):
        k = recomenda.POR_ID["curriculo"]["skills"][0]
        for _ in range(3): recomenda.dispensa(k)
        with mock.patch.object(recomenda.time, "time", return_value=recomenda.time.time() + 400 * 86400): s.assertIsNone(recomenda.pra("me ajuda com meu currículo"))
    def test_ia_so_escolhe_da_lista(s):
        pedido = "bola um negócio aí pra eu estudar as capitais"
        s.assertEqual(recomenda.pela_ia(pedido, lambda *a, **k: json.dumps({"atividade": "apagar_tudo"})), ""); s.assertEqual(recomenda.pela_ia(pedido, lambda *a, **k: "nada disso"), "")
    def test_projeto_de_loja(s):
        r = recomenda.pro_projeto(LOJA, "minha-loja"); s.assertTrue(2 <= len(r) <= 4); s.assertIn("checkout", [x["atividade"] for x in r]); s.assertEqual(len({x["id"] for x in r}), len(r)); s.assertEqual(recomenda.pro_projeto(set(), "fotos"), [])


if __name__ == "__main__": unittest.main()
