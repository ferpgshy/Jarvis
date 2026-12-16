"""Fala natural: enrolação no começo ("você pode", "tem como"), depois do verbo ("pra mim", "aí") e no fim ("por favor", "valeu")
NÃO pode mudar o que o Jarvis faz. Cada comando-base é comparado com milhares de variações dele mesmo."""
import itertools, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comandos import interpretar

# (comando-base, a 1ª palavra é verbo? -> dá pra pôr enrolação logo depois dele)
BASES = [("abre o discord", 1), ("fecha o spotify", 1), ("pesquisa quanto tá o dólar", 1), ("pesquisa no youtube receita de bolo", 1), ("toca numb", 1),
         ("toca as curtidas", 1), ("pausa a música", 1), ("próxima música", 0), ("aumenta o volume", 1), ("abaixa o volume", 1), ("volume em 30", 0),
         ("que horas são", 0), ("que dia é hoje", 0), ("como tá o tempo", 0), ("vai chover amanhã", 0), ("me lembra de tirar a pizza em 15 minutos", 0),
         ("timer de 5 minutos", 0), ("tira um print", 1), ("minimiza tudo", 1), ("bloqueia o computador", 1), ("liga o ar", 1), ("desliga o ar", 1),
         ("deixa o ar em 22", 1), ("coloca o ar no modo frio", 1), ("abre o site do github", 1), ("que música é essa", 0), ("curte essa música", 1),
         ("abre a calculadora", 1), ("mostra o núcleo", 1), ("abre a pasta downloads", 1), ("toca o álbum meteora", 1), ("toca a playlist de rock", 1), ("muta", 1)]
COMECO = ["", "Ei Jarvis, ", "Jarvis ", "por favor ", "você pode ", "tem como ", "consegue ", "eu quero que você ", "dá pra ", "faz o seguinte, ", "Eaê Jarvis, ", "Olá Jarvis, "]
PERGUNTA = ["me fala ", "você pode me falar ", "me diz ", "me conta "]  # só antes de pergunta ("me fala que horas são")
MEIO = ["", "pra mim ", "aí ", "rapidinho ", "pra gente "]
FIM = ["", " por favor", " pra mim", " aí", " agora", " mano", " rapidinho", " valeu", " por favor, valeu"]

def _sem_aux(r): return None if r is None else [(a, {k: v for k, v in g.items() if k != "dito"}) for a, g in r]

def variacoes(base, verbo):
    v0, _, resto = base.partition(" ")
    pergunta = base.split()[0] in ("que", "qual", "como", "quanto", "vai")
    for c, m, f in itertools.product(COMECO + (PERGUNTA if pergunta else []), MEIO if verbo else [""], FIM):
        meio = f"{v0} {m}{resto}".strip() if resto else f"{v0} {m}".strip()
        yield (c + meio + f).strip()

class Naturalidade(unittest.TestCase):
    def test_enrolacao_nao_muda_nada(self):
        erros, total = [], 0
        for base, verbo in BASES:
            quer = _sem_aux(interpretar(base)); self.assertIsNotNone(quer, base)
            for v in variacoes(base, verbo):
                total += 1; r = _sem_aux(interpretar(v))
                if r != quer: erros.append(f"{v!r} -> {r}   (queria {quer})")
        self.assertFalse(erros, f"{len(erros)} de {total} erradas:\n" + "\n".join(erros[:60]))

if __name__ == "__main__": unittest.main()
