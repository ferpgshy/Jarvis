"""Pasta do Code é projeto: um por pasta, com instruções, agentes e skills que chegam na IA, e sem misturar com os projetos do chat."""
import json, os, pathlib, sqlite3, tempfile, unittest
from unittest import mock
import chat, conversas, skills
from test_codigo import Tela as _Tela, fala


class Banco(unittest.TestCase):
    def setUp(s): s.b = conversas.Banco(":memory:")
    def test_uma_pasta_um_projeto(s):
        a = s.b.projeto_da_pasta(r"C:\X\Loja"); s.assertEqual({a}, {s.b.projeto_da_pasta(p) for p in (r"c:\x\loja", "C:/X/Loja/", r"C:\X\.\Loja")}); s.assertNotEqual(a, s.b.projeto_da_pasta(r"C:\X\Loja2")); s.assertEqual(s.b.projeto(a)["nome"], "Loja")
    def test_sessao_antiga_ganha_projeto(s):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "chat.db"; b = conversas.Banco(f); i = [b.nova_conversa("x", None, pasta=p) for p in (r"C:\A\um", r"c:\a\UM", r"C:\A\dois")]; solta = b.nova_conversa("papo", None); b.fecha()
            b = conversas.Banco(f); p = [b.conversa(k)["projeto"] for k in i]; s.assertTrue(p[0] and p[0] == p[1] != p[2]); s.assertIsNone(b.conversa(solta)["projeto"]); b.fecha()
            b = conversas.Banco(f); s.assertEqual(len(b.projetos()), 2); b.fecha()
    def test_agentes(s):
        a, c = [s.b.grava_agente(None, n, "x", "faz x") for n in ("Ana", "Bia")]
        p = s.b.novo_projeto("p"); s.b.muda_projeto(p, agentes=[a, c, a, 99999]); q = s.b.projeto(p); s.assertEqual((q["agentes"], q["agente"]), ([a, c], a))
        s.b.muda_projeto(p, agente=c); s.assertEqual(s.b.projeto(p)["agente"], c); s.b.apaga_agente(c); s.assertEqual((s.b.projeto(p)["agentes"], s.b.projeto(p)["agente"]), ([a], None)); c = s.b.grava_agente(None, "Cid", "x", "faz x"); s.b.muda_projeto(p, agentes=[a, c]); s.b.muda_projeto(p, agente=12345); s.assertIsNone(s.b.projeto(p)["agente"])
        s.b.muda_projeto(p, agente=a); s.b.muda_projeto(p, agentes=[c]); s.assertIsNone(s.b.projeto(p)["agente"])


class Tela(_Tela):
    """As rotas, pela porta da frente. Herda a montagem, não os testes."""
    def nova(s, d): return next(x["id"] for x in map(json.loads, d.splitlines()) if x["t"] == "conversa")
    def pasta(s, nome): d = s.p / nome; d.mkdir(exist_ok=True); return d
    def test_escolher_a_pasta_cria_ou_abre(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; s.assertEqual(s.api("code/projeto", {"pasta": str(s.b).upper()})["id"], i); p = s.api(f"projeto?id={i}")
        s.assertEqual((p["nome"], p["code"]["existe"], p["code"]["vazia"], p["conversas"]), ("loja", True, False, [])); s.assertEqual([x["id"] for x in s.api("code/tudo")["projetos"]], [i]); s.nega("code/projeto", {"pasta": "C:\\Windows"}); s.nega("code/projeto", {"pasta": "C:\\"})
    def test_instrucao_agente_e_skill_chegam_na_ia(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; ag = s.api("tudo")["agentes"][0]; s.api("projeto/muda", {"id": i, "regra": "Preço sempre em real, REGRA-42.", "agentes": [ag["id"]]}); s.api("skill/vincula", {"projeto": i, "id": "revisor-de-codigo"})
        vi, de = [], chat.ia
        def ia(corpo, espera): vi.append(json.dumps(corpo["messages"], ensure_ascii=False)); yield from de(corpo, espera)
        with mock.patch.object(chat, "ia", ia): c, m = s.manda("revisa o código da soma", [fala("Revisei.")], None)
        s.assertIn("REGRA-42", vi[0]); s.assertIn(skills.acha("revisor-de-codigo")["instrucoes"][:60] if "instrucoes" in skills.acha("revisor-de-codigo") else "evis", vi[0]); s.assertEqual(s.api(f"conversa?id={c}")["projeto"], i); s.assertIn("Revisor", (m["extra"].get("skill") or {}).get("nome", ""))
    def test_nao_mistura_com_o_chat(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; c, _ = s.manda("oi", [fala("Oi.")]); r = s.api("projeto/novo", {"nome": "Redes"}); r = r["id"]; solta = s.nova(s.pede("POST", "/api/manda", {"texto": "oi", "modo": "rapido", "janela": False})[1])
        s.nega("conversa/muda", {"id": c, "projeto": r}); s.nega("conversa/muda", {"id": c, "projeto": None}); s.nega("conversa/muda", {"id": solta, "projeto": i}); s.api("conversa/muda", {"id": solta, "projeto": r}); s.api("conversa/muda", {"id": c, "nome": "Soma", "projeto": i}); s.assertEqual(s.api(f"conversa?id={c}")["nome"], "Soma")
    def test_mandar_no_projeto_usa_a_pasta_dele(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; s.fila[:] = [fala("Oi.")]; r, d = s.pede("POST", "/api/manda", {"projeto": i, "texto": "oi", "modo": "rapido", "janela": False, "code": {}}); c = s.nova(d); x = s.api(f"conversa?id={c}"); s.assertEqual((x["pasta"], x["projeto"]), (str(s.b), i))
    def test_pasta_mudou_de_lugar(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; c, _ = s.manda("oi", [fala("Oi.")]); outra = s.pasta("loja-nova"); de_outro = s.pasta("blog"); s.api("code/projeto", {"pasta": str(de_outro)})
        s.nega("code/projeto/pasta", {"id": i, "pasta": str(de_outro)}); s.nega("code/projeto/pasta", {"id": i, "pasta": "C:\\Windows"}); s.api("code/projeto/pasta", {"id": i, "pasta": str(outra)}); s.assertEqual(s.api(f"conversa?id={c}")["pasta"], str(outra)); s.assertEqual(s.api(f"projeto?id={i}")["pasta"], str(outra))
    def test_apagar_leva_as_sessoes_e_deixa_os_arquivos(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; c, _ = s.manda("oi", [fala("Oi.")]); s.api("projeto/apaga", {"id": i}); s.nega(f"conversa?id={c}", codigo=404); s.assertTrue((s.b / "app.py").exists()); s.assertEqual(s.api("code/tudo")["projetos"], []); s.assertEqual([x["nome"] for x in s.api("code/tudo")["recentes"]], ["loja"])
    def test_recomenda(s):
        i = s.api("code/projeto", {"pasta": str(s.b)})["id"]; r = s.api("recomenda", {"texto": "conserta esse erro", "projeto": i}); s.assertEqual((r["onde"], r["r"]["atividade"]), ("projeto", "erro")); r = s.api("recomenda", {"texto": "me ajuda com meu currículo"}); s.assertEqual((r["onde"], r["r"]["atividade"]), ("conversa", "curriculo"))
        s.assertIsNone(s.api("recomenda", {"texto": "/revisor-de-codigo conserta esse erro", "projeto": i})["r"]); s.assertIsNone(s.api("recomenda", {"texto": "que horas são"})["r"]); s.api("recomenda/nao", {"id": r["r"]["id"]}); s.assertIsNone(s.api("recomenda", {"texto": "me ajuda com meu currículo"})["r"])
        s.api("ajuste", {"chave": "chat_recomenda_skill", "valor": False}); s.assertIsNone(s.api("recomenda", {"texto": "conserta esse erro", "projeto": i})["r"]); chat.CFG["chat_recomenda_skill"] = True
    def test_skill_na_conversa(s):
        s.api("skill/usa", {"id": "revisor-de-codigo"}); r, d = s.pede("POST", "/api/manda", {"texto": "oi", "modo": "rapido", "janela": False, "skill": "revisor-de-codigo"}); c = s.nova(d); s.assertEqual(s.api(f"conversa?id={c}")["skill"], "revisor-de-codigo"); s.api("conversa/muda", {"id": c, "skill": ""}); s.assertEqual(s.api(f"conversa?id={c}")["skill"], ""); s.nega("skill/usa", {"id": "nao-tem"}, 404); s.nega("skill/vincula", {"projeto": 999, "id": "revisor-de-codigo"}, 404)


for _n in [n for n in dir(_Tela) if n.startswith("test_") and n not in Tela.__dict__]: setattr(Tela, _n, None)  # os de test_codigo já rodam lá
del _Tela
if __name__ == "__main__": unittest.main()
