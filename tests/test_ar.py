"""Frases do ar-condicionado e o que vai pra API da LG (sem chamar a LG de verdade)."""
import os, sys, json, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comandos, lg

class Frases(unittest.TestCase):
    def test_frases(self):
        for f, esperado in [("liga o ar", {"cmd": "ligar"}), ("desliga o ar condicionado", {"cmd": "desligar"}), ("coloca o ar em 23 graus", {"cmd": "temp", "valor": 23}),
                            ("ar em vinte e dois", {"cmd": "temp", "valor": 22}), ("aumenta o ar", {"cmd": "mais"}), ("gela mais o ar", {"cmd": "menos"}),
                            ("coloca o ar no modo frio", {"cmd": "modo", "valor": "COOL"}), ("deixa o ar no seco", {"cmd": "modo", "valor": "AIR_DRY"}),
                            ("ventilação do ar no alto", {"cmd": "vento", "valor": "HIGH"}), ("como tá o ar", {"cmd": "status"})]:
            self.assertEqual(comandos.interpretar(f), [("ar", esperado)], f)
    def test_qualquer_verbo(self):  # "deixar a temperatura do ar-condicionado em 24 graus" ia pro clima
        for t, v in [("deixar a temperatura do ar-condicionado em 24 graus", 24), ("quero o ar condicionado a 23 graus", 23), ("colocar a temperatura do ar em 25", 25), ("ajustar o ar para 21", 21), ("Ei Jarvis, deixar o ar em 24 graus por favor", 24)]:
            self.assertEqual(comandos.interpretar(t), [("ar", {"cmd": "temp", "valor": v})], t)
        for t in ["qual a temperatura hoje", "temperatura em São Paulo", "quantos graus tá lá fora"]: self.assertEqual(comandos.interpretar(t)[0][0], "clima", t)

    def test_nao_e_ar(self):
        for f in ["desliga o pc", "toca arca de noé", "abre a área de trabalho", "volume em 30"]:
            self.assertNotEqual((comandos.interpretar(f) or [("", {})])[0][0], "ar", f)

class Pedidos(unittest.TestCase):
    def setUp(s):
        s.enviados = []; s.estado = {"operation": {"airConOperationMode": "POWER_ON"}, "airConJobMode": {"currentJobMode": "COOL"},
                                       "temperatureInUnits": [{"unit": "C", "currentTemperature": 27, "coolTargetTemperature": 24}]}
        lg.config = lambda: {"token": "x", "aparelho": "AC1"}
        def pede(metodo, caminho, corpo=None, controle=False):
            if caminho.endswith("/control"): s.enviados.append(corpo); return {}
            if caminho.endswith("/state"): return s.estado
            if caminho.endswith("/profile"): return {"property": {"temperatureInUnits": [{"coolTargetTemperatureC": {}, "unit": {}}]}}
            return []
        lg._pede = pede; lg._PERFIS.clear(); lg._espera = lambda: None
    def test_ligar(s): lg.controle("ligar"); s.assertEqual(s.enviados, [{"operation": {"airConOperationMode": "POWER_ON"}}])
    def test_temperatura_no_modo_frio(s):
        r = lg.controle("temp", 22); s.assertEqual(s.enviados, [{"temperature": {"coolTargetTemperature": 22, "unit": "C"}}]); s.assertEqual(r, "Ar em 22 graus.")
    def test_mais_um_grau(s): lg.controle("mais"); s.assertEqual(s.enviados[0]["temperature"]["coolTargetTemperature"], 25)
    def test_limite(s): s.assertIn("16 a 30", lg.controle("temp", 12)); s.assertEqual(s.enviados, [])
    def test_status(s): s.assertIn("24 graus", lg.controle("status"))
    def test_chave_do_estado(s):  # modelo que informa só targetTemperature (como o do usuário)
        s.estado["temperatureInUnits"] = [{"unit": "C", "currentTemperature": 27, "targetTemperature": 23, "minTargetTemperature": 18, "maxTargetTemperature": 30}]
        lg.controle("temp", 20); s.assertEqual(s.enviados, [{"temperature": {"targetTemperature": 20, "unit": "C"}}])
    def test_desligado_liga_e_ajusta(s):  # antes recusava; agora liga e ajusta
        s.estado["operation"]["airConOperationMode"] = "POWER_OFF"
        r = lg.controle("temp", 20); s.assertEqual(s.enviados[0], {"operation": {"airConOperationMode": "POWER_ON"}}); s.assertIn("Liguei o ar", r)
    def test_ventilar_vai_pro_frio(s):  # no modo ventilar a LG recusa temperatura (2305, visto no ar real)
        s.estado["airConJobMode"]["currentJobMode"] = "FAN"
        r = lg.controle("temp", 22); s.assertEqual(s.enviados[0], {"airConJobMode": {"currentJobMode": "COOL"}}); s.assertIn("modo frio", r)
    def test_meio_grau(s): r = lg.controle("temp", 22.5); s.assertEqual(s.enviados[-1]["temperature"]["coolTargetTemperature"], 22.5); s.assertIn("22 e meio", r)
    def test_modo_que_nao_tem(s):
        lg._PERFIS["AC1"] = {"airConJobMode": {"currentJobMode": {"mode": ["r", "w"], "value": {"w": ["FAN", "AIR_DRY", "HEAT", "COOL"]}}}}
        r = lg.controle("modo", "AUTO"); s.assertEqual(s.enviados, []); s.assertIn("não tem o modo automático", r)
    def test_desligar_daqui_a(s):
        lg._PERFIS["AC1"] = {"timer": {"absoluteHourToStop": {"mode": ["r", "w"], "value": {}}}}
        r = lg.controle("desligar_em", 5400); s.assertIn("absoluteHourToStop", s.enviados[0]["timer"]); s.assertIn("daqui a 1 hora e 30 minutos", r)
    def test_ligar_as_com_ar_ligado(s):  # a LG recusa (2302, visto no ar real)
        lg._PERFIS["AC1"] = {"timer": {"absoluteHourToStart": {"mode": ["r", "w"], "value": {}}}}
        r = lg.controle("ligar_as", 420); s.assertEqual(s.enviados, []); s.assertIn("já está ligado", r)
    def test_frase_com_hifen(s):
        s.assertEqual(comandos.interpretar("a temperatura do ar-condicionado em 20."), [("ar", {"cmd": "temp", "valor": 20})])

if __name__ == "__main__": unittest.main()
