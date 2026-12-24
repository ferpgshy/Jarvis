"""Apagar no Code: ele marca durante o trabalho e pergunta uma vez só, com a lista inteira. O que outro arquivo ainda usa não sai."""
import json, pathlib, shutil, tempfile, threading, unittest
from unittest import mock
import caixa, chat, codigo, pasta_code as pasta
import test_codigo as tc_
from test_codigo import fala, tc


class QuemUsa(unittest.TestCase):
    def setUp(s): s.b = pathlib.Path(tempfile.mkdtemp()).resolve(); s.addCleanup(shutil.rmtree, s.b, True)
    def usa(s, *saem): return pasta.quem_usa(s.b, list(saem))
    def arqs(s, d):
        for n, t in d.items(): p = s.b / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, "utf-8")
    def test_import_de_react_com_arroba(s):
        s.arqs({"public/src/components/ui/input.tsx": "export function Input() {}\n", "public/src/components/ui/button.tsx": "x\n", "public/src/components/ui/Button.jsx": "x\n",
                "public/src/components/Cartao.jsx": "import { Input } from '@/components/ui/input';\nimport { Button } from '@/components/ui/button';\n", "public/src/App.jsx": "import Cartao from './components/Cartao.jsx';\n"})
        u = "public/src/components/ui/"; s.assertEqual(s.usa(u + "input.tsx"), {u + "input.tsx": ["public/src/components/Cartao.jsx"]})
        s.assertEqual(s.usa(u + "button.tsx"), {})  # sobra o Button.jsx, e o import continua achando
        s.assertEqual(set(s.usa(u + "button.tsx", u + "Button.jsx")), {u + "button.tsx", u + "Button.jsx"})
        s.assertEqual(s.usa(u + "input.tsx", "public/src/components/Cartao.jsx"), {"public/src/components/Cartao.jsx": ["public/src/App.jsx"]})  # quem usava também sai
    def test_dezenas_de_jeitos_de_usar(s):
        for quem, texto, qual in (("a.js", "import './x/tema.css'", "x/tema.css"), ("a.js", "import t from \"./x/util\"", "x/util.ts"), ("a.js", "export * from './x/util.js'", "x/util.js"), ("a.js", "const u = require('./x/util')", "x/util.js"), ("a.jsx", "const P = lazy(() => import('./pages/Loja'))", "pages/Loja.jsx"),
                                  ("a.ts", "import { h } from './hooks'", "hooks/index.ts"), ("a.ts", "import x from './x/util.js'", "x/util.ts"), ("i.html", "<script type=\"module\" src=\"/src/main.jsx\"></script>", "src/main.jsx"), ("i.html", "<link rel=\"stylesheet\" href=\"css/a.css?v=2\">", "css/a.css"), ("i.html", "<img src='img/foto um.png'>", "img/foto%20um.png"),
                                  ("a.css", "@import url(\"base.css\");", "base.css"), ("a.css", "body{background:url(img/fundo.png)}", "img/fundo.png"), ("src/dados.js", "export const p = [{ foto: '/img/a.webp' }]", "public/img/a.webp"), ("package.json", "{\"scripts\": {\"start\": \"node server.js\"}}", "server.js"),
                                  ("app.py", "from contas import soma", "contas.py"), ("app.py", "import os, contas as c", "contas.py"), ("app.py", "from pacote import contas", "pacote/contas.py"), ("pacote/a.py", "from .contas import soma", "pacote/contas.py"), ("app.py", "render_template('loja.html')", "templates/loja.html")):
            with s.subTest(texto):
                shutil.rmtree(s.b); s.b.mkdir()
                if "%20" in qual: texto = texto.replace("foto um", "foto%20um"); qual = qual.replace("%20", " ")
                s.arqs({qual: "x\n", quem: texto + "\n"}); s.assertEqual(s.usa(qual), {qual: [quem]})
    def test_o_que_nao_e_uso(s):
        for quem, texto, qual in (("a.js", "// import './velho.css'", "velho.css"), ("a.js", "/* antes: import './velho.css' */", "velho.css"), ("i.html", "<!-- <script src=\"velho.js\"></script> -->", "velho.js"), ("LEIAME.md", "Antes usava `velho.css`", "velho.css"), ("a.js", "import x from 'react'", "react.js"), ("a.js", "fetch('https://site.com/velho.js')", "velho.js"),
                                  ("a.js", "import './outro.css'", "velho.css"), ("a.py", "import velhos", "velho.py")):
            with s.subTest(texto): shutil.rmtree(s.b); s.b.mkdir(); s.arqs({qual: "x\n", quem: texto + "\n"}); s.assertEqual(s.usa(qual), {})
    def test_nada_pra_apagar(s): s.assertEqual(s.usa(), {})


class UmaPergunta(tc_.Tela):
    def setUp(s):
        super().setUp(); s.pediu, s.resposta = [], True
        def p(ctx, texto, detalhe="", chave="", libera=True):
            s.pediu.append((texto, detalhe, libera)); s.havia = sorted(x.name for x in s.b.iterdir()); return s.resposta() if callable(s.resposta) else s.resposta
        m = mock.patch.object(caixa, "pergunta", p); m.start(); s.addCleanup(m.stop)
        for n in ("a.css", "b.css", "c.css"): (s.b / n).write_text("x{}\n")
        (s.b / "tela.js").write_text("import './c.css'\nlet a = 1\n")
    def tem(s): return [n for n in ("a.css", "b.css", "c.css") if (s.b / n).exists()]
    def passos(s, m): return [(p["x"], p["e"]) for p in m["extra"]["passos"] if "pagar" in p["x"]]
    def test_um_por_vez_vira_um_cartao_so(s):
        for forca in ({"forca": "baixa"}, {"forca": "alta"}, {"ultra": True}, {"perm": "livre"}):
            with s.subTest(str(forca)):
                s.pediu.clear(); [(s.b / n).write_text("x{}\n") for n in ("a.css", "b.css")]; _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("ler", arquivo="tela.js"), tc("apagar", arquivo="b.css"), fala("Apaguei os dois.")], **forca)
                s.assertEqual(s.pediu, [("Apagar 2 arquivos?", "a.css\nb.css", False)]); s.assertEqual(s.tem(), ["c.css"]); s.assertIn(("Apagar 2 arquivos", "feito"), s.passos(m)); s.assertEqual([p["d"] for p in m["extra"]["passos"] if p["x"].startswith("Marcar")], ["Pergunto tudo junto no fim"] * 2); s.assertIn("a.css", s.havia); s.assertIn("b.css", s.havia)
    def test_varios_numa_chamada(s):
        s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css, b.css"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.pediu, [("Apagar 2 arquivos?", "a.css\nb.css", False)]); s.assertEqual(s.tem(), ["c.css"])
    def test_a_ia_nao_contou_e_o_resumo_diz_que_apagou(s):
        _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css, b.css"), fala("")], forca="baixa"); s.assertIn("Apaguei: `a.css`, `b.css`.", m["texto"]); s.assertNotIn("Mudei", m["texto"])
    def test_um_so_continua_simples(s):
        s.manda("apaga o a.css", [tc("apagar", arquivo="a.css"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.pediu, [("Apagar a.css?", "", False)]); s.assertEqual(s.tem(), ["b.css", "c.css"])
    def test_nao_deixou(s):
        s.resposta = False; _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("apagar", arquivo="b.css"), fala("Apaguei o a.css e o b.css. O resto está igual.")], forca="baixa")
        s.assertEqual(len(s.pediu), 1); s.assertEqual(s.tem(), ["a.css", "b.css", "c.css"]); s.assertIn(("Apagar 2 arquivos", "recusado"), s.passos(m)); s.assertNotIn("Apaguei", m["texto"])
    def test_em_uso_nem_pergunta(s):
        _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="c.css"), fala("Apaguei os que não eram usados, e o c.css também.")], forca="baixa")
        s.assertEqual(s.pediu, []); s.assertEqual(s.tem(), ["a.css", "b.css", "c.css"]); s.assertIn("Não apaguei `c.css`: `tela.js` ainda usa.", m["texto"]); s.assertNotIn("também", m["texto"])
        s.assertIn("tela.js ainda usa c.css", str(s.q.pedidos))  # a IA fica sabendo na hora
    def test_em_uso_sai_da_lista_e_o_resto_vai(s):
        _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("apagar", arquivo="c.css"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.pediu, [("Apagar a.css?", "", False)]); s.assertEqual(s.tem(), ["b.css", "c.css"]); s.assertIn("Não apaguei `c.css`", m["texto"])
    def test_tirou_o_uso_antes_de_acabar(s):
        _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="c.css"), tc("ler", arquivo="tela.js"), tc("editar", arquivo="tela.js", trocar="import './c.css'\n", por=""), fala("Tirei e apaguei.")], forca="baixa")
        s.assertEqual(s.pediu, [("Apagar c.css?", "", False)]); s.assertEqual(s.tem(), ["a.css", "b.css"]); s.assertNotIn("Não apaguei", m["texto"])
    def test_a_pessoa_pediu_pelo_nome(s):
        s.manda("apaga o c.css", [tc("apagar", arquivo="c.css"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.pediu, [("Apagar c.css?", "c.css (ainda é usado em tela.js)", False)]); s.assertEqual(s.tem(), ["a.css", "b.css"])  # quem manda é ela, sabendo
    def test_mexeu_depois_de_marcar(s):
        s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("ler", arquivo="a.css"), tc("editar", arquivo="a.css", trocar="x{}", por="y{}"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.pediu, []); s.assertEqual((s.b / "a.css").read_text(), "y{}\n")
    def test_quem_fica_segura_o_que_usa(s):
        (s.b / "c.css").write_text("@import url('b.css');\n"); _, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="b.css, c.css, a.css"), fala("Pronto.")], forca="baixa"); s.assertIn("c.css ainda usa b.css. tela.js ainda usa c.css", [p["d"] for p in m["extra"]["passos"]])
        s.assertEqual(s.pediu, [("Apagar a.css?", "", False)]); s.assertEqual(s.tem(), ["b.css", "c.css"]); s.assertIn("- `b.css`, usado em `c.css`", m["texto"]); s.assertIn("- `c.css`, usado em `tela.js`", m["texto"])
    def test_desfazer_traz_todos_de_volta(s):
        i, m = s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("apagar", arquivo="b.css"), fala("Pronto.")], forca="baixa"); s.assertEqual(s.tem(), ["c.css"]); codigo.desfaz(chat.disco(), int(i), s.b); s.assertEqual(s.tem(), ["a.css", "b.css", "c.css"])
    def test_parou_no_cartao_nao_apaga_e_a_lista_volta(s):
        def para(): chat.PARAR.set(); return False
        s.resposta = para; vistos = []; era = codigo.Obra.estado
        def estado(o): v = era(o); vistos.append(list(v["vao"])); return v
        with mock.patch.object(codigo.Obra, "estado", estado): s.manda("apaga os css que não uso", [tc("apagar", arquivo="a.css"), tc("apagar", arquivo="b.css"), fala("Pronto.")], forca="baixa")
        s.assertEqual(s.tem(), ["a.css", "b.css", "c.css"]); s.assertEqual(vistos[-1], ["a.css", "b.css"])

for n in [n for n in dir(tc_.Tela) if n.startswith("test_")]: setattr(UmaPergunta, n, None)  # os da Tela já rodam no test_codigo, e aqui a pasta tem mais arquivos

if __name__ == "__main__": unittest.main()
