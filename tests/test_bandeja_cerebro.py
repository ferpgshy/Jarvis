"""Ícone da bandeja (texto ao passar o mouse) e o cérebro em "auto" (liga sozinho com a IA local instalada)."""
import json, pathlib, sys, tempfile, unittest
from unittest import mock
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
import bandeja, caminhos

class Bandeja(unittest.TestCase):
    def test_dica(s):
        s.assertEqual(bandeja.texto_dica("Jarvis 1.0.80", "ouvindo"), "Jarvis 1.0.80 · ouvindo")
        s.assertEqual(bandeja.texto_dica("Jarvis 1.0.80", ""), "Jarvis 1.0.80")
        s.assertLessEqual(len(bandeja.texto_dica("x" * 300, "y")), 127)  # o Windows corta em 127

    def menu(s, cfg=None, jogo=False):
        import jarvis
        with mock.patch.dict(jarvis.CFG, {"cerebro": "local", "modelo_local": "qwen3.5:9b", "chat_atalho": "ctrl+alt+j", **(cfg or {})}), mock.patch.object(jarvis.acoes, "em_jogo", lambda: jogo), mock.patch.object(jarvis.cerebro, "usa_gpu", lambda c: not jogo): return jarvis.itens_do_icone()
    def test_menu_do_icone(s):
        m = s.menu(); nomes = [x and x[0] for x in m]
        for n in ("Abrir o Jarvis", "Abrir o chat", "Acesso remoto (celular)", "Pergunta rápida\tCtrl+Alt+J", "Parar de ouvir", "Configurações", "Contar um problema", "Reiniciar o Jarvis", "Fechar o Jarvis"): s.assertTrue(callable(dict(x for x in m if x)[n]), n)
        s.assertIn("IA: Qwen 3.5 de 9B, na placa de vídeo", nomes); s.assertFalse([n for n in nomes if n and __import__("re").search(r"\d+\.\d+\.\d+", n)], "a versão não aparece no menu")
        for jogo in (False, True): m = s.menu(jogo=jogo); s.assertFalse(any(a is None and b is None for a, b in zip(m, m[1:])), "duas linhas de separar juntas"); s.assertEqual(any(x and "Jogo aberto" in x[0] for x in m), jogo)
        s.assertIn("IA desligada", [x and x[0] for x in s.menu({"cerebro": "nenhum"})])
    def test_parar_de_ouvir_vai_e_volta(s):
        import jarvis
        with mock.patch.object(bandeja, "estado") as e:
            jarvis._surdo(True); s.assertTrue(jarvis.SURDO.is_set()); n = [x and x[0] for x in s.menu()]; s.assertIn("Voltar a ouvir", n); s.assertIn("Não estou ouvindo", n); s.assertNotIn("Parar de ouvir", n)
            jarvis._surdo(False); s.assertFalse(jarvis.SURDO.is_set()); s.assertIn("Parar de ouvir", [x and x[0] for x in s.menu()]); s.assertEqual([c.args[0] for c in e.call_args_list], ["parado de ouvir", "ouvindo"])

class CerebroAuto(unittest.TestCase):
    def roda(s, instalada, meu=None):
        velho_ia, velho_arq = caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO
        with tempfile.TemporaryDirectory() as d:
            arq = pathlib.Path(d) / "config.json"
            if meu is not None: arq.write_text(json.dumps(meu), "utf-8")
            caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO = (lambda m: instalada), arq
            try: return caminhos.config()["cerebro"]
            finally: caminhos.ia_local_instalada, caminhos.CONFIG_USUARIO = velho_ia, velho_arq
    def test_padrao_liga_se_instalada(s):
        s.assertEqual(s.roda(True), "local"); s.assertEqual(s.roda(False), "nenhum")
    def test_quem_desligou_continua_desligado(s):
        s.assertEqual(s.roda(True, {"cerebro": "nenhum"}), "nenhum"); s.assertEqual(s.roda(True, {"cerebro": "claude"}), "claude")

class AbreOJarvis(unittest.TestCase):
    def test_vai_pro_launcher(s):
        import acoes
        for n in ("jarvis", "app jarvis", "app do jarvis", "launcher do jarvis", "jarvis launcher", "configuracoes do jarvis", "suas configuracoes", "usas configuracoes", "seus ajustes", "sua config"):
            s.assertTrue(acoes.JARVIS_APP.fullmatch(n), n)
        for n in ("launcher", "configuracoes", "jarvis rpg", "minhas configuracoes"): s.assertFalse(acoes.JARVIS_APP.fullmatch(n), n)  # Minecraft Launcher, configurações do Windows
    def test_nome_da_fonte(s):
        import acoes
        s.assertEqual([acoes.nome_da_fonte(a) for a in ("Brave", "brave.exe", "MSEdge", "Chrome", "")], ["Brave", "Brave", "Edge", "Chrome", "navegador"])

if __name__ == "__main__": unittest.main()


class JogosDaLoja(unittest.TestCase):
    """Jogos da Epic/Steam (que não ficam no Menu Iniciar) abrem pela própria loja: "abre o rocket league"."""
    def test_rocket_pela_epic(self):
        import acoes
        velho = dict(acoes.APPS)
        try:
            acoes.APPS.clear(); acoes.APPS[acoes.norm("Rocket League")] = ("Rocket League", "com.epicgames.launcher://apps/x:y:Sugar?action=launch&silent=true")
            app = acoes.acha_app(acoes.norm("rocket league"))
            self.assertTrue(app and app[1].startswith("com.epicgames.launcher://") and "action=launch" in app[1])
        finally: acoes.APPS.clear(); acoes.APPS.update(velho)
