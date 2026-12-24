"""Estilo solto do React virando classe do Tailwind, por regra: tem que ficar igual na tela, e o que não dá pra saber fica como está."""
import pathlib, shutil, sys, unittest
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent)]
import estilo_code as e, pasta_code as pc
TEMA = {"background": "0 0% 100%", "foreground": "222.2 84% 4.9%", "primary": "oklch(0.205 0 0)", "muted": "210 40% 96.1%", "muted-foreground": "215.4 16.3% 46.9%", "border": "214.3 31.8% 91.4%", "destructive": "oklch(0.577 0.245 27.325)"}
SABE = {"theme": {"spacing": {"sm": "0.5rem", "md": "1rem", "n": 8.0}, "colors": {"borda": "#e4e4e7", "cinza": "#71717a"}}}
IDA = {  # style -> classes
    "{ padding: '1rem' }": "p-4", "{ padding: 16 }": "p-4", "{ padding: '13px' }": "p-[13px]", "{ padding: '1rem 2rem' }": "py-4 px-8", "{ padding: '1rem 2rem 1rem 2rem' }": "py-4 px-8", "{ padding: '1px 2px 3px 4px' }": "pt-[1px] pr-0.5 pb-[3px] pl-1", "{ padding: 0 }": "p-0", "{ margin: '0 auto' }": "my-0 mx-auto", "{ marginTop: 'auto' }": "mt-auto", "{ marginTop: -8 }": "-mt-2", "{ margin: '-4px 0' }": "-my-1 mx-0",
    "{ fontSize: '1.25rem', fontWeight: 600 }": "text-xl font-semibold", "{ fontSize: 14 }": "text-sm", "{ fontSize: '13px' }": "text-[13px]", "{ fontWeight: 'bold' }": "font-bold", "{ textAlign: 'center' }": "text-center", "{ lineHeight: 1.6 }": "[line-height:1.6]", "{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }": "flex justify-between items-center gap-2",
    "{ display: 'flex', flexDirection: 'column' }": "flex flex-col", "{ gridTemplateColumns: 'repeat(3, 1fr)' }": "[grid-template-columns:repeat(3,1fr)]", "{ width: '100%', maxWidth: '1200px' }": "w-full max-w-[1200px]", "{ minHeight: '100vh' }": "min-h-screen", "{ width: 'calc(100% - 20px)' }": "w-[calc(100%_-_20px)]", "{ borderRadius: '8px' }": "rounded-lg", "{ borderRadius: '50%' }": "rounded-full", "{ borderRadius: 30 }": "rounded-[30px]",
    "{ color: '#64748b' }": "text-muted-foreground", "{ color: '#dc2626' }": "text-[#dc2626]", "{ color: '#fff' }": "text-white", "{ background: '#ffffff' }": "bg-background", "{ backgroundColor: '#dcfce7' }": "bg-[#dcfce7]", "{ background: 'transparent' }": "bg-transparent", "{ color: 'var(--primary)' }": "text-primary", "{ color: 'hsl(var(--muted-foreground))' }": "text-muted-foreground", "{ background: 'rgba(0, 0, 0, 0.5)' }": "bg-[rgba(0,0,0,0.5)]",
    "{ background: 'linear-gradient(90deg, #fff, #000)' }": "bg-[linear-gradient(90deg,#fff,#000)]", "{ border: '1px solid #e2e8f0' }": "border", "{ border: '2px dashed #ff0000' }": "border-2 border-dashed border-[#ff0000]", "{ border: 'none' }": "border-0", "{ borderTop: `1px solid ${theme.colors.borda}` }": "border-t", "{ boxShadow: '0 1px 2px #000' }": "[box-shadow:0_1px_2px_#000]", "{ opacity: 0.5 }": "opacity-50", "{ zIndex: 10 }": "z-10", "{ cursor: 'pointer' }": "cursor-pointer", "{ textDecoration: 'none' }": "no-underline",
    "{ padding: theme.spacing.md }": "p-4", "{ padding: theme.spacing.sm + ' ' + theme.spacing.md }": "py-2 px-4", "{ gap: theme.spacing.n * 2 }": "gap-4", "{ color: theme.colors.cinza }": "text-muted-foreground", "{ padding: theme.spacing.md + ' ' + (theme.spacing.sm * 2), marginBottom: theme.spacing.sm }": "mb-2", "{ position: 'fixed', top: 0, right: '24px' }": "fixed top-0 right-6", "{ 'fontWeight': '500', }": "font-medium", "{ /* oi */ padding: '1rem' }": "p-4", "{ flex: 1 }": "flex-1"}
FICA = ("{ width: `${pct}%` }", "{ width: largura }", "{ color: ativo ? 'red' : 'blue' }", "{ ...base }", "{ padding: f(2) }", "{ height: x.y.z }", "{ '--cor': cor }", "{ transform: `rotate(${g}deg)` }", "{ color: cores[0] }", "{ width: theme.nada.aqui }", "{ content: '\"x\"' }", "{ background: 'url(javascript:alert(1))' }")


class Estilo(unittest.TestCase):
    def test_vira_a_classe_certa(s):
        for v, c in IDA.items():
            with s.subTest(v): s.assertEqual(e.converte(f"<div style={{{v}}}>oi</div>", SABE, TEMA), (f'<div className="{c}">oi</div>', 1))
    def test_o_que_depende_de_conta_fica(s):
        for v in FICA:
            with s.subTest(v): t = f"<div style={{{v}}}>oi</div>"; s.assertEqual(e.converte(t, SABE, TEMA), (t, 0))
    def test_junta_com_as_que_ja_tinha(s):
        for a, b in (('<a className="b p-2 md:p-8 hover:underline" style={{ padding: 4 }} href="#">x</a>', '<a className="b hover:underline p-1" href="#">x</a>'), ("<a style={{ color: '#fff' }} className='text-sm text-black'>x</a>", '<a className="text-sm text-white">x</a>'), ("<a className={'b'} style={{ display: 'flex' }}/>", '<a className="b flex"/>'),
                     ("<a className={cn('b', x)} style={{ padding: 4 }}/>", None), ("<a className={`b ${x}`} style={{ padding: 4 }}/>", None), ("<p style={{ padding: 'NaN' }}>x</p>", "<p>x</p>")):
            with s.subTest(a): s.assertEqual(e.converte(a, SABE, TEMA)[0], b or a)
    def test_objeto_guardado_numa_constante(s): s.assertIn('<div className="p-2 flex">', e.converte("const estilos = {\n  caixa: { padding: 8, display: 'flex' },\n};\nexport default () => <div style={estilos.caixa}>oi</div>;\n", {}, TEMA)[0])
    def test_nao_se_perde_no_meio_do_codigo(s):
        t = "export default function A({ xs }) {\n  const menor = xs.length <a && b > 2; // <div style={{ padding: 1 }}\n  return (\n    <ul onClick={() => { if (1 < 2) go('}'); }} style={{\n      padding: '1rem',\n      margin: 0,\n    }}>\n      {xs.map((x) => <li key={x.id} style={{ color: '#fff' }}>{x.n > 3 ? \"it's\" : `a ${x.n} b`}</li>)}\n    </ul>\n  );\n}\n"
        x, n = e.converte(t, {}, TEMA); s.assertEqual(n, 2); s.assertIn("go('}'); }} className=\"p-4 m-0\">", x); s.assertIn('<li key={x.id} className="text-white">', x); s.assertIn("<a && b > 2; // <div style={{ padding: 1 }}", x)
        if shutil.which("node"): s.assertEqual(pc.sem_tipos(x), "")
    def test_cores(s):
        for v, r in (("222.2 84% 4.9%", (2, 8, 23)), ("oklch(0.577 0.245 27.325)", (231, 0, 11)), ("hsl(0, 0%, 100%)", (255, 255, 255)), ("#abc", (170, 187, 204)), ("rgb(1, 2, 3)", (1, 2, 3))):
            with s.subTest(v): s.assertTrue(all(abs(a - b) <= 1.5 for a, b in zip(e.rgb(v), r)), e.rgb(v))
        s.assertIsNone(e.rgb("var(--x)"))


class Oficial(unittest.TestCase):
    TEM = {"label": ["Label"], "button": ["Button", "buttonVariants"], "input": ["Input"]}
    def test_troca_a_tag_e_poe_o_import(s):
        x, n = e.oficializa('import React from "react";\nimport {\n  a,\n} from "./a.js";\n\nexport const F = () => <form><label htmlFor="n">Nome</label><input id="n" /><input type="checkbox" /><button type="submit">Ir</button></form>;\n', s.TEM); s.assertEqual(n, 3)
        s.assertIn("} from \"./a.js\";\nimport { Label } from '@/components/ui/label';\nimport { Button } from '@/components/ui/button';\nimport { Input } from '@/components/ui/input';\n\nexport", x); s.assertIn('<Label htmlFor="n">Nome</Label><Input id="n" /><input type="checkbox" /><Button type="submit">Ir</Button>', x)
    def test_nao_repete_o_import(s): x, n = e.oficializa("import { Button } from '@/components/ui/button';\nexport const F = () => <><Button>a</Button><button>b</button></>;\n", s.TEM); s.assertEqual((n, x.count("import"), x.count("<Button>")), (1, 1, 2))
    def test_nome_que_ja_e_outra_coisa(s):
        for t in ("import { Label } from './meu.jsx';\nexport const F = () => <label>a</label>;\n", "function Button(p) { return <button {...p} />; }\nexport const F = () => <Button>a</Button>;\n", "const Label = (p) => <label {...p} />;\n"):
            with s.subTest(t): s.assertEqual(e.oficializa(t, s.TEM), (t, 0))
    def test_o_miolo_do_card(s):
        c = {"card": ["Card", "CardHeader", "CardContent"]}; imp = "import { Card } from '@/components/ui/card';\n"
        x, n = e.oficializa(imp + 'const F = () => (\n  <Card className="caixa">\n    <h2>Oi</h2>\n  </Card>\n);\n', c); s.assertEqual(n, 1); s.assertIn("import { Card, CardContent } from", x); s.assertIn('<Card className="caixa">\n    <CardContent><h2>Oi</h2></CardContent>\n  </Card>', x); s.assertEqual(e.oficializa(x, c), (x, 0))
        for t in (imp + "const F = () => <Card><CardHeader>a</CardHeader></Card>;\n", imp + 'const F = () => <Card className="p-6">a</Card>;\n', imp + "const F = ({ children }) => <Card>{children}</Card>;\n", imp + "const F = () => <Card />;\n", "import { Card } from './card.jsx';\nconst F = () => <Card>a</Card>;\n"):
            with s.subTest(t): s.assertEqual(e.oficializa(t, c), (t, 0))
    def test_sem_o_oficial_no_projeto_fica(s): t = "export const F = () => <label>a</label>;\n"; s.assertEqual(e.oficializa(t, {}), (t, 0))


if __name__ == "__main__": unittest.main()
