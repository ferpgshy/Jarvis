"""A validação visual do Code: entender o pedido, abrir e medir de verdade, consertar, mostrar o print, e não dizer que fez o que a tela desmente."""
import json, pathlib, sys, tempfile, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import chat, codigo, olha_code, pasta_code as pc, validacao as v
import test_codigo as tc_
from test_codigo import fala, tc


class Entende(unittest.TestCase):
    SO = """mano tu fez a validacao visual? abriu a pagina, tirou print e olhou os defeitos?|faz a validação visual|fez a validação visual?|valida visualmente aí|tu olhou como ficou?|vc entrou no site pra ver?|tira um print e vê o que tá torto|tirou print?|abre o site, tira print e conserta o que tiver errado
dá uma olhada no site e vê se tá tudo certo|confere o layout|checa se ficou responsivo|testa no celular|analisa as irregularidades|procura defeito visual|tem algum problema visual?|ve se ta alinhado|ta tudo alinhado?|mano da uma geral no visual|cade o print?|inspeciona a pagina|voce conferiu o design?|olha como ficou e arruma
verifica a aparencia da pagina|revisa o visual do site e corrige o q achar|printa a tela e analisa|faz uma vistoria visual|vc viu como que ficou essa merda?|conferiu no navegador?|ve se nao tem nada cortado no site|faz um teste visual|avalia o design ai|testou a pagina?|tira screenshot do site|entra la no site e ve se ta quebrado
validou visualmente?|chega a fazer uma checagem visual|acha as inconsistencias|quero print de como ficou|Entrou no site? Tirou print? Analisou?|vc nem abriu o site pra ver né|faça a validação visual e corrija tudo|jarvis, confere a tela aí pra mim|bate um print aí|olha o site 👀 e me diz se tá torto|valida o visual vei|faz validaçao visual pf|tu nem tirou print|analise o site e resolva as irregularidades"""
    JUNTO = {"faz uma loja em react, inventa tudo, e faça a validacao visual depois que terminar": "faz uma loja em react, inventa tudo", "faz um site de pizzaria e depois tira print e confere": "faz um site de pizzaria", "cria uma landing page e valida visualmente no final": "cria uma landing page", "coloca um rodapé e vê como ficou": "coloca um rodapé",
             "troca a cor do botão e confere o layout": "troca a cor do botão", "adiciona um menu e faz a validação visual": "adiciona um menu", "cria um portfólio, quando terminar entra no site, tira print e corrige": "cria um portfólio"}
    OLHA = "só olha o visual, não mexe em nada|tira print e só me fala o que tá errado|analisa o layout sem mudar nada|faz a validação visual mas não mexe"
    NADA = """adiciona validação visual nos campos do formulário|valida o cpf|coloca validação no campo de email|printa o resultado no console|coloca um print no código pra debugar|tira os prints do código|cria um botão que tira print da tela|explica como funciona o login|muda a cor do botão pra azul|roda os testes|o que faz essa função?|cria um site de pizzaria|valida o json de entrada
faz a mesma coisa no outro arquivo|corrige o bug do carrinho|põe validação de senha no cadastro|abre o arquivo app.js|troca o título da página|adiciona um print da variável x|escreve o README|verifica se o servidor tá no ar|revisa o código|analisa esse erro aqui|testa a função soma|confere se o arquivo existe"""
    FEIO = """nao mudou nada, e o campo ta quadrado mano|ta bem feio e amador, melhora ai|ta feio|ficou horrivel mano|melhora o visual|deixa mais bonito|deixa mais profissional|ta igual|continua a mesma coisa|cadê a mudança?|nao vi diferença|ta tudo torto|os botoes tao colados|dá um trato no site|capricha|melhora isso ai|nada mudou|ta sem espaço|texto cortado no card|ficou do mesmo jeito|moderniza o layout|da um up no visual|ta mt amador|redesenha a pagina|não mudou porra nenhuma"""
    NAO_FEIO = "o codigo ta feio, refatora|faz a mesma coisa no outro arquivo|cria um endpoint|melhora a função de soma|troca o nome da variável|adiciona um campo de nome|melhora o texto do readme|cria um site de pizzaria"
    def cada(s, xs): return [x for x in xs.replace("\n", "|").split("|") if x]
    def test_pedir_a_validacao(s):
        for tipo, xs in (("so", s.SO), ("olha", s.OLHA), ("", s.NADA)):
            for x in s.cada(xs):
                with s.subTest(x): s.assertEqual(v.pede(x)[0], tipo)
        s.assertGreaterEqual(len(s.cada(s.SO)), 45)
    def test_no_meio_de_outro_pedido_a_ia_nao_ve_essa_parte(s):
        for x, fica in s.JUNTO.items():
            with s.subTest(x): s.assertEqual(v.pede(x), ("junto", fica))
    def test_reclamar_do_visual_e_pedir_pra_mudar(s):
        for x in s.cada(s.FEIO):
            with s.subTest(x): s.assertTrue(v.visual(x)); s.assertTrue(codigo.pede_fazer(x))
        for x in s.cada(s.NAO_FEIO):
            with s.subTest(x): s.assertFalse(v.visual(x))


def visto(foto=b"a", carregou=("index.html",), sem=(), **acha):
    """O que a vistoria devolve. acha: id=texto (com "~" na frente é detalhe)."""
    return {"telas": [{"nome": n, "w": w, "h": 900, "foto": foto + n.encode(), "acha": [{"id": k, "t": x.lstrip("~"), "leve": x[0] == "~"} for k, x in acha.items()] if n == "Computador" else []} for n, w in (("Computador", 1280), ("Celular", 390))], "carregou": list(carregou), "sem": list(sem), "mini": None, "tom": None}


class NaoMente(unittest.TestCase):
    IA = "O site agora tem:\n\n**Inputs arredondados:** border-radius de 14px em vez de quadrado\n\nO site carregou sem erro, os inputs não são mais quadrados.\n\nTroquei a fonte do título. Validação visual completa."
    def val(s, x, igual=False): return {"v": x, "achou": v.achados(x), "falta": v.achados(x), "igual": igual, "fora": [], "ligou": [], "so_olhou": ""}
    def test_corta_o_que_a_tela_desmente(s):
        t, cortou = v.sem_mentira(s.IA, s.val(visto(campo="2 campos quadrados"))); s.assertEqual(t, "O site agora tem:\n\nTroquei a fonte do título."); s.assertTrue(cortou)
    def test_nada_mudou_na_tela_nao_sobra_nada(s): s.assertEqual(v.sem_mentira(s.IA, s.val(visto(), True)), ("", True))
    def test_nao_corta_o_que_ele_admite(s): s.assertIn("Ainda falta arredondar", v.sem_mentira("Ainda falta arredondar os campos.", s.val(visto(campo="x")))[0])
    def test_nao_se_contradiz_com_o_que_foi_medido(s):
        """Ela dizia "faltou formatar os preços" e logo embaixo vinha "consertei: preço"."""
        ia = "Fiz as seguintes alterações no CSS:\n\n1. **Inputs**: pus borda arredondada.\n\n2. **Cores**: troquei o fundo por um degradê.\n\n3. **Preços**: isso precisa ser feito no JavaScript.\n\nFaltou formatar os preços."; a = visto(campo="1 campo", preco="~Preço sem ponto")
        val = {**s.val(visto()), "achou": v.achados(a)}; s.assertEqual(v.sem_mentira(ia, val)[0], "Fiz as seguintes alterações no CSS:\n\n- **Cores**: troquei o fundo por um degradê.")
        val = {**val, "falta": v.achados(visto(preco="~Preço sem ponto"))}; s.assertIn("Faltou formatar os preços.", v.sem_mentira(ia, val)[0]); s.assertEqual(v.sem_mentira(ia, {**val, "desfiz": True}), ("", True))
    def test_a_conta(s):
        a = visto(campo="2 campos quadrados", preco="~Preço sem ponto"); d = visto(b"b", preco="~Preço sem ponto"); val = {**s.val(d), "achou": v.achados(a), "ligou": ["estilo.css"]}
        t = v.conta(val, True, "abriu", ["index.html"]); s.assertIn("não tirei print", t); s.assertIn("no computador e no celular", t); s.assertRegex(t, r"Achei e consertei\*\*\n- 2 campos quadrados"); s.assertRegex(t, r"não consegui consertar\*\*\n- Preço"); s.assertIn("não carregava `estilo.css`", t); s.assertNotIn("—", t)
        t = v.conta({**s.val(a, True), "fora": ["estilo.css"]}, False, "", ["estilo.css"]); s.assertIn("Nada mudou na tela", t); s.assertIn("não carrega `estilo.css`", t)
        t = v.conta({**s.val(a), "so_olhou": "pediu"}, True, "", []); s.assertIn("Não mexi em nada, como você pediu", t); s.assertNotIn("consertei", t)
        s.assertIn("Não achei nada torto", v.conta(s.val(visto()), True, "print", []))


class Tela(tc_.Tela):
    """O caminho inteiro, com a IA e o navegador de mentira."""
    PAG = "<html><head><title>x</title></head><body><div class='cartao'><input class='campo'></div></body></html>\n"
    def setUp(s):
        super().setUp(); (s.b / "app.py").unlink(); (s.b / "index.html").write_text(s.PAG); (s.b / "estilo.css").write_text(".cartao{}\n.campo{border-radius:9px}\n" + "/* linha */\n" * 80); s.v = []; s.vi = 0
        def olha(url, parou=None, **k): s.vi += 1; return s.v.pop(0) if len(s.v) > 1 else s.v[0]
        p = mock.patch.multiple(olha_code, edge=lambda: "edge", vistoria=olha); p.start(); s.addCleanup(p.stop)
    def css(s): return (s.b / "estilo.css").read_text("utf-8")
    def html(s): return (s.b / "index.html").read_text("utf-8")
    TUDO = ("index.html", "estilo.css")
    def test_a_pagina_nem_carregava_o_estilo(s):
        """O caso de verdade: mudou o .css duas vezes, disse que estava lindo, e a página não carregava ele."""
        s.v = [visto(campo="1 campo quadrado", sem=("cartao", "campo")), visto(b"b", s.TUDO)]
        _, m = s.manda("nao mudou nada, e o campo ta quadrado mano", [tc("escrever", arquivo="estilo.css", no_fim=True, conteudo=".campo{padding:9px}\n"), fala("Arredondei. O site carregou sem erro.")])
        s.assertIn('<link rel="stylesheet" href="estilo.css">\n</head>', s.html()); s.assertIn("não carregava `estilo.css`", m["texto"]); s.assertIn("- 1 campo quadrado", m["texto"]); s.assertNotIn("carregou sem erro", m["texto"]); s.assertEqual([(p["vez"], p["nome"]) for p in m["extra"]["code"]["prints"]], [("antes", "Computador"), ("antes", "Celular"), ("depois", "Computador"), ("depois", "Celular")])
        p = next(q for q in s.q.pedidos if "nao mudou nada" in q["messages"][-1]["content"])["messages"][-1]["content"]; s.assertIn("A página carrega só estes arquivos: index.html, estilo.css", p)
        r, d = s.pede("GET", f"/api/imagem?id={m['extra']['code']['prints'][0]['id']}"); s.assertEqual((r.status, d), (200, b"aComputador"))
    def test_so_a_validacao_conserta_e_conta(s):
        s.v = [visto(carregou=s.TUDO, abre="O carrinho abre fora da tela"), visto(b"b", s.TUDO)]
        i, m = s.manda("tu fez a validacao visual? tirou print?", [tc("editar", arquivo="estilo.css", trocar=".cartao{}", por=".cartao{position:fixed}"), fala("Feito, testei tudo.")])
        s.assertTrue(m["texto"].startswith("Ainda não tinha feito. Fiz agora")); s.assertIn("Achei e consertei**\n- O carrinho abre fora da tela", m["texto"]); s.assertNotIn("testei", m["texto"]); s.assertIn("position:fixed", s.css()); s.assertEqual([t["id"] for t in m["extra"]["trabalho"]["tarefas"]], ["ver", "validar"])
        s.v = [visto(b"b", s.TUDO)]; _, m = s.manda("tirou print?", [], i); s.assertTrue(m["texto"].startswith("Sim, no pedido anterior")); s.assertIn("Não achei nada torto", m["texto"]); s.assertFalse(m["extra"]["code"]["mudou"])
    def test_so_olhar_nao_mexe(s):
        s.v = [visto(campo="1 campo quadrado", sem=("cartao", "campo"))]
        for q, k in (("tira print e só me fala o que tá errado", {}), ("faz a validação visual", {"perm": "plano"})):
            _, m = s.manda(q, [tc("escrever", arquivo="x.css", conteudo="a{}")], **k); s.assertEqual(s.html(), s.PAG); s.assertIn("1 campo quadrado", m["texto"]); s.assertIn("Não mexi em nada", m["texto"]); s.assertEqual(s.q.pedidos, [])
    def test_mexeu_e_nada_mudou(s):
        s.v = [visto(carregou=s.TUDO, campo="1 campo quadrado")]; _, m = s.manda("ta feio, melhora", [tc("editar", arquivo="estilo.css", trocar=".cartao{}", por=".outra{}"), fala("Ficou lindo e moderno!")])
        s.assertIn("**Nada mudou na tela.**", m["texto"]); s.assertNotIn("lindo", m["texto"]); s.assertIn("- 1 campo quadrado", m["texto"]); s.assertTrue(any("nada mudou na tela: o print de antes e o de depois são idênticos" in q["messages"][-1]["content"] for q in s.q.pedidos))
    def test_conserto_que_piora_a_tela_volta(s):
        s.v = [visto(carregou=s.TUDO, titulo="Título grudado"), visto(b"b", s.TUDO, erro="O navegador reclamou")]
        _, m = s.manda("faz a validação visual", [tc("editar", arquivo="estilo.css", trocar=".cartao{}", por=".cartao{"), fala("Pronto.")]); s.assertIn(".cartao{}", s.css()); s.assertIn("- Título grudado", m["texto"]); s.assertNotIn("reclamou", m["texto"])
    def test_o_que_a_ia_nao_conserta_a_base_conserta(s):
        s.v = [visto(carregou=s.TUDO, campo="1 campo quadrado"), visto(b"b", s.TUDO)]; _, m = s.manda("valida o visual", [fala("Tudo certo.")]); s.assertIn(":where(input", s.css()); s.assertIn("Achei e consertei**\n- 1 campo quadrado", m["texto"])
    def test_preco_e_ano_nao_dependem_da_ia(s):
        antes = visto(carregou=("index.html", "loja.js", "estilo.css"), preco="~Preço sem ponto", ano="~Ano velho"); js = "const p = x => `R$ ${x.toFixed(2).replace('.', ',')}`;\n"
        for extra, muda in (("", True), ("const n = parseFloat(e.textContent.replace('R$', ''));\n", False)):
            (s.b / "loja.js").write_text(js + extra); (s.b / "index.html").write_text(s.PAG.replace("</div>", "<p>R$ 1289,90</p></div><footer>© 2020 Loja</footer>"), "utf-8"); s.v = [antes, visto(b"b", ("index.html", "loja.js", "estilo.css"))]
            _, m = s.manda("faz a validação visual", [fala("Ok.")]); s.assertEqual("toLocaleString('pt-BR'" in (s.b / "loja.js").read_text("utf-8"), muda); s.assertEqual("R$ 1.289,90" in s.html(), muda); s.assertIn(f"© {time.localtime().tm_year} Loja", s.html()); s.assertIn("Achei e consertei**\n- Preço sem ponto\n- Ano velho", m["texto"])
    def test_validacao_no_meio_do_pedido_nao_vira_texto_da_pagina(s):
        [(s.b / n).unlink() for n in ("index.html", "estilo.css")]; s.q.plano = "{}"; s.v = [visto()]
        with mock.patch.object(olha_code, "olha", lambda *a, **k: {"erros": [], "vazia": False, "estilo": None, "visual": [], "mortos": [], "nada": [], "carrinho": False, "titulo": "", "texto": "oi", "foto": None}):
            _, m = s.manda("crie um site de loja e faça a validacao visual pos terminar", [tc("escrever", arquivo="index.html", conteudo="<h1>Loja</h1>\n"), fala("Fiz a loja.")])
        p = next(q for q in s.q.pedidos if "crie um site" in q["messages"][-1]["content"])["messages"][-1]["content"]; s.assertNotIn("validacao visual pos", p); s.assertIn("NÃO é validação de formulário", p); s.assertIn("tirei 2 prints", m["texto"]); s.assertIn("loja", m["texto"].lower()); s.assertEqual([x["vez"] for x in m["extra"]["code"]["prints"]], ["antes", "antes"])
    def test_nao_apaga_pra_reescrever(s):
        antes = s.css(); s.v = [visto(carregou=s.TUDO, campo="1 campo quadrado"), visto(b"b", s.TUDO, campo="1 campo quadrado")]
        s.manda("tem campo quadrado, melhora", [tc("apagar", arquivo="estilo.css"), tc("ler", arquivo="estilo.css"), tc("apagar", arquivo="estilo.css"), tc("escrever", arquivo="estilo.css", conteudo="a{}\n"), fala("Reescrevi.")], perm="livre"); s.assertTrue(s.css().startswith(antes)); s.assertNotIn("a{}", s.css())
    def test_print_nao_entra_nos_arquivos_da_conversa_e_some_com_ela(s):
        s.v = [visto(carregou=s.TUDO)]; i, m = s.manda("tira print do site", []); n = m["extra"]["code"]["prints"][0]["id"]; s.assertEqual(s.api(f"conversa?id={i}")["arquivos"], []); b = chat.disco(); s.assertTrue(b.imagem(n)); b.apaga_conversa(int(i)); s.assertFalse(b.imagem(n))
    def test_numero_de_imagem_nunca_se_repete(s):
        """O navegador guarda a imagem pelo endereço: com o número da apagada, o "depois" aparecia velho na tela."""
        b = chat.disco(); c = b.nova_conversa("x"); vistos = set()
        for _ in range(6): n = b.novo_arquivo("a", "PRINT", imagem=b"x", conversa=c); s.assertNotIn(n, vistos); vistos.add(n); b.apaga_arquivo(n)
    def test_guarda_so_os_ultimos_prints(s):
        b = chat.disco(); c = b.nova_conversa("x"); ids = [b.novo_arquivo(str(k), "PRINT", imagem=b"x", conversa=c) for k in range(40)]; b.prints(c); s.assertEqual([bool(b.imagem(k)) for k in ids], [False] * 4 + [True] * 36)


class Fila(unittest.TestCase):
    def test_a_previa_aguenta_muitos_pedidos_juntos(s):
        """Com a fila de 5, um terço caía: "Sucrase is not defined" na prévia de quem tinha a página certa."""
        import http.client, threading
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve(); (b / "index.html").write_text("oi"); h = pc.previa(b, "index.html").split("/")[2]; ok = []; vai = threading.Barrier(40)
            def um():
                vai.wait(); c = http.client.HTTPConnection("127.0.0.1", int(h.rsplit(":", 1)[1]), timeout=15); c.request("GET", "/__jarvis/react.js", headers={"Host": h}); ok.append(len(c.getresponse().read()) > 100_000); c.close()
            ts = [threading.Thread(target=um) for _ in range(40)]; [t.start() for t in ts]; [t.join() for t in ts]; pc.para()
        s.assertEqual(ok, [True] * 40)


class Arquivos(unittest.TestCase):
    def setUp(s): s.t = tempfile.TemporaryDirectory(); s.b = pathlib.Path(s.t.name).resolve(); s.addCleanup(s.t.cleanup)
    def poe(s, **k): [((s.b / n.replace("__", "/")).parent.mkdir(exist_ok=True), (s.b / (n.replace("__", "/").replace("_", "."))).write_text(x, "utf-8")) for n, x in k.items()]
    def test_fora(s):
        """import dentro de um arquivo que ninguém carrega não conta: quem manda é o que o navegador pediu."""
        s.poe(index_html="<script src='main.js'>", main_js="1", index_js="import './a.css'", a_css=".x{}.y{}", b_css=".x{}", outra_html="<link href='b.css'>"); c = ["index.html", "main.js"]
        s.assertEqual(pc.fora(s.b, "index.html", c, ["a.css", "b.css", "main.js"]), ["a.css"]); s.assertEqual(pc.sem_dono(s.b, "index.html", c, ["x", "y"]), ["a.css"]); s.assertEqual(pc.sem_dono(s.b, "index.html", c, ["z", "w"]), []); s.assertEqual(pc.fora(s.b, "index.html", [], ["a.css"]), [])
    def test_html_dentro_de_texto_nao_e_jsx(s):
        """A prévia montava como React uma página em JavaScript puro, e ela quebrava."""
        for t in ('const e=t=>t.replace(/[&<>"]/g,"")', 'x=>`<b>${a?`<i>`:""}</b>`', 'x=>{ return `<p>${l.map(i=>`<li>${i}</li>`).join("")}</p>` }', "el.innerHTML = '<div class=\"a\">x</div>'", "// return <div>\nlet a=1", "/* => <div> */"): s.assertFalse(pc._tem_jsx(t), t)
        for t in ("const A=()=><div>oi</div>", "return (\n <Loja a={1}/>)", "return <><p/></>", "return <p>Don't</p>", 'const u="http://x"; return <p>a</p>', "return cond ? <A/> : <B/>", "x.map(i => (\n <li key={i}>{i}</li>))", "const s=`<b>`; const A=()=>{ return <div className={`a ${b}`}>x</div> }", '<a href="https://x">it\'s</a>, <b>x</b>'): s.assertTrue(pc._tem_jsx(t), t)


@unittest.skipUnless(olha_code.edge(), "este PC não tem o Edge")
class NavegadorDeVerdade(unittest.TestCase):
    """O Edge escondido de verdade: página boa não pode dar alarme, e o que está torto tem que aparecer."""
    BASE = "<!doctype html><html lang=pt-br><head><meta charset=utf-8><meta name=viewport content='width=device-width'><title>x</title><style>*{margin:0;padding:0;box-sizing:border-box}body{font-family:system-ui;padding:20px;background:#fff;color:#222}.cartao{padding:20px;border-radius:12px;background:#eef;margin-bottom:%s}button{border:0;border-radius:9px;padding:12px 18px;min-height:44px;background:#2563eb;color:#fff}%s</style></head><body>%s</body></html>"
    BOA = BASE % ("40px", "input{display:block;width:100%;margin:8px 0 16px;padding:12px;border:1px solid #bbb;border-radius:9px;font:inherit}label{display:block}", "<div class=cartao><h1>Loja</h1><p>R$ 2.999,90</p></div><h2>Cadastro</h2><form><label for=e>E-mail</label><input id=e><button>Salvar</button></form>")
    RUIM = BASE % ("0", ".product-image{height:200px;background:#ddd}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}.larga{width:700px}#c{display:none}#c.on{display:block}", "<div class='larga'>larga demais</div><div class=g>" + "<div class=cartao><div class=product-image>*</div><p>R$ 2999,90</p></div>" * 4 + "</div><h2>Cadastro</h2><input id=z><form><label for=e>E-mail:</label><input id=e><button type=button>Salvar</button></form><button id=b>Carrinho</button><p>undefined</p><footer>© 2019 Loja</footer><div style='height:900px'></div><div id=c>1 item</div><script>b.onclick=()=>c.classList.add('on')</script>")
    def test_boa_e_ruim(s):
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve(); (b / "boa.html").write_text(s.BOA, "utf-8"); (b / "ruim.html").write_text(s.RUIM.replace("</head>", "<link rel=stylesheet href=a.css></head>"), "utf-8"); (b / "a.css").write_text("a{}")
            boa, ruim, de_novo = olha_code.vistoria(pc.previa(b, "boa.html")), olha_code.vistoria(pc.previa(b, "ruim.html")), olha_code.vistoria(pc.previa(b, "boa.html")); pc.para()
        s.assertEqual(v.achados(boa), []); s.assertTrue(v.iguais(boa, de_novo)); s.assertFalse(v.iguais(boa, ruim)); s.assertEqual([t["nome"] for t in boa["telas"]], ["Computador", "Celular"]); s.assertEqual([t["nome"] for t in ruim["telas"]], ["Computador", "Carrinho aberto", "Celular"]); s.assertTrue(all(t["foto"][:2] == b"\xff\xd8" for t in ruim["telas"]))
        s.assertEqual(ruim["carregou"], ["a.css", "ruim.html"]); ids = {x["id"] for x in v.achados(ruim)}; s.assertEqual({"campo", "colado", "titulo", "semfoto", "abre", "sobra", "preco", "ano", "sozinho", "largo"} - ids, set())
    def test_texto_que_escapa_do_botao_e_titulo_sozinho_na_coluna(s):
        """O que passou batido em 24/12/2026: a página estava torta e a medida não acusou."""
        cartao = "<div class=cartao><h3>Item</h3><p>Uma descrição de duas linhas pra dar altura</p><p>R$ 9,90</p></div>"; grade = "<div style='display:grid;grid-template-columns:repeat(%d,1fr);gap:24px'>" + cartao * 4 + "</div>"
        torta = s.BASE % ("0", "section{display:grid;grid-template-columns:repeat(2,1fr);gap:24px}.b{width:150px;white-space:nowrap}", "<h1>Loja</h1><section style='margin-top:40px'><h2>Produtos</h2>" + grade % 2 + "</section><button class=b style='margin-top:40px'>Adicionar este item ao carrinho agora</button>")
        certa = s.BASE % ("0", ".l{display:grid;grid-template-columns:1fr 1fr;gap:40px;margin-top:40px}.b{white-space:nowrap;margin-top:24px}", "<h1>Loja</h1><h2 style='margin:40px 0 16px'>Produtos</h2>" + grade % 4 + "<div class=l><div><h2>Sobre</h2><p>" + "Um texto de verdade do lado do título. " * 8 + "</p></div><div class=cartao>" + "<p>Outro bloco com conteúdo.</p>" * 5 + "</div></div><button class=b>Adicionar este item ao carrinho agora</button>")
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve(); (b / "torta.html").write_text(torta, "utf-8"); (b / "certa.html").write_text(certa, "utf-8"); t, c = olha_code.vistoria(pc.previa(b, "torta.html")), olha_code.vistoria(pc.previa(b, "certa.html")); pc.para()
        s.assertEqual({"vaza", "metade"} - {x["id"] for x in v.achados(t)}, set()); s.assertEqual([x["id"] for x in v.achados(c) if x["id"] in ("vaza", "metade")], []); s.assertEqual(c["grade"], 4)
    def test_o_carrinho_vira_uma_caixa_na_frente_e_continua_fechando(s):
        """Tanto o que só existe depois do clique quanto o que já estava escondido na página (esse não pode ficar aberto pra sempre)."""
        caixa = "<h2>Seu carrinho</h2><p>1 item</p><button>Finalizar</button>"; corpo = "<button id=b>Carrinho</button><div class=cartao><h1>Loja</h1></div><div style='height:1200px'></div>%s<script>%s</script>"
        casos = {"hidden": ("", corpo % (f"<div id=c hidden>{caixa}</div>", "b.onclick=()=>{c.hidden=!c.hidden}")), "classe": (".c{display:none}.c.on{display:block}", corpo % (f"<div class=c id=c>{caixa}</div>", "b.onclick=()=>c.classList.toggle('on')")), "novo": ("", corpo % ("<div id=r></div>", f"let c;b.onclick=()=>{{if(c){{c.remove();c=null}}else{{c=document.createElement('div');c.className='gaveta';c.innerHTML='{caixa}';r.append(c)}}}}")),
                 "veu": (".veu{position:fixed;inset:0;background:rgba(0,0,0,.5);display:flex}.veu h2{color:#fff}", corpo % ("<div id=r></div>", f"let c;b.onclick=()=>{{if(c){{c.remove();c=null}}else{{c=document.createElement('div');c.className='veu';c.innerHTML='{caixa}';r.append(c)}}}}"))}
        def um(n):
            with tempfile.TemporaryDirectory() as d:
                b = pathlib.Path(d).resolve(); h = s.BASE % ("40px", *casos[n]); (b / "a.html").write_text(h, "utf-8"); a = olha_code.vistoria(pc.previa(b, "a.html")); (b / "a.html").write_text(h.replace("</head>", "<style>" + v.receita(v.achados(a), a["tom"]) + "</style></head>"), "utf-8"); return a, olha_code.vistoria(pc.previa(b, "a.html"))
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as e: rs = list(e.map(um, casos))
        pc.para()
        for n, (a, d) in zip(casos, rs):
            with s.subTest(n): s.assertIn("abre", [x["id"] for x in v.achados(a)]); s.assertEqual([x["t"] for x in v.achados(d)], []); s.assertEqual([t["nome"] for t in d["telas"]], ["Computador", "Carrinho aberto", "Celular"])
    def test_a_foto_e_tirada_com_a_pagina_no_topo(s):
        """Rolada até o fim, o cabeçalho que gruda no topo saía no meio do print."""
        h = s.BASE % ("40px", ".t{position:sticky;top:0;height:60px;background:#123}", "<div class=t></div><div style='height:2400px'></div>"); alt = []; tira = olha_code._Aba.foto
        def foto(a, w, hh, e=1): alt.append(a.js("[scrollY, Math.round(document.querySelector('.t').getBoundingClientRect().top)]")); return tira(a, w, hh, e)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(olha_code._Aba, "foto", foto): b = pathlib.Path(d).resolve(); (b / "a.html").write_text(h, "utf-8"); s.assertEqual(len(olha_code.vistoria(pc.previa(b, "a.html"))["telas"]), 2); pc.para()
        s.assertEqual({y for y, _ in alt}, {0})
    def test_caixa_de_foto_so_com_texto_e_cartao_sozinho(s):
        g = ".g{display:grid;grid-template-columns:repeat(%d,1fr);gap:9px}.foto-produto{height:150px;background:#ddd}"; c = "<div class=cartao><div class=foto-produto>Imagem do Produto</div></div>"; r = []
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve()
            for i, (cols, n) in enumerate(((2, 5), (2, 4))): (b / f"{i}.html").write_text(s.BASE % ("0", g % cols, f"<div class=g>{c * n}</div>"), "utf-8"); r.append({x["id"]: x["t"] for x in v.achados(olha_code.vistoria(pc.previa(b, f"{i}.html"), largura=1280))})
            pc.para()
        s.assertIn('só com o texto "Imagem do Produto"', r[0]["semfoto"]); s.assertIn("5 em 2 colunas", r[0]["sozinho"]); s.assertNotIn("sozinho", r[1])
    def test_a_base_conserta_mesmo(s):
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve(); h = s.BASE % ("0", "", "<div class=cartao>oi</div><h2>Cadastro</h2><form><label for=e>E-mail:</label><input id=e><input id=f><button>Salvar</button></form>"); (b / "a.html").write_text(h, "utf-8"); a = olha_code.vistoria(pc.previa(b, "a.html")); s.assertLessEqual({"campo", "titulo"}, {x["id"] for x in v.achados(a)})
            (b / "a.html").write_text(h.replace("</head>", "<style>" + v.receita(v.achados(a), a["tom"]) + "</style></head>"), "utf-8"); s.assertEqual(v.achados(olha_code.vistoria(pc.previa(b, "a.html"))), []); pc.para()


for _n in [n for n in dir(tc_.Tela) if n.startswith("test_") and n not in vars(Tela)]: setattr(Tela, _n, None)  # os da Tela já rodam em test_codigo
del _n

if __name__ == "__main__": unittest.main()
