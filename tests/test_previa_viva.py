"""A página se montando enquanto a IA escreve: o arquivo cortado em qualquer ponto tem que virar uma página que abre, e nada disso pode tocar na pasta da pessoa."""
import pathlib, re, sys, tempfile, unittest, urllib.error, urllib.request
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]
import codigo, olha_code, palco, pasta_code as pc, previa_viva as pv, trabalho

APP = """import { useState } from 'react';
const PRODUTOS = [{ id: 1, nome: 'Tênis "azul"', preco: 99 }, { id: 2, nome: 'Boné', preco: 39 }];
// lista {com chave solta
function Lista({ itens, aoComprar }) {
  return (
    <ul className="lista">
      {itens.map((p) => (
        <li key={p.id} onClick={() => { aoComprar(p); }}>
          <b>{p.nome}</b> {p.preco > 50 ? <i>caro</i> : <i>barato</i>}
          <button style={{ padding: 8, color: `rgb(${p.id}, 0, 0)` }}>Comprar</button>
        </li>
      ))}
    </ul>
  );
}
export default function App() {
  const [n, setN] = useState(0);
  const limpo = (t) => t.replace(/[<{'"]/g, '');
  return (
    <>
      <h1>Loja {limpo('boa')}</h1>
      {n > 0 && <p>{n} no carrinho</p>}
      <Lista itens={PRODUTOS} aoComprar={() => setN(n + 1)} />
      <Rodape />
    </>
  );
}
function Rodape() { return <footer>fim</footer>; }
"""
def saldo(t): t = re.sub(r"""'[^'\n]*'|"[^"\n]*"|//[^\n]*|/\[<\{'"\]/g""", "", t); return [t.count(a) - t.count(b) for a, b in ("()", "[]", "{}")]


class Fecha(unittest.TestCase):
    def test_react_cortado_em_qualquer_letra(s):
        saiu = 0
        for i in range(30, len(APP)):
            x = pv.js("", APP[:i])
            if x:
                saiu += 1; m = x.replace("// lista {com chave solta", "").replace("""/[<{'"]/g""", "")
                with s.subTest(i=i, fim=x[-70:]): s.assertEqual(saldo(m), [0, 0, 0]); s.assertIn(len(re.findall(r"<(?:ul|li|b|i|button|h1|p|footer)\b", m)) - len(re.findall(r"</(?:ul|li|b|i|button|h1|p|footer)>", m)), (0, min(1, m.count(" />"))))  # cortado dentro da tag, ela fecha em si mesma
        s.assertGreater(saiu, len(APP) * 0.9); s.assertEqual(pv.js("", APP), APP.rstrip())
    def test_o_que_ainda_falta_no_arquivo(s):
        x = pv._completa(pv.js("", APP[:APP.index("function Rodape")]), "App"); s.assertIn("function Rodape(p)", x); s.assertEqual(x.count("export default"), 1); s.assertNotIn("function Lista(p)", x)  # usou e ainda não fez
        x = pv._completa("import x from 'y';\nfunction Cartao() { return <p/>; }", "Cartao"); s.assertTrue(x.endswith("export default Cartao;"))
        x = pv._completa("import { createRoot } from 'react-dom/client';\ncreateRoot(r).render(<App />);", "main"); s.assertNotIn("export default", x)
        x = pv._completa("import App, { Lado } from './a';\nconst U = ({ icone: Icone }) => <Icone><Lado/><App/></Icone>;", "U"); s.assertNotIn("function ", x); s.assertIn("export default U;", x)
    def test_trocar_um_pedaco_no_meio(s):
        velho = "      {n > 0 && <p>{n} no carrinho</p>}"; a, d = APP.split(velho); novo = "      <section>\n        {n ? <p>tem</p> : null}\n        <div><b>oi</b></div>\n      </section>"; saiu = []
        for i in range(1, len(novo) + 1):
            x = pv.js(a, novo[:i], d, velho)
            if x: saiu.append(x); s.assertEqual((x[:len(a)], x[-len(d):]), (a, d)); m = x[len(a):-len(d)]; s.assertEqual(m.count("<section>"), m.count("</section>"), m); s.assertEqual(m.count("<div>"), m.count("</div>"), m)
        s.assertGreater(len(saiu), 40); s.assertEqual(saiu[-1], a + novo + d); s.assertIsNone(pv.js(a, "</>\n", d, velho))  # fechou o que não era dele: espera
    def test_estilo_e_pagina(s):
        s.assertEqual(pv.css("", "a{color:red;b"), "a{color:red;}"); s.assertEqual(pv.css("", "@media x{a{b:c}d"), "@media x{a{b:c}}"); s.assertIsNone(pv.css("", "a{col")); s.assertEqual(pv.css("a{", "x:1;y", "}b{}", "z:2;"), "a{x:1;}b{}")
        C = "<!doctype html><html><head><title>x</title><style>a{b:c}</style></head><body>"
        for t, quer in ((C[:60], None), (C, None), (C + "<div id=x><p", None), (C + "<h1>Oi", C + "<h1>Oi"), (C + "<h1>Oi</h1><di", C + "<h1>Oi</h1>"), (C + "<h1>Oi</h1><!-- nota", C + "<h1>Oi</h1>"), (C + "<h1>Oi</h1><script>let a = [1,", C + "<h1>Oi</h1>"), ("<p>solto", "<p>solto")):
            with s.subTest(t[-20:]): s.assertEqual(pv.html("", t), quer)
        x = pv.html("", C + "<div id=root></div><script type=\"text/babel\">function App() { return <main><h1>Oi</h1>"); s.assertIn("</main>", x); s.assertIn("getElementById('root')).render(<App />)", x); s.assertTrue(x.endswith("</script>"))
        x = pv.html(C + "<script>a();", "b();c(", "d();</script></body>", "z();"); s.assertEqual(x, C + "<script>a();b();d();</script></body>")
    def test_lixo_nao_derruba(s):
        for t in ("", "}}}}", "<", "</a>", "`${", "'", "/*", "<a b={", "{" * 3000, "<a>" * 3000, "\x00", "function f(", "<p>{a ? "): pv.js("", t); pv.html("", t); pv.css("", t); pv._completa(t, "x")


class Servidor(unittest.TestCase):
    def setUp(s): s.d = tempfile.TemporaryDirectory(); s.b = pathlib.Path(s.d.name).resolve(); s.addCleanup(s.d.cleanup); s.addCleanup(pc.para); s.addCleanup(pv.solta, s.b)
    def pega(s, u, c=""):
        r = urllib.request.Request(re.sub(r"//[0-9a-f]+\.localhost", "//127.0.0.1", u) + c, headers={"Host": u.split("/")[2], "Accept": "text/html"})
        try: return urllib.request.urlopen(r, timeout=5).read().decode()
        except urllib.error.HTTPError as e: return e.code
    def test_so_a_ao_vivo_ve_e_a_pasta_nao_muda(s):
        (s.b / "index.html").write_text("<h1>antiga</h1><link rel=stylesheet href=a.css>", "utf-8"); (s.b / "a.css").write_text("h1{color:red}", "utf-8"); de_verdade, viva = pc.previa(s.b, "index.html"), pc.previa(s.b, "index.html", True); s.assertNotEqual(de_verdade, viva)
        s.assertIn("antiga", s.pega(viva)); s.assertTrue(pv.comeca(s.b, "index.html", "troca")); s.assertFalse(pv.soma(s.b, [("menos", "<h1>anti")])); s.assertFalse(pv.soma(s.b, [("menos", "ga</h1>")])); s.assertTrue(pv.soma(s.b, [("mais", "<h1>no")]))
        s.assertIn("<h1>no<link", s.pega(viva)); s.assertIn("data-vivo", s.pega(viva)); s.assertIn("antiga", s.pega(de_verdade)); s.assertNotIn("data-vivo", s.pega(de_verdade)); s.assertIn("antiga", (s.b / "index.html").read_text("utf-8"))
        pv.soma(s.b, [("mais", "va</h1>")]); s.assertIn("nova", s.pega(viva)); s.assertTrue(pv.solta(s.b)); s.assertIn("antiga", s.pega(viva)); s.assertFalse(pv.solta(s.b))
        pv.comeca(s.b, "a.css", "fim"); pv.soma(s.b, [("mais", "p{margin:0;pad")]); s.assertEqual(s.pega(viva, "a.css").replace("\n", ""), "h1{color:red}p{margin:0;}"); s.assertEqual(s.pega(de_verdade, "a.css"), "h1{color:red}")
    def test_pagina_que_ainda_nao_existe(s):
        pv.comeca(s.b, "loja/index.html", "novo"); s.assertTrue(pv.nasce(s.b, "loja/index.html")); s.assertFalse(pv.nasce(s.b, "outra.html")); s.assertRaises(pc.Erro, pc.previa, s.b, "loja/index.html", True)
        pv.soma(s.b, [("mais", "<body><h1>Nasceu")]); u = pc.previa(s.b, "loja/index.html", True); s.assertIn("Nasceu", s.pega(u)); s.assertEqual(list(s.b.iterdir()), []); s.assertRaises(pc.Erro, pc.previa, s.b, "loja/index.html")
    def test_o_que_nao_e_da_pagina_ou_e_segredo(s):
        (s.b / ".env").write_text("CHAVE=1", "utf-8")
        for n in ("README.md", "app.py", ".env", "../fora.html", "C:/Windows/x.html", ""): s.assertFalse(pv.comeca(s.b, n, "novo"), n)
        s.assertFalse(pv.comeca(s.b, "nao-tem.html", "troca")); s.assertFalse(pv.soma(s.b, [("mais", "x")])); (s.b / "index.html").write_text("<p>x", "utf-8"); u = pc.previa(s.b, "index.html", True); s.assertEqual(s.pega(u, ".env"), 404); s.assertEqual(s.pega(u, "..%2f..%2fx.txt"), 404)
    def test_arquivo_que_falta_e_endereco_morto(s):
        (s.b / "src").mkdir(); (s.b / "index.html").write_text('<head><script src="https://cdn.nao-existe.invalid/x?a=1&amp;b=2"></script></head><p>oi', "utf-8"); v, r = pc.previa(s.b, "index.html", True), pc.previa(s.b, "index.html")
        s.assertIn('"tipo": "falta"', s.pega(v, "__jarvis/acha?quer=./Novo.jsx&de=/src/App.jsx")); s.assertIn("não existe", s.pega(r, "__jarvis/acha?quer=./Novo.jsx&de=/src/App.jsx")); s.assertIn("erro", s.pega(v, "__jarvis/acha?quer=./x.css&de=/src/App.jsx"))
        m = "__jarvis/morto?https%3A%2F%2Fcdn.nao-existe.invalid%2Fx%3Fa%3D1%26b%3D2"; s.assertEqual(s.pega(r, m), 404); s.assertIn("nao-existe", s.pega(v)); s.pega(v, m); s.assertNotIn("nao-existe", s.pega(v)); s.assertIn("oi", s.pega(v)); s.assertIn("nao-existe", s.pega(r)); pc._P["mortos"].clear()
    @unittest.skipUnless(olha_code.edge(), "este PC não tem o Edge")
    def test_react_pela_metade_abre_no_navegador(s):
        (s.b / "src").mkdir(); (s.b / "index.html").write_text('<!doctype html><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body>', "utf-8"); (s.b / "src/main.jsx").write_text("import { createRoot } from 'react-dom/client'; import App from './App.jsx';\ncreateRoot(document.getElementById('root')).render(<App/>);\n", "utf-8")
        pv.comeca(s.b, "src/App.jsx", "novo"); pv.soma(s.b, [("mais", "import Topo from './Topo.jsx';\n" + APP[:APP.index("<Rodape />") + 6])]); r = olha_code.olha(pc.previa(s.b, "index.html", True)); s.assertEqual(r["erros"], []); s.assertFalse(r["vazia"]); s.assertIn("Loja boa", r["texto"]); s.assertIn("Boné", r["texto"]); s.assertFalse((s.b / "src/App.jsx").exists())


class NoCode(unittest.TestCase):
    def setUp(s): s.d = tempfile.TemporaryDirectory(); s.b = pathlib.Path(s.d.name).resolve(); s.addCleanup(s.d.cleanup); s.addCleanup(pc.para)
    def test_a_janela_recebe_a_pagina_pela_metade(s):
        """Do pedido até a janela: ela recebe o endereço da versão ao vivo antes de o arquivo existir, e no fim não sobra nada pendurado."""
        vistos = []; o = codigo.Obra.__new__(codigo.Obra); o.base = s.b; o.previa = None; o.viva, o.t_viva = "", 0.0; o.plano = []; o.tr = trabalho.Trabalho(vistos.append); o.emite = vistos.append; o.anda = lambda: None
        o._comecou("index.html", "novo"); o._saiu([("mais", "<body><h1>Oi")]); s.assertEqual([d["v"]["pag"] for d in vistos if d.get("k") == "escreve" and d.get("v")], ["index.html"]); m = [d for d in vistos if d.get("k") == "monta"]; s.assertEqual([d["nome"] for d in m], ["index.html"]); o._saiu([("mais", "<p>a")]); s.assertEqual(len([d for d in vistos if d.get("k") == "monta"]), 1)  # no máximo duas por segundo
        o.previa = {"nome": "http://localhost:5173/"}; o._comecou("a.html", "novo"); s.assertNotIn("pag", vistos[-1].get("v") or {}); o.previa = None; o._comecou("app.py", "novo"); s.assertEqual(o.viva, ""); pv.solta(s.b)
        p = palco.Palco(1); [p.emite(d) for d in m]; s.assertEqual([d for d in p.ja.values() if d.get("k") == "monta"], m)  # quem abre a janela no meio também vê


if __name__ == "__main__": unittest.main()
