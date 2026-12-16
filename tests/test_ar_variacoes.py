"""Centenas de jeitos de pedir cada coisa pro ar (verbos, ordem, "por favor", "Ei Jarvis", hífen, sem acento).
Cada frase tem que cair no comando certo, e frases que não são do ar não podem cair nele."""
import itertools, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comandos import interpretar

AR = ["o ar", "o ar-condicionado", "o ar condicionado", "ar"]
DO_AR = ["do ar", "do ar-condicionado", "do ar condicionado"]
ENVOLTO = ["{}", "Ei Jarvis, {}", "{} por favor", "Jarvis {}", "pode {}"]

def casos():
    c = []
    def add(frases, esperado):
        for f in frases:
            for e in ENVOLTO: c.append((e.format(f), esperado))
    # ligar / desligar
    add([f"{v} {a}" for v in ("liga", "ligar", "ligue", "acende", "acenda") for a in AR], ("ligar", None))
    add([f"{v} {a}" for v in ("desliga", "desligar", "desligue", "apaga", "apague") for a in AR], ("desligar", None))
    # temperatura
    verbos_t = ("coloca", "colocar", "coloque", "deixa", "deixar", "deixe", "muda", "mudar", "mude", "ajusta", "ajustar", "ajuste", "bota", "botar", "põe", "por", "altera", "alterar", "troca", "trocar", "configura", "configurar", "seta", "setar", "abaixa", "abaixar", "aumenta", "aumentar", "sobe", "subir", "baixa", "baixar", "regula", "regular")
    for v, a, n, (txt, val) in itertools.product(verbos_t, ["o ar", "o ar-condicionado", "a temperatura do ar", "a temperatura do ar-condicionado"], ["em", "para", "pra", "a", "no"], [("24", 24), ("vinte e dois", 22), ("18 graus", 18), ("30 graus", 30), ("22 e meio", 22.5), ("23,5", 23.5)]):
        add([f"{v} {a} {n} {txt}"], ("temp", val))
    add([f"quero {a} em {t}" for a in AR[:3] for t in ("24", "20 graus")], None)  # checado à parte (valor varia)
    # mais / menos
    add([f"{v} {a}" for v in ("aumenta", "sobe", "esquenta") for a in ("o ar", "a temperatura do ar", "o ar-condicionado")], ("mais", None))
    add([f"{v} {a}" for v in ("abaixa", "diminui", "baixa", "esfria", "gela") for a in ("o ar", "a temperatura do ar", "o ar-condicionado")], ("menos", None))
    # modo
    modos = {"FAN": ["ventilador", "ventilar", "ventilação", "ventilacao"], "COOL": ["frio", "gelar", "resfriar", "refrigerar"], "HEAT": ["quente", "aquecer", "aquecimento", "calor"],
             "AIR_DRY": ["seco", "secar", "desumidificar", "desumidificador"], "AUTO": ["automático", "automatico"]}
    for val, palavras in modos.items():
        for p in palavras:
            add([f"muda o modo do ar para {p}", f"mudar o modo do ar-condicionado para {p}", f"coloca o ar no modo {p}", f"coloca o ar no {p}", f"deixa o ar no modo {p}",
                 f"ar no modo {p}", f"modo {p} no ar", f"liga o ar no modo {p}", f"põe o ar-condicionado no modo {p}", f"troca o ar pro modo {p}"], ("modo", val))
    # ventilação
    for val, palavras in {"HIGH": ["alta", "alto", "máxima", "maximo"], "MID": ["média", "medio"], "LOW": ["baixa", "baixo", "mínima"], "AUTO": ["automática", "automatico"]}.items():
        for p in palavras:
            add([f"vento do ar {p}", f"ventilação do ar no {p}", f"coloca a ventilação do ar na {p}", f"deixa o vento do ar-condicionado {p}", f"velocidade do ar {p}"], ("vento", val))
    add(["vento natural", "coloca o ar no vento natural", "liga o vento natural do ar"], ("vento_detalhe", "NATURE"))
    add([f"ventilação do ar no nível {n}" for n in ("1", "3", "cinco")], None)
    # aleta
    add(["liga o swing", "liga o swing do ar", "movimenta a aleta", "mexe a aleta do ar", "aleta do ar se movendo", "liga a aleta do ar"], ("swing", True))
    add(["desliga o swing", "para a aleta do ar", "trava a aleta", "para de mexer a aleta", "desliga a aleta do ar", "fixa a aleta do ar"], ("swing", False))
    # luz
    add(["apaga a luz do ar", "desliga a luz do ar-condicionado", "apaga o display do ar", "desliga o painel do ar"], ("luz", "OFF"))
    add(["acende a luz do ar", "liga a luz do ar-condicionado", "liga o display do ar"], ("luz", "ON"))
    # timers
    add(["desliga o ar daqui a 2 horas", "desliga o ar em 2 horas", "desligar o ar-condicionado daqui a duas horas"], ("desligar_em", 7200))
    add(["desliga o ar em 30 minutos", "desliga o ar daqui a meia hora", "desligue o ar condicionado em 30 minutos"], ("desligar_em", 1800))
    add(["desliga o ar às 23h", "desliga o ar às 23 horas", "desliga o ar às 11 da noite", "desligar o ar-condicionado às onze da noite"], ("desligar_as", 1380))
    add(["liga o ar às 7 da manhã", "liga o ar às 7h", "ligar o ar condicionado às sete da manhã", "liga o ar às 7 horas"], ("ligar_as", 420))
    add(["liga o ar às 6 e meia", "liga o ar às 6h30", "liga o ar às seis e meia da manhã"], ("ligar_as", 390))
    add(["liga o ar daqui a 1 hora", "liga o ar em uma hora"], ("ligar_em", 3600))
    add(["cancela o timer do ar", "cancelar o timer do ar-condicionado", "tira o timer do ar", "cancela a programação do ar"], ("cancelar_timer", None))
    # status
    add(["como tá o ar", "como está o ar", "o ar tá ligado", "qual a temperatura do ar", "o ar-condicionado está ligado"], ("status", None))
    return c

NAO_E_AR = ["qual a temperatura hoje", "vai chover amanhã", "temperatura em São Paulo", "quantos graus tá lá fora", "me lembra de ligar o ar em 10 minutos",
            "desliga o pc", "desliga o computador às 23h", "apaga a luz", "abre o spotify", "tira um print", "liga a música", "aumenta o volume", "abaixa o volume",
            "toca ar de verão", "pausa", "qual a previsão do tempo", "liga o modo avião", "desliga o wi-fi"]

class Variacoes(unittest.TestCase):
    def test_todas(self):
        erros, total = [], 0
        for frase, esp in casos():
            if esp is None: continue
            total += 1; r = interpretar(frase)
            ok = bool(r) and r[0][0] == "ar" and r[0][1].get("cmd") == esp[0] and (esp[1] is None or r[0][1].get("valor") == esp[1])
            if not ok: erros.append(f"{frase!r} -> {r} (queria {esp})")
        self.assertFalse(erros, f"{len(erros)} de {total} erradas:\n" + "\n".join(erros[:40]))
    def test_quero_e_nivel(self):
        for f, v in [("quero o ar em 24", 24), ("quero o ar-condicionado em 20 graus", 20)]: self.assertEqual(interpretar(f), [("ar", {"cmd": "temp", "valor": v})], f)
        for f, v in [("ventilação do ar no nível 1", 1), ("ventilação do ar no nível 3", 3), ("ventilação do ar no nível cinco", 5)]: self.assertEqual(interpretar(f), [("ar", {"cmd": "vento_nivel", "valor": v})], f)
    def test_nao_e_ar(self):
        for f in NAO_E_AR:
            r = interpretar(f); self.assertFalse(r and r[0][0] == "ar", f"{f!r} caiu no ar: {r}")

if __name__ == "__main__": unittest.main()
