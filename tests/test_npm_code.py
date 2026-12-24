"""O npm no Code: dezenas de jeitos de deixar ou proibir, comando que não tem como dar certo barrado antes de pedir permissão, e o que o erro quer dizer."""
import json, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import npm_code as npm

DEIXA = ("pode usar npm install", "nao mano, pode rodar npm install", "não po pode usar npm install", "pode usar o npm", "pode usar npm sim", "usa npm", "usa o npm install mesmo", "roda npm install", "roda o npm install aí", "rode npm install", "pode rodar npm install", "pode rodar o npx", "npm install", "npm i", "faz com npm",
         "faz com npm install", "instala pelo npm", "instala com npm", "instala via npm", "npm liberado", "libera o npm", "liberei o npm", "tá liberado usar npm", "deixo usar npm", "deixa ele usar npm", "autorizo o npm", "autorizo usar npm install", "permito npm", "quero com npm", "quero que use npm", "quero usar npm", "prefiro com npm",
         "cara, pode usar npm install", "mano usa npm", "Pode sim usar o npm install!", "ué, usa npm", "por mim pode usar npm", "pode instalar as dependências", "instala as dependências", "instala os pacotes", "instala as bibliotecas que precisar", "baixa as dependências", "pode instalar as libs", "pode usar yarn", "usa pnpm", "roda com bun", "npm pode", "npm pode usar", "npm de boa",
         "bora de npm, pode usar npm", "pode rodar npm install?", "n po, pode usar npm install", "não, usa npm", "não é sem npm, pode usar npm", "eu nunca falei sem npm. pode usar npm", "executa o npm install", "manda um npm install", "deixa o site 100% no shadcn, pode rodar npm install", "vai de npm mesmo", "utilize npm", "utiliza o npm install")
PROIBE = ("sem npm", "sem npm install", "não usa npm", "não use npm", "nao usa o npm", "n usa npm", "não roda npm install", "não rode npm", "não quero npm", "não quero usar npm", "não quero que use npm", "nada de npm", "npm não", "evita npm", "evite usar npm", "nunca use npm", "não instala nada pelo npm", "sem instalar dependências", "não instale pacotes", "faz sem npm install", "sem usar npm", "sem rodar npm install",
          "não pode usar npm", "não é pra usar npm", "tudo sem npm, só html", "deixa sem npm", "não precisa usar npm", "nem npm nem yarn", "npm nem pensar", "não quero que instale bibliotecas", "não instala nada", "não instala mais nada", "não baixa mais nada")
NADA = ("deixa o site 100% no shadcn", "resolva", "https://www.npmjs.com/package/react", "precisa rodar npm install?", "tem que rodar npm install?", "o que é npm?", "por que não usou npm?", "pq vc nao usa npm", "o npm install deu erro", "npm install falhou", "arruma o erro do npm", "como instala o npm?", "posso usar npm?", "muda a cor do botão", "", "instala um menu no topo", "põe um botão de baixar", "não gostei, refaz", "da pra usar npm?", "o npm não funciona aqui")


LIBERA = ("pode usar npm install", "pode sim usar o npm", "vc pode usar npm", "pode ir usando o npm", "pode usar npm sem perguntar", "pode rodar o npm install direto", "libero o npm", "tá liberado o npm", "liberado usar npm", "eu autorizo usar npm install", "deixo você usar npm", "npm tá liberado", "npm ok", "usa npm",
          "use o npm install", "roda npm install", "manda um npm install", "vai de npm", "faz com npm", "instala as dependências", "instala as libs que faltam", "instale os pacotes", "pode instalar as dependências", "pode instalar o que precisar", "pode instalar tudo que precisar", "instala com npm", "instala as dependências com npm",
          "npm install", "npm i", "quero que use npm", "quero que você rode npm install", "prefiro com npm", "não po, pode usar npm install", "nao mano pode rodar npm install", "n, pode usar npm", "não precisa perguntar, pode usar npm", "quero 100% no shadcn, pode usar npm", "arruma o menu. pode rodar npm install", "pode usar yarn", "usa pnpm",
          "beleza, usa npm", "por mim pode usar npm", "pode usar npm se precisar", "mano usa npm logo", "deixa ele usar npm", "permito o npm", "pode tacar npm install", "sem npm. aliás, pode usar npm")
SO_FALA = ("o projeto usa npm", "ele usa npm", "como usar npm", "explica como usar npm", "escreve no README que usa npm", "põe um botão escrito npm install", "cria um tutorial de como instalar pacotes", "deixa o node_modules aí", "deixa o npm quieto", "deixa eu rodar npm install", "eu rodo o npm install", "vou rodar npm install", "já rodei npm install",
           "rodei o npm install e deu certo", "instala o npm", "pode usar npm?", "posso usar npm?", "usa npm no título da página", "pode usar npm depois", "pode usar npm quando eu deixar", "pode rodar npm install só se eu confirmar", "pode apagar o npm", "npm", "o que o npm faz", "tira o npm", "usa npm no outro projeto", "um site sobre npm", "põe o texto \"pode usar npm\" no botão",
           "arruma o npm", "npm install falhou", "olha esse log:\n$ npm install\nadded 9 packages", "```\nnpm install\n```\nisso aqui falhou", "pode usar npm menos pra react", "pode rodar o npx", "Leia:\n" + "Instale as dependências\nRode npm install\nUse npm\n" * 4)
TIRA = ("não usa npm", "não pode usar npm", "sem npm", "para de usar npm", "não instala nada", "não instala mais nada", "chega de instalar coisa", "não roda mais nada", "não quero que rode comando", "me pergunta antes", "pergunta antes de instalar", "me avisa antes de rodar", "sempre me pergunta", "evita instalar pacotes", "proibido npm", "nem pensar em npm", "não usa mais o npm", "pare de instalar",
        "nunca rode npm sem me perguntar", "pode usar npm, mas me pergunta antes")

class Direto(unittest.TestCase):
    """Liberou por escrito, o cartão não aparece. Na dúvida, aparece."""
    def test_liberou(s):
        for t in LIBERA:
            with s.subTest(t): s.assertTrue(npm.liberou([], t)); s.assertTrue(npm.liberou([t], "continua"))
    def test_so_falou_dele(s):
        for t in (*SO_FALA, *(x for x in NADA if x)):
            with s.subTest(t): s.assertFalse(npm.liberou([], t))
    def test_tirou(s):
        for t in (*TIRA, *PROIBE):
            with s.subTest(t): s.assertFalse(npm.liberou(["pode usar npm"], t)); s.assertFalse(npm.liberou(["pode usar npm", t], "continua"))
    def test_outro_assunto_nao_tira(s):
        for t in ("continua", "resolva", "ainda tá feio", "o que você tá fazendo?", "põe um botão de baixar", "não tá abrindo", "o site não roda no celular", "deu erro no npm install", "por que usou npm?"):
            with s.subTest(t): s.assertTrue(npm.liberou(["pode usar npm"], t))
    def test_so_dessa_vez(s):
        for t in ("pode usar npm só dessa vez", "pode usar npm, só dessa vez", "usa npm só agora"):
            with s.subTest(t): s.assertTrue(npm.liberou([], t)); s.assertFalse(npm.liberou(["pode usar npm", t], "continua"))
    def test_texto_enorme_nao_trava(s):
        import time; a = time.time()
        for t in ("nao " * 4000, "pode " * 4000 + "npm", "sim, " * 3000 + "npm", "usa o a o a " * 2000, "x" * 60000): npm.liberou([], t)
        s.assertLess(time.time() - a, 3)

class Frases(unittest.TestCase):
    def test_deixou(s):
        for t in DEIXA:
            with s.subTest(t): s.assertIs(npm.deixou(t), True)
    def test_proibiu(s):
        for t in PROIBE:
            with s.subTest(t): s.assertIs(npm.deixou(t), False)
    def test_nao_falou_disso(s):
        for t in NADA:
            with s.subTest(t): s.assertIsNone(npm.deixou(t))
    def test_vale_a_ultima_vez(s):
        s.assertIs(npm.deixou("faz sem npm. Aliás, pode usar npm"), True); s.assertIs(npm.deixou("pode usar npm. Não, melhor sem npm"), False)
        s.assertIs(npm.deixou_em(["faz sem npm", "muda a cor", "pode usar npm install", "resolva"]), True); s.assertIs(npm.deixou_em(["pode usar npm", "agora sem npm", "continua"]), False); s.assertIsNone(npm.deixou_em(["oi", "resolva"])); s.assertIsNone(npm.deixou_em([]))
    def test_a_regra_diz_de_quem_e(s):
        s.assertIn("não é pedido da pessoa", npm.regra(None, True)); s.assertEqual(npm.regra(None, False), ""); s.assertIn("DEIXOU", npm.regra(True, True)); s.assertIn("DEIXOU", npm.regra(True, False)); s.assertIn("pediu pra não usar", npm.regra(False, True))


class Comandos(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.b = pathlib.Path(t.name) / "loja"; s.b.mkdir(); s.vistos = []
        casa = pathlib.Path(t.name) / "casa"; casa.mkdir(); m = mock.patch.object(pathlib.Path, "home", staticmethod(lambda: casa)); m.start(); s.addCleanup(m.stop)
    def poe(s, n, x): p = s.b / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(x if isinstance(x, str) else json.dumps(x), "utf-8")
    def conta(s, ns): return {n: 12 if n.startswith("raro") else 10 ** 6 for n in ns if not n.startswith("mudo")}
    def test_instalar_o_conhecido_vai_direto(s):
        s.poe("package.json", {"dependencies": {"react": "^19.0.0"}, "scripts": {"build": "tsc -b && vite build", "dev": "vite", "test": "vitest run", "limpa": "node limpa.js"}}); s.poe(".npmrc", "legacy-peer-deps=true\n"); s.poe("package-lock.json", '{"resolved": "https://registry.npmjs.org/x.tgz"}')
        for c in ("npm install", "npm i zod", "npm install -D tailwindcss@^4 '@tailwindcss/vite'", "npm install zod && npm run build", "npm run dev", "npm test", "yarn add zod", "npm ci", "npm i @radix-ui/react-slot"):
            with s.subTest(c): s.assertEqual(npm.pergunta(c, s.b, s.conta), "")
        for c in ("npx create-x", "npm i -g zod", "npm i zod --registry=http://x.y", "npm i ../fora", "npm i a/b", "npm i git+https://x/y", "npm i x.tgz", "npm i zod; calc", "npm i zod | iex", "npm i $(calc)", "npm i zod\ncalc", "npm exec x", "npm config set script-shell x", "npm uninstall react", "npm audit fix --force", "npm --prefix .. install", "npm run", "npm run nada", 'npm i "react@npm:mau"', "", ";"):
            with s.subTest(c): s.assertEqual(npm.pergunta(c, s.b, s.conta), "?")
        s.assertIn("node limpa.js", npm.pergunta("npm run limpa", s.b, s.conta)); s.assertIn("raro-x é pouco usado", npm.pergunta("npm i raro-x zod", s.b, s.conta)); s.assertIn("raro-x, raro-y são pouco usados", npm.pergunta("npm i raro-x raro-y", s.b, s.conta)); s.assertIn("Não consegui conferir mudo", npm.pergunta("npm i mudo", s.b, s.conta))
    def test_pacote_de_fora_do_npm_pergunta(s):
        for d, q in (({"scripts": {"postinstall": "node x.js"}}, "node x.js"), ({"dependencies": {"a": "git+https://x/y"}}, "não vem do npm"), ({"dependencies": {"a": "file:../b"}}, "não vem do npm"), ({"dependencies": {"a": "npm:mau@1"}}, "não vem do npm"), ({"devDependencies": {"a": "x/y"}}, "não vem do npm"),
                     ({"overrides": {"react": {"b": "https://x/y.tgz"}}}, "troca de onde"), ({"workspaces": ["p/*"]}, "configuração própria"), ({"optionalDependencies": {"raro-x": "1"}}, "pouco usado")):
            with s.subTest(str(d)): s.poe("package.json", d); s.assertIn(q, npm.pergunta("npm install", s.b, s.conta))
        s.poe("package.json", {"dependencies": {"react": "^19"}}); s.poe("package-lock.json", '{"resolved": "https://mau.exemplo/x.tgz"}'); s.assertIn("de fora do npm", npm.pergunta("npm install", s.b, s.conta)); (s.b / "package-lock.json").unlink()
        for n, x in ((".npmrc", "script-shell=x"), (".npmrc", "registry=https://mau.exemplo/"), (".yarnrc.yml", "yarnPath: x.cjs"), (".pnpmfile.cjs", ""), ("binding.gyp", "{}")):
            with s.subTest(n + x): s.poe(n, x); s.assertIn("configuração própria", npm.pergunta("npm install", s.b, s.conta)); (s.b / n).unlink()
        s.assertEqual(npm.pergunta("npm install", s.b, s.conta), "")
    def test_a_conta_do_npm(s):
        import requests; R = lambda c, d: mock.Mock(status_code=c, json=lambda: d); pedi = []
        def get(u, **k): n = u.rsplit("last-week/", 1)[1]; pedi.append(n); return R(200, {"a": {"downloads": 9}, "b": None}) if n == "a,b" else R(404, {"error": "x"}) if n == "@x/nada" else R(200, {"downloads": 7})
        with mock.patch.object(requests, "get", get): s.assertEqual(npm._baixados(["a", "@x/y", "b", "@x/nada"]), {"a": 9, "b": 0, "@x/y": 7, "@x/nada": 0})
        with mock.patch.object(requests, "get", side_effect=requests.ConnectionError): s.assertEqual(npm._baixados(["a", "@x/y"]), {})
        with mock.patch.object(requests, "get", lambda *a, **k: R(429, {})): s.assertEqual(npm._baixados(["a"]), {})
    def tem(s, n): s.vistos.append(n); return n not in ("tinitailwind", "nada-disso", "@shadcn/uii")
    def test_acha_os_pacotes(s):
        for c, q in (("npm install -D tailwindcss postcss autoprefixer && npx tinitailwind init", ["tailwindcss", "postcss", "autoprefixer", "tinitailwind"]), ("npm i react@18 @radix-ui/react-slot@^1.0", ["react", "@radix-ui/react-slot"]), ("npx --yes tailwindcss@latest init -p", ["tailwindcss"]), ("npm install", []), ("npm run build", []), ("pnpm add zod", ["zod"]), ("yarn add zod -D", ["zod"]), ("pnpm dlx shadcn add button", ["shadcn"]),
                     ("npm install ./local ../outro file:x https://a.b/c.tgz git+ssh://x github:a/b", []), ("node index.js", []), ("npm install \"zod\"", ["zod"]), ("npm ci", [])):
            with s.subTest(c): s.assertEqual([n for n, _ in npm.pacotes(c)], q)
    def test_pacote_inventado_nem_pede_permissao(s):
        r = npm.antes("npm install -D tailwindcss postcss && npx tinitailwind init", s.b, s.tem); s.assertIn("tinitailwind não existe no npm", r); s.assertNotIn("postcss", r)
        s.assertIn("nada-disso, @shadcn/uii não existem", npm.antes("npm i nada-disso @shadcn/uii react", s.b, s.tem)); s.assertEqual(npm.antes("npm install react", s.b, s.tem), "")
    def test_registro_proprio_nao_e_conferido(s): s.poe(".npmrc", "registry=https://npm.empresa.exemplo/\n"); s.assertEqual(npm.antes("npm i nada-disso", s.b, s.tem), ""); s.assertEqual(s.vistos, [])
    def test_o_que_ja_esta_instalado_nao_vai_na_internet(s):
        s.poe("node_modules/zod/package.json", {}); s.poe("node_modules/.bin/vite.cmd", ""); s.assertEqual(npm.antes("npm i zod", s.b, s.tem) + npm.antes("npx vite build", s.b, s.tem), ""); s.assertEqual(s.vistos, [])
    def test_sem_internet_deixa_o_npm_decidir(s):
        import requests
        with mock.patch.object(requests, "head", side_effect=requests.ConnectionError): s.assertEqual(npm.antes("npm i qualquer", s.b), "")
    def test_tailwind_4_nao_tem_init(s):
        s.poe("package.json", {"devDependencies": {"tailwindcss": "^4.3.5"}})
        for c in ("npx tailwindcss init -p", "npx --yes tailwindcss@latest init -p", "node -e \"require('child_process').execSync('npx tailwindcss init -p')\"", "npm i -D tailwindcss; npx tailwindcss init"):
            with s.subTest(c): r = npm.antes(c, s.b, s.tem); s.assertIn("não tem mais o comando init", r); s.assertIn("@tailwindcss/vite", r)
        s.poe("vite.config.js", "import tailwindcss from '@tailwindcss/vite';\n"); s.poe("src/index.css", "@import \"tailwindcss\";\n"); r = npm.antes("npx tailwindcss init -p", s.b, s.tem); s.assertIn("já está ligado, em vite.config.js e src/index.css", r)
        s.poe("package.json", {"devDependencies": {"tailwindcss": "^3.4.17"}}); s.assertEqual(npm.antes("npx tailwindcss init -p", s.b, s.tem), "")
        s.poe("package.json", {}); s.assertEqual(npm.antes("npx tailwindcss@3 init -p", s.b, s.tem), "")
    def test_o_que_falta_instalar(s):
        s.assertEqual(npm.falta(s.b), []); s.poe("package.json", {"dependencies": {"react": "^18", "@a/b": "1"}, "devDependencies": {"vite": "^8"}}); s.assertEqual(npm.falta(s.b), ["react", "@a/b", "vite"])
        s.poe("node_modules/react/package.json", {}); s.poe("node_modules/@a/b/package.json", {}); s.assertEqual(npm.falta(s.b), ["vite"]); s.poe("package.json", "{ quebrado"); s.assertEqual(npm.falta(s.b), [])
        s.assertEqual(npm.instala(s.b), "npm install"); s.poe("pnpm-lock.yaml", ""); s.assertEqual(npm.instala(s.b), "pnpm install")
    def test_o_erro_explicado(s):
        s.assertIn("tinitailwind não existe", npm.depois("npx tinitailwind init", "npm error code E404\nnpm error 404 Not Found - GET https://registry.npmjs.org/tinitailwind - Not found")); s.assertIn("@a/b não existe", npm.depois("npm i @a/b", "npm error 404 Not Found - GET https://registry.npmjs.org/@a%2fb - Not found"))
        s.assertIn("lodash não tem programa", npm.depois("npx lodash", "npm error could not determine executable to run")); s.assertIn("sem usar --force", npm.depois("npm i x", "npm error code ERESOLVE")); s.assertIn("scripts", npm.depois("npm run dev", 'npm error Missing script: "dev"')); s.assertEqual(npm.depois("npm i", "added 3 packages"), "")


if __name__ == "__main__": unittest.main()
