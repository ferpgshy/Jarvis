"""O que o Code errou numa conversa de verdade, refeito: regra do Jarvis virando fala da pessoa, correção que perdia o pedido, pacote inventado, imitação do shadcn, TypeScript em .jsx, "já estava assim antes" do que ele mesmo quebrou, e releitura sem fim."""
import json, pathlib, shutil, sys, tempfile, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import caixa, codigo, npm_code, olha_code, pasta_code as pc, separa_code as sep, shad_code as shad
import test_codigo as tc_
from test_codigo import fala, tc
import test_code_pastas as tp

CORRIGE = ("nao mano, pode rodar npm install", "não, pode usar npm", "n, usa azul", "nn, era pra ser verde", "não é isso, usa o shadcn", "mas sem mexer no rodapé", "só que com o fundo preto", "na verdade é pra usar a fonte Inter", "na real era azul", "aliás, usa tailwind", "pode usar npm", "pode rodar npm install", "pode instalar o que precisar", "sem CDN", "sem npm", "com npm mesmo", "com o tema escuro",
           "nada de CDN", "em vez de CDN usa npm", "ao invés disso usa o vite", "prefiro com npm", "melhor usar o vite", "era pra usar o oficial", "era pra ser azul", "é pra usar o oficial", "é só no cabeçalho", "quis dizer azul claro", "eu quis dizer o botão de cima", "eu disse shadcn, não imitação", "eu falei pra usar o oficial", "falei azul", "pedi o oficial", "esqueceu do botão de comprar", "faltou o rodapé",
           "também põe o tema escuro", "só não mexe no menu", "só usa o oficial", "usa npm", "use o npm", "usar o vite", "utiliza o shadcn oficial", "roda npm install", "instala o tailwind", "libera o npm, pode usar", "deixo usar npm", "evita CDN", "cara, usa npm", "mano não, pode usar npm", "po não era isso, usa o oficial", "calma, usa o vite", "e sem o carrinho", "e não mexe no css", "continua mas usa npm", "segue, só que com npm",
           "opa, sem CDN por favor", "ah não, usa npm", "vc pode usar npm", "dessa vez usa o oficial", "não não, usa azul", "pode usar npm?", "não precisa de CDN, usa npm", "troca por azul")
OUTRA = ("cria um site de receitas", "faz uma página de contato", "muda a cor do botão pra azul", "esquece isso, faz um blog", "não, esquece", "deixa pra lá", "não, deixa quieto", "deixa assim", "cancela", "desisto", "não quero mais", "não precisa mais", "não", "não, para", "para", "chega", "nada disso", "outra coisa: faz um relógio", "não faz mais nada", "agora quero um jogo da velha", "novo projeto: calculadora", "por que parou?", "o que você fez?",
         "me explica o que é CDN", "pode me explicar o erro?", "pode me dizer onde parou", "não entendi, o que é npm?", "desfaz", "volta tudo como estava", "", "https://ui.shadcn.com/", "quero saber quanto falta", "não vou mexer nisso, cancela")


class Corrigir(unittest.TestCase):
    eu, ele = staticmethod(lambda t: {"role": "user", "content": t}), staticmethod(lambda t: {"role": "assistant", "content": t})
    def test_e_correcao(s):
        for t in CORRIGE:
            with s.subTest(t): s.assertTrue(codigo.corrige(t))
    def test_e_outra_coisa(s):
        for t in OUTRA:
            with s.subTest(t): s.assertFalse(codigo.corrige(t))
    def test_correcao_leva_o_pedido(s):
        ditas = ["quero que o site seja inteiro em shadcn", "continua", "arruma, quero tudo 100% no shad", "https://exemplo.com/ui", "resolva", "resolva"]; h = [s.eu("resolva"), s.ele(codigo.PAROU)]
        t, foi = codigo.pedido_inteiro("nao mano, pode rodar npm install", h, ditas); s.assertTrue(foi); s.assertTrue(t.startswith("arruma, quero tudo 100% no shad\nhttps://exemplo.com/ui\n"), t); s.assertIn("pode rodar npm install", t); s.assertTrue(codigo.pede_fazer(t)); s.assertTrue(shad.PEDIU.search(t))
        s.assertEqual(codigo.exatos(t), ["100%"])  # a correção não é "texto exato" pra pôr na página
        t, _ = codigo.pedido_inteiro("e sem o carrinho", [s.eu("x"), s.ele(codigo.PAROU)], [*ditas, "nao mano, pode rodar npm install"]); s.assertTrue(t.startswith("arruma, quero tudo 100% no shad"), t); s.assertIn("npm install", t); s.assertIn("carrinho", t)  # corrigiu duas vezes: o pedido continua lá
    def test_so_quando_o_pedido_ficou_aberto(s):
        s.assertEqual(codigo.pedido_inteiro("não, usa azul", [s.eu("põe um botão"), s.ele("Pus o botão.")], ["põe um botão"]), ("não, usa azul", False)); s.assertEqual(codigo.pedido_inteiro("faz um blog", [s.eu("a loja"), s.ele(codigo.PAROU)], ["faz a loja"]), ("faz um blog", False)); s.assertEqual(codigo.pedido_inteiro("não, usa azul", [], []), ("não, usa azul", False))
    def test_terminal_so_pra_ler(s):
        for c in ("Get-Content src/App.jsx", "Get-ChildItem -Path package.json | Select-Object -ExpandProperty Content", 'Get-Content a.jsx | Select-String -Pattern "style="', "cat a.txt", "type a.txt", "ls src | sort", "findstr /s x *.js", "gci -Recurse"):
            with s.subTest(c): s.assertTrue(codigo._SO_OLHA.fullmatch(c))
        for c in ("Get-Content a | Set-Content b", "cat a > b", "ls; Remove-Item a", "npm install", "python a.py", "Get-Content $(Remove-Item a)", "type a & del a", "Get-ChildItem | Remove-Item", "ls | % { rm $_ }", "Get-Content a | Out-File b"):
            with s.subTest(c): s.assertFalse(codigo._SO_OLHA.fullmatch(c))
    def test_a_regra_nao_vira_fala_da_pessoa(s):
        s.assertNotIn("npm", codigo.SIS + codigo.REACT); s.assertIn("é regra do Jarvis, e não fala da pessoa", codigo.SIS)


CARD = """import * as React from 'react';
import { cva } from 'class-variance-authority';

const cartao = cva('rounded', {
  variants: { cor: { a: 'x' } },
});

export function Card({ className, ...p }) { return <div className={cartao({ className })} {...p} />; }
export function CardHeader({ ...p }) { return <div {...p} />; }
export function CardTitle({ ...p }) { return <h3 {...p} />; }
"""
@unittest.skipUnless(shutil.which("node"), "sem Node")
class Pecas(unittest.TestCase):
    def test_a_familia_do_card_fica_junta(s):
        for n in ("public/src/components/ui/Card.jsx", "src/components/ui/card.jsx", "components/ui/card.tsx"):
            with s.subTest(n), s.assertRaisesRegex(pc.Erro, "uma peça só"): sep.planeja(CARD, n)
    def test_nunca_nasce_components_dentro_de_components(s):
        novos, _ = sep.planeja(tp.APP, "public/src/components/ui/Tudo.jsx"); s.assertTrue(novos); s.assertFalse([n for n in novos if "components/components" in n or "components/lib" in n or "components/data" in n], list(novos)); s.assertTrue(all(n.startswith("public/src/") for n in novos))
    def test_tira_so_os_tipos(s):
        t = 'import { cva, type VariantProps } from "x"\ninterface P { a: string }\nexport function B({ a }: P) {\n  return <b>{a as string}</b>\n}\n'; r = pc.sem_tipos(t); s.assertNotIn("VariantProps", r); s.assertNotIn("interface", r); s.assertIn("<b>{a", r); s.assertEqual(r.count("\n"), t.count("\n")); s.assertIn('from "x"', r)
        s.assertEqual(pc.sem_tipos("export default () => <p>oi</p>\n"), ""); s.assertEqual(pc.sem_tipos("const a = (; <p>\n"), ""); s.assertIn("ção", pc.sem_tipos('import type { A } from "a"\nexport default () => <p>ção</p>\n'))
    @unittest.skipUnless(olha_code.edge(), "sem navegador")
    def test_texto_ilegivel_em_oklch_e_em_degrade(s):
        """As cores do Tailwind 4 são oklch(), e a conferência não entendia: dizia que estava tudo legível."""
        casos = {  # nome: (estilo do bloco, cor da letra, é ruim?)
            "preto no degrade escuro": ("linear-gradient(to bottom right in oklab, oklch(0.21 0.04 265), oklch(0.52 0.105 223))", "oklch(0.13 0.04 264)", True), "branco no mesmo": ("linear-gradient(to bottom right in oklab, oklch(0.21 0.04 265), oklch(0.52 0.105 223))", "oklch(0.98 0 0)", False),
            "escuro no escuro": ("oklch(0.2 0.02 260)", "oklch(0.25 0.02 260)", True), "claro no escuro": ("oklch(0.2 0.02 260)", "oklch(0.95 0 0)", False), "cinza do shadcn no branco": ("oklch(1 0 0)", "oklch(0.556 0 0)", False), "claro no claro": ("lab(98 0 0)", "lab(94 0 0)", True),
            "rgb no lado claro": ("linear-gradient(90deg, rgb(255,255,255) 0%, rgb(255,255,255) 70%, rgb(0,0,0) 100%)", "rgb(20,20,20)", False), "rgb no lado escuro": ("linear-gradient(90deg, rgb(10,10,10) 0%, rgb(10,10,10) 90%, rgb(255,255,255) 100%)", "rgb(20,20,20)", True)}
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d); (b / "a.html").write_text("<!doctype html><meta charset=utf-8><body style='margin:0'>" + "".join(f"<p style='margin:0;height:70px;width:600px;line-height:70px;text-align:center;background:{f};color:{c}'>{n}</p>" for n, (f, c, _) in casos.items()), "utf-8"); v = olha_code.vistoria(pc.previa(b, "a.html"), clica=False, largura=1280)
        diz = " ".join(a["t"] for a in v["telas"][0]["acha"]); s.assertRegex(diz, "não dá pra ler|difíceis de ler|difícil de ler")
        achou = {n for n in casos if f'"{n[:40]}"' in diz}; s.assertFalse({n for n, x in casos.items() if not x[2]} & achou, diz); total = sum(int(x) for x in __import__("re").findall(r"(\d+) textos", diz)) + diz.count("Um texto está"); s.assertEqual(total, sum(x[2] for x in casos.values()), diz)
    @unittest.skipUnless(olha_code.edge(), "sem navegador")
    def test_letra_do_shadcn_no_fundo_de_cor(s):
        """A faixa azul-escura com a letra preta passou como "sem texto ilegível"."""
        css = ":root{--primary:oklch(0.21 0.04 265);--primary-foreground:oklch(0.98 0 0)} body{margin:0;color:oklch(0.13 0.04 264)} .from-primary{background:linear-gradient(to bottom right in oklab,var(--primary),oklch(0.52 0.105 223))} .text-primary-foreground{color:var(--primary-foreground)} h1{margin:0;padding:80px;text-align:center}"
        with tempfile.TemporaryDirectory() as d:
            b = pathlib.Path(d)
            for n, k in (("ruim", ""), ("boa", " text-primary-foreground")): (b / f"{n}.html").write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style><section class='from-primary{k}'><h1>Oferta da semana</h1></section>", "utf-8")
            r = {n: olha_code.olha(pc.previa(b, n + ".html"), lambda: False) for n in ("ruim", "boa")}
        s.assertEqual((r["ruim"]["visual"], r["boa"]["visual"], r["boa"]["fraco"]), ([], [], [])); s.assertEqual(len(r["ruim"]["fraco"]), 1, r["ruim"]); s.assertIn("Oferta da semana", r["ruim"]["fraco"][0]); s.assertIn("ponha a classe text-primary-foreground", r["ruim"]["fraco"][0])
    def test_confere_o_texto_e_nao_o_disco(s):
        with tempfile.TemporaryDirectory() as d: p = pathlib.Path(d) / "a.jsx"; p.write_text("const a = (;\n", "utf-8"); s.assertEqual(pc.confere(p, "export default () => <p>é</p>\n"), ""); s.assertIn("linha 1", pc.confere(p, "const a = (; <p>\n"))
    def test_peca(s):
        for n, k in (("src/components/ui/Button.jsx", "button"), ("src/components/ui/DropdownMenu.jsx", "dropdown-menu"), ("components/ui/card.tsx", "card"), ("src/components/Button.jsx", ""), ("src/components/ui/Vitrine.jsx", "")): s.assertEqual(shad.peca(n), k)


QUEBRADO = "import * as React from 'react';\nimport { cva, type VariantProps } from 'class-variance-authority';\nexport function Botao(p) { return <button {...p} />; }\n"
class Conversa(tp.NoCode):
    """Pela porta da frente: as mensagens de verdade, na ordem em que aconteceram."""
    for _n in [n for n in dir(tp.NoCode) if n.startswith("test_")]: locals()[_n] = None
    del _n
    def setUp(s):
        super().setUp(); s.rodou = []
        def roda(cmd, base, *a, **k): s.rodou.append(cmd); return s.sai(cmd)
        s.sai = lambda cmd: (0, "added 9 packages", "")
        for alvo, n, v in ((pc, "roda", roda), (npm_code, "_tem", lambda n: n != "tinitailwind"), (npm_code, "_baixados", lambda ns: {n: 12 if n.startswith("raro") else 10 ** 6 for n in ns})): m = mock.patch.object(alvo, n, v); m.start(); s.addCleanup(m.stop)
    def para(s, texto, fila, id=None, **cfg):
        """Manda, e a pessoa clica em Parar no meio."""
        i, m = s.manda(texto, fila, id, **cfg); b = s.banco(); b._faz("update mensagens set texto='', extra=? where id=?", json.dumps({**m["extra"], "parou": True}), m["id"]); return i
    def banco(s): import chat; return chat._disco() if hasattr(chat, "_disco") else chat.disco()
    def visto(s): return "\n".join(str(x["content"]) for x in s.q.pedidos[-1]["messages"])

    def test_pode_usar_npm_continua_o_shadcn(s):
        i = s.para("quero 100% no shadcn", [fala("Fazendo.")]); s.q.pedidos.clear(); s.ped.clear()
        _, m = s.manda("nao mano, pode rodar npm install", [fala("Pronto.")], i); t = str(s.q.pedidos[0]["messages"][-1]["content"]); sis = str(s.q.pedidos[0]["messages"][0]["content"])
        s.assertIn("quero 100% no shadcn", t); s.assertIn("pode rodar npm install", t); s.assertIn("DEIXOU usar o npm", sis); s.assertNotIn("não rode npm", sis)
        s.assertEqual(s.rodou, ["npm install"]); s.assertEqual([x for x in s.ped if "Rodar" in x], []); s.assertIn("Já rodei npm install", t); s.assertIn("Rodei `npm install`", m["texto"]); s.assertIn("já tinha liberado o npm", m["texto"])
        s.assertIn("roda na hora", sis); s.assertTrue(any("já liberou o npm" in (x.get("d") or "") for x in m["extra"]["passos"]))  # a tela diz por que não perguntou
    def test_liberou_antes_e_o_npm_nao_pergunta_mais(s):
        i, _ = s.manda("pode usar npm install", [fala("Beleza.")]); s.ped.clear(); s.rodou.clear()
        s.manda("põe uma busca", [tc("rodar", comando="npm install zod"), fala("Pronto.")], i); s.assertIn("npm install zod", s.rodou); s.assertEqual([x for x in s.ped if "Rodar" in x], [])
        s.manda("agora sem npm", [tc("rodar", comando="npm install zod"), fala("Pronto.")], i); s.assertEqual(len([x for x in s.ped if "Rodar" in x]), 1)
    def test_liberar_o_npm_nao_libera_o_resto(s):
        s.manda("cria a busca, pode usar npm", [*(tc("rodar", comando=c) for c in ("npx criar-x", "node x.js", "npm install zod; node x.js", "npm install -g zod")), fala("Pronto.")]); s.assertEqual(len([x for x in s.ped if "Rodar" in x]), 4, s.ped)
        s.ped.clear(); s.manda("arruma, pode usar npm", [tc("rodar", comando="npm install; Remove-Item src -Recurse"), fala("Pronto.")]); s.assertEqual([x for x in s.ped if "Rodar" in x], ["Este comando apaga coisa. Rodar?"])
    def test_pacote_pouco_usado_ainda_pergunta(s):
        s.deixa = lambda t: "raro-demais" not in t; s.manda("cria a busca, pode usar npm", [tc("rodar", comando="npm install raro-demais"), tc("rodar", comando="npm install zod"), fala("Pronto.")]); ps = [x for x in s.ped if "Rodar" in x]
        s.assertIn("raro-demais é pouco usado no npm (12 downloads", ps[0]); s.assertEqual(ps[1], "Rodar?"); s.assertEqual([c for c in s.rodou if "raro" in c], [])  # disse não a um: o próximo volta a perguntar
    def test_libera_ou_tira_o_npm_no_meio(s):
        import palco; falta = [(lambda: True, "pode usar npm"), (lambda: "npm install dayjs" in s.rodou, "não instala mais nada")]
        with mock.patch.object(palco, "recados", lambda c: [falta.pop(0)[1]] if falta and falta[0][0]() else []): s.manda("cria a busca", [tc("rodar", comando="npm install zod"), tc("rodar", comando="npm install dayjs"), tc("rodar", comando="npm install clsx"), fala("Pronto.")])
        s.assertEqual([x for x in s.ped if "Rodar" in x], ["Rodar?"], s.rodou); s.assertEqual([c for c in s.rodou if "install " in c], ["npm install zod", "npm install dayjs", "npm install clsx"])
    def test_sem_falar_de_npm_ele_nao_roda(s):
        s.manda("quero 100% no shadcn", [fala("Pronto.")]); s.assertEqual(s.rodou, []); sis = str(s.q.pedidos[0]["messages"][0]["content"]); s.assertIn("não é pedido da pessoa", sis)
        s.q.pedidos.clear(); s.manda("quero 100% no shadcn, sem npm", [fala("Pronto.")]); s.assertEqual(s.rodou, []); s.assertIn("pediu pra não usar o npm", str(s.q.pedidos[0]["messages"][0]["content"]))
    def test_nao_deixou_o_npm_e_ele_nao_insiste(s):
        s.deixa = lambda t: "Rodar" not in t; s.manda("quero 100% no shadcn, pode rodar npm install?", [fala("Segui sem.")]); s.assertEqual(s.rodou, []); s.assertEqual(len([x for x in s.ped if "Rodar" in x]), 1); s.assertIn("não deixou rodar npm install", str(s.q.pedidos[0]["messages"][-1]["content"]))
    def test_npm_deu_errado_e_a_ia_conserta(s):
        n = []; s.sai = lambda cmd: n.append(cmd) or ((1, "npm error 404 Not Found - GET https://registry.npmjs.org/tinitailwind - Not found", "") if len(n) == 1 else (0, "ok", "")); p = json.loads(s.le("package.json")); p["dependencies"]["tinitailwind"] = "^1.0.0"; (s.b / "package.json").write_text(json.dumps(p, indent=2), "utf-8")
        s.manda("instala as dependências", [tc("ler", arquivo="package.json"), tc("editar", arquivo="package.json", trocar=',\n    "tinitailwind": "^1.0.0"', por=""), fala("Tirei o que não existe.")]); s.assertIn("tinitailwind não existe no npm", str(s.q.pedidos[0]["messages"][-1]["content"])); s.assertEqual(s.rodou, ["npm install"] * 2)
    def test_comando_sem_futuro_nem_pergunta(s):
        _, m = s.manda("arruma o tailwind, pode usar npm", [tc("rodar", comando="npm install -D postcss && npx tinitailwind init"), tc("rodar", comando="npx tailwindcss init -p"), tc("rodar", comando="Get-Content package.json"), fala("Não deu.")]); s.assertEqual([c for c in s.rodou if c != "npm install"], []); s.assertEqual([x for x in s.ped if "Rodar" in x], [])
        ds = " ".join(x.get("d") or "" for x in m["extra"]["passos"]); s.assertIn("tinitailwind não existe", ds); s.assertIn("não tem mais o comando init", ds); s.assertIn("não precisa do terminal", ds)
    def test_recado_interno_nao_aparece(s):
        _, m = s.manda("cria o src/a.js", [tc("escrever", arquivo="src/a.js", conteudo="export const a = 1;\n"), fala("Agora use a próxima ferramenta ou escreva a resposta inteira pra pessoa. Criei o `src/a.js`. Vou usar a próxima ferramenta. Ele exporta o valor 1.")]); s.assertNotIn("próxima ferramenta", m["texto"]); s.assertIn("Criei o `src/a.js`", m["texto"]); s.assertIn("exporta o valor 1", m["texto"])
    def test_mesmo_erro_de_outro_jeito(s):
        s.sai = lambda cmd: (1, f"Error: porta {len(s.rodou)} ocupada", ""); s.manda("sobe o servidor", [*(tc("rodar", comando=f"node s{i}.js") for i in range(9)), fala("Não deu.")], perm="livre"); s.assertLessEqual(len(s.rodou), 5); s.assertIn("mesmo erro", s.visto())
    def test_imitacao_do_shadcn_nao_nasce(s):
        i, m = s.manda("quero 100% no shadcn", [tc("escrever", arquivo="src/components/ui/Button.jsx", conteudo="export function Button() { return <button />; }\n"), tc("apagar", arquivo="src/components/ui/button.tsx"), fala("Pronto.")]); s.assertTrue((s.b / "src/components/ui/button.tsx").is_file()); s.assertFalse([p for p in (s.b / "src/components/ui").iterdir() if p.name == "Button.jsx"])
        ds = " ".join(x.get("d") or "" for x in m["extra"]["passos"]); s.assertIn("oficial do shadcn já está no projeto", ds); s.assertIn("Ele fica", ds)
    def test_biblioteca_que_o_oficial_usa_entra_no_package(s):
        """O site do shadcn não lista o class-variance-authority do button, e sem ele o build não fecha."""
        s.assertEqual(shad.usa("import * as React from \"react\"\nimport { cva,\n  type VariantProps } from 'class-variance-authority'\nimport { X } from '@radix-ui/react-slot/dist'\nimport './a.css'\nimport \"tw-animate-css\"\nimport { cn } from '@/lib/utils'\nexport * from 'radix-ui'\n"), ["class-variance-authority", "@radix-ui/react-slot", "tw-animate-css", "radix-ui"])
        i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); p = json.loads(s.le("package.json")); p["dependencies"].pop("class-variance-authority"); (s.b / "package.json").write_text(json.dumps(p, indent=2), "utf-8")
        _, m = s.manda("pode usar npm, instala as dependências", [fala("Pronto.")], i); s.assertIn("class-variance-authority", json.loads(s.le("package.json"))["dependencies"]); s.assertEqual(s.rodou, ["npm install"]); s.assertIn("faltava pros componentes", m["texto"])
    def test_negou_o_package_e_nao_pergunta_de_novo(s):
        i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); p = json.loads(s.le("package.json")); p["dependencies"].pop("class-variance-authority"); (s.b / "package.json").write_text(json.dumps(p, indent=2), "utf-8"); s.ped.clear(); s.deixa = False; s.banco()._faz("update conversas set code=? where id=?", json.dumps({**codigo.PADRAO, "perm": "pergunta"}), i)
        s.manda("pode usar npm, instala as dependências", [fala("Pronto.")], i); s.assertEqual(len([x for x in s.ped if "package.json" in x]), 1, s.ped); s.assertNotIn("class-variance-authority", json.loads(s.le("package.json"))["dependencies"]); s.assertEqual(s.rodou, [])
    SOLTO = """import { Button } from '@/components/ui/button';
import { theme } from './lib/theme.js';
export default function App() {
  const pct = 40;
  return (
    <main className="p-4">
      <h1 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Loja</h1>
      <div style={{
        display: 'flex',
        padding: theme.spacing.lg + ' ' + (theme.spacing.xl * 2),
        borderTop: `1px solid ${theme.colors.border}`,
      }}>oi</div>
      <div className="h-2" style={{ width: `${pct}%` }} />
      <div style={{ width: pct }} />
      <label htmlFor="a">Nome</label>
      <input type="checkbox" id="b" />
      <p className={pct > 3 ? 'a' : 'b'} style={{ padding: '1rem' }}>resto</p>
      <Button onClick={() => alert(1)}>Comprar</Button>
    </main>
  );
}
"""
    def _finge(s, **mais):
        """O navegador diz que abriu, com estes arquivos."""
        for n, v in (("edge", lambda: "x"), ("olha", lambda *a, **k: {"erros": [], "vazia": False, "texto": "Loja", "estilo": {}, "carregou": ["index.html", "src/main.jsx", "src/App.jsx", "src/components/ui/button.tsx"], **mais}), ("vistoria", lambda *a, **k: None)): m = mock.patch.object(olha_code, n, v); m.start(); s.addCleanup(m.stop)
    def test_estilo_solto_vira_classe_por_regra(s):
        """Sem a IA: a pequena errava a cópia do trecho e levava 15 segundos em cada um."""
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/lib").mkdir(exist_ok=True); (s.b / "src/lib/theme.js").write_text("export const theme = {\n  colors: { border: '#e4e4e7' },\n  spacing: { lg: '1.5rem', xl: '2rem' },\n};\n", "utf-8"); (s.b / "src/App.jsx").write_text(s.SOLTO, "utf-8", newline="\n"); s.q.pedidos.clear()
        _, m = s.manda("quero o projeto todo no shadcn", [fala("Tudo no shadcn.")], i); x = s.le("src/App.jsx"); s.assertIn('<h1 className="text-xl font-semibold">Loja</h1>', x); s.assertIn('<div className="flex border-t', x); s.assertIn('<Label htmlFor="a">Nome</Label>', x); s.assertIn("import { Label } from '@/components/ui/label';", x)
        for fica in ("style={{ width: `${pct}%` }}", "style={{ width: pct }}", '<input type="checkbox" id="b" />', "className={pct > 3 ? 'a' : 'b'} style={{ padding: '1rem' }}"): s.assertIn(fica, x)
        s.assertFalse([p for p in s.q.pedidos if "não sobrou nenhum" in str(p["messages"][-1]["content"])]);  # sobrou um, então não diz que acabou
        s.assertIn("3 trechos do `src/App.jsx`", m["texto"]); s.api("code/desfaz", {"id": i}); s.assertEqual(s.le("src/App.jsx"), s.SOLTO)
    def test_conta_o_que_ficou_fora_do_shadcn(s):
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/App.jsx").write_text(s.SOLTO, "utf-8", newline="\n"); s.q.pedidos.clear()
        _, m = s.manda("quero o projeto todo no shadcn", [fala("O projeto já está 100% configurado para usar o shadcn/ui. Não preciso fazer mais nada. Olhei o App.jsx.")], i); t = m["texto"]
        s.assertIn("Ainda não está 100% no shadcn", t); s.assertRegex(t, r"1 trecho do `src/App.jsx` \(linha \d+\)"); s.assertNotIn("100% configurado", t); s.assertNotIn("mais nada", t); s.assertIn("Olhei o App.jsx", t)
        x = next(str(p["messages"][-1]["content"]) for p in s.q.pedidos if "ainda está fora do shadcn" in str(p["messages"][-1]["content"])); s.assertIn("resto</p>", x); s.assertNotIn("${pct}", x); s.assertNotIn("checkbox", x)
    def test_era_so_isso_e_a_ia_nem_entra(s):
        """A IA pequena, avisada de que estava pronto, ainda editava o rótulo oficial e deixava ele apagado."""
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/App.jsx").write_text("export default function App() { return <main style={{ padding: 16 }}><h1 style={{ fontWeight: 600 }}>Loja</h1></main>; }\n", "utf-8"); s.q.pedidos.clear()
        with mock.patch.object(codigo.Obra, "_prepara", lambda o, *a, _f=codigo.Obra._prepara: (_f(o, *a), setattr(o, "plano", ["src/App.jsx"]))[0]): _, m = s.manda("quero o projeto todo no shadcn", [], i)  # planejado que já existe não é trabalho que falta
        s.assertEqual(s.q.pedidos, []); s.assertIn('<main className="p-4">', s.le("src/App.jsx")); s.assertIn("O projeto está todo no shadcn.", m["texto"]); s.assertIn("2 trechos", m["texto"])
    def test_oficial_nao_se_edita_nesse_pedido(s):
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); n = next(str(p.relative_to(s.b)).replace("\\", "/") for p in s.b.rglob("ui/button.*")); era = s.le(n); linha = next(l for l in era.split("\n") if "className" in l and era.count(l) == 1)
        s.manda("quero o projeto todo no shadcn e muda o titulo pra Mercado", [tc("ler", arquivo=n), tc("editar", arquivo=n, trocar=linha, por=linha + " "), fala("Mudei.")], i); s.assertEqual(s.le(n), era); s.assertIn("oficial do shadcn e está certo", str(s.q.pedidos))
        s.manda("no projeto todo, deixa o botão do shadcn mais redondo", [tc("ler", arquivo=n), tc("editar", arquivo=n, trocar=linha, por=linha + " "), fala("Mudei.")], i); s.assertNotEqual(s.le(n), era)
    def test_quando_o_pedido_e_so_isso(s):
        for x in ("quero 100% no shad", "arruma isso, quero a loja 100% no shad, olha o site e ve como usar\nhttps://ui.shadcn.com/", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: nao mano, pode rodar npm install)", "passa tudo pro shadcn", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: nao mano, pode rodar npm install)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: pode instalar)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: não, pode baixar o pacote)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: claro que pode usar npm)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: po, roda o npm install)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: libero o npm)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: pode executar o comando)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: sim, instala as bibliotecas)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: pode usar yarn)", "quero 100% no shadcn\n(Depois a pessoa corrigiu, e isto vale mais do que o que está acima: autorizo, instala)", "passe o projeto inteiro para o shadcn/ui", "converte o site todo pra shadcn", "migra a loja toda pro shadcn, por favor", "deixa tudo em shadcn", "quero o app inteiro com shadcn",
                  "troca todos os componentes pelos do shadcn".replace("pelos", "para os"), "usa shadcn no projeto inteiro", "bota shadcn em todas as telas", "coloca shadcn no site todo mano", "o projeto todo no shad cn, pode instalar", "termina de passar tudo pro shadcn", "continua passando".replace("passando", "a passar tudo pro shadcn"), "faz tudo com shadcn e tailwind", "quero todas as páginas no padrão shadcn"):
            with s.subTest(x): s.assertTrue(codigo.so_shad(x))
        for x in ("tudo no shadcn e põe tema escuro", "passa tudo pro shadcn e adiciona um carrinho", "quero 100% no shadcn com botão vermelho", "tudo no shadcn, menos o cabeçalho", "deixa tudo em shadcn e muda o título pra Mercado", "shadcn no projeto todo e conserta o login", "quero tudo no tailwind", "o que é shadcn?", "tudo no shadcn e apaga o arquivo velho", "tudo no shadcn, com uma tabela de preços", "passa o projeto todo pro shadcn e traduz pro inglês", "quero 100% de cobertura no projeto"):
            with s.subTest(x): s.assertFalse(codigo.so_shad(x))
    def test_nao_sobrou_nada_e_a_ia_nem_para_pra_pensar(s):
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/App.jsx").write_text("export default function App() { return <main style={{ padding: 16 }}><h1 style={{ fontWeight: 600 }}>Loja</h1></main>; }\n", "utf-8"); s.q.pedidos.clear()
        _, m = s.manda("quero o projeto todo no shadcn e conta quantas telas tem", [fala("Ficou tudo no shadcn.")], i); s.assertIn("não sobrou nenhum", str(s.q.pedidos[0]["messages"][-1]["content"])); s.assertFalse(s.q.pedidos[0].get("think")); s.assertIn("Ficou tudo no shadcn.", m["texto"]); s.assertNotIn("Ainda não está", m["texto"])
    def test_termina_o_que_falta_e_ai_sim_diz_que_acabou(s):
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/App.jsx").write_text(s.SOLTO, "utf-8", newline="\n")
        _, m = s.manda("quero o projeto todo no shadcn", [fala("Vou ver."), tc("editar", arquivo="src/App.jsx", trocar="<p className={pct > 3 ? 'a' : 'b'} style={{ padding: '1rem' }}>", por="<p className={pct > 3 ? 'a p-4' : 'b p-4'}>"), fala("Passei o parágrafo.")], i); s.assertIn("'a p-4' : 'b p-4'", s.le("src/App.jsx")); s.assertNotIn("Ainda não está 100%", m["texto"])
    def test_o_nao_de_antes_nao_trava_a_retomada(s):
        """Clicou Não num comando, parou, e depois mandou continuar: o Não era daquele comando, e não do pedido inteiro."""
        s._finge(); i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/App.jsx").write_text(s.SOLTO, "utf-8", newline="\n"); s.deixa = lambda t: "Rodar" not in t
        s.manda("quero o projeto todo no shadcn", [tc("rodar", comando="node servidor.js"), fala("Parei.")], i); b = s.banco(); m = [{**x, "extra": x["extra"] if isinstance(x["extra"], dict) else json.loads(x["extra"] or "{}")} for x in b.mensagens(i)]; s.assertTrue([p for p in m[-1]["extra"]["passos"] if p["e"] == "recusado"]); s.assertFalse([p for p in s.q.pedidos if "ainda está fora do shadcn" in str(p["messages"][-1]["content"])])
        b.andando_comeca(i, m[-2]["id"], "{}"); b.andando_guarda(i, json.dumps({"pedido": "quero o projeto todo no shadcn", "passos": m[-1]["extra"]["passos"]})); b.andando_para(i); b._faz("update mensagens set texto='', extra=? where id=?", json.dumps({**m[-1]["extra"], "parou": True, "volta": True}), m[-1]["id"])
        s.deixa = True; s.q.pedidos.clear(); s.manda("continua", [fala("Ok.")], i); s.assertTrue([p for p in s.q.pedidos if "ainda está fora do shadcn" in str(p["messages"][-1]["content"])])
    def test_pediu_so_um_botao_nao_mexe_no_resto(s):
        s._finge(); (s.b / "src/App.jsx").write_text(s.SOLTO.replace("import { Button } from '@/components/ui/button';\n", ""), "utf-8", newline="\n"); _, m = s.manda("põe um button do shadcn no topo", [fala("Pus.")]); s.assertNotIn("Ainda não está 100%", m["texto"]); s.assertFalse([p for p in s.q.pedidos if "ainda está fora do shadcn" in str(p["messages"][-1]["content"])])
    def test_letra_certa_no_fundo_de_cor(s):
        vezes = []; aviso = "2 textos estão apagados, difíceis de ler no fundo deles: \"Oferta\" (h1.text-4xl). Esse texto está em cima de section.faixa, que usa from-primary: ponha a classe text-primary-foreground nele."
        s._finge(); m_ = mock.patch.object(olha_code, "olha", lambda *a, **k: vezes.append(1) or {"erros": [], "vazia": False, "texto": "Loja", "estilo": {}, "carregou": ["index.html", "src/App.jsx"], "fraco": [] if "text-primary-foreground" in s.le("src/App.jsx") else [aviso]}); m_.start(); s.addCleanup(m_.stop)
        (s.b / "src/App.jsx").write_text('export default function App() { return <section className="faixa bg-gradient-to-br from-primary to-cyan-700"><h1 className="text-4xl">Oferta</h1></section>; }\n', "utf-8")
        _, m = s.manda("muda o título pra Promoção", [tc("ler", arquivo="src/App.jsx"), tc("editar", arquivo="src/App.jsx", trocar=">Oferta<", por=">Promoção<"), fala("Mudei.")]); s.assertIn('className="faixa bg-gradient-to-br from-primary to-cyan-700 text-primary-foreground"', s.le("src/App.jsx")); s.assertIn("cor de letra dele", m["texto"]); s.assertIn("sem texto ilegível", m["texto"])
    def test_volta_o_oficial_que_faltou(s):
        """O button.tsx tinha sumido e ficou só a imitação: antes ele achava que já estava tudo lá, por causa do input.tsx."""
        i, _ = s.manda("quero 100% no shadcn", [fala("Pronto.")]); (s.b / "src/components/ui/button.tsx").unlink(); (s.b / "src/components/ui/Button.jsx").write_text("export function Button(p) { return <button {...p} />; }\n", "utf-8"); s.manda("quero 100% no shadcn", [fala("Pronto.")], i); s.assertTrue((s.b / "src/components/ui/button.tsx").is_file()); s.assertFalse([p for p in (s.b / "src/components/ui").iterdir() if p.name == "Button.jsx"])
    @unittest.skipUnless(shutil.which("node"), "sem Node")
    def test_typescript_no_jsx_sai_na_hora(s):
        _, m = s.manda("cria o src/Botao.jsx", [tc("escrever", arquivo="src/Botao.jsx", conteudo=QUEBRADO), fala("Criei.")]); t = s.le("src/Botao.jsx"); s.assertNotIn("VariantProps", t); s.assertIn("cva", t); s.assertIn("Já tirei só os tipos", s.visto()); s.assertTrue(all(x["e"] == "feito" for x in m["extra"]["passos"] if "Escrever" in x["x"]))
        (s.b / "src/T.tsx").write_text("export type A = string\n", "utf-8"); s.manda("cria o src/U.tsx", [tc("escrever", arquivo="src/U.tsx", conteudo="export type B = string\n"), fala("Criei.")]); s.assertIn("type B", s.le("src/U.tsx"))
    def test_releitura_sem_fim_para(s):
        fila = [tc("ler", arquivo=a) for _ in range(20) for a in ("src/App.jsx", "src/main.jsx", "index.html", "package.json")]; vezes = []
        with mock.patch.object(codigo.Obra, "_ler", lambda o, a, ctx: vezes.append(a["arquivo"]) or "x" * 30000): s.manda("melhora a loja", [*fila, fala("Pronto.")], forca="maxima")
        s.assertLess(len(vezes), 60)

    def _olho(s):
        """Um navegador de mentira, que diz o mesmo que o de verdade disse naquele dia."""
        def olha(url, parou=None, **k):
            e = []; ui = s.b / "src/Botao.jsx"; h = s.le("index.html"); main = s.le("src/main.jsx")
            if "tailcss.com" in h: e.append("Não abriu https://cdn.tailcss.com/3.4.1?plugins=forms")
            grave = []
            if ui.is_file() and "type VariantProps" in ui.read_text("utf-8"): grave.append('Erro de escrita em /src/Botao.jsx: Unexpected token, expected "," (2:20)')
            elif "velho.css" in main and not (s.b / "src/velho.css").is_file(): grave.append('src/main.jsx pede "./velho.css", e esse arquivo não existe.')
            return {"erros": e + grave, "vazia": bool(grave), "texto": "" if grave else "Loja", "carregou": ["index.html", "src/main.jsx", "src/App.jsx", *(["src/Botao.jsx"] if ui.is_file() else [])], "estilo": {}}
        for n, v in (("edge", lambda: "x"), ("olha", olha)): m = mock.patch.object(olha_code, n, v); m.start(); s.addCleanup(m.stop)
    @unittest.skipUnless(shutil.which("node"), "sem Node")
    def test_o_que_ele_mesmo_quebrou_ele_conserta(s):
        with mock.patch.object(pc, "sem_tipos", lambda t: ""):  # como era antes: o arquivo quebrado ficava
            (s.b / "src/velho.css").write_text("a{}\n" * 3, "utf-8"); (s.b / "src/main.jsx").write_text("import './velho.css';\n" + s.le("src/main.jsx"), "utf-8", newline="\n")
            i, _ = s.manda("apaga o velho.css e cria o botão", [tc("apagar", arquivo="src/velho.css"), tc("escrever", arquivo="src/Botao.jsx", conteudo=QUEBRADO), tc("ler", arquivo="index.html"), tc("editar", arquivo="index.html", trocar="<head>", por='<head>\n  <script src="https://cdn.tailcss.com/3.4.1?plugins=forms"></script>'), fala("Pronto.")])
        s.assertFalse((s.b / "src/velho.css").exists()); s._olho(); s.q.pedidos.clear(); _, m = s.manda("muda o título pra Minha Loja", [tc("ler", arquivo="src/App.jsx"), tc("editar", arquivo="src/App.jsx", trocar="<h1>Loja</h1>", por="<h1>Minha Loja</h1>"), fala("Mudei.")], i)
        s.assertNotIn("VariantProps", s.le("src/Botao.jsx")); s.assertNotIn("velho.css", s.le("src/main.jsx")); s.assertIn("cdn.tailwindcss.com", s.le("index.html")); s.assertIn("Minha Loja", s.le("src/App.jsx")); s.assertNotIn("á estava assim", json.dumps(m, ensure_ascii=False)); s.assertIn("agora faça o pedido", str(s.q.pedidos[0]["messages"][-1]["content"])); s.assertIn("que eu já tinha apagado", m["texto"])
    def test_o_que_a_pessoa_quebrou_continua_dela(s):
        (s.b / "src/Botao.jsx").write_text(QUEBRADO, "utf-8"); s._olho(); _, m = s.manda("muda o título pra Minha Loja", [tc("ler", arquivo="src/App.jsx"), tc("editar", arquivo="src/App.jsx", trocar="<h1>Loja</h1>", por="<h1>Minha Loja</h1>"), fala("Mudei.")]); s.assertIn("VariantProps", s.le("src/Botao.jsx")); s.assertIn("á estava assim", json.dumps(m, ensure_ascii=False))


if __name__ == "__main__": unittest.main()
