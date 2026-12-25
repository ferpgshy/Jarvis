"""A página branca: projeto sem index.html, configuração que aponta pra pasta que sumiu, arquivo importado que ninguém criou, e o "está rodando" que não estava."""
import http.server, json, pathlib, sys, tempfile, threading, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import casca_code as cc, codigo, fontes, olha_code, pasta_code as pc
import test_code_corrige as t_
tc, fala = t_.tc, t_.fala
VITE = """import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  root: 'public',
  publicDir: false,
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./public/src', import.meta.url)) } },
});
"""
PACOTE = '{"name": "loja-nova", "scripts": {"dev": "vite"}, "dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"}, "devDependencies": {"vite": "^5.0.0"}}'
APP = "import { Topo } from './components/Topo.jsx';\n\nexport default function App() {\n  return <Topo />;\n}\n"
TOPO = "export function Topo() {\n  return <header>Minha loja</header>;\n}\n"

VER = """cadê o preview?|cadê a prévia|cade o site|cadê a página?|onde tá o site|onde está a prévia?|onde fica o preview|mostra o site|mostra a prévia aí|abre o site|abre a página|abre o preview de novo|abre no navegador|quero ver o site|quero ver a prévia|deixa eu ver o site|quero ver como ficou|cadê o resultado?|mano, cadê o preview?|jarvis cadê a prévia|roda o site|abre aí pra eu ver|mostra a tela|me mostra a página|cadê meu site|cadê a loja?|carrega a prévia|posso ver o site?""".split("|")
BRANCO = """tela branca|tá tudo branco|a tela tá branca|ficou tudo em branco|a página ficou em branco|página em branco|não abre|não abriu|o site não abre|a página não abre|o preview não abre|não aparece nada|nada aparece|não carrega|não carregou|a prévia não carrega|tá vazio|tela vazia|o site não funciona|não tá abrindo|não consigo ver|não vejo nada|deu 404|tá dando 404|a prévia tá em branco|mano a tela ta branca""".split("|")
NEGA = """tá não|ta nao|não tá|nao ta|não está|não abriu|tá nada|está não|não tá rodando|não tá não|abriu não|mano ta nao|não funcionou|não apareceu|apareceu não|rodou não""".split("|")
OUTRA = """muda a tela branca pra preta|cria uma página de contato|põe um fundo branco|o botão não abre o menu, conserta|cadê a função que soma?|abre o arquivo App.jsx|mostra o código do carrinho|quero um site de pizzaria|não quero mais o rodapé|troca o branco por azul|faz a página de login|o que é uma prévia?|não precisa|não muda isso|tira o preview do produto|quero ver os produtos em grade|põe a tela de carregamento|roda os testes|cadê o botão de comprar?|explica o projeto""".split("|")

class Conta(unittest.TestCase):
    def setUp(s): s.t = tempfile.TemporaryDirectory(); s.addCleanup(s.t.cleanup); s.b = pathlib.Path(s.t.name).resolve() / "loja"; s.b.mkdir()
    def poe(s, **k):
        for n, t in k.items(): s.arq(n, t)
    def arq(s, n, t): p = s.b / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, "utf-8")

    def test_dezenas_de_jeitos_de_pedir_pra_ver(s):
        s.assertEqual([x for x in VER if cc.quer_ver(x) != "ver"], []); s.assertEqual([x for x in BRANCO if cc.quer_ver(x) != "branco"], []); s.assertEqual([x for x in NEGA if not (cc.negou(x) or cc.quer_ver(x))], [])
        s.assertEqual([x for x in OUTRA if cc.quer_ver(x) or cc.negou(x)], [])
    def test_so_sobra(s):
        s.assertTrue(cc.so_sobra(s.b)); s.arq("package.json", PACOTE); s.arq("vite.config.js", VITE); s.arq("jsconfig.json", "{}"); s.arq("README.md", "oi"); s.assertTrue(cc.so_sobra(s.b)); s.arq("src/App.jsx", APP); s.assertFalse(cc.so_sobra(s.b))
    def test_configuracao_que_aponta_pra_pasta_que_sumiu(s):
        s.arq("package.json", PACOTE); s.arq("vite.config.js", VITE); s.arq("jsconfig.json", '{"compilerOptions": {"paths": {"@/*": ["./public/src/*"]}}}'); s.arq("src/App.jsx", APP); d = cc.config_velha(s.b)
        s.assertNotIn("root:", d["vite.config.js"]); s.assertNotIn("publicDir", d["vite.config.js"]); s.assertIn("URL('./src'", d["vite.config.js"]); s.assertIn("plugins: [react()]", d["vite.config.js"]); s.assertEqual(json.loads(d["jsconfig.json"])["compilerOptions"]["paths"], {"@/*": ["./src/*"]})
        for n, t in d.items(): s.arq(n, t)
        s.assertEqual(cc.config_velha(s.b), {})  # certo uma vez, não mexe mais
    def test_configuracao_que_funciona_fica_como_esta(s): s.arq("vite.config.js", VITE); s.arq("public/index.html", "<div id=root></div>"); s.arq("public/src/App.jsx", APP); s.assertEqual(cc.config_velha(s.b, "public", "public/src"), {})
    def test_faz_a_pagina_e_quem_liga_o_app(s):
        s.arq("package.json", PACOTE); s.arq("src/App.jsx", APP); s.arq("src/index.css", "body{}"); novos, raiz, casa = cc.casca(s.b); s.assertEqual((sorted(novos), raiz, casa), (["index.html", "src/main.jsx"], "", "src"))
        s.assertIn('<div id="root">', novos["index.html"]); s.assertIn('src="/src/main.jsx"', novos["index.html"]); s.assertIn("import App from './App.jsx'", novos["src/main.jsx"]); s.assertIn("./index.css", novos["src/main.jsx"]); s.assertIn("createRoot", novos["src/main.jsx"])
    def test_outros_jeitos_de_projeto(s):
        s.arq("package.json", '{"dependencies": {"react": "^17.0.2"}}'); s.arq("src/App.jsx", "export function App() { return <p>oi</p>; }\n"); m = cc.casca(s.b)[0]["src/main.jsx"]; s.assertIn("import { App } from", m); s.assertIn("ReactDOM.render(", m); s.assertNotIn("createRoot", m)
        s.arq("package.json", '{"dependencies": {"react": "19", "next": "15"}}'); s.assertEqual(cc.casca(s.b), ({}, "", ""))  # o Next tem a página dele em outro lugar
        s.arq("package.json", PACOTE); s.arq("index.html", '<div id="root"></div><script type="module" src="/src/main.jsx"></script>'); s.assertEqual(sorted(cc.casca(s.b)[0]), ["src/main.jsx"]); s.arq("src/main.jsx", "import './App.jsx';\n"); s.assertEqual(cc.casca(s.b), ({}, "", ""))
    def test_importou_e_ninguem_criou(s):
        t = "import { useCart } from './lib/useCart';\nimport Topo from './components/Topo.jsx';\nimport { Button } from '@/components/ui/button';\nimport React from 'react';\nimport './index.css';\n"; s.arq("src/App.jsx", t); s.arq("src/components/Topo.jsx", TOPO); s.arq("src/index.css", "")
        s.assertEqual(cc.sem_arquivo(s.b, "src/App.jsx", t), ["./lib/useCart", "@/components/ui/button"]); s.assertEqual(cc.onde_criar("src/App.jsx", "./lib/useCart"), "src/lib/useCart.jsx"); s.assertEqual(cc.o_que_usa(t, "./lib/useCart"), "export { useCart }"); s.assertEqual(cc.onde_criar("src/App.jsx", "@/components/ui/button"), "src/components/ui/button.jsx")
        s.assertEqual(cc.onde_criar("src/App.tsx", "./data/produtos"), "src/data/produtos.ts"); s.arq("src/lib/useCart.js", ""); s.assertEqual(cc.sem_arquivo(s.b, "src/App.jsx", "import { useCart } from './lib/useCart';\n"), [])
    def test_disse_que_esta_no_ar(s):
        pega = lambda f: bool(codigo._DISSE_NO_AR.search(fontes.sa(f)))
        s.assertEqual([f for f in ("Pronto, o site está rodando no navegador.", "O site já está rodando em http://localhost:5173.", "A página está aberta do lado.", "O servidor está no ar na porta 5173.", "Você já pode ver o site no navegador.", "O preview está online.", "A prévia está visível ao lado.") if not pega(f)], [])
        s.assertEqual([f for f in ("Criei o cabeçalho e o rodapé.", "O botão está funcionando.", "Mudei a cor do site pra azul.", "O carrinho está aberto por padrão.") if pega(f)], [])

class Servidor:
    """Um servidor deste PC que responde o que o teste mandar."""
    def __init__(s, status, corpo=b"<h1>oi</h1>"):
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(h): h.send_response(status); h.send_header("Content-Type", "text/html"); h.send_header("Content-Length", str(len(corpo))); h.end_headers(); h.wfile.write(corpo)
            def log_message(h, *a): pass
        s.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); s.url = f"http://localhost:{s.s.server_address[1]}/"; threading.Thread(target=s.s.serve_forever, daemon=True).start()
    def fecha(s): s.s.shutdown(); s.s.server_close()

class Conversa(t_.Conversa):
    for _n in [n for n in dir(t_.Conversa) if n.startswith("test_")]: locals()[_n] = None
    del _n
    def servidor(s, status, corpo=b"<h1>oi</h1>"): v = Servidor(status, corpo); s.addCleanup(v.fecha); return v.url
    def sobra(s):
        """A pessoa apagou o projeto e ficou só a configuração, apontando pra pasta que sumiu."""
        import shutil
        for p in s.b.iterdir(): shutil.rmtree(p) if p.is_dir() else p.unlink()
        (s.b / "package.json").write_text(PACOTE, "utf-8"); (s.b / "vite.config.js").write_text(VITE, "utf-8")
    def olhar(s, *rs):
        """No lugar do navegador: devolve cada resposta da lista, e repete a última."""
        rs = list(rs); vistos = []
        def olha(url, *a, **k): vistos.append(url); return {"erros": [], "vazia": False, "estilo": None, "visual": [], "mortos": [], "nada": [], "carrinho": False, "titulo": "", "foto": None, "texto": "Minha loja", "carregou": [], "fraco": [], **(rs.pop(0) if len(rs) > 1 else rs[0])}
        for n, v in (("edge", lambda: "edge"), ("olha", olha)): m = mock.patch.object(olha_code, n, v); m.start(); s.addCleanup(m.stop)
        return vistos

    def test_fez_so_as_pecas_e_a_pagina_nasce(s):
        s.sobra(); i, m = s.manda("cria uma loja em react", [tc("escrever", arquivo="src/App.jsx", conteudo=APP), tc("escrever", arquivo="src/components/Topo.jsx", conteudo=TOPO), fala("Pronto, criei a loja.")])
        s.assertIn('src="/src/main.jsx"', s.le("index.html")); s.assertIn("./App.jsx", s.le("src/main.jsx")); s.assertNotIn("root:", s.le("vite.config.js")); s.assertIn("'./src'", s.le("vite.config.js"))
        s.assertIn("`index.html`", m["texto"]); s.assertIn("`vite.config.js`", m["texto"]); s.assertEqual({x["arq"] for x in m["extra"]["code"]["mudou"]}, {"index.html", "src/main.jsx", "src/App.jsx", "src/components/Topo.jsx", "vite.config.js"})
        r = s.api("code/desfaz", {"id": i}); s.assertEqual(r["ficaram"], []); s.assertFalse((s.b / "index.html").exists()); s.assertEqual(s.le("vite.config.js"), VITE)  # tudo volta junto
    def test_so_uma_pergunta(s):
        s.sobra(); s.manda("cria uma loja em react", [tc("escrever", arquivo="src/App.jsx", conteudo=APP.replace("import { Topo } from './components/Topo.jsx';\n\n", "").replace("<Topo />", "<p>oi</p>")), fala("Pronto.")], perm="pergunta"); s.assertEqual(len([x for x in s.ped if "Completar" in x]), 1, s.ped)
    def test_projeto_que_ja_existia_nao_ganha_pagina(s):
        for n in ("index.html",): (s.b / n).unlink()
        era = s.foto(); s.manda("muda o texto do botão", [fala("Mudei nada.")]); s.assertEqual(s.foto(), era)
    def test_arquivo_que_faltou_e_cobrado(s):
        s.sobra(); app = "import { useCart } from './lib/useCart';\n\nexport default function App() {\n  const c = useCart();\n  return <p>{c.total}</p>;\n}\n"
        _, m = s.manda("cria uma loja em react", [tc("escrever", arquivo="src/App.jsx", conteudo=app), fala("Pronto."), tc("escrever", arquivo="src/lib/useCart.jsx", conteudo="export function useCart() {\n  return { total: 0 };\n}\n"), fala("Criei o que faltava.")])
        s.assertTrue((s.b / "src/lib/useCart.jsx").is_file()); s.assertTrue(any("src/lib/useCart.jsx: src/App.jsx importa ele e espera export { useCart }" in str(p["messages"][-1]["content"]) or "src/lib/useCart.jsx: src/App.jsx importa ele e espera export { useCart }" in "\n".join(str(x["content"]) for x in p["messages"]) for p in s.q.pedidos))
    def test_disse_que_esta_rodando_e_nao_esta(s):
        _, m = s.manda("põe a loja pra rodar e me avisa", [fala("Pronto, o site está rodando no navegador.")] * 4); s.assertNotIn("está rodando no navegador", m["texto"]); s.assertIn("Não tem nada no ar", m["texto"])
    def test_servidor_que_responde_404_nao_vai_pra_tela(s):
        url = s.servidor(404, b""); (s.b / "index.html").unlink(); (s.b / "src/App.jsx").unlink()
        _, m = s.manda("abre a página pra mim no painel e muda nada", [tc("mostrar", o_que=url), fala("O site está no ar em " + url)]); s.assertIsNone(m["extra"]["code"].get("previa") or None); s.assertNotIn("está no ar em", m["texto"]); s.assertTrue(any("404" in (x.get("d") or "") for x in m["extra"]["passos"]), m["extra"]["passos"])
    def test_servidor_que_responde_abre_do_lado(s):
        url = s.servidor(200); s.olhar({}); _, m = s.manda("abre a página pra mim no painel e muda nada", [tc("mostrar", o_que=url)] + [fala("O site está no ar em " + url)] * 4); s.assertEqual(m["extra"]["code"].get("previa"), url); s.assertIn("está no ar", m["texto"])
    def test_cade_o_preview_responde_sem_ia(s):
        s.olhar({}); s.q.pedidos.clear()
        for q in ("cadê o preview?", "mostra o site", "abre a página"):
            _, m = s.manda(q, [fala("NÃO ERA PRA CHAMAR")]); s.assertEqual(s.q.pedidos, [], q); s.assertIn("Abri a `index.html`", m["texto"]); s.assertTrue(m["extra"]["code"].get("previa"))
    def test_ta_nao_depois_de_dizer_que_abriu_conserta(s):
        s.olhar({"vazia": True, "texto": "", "erros": ["useCart is not defined (em src/App.jsx, linha 4)"]}, {}); i, _ = s.manda("explica o projeto", [fala("O site está pronto na página index.html.")]); s.q.pedidos.clear()
        _, m = s.manda("ta nao", [tc("editar", arquivo="src/App.jsx", trocar="Ver mais", por="Ver tudo"), fala("Consertei.")], i); s.assertTrue(s.q.pedidos); s.assertIn("não abre", s.visto())
    def test_ta_nao_solto_segue_normal(s): s.olhar({}); i, _ = s.manda("explica a soma", [fala("Soma dois números.")]); s.q.pedidos.clear(); s.manda("ta nao", [fala("O que não está?")], i); s.assertTrue(s.q.pedidos)
    def test_pasta_so_com_sobra_nao_finge(s): s.sobra(); s.q.pedidos.clear(); _, m = s.manda("cadê o preview?", [fala("O site está no ar.")]); s.assertEqual(s.q.pedidos, []); s.assertIn("Ainda não tem nenhuma página", m["texto"])
    def test_npm_run_dev_nao_prende_a_conversa(s):
        url = s.servidor(200); ficou = []; s.olhar({})
        def roda(cmd, base, parou, conta, limite, fica, dono): ficou.append(fica); return None, "VITE ready", url
        with mock.patch.object(pc, "roda", roda): _, m = s.manda("roda o projeto, pode usar npm", [tc("rodar", comando="npm run dev"), fala("O site está no ar em " + url)])
        s.assertEqual(ficou[-1:], [True]); s.assertIn("está no ar", m["texto"])
    def test_servidor_no_ar_com_a_pagina_em_branco_e_contado(s):
        url = s.servidor(200, b""); s.olhar({"vazia": True, "texto": "", "erros": ["x is not defined (em src/App.jsx, linha 4)"]})
        with mock.patch.object(pc, "roda", lambda cmd, base, *a, **k: (None, "VITE ready", url)): _, m = s.manda("roda o projeto, pode usar npm", [tc("rodar", comando="npm run dev")] + [fala("O site está no ar.")] * 6)
        s.assertNotIn("O site está no ar", m["texto"]); s.assertIn("página não abre", m["texto"]); s.assertIn("x is not defined", m["texto"])
    def test_pediu_um_site_e_so_tinha_as_pecas(s):
        (s.b / "index.html").unlink(); (s.b / "src/main.jsx").unlink(); s.manda("cria um site de ecommerce genérico", [fala("O site está pronto.")] * 4); s.assertTrue((s.b / "index.html").is_file()); s.assertTrue((s.b / "src/main.jsx").is_file())
    def test_npm_run_dev_que_nao_abre_e_contado(s):
        url = s.servidor(404, b"")
        with mock.patch.object(pc, "roda", lambda cmd, base, *a, **k: (None, "VITE ready", url)): _, m = s.manda("roda o projeto, pode usar npm", [tc("rodar", comando="npm run dev"), fala("Pronto, o site está rodando no navegador.")])
        s.assertNotIn("está rodando no navegador", m["texto"]); s.assertTrue(any("404" in str(x["content"]) for p in s.q.pedidos for x in p["messages"]))

if __name__ == "__main__": unittest.main()
