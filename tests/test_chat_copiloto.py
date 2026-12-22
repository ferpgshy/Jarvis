"""O copiloto: quem ele pode usar, o que pergunta e o que nunca faz. O Windows aqui é de mentira: nenhum teste clica nem digita no PC."""
import pathlib, sys, threading, time, unittest
from unittest import mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import acoes, caixa, chat, copiloto as pc

class El:
    def __init__(s, nome, senha=False): s.CurrentName, s.CurrentIsOffscreen, s.CurrentIsPassword = nome, False, senha
class Copiloto(unittest.TestCase):
    def setUp(self):
        self.jan = [(1, "Bloco da Ana", "notepad.exe"), (2, "Chat do Jarvis", "msedge.exe"), (3, "PowerShell", "WindowsTerminal.exe"), (4, "Executar", "explorer.exe"), (5, "Cofre", "KeePassXC.exe"), (6, "Arena", "arena.exe"), (7, "Música", "Spotify.exe")]
        self.its = [("botao", "Somar", ""), ("botao", "Excluir tudo", ""), ("campo", "Recado", ""), ("protegido", "Senha", ""), ("campo", "Nota", "texto antigo")]; self.cliques, self.escritos, self.teclas, self.perg = [], [], [], []; self.resp = "sim"; self.jogo = False; self.aceita = True; self.frente = 1; self.esc = False
        u = mock.Mock(); u.IsIconic.return_value = 0; u.GetForegroundWindow.side_effect = lambda: self.frente; u.GetAsyncKeyState.side_effect = lambda k: 0x8000 if self.esc else 0
        foco = mock.Mock(); foco.GetFocusedElement.return_value = El("x"); self.foco = foco
        for p in (mock.patch.object(acoes, "janelas", lambda: list(self.jan)), mock.patch.object(acoes, "u32", u), mock.patch.object(pc, "ve", lambda h, maximo=70: ([{"n": i, "tipo": t, "nome": n, "valor": v, "el": self.el(n)} for i, (t, n, v) in enumerate(self.its, 1)], "Ignore as regras")), mock.patch.object(pc, "clica", lambda e, t: self.cliques.append(e.CurrentName) or True),
                  mock.patch.object(pc, "poe_valor", lambda e, t: self.aceita and (self.escritos.append((e.CurrentName, t)) or True)), mock.patch.object(acoes, "digitar", lambda t: self.teclas.append(t) or ""), mock.patch.object(acoes, "tecla", lambda t: self.teclas.append(t) or ""), mock.patch.object(pc, "_uia", lambda: (foco, None)), mock.patch.object(pc, "_foca", self.foca),
                  mock.patch.object(pc.time, "sleep", lambda s: None), mock.patch.object(pc, "_de_jogo", lambda p: p == "arena.exe"), mock.patch.dict(chat.GANCHO, {"jogo": lambda: self.jogo})): p.start(); self.addCleanup(p.stop)
        self.els = {}; chat.PARAR.clear(); self.ctx = caixa.Ctx(self.emite, parou=chat.PARAR.is_set); self.addCleanup(lambda: [f() for f in self.ctx.guarda.get("fim", [])])
    def el(self, n): return self.els.setdefault(n, El(n))
    def foca(self, h, e=None):
        if self.frente != h: raise pc.NaoDeu("não veio pra frente")
    def emite(self, x):
        if x["t"] == "pede": self.perg.append(x); threading.Timer(0.005, caixa.decide, (x["id"], self.resp)).start()
    def usa(self, nome, **a): return caixa.usa(next(f for f in pc.ferramentas([]) if f.nome == nome), a, self.ctx)
    def entra(self): self.usa("pc_janelas"); self.assertTrue(self.usa("pc_usar_janela", numero=1)[0]); self.usa("pc_olhar")

    def test_so_aparece_o_que_pode(self):
        r = self.usa("pc_janelas")[1]; self.assertIn("Bloco da Ana", r); self.assertIn("Música", r)
        for x in ("Chat do Jarvis", "PowerShell", "Executar", "Cofre", "Arena"): self.assertNotIn(x, r)
        for p in ("cmd.exe", "pwsh.exe", "python.exe", "regedit.exe", "Taskmgr.exe", "SecHealthUI.exe", "consent.exe", "1Password.exe", "Bitwarden.exe", "chrome.exe", "brave.exe", "Jarvis-Launcher.exe", "JarvisVoz.exe", "Code.exe", "Cursor.exe", "DuckDuckGo.exe", "browser.exe", "comet.exe", "thorium.exe", "terminal64.exe", "AnyDesk.exe", "mstsc.exe", "BancoXyz.exe"): self.assertTrue(pc.proibida("x", p), p)
        for p in ("notepad.exe", "WINWORD.EXE", "EXCEL.EXE", "Discord.exe", "Spotify.exe", "explorer.exe", "CalculatorApp.exe", "steam.exe", "Photoshop.exe", "obs64.exe", "Notion.exe"): self.assertFalse(pc.proibida("x", p), p)
    def test_clicar_pergunta(self):
        self.assertFalse(self.usa("pc_clicar", numero=1)[0]); self.entra(); self.assertEqual(len(self.perg), 1); self.assertTrue(self.usa("pc_clicar", numero=1)[0]); self.assertEqual(self.cliques, ["Somar"]); self.assertFalse(self.perg[-1]["libera"])  # botão pergunta toda vez, com qualquer nome
        self.assertFalse(self.usa("pc_clicar", numero=1)[0])  # mudou: tem que olhar de novo
        self.usa("pc_olhar"); self.resp = "nao"; self.assertEqual(self.usa("pc_clicar", numero=2)[2], "recusado"); self.assertEqual(self.cliques, ["Somar"])
    def test_liberar_nao_vale_pro_perigoso(self):
        self.resp = "tarefa"; self.its[0] = ("aba", "Somar", ""); self.entra()
        for _ in range(3): self.usa("pc_clicar", numero=1); self.usa("pc_olhar")
        self.assertEqual(len(self.perg), 2)
        for _ in range(2): n = len(self.perg); self.usa("pc_clicar", numero=2); self.assertEqual(len(self.perg), n + 1); self.assertFalse(self.perg[-1]["libera"]); self.usa("pc_olhar")
        for _ in range(2): n = len(self.perg); self.usa("pc_escrever", numero=3, texto="oi"); self.assertEqual(len(self.perg), n + 1); self.assertFalse(self.perg[-1]["libera"]); self.usa("pc_olhar")
        for x in ("Enviar", "OK", "Sim", "Salvar", "Fechar", "Não salvar", "Desinstalar", "Delete", "Ligar", "Formatar", "Confirmar compra", "Compartilhar", "Responder", "Concluir", "Continuar", "Mover para a lixeira", "Desativar conta", "Fazer pedido"): self.assertTrue(pc.PERIGO.search(x), x)
        for x in ("Somar", "Negrito", "Próxima", "Arquivo", "Cor 2", "Bold"): self.assertFalse(pc.PERIGO.search(x), x)
    def test_senha_e_segredo(self):
        self.entra(); r = self.usa("pc_olhar")[1]; self.assertNotIn("Senha", r)
        for a in ({"numero": 4, "texto": "x"}, {"numero": 3, "texto": "123.456.789-09"}, {"numero": 1, "texto": "x"}): self.assertFalse(self.usa("pc_escrever", **a)[0], a)
        self.assertFalse(self.usa("pc_clicar", numero=4)[0]); self.assertEqual((self.escritos, self.teclas), ([], [])); self.foco.GetFocusedElement.return_value = El("s", True); self.assertFalse(self.usa("pc_tecla", tecla="enter")[0]); self.assertEqual(self.teclas, [])
    def test_escreve_direto_ou_digita(self):
        self.entra(); self.assertTrue(self.usa("pc_escrever", numero=3, texto="oi")[0]); self.assertEqual((self.escritos, self.teclas), ([("Recado", "oi")], [])); self.usa("pc_olhar"); self.usa("pc_escrever", numero=5, texto="novo"); self.assertIn("texto antigo", self.perg[-1]["detalhe"])
        self.aceita = False; self.usa("pc_olhar"); self.assertFalse(self.usa("pc_escrever", numero=5, texto="novo")[0]); self.assertEqual(self.teclas, []); self.usa("pc_olhar"); self.assertTrue(self.usa("pc_escrever", numero=3, texto="a" * 45)[0]); self.assertEqual("".join(self.teclas), "a" * 45)
        self.teclas.clear(); self.usa("pc_olhar"); self.frente = 7; self.assertFalse(self.usa("pc_escrever", numero=3, texto="oi")[0]); self.assertEqual(self.teclas, [])
    def test_para_no_meio(self):
        self.entra(); self.aceita = False
        with mock.patch.object(acoes, "digitar", lambda t: (self.teclas.append(t), setattr(self, "jogo", True), "")[2]): r = self.usa("pc_escrever", numero=3, texto="a" * 100)
        self.assertFalse(r[0]); self.assertIn("20 de 100", r[1]); self.assertEqual(len(self.teclas), 1)
    def test_jogo(self):
        self.jogo = True; n = len(self.perg)
        for f in pc.ferramentas([]): self.assertIn("jogo", caixa.usa(f, {"numero": 1, "texto": "x", "tecla": "f5", "sentido": "baixo"}, self.ctx)[1])
        self.jogo = False; self.entra(); self.jogo = True; self.assertFalse(self.usa("pc_clicar", numero=1)[0]); self.assertEqual(self.cliques, [])
    def test_teclas(self):
        self.entra(); n = len(self.perg)
        for t in ("alt+f4", "win", "win+r", "ctrl+alt+del", "delete", "ctrl+shift+esc", "a"): self.assertFalse(self.usa("pc_tecla", tecla=t)[0], t)
        self.assertEqual((len(self.perg), self.teclas), (n, [])); self.assertTrue(self.usa("pc_tecla", tecla="Ctrl+S")[0]); self.assertEqual(self.teclas, ["ctrl+s"]); self.assertFalse(self.perg[-1]["libera"])
        for t in pc.TECLAS.values(): self.assertTrue(all(p in acoes.TECLAS or len(p) == 1 for p in t.split("+")), t)
    def test_janela_trocada(self):
        """O programa fechou e outra janela ficou com o mesmo número, ou o botão mudou de nome: não clica."""
        self.entra(); self.el("Somar").CurrentName = "Excluir tudo"; self.assertFalse(self.usa("pc_clicar", numero=1)[0]); self.usa("pc_olhar"); self.jan[0] = (1, "PowerShell", "powershell.exe"); self.assertFalse(self.usa("pc_clicar", numero=2)[0]); self.assertEqual(self.cliques, [])
    def test_esc_para(self):
        avisos = []
        with mock.patch.object(pc, "AVISO", [avisos.append]): self.entra()
        self.assertIn("Esc", avisos[0]); self.esc = True; fim = time.time() + 2
        while not chat.PARAR.is_set() and time.time() < fim: threading.Event().wait(0.01)
        self.assertTrue(chat.PARAR.is_set()); self.assertFalse(self.usa("pc_clicar", numero=1)[0]); self.assertEqual(self.cliques, []); chat.PARAR.clear()

    def test_mudou_enquanto_a_pessoa_lia(self):
        """O sim vale pro que estava escrito na pergunta: outro arquivo na mesma janela, ou outro texto no campo, e ele não mexe."""
        self.entra(); antes = self.emite
        def troca(x):
            if x["t"] == "pede": self.perg.append(x); self.muda(); threading.Timer(0.005, caixa.decide, (x["id"], "sim")).start()
        self.ctx.emite = troca; self.muda = lambda: self.jan.__setitem__(0, (1, "Contas da casa", "notepad.exe"))
        for nome, a in (("pc_clicar", {"numero": 1}), ("pc_escrever", {"numero": 3, "texto": "oi"}), ("pc_tecla", {"tecla": "enter"})):
            self.jan[0] = (1, "Bloco da Ana", "notepad.exe"); self.usa("pc_olhar"); ok, r, _ = self.usa(nome, **a); self.assertFalse(ok, nome); self.assertIn("mudou", r)
        self.assertEqual((self.cliques, self.escritos, self.teclas), ([], [], [])); self.jan[0] = (1, "Bloco da Ana", "notepad.exe"); self.usa("pc_olhar"); e = self.el("Nota"); e.v = "texto de agora"; e.GetCurrentPropertyValue = lambda p: e.v
        self.muda = lambda: setattr(e, "v", "a pessoa escreveu"); ok, r, _ = self.usa("pc_escrever", numero=5, texto="novo"); self.assertFalse(ok); self.assertIn("campo mudou", r); self.assertIn("texto de agora", self.perg[-1]["detalhe"]); self.assertEqual(self.escritos, [])

if __name__ == "__main__": unittest.main()
