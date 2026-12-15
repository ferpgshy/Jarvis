"""O "abrir X" não pode casar com o programa errado (ex.: "banco do brasil" abrindo Configuração do Sistema)."""
import os, sys, unittest, webbrowser, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acoes, caminhos
from comandos import norm

NOMES = ["Configuração do Sistema", "Paint", "NVIDIA App", "EMEET STUDIO na Web", "ASUS DriverHub", "Mapa de Caracteres", "Monitor de Recursos",
         "Windows PowerShell", "Windows PowerShell ISE", "Cliente Riot", "Epic Games Launcher", "Battle.net", "Outlook (classic)", "Microsoft Edge",
         "Gerenciador de Tarefas", "MSI Afterburner", "7-Zip File Manager", "WhatsApp", "Steam", "Minecraft Launcher"]

class Abrir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        acoes.CFG = caminhos.config(); acoes.APPS.clear()
        for n in NOMES: acoes.APPS[norm(n)] = (n, "id:" + n)
        cls.aberto = []
        webbrowser.open = lambda u, *a, **k: cls.aberto.append(u)
        subprocess.Popen = lambda c, *a, **k: cls.aberto.append(c[1])
        os.startfile = lambda p, *a: cls.aberto.append(p)

    def abre(self, nome):
        self.aberto.clear(); acoes.abrir(nome); return self.aberto[0] if self.aberto else None

    def test_programa_certo(self):
        for pedido, app in [("riot client", "Cliente Riot"), ("epic", "Epic Games Launcher"), ("battle net", "Battle.net"), ("powershell", "Windows PowerShell"),
                            ("power shell", "Windows PowerShell"), ("edge", "Microsoft Edge"), ("outlook", "Outlook (classic)"), ("gerenciador de tarefas", "Gerenciador de Tarefas"),
                            ("afterburner", "MSI Afterburner"), ("7zip", "7-Zip File Manager"), ("zap", "WhatsApp"), ("a steam", "Steam"), ("minecraft", "Minecraft Launcher")]:
            self.assertEqual(self.abre(pedido), "shell:AppsFolder\\id:" + app, pedido)

    def test_nao_casa_errado(self):
        for pedido in ["banco do brasil", "pinterest", "ea app", "obs studio", "drive", "mapa", "hwmonitor", "tiktok"]:
            r = self.abre(pedido); self.assertTrue(r and r.startswith("http"), f"{pedido} -> {r}")

    def test_telas_do_windows(self):
        for pedido, uri in [("bluetooth", "ms-settings:bluetooth"), ("configurações de som", "ms-settings:sound"), ("wifi", "ms-settings:network-wifi"),
                            ("lixeira", "shell:RecycleBinFolder"), ("meu computador", "shell:MyComputerFolder"), ("configurações", "ms-settings:"),
                            ("pasta de imagens", "shell:My Pictures"), ("meus documentos", "shell:Personal")]:
            self.assertEqual(self.abre(pedido), uri, pedido)

    def test_pede_o_nome(self):
        for pedido in ["programa", "site", "isso"]: self.assertIsNone(self.abre(pedido), pedido)

if __name__ == "__main__": unittest.main()
