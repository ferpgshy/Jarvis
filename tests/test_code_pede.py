"""O Code e a permissão: quando a IA para e pede licença por escrito, o Jarvis abre o painel com os botões, ou segue se nem precisava. E a árvore de pastas."""
import pathlib, sys, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import caixa, chat, codigo, pasta_code as pc
import test_codigo as tc_
from test_codigo import fala, tc

PEDE = ("Por favor, confirme explicitamente: \"Quero apagar public/src/styles.css\" para prosseguir.", "Remover `public/src/styles.css` (349 linhas) - **preciso sua confirmação explícita**", "Posso remover o styles.css?", "Você confirma?", "Aguardo sua autorização.",
        "Preciso que você confirme a remoção do styles.css", "Posso prosseguir com a mudança?", "Confirme para eu continuar", "Falta sua permissão pra apagar o a.css", "Você autoriza apagar o styles.css?", "Espero a sua aprovação pra seguir", "Preciso da sua autorização antes de apagar", "Por favor confirme que posso remover o arquivo",
        "Devo apagar o arquivo antigo?", "Necessito de permissão para excluir o a.css", "Podemos continuar?", "Autorize a remoção, por favor.", "Estou aguardando a sua confirmação")
NAO_PEDE = ("Mudei o App.jsx. Agora o carrinho soma.", "Criei a página. Para continuar comprando, a pessoa clica em Voltar.", "Falta a permissão de administrador no site", "Adicionei o botão Confirmar para finalizar a compra.", "Precisa confirmar a senha no formulário.", "O formulário pede confirmação do e-mail.", "Rodei e deu certo.",
            "Removi o styles.css e troquei as classes.", "O botão Apagar agora pergunta antes.", "Qual cor você prefere, azul ou verde?")
SIM = ("resolva", "sim", "pode", "pode apagar", "Pode sim!", "manda bala", "sim, pode ir", "ok", "blz", "confirmo", "autorizo", "faz aí", "bora", "vai lá", "isso", "claro, manda ver", "mete bronca", "aprovado", "segue", "pode fazer tudo", "sim por favor", "libera", "já autorizei", "continua", "fechou", "aham", "s", "apaga", "com certeza")
NAO_SIM = ("não", "resolva o menu", "https://ui.shadcn.com/", "quero apagar styles.css", "sim, mas deixa o rodapé", "pode deixar o css", "deixa azul", "não apaga", "", "por que?", "ok mas troca o nome da loja")


class Frases(unittest.TestCase):
    def test_pedido_de_licenca_por_escrito(s):
        for t in PEDE:
            with s.subTest(t): s.assertTrue(codigo._PEDIU.search(codigo._semac(t)))
        for t in NAO_PEDE:
            with s.subTest(t): s.assertFalse(codigo._PEDIU.search(codigo._semac(t)))
    def test_sim_de_todo_jeito(s):
        for t in SIM:
            with s.subTest(t): s.assertTrue(codigo.e_sim(t))
        for t in NAO_SIM:
            with s.subTest(t): s.assertFalse(codigo.e_sim(t))
    def test_o_sim_leva_o_pedido_de_antes(s):
        eu, ele = lambda t: {"role": "user", "content": t}, lambda t: {"role": "assistant", "content": t}; h = [eu("deixa a loja 100% shadcn"), ele("Preciso da sua confirmação."), eu("https://exemplo.com/"), ele("**Não mudei nenhum arquivo.** Por favor, confirme.")]
        t, foi = codigo.pedido_inteiro("resolva", h); s.assertTrue(foi); s.assertTrue(t.startswith("deixa a loja 100% shadcn\nhttps://exemplo.com/")); s.assertIn("resolva", t); s.assertTrue(codigo.pede_fazer(t))
        t, foi = codigo.pedido_inteiro("sim", [eu("arruma o menu"), ele("Arrumei o menu.\nQuer que eu faça o rodapé também?")]); s.assertTrue(foi); s.assertIn("rodapé", t)
        for hist in ([eu("arruma o menu"), ele("Arrumei o menu.")], [eu("arruma"), ele("")], []): s.assertEqual(codigo.pedido_inteiro("ok", hist), ("ok", False))  # já tinha terminado: "ok" é só um ok
        s.assertEqual(codigo.pedido_inteiro("troca a cor", h), ("troca a cor", False))


class Painel(tc_.Tela):
    def setUp(s):
        super().setUp(); s.pediu, s.resposta = [], True; (s.b / "velho.css").write_text("a{}\n"); (s.b / "tela.js").write_text("import './velho.css'\nlet a = 1\n")
        def p(ctx, texto, detalhe="", chave="", libera=True): s.pediu.append((texto, detalhe, libera)); return s.resposta
        m = mock.patch.object(caixa, "pergunta", p); m.start(); s.addCleanup(m.stop)
    MUDA = tc("editar", arquivo="tela.js", trocar="import './velho.css'\n", por="")
    ESCRITO = "Para isso preciso:\n1. Remover `velho.css` (1 linha) - **preciso sua confirmação explícita**\n2. Mudar o tela.js\n\nPor favor, confirme explicitamente: \"Quero apagar velho.css\" para prosseguir."
    def test_pediu_por_escrito_vira_painel(s):
        for forca in ({"forca": "baixa"}, {"ultra": True}):  # no Ultracode ele nem cobrava
            with s.subTest(str(forca)):
                (s.b / "velho.css").write_text("a{}\n"); (s.b / "tela.js").write_text("import './velho.css'\nlet a = 1\n"); s.pediu.clear()
                _, m = s.manda("deixa a loja no shadcn", [tc("ler", arquivo="tela.js"), fala(s.ESCRITO), s.MUDA, tc("apagar", arquivo="velho.css"), fala("Troquei e apaguei o velho.css.")], **forca)
                s.assertEqual(s.pediu, [("Apagar velho.css?", "", False)]); s.assertFalse((s.b / "velho.css").exists()); s.assertNotIn("velho", (s.b / "tela.js").read_text()); s.assertNotIn("confirme", m["texto"].lower())
    def test_nao_deixou(s):
        s.resposta = False; _, m = s.manda("deixa a loja no shadcn", [tc("ler", arquivo="tela.js"), fala(s.ESCRITO), tc("apagar", arquivo="velho.css"), fala("Não apaguei.")], forca="baixa")
        s.assertEqual(len(s.pediu), 1); s.assertTrue((s.b / "velho.css").exists())  # insistir na ferramenta não pergunta de novo, nem apaga
    def test_nao_precisava_perguntar(s):
        _, m = s.manda("troca o valor de a pra 2", [tc("ler", arquivo="tela.js"), fala("Posso prosseguir com a mudança no tela.js?"), tc("editar", arquivo="tela.js", trocar="let a = 1", por="let a = 2"), fala("Troquei.")], ultra=True)
        s.assertEqual(s.pediu, []); s.assertIn("a = 2", (s.b / "tela.js").read_text())
    def test_oferta_depois_de_pronto_nao_vira_trabalho(s):
        _, m = s.manda("troca o valor de a pra 2", [tc("ler", arquivo="tela.js"), tc("editar", arquivo="tela.js", trocar="let a = 1", por="let a = 2"), fala("Troquei. Quer que eu troque o nome também?"), tc("editar", arquivo="tela.js", trocar="let a", por="let b")], forca="baixa")
        s.assertIn("let a = 2", (s.b / "tela.js").read_text()); s.assertIn("Quer que eu", m["texto"])
    def test_pergunta_de_verdade_fica(s):
        _, m = s.manda("muda a cor da loja", [fala("Qual cor você prefere, azul ou verde?"), s.MUDA], forca="baixa"); s.assertIn("Qual cor", m["texto"]); s.assertIn("velho.css", (s.b / "tela.js").read_text())
    def test_o_sim_de_depois_faz(s):
        s.pediu.clear(); i, _ = s.manda("deixa a loja no shadcn", [fala("Qual tema, claro ou escuro? Quer que eu escolha o claro?")] * 4, forca="baixa"); _, m = s.manda("sim", [s.MUDA, fala("Feito.")], i); s.assertNotIn("velho.css", (s.b / "tela.js").read_text()); s.assertIn("shadcn", s.q.pedidos[-1]["messages"][-1]["content"] + str(s.q.pedidos))


class Lugar(tc_.Tela):
    def test_placa_ficou_livre_ou_ocupada_no_meio(s):
        """O lugar era escolhido uma vez, no começo: a placa enchia no meio e ele mandava pro processador um texto do tamanho da placa."""
        vez = [0]
        with mock.patch.object(chat, "onde", lambda: ("gpu", "cpu", "cpu")[min(vez[0], 2)]):
            def ia(d): vez[0] += 1; return tc("ler", arquivo="app.py") if vez[0] == 1 else fala("A soma está com sinal de menos.")
            s.q.ferramenta = ia; s.manda("o que tem no app?", [], forca="baixa")
        c = [d["options"]["num_ctx"] for d in s.q.pedidos if d.get("tools")]; s.assertGreater(c[0], 8192); s.assertEqual(c[1], 8192)


class DisseQueMudou(tc_.Tela):
    """Com a IA de verdade: "Título do h1 e da tag title atualizados", e o title estava igual."""
    def vai(s, diz, *muda):
        (s.b / "loja.html").write_text("<!doctype html><html><head><title>Loja</title></head><body><h1>Minha loja</h1></body></html>\n")
        return s.manda("troca o nome da loja", [tc("ler", arquivo="loja.html"), *[tc("editar", arquivo="loja.html", trocar=a, por=b) for a, b in muda], fala(diz)], forca="baixa")[1]["texto"]
    H1 = ("Minha loja", "Plantas da Ana"); TITULO = ("<title>Loja", "<title>Plantas da Ana")
    def test_conta_que_ficou_igual(s):
        for diz in ('Título do h1 e da tag title atualizados para "Plantas da Ana".', "Mudei o `<h1>` e o `<title>`."):
            with s.subTest(diz): t = s.vai(diz, s.H1); s.assertIn("a tag `<title>` ficou como estava", t); s.assertNotIn("`<h1>` ficou", t)
    def test_nao_reclama_a_toa(s):
        s.assertNotIn("Conferi no arquivo", s.vai("Mudei o `<h1>` e o `<title>`.", s.H1, s.TITULO))
        for diz in ("Mudei o `<h1>`. O `<title>` não mudei.", "Troquei o nome da loja."):
            with s.subTest(diz): s.assertNotIn("Conferi no arquivo", s.vai(diz, s.H1))


class Arvore(tc_.Tela):
    def test_pastas_vazias_geradas_e_o_que_mudou(s):
        (s.b / "src/ui").mkdir(parents=True); (s.b / "src/vazia").mkdir(); (s.b / "node_modules/x").mkdir(parents=True); (s.b / ".git").mkdir(); (s.b / "src/ui/a.js").write_text("1\n")
        i, _ = s.manda("cria o b", [tc("escrever", arquivo="src/novo/b.js", conteudo="let b = 1\n"), fala("Criei.")]); r = s.api(f"code/arquivos?id={i}")
        s.assertEqual(r["nome"], "loja"); s.assertEqual(sorted(r["pastas"]), ["src", "src/novo", "src/ui", "src/vazia"]); s.assertEqual(r["fechadas"], ["node_modules"]); s.assertEqual(r["mudou"], {"src/novo/b.js": {"como": "novo", "mais": 1, "menos": 0}}); s.assertIn("src/ui/a.js", r["arquivos"])
        s.assertFalse(any("node_modules/" in x for x in r["arquivos"]))


for _c in (Painel, Arvore, Lugar):  # os testes da Tela já rodam em test_codigo
    for _n in [n for n in dir(tc_.Tela) if n.startswith("test_") and n not in vars(_c)]: setattr(_c, _n, None)
del _c, _n

if __name__ == "__main__": unittest.main()
