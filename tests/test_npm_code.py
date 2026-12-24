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
          "não pode usar npm", "não é pra usar npm", "tudo sem npm, só html", "deixa sem npm", "não precisa usar npm", "nem npm nem yarn", "npm nem pensar", "não quero que instale bibliotecas")
NADA = ("deixa o site 100% no shadcn", "resolva", "https://www.npmjs.com/package/react", "precisa rodar npm install?", "tem que rodar npm install?", "o que é npm?", "por que não usou npm?", "pq vc nao usa npm", "o npm install deu erro", "npm install falhou", "arruma o erro do npm", "como instala o npm?", "posso usar npm?", "muda a cor do botão", "", "instala um menu no topo", "põe um botão de baixar", "não gostei, refaz", "da pra usar npm?", "o npm não funciona aqui")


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
