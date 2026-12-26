"""O chat pai: entende o que a pessoa quer dele, divide, põe cada filho pra trabalhar, confere e conta o que aconteceu de verdade."""
import json, pathlib, re, threading, time, unittest
from unittest import mock
import chat, chefe, conversas, palco
from test_codigo import Tela as _Tela, fala

T = [{"id": 11, "n": 1, "titulo": "Carrinho de compras", "pedido": "Faz o carrinho com quantidade e total", "estado": "feito", "quem": {"nome": "Front-end"}}, {"id": 12, "n": 2, "titulo": "Checkout com Pix", "pedido": "Faz o checkout com Pix e cartão", "estado": "fazendo", "quem": {"nome": "Back-end"}},
     {"id": 13, "n": 3, "titulo": "Página de login", "pedido": "Faz a página de login", "estado": "espera", "quem": {"nome": "Front-end"}}, {"id": 14, "n": 4, "titulo": "Testes do frete", "pedido": "Cria os testes do cálculo de frete", "estado": "erro", "quem": {"nome": "Testes"}}]
FALAS = {
    "situacao": """como tá | como ta indo | e aí, como tá? | como estão as coisas | como tá o andamento | cm ta | status | qual o status | situação | me dá um resumo | o que falta | o que falta fazer | falta muito? | falta mt | quanto falta | quanto falta pra acabar
        já acabou? | acabou? | terminou? | já terminou tudo | tá pronto? | ficou pronto? | o que já foi feito | o que voces ja fizeram | o que ta rolando | quem ta fazendo o checkout | qual chat ta mexendo no login | andamento | progresso | quantas tarefas faltam
        me atualiza aí | novidades? | alguma novidade | a quantas anda | quantos por cento | e a porcentagem | mostra o andamento | cadê o resultado | como estão os chats | jarvis, como tá? | mano como que ta | fala aí, como tá indo o trabalho | qual a porcentagem""",
    "segue": """começa | pode começar | pode começar aí | manda ver | manda bala | bora | vai | vai lá | pode ir | toca | pode tocar | segue o plano | segue | continua | continua aí | continue de onde parou | pode continuar | aprovado | aprovado, pode começar | beleza, começa | ok, pode fazer
        sim | sim, pode | faz o resto | faz o que falta | faz as que faltam | termina | termina aí | termina o que falta | executa | executa o plano | dispara | retoma | prossiga | isso, começa | perfeito, manda ver | fechou, bora | show, pode começar | libera | go""",
    "plano": """só me mostra o plano de fazer o carrinho e o checkout | faz só o plano pra colocar login e testes | me mostra o plano antes de fazer o carrinho | não começa ainda, divide o carrinho e o login | como você dividiria criar a loja inteira com carrinho e login? | monta o plano pra refazer o site todo
        planeja o carrinho, o checkout e o login, sem fazer nada ainda | só divide aí: criar o carrinho, o login e os testes | quero ver o plano primeiro: criar login e carrinho | divide pra mim mas não faz nada ainda: criar banner e rodapé""",
    "sugere": """o que você sugere? | o que você faria agora? | o que dá pra melhorar? | o que eu faço agora | próximos passos | quais os próximos passos? | por onde eu começo? | me dá ideias | me dá umas sugestões | sugestões | tem algo pra melhorar? | o que vale a pena fazer
        o que falta melhorar | e agora? | me sugere algo | o que você recomenda | o que mais dá pra fazer | me recomenda alguma coisa | o que posso melhorar no site | da pra melhorar o que? ne o que vc sugere | ideias""",
    "novo": """faz o carrinho, o checkout com pix e a página de login | cria uma landing page pra pizzaria | conserta o botão que não abre o menu | adiciona tema escuro e muda a cor do cabeçalho | quero um carrinho de compras com cupom | coloca busca, filtro por preço e favoritos
        refatora o arquivo de rotas e escreve o readme | muda o texto do banner pra Frete grátis hoje | o site não carrega, arruma | preciso de uma página de contato com formulário | traduz o site pro inglês | deixa o site mais bonito e rápido | implementa login com google | o botão de comprar tá quebrado""",
    "papo": """o que esse projeto faz? | como funciona o carrinho? | quais arquivos cuidam do login? | esse projeto usa react? | me explica o checkout | oi | valeu | bom dia | qual a diferença entre as duas páginas | por que você escolheu o zustand?""",
}
ALVO = {
    "refaz": {1: "refaz a 1 | refaz a primeira | faz de novo o carrinho | refaz a tarefa 1 | carrinho de novo | refaça o carrinho de compras | tenta de novo a tarefa um", 4: "refaz a 4 | refaz a última | tenta de novo os testes | refaz os testes do frete | roda de novo a quarta | os testes de novo", None: "tenta de novo | refaz o que deu errado | refaz as que falharam | tenta de novo o que falhou | faz de novo | refaz tudo"},
    "tira": {3: "tira a 3 | tira a terceira | cancela o login | não precisa do login | remove a página de login | pula a 3 | deixa pra lá o login | esquece a tarefa 3 | exclui o login da lista | não faz o login | não quero mais o login", 2: "cancela o checkout | tira a 2 | cancela a segunda"},
    "para": {None: "para | para tudo | pausa | pausa aí | para aí | interrompe | chega | para todos os chats | segura aí", 2: "para o checkout | pausa a 2 | para a segunda"},
    "fala": {2: "fala pro checkout que o pix é na chave do cnpj | avisa pro checkout que tem que aceitar boleto | pede pra tarefa 2 usar a cor azul | diz pro chat 2 que o cartão é até 12x | no checkout, usa a cor verde | sobre o checkout: não aceita boleto | manda pro back-end que a rota é /pagar | fala com o checkout pra usar centavos",
             1: "fala pro carrinho que o frete é grátis acima de 200 | no carrinho, deixa o total em negrito | avisa a tarefa 1 que o cupom é PROMO10"},
}


class Entende(unittest.TestCase):
    def test_o_que_ela_quer(s):
        for quer, fs in FALAS.items():
            for f in re.split(r"\s*[|\n]\s*", fs):
                if quer == "segue" or f: s.assertEqual(chefe.entende(f, T)[0], quer, f)
    def test_de_que_tarefa(s):
        for quer, por in ALVO.items():
            for n, fs in por.items():
                for f in fs.split(" | "): a, t, m = chefe.entende(f, T); s.assertEqual((a, t and t["n"]), (quer, n), f); s.assertTrue(quer != "fala" or len(m) > 5, f)
        s.assertEqual(chefe.entende("Avisa pro checkout que a chave é CNPJ 00.000 e o nome é Ação", T)[2], "a chave é CNPJ 00.000 e o nome é Ação")  # com acento e maiúscula, do jeito dela
    def test_sem_tarefa_nenhuma(s):
        for f, quer in {"refaz o menu": "novo", "tira o banner da página": "novo", "para de mostrar o popup": "novo", "começa um projeto de blog": "novo", "sim": "papo", "como tá?": "situacao", "no carrinho, deixa o total em negrito": "novo"}.items(): s.assertEqual(chefe.entende(f, [])[0], quer, f)
    def test_o_que_nao_e_da_lista_vira_pedido(s):
        for f in ("tira o banner da página inicial", "para o carrossel quando passar o mouse", "remove o popup de cookies"): s.assertEqual(chefe.entende(f, T)[0], "novo", f)
    def test_no_chat(s):
        for f in ("pesquisa os 3 melhores celulares até 2 mil e monta uma tabela", "escreve um convite de festa e uma lista de compras", "compara o Kindle com o Kobo", "monta um plano de estudos de 30 dias"): s.assertEqual(chefe.entende(f, [], False)[0], "novo", f)
        for f in ("oi", "obrigado", "valeu demais"): s.assertEqual(chefe.entende(f, [], False)[0], "papo", f)


class Vazia(unittest.TestCase):
    def test_modelo_pra_preencher_nao_e_entrega(s):
        l = "- [Quantidade] de [Bebida]\n- [Item 2]\n- [Item 3]\n- Gelo"
        s.assertTrue(chat.vazia("faz uma lista de compras", l)); s.assertFalse(chat.vazia("me dá um modelo de lista de compras", l))
        for t in ("- [ ] Fechar as caixas\n- [ ] Avisar o síndico\n- [ ] Trocar a fechadura", "- 2 kg de arroz\n- 1 kg de feijão\n- sal [1]\n- óleo [2]", "Oi, [nome]. Preciso de folga em [data].", "- [Receita](https://x.com)\n- [Outra](https://y.com)\n- [Mais](https://z.com)"): s.assertFalse(chat.vazia("faz uma lista", t), t)


class Divide(unittest.TestCase):
    def test_quantas_partes(s):
        for f, n in {"- carrinho\n- login\n- testes": 3, "1. faz o carrinho\n2) muda a cor\n3 - cria o rodapé": 3, "faz o carrinho, o checkout com pix, a página de login e os testes": 4, "cria o carrinho com total e frete, a rota de login na API, a página de login e os testes do carrinho": 4, "preciso do carrinho com frete, do login com google e do painel do admin": 3, "quero um site com home, sobre e contato": 1, "cria um formulário com nome, e-mail e telefone": 1, "cria o carrinho e muda a cor do botão": 2, "Adiciona tema escuro. Depois conserta o menu. Escreve o readme": 3,
                     "muda a cor do botão pra azul": 1, "conserta o erro do login": 1, "cria uma página com o logo, o menu e o rodapé": 1, "o site não abre": 1, "faz uma landing page bonita pra uma pizzaria": 1, "coloca busca, filtro por preço e favoritos na loja": 1}.items(): s.assertEqual(len(chefe.partes(f)), n, (f, chefe.partes(f)))
        s.assertTrue(chefe.vale_dividir("- a tela\n- o login\n- os testes")); s.assertFalse(chefe.vale_dividir("muda a cor do botão"))
    def quem(s):
        b = conversas.Banco(":memory:"); s.addCleanup(b.fecha); b.poe_agentes(chat.agentes.DE_FABRICA); return b
    def test_o_agente_certo(s):
        b = s.quem(); p = b.projeto(b.novo_projeto("x", pasta="C:\\x")); q, dela = chefe.agentes_de(b, p, True)
        for f, k in {"cria os testes do carrinho": "testes", "procura falha de segurança no login": "seguranca", "escreve o README": "escritor", "o botão não funciona, conserta": "consertos", "cria a rota da API de pedidos": "servidor", "deixa a página mais bonita, com tema escuro": "designer", "cria a página de contato": "telas", "soma dois números": None}.items(): s.assertEqual((chefe.escolhe(f, q, dela, True) or {}).get("chave"), k, f)
        meu = b.grava_agente(None, "Mestre do Checkout", "Cuida de checkout com Pix", "x"); b.muda_projeto(p["id"], agentes=[meu]); q, dela = chefe.agentes_de(b, b.projeto(p["id"]), True); s.assertEqual(chefe.escolhe("faz o checkout com Pix", q, dela, True)["id"], meu)
        q, dela = chefe.agentes_de(b, {"agentes": []}, False); s.assertEqual({a["chave"] for a in q.values()}, {"escritor", "estudos", "pesquisador"})
    def faz(s, texto, tarefas, filhos=()):
        b = s.quem(); p = b.projeto(b.novo_projeto("Loja", pasta="C:\\x")); q, dela = chefe.agentes_de(b, p, True); return chefe.divide(texto, p, q, dela, True, "", filhos, lambda *a: json.dumps({"tarefas": tarefas}))
    def test_uma_coisa_so_nem_passa_pela_ia(s):
        r = s.faz("muda a cor do botão pra #ff0000", [{"titulo": "Errado", "pedido": "x"}]); s.assertEqual([x["pedido"] for x in r], ["muda a cor do botão pra #ff0000"])
    def test_o_que_a_ia_esquece_volta(s):
        r = s.faz("cria o carrinho com total em R$ 99,90 e o botão \"Fechar pedido\", depois cria a página de login e escreve o README", [{"titulo": "Carrinho", "pedido": "Crie o carrinho de compras.", "quem": "Front-end", "depois_de": [], "chat": 0}, {"titulo": "Login", "pedido": "Crie a página de login.", "quem": "Front-end", "depois_de": [1, 9, 2], "chat": 77}])
        s.assertEqual(len(r), 3); s.assertIn("README", r[2]["pedido"]); s.assertIn("R$ 99,90", r[0]["pedido"]); s.assertIn("Fechar pedido", r[0]["pedido"]); s.assertEqual((r[1]["depois_de"], r[1]["chat"]), ([0], 0)); s.assertEqual(r[0]["quem"]["chave"], "telas")
    def test_ia_que_entrega_lixo(s):
        for x in ([], [{"titulo": "x"}], [5], [{"pedido": ""}]): r = s.faz("cria o carrinho e conserta o menu e escreve o readme", x); s.assertEqual(len(r), 3); s.assertTrue(all(t["titulo"] and t["pedido"] for t in r))
    def test_no_maximo_seis_e_nada_se_perde(s):
        ps = ["o carrinho", "o login", "a busca", "o rodapé", "o banner", "o frete", "o cupom", "o blog"]; r = s.faz("\n".join("- cria " + p for p in ps), []); s.assertEqual(len(r), chefe.MAX); t = " ".join(x["pedido"] for x in r)
        for p in ps: s.assertIn(p.split()[1], t)
    def test_reaproveita_o_chat_que_ja_cuida(s):
        f = [{"id": 5, "nome": "Carrinho de compras", "fez": ""}, {"id": 6, "nome": "Página de login", "fez": ""}]; s.assertEqual(s.faz("muda a cor do carrinho de compras", [], f)[0]["chat"], 5); s.assertEqual(s.faz("cria o rodapé", [], f)[0]["chat"], 0)
        r = s.faz("cria o cupom no carrinho e cria o rodapé e muda o login", [{"titulo": "Cupom no carrinho", "pedido": "Coloque cupom no carrinho", "quem": "Front-end", "depois_de": [], "chat": 5}, {"titulo": "Rodapé", "pedido": "Crie o rodapé", "quem": "Front-end", "depois_de": [], "chat": 6}, {"titulo": "Login", "pedido": "Mude o login", "quem": "Jarvis", "depois_de": [], "chat": 6}], f); s.assertEqual([x["chat"] for x in r], [5, 0, 6])


class Conta(unittest.TestCase):
    def test_resultado_sai_do_que_aconteceu(s):
        m = lambda t="Fiz.", **x: {"texto": t, "extra": x}; mu = {"code": {"mudou": [{"arq": "a.js"}]}}
        for r, quer in ((None, "erro"), (m(erro=True), "erro"), (m(parou=True, volta=True), "parou"), (m(code={"mudou": [], "quebrou": "Erro na linha 3"}), "parou"), (m(**mu), "feito"), (m("Qual cor você quer no botão?"), "voce"), (m("Pronto. Quer que eu faça mais alguma coisa?", **mu), "feito"), (m("Mexi.\n\n**Os testes ainda falham.**", **mu), "parou"), (m("**Não mudei nenhum arquivo.** Já estava certo."), "parou")): s.assertEqual(chefe.resultado(r, True)[0], quer, r)
        s.assertEqual(chefe.resultado(m("Qual cor você quer?"), False)[0], "feito"); s.assertEqual(chefe.resultado(m("Qual cor você quer no botão?"), True)[1], "Qual cor você quer no botão?")
    def test_resumo_sem_marcacao(s): s.assertEqual(chefe.resumo("## Feito\n\n**Criei** o carrinho em `a.js` [1].\n```js\nx\n```\n- Total soma certo."), "Feito Criei o carrinho em a.js . Total soma certo.".replace(" .", " ."))
    def test_situacao(s):
        fs = [{"n": 1, "titulo": "A", "e": "feito", "d": "", "pct": 100}, {"n": 2, "titulo": "B", "e": "fazendo", "d": "Editando x.js", "pct": 50}, {"n": 3, "titulo": "C", "e": "espera", "d": "", "pct": 0}, {"n": 4, "titulo": "D", "e": "voce", "d": "Qual cor?", "pct": 0}]; t = chefe.situacao(fs)
        for x in ("38%", "1 de 4 pronta", "2. B (Editando x.js, 50%)", "3. C", "Precisa de você", "Qual cor?"): s.assertIn(x, t)
        s.assertIn("nenhuma tarefa", chefe.situacao([]))


class Tela(_Tela):
    """Pela porta da frente. Os filhos são de verdade; quem responde neles é um motor de mentira que mexe em arquivo de verdade."""
    def setUp(s):
        super().setUp(); s.i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; s.pai = s.api("chefe/abre", {"projeto": s.i})["id"]; s.fez, s.junto, s.faz, s.trava = [], [0, 0], {}, threading.Lock(); s.plano = None; s.espera = 0.05
        def motor(b, c, texto, arquivos, emite, id_eu, r, pode, mais="", volta=None):
            with s.trava: s.junto[0] += 1; s.junto[1] = max(s.junto)
            s.fez.append({"texto": texto, "sis": mais, "volta": bool(volta), "conversa": c["id"], "agente": (r["extra"].get("agente") or {}).get("nome")}); emite({"t": "etapa", "x": "Mexendo"}); emite({"t": "w", "k": "pct", "v": 40})
            try:
                f = next((v for k, v in s.faz.items() if k in texto), None)
                if f: f(b, c, texto, emite, r); return
                fim = time.time() + s.espera
                while time.time() < fim:
                    if chat.PARAR.is_set(): b.andando_guarda(c["id"], '{"pedido": "x"}'); raise chat.Parou
                    time.sleep(.01)
                n = f"arq{len(s.fez)}.js"; r["extra"]["code"] = {"mudou": [{"arq": n, "como": "novo", "mais": 1, "menos": 0}]}; chat._diz(r, emite, f"Terminei: {texto[:40]}.")
            finally:
                with s.trava: s.junto[0] -= 1
        def curta(sis, q, *a): return json.dumps({"tarefas": s.plano}) if sis == chefe._SIS and s.plano else ""
        for p in (mock.patch("codigo.responde", motor), mock.patch.object(chat, "_curta", curta)): p.start(); s.addCleanup(p.stop)
    def fala(s, x, **k): r, d = s.pede("POST", "/api/manda", {"conversa": s.pai, "texto": x, "modo": "rapido", "janela": True, **k}); s.assertEqual(r.status, 200, d); s.ls = [json.loads(l) for l in d.splitlines()]; return s.ls[-1]["m"]
    def fundo(s, x):
        q = {}; t = threading.Thread(target=lambda: q.update(m=s.fala(x)), daemon=True); t.start(); return t, q
    def ate(s, f, seg=8):
        fim = time.time() + seg
        while time.time() < fim:
            if f(): return True
            time.sleep(.02)
        s.fail("demorou demais")
    def eq(s): return {x["titulo"]: x["e"] for x in s.api(f"conversa?id={s.pai}")["equipe"]}
    TRES = "- cria o carrinho\n- cria a página de login\n- escreve o README"

    def test_oferta_nao_inventa_defeito(s):
        (s.b / "app.js").write_text("const a = 1;\n" * 400, "utf-8"); vi = []
        def curta(sis, q, *a):
            if sis != chefe._SIS_SUGERE: return ""
            vi.append(q); return json.dumps({"passos": [{"titulo": "Corrigir erro de sintaxe no script", "porque": "O código está cortado no final do arquivo", "pedido": "Fecha", "arquivo": "app.js"}, {"titulo": "Adicionar busca na lista", "porque": "A lista não tem filtro", "pedido": "Cria a busca", "arquivo": "app.js"}, {"titulo": "Ligar o banco", "porque": "Não tem", "pedido": "Liga", "arquivo": "inventado.js"}]})
        with mock.patch.object(chat, "_curta", curta): m = s.fala("o que você sugere?")
        s.assertIn("mostrei só o começo", vi[0]); s.assertEqual([o["x"] for o in m["extra"]["ofertas"] if o.get("arq")], ["Adicionar busca na lista"])
    def test_um_por_projeto(s):
        s.assertEqual(s.api("chefe/abre", {"projeto": s.i})["id"], s.pai); c = s.api(f"conversa?id={s.pai}"); s.assertEqual((c["chefe"], c["nome"], c["projeto"], c["pasta"], c["equipe"]), (1, "Chat pai", s.i, str(s.b), [])); s.nega("chefe/abre", {"projeto": 999}, 404)
    def test_divide_faz_confere_e_conta(s):
        m = s.fala(s.TRES); eq = m["extra"]["equipe"]; s.assertEqual([x["e"] for x in eq], ["feito"] * 4); s.assertEqual(eq[-1]["tipo"], "confere"); s.assertEqual([x["quem"]["nome"] for x in eq], ["Front-end", "Front-end", "Redator", "Testes"]); s.assertEqual(s.junto[1], 1)  # na mesma pasta, um de cada vez
        s.assertIn("as 3 tarefas acabaram", m["texto"]); s.assertIn("conferi tudo junto", m["texto"]); s.assertEqual([f["conversa"] for f in s.fez], [x["filho"] for x in eq]); s.assertEqual(s.fez[0]["agente"], "Front-end")
        s.assertIn("Isto é dos outros chats", s.fez[0]["sis"]); s.assertIn("Já ficou pronto", s.fez[2]["sis"]); s.assertIn("arq1.js", s.fez[2]["sis"]); s.assertTrue(any(l["t"] == "w" and l.get("k") == "equipe" and any(x["e"] == "fazendo" for x in l["v"]) for l in s.ls))
        d = s.api("tudo"); f = [c for c in d["conversas"] if c["pai"] == s.pai]; s.assertEqual(len(f), 4); s.assertEqual({c["projeto"] for c in f}, {s.i}); s.assertEqual({c["nao_lida"] for c in f}, {0})
        s.assertIn("100%", s.fala("como tá?")["texto"]); s.assertEqual(len(s.fez), 4)
    def test_uma_coisa_so_vai_pra_um_so(s): m = s.fala("muda a cor do botão pra azul"); s.assertEqual(len(m["extra"]["equipe"]), 1); s.assertTrue(m["texto"].startswith("Pronto, em"))
    def test_reaproveita_o_mesmo_chat(s):
        s.fala("cria o carrinho de compras"); a = s.fez[0]["conversa"]; s.fala("muda a cor do carrinho de compras"); s.assertEqual(s.fez[1]["conversa"], a); s.assertEqual(len([m for m in s.api(f"conversa?id={a}")["mensagens"] if m["papel"] == "eu"]), 2)
    def test_so_o_plano_e_depois_comeca(s):
        m = s.fala("me mostra o plano antes:\n" + s.TRES); s.assertTrue(m["extra"]["planopai"]); s.assertEqual(s.fez, []); s.assertIn("Tirei", s.fala("tira a 2")["texto"]); s.assertEqual(s.eq(), {"Carrinho": "espera", "README": "espera"}); m = s.fala("pode começar"); s.assertEqual([x["e"] for x in m["extra"]["equipe"]], ["feito"] * 3)
    def test_so_planejar_nao_mexe(s):
        s.api("code/muda", {"id": s.pai, "code": {"perm": "plano"}}); s.assertTrue(s.fala(s.TRES)["extra"]["planopai"]); s.assertIn("Só planejar", s.fala("pode começar")["texto"]); s.assertEqual(s.fez, [])
        s.api("code/muda", {"id": s.pai, "code": {"perm": "edita"}}); s.fala("pode começar"); s.assertEqual(len(s.fez), 4); s.assertEqual(json.loads(chat.disco().conversa(s.fez[0]["conversa"])["code"])["perm"], "edita")
    def test_um_que_da_errado_nao_segura_os_outros(s):
        def quebra(*a): raise ValueError("x")
        s.plano = [{"titulo": "Carrinho", "pedido": "Crie o carrinho", "quem": "Front-end", "depois_de": [], "chat": 0}, {"titulo": "Cupom", "pedido": "Crie o cupom no carrinho", "quem": "Front-end", "depois_de": [1], "chat": 0}, {"titulo": "README", "pedido": "Escreva o README", "quem": "Redator", "depois_de": [], "chat": 0}]
        s.faz["Crie o carrinho"] = quebra; m = s.fala("cria o carrinho, cria o cupom no carrinho e escreve o README"); s.assertEqual(s.eq(), {"Carrinho": "erro", "Cupom": "espera", "README": "feito"}); s.assertIn("Não terminou", m["texto"]); s.assertIn("Ficou esperando", m["texto"]); s.assertTrue(m["extra"]["volta"]); s.assertIn("Refaz a tarefa 1", [o.get("manda") for o in m["extra"]["ofertas"]])
        s.faz.clear(); s.fala("refaz o carrinho"); s.assertEqual(set(s.eq().values()), {"feito"})
    def test_pergunta_do_filho_volta_pra_ela(s):
        s.faz["carrinho"] = lambda b, c, t, e, r: chat._diz(r, e, "Li tudo. Qual cor você quer no botão?") if "azul" not in t else (r["extra"].update(code={"mudou": [{"arq": "a.js"}]}), chat._diz(r, e, "Ficou azul."))
        m = s.fala("cria o carrinho"); s.assertIn("Qual cor você quer no botão?", m["texto"]); s.assertEqual(s.eq(), {"Carrinho": "voce"}); s.faz["azul"] = s.faz.pop("carrinho"); m = s.fala("azul"); s.assertEqual(s.eq(), {"Carrinho": "feito"}); s.assertEqual(s.fez[0]["conversa"], s.fez[1]["conversa"]); s.assertIn("Ficou azul", m["texto"])
    def test_parar_para_todos_e_continua_de_onde_estava(s):
        s.espera = 30; t, q = s.fundo(s.TRES); s.ate(lambda: s.fez); s.api("para", {"conversa": s.pai}); t.join(6); m = q["m"]; s.assertTrue(m["extra"]["parou"] and m["extra"]["volta"]); s.assertEqual([x["e"] for x in m["extra"]["equipe"]], ["parou", "espera", "espera"]); s.ate(lambda: not palco.andando())
        s.espera = .02; r, d = s.pede("POST", "/api/continua", {"conversa": s.pai}); s.assertEqual(r.status, 200, d); s.assertEqual([x["e"] for x in json.loads(d.splitlines()[-1])["m"]["extra"]["equipe"]], ["feito"] * 4); s.assertTrue(s.fez[1]["volta"]); s.assertEqual(s.fez[0]["conversa"], s.fez[1]["conversa"])
    def test_parou_antes_de_ter_o_que_retomar(s):
        s.faz["login"] = lambda b, c, t, e, r: (_ for _ in ()).throw(chat.Parou()) if len(s.fez) < 3 else r["extra"].update(code={"mudou": [{"arq": "a.js"}]}) or chat._diz(r, e, "Fiz o login.")  # parou sem guardar estado nenhum
        s.fala("- cria o carrinho\n- cria a página de login"); s.fala("continua"); s.assertEqual(set(s.eq().values()), {"feito"})
        f = next(x["filho"] for x in s.api(f"conversa?id={s.pai}")["equipe"] if "login" in x["titulo"].lower()); ms = s.api(f"conversa?id={f}")["mensagens"]; s.assertEqual([m["papel"] for m in ms], ["eu", "jarvis"], ms); s.assertIn("Fiz o login", ms[1]["texto"])
    def test_falar_no_meio(s):
        s.espera = 1.2; t, q = s.fundo(s.TRES); s.ate(lambda: s.fez); d = lambda x: s.api("recado", {"conversa": s.pai, "texto": x}); d("como tá?"); d("tira a 3"); d("também cria o rodapé"); d("fala pro login que é com e-mail"); t.join(20); m = q["m"]; s.assertEqual(s.eq(), {"Carrinho": "feito", "Página de login": "feito", "Rodapé": "feito", "Conferir tudo junto": "feito"})
        s.assertTrue(any("com e-mail" in f["texto"] for f in s.fez)); s.assertEqual(len(m["extra"]["falas"]), 4); s.assertIn("0 de 3", m["extra"]["falas"][0]["r"]); s.assertFalse(any("README" in f["texto"] for f in s.fez)); s.assertEqual(len([x for x in s.api(f"conversa?id={s.pai}")["mensagens"]]), 2); s.nega("recado", {"conversa": s.pai, "texto": "oi"}, 404); s.nega("recado", {"conversa": s.fez[0]["conversa"], "texto": "oi"})
    def test_permissao_do_filho_aparece_no_pai(s):
        import caixa
        def pede(b, c, t, emite, r): x = caixa.Ctx(emite, chat.PARAR.is_set, True); x.alguem = r["alguem"]; s.resp = caixa.pergunta(x, "Rodar npm install?", "") if hasattr(caixa, "pergunta") else "sim"; r["extra"]["code"] = {"mudou": [{"arq": "a"}]}; chat._diz(r, emite, "Rodei.")
        s.faz["carrinho"] = pede; t, q = s.fundo("cria o carrinho"); s.ate(lambda: s.api("pulso")["esperando"]); p = palco.agora(s.pai); s.ate(lambda: any(k.startswith("pede") for k in p.ja)); x = next(v for k, v in p.ja.items() if k.startswith("pede")); s.assertEqual(x["quem"], "Carrinho"); s.api("decide", {"id": x["id"], "r": "sim"}); t.join(6); s.assertEqual(s.eq(), {"Carrinho": "feito"}); s.assertFalse(any(k.startswith("pede") for k in p.ja))
    def test_caiu_a_luz_no_meio(s):
        """O Jarvis fechou com um filho trabalhando: quando volta, o pai retoma, e o filho segue na mesma conversa."""
        s.espera = 30; t, q = s.fundo("cria o carrinho e cria a página de login"); s.ate(lambda: s.fez); b = chat.disco(); f = s.fez[0]["conversa"]; b.andando_guarda(f, '{"pedido": "x"}'); linhas = [dict(x) for x in b._le("select * from andando")]; ts = b.tarefas(s.pai); s.assertEqual({x["conversa"] for x in linhas}, {s.pai, f})
        s.api("para", {"conversa": s.pai}); t.join(6); s.ate(lambda: not palco.andando()); [b.apaga_mensagem(m["id"]) for c in (s.pai, f) for m in b.mensagens(c) if m["papel"] == "jarvis"]
        for x in linhas: b._faz("insert or replace into andando values(?,?,?,?,?,?,?,?)", *x.values())
        for x in ts: b.muda_tarefa(x["id"], estado=x["estado"], filho=x["filho"])
        s.espera = .02; palco._JA[0] = False; palco.retoma_tudo(); s.ate(lambda: s.api(f"conversa?id={s.pai}")["mensagens"][-1]["papel"] == "jarvis"); s.assertEqual(set(s.eq().values()), {"feito"}); s.assertEqual(s.fez[1]["conversa"], f); s.assertTrue(s.fez[1]["volta"]); s.assertEqual(len([m for m in b.mensagens(f) if m["papel"] == "eu"]), 1)
    def test_refazer_a_mensagem_nao_dobra_as_tarefas(s): s.fala("- cria o carrinho\n- cria o login"); r, d = s.pede("POST", "/api/refaz", {"conversa": s.pai, "janela": True}); s.assertEqual(r.status, 200, d); s.assertEqual(len(s.api(f"conversa?id={s.pai}")["equipe"]), 3)
    def test_apagar_o_pai_deixa_os_filhos(s):
        s.fala(s.TRES); f = s.fez[0]["conversa"]; s.api("conversa/apaga", {"id": s.fez[1]["conversa"]}); s.assertIsNone(s.api(f"conversa?id={s.pai}")["equipe"][1]["filho"]); s.api("conversa/apaga", {"id": s.pai}); c = s.api(f"conversa?id={f}"); s.assertEqual((c["pai"], c["projeto"]), (None, s.i)); s.assertEqual(chat.disco()._le("select * from tarefas"), []); s.assertNotEqual(s.api("chefe/abre", {"projeto": s.i})["id"], None)
    def test_oferece_so_o_que_e_verdade(s):
        for n in ("a.js", "b.js", "c.js"): (s.b / n).write_text("x = 1", "utf-8")
        o = s.fala("o que você sugere?")["extra"]["ofertas"]; s.assertIn("Criar os testes que faltam", [x["x"] for x in o])
        falso = lambda sis, q, *a: json.dumps({"passos": [{"titulo": "Arrumar o fantasma", "porque": "x", "pedido": "Arruma", "arquivo": "nao/existe.js"}, {"titulo": "Trocar o nome da função", "porque": "app.py tem soma que subtrai", "pedido": "Conserta a soma", "arquivo": "app.py"}]})
        with mock.patch.object(chat, "_curta", falso): o = s.fala("o que dá pra melhorar?")["extra"]["ofertas"]; s.assertIn("Trocar o nome da função", [x["x"] for x in o]); s.assertNotIn("Arrumar o fantasma", [x["x"] for x in o])
    def test_projeto_do_chat_tambem_tem(s):
        p = s.api("projeto/novo", {"nome": "Viagem"})["id"]; s.pai = s.api("chefe/abre", {"projeto": p})["id"]; quem = []
        def pensa(b, c, texto, cru, arqs, modo, emite, id_eu, marcado, r, *a): quem.append(c["id"]); time.sleep(.1); r["extra"]["fontes"] = [{"n": 1, "titulo": texto[:10], "site": "a.com", "url": "https://a.com/" + str(len(quem))}]; chat._diz(r, emite, f"Resposta de {texto[:20]} [1].")
        with mock.patch.object(chat, "_pensa", pensa), mock.patch.object(chat, "_agente", lambda b, c, ag, t, emite, i, r, *a: pensa(b, c, t, t, [], "", emite, i, "", r)): m = s.fala("- pesquisa os melhores hotéis\n- monta um roteiro de 3 dias\n- escreve uma lista do que levar")
        s.assertEqual([x["e"] for x in m["extra"]["equipe"]], ["feito"] * 3); s.assertEqual([f["n"] for f in m["extra"]["fontes"]], [1, 2, 3]); s.assertIn("[3]", m["texto"]); s.assertEqual(m["texto"].count("## "), 3); s.nega("conversa/muda", {"id": s.pai, "projeto": None})
    def test_a_outra_sessao_da_pasta_termina_antes(s):
        s.espera = .6; solta = s.pede; t = threading.Thread(target=lambda: solta("POST", "/api/manda", {"projeto": s.i, "texto": "muda o título", "modo": "rapido", "janela": False, "code": {"perm": "edita"}}), daemon=True); t.start(); s.ate(lambda: s.fez); s.fala("cria o carrinho"); s.assertEqual(s.junto[1], 1); s.assertEqual(len(s.fez), 2)


for _n in [n for n in dir(_Tela) if n.startswith("test_") and n not in Tela.__dict__]: setattr(Tela, _n, None)
del _Tela
if __name__ == "__main__": unittest.main()
