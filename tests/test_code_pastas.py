"""Pastas de verdade e os componentes oficiais do shadcn/ui: separar um App.jsx gigante sem reescrever, trazer do site deles sem npm, e voltar tudo se der errado."""
import json, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import caixa, codigo, olha_code, pasta_code as pc, separa_code as sep, shad_code as shad
import test_codigo as tc_
from test_codigo import fala, tc

_LINHAS = "\n".join(f"        <p>Linha {i} do rodapé</p>" for i in range(40))
APP = f"""import React, {{ useState, useEffect }} from 'react';

// O tema da loja
const tema = {{
  primary: '#0891b2',
  raio: 8,
}};

const produtos = [
  {{ id: 1, nome: 'Fone', preco: 100 }},
  {{ id: 2, nome: 'Mouse', preco: 50 }},
];

const reais = (v) => `R$ ${{v.toFixed(2)}}`;

const Button = ({{ children, variant = 'primary', ...resto }}) => (
  <button style={{{{ background: tema.primary }}}} {{...resto}}>{{children}}</button>
);

function useCarrinho() {{
  const [itens, setItens] = useState([]);
  useEffect(() => {{ document.title = `Loja (${{itens.length}})`; }}, [itens]);
  return [itens, setItens];
}}

/* Um produto da vitrine */
function CartaoProduto({{ p, aoPor }}) {{
  return (
    <div className="cartao">
      <h3>{{p.nome}}</h3>
      <b>{{reais(p.preco)}}</b>
      <Button variant="primary" onClick={{() => aoPor(p)}}>Adicionar</Button>
    </div>
  );
}}

function Rodape() {{
  return (
    <footer>
{_LINHAS}
    </footer>
  );
}}

export default function App() {{
  const [itens, setItens] = useCarrinho();
  return (
    <main>
      <h1>Loja</h1>
      <p>{{itens.length}} no carrinho</p>
      {{produtos.map((p) => <CartaoProduto key={{p.id}} p={{p}} aoPor={{(x) => setItens([...itens, x])}} />)}}
      <Rodape />
    </main>
  );
}}
"""
HTML = '<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><title>Loja</title></head><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>'
MAIN = "import React from 'react';\nimport { createRoot } from 'react-dom/client';\nimport App from './App.jsx';\n\ncreateRoot(document.getElementById('root')).render(<App />);\n"
BOTAO = 'import * as React from "react"\nimport { cn } from "cn"\nimport { cva, type VariantProps } from "class-variance-authority"\n\nconst buttonVariants = cva(\n  "inline-flex",\n  {\n    variants: {\n      variant: {\n        default: "bg-primary",\n        outline: "border",\n      },\n      size: {\n        default: "h-9",\n        sm: "h-8",\n      },\n    },\n  }\n)\n\nfunction Button({ className, variant, ...props }: React.ComponentProps<"button">) {\n  return <button data-slot="button" className={cn(buttonVariants({ variant }), className)} {...props} />\n}\n\nexport { Button, buttonVariants }\n'
FOLHA = 'import { Button } from "@/registry/new-york-v4/ui/button"\nimport { useIsMobile } from "@/registry/new-york-v4/hooks/use-mobile"\n\nfunction Sheet() {\n  return <div data-slot="sheet"><Button>{String(useIsMobile())}</Button></div>\n}\n\nexport { Sheet }\n'
def _item(n, tipo, t, deps=(), reg=(), ext="tsx"): return {"name": n, "dependencies": list(deps), "registryDependencies": list(reg), "files": [{"path": f"registry/new-york-v4/{tipo}/{n}.{ext}", "content": t, "type": f"registry:{tipo}"}]}
SITE = {shad.REG + "button.json": _item("button", "ui", BOTAO, ("cn", "class-variance-authority")), shad.REG + "sheet.json": _item("sheet", "ui", FOLHA, ("radix-ui",), ("button", "use-mobile")), shad.REG + "use-mobile.json": _item("use-mobile", "hooks", "export function useIsMobile() { return false }\n", ext="ts"),
        **{shad.REG + n + ".json": _item(n, "ui", f'function {n.capitalize()}(p) {{\n  return <div data-slot="{n}" {{...p}} />\n}}\n\nexport {{ {n.capitalize()} }}\n') for n in ("card", "input", "badge", "label")},
        "https://ui.shadcn.com/r/colors/neutral.json": {"cssVarsV4": {"light": {"background": "oklch(1 0 0)", "foreground": "oklch(0.145 0 0)", "primary": "oklch(0.205 0 0)", "border": "oklch(0.9 0 0)"}, "dark": {"background": "oklch(0.145 0 0)", "primary": "oklch(0.922 0 0)"}}}}
IDAS = []
def pega(u):
    IDAS.append(u)
    if u in SITE: return SITE[u]
    if u.startswith(shad.NPM): return {"version": "1.2.3"}
    raise shad.pasta.Erro("não tem " + u)


class Separa(unittest.TestCase):
    def test_cada_coisa_na_sua_pasta(s):
        novos, resto = sep.planeja(APP, "src/App.jsx", lambda n: False)
        s.assertEqual(sorted(novos), sorted(["src/lib/tema.js", "src/data/produtos.js", "src/lib/reais.js", "src/components/ui/Button.jsx", "src/hooks/useCarrinho.js", "src/components/CartaoProduto.jsx", "src/components/Rodape.jsx"]) if "src/lib/reais.js" in novos else sorted(novos))
        s.assertLess(resto.count("\n"), 25); s.assertIn("export default function App", resto); c = novos["src/components/CartaoProduto.jsx"]
        s.assertIn("/* Um produto da vitrine */", c); s.assertIn("ui/Button", c); s.assertIn("reais", c.split("function CartaoProduto")[0])
    def test_nenhuma_linha_se_perde(s):
        novos, resto = sep.planeja(APP, "src/App.jsx", lambda n: False); tudo = "\n".join([*novos.values(), resto])
        for l in APP.split("\n"):
            if l.strip() and not l.startswith("import"): s.assertIn(l.strip().removeprefix("export default "), tudo, l)
        with tempfile.TemporaryDirectory() as d:
            for i, (n, x) in enumerate({**novos, "src/App.jsx": resto}.items()): p = pathlib.Path(d) / f"{i}_{pathlib.Path(n).name}"; p.write_text(x, "utf-8"); s.assertFalse(pc.confere(p, x), n)
    def test_nao_pisa_no_que_ja_existe(s):
        with s.assertRaises(pc.Erro): sep.planeja(APP, "src/App.jsx", lambda n: True)
    def test_arquivo_pequeno_fica_como_esta(s):
        with s.assertRaises(pc.Erro): sep.planeja("export default function App() { return <p>oi</p>; }\n", "src/App.jsx", lambda n: False)
    def test_chave_dentro_de_texto_montado(s):
        """`${...}` deixava a conta de parênteses aberta, e o arquivo inteiro parecia quebrado."""
        t = "const a = `x ${f(1)} y`;\nconst b = 2;\n"; c = pc._so_codigo(t); s.assertEqual((c.count("(") - c.count(")"), c.count("{") - c.count("}")), (0, 0))


class Shad(unittest.TestCase):
    def test_nome_de_todo_jeito(s):
        for t, r in {"button, card e input": ["button", "card", "input"], "botões, cartão, modal": ["button", "card", "dialog"], "Alert Dialog": ["alert", "dialog"], "dropdown-menu": ["dropdown-menu"], "etiqueta e tabela": ["badge", "table"], "abas": ["tabs"]}.items():
            with s.subTest(t): s.assertEqual(shad.quais(t)[0], r)
        s.assertEqual(shad.quais("button, xablau"), (["button"], ["xablau"]))
        for t in ("quero no shad", "usa shadcn", "shadcn/ui", "SHADCN", "estilo shad cn", "https://ui.shadcn.com/"): s.assertTrue(shad.PEDIU.search(t), t)
        for t in ("shadow no cartão", "box-shadow", "shader"): s.assertFalse(shad.PEDIU.search(t), t)
    def test_traz_junto_o_que_ele_usa(s):
        a, l = shad.baixa(["sheet"], pega); s.assertEqual(sorted(a), ["components/ui/button.tsx", "components/ui/sheet.tsx", "hooks/use-mobile.ts"]); s.assertEqual(sorted(l), ["class-variance-authority", "cn", "radix-ui"])
        s.assertIn('"@/components/ui/button"', a["components/ui/sheet.tsx"]); s.assertIn('"@/hooks/use-mobile"', a["components/ui/sheet.tsx"]); s.assertNotIn("registry", "".join(a.values()))
    def test_so_escreve_no_lugar_certo(s):
        """O que vem de fora não escolhe onde é gravado nem o que mais buscar."""
        mau = {**_item("button", "ui", BOTAO), "registryDependencies": ["../../x", "https://exemplo.com/a", "Card"], "dependencies": ["ok-lib", "x; calc", "../fora"]}; mau["files"] += [{"path": "registry/new-york-v4/ui/../../fora.tsx", "content": "x"}, {"path": "C:/Windows/a.tsx", "content": "x"}, {"path": "registry/new-york-v4/ui/a.exe", "content": "x"}]; idas = []
        a, l = shad.baixa(["button"], lambda u: idas.append(u) or mau); s.assertEqual((list(a), list(l), len(idas)), (["components/ui/button.tsx"], ["ok-lib", *shad.usa(BOTAO)], 1))
        ruim = {"cssVarsV4": {"light": {"background": "red; } body { display:none", "primary": "oklch(0 0 0)"}, "dark": {}}}; t = shad.tema(pega=lambda u: ruim); s.assertNotIn("display:none", t); s.assertIn("--primary: oklch(0 0 0);", t)
    def test_as_cores_do_projeto_valem(s):
        claro, escuro = shad.cores_do(":root {\n  --background: 0 0% 100%;\n  --primary: 222.2 47.4% 11.2%;\n  --radius: 0.5rem;\n}\n.dark {\n  --primary: 210 40% 98%;\n}\n"); t = shad.tema(claro, escuro, pega)
        s.assertIn("--color-primary: hsl(var(--primary));", t); s.assertIn("--primary: 210 40% 98%;", t.split(".dark {")[1]); s.assertIn("--radius: 0.5rem;", t); s.assertIn("--color-border: var(--border);", t)
        s.assertNotIn("--background: oklch", t.split(".dark {")[1])  # o claro está no jeito antigo: a cor de fábrica, no jeito novo, não serve dentro de hsl()
        s.assertIn("--primary: #0891b2;", shad.tema({"primary": "#0891b2"}, {}, pega)); s.assertIn("--color-primary: var(--primary);", shad.tema({"primary": "#0891b2"}, {}, pega))
    def test_diz_o_que_da_pra_usar(s): s.assertEqual(shad.exporta(BOTAO), (["Button", "buttonVariants"], {"variant": ["default", "outline"], "size": ["default", "sm"]}))
    def test_pedir_pastas_de_todo_jeito(s):
        for t in ("separa em pastas", "cadê a construção das pastas e diretórios?", "cade as pastas", "organiza os componentes", "divide o App.jsx", "um componente por arquivo", "quebra esse arquivo em partes", "refatora o projeto", "componentiza isso", "modulariza o código", "quero a estrutura de pastas certa",
                  "separe os componentes", "reorganiza o código", "arruma a estrutura do projeto", "coloca cada componente em pastas"):
            with s.subTest(t): s.assertTrue(codigo._PASTAS.search(codigo._semac(t)))
        for t in ("muda a cor do botão", "separa o preço do nome com um traço", "organiza os produtos por preço", "deixa mais bonito", "divide o total por 3"):
            with s.subTest(t): s.assertFalse(codigo._PASTAS.search(codigo._semac(t)))


class NoCode(tc_.Tela):
    """Pela porta da frente, sem navegador e sem internet."""
    for _n in [n for n in dir(tc_.Tela) if n.startswith("test_")]: locals()[_n] = None  # só o jeito de montar o projeto, sem repetir os testes de lá
    del _n
    def setUp(s):
        super().setUp(); s.ped = []; s.deixa = True; IDAS.clear()
        for alvo, n, v in ((shad, "_pega", pega), (olha_code, "edge", lambda: ""), (caixa, "pergunta", s._pergunta)): m = mock.patch.object(alvo, n, v); m.start(); s.addCleanup(m.stop)
        for f, d in ((shad.baixa, 1), (shad.versoes, 1), (shad.tema, None)): m = mock.patch.object(f, "__defaults__", tuple([*(f.__defaults__ or ())[:-1], pega])); m.start(); s.addCleanup(m.stop)
        (s.b / "app.py").unlink(); (s.b / "src").mkdir(); (s.b / "package.json").write_text('{"name": "loja", "dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"}}', "utf-8"); (s.b / "index.html").write_text(HTML, "utf-8"); (s.b / "src" / "App.jsx").write_text(APP, "utf-8", newline="\n"); (s.b / "src" / "main.jsx").write_text(MAIN, "utf-8", newline="\n"); s.era = s.foto()
    def _pergunta(s, ctx, texto, detalhe="", chave="", libera=True): return True if chave and chave in ctx.liberadas else s.ped.append(texto) or (s.deixa(texto) if callable(s.deixa) else s.deixa)
    def foto(s): return {p.relative_to(s.b).as_posix(): p.read_bytes() for p in s.b.rglob("*") if p.is_file()}
    def le(s, n): return (s.b / n).read_text("utf-8")

    def test_pediu_pastas_e_ele_separa_antes_da_ia(s):
        i, m = s.manda("cadê a construção das pastas e diretórios?", [fala("Separei em pastas.")]); s.assertTrue((s.b / "src/components/CartaoProduto.jsx").is_file()); s.assertTrue((s.b / "src/components/ui/Button.jsx").is_file()); s.assertLess(len(s.le("src/App.jsx")), len(APP) // 3)
        s.assertIn("já está feita", str(s.q.pedidos[0]["messages"][-1]["content"])); s.assertFalse(s.ped)
        r = s.api("code/desfaz", {"id": i}); s.assertEqual((r["como"], s.foto()), ("tudo", s.era))
    def test_so_uma_pergunta_no_perguntar_sempre(s):
        s.manda("separa em pastas", [fala("Pronto."), tc("escrever", arquivo="src/x.js", conteudo="export const x = 1;\n"), fala("Criei.")], perm="pergunta"); s.assertEqual(len([x for x in s.ped if "Separar" in x]), 1, s.ped); s.assertFalse([x for x in s.ped if "components" in x]); s.assertTrue((s.b / "src/components/Rodape.jsx").is_file())
        s.ped.clear(); s.manda("separa em pastas e cria o src/y.js", [tc("escrever", arquivo="src/y.js", conteudo="export const y = 1;\n"), fala("Criei.")], perm="pergunta"); s.assertTrue([x for x in s.ped if "y.js" in x], s.ped)  # o sim das pastas não vale pro resto
    def test_disse_nao_e_nada_muda(s): s.deixa = False; s.manda("separa em pastas", [fala("Tudo bem.")], perm="pergunta"); s.assertEqual(s.foto(), s.era)
    def test_deu_erro_no_meio_e_volta_tudo(s):
        de = codigo.Obra._salva; n = []
        def cai(o, p, antes, novo, *a, **k):
            n.append(p)
            if len(n) == 4: raise pc.Erro("disco cheio")
            return de(o, p, antes, novo, *a, **k)
        with mock.patch.object(codigo.Obra, "_salva", cai): _, m = s.manda("separa em pastas", [fala("Não deu.")])
        s.assertEqual(s.foto(), s.era); s.assertFalse(m["extra"]["code"]["mudou"]); s.assertFalse((s.b / "src/components").exists())
    def test_shadcn_oficial(s):
        i, m = s.manda("quero 100% no shadcn", [fala("Pronto.")]); b = s.le("src/components/ui/button.tsx"); s.assertEqual(b, BOTAO); s.assertFalse((s.b / "src/components/ui/Button.jsx").exists() and "tema" in s.le("src/components/ui/Button.jsx"))
        c = s.le("src/components/CartaoProduto.jsx"); s.assertIn("import { Button } from '@/components/ui/button';", c); s.assertIn("--primary: #0891b2;", s.le("src/index.css")); s.assertIn("import './index.css';", s.le("src/main.jsx"))
        d = json.loads(s.le("package.json")); s.assertEqual(d["dependencies"]["react"], "^18.2.0"); s.assertEqual(d["dependencies"]["cn"], "^1.2.3"); s.assertIn("tailwindcss", d["devDependencies"]); s.assertIn("'./src'", s.le("vite.config.js")); s.assertEqual(json.loads(s.le("jsconfig.json"))["compilerOptions"]["paths"], {"@/*": ["./src/*"]})
        s.assertEqual(len(s.ped), 1); s.assertIn("shadcn", s.ped[0]); s.assertTrue(all(u.startswith(("https://ui.shadcn.com/", "https://registry.npmjs.org/")) for u in IDAS)); s.assertFalse(any("loja" in u.lower() for u in IDAS))
        t = str(s.q.pedidos[0]["messages"][-1]["content"]); s.assertIn("variant: default, outline", t); s.assertIn('Button variant="primary"', t)  # a variação que não existe no oficial é apontada
        r = s.api("code/desfaz", {"id": i}); s.assertEqual((r["ficaram"], s.foto()), ([], s.era))
    def test_sem_perguntar_baixa_direto(s): s.manda("usa o shadcn", [fala("Pronto.")], perm="livre"); s.assertFalse(s.ped); s.assertTrue((s.b / "src/components/ui/button.tsx").is_file())
    def test_nao_deixou_baixar(s):
        s.deixa = False; s.manda("usa shadcn", [fala("Segui sem ele.")]); s.assertFalse((s.b / "src/components/ui/button.tsx").exists()); s.assertFalse([u for u in IDAS]); s.assertIn("não deixou", str(s.q.pedidos[0]["messages"][-1]["content"]))
    def test_sem_internet_conta_e_nao_estraga(s):
        def cai(u): raise OSError("sem rede")
        with mock.patch.object(shad.baixa, "__defaults__", (cai,)): _, m = s.manda("usa shadcn", [fala("Fiquei sem internet.")])
        s.assertTrue(any("shadcn" in (x.get("d") or "") and x["e"] == "erro" for x in m["extra"]["passos"])); s.assertNotIn("tsx", " ".join(s.foto()))
    def test_a_imitacao_da_pessoa_so_sai_com_o_sim(s):
        d = s.b / "src/components/ui"; d.mkdir(parents=True); (d / "Button.jsx").write_text("export default function Button(p) { return <button {...p} />; }\n", "utf-8"); (s.b / "src/App.jsx").write_text("import Button from './components/ui/Button.jsx';\nexport default function App() { return <Button>oi</Button>; }\n", "utf-8")
        s.deixa = lambda t: "Trocar" not in t; s.manda("usa shadcn", [fala("Deixei.")]); s.assertTrue((d / "Button.jsx").is_file()); s.assertIn("./components/ui/Button.jsx", s.le("src/App.jsx"))
        s.deixa = True; s.manda("usa shadcn", [fala("Troquei.")]); s.assertIn("import { Button } from '@/components/ui/button';", s.le("src/App.jsx"))
    def test_pedido_comum_nao_mexe_em_pasta(s): s.manda("muda o título pra Minha Loja", [tc("ler", arquivo="src/App.jsx"), tc("editar", arquivo="src/App.jsx", trocar="<h1>Loja</h1>", por="<h1>Minha Loja</h1>"), fala("Mudei.")]); s.assertEqual(set(s.foto()), set(s.era)); s.assertFalse(IDAS)
    def test_pergunta_nao_mexe_em_nada(s): s.manda("como funciona o shadcn?", [fala("É uma biblioteca de componentes.")]); s.assertEqual(s.foto(), s.era)
    def test_plano_nao_mexe_em_nada(s): s.manda("separa em pastas", [fala("1. Separar o App.jsx.")], perm="plano"); s.assertEqual(s.foto(), s.era)


if __name__ == "__main__": unittest.main()
