"""Opção da placa de vídeo: desligada = zero VRAM (num_gpu 0); ligada = IA na placa com o modelo maior, menos durante jogo."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cerebro, caminhos, acoes

class Placa(unittest.TestCase):
    def setUp(self): self.velhos = (cerebro._SRV_GPU[0], acoes.em_jogo, caminhos.ia_local_instalada); caminhos.ia_local_instalada = lambda m: True
    def tearDown(self): cerebro._SRV_GPU[0], acoes.em_jogo, caminhos.ia_local_instalada = self.velhos
    def cfg(self, gpu): return {"placa_de_video": gpu, "modelo_local": "qwen3.5:4b", "modelo_local_gpu": "qwen3.5:9b"}
    def test_desligada_zero_vram(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: False
        self.assertEqual(cerebro.opcoes(self.cfg(False), temperature=0)["num_gpu"], 0); self.assertEqual(cerebro.modelo(self.cfg(False)), "qwen3.5:4b")
    def test_ligada_vai_pra_placa(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: False
        o = cerebro.opcoes(self.cfg(True), temperature=0); self.assertNotIn("num_gpu", o); self.assertEqual(o["temperature"], 0)
        self.assertEqual(cerebro.modelo(self.cfg(True)), "qwen3.5:9b")
    def test_em_jogo_volta_pra_cpu(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: True
        self.assertEqual(cerebro.opcoes(self.cfg(True))["num_gpu"], 0); self.assertEqual(cerebro.modelo(self.cfg(True)), "qwen3.5:4b")
    def test_servidor_sem_placa(self):
        cerebro._SRV_GPU[0] = None; acoes.em_jogo = lambda: False
        self.assertEqual(cerebro.opcoes(self.cfg(True))["num_gpu"], 0)
    def test_modelo_grande_ainda_baixando(self):
        cerebro._SRV_GPU[0] = True; acoes.em_jogo = lambda: False; caminhos.ia_local_instalada = lambda m: m != "qwen3.5:9b"
        self.assertEqual(cerebro.modelo(self.cfg(True)), "qwen3.5:4b")
    def test_padrao_desligada(self):
        import json, pathlib
        c = json.loads((pathlib.Path(cerebro.__file__).parent / "config.padrao.json").read_text("utf-8")); self.assertIs(c["placa_de_video"], False)

if __name__ == "__main__": unittest.main()
