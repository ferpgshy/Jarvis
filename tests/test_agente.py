"""Frases que mandam a IA executar algo, e frases parecidas que NÃO podem virar tarefa de IA."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agente, comandos

class Frases(unittest.TestCase):
    def test_vira_tarefa(self):
        for frase, ia, comeco in [("pede pro Claude criar uma pasta chamada Projetos", "claude", "criar uma pasta"),
                                  ("Ei Jarvis, manda o Codex organizar os Downloads por tipo", "codex", "organizar"),
                                  ("IA, faz um resumo dos arquivos de hoje", "", "faz um resumo"),
                                  ("pede pra IA ver por que meu PC tá lento", "", "ver por que"),
                                  ("faz com o Gemini uma lista das maiores pastas", "gemini", "faz uma lista"),
                                  ("Claude, cria um script que renomeia as fotos", "claude", "cria um script"),
                                  ("peça ao copilot limpar os temporários", "copilot", "limpar"),
                                  ("manda a inteligência artificial descobrir o IP do PC", "", "descobrir")]:
            r = comandos.interpretar(frase)
            self.assertEqual(r[0][0], "agente", frase); self.assertEqual(r[0][1]["ia"], ia, frase); self.assertTrue(r[0][1]["tarefa"].startswith(comeco), (frase, r))

    def test_nao_vira_tarefa(self):
        for frase in ["abre o claude", "toca claudio sinatra", "abre o site da ia", "pede uma pizza", "fecha o codex"]:
            r = comandos.interpretar(frase) or []
            self.assertFalse(r and r[0][0] == "agente", (frase, r))

    def test_resposta_json(self):
        self.assertEqual(agente._json('texto antes {"altera": false, "resposta": "ok"} depois')["resposta"], "ok")
        self.assertIsNone(agente._json("sem json nenhum"))

    def test_sem_chave_paga(self):
        for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "CODEX_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"): self.assertIn(k, agente.CHAVES_PAGAS)

    def test_plano_nao_altera(self):
        for ia in agente.NOMES:
            cmd, _ = agente._cmd(ia, "x" if ia != "gemini" else "agy.exe", "plano", "p", {}, "s")
            texto = " ".join(cmd)
            self.assertNotIn("dangerously", texto, ia); self.assertNotIn("--allow-all", texto, ia); self.assertNotIn("danger-full-access", texto, ia)

if __name__ == "__main__": unittest.main()
