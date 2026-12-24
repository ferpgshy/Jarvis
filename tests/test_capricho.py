"""O redesenho por regra do Code: "tá feio" numa tela de React com Tailwind. Nada daqui depende da IA."""
import os, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
os.environ.setdefault("JARVIS_DADOS", tempfile.mkdtemp())
import capricho_code as C, caixa, codigo, olha_code, pasta_code as pc, validacao as v
import test_codigo as tc_
from test_codigo import fala, tc

OF = ["Button", "Card", "CardHeader", "CardTitle", "CardContent", "CardFooter", "Input", "Label"]
APP = """import { useState } from 'react';
import { Button } from '@/components/ui/button';
import Item from './Item';
import Contato from './Contato';
import { lista } from './dados';

export default function App() {
  const [aberto, setAberto] = useState(false);
  const total = lista.length < 3 ? 'poucos' : 'muitos';
  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between p-6 border-b">
        <div className="text-xl font-bold">🌱 Horta Viva</div>
        <nav className="flex gap-2">
          <a href="#mudas" className="underline text-blue-600">Mudas</a>
          <a href="#contato" className="underline">Contato</a>
          <Button variant="outline" onClick={() => setAberto(!aberto)}>🧺 Cesta ({lista.length})</Button>
        </nav>
      </header>
      <main className="max-w-6xl mx-auto p-6">
        <section className="topo text-center bg-primary text-primary-foreground rounded-xl py-8">
          <h1 className="text-2xl font-bold">Mudas pra sua casa</h1>
          <p className="opacity-90">Escolha e receba na porta</p>
        </section>
        <section id="mudas" className="lista">
          <h2 className="text-lg">🌿 Nossas mudas</h2>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {lista.map((x) => <Item key={x.id} item={x} />)}
          </div>
        </section>
        <section id="contato"><Contato /></section>
      </main>
      {aberto && (
        <div className="fixed top-[70px] right-6 w-[400px] bg-background border">
          <div className="p-6 border-b"><h2>🧺 Sua cesta</h2></div>
          <div className="p-4"><div className="bg-muted rounded"><strong>Total</strong></div></div>
          <Button onClick={() => setAberto(false)}>Fechar pedido</Button>
        </div>
      )}
      <footer className="text-center border-t mt-auto">© Horta Viva</footer>
    </div>
  );
}
"""
ITEM = """import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

const Item = ({ item }) => (
  <Card className="w-full max-w-sm">
    <CardHeader>
      <CardTitle>{item.nome}</CardTitle>
    </CardHeader>
    <CardContent className="space-y-4">
      <div className="flex justify-center mb-2">
        <span role="img" className="text-6xl">{item.desenho}</span>
      </div>
      <p>{item.preco}</p>
      <Button onClick={() => item.poe(item.id)}>Pôr na cesta</Button>
    </CardContent>
  </Card>
);
export default Item;
"""
CONTATO = """import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

export default function Contato() {
  return (
    <Card>
      <CardContent>
        <h2 className="text-2xl mb-4">📬 Fale com a gente</h2>
        <form onSubmit={(e) => e.preventDefault()}>
          <div className="mb-4">
            <Label htmlFor="nome" className="block mb-2">🙂 Nome</Label>
            <Input id="nome" placeholder="Seu nome" />
          </div>
          <Button type="submit" className="botao-verde">Mandar</Button>
        </form>
      </CardContent>
    </Card>
  );
}
"""
TELAS = {"src/App.jsx": APP, "src/Item.jsx": ITEM, "src/Contato.jsx": CONTATO}
def classes(t, tag, k=0): return [n for n in C.arvore(t) if n.nome == tag][k].cl


class Regras(unittest.TestCase):
    def test_a_loja_inteira(s):
        novos, fiz = C.capricha(TELAS, OF, 4, {"topo", "lista", "botao-verde"}); s.assertEqual(set(novos), set(TELAS)); a, i, c = (novos[n] for n in TELAS)
        s.assertIn("sticky", classes(a, "header")); s.assertIn("max-w-6xl", [n for n in C.arvore(a) if n.pai and n.pai.nome == "header"][0].cl); s.assertNotIn("underline", classes(a, "a")); s.assertNotIn("text-blue-600", classes(a, "a"))
        for x in ("🌱", "🧺", "🌿", "topo", "lista\"", "w-[400px]"): s.assertNotIn(x, a)
        s.assertIn("Horta Viva", a); s.assertIn("Cesta ({lista.length})", a); s.assertIn("lg:grid-cols-4", a); s.assertNotIn("grid-cols-1", a); s.assertIn('<a href="#mudas">Ver mudas</a>', a); s.assertIn("text-4xl", classes(a, "h1")); s.assertNotIn("text-2xl", classes(a, "h1"))
        s.assertIn("w-[min(24rem,calc(100vw-2rem))]", a); s.assertIn('<div className="border-t p-4">', a); s.assertIn("py-8", classes(a, "footer")); s.assertIn("p-4", [n for n in C.arvore(a) if n.cl and "bg-muted" in n.cl][0].cl)
        s.assertLess(i.index("{item.desenho}"), i.index("<CardHeader>")); s.assertIn("aspect-[4/3]", i); s.assertIn("h-full", classes(i, "Card")); s.assertIn("w-full", classes(i, "Button")); s.assertNotIn("max-w-sm", i); s.assertEqual(i.count("{item.desenho}"), 1)
        s.assertIn('<CardTitle className="text-xl">Fale com a gente</CardTitle>', c); s.assertRegex(c, r"import \{ Card, CardContent, CardHeader, CardTitle \}"); s.assertIn("max-w-xl", classes(c, "Card")); s.assertNotIn("botao-verde", c); s.assertNotIn("🙂", c)
        for t, n in zip((a, i, c), TELAS):  # o que a página faz continua igualzinho
            for x in ("onClick={() => setAberto(!aberto)}", "onClick={() => setAberto(false)}", "onClick={() => item.poe(item.id)}", "onSubmit={(e) => e.preventDefault()}", 'htmlFor="nome"', "{item.preco}", "lista.length < 3 ? 'poucos' : 'muitos'"): s.assertEqual(x in TELAS[n], x in t, x)
            if olha_code.edge(): s.assertFalse(pc.confere(pathlib.Path(n), t))
        s.assertTrue(any("4 por linha" in x for x in fiz)); s.assertTrue(any("Ver mudas" in x for x in fiz))
    def test_a_segunda_vez_nao_muda_nada(s):
        um = {**TELAS, **C.capricha(TELAS, OF, 4, {"topo", "lista"})[0]}; dois, fiz = C.capricha(um, OF, 4, ()); s.assertEqual(dois, {}); s.assertEqual(fiz, [])
    def test_so_usa_o_que_o_projeto_tem(s):
        novos, _ = C.capricha(TELAS, ["Button"], 4, ()); s.assertNotIn("src/Item.jsx", {n for n, t in novos.items() if "aspect-[4/3]" in t}); s.assertNotIn("CardTitle", novos["src/Contato.jsx"])
        a = C.capricha({"src/App.jsx": APP}, [], 4, ())[0]["src/App.jsx"]; s.assertNotIn("asChild", a)
        t = """import { Button } from "../components/ui/button.tsx"\n""" + APP.split("\n", 2)[2]; s.assertIn("""import { Button } from "../components/ui/button.tsx\"""", C.capricha({"a.jsx": t}, OF, 4, ())[0]["a.jsx"])
        so = APP.replace("import { Button } from '@/components/ui/button';\n", "").replace("<Button variant=\"outline\"", "<button").replace("</Button>", "</button>").replace("<Button onClick", "<button onClick"); x = C.capricha({"src/App.jsx": so, "src/Item.jsx": ITEM}, OF, 4, ())[0]["src/App.jsx"]; s.assertIn("import { Button } from '@/components/ui/button';", x); s.assertIn("asChild", x)
    def test_o_que_ele_nao_reconhece_fica(s):
        for t in ("export default function A() { return <p className={ok ? 'a' : 'b'}>oi</p>; }\n", "const a = 1;\nexport const f = (x) => x < 3 && x > 1;\n", "export default () => <div className='flex'><h1>Oi</h1></div>\n".replace("<h1>", "<p>").replace("</h1>", "</p>"), "function A() { return <div><p></div>; }\n", ""):
            with s.subTest(t): s.assertEqual(C.capricha({"a.jsx": t}, OF, 3, ())[0], {})
        x = "export default () => <main className={cn('a', b)}><header className={estilo}><nav className={`flex ${x}`}><a href='#a'>A</a></nav></header></main>\n"; s.assertNotIn("sticky", C.capricha({"a.jsx": x}, OF, 0, ())[0].get("a.jsx", ""))
    def test_emoji(s):
        f = lambda t: C.emoji(t, {"fiz": []})
        for a, b in (("<h2>📦 Itens</h2>", "<h2>Itens</h2>"), ("<button>Salvar ✅</button>", "<button>Salvar</button>"), ("<Label>📧 E-mail</Label>", "<Label>E-mail</Label>"), ("<h1>🎉🎊 Festa</h1>", "<h1>Festa</h1>"), ("<Button>🛒 {n}</Button>", "<Button>{n}</Button>"),
                     ("<button>❌</button>", "<button>❌</button>"), ("<span>🍕</span>", "<span>🍕</span>"), ("<p>Oi 😀</p>", "<p>Oi 😀</p>"), ("<h2>Itens</h2>", "<h2>Itens</h2>"), ("<h2>{titulo}</h2>", "<h2>{titulo}</h2>")): s.assertEqual(f(a), b)
    def test_quantos_por_linha(s): s.assertEqual([C.colunas(n) for n in range(14)], [0, 0, 2, 3, 4, 3, 3, 4, 4, 3, 4, 4, 4, 4])
    def test_quem_ganha_entre_as_classes(s):
        s.assertEqual(C.mistura(["px-2", "py-3", "text-sm", "font-bold"], ["p-6"]), ["text-sm", "font-bold", "p-6"]); s.assertEqual(C.mistura(["p-4"], ["px-6"]), ["p-4", "px-6"]); s.assertEqual(C.mistura(["text-red-500", "text-lg"], ["text-xl"]), ["text-red-500", "text-xl"]); s.assertEqual(C.mistura(["md:gap-2", "gap-2"], ["gap-6"]), ["md:gap-2", "gap-6"])
    def test_css_solto(s):
        css = '@import "tailwindcss";\n@theme { --color-a: red; }\nbody { margin: 0 }\n.meu { margin-top: 9px; }\n.brilho { animation: gira 2s; color: red }\n/* Espaço */\n.topo { margin-top: 40px; }\n.lista, .topo { display: grid; grid-template-columns: repeat(2, 1fr); }\n@media (max-width: 600px) { .lista { display: flex; } .lista > * { flex: 0 1 280px; } }\n.fora { padding: 4px }\n'
        s.assertEqual(C.soltas(css), {"meu", "topo", "lista", "fora"}); t, nomes = C.sem_soltas(css, {"topo", "lista", "meu"}, ".meu {\n margin-top: 9px; }"); s.assertEqual(nomes, {"topo", "lista"}); s.assertEqual(t, '@import "tailwindcss";\n@theme { --color-a: red; }\nbody { margin: 0 }\n.meu { margin-top: 9px; }\n.brilho { animation: gira 2s; color: red }\n.fora { padding: 4px }\n')
    SO = """tá feio|ficou horrível mano|não acho que isso seja shadcn, a página ficou feia|isso tá muito amador|deixa mais bonito|deixa mais profissional|melhora o visual|tá sem graça|redesenha tudo|dá um talento nisso|não parece shadcn|nem parece que usou shadcn|cadê o shadcn?|não tem cara de shadcn|não ficou bonito|não tá bonito|não gostei do visual|não gostei de como ficou|não curti o layout|tá longe de ser bonito|isso não tá profissional
o site tá feio demais|achei feio|que coisa feia|tá zoado|tá tosco|continua feio|ainda tá feio|capricha mais|quero mais moderno|parece site de 2005|tá com cara de amador|tá pobre|tá muito simples|dá pra ficar mais bonito?|quero que fique lindo|quero um visual mais limpo|não tá com cara de site de verdade|tá parecendo trabalho de escola|visual fraco|tá bem fraquinho o visual""".replace("\n", "|").split("|")
    CERTO = "o cabeçalho tá feio|deixa o botão mais bonito|a cor tá horrível|muda pra azul, tá feio|tira o menu, ficou feio|melhora o visual do rodapé|bota uma animação mais bonita|quero o fundo escuro, assim tá feio|adiciona um banner mais bonito|a fonte tá feia".split("|")
    def test_dezenas_de_jeitos_de_dizer_que_ta_feio(s):
        for x in s.SO:
            with s.subTest(x): s.assertTrue(v.visual(x)); s.assertTrue(C.so_a_cara(x)); s.assertTrue(codigo.pede_fazer(x))
        for x in s.CERTO:
            with s.subTest(x): s.assertFalse(C.so_a_cara(x))
        for x in ("cria uma função que soma", "por que o código tá lento?", "o teste não passa", "como funciona o shadcn?", "instala o shadcn", "usa o shadcn no projeto", "qual o melhor framework?", "não gostei da função de login", "o que é shadcn?"):
            with s.subTest(x): s.assertFalse(v.visual(x))


CSS = '@import "tailwindcss";\n@theme inline { --color-primary: hsl(var(--primary)); }\n'
def visto(ruins=(), fotos=b"a", grade=4, sem=("topo", "lista", "botao-verde")):
    return {"telas": [{"nome": n, "w": w, "h": 900, "foto": fotos + str(list(ruins)).encode(), "acha": [{"id": i, "t": t, "leve": False, "sel": ""} for i, t in ruins]} for n, w in (("Computador", 1280), ("Celular", 390))], "carregou": ["index.html", "src/index.css", *TELAS], "sem": list(sem), "mini": None, "tom": None, "grade": grade}
ABRE = {"erros": [], "vazia": False, "estilo": None, "visual": [], "mortos": [], "nada": [], "carrinho": False, "titulo": "", "texto": "oi", "carregou": ["index.html"], "fraco": [], "sem": []}
class NoCode(tc_.Tela):
    """Pela porta da frente, com o navegador de mentira."""
    def setUp(s):
        super().setUp(); s.v, s.olhei, b = [], 0, s.b; (b / "app.py").unlink()
        ui = {"button": "Button", "card": "Card, CardHeader, CardTitle, CardContent", "input": "Input", "label": "Label"}
        for n, t in {**TELAS, "src/index.css": CSS, "index.html": "<!doctype html><div id=root></div><script type=module src=/src/App.jsx></script>", "package.json": '{"dependencies":{"react":"19"}}', **{f"src/components/ui/{k}.tsx": f"const x = \"data-slot\";\nexport {{ {x} }}\n" for k, x in ui.items()}}.items(): p = b / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, "utf-8")
        def ve(*a, **k): s.olhei += 1; return s.v.pop(0) if len(s.v) > 1 else s.v[0]
        p = mock.patch.multiple(olha_code, edge=lambda: "edge", vistoria=ve, olha=lambda *a, **k: dict(ABRE)); p.start(); s.addCleanup(p.stop)
    for _n in [n for n in dir(tc_.Tela) if n.startswith("test_")]: locals()[_n] = None  # os da Tela já rodam no test_codigo
    le = lambda s, n: (s.b / n).read_text("utf-8")
    def test_ta_feio_quem_faz_e_a_regra(s):
        s.v = [visto([("vaza", "O texto escapa pra fora do botão: \"Pôr na cesta\"")]), visto(fotos=b"b")]; _, m = s.manda("ficou feio, não parece shadcn", [fala("não era pra chamar")]); s.assertIn("sticky", s.le("src/App.jsx")); s.assertIn("lg:grid-cols-4", s.le("src/App.jsx"))
        s.assertIn("Redesenhei a página", m["texto"]); s.assertIn("Ver mudas", m["texto"]); s.assertIn("Achei e consertei", m["texto"]); s.assertNotIn("não era pra chamar", m["texto"]); s.assertFalse([q for q in s.q.pedidos if q.get("tools")])
        i = m["extra"]["code"]["mudou"]; s.assertEqual({x["arq"] for x in i}, set(TELAS))
    def test_o_que_o_css_solto_estragou_sai(s):
        s.v = [visto(), visto()]; css = CSS + ".topo { margin-top: 40px; }\n.lista { display: grid; grid-template-columns: repeat(2, 1fr); }\n"
        with mock.patch.object(codigo.Obra, "_sem_solto", lambda *a: None): i, _ = s.manda("põe espaço no css", [tc("ler", arquivo="src/index.css"), tc("escrever", arquivo="src/index.css", no_fim=True, conteudo=css[len(CSS):]), fala("Pus.")])
        s.assertIn(".lista", s.le("src/index.css")); s.v = [visto([("metade", "O título ficou sozinho numa coluna")], sem=()), visto(fotos=b"c", sem=())]; _, m = s.manda("tá feio", [fala("x")], i); s.assertEqual(s.le("src/index.css"), CSS); s.assertIn("`.lista`", m["texto"]); s.assertNotIn('"lista"', s.le("src/App.jsx"))
    def test_piorou_ele_volta(s):
        ruim = [("vaza", "O texto escapa pra fora do botão"), ("metade", "Só a metade")]; s.v = [visto(), visto(ruim, b"b"), visto(ruim, b"c"), visto()]; _, m = s.manda("tá feio", [fala("Não sei o que mudar.")]); s.assertEqual({n: s.le(n) for n in TELAS}, TELAS); s.assertNotIn("Redesenhei", m["texto"])
    def test_o_redesenho_inteiro_piorou_e_o_calmo_serve(s):
        s.v = [visto(), visto([("vaza", "O texto escapa")], b"b"), visto(fotos=b"c")]; _, m = s.manda("tá feio", [fala("x")]); s.assertNotIn("sticky", s.le("src/App.jsx")); s.assertIn("lg:grid-cols-4", s.le("src/App.jsx")); s.assertIn("Redesenhei", m["texto"])
    def test_apontou_uma_coisa_certa_e_com_a_ia(s):
        s.v = [visto(), visto(fotos=b"b")]; _, m = s.manda("o rodapé tá feio, deixa azul", [tc("ler", arquivo="src/App.jsx"), tc("editar", arquivo="src/App.jsx", trocar="text-center border-t mt-auto", por="text-center border-t mt-auto text-blue-600"), fala("Deixei o rodapé azul.")]); s.assertIn("text-blue-600\">©", s.le("src/App.jsx")); s.assertNotIn("sticky", s.le("src/App.jsx"))
    def test_so_planejar_nao_muda(s): s.v = [visto()]; s.manda("tá feio", [fala("1. Arrumar o cabeçalho.")], perm="plano"); s.assertEqual({n: s.le(n) for n in TELAS}, TELAS)
    def test_css_solto_nao_entra_em_projeto_de_tailwind(s):
        s.v = [visto()]; ruim = tc("escrever", arquivo="src/index.css", no_fim=True, conteudo=".topo { margin-top: 40px; }\n"); _, m = s.manda("põe mais espaço em cima da chamada", [tc("ler", arquivo="src/index.css"), ruim, tc("editar", arquivo="src/App.jsx", trocar="topo text-center", por="topo mt-10 text-center"), fala("Pus.")])
        s.assertEqual(s.le("src/index.css"), CSS); s.assertIn("topo mt-10", s.le("src/App.jsx")); d = next(p["d"] for p in m["extra"]["passos"] if p["e"] == "erro"); s.assertIn("Tailwind", d); s.assertTrue(any("src/App.jsx:" in str(q["messages"]) for q in s.q.pedidos))
        s.manda("muda o css: põe .topo com margin-top", [tc("ler", arquivo="src/index.css"), ruim, fala("Pus.")]); s.assertIn(".topo", s.le("src/index.css"))  # pediu no CSS: é no CSS
        (s.b / "src/index.css").write_text("body{}\n"); s.manda("põe mais espaço em cima da chamada", [tc("ler", arquivo="src/index.css"), ruim, fala("Pus.")]); s.assertIn(".topo", s.le("src/index.css"))  # sem Tailwind, CSS é o lugar certo
    def test_ler_uma_linha_a_menos_nao_e_leitura_nova(s):
        """Achado em 24/12/2026: ele leu o mesmo arquivo 17 vezes, cada vez com um pedaço diferente, até acabarem os passos."""
        (s.b / "longo.js").write_text("\n".join(f"const a{i} = {i};" for i in range(60)), "utf-8"); n = [0]
        def ia(d): n[0] += 1; return tc("ler", arquivo="longo.js", ate_linha=61 - n[0]) if d.get("tools") else fala("Parei.")
        s.q.ferramenta = ia; _, m = s.manda("arruma o longo.js", []); s.assertLessEqual(sum(p["x"].startswith("Ler longo.js") for p in m["extra"]["passos"]), 10)


if __name__ == "__main__": unittest.main()
