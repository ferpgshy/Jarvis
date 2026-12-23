"""O Code mostrando o que faz enquanto faz, mudando só o trecho, olhando a página que fez, e não se perdendo quando o Jarvis fecha no meio."""
import json, pathlib, sys, tempfile, threading, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import chat, codigo, olha_code, palco, pasta_code as pc
import test_codigo as tc_
from test_codigo import fala, tc

BOA = {"erros": [], "vazia": False, "estilo": None, "visual": [], "mortos": [], "nada": [], "carrinho": False, "titulo": "", "texto": "oi", "foto": None}


class AoVivo(unittest.TestCase):
    """O que a IA escreve dentro da chamada de ferramenta aparece na hora, venha do jeito que vier picado."""
    def le(s, texto, de=7, corta=lambda *a: False):
        s.abriu, s.saiu = [], []; a = codigo._AoVivo(lambda arq, modo: s.abriu.append((arq, modo)), lambda xs: s.saiu.extend(xs), corta); b = texto.encode()
        for i in range(0, len(b), de): a.le([{"bytes": list(b[i:i + de])}])
        a.solta(); return "".join(x for l, x in s.saiu if l == "mais"), "".join(x for l, x in s.saiu if l == "menos"), a
    def test_escrever_picado_de_qualquer_tamanho(s):
        c = "const a = '<b>ação</b>';\nif (a < 3) { b() }\n"; t = f"<tool_call>\n<function=escrever>\n<parameter=arquivo>\nsrc/a.js\n</parameter>\n<parameter=conteudo>\n{c}\n</parameter>\n</function>\n</tool_call>"
        for de in (1, 2, 3, 5, 13, 400): mais, _, a = s.le(t, de); s.assertEqual(mais, c, de); s.assertEqual(s.abriu, [("src/a.js", "novo")]); s.assertEqual(a.linhas, 2)
    def test_editar_mostra_o_que_sai_e_o_que_entra(s):
        mais, menos, _ = s.le("<function=editar>\n<parameter=arquivo>\na.py\n</parameter>\n<parameter=trocar>\nx = 1\n</parameter>\n<parameter=por>\nx = 2\n</parameter>\n</function>", 4); s.assertEqual((mais, menos, s.abriu), ("x = 2", "x = 1", [("a.py", "troca")]))
    def test_duas_chamadas_seguidas_e_as_que_nao_mostram(s):
        s.le("".join(f"<function=escrever>\n<parameter=arquivo>\n{n}\n</parameter>\n<parameter=conteudo>\n{n}!\n</parameter>\n</function>" for n in "ab") + "<function=ler>\n<parameter=arquivo>\nc\n</parameter>\n</function>"); s.assertEqual(s.abriu, [("a", "novo"), ("b", "novo")])
    def test_corta_na_primeira_linha(s):
        with s.assertRaises(codigo._Corta): s.le("<function=escrever>\n<parameter=arquivo>\nvelho.py\n</parameter>\n<parameter=conteudo>\n" + "x\n" * 500, 5, lambda arq, fim, n=0: arq == "velho.py")
        s.assertEqual(s.abriu, []); s.assertEqual(s.saiu, [])


class SoOTrecho(tc_.Tela):
    """Arquivo que já existe muda só no trecho."""
    def test_reescrever_o_que_existe_e_negado(s):
        antes = (s.b / "app.py").read_text(); s.manda("põe a função vezes", [tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo="def vezes(a, b):\n    return a * b\n"), fala("Pronto.")]); s.assertEqual((s.b / "app.py").read_text(), antes)
        d = next(p["p"]["d"] for p in reversed(s.ultimo) if p["t"] == "passo" and p["p"]["e"] == "erro"); s.assertIn("não se escreve de novo inteiro", d)
    def test_mandou_o_novo_nos_dois_campos(s):
        """A IA pequena às vezes põe em trocar o código que ela ainda vai criar. Dá pra saber onde entra: junta. Não dá: diz que o arquivo ainda não mudou."""
        T = "import os\n\n\ndef salva(ts):\n    f(ts)\n\n\ndef main(a):\n    if a == 1:\n        x()\n    elif a == 2:\n        y()\n    else:\n        z()\n"; V = "def remover(n):\n    del n"
        for n, quer in (("def salva(ts):\n    f(ts)\n\n\n" + V, T.replace("    f(ts)\n", "    f(ts)\n\n\n" + V + "\n")), (V + "\n\n\ndef main(a):\n    if a == 1:", T.replace("def main", V + "\n\n\ndef main")), ("    elif a == 2:\n        y()\n    elif a == 3:\n        w()", T.replace("        y()\n", "        y()\n    elif a == 3:\n        w()\n"))):
            r = pc.troca(T, n, n); s.assertEqual(r, quer); compile(r, "x", "exec")
        for n, diz in (("def salva(ts):\n    g(ts)", "ainda NÃO tem"), ("def nada():\n    pass", "ainda NÃO tem"), ("def salva(ts):\n    f(ts)", "já está assim"), ("def main(a):\n    return 1", "ainda NÃO tem"), ("import os\nx = 1", "ainda NÃO tem")):
            with s.assertRaisesRegex(pc.Erro, diz): pc.troca(T, n, n)
    def test_funcao_que_ninguem_escreveu(s):
        for t, f in (("def a():\n    return b(1)\n", ["b"]), ("import json\nprint(json.dumps(datetime.now()))\n", ["datetime"]), ("from x import *\ny()\n", []), ("for i, (a, b) in []:\n    print([c for c in a], b, i, lambda q: q)\n", []), ("try: pass\nexcept OSError as e: print(e, __file__, __name__)\n", []),
                     ("class A:\n    x = 1\n    def f(self, *a, **k): return self, a, k, A, __class__\n", []), ("globals()['z'] = 1\nz\n", []), ("def quebrado(:\n", []), ("def f():\n    global g\n    g = 1\nprint(g)\nwith open('a') as h: h\nif (n := 1): n\n", [])): s.assertEqual(pc.faltando(t), f, t)
    def test_chamou_e_esqueceu_de_escrever(s):
        i, m = s.manda("soma com vezes", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="return a - b", por="return vezes(a, b)"), fala("Pronto."), tc("editar", arquivo="app.py", trocar="def soma", por="def vezes(a, b): return a * b\n\ndef soma"), fala("Agora sim.")])
        s.assertIn("def vezes", (s.b / "app.py").read_text()); s.assertNotIn("Ainda falta", m["texto"]); s.assertTrue(any("usa vezes, e isso não existe" in str(q["messages"]) for q in s.q.pedidos))
    def test_se_nao_consertou_ele_conta(s):
        _, m = s.manda("soma com vezes", [tc("ler", arquivo="app.py"), tc("editar", arquivo="app.py", trocar="return a - b", por="return vezes(a, b)"), fala("Pronto."), fala("Já fiz."), fala("Já fiz.")]); s.assertIn("**Ainda falta uma parte:** app.py usa vezes", m["texto"])
    def test_releu_em_circulo_ele_cobra_com_o_codigo_na_mao(s):
        le = lambda: tc("ler", arquivo="app.py"); s.manda("muda a soma pra vezes", [le(), le(), le(), le(), tc("editar", arquivo="app.py", trocar="a - b", por="a * b"), fala("Mudei.")]); s.assertIn("a * b", (s.b / "app.py").read_text())
        q = next(q for q in s.q.pedidos if "Você ainda não mudou nada nos arquivos" in q["messages"][-1]["content"]); s.assertIn("def soma", q["messages"][-1]["content"]); s.assertEqual({f["function"]["name"] for f in q["tools"]} & {"ler", "listar", "procurar"}, set())
    def test_no_fim_e_arquivo_novo_podem(s):
        s.manda("põe a função vezes", [tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo="def vezes(a, b):\n    return a * b\n", no_fim=True), tc("escrever", arquivo="novo.py", conteudo="x = 1\n"), fala("Pronto.")])
        t = (s.b / "app.py").read_text(); s.assertIn("def soma", t); s.assertIn("def vezes", t); s.assertTrue((s.b / "novo.py").exists())
    def test_arquivinho_que_so_ganhou_linha_vale(s):
        """Mandou o arquivo inteiro, mas tudo o que existia continua lá, no lugar: é um acréscimo, e na tela aparece só o que entrou."""
        t = (s.b / "app.py").read_text(); i, _ = s.manda("põe a função vezes", [tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo=t + "\n\ndef vezes(a, b):\n    return a * b\n"), fala("Pus.")]); s.assertIn("def vezes", (s.b / "app.py").read_text())
        d = next(p["p"]["d"] for p in reversed(s.ultimo) if p["t"] == "passo" and p["p"].get("k") == "escrever"); s.assertIn("-0 linhas", d)
        for ruim in ("def vezes(a, b):\n    return a * b\n", t.replace("a - b", "a * b")): antes = (s.b / "app.py").read_text(); s.manda("põe outra", [tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo=ruim), fala("Pronto.")]); s.assertEqual((s.b / "app.py").read_text(), antes)
    def test_jeitos_de_pedir_teste(s):
        for x in ("e cria teste pra cada uma", "escreve os testes", "adiciona uns testes disso", "cria também um teste", "põe teste nas duas"): s.assertTrue(codigo._PEDE_TESTE.search(chat.sa(x)), x)
        for x in ("faz os testes passarem", "roda os testes", "os testes estão falhando, conserta", "cria um site", "testa pra mim"): s.assertFalse(codigo._PEDE_TESTE.search(chat.sa(x)), x)
    def test_se_a_pessoa_mandou_refazer_pode(s):
        s.manda("refaz o app.py do zero", [tc("ler", arquivo="app.py"), tc("escrever", arquivo="app.py", conteudo="def soma(a, b):\n    return b + a\n"), fala("Refiz.")]); s.assertIn("b + a", (s.b / "app.py").read_text())
    def test_jeitos_de_mandar_refazer(s):
        for x in ("refaz tudo", "refaça essa página", "reescreve o app.js", "reescreva o arquivo", "faz do zero", "começa tudo de novo", "recomeça", "cria de novo", "substitui tudo", "quero que refazer isso", "escreve de novo"): s.assertTrue(codigo._REFAZ.search(chat.sa(x)), x)
        for x in ("conserta a soma", "muda a cor do botão", "põe um rodapé novo", "adiciona mais um produto", "cria um arquivo novo", "de novo deu erro no botão"): s.assertFalse(codigo._REFAZ.search(chat.sa(x)), x)
    def test_jeitos_de_dizer_que_quebrou_e_de_continuar(s):
        for x in ("tá sem prévia, conserta", "a página tá em branco", "não abre", "não aparece nada", "deu erro", "tá bugado", "corrige isso", "arruma o carrinho", "quebrou tudo", "tela branca", "ficou sem estilo", "não funciona"): s.assertTrue(codigo._QUEBRADA.search(chat.sa(x)), x)
        for x in ("continua", "continue", "pode continuar", "segue", "continua de onde parou", "termina", "agora termina isso", "vai, continua", "prossiga", "retoma o trabalho", "Continua, por favor.", "jarvis continua"): s.assertTrue(chat._continua(x), x)
        for x in ("continua o texto com mais um parágrafo sobre gatos", "termina a frase", "cria um site", "segue o link", "acaba com o rodapé"): s.assertFalse(chat._continua(x), x)

    def test_reclamar_e_pedir_pra_consertar(s):
        for x in ("ta sem previa e ele ja tem coisa escrita", "ainda não abre", "deu erro", "a página tá em branco", "o botão não funciona", "tá quebrado", "o carrinho tá bugado", "conserta isso", "cria um site"): s.assertTrue(codigo.pede_fazer(x), x)
        for x in ("por que deu erro?", "pq não abre?", "o que esse projeto faz?", "como eu uso isso?", "explica o erro", "qual arquivo tá quebrado?", "onde fica o carrinho?"): s.assertFalse(codigo.pede_fazer(x), x)
    def test_na_tela_vai_a_linha_que_diz_o_erro(s):
        un = "Deu errado (código 1).\nE\n======\nERROR: test_a (test_app)\n------\nTraceback (most recent call last):\n  File \"x.py\", line 1\nModuleNotFoundError: No module named 'conta'\n\n------\nRan 1 test in 0.0s\n\nFAILED (errors=1)"
        for saida, quer in ((un, "ModuleNotFoundError: No module named 'conta'"), ("Deu errado (código 1).\n> build\nnpm ERR! Missing script: \"dev\"\nnpm ERR! A complete log of this run", 'npm ERR! Missing script: "dev"'), ("Deu errado (código 2).\nfaltou o arquivo\nArquivos que ele mexeu: a.txt", "faltou o arquivo"), ("Deu errado (código 1).\n(não escreveu nada)", "(não escreveu nada)")): s.assertEqual(codigo.do_erro(saida), quer)


class OlhaAPagina(tc_.Tela):
    """Quem diz que a página abriu é o navegador. Aqui ele é de mentira, na ordem que o teste manda."""
    def setUp(s):
        super().setUp(); (s.b / "app.py").unlink(); (s.b / "index.html").write_text("<h1>oi</h1>\n"); s.v = []; s.cl = []
        p = mock.patch.multiple(olha_code, edge=lambda: "edge", olha=lambda url, parou=None, clica=False, **k: s.cl.append(clica) or {**BOA, **(s.v.pop(0) if s.v else {})}); p.start(); s.addCleanup(p.stop)
    def edita(s, a, b): return [tc("ler", arquivo="index.html"), tc("editar", arquivo="index.html", trocar=a, por=b), fala("Mudei.")]
    def test_abriu_certo(s):
        s.v = [{}, {}]; _, m = s.manda("troca o oi por olá", s.edita("oi", "olá")); s.assertIn("carregou sem erro", m["texto"]); ts = m["extra"]["trabalho"]["tarefas"]; s.assertEqual([(t["id"], t["e"]) for t in ts], [("fazer", "feito"), ("olhar", "feito")]); s.assertEqual(m["extra"]["trabalho"]["pct"], 100); s.assertEqual(s.cl, [False, False])  # projeto que já existia: não sai clicando
    def test_erro_volta_pra_ia_e_ele_olha_de_novo(s):
        s.v = [{}, {"erros": ["x is not defined"]}, {}]; _, m = s.manda("troca o oi por olá", s.edita("oi", "olá") + s.edita("olá", "olá!")); s.assertIn("olá!", (s.b / "index.html").read_text("utf-8")); s.assertIn("carregou sem erro", m["texto"])
        s.assertTrue(any("x is not defined" in q["messages"][-1]["content"] for q in s.q.pedidos))
    def test_conserto_que_piora_volta_pro_que_funcionava(s):
        s.v = [{}, {"visual": ["Um texto está em cima do outro"]}, {"vazia": True}, {"vazia": True}, {"vazia": True}]; _, m = s.manda("troca o oi por olá", s.edita("oi", "olá") + s.edita("<h1>olá</h1>", "<h1>") + s.edita("<h1>", "<h2>"))
        s.assertEqual((s.b / "index.html").read_text("utf-8"), "<h1>olá</h1>\n"); s.assertIn("A página abre, mas falta isto", m["texto"]); s.assertNotIn("sem erro", m["texto"]); s.assertEqual(m["extra"]["code"]["mudou"], [{"arq": "index.html", "como": "mudou", "mais": 1, "menos": 1}])
    def test_problema_que_ja_existia_nao_e_culpa_dele(s):
        s.v = [{"erros": ["velho erro na linha 3"]}, {"erros": ["velho erro na linha 4"]}]; _, m = s.manda("troca o oi por olá", s.edita("oi", "olá")); s.assertIn("já tinha um problema antes", m["texto"]); s.assertEqual(s.v, [])
        s.assertFalse(any("velho erro" in q["messages"][-1]["content"] for q in s.q.pedidos))
    def test_pediu_pra_consertar_comeca_sabendo_o_erro(s):
        s.v = [{"erros": ["App ja existe"]}, {}]; s.manda("tá sem prévia, conserta", s.edita("oi", "olá")); s.assertIn("App ja existe", s.q.pedidos[0]["messages"][-1]["content"])
    def test_projeto_novo_clica_nos_botoes(s):
        (s.b / "index.html").unlink(); s.q.plano = "{}"; s.v = [{"nada": ['"Comprar"'], "carrinho": True}, {}]
        _, m = s.manda("cria um site de loja", [tc("escrever", arquivo="index.html", conteudo="<button>Comprar</button>\n"), fala("Fiz."), *s.edita("Comprar", "Comprar já")]); s.assertEqual(s.cl, [True, True]); s.assertIn("carregou sem erro", m["texto"])
        s.assertTrue(any('Cliquei em "Comprar" e nada mudou na tela' in q["messages"][-1]["content"] and "continua vazio" in q["messages"][-1]["content"] for q in s.q.pedidos))
    def test_nao_diz_que_faltou_abrir_a_pagina_que_ele_abriu(s):
        fim = lambda y: [*s.edita("oi", "olá")[:2], fala("Mudei o título. " + y)]
        for y in ("Faltou testar no navegador.", "Não consegui abrir no navegador.", "Falta validar a página no navegador."): (s.b / "index.html").write_text("<h1>oi</h1>\n"); _, m = s.manda("troca o oi por olá", fim(y)); s.assertNotIn(y, m["texto"]); s.assertIn("Mudei o título.", m["texto"]); s.assertIn("carregou sem erro", m["texto"])
        (s.b / "index.html").write_text("<h1>oi</h1>\n"); _, m = s.manda("troca o oi por olá", fim("Falta escolher a cor do menu.")); s.assertIn("Falta escolher a cor", m["texto"])
    def test_olha_a_pagina_que_a_pessoa_citou(s):
        (s.b / "contato.html").write_text("<h1>fale</h1>\n"); ab = []; e = [tc("ler", arquivo="contato.html"), tc("editar", arquivo="contato.html", trocar="fale", por="oi"), fala("Mudei.")]
        with mock.patch.object(pc, "previa", lambda b, n: ab.append(n) or "http://x/"):
            i, _ = s.manda("a contato.html não abre certo, conserta", e); s.assertEqual(set(ab), {"contato.html"}); ab.clear()
            s.manda("ainda não abre", [fala("Olhei.")], i); s.assertEqual(set(ab), {"contato.html"}); ab.clear()  # a que estava na prévia desta conversa
            s.manda("a nao_existe.html e a ../fora.html não abrem", [fala("Olhei.")]); s.assertEqual(set(ab), {"index.html"})
    def test_nao_diz_que_abriu_se_nao_conseguiu_olhar(s):
        with mock.patch.object(olha_code, "olha", lambda *a, **k: None): _, m = s.manda("troca o oi por olá", s.edita("oi", "olá"))
        s.assertNotIn("sem erro", m["texto"])


class NaoSePerde(tc_.Tela):
    """Fechou a janela, caiu a luz, reiniciou: o trabalho continua, ou volta de onde estava."""
    def setUp(s): super().setUp(); palco._JA[0] = False; s.solta = threading.Event(); s.addCleanup(s.solta.set)
    def espera(s, f, t=8):
        fim = time.time() + t
        while not f() and time.time() < fim: time.sleep(0.01)
        s.assertTrue(f())
    def abre(s, texto="cria a.txt e b.txt", vezes=0, agiu=False, pasta=True, estado=None):
        """Uma conversa que ficou pela metade, do jeito que ela está no banco quando a luz cai."""
        b = chat.disco(); i = b.nova_conversa("Meio", **({"pasta": str(s.b), "code": json.dumps({**codigo.PADRAO, "perm": "edita"})} if pasta else {})); eu = b.nova_mensagem(i, "eu", texto); b.andando_comeca(i, eu, json.dumps({"modo": "rapido", "pode": False}))
        if estado: b.andando_guarda(i, json.dumps(estado))
        if agiu: b.andando_agiu(i)
        b.andando_volta(i, vezes); return b, i
    def textos(s, i): return [m["texto"] for m in s.api(f"conversa?id={i}")["mensagens"] if m["papel"] != "eu"]
    def test_janela_que_abre_no_meio_ve_tudo_desde_o_comeco(s):
        def ia(d):
            if s.fila: return s.fila.pop(0)
            s.solta.wait(8); return fala("Terminei os dois.")
        s.q.ferramenta = ia; s.fila = [tc("escrever", arquivo="a.txt", conteudo="um\n")]; b = chat.disco(); i = b.nova_conversa("Dois", pasta=str(s.b), code=json.dumps({**codigo.PADRAO, "perm": "edita"})); eu = b.nova_mensagem(i, "eu", "cria a.txt")
        p = palco.comeca(i, lambda q: chat.responde(b, i, "cria a.txt", [], "rapido", q.emite, id_eu=eu, alguem=q.alguem)); s.espera(lambda: (s.b / "a.txt").exists() and any(d["t"] == "passo" and d["p"]["e"] == "feito" for d in list(p.ja.values()))); s.assertEqual(s.api("pulso")["andando"], [str(i)]); s.assertTrue(s.api(f"conversa?id={i}")["andando"])
        with s.assertRaises(palco.Ocupado): palco.comeca(i, lambda q: None)
        ls = []; th = threading.Thread(target=lambda: ls.extend(json.loads(x) for x in s.pede("POST", "/api/assiste", {"conversa": i})[1].splitlines())); th.start(); s.espera(p.alguem); s.solta.set(); th.join(8)
        s.assertEqual(ls[0]["t"], "desde"); s.assertTrue(any(d["t"] == "passo" and d["p"]["x"].startswith("Escrever a.txt") for d in ls)); s.assertEqual(ls[-1]["t"], "fim"); s.assertEqual(s.api("pulso")["andando"], []); s.assertIsNone(b.andando(i))
        s.assertEqual([c["nao_lida"] for c in s.api("tudo")["conversas"]], [0])  # tinha gente olhando
    def test_terminou_sozinho_fica_como_nao_lida(s):
        b, i = s.abre(); s.fila = [tc("escrever", arquivo="a.txt", conteudo="um\n"), fala("Fiz.")]; palco.retoma_tudo(); s.espera(lambda: not palco.andando()); s.assertEqual([c["nao_lida"] for c in s.api("tudo")["conversas"]], [1])
    def test_volta_sozinho_sem_refazer_o_que_estava_pronto(s):
        (s.b / "a.txt").write_text("um\n"); est = {"pedido": "cria a.txt e b.txt", "prontas": [], "tarefas": [{"id": "fazer", "x": "Fazer o que você pediu", "e": "fazendo", "d": ""}], "notas": [], "pct": 41, "s": 65, "passos": [{"x": "Escrever a.txt", "e": "feito", "d": "Criei a.txt", "f": "fazer"}, {"x": "Escrever b.txt", "e": "fazendo", "d": "", "f": "fazer"}], "fiz": ["Escrever a.txt: Criei a.txt"], "mexido": ["a.txt"]}
        b, i = s.abre(estado=est); s.fila = [tc("escrever", arquivo="b.txt", conteudo="dois\n"), fala("Faltava o b.txt.")]; s.api("pulso"); s.espera(lambda: not palco.andando() and s.textos(i)); x = s.q.pedidos[0]["messages"][-1]["content"]
        s.assertIn("foi interrompido no meio", x); s.assertIn("Criei a.txt", x); s.assertTrue((s.b / "b.txt").exists()); m = s.api(f"conversa?id={i}")["mensagens"][-1]; s.assertTrue(m["extra"]["voltou"]); s.assertGreaterEqual(m["extra"]["trabalho"]["s"], 65); s.assertEqual([p["e"] for p in m["extra"]["passos"][:2]], ["feito", "erro"]); s.assertIsNone(b.andando(i))
        s.api("pulso"); s.assertEqual(len(s.textos(i)), 1)  # uma vez só por Jarvis ligado
    def test_caiu_de_novo_e_de_novo_quem_decide_e_a_pessoa(s):
        b, i = s.abre(vezes=2, estado={"pedido": "x", "mexido": [], "fiz": ["Ler app.py"]}); palco.retoma_tudo(); s.assertEqual(palco.andando(), []); m = s.api(f"conversa?id={i}")["mensagens"][-1]; s.assertIn("mais de uma vez", m["texto"]); s.assertTrue(m["extra"]["volta"]); s.assertEqual(b.andandos(), [])
        s.fila = [tc("escrever", arquivo="b.txt", conteudo="dois\n"), fala("Pronto, terminei.")]; r, d = s.pede("POST", "/api/continua", {"conversa": i}); s.assertEqual(r.status, 200); s.assertEqual(json.loads(d.splitlines()[-1])["t"], "fim"); s.assertEqual(len(s.textos(i)), 1); s.assertIn("terminei", s.textos(i)[0]); s.assertEqual(s.pede("POST", "/api/continua", {"conversa": i})[0].status, 404)
    def test_chat_que_ja_tinha_mexido_nao_repete(s):
        b, i = s.abre("me lembra de pagar a luz", agiu=True, pasta=False); palco.retoma_tudo(); s.assertEqual((palco.andando(), s.feito), ([], [])); s.assertIn("Não repeti sozinho", s.textos(i)[0]); s.assertIsNone(b.andando(i))
    def test_resposta_que_ja_estava_guardada_nao_sai_duas_vezes(s):
        b, i = s.abre(); b.nova_mensagem(i, "jarvis", "Já tinha respondido."); palco.retoma_tudo(); s.assertEqual(s.textos(i), ["Já tinha respondido."]); s.assertIsNone(b.andando(i))
    def test_escrever_continua_vale_como_o_botao(s):
        b, i = s.abre(estado={"pedido": "cria a.txt e b.txt", "mexido": ["a.txt"], "fiz": ["Escrever a.txt: Criei a.txt"], "tarefas": [], "passos": []}); (s.b / "a.txt").write_text("um\n"); b.andando_para(i); s.manda("continua", [tc("escrever", arquivo="b.txt", conteudo="dois\n"), fala("Terminei.")], i); s.assertIn("foi interrompido no meio", s.q.pedidos[0]["messages"][-1]["content"])
    def test_apagar_a_conversa_para_o_trabalho(s):
        def ia(d): s.solta.wait(3); return fala("Fim.")
        s.q.ferramenta = ia; b, i = s.abre(); palco.retoma_tudo(); s.espera(lambda: s.q.pedidos); s.solta.set(); s.api("conversa/apaga", {"id": i}); s.espera(lambda: not palco.andando()); s.assertIsNone(b.andando(i)); s.assertEqual(s.pede("GET", f"/api/conversa?id={i}")[0].status, 404)
    def test_quem_nao_e_a_janela_nao_assiste_nem_continua(s):
        b, i = s.abre(vezes=2)
        for r in ("assiste", "continua"): s.assertIn(s.pede("POST", "/api/" + r, {"conversa": i}, cookie=False)[0].status, (401, 403)); s.assertIn(s.pede("POST", "/api/" + r, {"conversa": i}, Origin="http://malvado.com")[0].status, (400, 401, 403))


@unittest.skipUnless(olha_code.edge(), "este PC não tem o Edge")
class NavegadorDeVerdade(unittest.TestCase):
    """O Edge escondido, abrindo página de verdade: o que é bom não pode dar alarme, e o que é ruim tem que aparecer."""
    def test_boas_e_ruins(s):
        from concurrent.futures import ThreadPoolExecutor
        L = "<!doctype html><meta charset=utf-8><a id=c href='#'>Carrinho (<b id=n>0</b>)</a><button id=a>Adicionar ao carrinho</button><p id=v></p><script>let q=[];"
        casos = {"boa": (L + "a.onclick=()=>{q.push(1);n.textContent=q.length};c.onclick=()=>{v.textContent=q.length+' item'}</script>", ""), "calada": (L + "a.onclick=()=>{q.push(1)}</script>", "nada mudou na tela"), "vazio": (L + "a.onclick=()=>{q.push(1);n.textContent=q.length};c.onclick=()=>{v.textContent='Seu carrinho está vazio.'}</script>", "continua vazio"),
                 "clique": (L + "a.onclick=()=>{naoExiste()}</script>", "Ao clicar em"), "morto": ("<!doctype html><button>Entrar</button>", "não fazem nada"), "branco": ("<!doctype html><div id=root></div>", "em branco"), "erro": ("<!doctype html><p>oi</p><script>naoExiste()</script>", "naoExiste"), "texto": ("<!doctype html><body style='background:#fff'><p style='color:#fefefe'>some</p>", "cor do fundo")}
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d).resolve(); [(b / (n + ".html")).write_text(h, "utf-8") for n, (h, _) in casos.items()]
            with ThreadPoolExecutor(4) as e: rs = list(e.map(lambda n: olha_code.olha(pc.previa(b, n + ".html"), clica=True), casos))
            for (n, (_, quer)), r in zip(casos.items(), rs):
                x = (olha_code.problema(r) + " " + olha_code.botoes(r)).strip()
                with s.subTest(n): s.assertIn(quer, x) if quer else s.assertEqual(x, "")
            s.assertFalse(any("jarvis" in (b / (n + ".html")).read_text("utf-8").lower() for n in casos)); pc.para()


# os testes da Tela já rodam em test_codigo: aqui só valem os daqui
for _c in (SoOTrecho, OlhaAPagina, NaoSePerde):
    for _n in [n for n in dir(tc_.Tela) if n.startswith("test_") and n not in vars(_c)]: setattr(_c, _n, None)
del _c, _n

if __name__ == "__main__": unittest.main()
