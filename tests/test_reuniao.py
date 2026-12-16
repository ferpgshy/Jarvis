"""Reunião no Meet: todas as variações de pedir criam a reunião (link copiado); marcar com data, entrar ou sair não."""
import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from comandos import interpretar

COMECO = ["", "ei jarvis ", "jarvis ", "eaê jarvis ", "você pode ", "por favor ", "dá pra ", "eu quero que você ", "faz o seguinte, "]
PEDIDO = ["cria uma reunião", "criar uma reunião", "crie uma reunião", "faz uma reunião", "faça uma reunião", "abre uma reunião", "abre uma reunião nova", "abra uma nova reunião",
          "inicia uma reunião", "começa uma reunião", "gera uma reunião", "monta uma reunião", "cria um meet", "faz um meet", "cria uma call", "abre uma call no meet", "cria uma sala no meet",
          "gera um link do meet", "gera um link de reunião", "me dá um link de reunião", "me manda um link do meet", "cria uma videochamada", "começa uma chamada de vídeo", "nova reunião",
          "quero fazer uma reunião", "preciso de uma reunião", "cria uma reunião rápida", "cria uma reunião no google meet", "create a meeting", "start a meeting", "new meeting",
          "cria uma reunião no meet", "bota uma reunião", "cria um link pra reunião", "inicia uma call", "cria um novo meet"]
FIM = ["", " pra mim", " por favor", " agora", " e copia o link", " e me passa o link", " rapidinho", " aí"]
NAO = ["marca uma reunião amanhã às 10", "agenda uma reunião pra sexta", "entra na reunião", "sai da reunião", "abre o meet", "fecha o meet",
       "quando é a minha reunião", "cancela a reunião", "cria uma pasta", "faz uma chamada pro joão", "toca reunião de família"]

class Reuniao(unittest.TestCase):
    def test_variacoes(self):
        falhas = []
        for c in COMECO:
            for p in PEDIDO:
                for f in FIM:
                    frase = c + p + f
                    r = interpretar(frase)
                    if r != [("reuniao", {})]: falhas.append(f"{frase!r} -> {r}")
        self.assertEqual(falhas, [], f"{len(falhas)} de {len(COMECO) * len(PEDIDO) * len(FIM)} falharam:\n" + "\n".join(falhas[:30]))

    def test_nao_cria(self):
        for frase in NAO:
            with self.subTest(frase=frase): self.assertNotEqual(interpretar(frase), [("reuniao", {})])

if __name__ == "__main__": unittest.main()
