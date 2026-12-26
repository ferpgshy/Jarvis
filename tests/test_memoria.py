"""A memória: perceber o que vale lembrar em dezenas de jeitos de falar, não inventar nada, e a nota de importância."""
import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import memoria as me

SIM = """eu moro em Curitiba
moro em Londrina há 3 anos
cara, eu trabalho com edição de vídeo
trabalho numa padaria de madrugada
sou fotógrafa
mano sou programador e uso muito React
eu estudo engenharia civil à noite
faço faculdade de direito
to fazendo meu tcc sobre abelhas
estou aprendendo violão
eu gosto de resposta com exemplo
gosto muito de filme de terror
adoro café sem açúcar
odeio coentro
detesto fila, prefiro ir cedo
prefiro andar a pé
eu não como carne
não bebo leite
sou alérgico a camarão
tenho alergia a amendoim
tenho dois gatos, o Tom e a Mel
meu cachorro se chama Thor
minha filha tem 6 anos
meu irmão mora em Portugal
meu time é o Coritiba
torço pro Londrina
eu acordo todo dia às 5
treino toda segunda e quarta
malho de manhã
costumo estudar de madrugada
meu pc tem 16 GB de RAM
tenho uma RTX 3060
uso Windows 11 e um monitor ultrawide
meu celular é um Moto G
quero aprender inglês esse ano
minha meta é juntar 10 mil reais
quero passar em medicina
pretendo abrir uma loja de camisetas
meu objetivo é correr uma meia maratona
meu projeto é um site de receitas
estou montando uma loja online de tênis
to criando um jogo de plataforma em Godot
a gente usa Tailwind e Next no trabalho
nosso orçamento é 1500 reais
nossa banda toca forró
me chama de Bia
pode me chamar de Leo
meu nome é Rafaela
me chamo Pedro
responde sempre em tópicos
sempre me responde curto
nunca use emoji comigo
daqui pra frente fala comigo em inglês
quero que você sempre mostre o código completo
toda vez que eu mandar um erro, explica a causa primeiro
sempre que eu pedir receita, faz pra 2 pessoas
a partir de agora usa medidas em gramas
faz um cardápio pra semana, eu não como glúten
me ajuda com um treino, eu tenho 1,80 e jogo basquete
escreve o código em Python, eu trabalho com dados
qual notebook comprar? eu desenvolvo jogos e viajo muito
eu programo em Java
falo inglês e espanhol
eu toco bateria numa banda
coleciono discos de vinil
curto muito música eletrônica
minha empresa vende peças de moto
meu chefe só aceita relatório em PDF
minha cidade é Maringá
meu aniversário é dia 12 de maio
eu uso o Notion pra tudo
nunca bebo refrigerante
não gosto de comida apimentada
não suporto barulho de manhã
meu horário de trabalho é das 9 às 18
minha matéria mais difícil é cálculo""".split("\n")

NAO = """qual a capital da Austrália?
me explica buraco negro
faz um site de receitas pra mim
que horas são
abre o Spotify
quanto é 12 vezes 7
resume esse texto
conserta o erro
isso ficou ruim
não gostei, refaz
valeu, ficou ótimo
tá dando erro na linha 10
continua
sim, pode fazer
não, para
quem ganhou o jogo ontem?
qual a cotação do dólar hoje?
me dá 5 ideias de nome pra loja
o que você acha disso?
quem é você?
você consegue ver imagem?
me conta uma piada
escreve um poema sobre o mar
escreve uma história em que eu moro em Marte
imagina que eu sou um pirata
finge que eu trabalho na NASA
traduz: eu moro em Londres
traduz pra inglês: eu gosto de maçã
corrige a frase: eu trabalho muito ontem
o que significa "sou mais eu"?
cria um personagem que odeia chuva
como se faz pão?
por que o céu é azul?
quando começa o verão?
qual o melhor notebook até 4 mil?
tenho uma dúvida
tenho uma pergunta sobre impostos
tenho que ir
a senha do wifi é abacate123
meu cpf é 123.456.789-09
minha senha é abacate
o cartão de crédito é 4111 1111 1111 1111
baixa o volume
toca Legião Urbana
me lembra de ligar pro banco amanhã
coloca um timer de 10 minutos
pesquisa o preço do iPhone
quais são os planetas?
compara React e Vue
faz uma tabela com os estados do Brasil
gera 3 legendas pra foto de praia
arruma o css do botão
roda os testes
apaga a pasta dist
o botão não funciona
a tela ficou branca
muda a cor pra azul
coloca o menu do lado esquerdo
deixa o título maior
faz de novo
mais curto
explica melhor
e depois?
bom dia
oi tudo bem
kkkkkk boa
obrigado
nada não
esquece
deu certo?
quanto tempo demora?""".split("\n")

# parece sobre ela, mas só vale agora: é o que mais aparece quando a pessoa está trabalhando com ele
DO_MOMENTO = """meu site quebrou
meu site não abre
meu projeto não roda
meu projeto tá dando erro
minha loja ta sem header
meu pc travou
meu celular descarregou
meu computador está lento
meu código tem um erro
tenho 2 erros no terminal
tenho um problema no css
tenho 5 minutos só
eu tenho uma ideia melhor
to com fome
to com sono
to sem tempo
estou esperando a resposta
gosto desse azul
gosto assim
gostei muito
não gosto desse botão
eu não gosto disso
prefiro o azul
prefiro a opção 2
prefiro assim
prefiro a primeira
amo isso
amei
quero o menu maior
quero um site de tênis
quero que o botão fique verde
quero ver a prévia
quero saber o preço
nossa que legal
nossa mano que demora
nossa ficou muito bom
uso qual comando?
uso esse aqui?
eu uso isso como?
faço o que agora?
como faço pra instalar?
como funciona o git?
como eu abro o terminal?
eu trabalho nisso depois
trabalho de escola sobre abelhas, me ajuda
jogo da cobrinha em python
jogo travando muito
curso de inglês barato
meu amigo disse que é ruim
meu amigo tá aqui
minha internet caiu
minha tela ficou branca
meus arquivos sumiram
minhas fotos não aparecem
sou eu de novo
eu sou burro kkk
sou obrigado a instalar?
não entendi
não uso mais isso
não tenho certeza
vou testar aqui
vou dormir
vou reiniciar o pc
hoje eu trabalho até tarde
amanhã eu acordo cedo
essa semana eu estudo de manhã
bebo água agora
como uma lista
como tabela
faço depois
eu falo com ele amanhã
dá pra usar meu nome no título?
coloca meu nome no site
põe a minha foto na capa
no meu projeto tem uma pasta src
abre a minha pasta de downloads""".split("\n")

class Porteiro(unittest.TestCase):
    def test_o_jeito_de_responder_e_essencial(self):
        """Preferir tópicos ou resposta curta manda em como eu respondo: vale 5, e não 3 como gostar de rock."""
        jeito = ["prefiro resposta em tópicos", "prefiro respostas curtas", "gosto de resposta direta", "gosto de explicação com exemplo", "prefiro explicações simples", "não gosto de resposta longa", "odeio resposta enrolada", "detesto textão", "prefiro que você explique passo a passo", "prefiro que vc responda em português", "gosto quando é em tópicos", "prefiro código comentado", "eu prefiro resposta sem emoji", "não gosto de emoji", "adoro resposta com exemplo", "eu gosto de resposta detalhada", "cara, eu prefiro resposta em lista", "na verdade eu prefiro respostas mais longas", "não curto resposta genérica", "eu odeio enrolação"]
        gosto = ["gosto de rock", "odeio coentro", "prefiro café sem açúcar", "adoro filme de terror", "não gosto de calor", "prefiro praia", "gosto de futebol", "curto jogo de corrida", "detesto acordar cedo", "amo cachorro", "prefiro o plano mensal", "gosto de cozinhar"]
        for f in jeito:
            with self.subTest(f): r = me.separa(f); self.assertEqual((len(r), r[0]["tipo"], r[0]["peso"]) if r else r, (1, "jeito", 5))
        for f in gosto:
            with self.subTest(f): self.assertNotIn("jeito", [x["tipo"] for x in me.separa(f)])

    def test_dezenas_do_momento(self):
        """Nem por regra, nem pela IA que inventa: o que só vale agora não vira memória."""
        self.assertGreaterEqual(len(DO_MOMENTO), 70)
        for f in DO_MOMENTO:
            with self.subTest(f): self.assertEqual(me.por_regra(f)[0], [])
    def test_dezenas_por_regra_sem_acordar_a_ia(self):
        def nunca(*a): raise AssertionError("acordou a IA à toa")
        for f in SIM:
            if f.startswith("me ajuda com um treino"): continue  # "treino" ali é nome: essa a IA separa
            with self.subTest(f): self.assertTrue(me.separa(f, nunca))
    def test_como_fica_escrito(self):
        for f, q in {"eu moro em Curitiba": "Você mora em Curitiba", "cara, eu trabalho com edição de vídeo": "Você trabalha com edição de vídeo", "eu não como carne": "Você não come carne", "meu cachorro se chama Thor": "O seu cachorro se chama Thor", "a gente usa Tailwind e Next no trabalho": "Você usa Tailwind e Next no trabalho",
                     "qual notebook comprar? eu desenvolvo jogos e viajo muito": "Você desenvolve jogos e viaja muito", "me chamo Pedro": "Você se chama Pedro", "minhas irmãs moram em Recife": "As suas irmãs moram em Recife", "me chama de Bia": "Você pediu: me chama de Bia", "to fazendo meu tcc sobre abelhas": "Você está fazendo seu tcc sobre abelhas"}.items():
            with self.subTest(f): self.assertEqual([x["fato"] for x in me.por_regra(f)[0]], [q])
        self.assertEqual([x["fato"] for x in me.por_regra("Eu moro em Curitiba. Detesto fila, prefiro ir cedo! Que horas abre?")[0]], ["Você mora em Curitiba", "Você detesta fila", "Você prefere ir cedo"])
    def test_dezenas_de_jeitos_de_contar(self):
        self.assertGreaterEqual(len(SIM), 70)
        for f in SIM:
            with self.subTest(f): self.assertTrue(me.fala_dela(f))
    def test_dezenas_que_nao_falam_dela(self):
        self.assertGreaterEqual(len(NAO), 70)
        for f in NAO:
            with self.subTest(f): self.assertFalse(me.fala_dela(f))
    def test_texto_colado_e_codigo_nao(self):
        self.assertFalse(me.fala_dela("eu moro em Curitiba. " * 60)); self.assertFalse(me.fala_dela("```\nmeu nome = 'x'\n```\narruma isso, meu projeto quebrou"))

def ia(*fatos): return lambda sis, t, n, formato: json.dumps({"fatos": [{"fato": f, "tipo": tp, "dura": d} for f, tp, d in fatos]})

TORTA = "eu adoro quando me explicam com desenho"  # a regra não sabe virar esta: aí é a IA
class SemInventar(unittest.TestCase):
    def test_a_torta_vai_pra_ia(self):
        self.assertEqual(me.por_regra(TORTA), ([], True)); r = me.separa(TORTA, ia(("Você adora quando explicam com desenho", "gosto", "sempre"))); self.assertEqual([x["fato"] for x in r], ["Você adora quando explicam com desenho"])
    def test_so_o_que_ela_escreveu(self):
        ok = [("Você mora em Curitiba", "eu moro em Curitiba"), ("Você detesta fila", "detesto fila, prefiro ir cedo"), ("O seu cachorro se chama Thor", "meu cachorro se chama Thor"), ("Você não come carne", "eu não como carne"),
              ("Você quer respostas sempre em tópicos", "responde sempre em tópicos"), ("O seu orçamento é 1500 reais", "nosso orçamento é 1500 reais"), ("Você trabalha com dados", "escreve o código em Python, eu trabalho com dados"), ("Você tem dois gatos, o Tom e a Mel", "tenho dois gatos, o Tom e a Mel")]
        for f, t in ok:
            with self.subTest(f): self.assertEqual(me.confere(f, t), f)
        ruim = [("Você mora em Curitiba, no Paraná, e gosta de frio", "eu moro em Curitiba"), ("Você come carne", "eu não como carne"), ("Você tem 25 anos", "minha filha tem 6 anos"), ("O usuário mora em Curitiba", "eu moro em Curitiba"), ("Você é médico", "quero passar em medicina"),
                ("Você tem reunião hoje", "tenho reunião hoje às 3"), ("A sua senha é abacate", "minha senha é abacate"), ("Você gosta de quê?", "gosto de quê?"), ("Você", "eu"), ("", "eu moro em Curitiba"), (None, "x")]
        for f, t in ruim:
            with self.subTest(f): self.assertEqual(me.confere(f, t), "")
    def test_resposta_torta_da_ia_nao_vira_memoria(self):
        for torta in ("", "não sei", "[]", "{}", '{"fatos": "x"}', '{"fatos": [1, null, {"fato": 3}]}', '{"fatos": [{"tipo": "gosto"}]}'):
            with self.subTest(torta): self.assertEqual(me.separa(TORTA, lambda *a: torta), [])
    def test_separa_e_nao_repete(self):
        r = me.separa("eu moro em Curitiba. " + TORTA, ia(("Você mora em Curitiba.", "pessoa", "sempre"), ("Você adora desenho.", "gosto", "sempre"), ("Você adora desenho", "gosto", "sempre")))
        self.assertEqual([x["fato"] for x in r], ["Você mora em Curitiba", "Você adora desenho"])
    def test_como_agir_so_quando_ela_pediu(self):
        r = me.separa(TORTA, ia(("Você adora desenho", "jeito", "sempre"))); self.assertEqual(r[0]["tipo"], "gosto")
        r = me.separa("responde sempre em tópicos"); self.assertEqual((r[0]["tipo"], r[0]["peso"]), ("jeito", 5))

class Importancia(unittest.TestCase):
    def test_a_nota_de_quando_contou(self):
        self.assertEqual(me.peso("Você mora em Curitiba", "pessoa"), 4); self.assertEqual(me.peso("Você gosta de samba", "gosto"), 3); self.assertEqual(me.peso("Você odeia fila", "gosto"), 4)
        self.assertEqual(me.peso("Você está montando um site", "projeto", "dias"), 1); self.assertEqual(me.peso("Você nunca usa emoji", "jeito"), 5)
    def test_a_nota_muda_com_o_uso(self):
        m = {"peso": 3, "vezes": 1, "usos": 0, "tipo": "gosto", "origem": ""}; self.assertEqual(me.nota(m), 3)
        self.assertEqual(me.nota({**m, "vezes": 2}), 4); self.assertEqual(me.nota({**m, "vezes": 2, "usos": 3}), 5); self.assertEqual(me.nota({**m, "usos": 2}), 3); self.assertEqual(me.nota({**m, "usos": 9, "fixo": 1}), 1)
    def test_o_porque_bate_com_a_conta(self):
        p = me.porque({"peso": 3, "vezes": 2, "usos": 1, "tipo": "gosto", "origem": "Da conversa x, porque você pediu"})
        for x in ("Gostos", "você pediu", "2 vezes", "1 resposta."): self.assertIn(x, p)
        self.assertIn("ainda não usei", me.porque({"tipo": "", "origem": ""})); self.assertEqual(me.porque({"fixo": 2}), "Você escolheu esta importância.")
    def test_a_ordem_que_vai_pra_ia(self):
        ms = [{"texto": f"Você tem a coisa {i}", "peso": 2, "quando": i} for i in range(60)] + [{"texto": "Você quer resposta curta", "peso": 5, "quando": 0}, {"texto": "Você detesta coentro", "peso": 2, "quando": 0}]
        r = me.pro_pedido(ms, "receita com coentro"); self.assertEqual(len(r), 40); self.assertEqual([x["texto"] for x in r[:2]], ["Você detesta coentro", "Você quer resposta curta"])
        self.assertEqual(me.linhas([{"texto": "a" * 50}, {"texto": "b" * 5}], 20), "- bbbbb")
    TUDO = {"nome": ("Você se chama Ana", "pessoa"), "cidade": ("Você mora em Curitiba", "pessoa"), "trab": ("O seu trabalho ou estudo: enfermagem à noite", "trabalho"), "pc": ("O seu PC tem placa Fulana", "equipamento"), "jeito": ("Você quer resposta em tópicos", "jeito"), "carne": ("Você não come carne", "gosto"),
            "coentro": ("Você detesta coentro", "gosto"), "lazer": ("Você gosta de filmes e séries", "gosto"), "fav": ("Os seus favoritos: Legião", "gosto"), "cao": ("As pessoas e os bichos da sua vida: o Thor", "gente"), "rotina": ("A sua rotina: durmo de manhã", "rotina"), "meta": ("A sua meta: passar na prova", "meta")}
    def quais(self, texto): ms = [{"texto": t, "tipo": k, "peso": 3, "quando": 0, "id": i} for i, (t, k) in self.TUDO.items()]; return {m["id"] for m in me.pro_pedido(ms, texto)} - {"jeito"}
    def test_so_vai_o_que_tem_a_ver(self):
        """A IA pequena usa tudo que recebe. "Bom dia" não pode virar conversa sobre o cachorro, e a janta tem que lembrar da carne."""
        for t in ("bom dia!", "oi", "valeu", "escreve um poema sobre o mar", "me dá 5 nomes pra uma cafeteria", "quanto é 7 vezes 8", "qual a capital da Austrália?"):
            with self.subTest(t): self.assertEqual(self.quais(t), set())
        for t in ("me dá uma ideia de janta", "tô com fome", "monta um cardápio da semana", "o que levar no churrasco?", "receita rápida", "o que eu como hoje?", "almoço barato", "sobremesa fácil", "o que tem pra comer com ovo?", "ideias de marmita"):
            with self.subTest(t): q = self.quais(t); self.assertLessEqual({"carne", "coentro"}, q); self.assertFalse(q & {"pc", "cao", "fav", "lazer"})
        for t in ("me indica um filme", "o que assistir hoje?", "tô no tédio", "uma playlist pra dirigir", "o que fazer no fim de semana?"):
            with self.subTest(t): q = self.quais(t); self.assertLessEqual({"lazer", "fav"}, q); self.assertFalse(q & {"carne", "pc", "trab"})
        for t in ("como organizar meu estudo?", "não consigo focar pra prova", "escreve um e-mail pedindo folga", "dicas pra aprender mais rápido"):
            with self.subTest(t): q = self.quais(t); self.assertLessEqual({"trab", "meta", "rotina"}, q); self.assertFalse(q & {"carne", "pc", "cao", "fav"})
        for t in ("roda gta no meu pc?", "vale trocar a placa?", "meu computador tá lento", "qual ssd comprar?"):
            with self.subTest(t): q = self.quais(t); self.assertIn("pc", q); self.assertFalse(q & {"carne", "cao", "coentro"})
        self.assertIn("cao", self.quais("que ração eu dou pro cachorro?")); self.assertIn("cidade", self.quais("vai chover?")); self.assertIn("cidade", self.quais("onde comprar sofá?"))
        ms = [{"texto": "Você mora em Natal", "tipo": "pessoa", "quando": 0, "fixo": 5}]; self.assertEqual(len(me.pro_pedido(ms, "bom dia")), 1, "Essencial na mão vale sempre"); ms[0]["fixo"] = 0; self.assertEqual(me.pro_pedido(ms, "bom dia"), []); self.assertEqual(len(me.pro_pedido(ms, "o que você sabe de mim?", todas=True)), 1)
    def test_a_guardada_antes_continua_valendo(self):
        for t, k in {"Gosta de resposta curta": "jeito", "Você viaja com o Léo": "outro", "Mora em Recife": "pessoa", "Nosso limite é 1500 reais": "outro"}.items():
            with self.subTest(t): self.assertEqual(me.tipo_de({"texto": t, "tipo": ""}), k)
        self.assertEqual(len(me.pro_pedido([{"texto": "Gosta de resposta curta", "quando": 0}, {"texto": "Nosso limite é 1500 reais", "quando": 0}], "bom dia")), 2)
    NADA = "Você não come carne nenhuma: nem de boi, nem de porco, nem frango, nem peixe"
    def test_limite_vai_junto_da_pergunta(self):
        l = me.limites([{"texto": self.NADA, "tipo": "gosto"}, {"texto": "Você gosta de cozinhar", "tipo": "gosto"}]); self.assertIn("eu não come carne nenhuma", l.replace("eu não como", "eu não come")); self.assertNotIn("cozinhar", l); self.assertEqual(me.limites([{"texto": "Você gosta de cozinhar", "tipo": "gosto"}]), "")
        self.assertNotIn("carne", me.instrucao([{"texto": self.NADA, "tipo": "gosto"}]))
        for t in ("Você tem alergia a camarão", "Você não bebe", "Você é vegana", "Você não pode comer glúten", "Sobre comida, você contou: detesto coentro", "Você é intolerante a lactose"):
            with self.subTest(t): self.assertTrue(me._e_limite({"texto": t, "tipo": "gosto"}))
        for t in ("Você come de tudo", "Você não gosta de fila", "Você pediu: não usa gíria"):
            with self.subTest(t): self.assertFalse(me._e_limite({"texto": t, "tipo": "jeito" if "pediu" in t else "gosto"}))
    def test_percebe_quando_a_resposta_fura(self):
        for lim, r, e in ((self.NADA, "Um frango grelhado", ["frango"]), (self.NADA, "Sem frango nem peixe, com grão-de-bico", []), (self.NADA, "hambúrguer de lentilha e linguiça vegana", []), (self.NADA, "Em vez de carne moída, usa lentilha", []), (self.NADA, "tofu com atum", ["atum"]), (self.NADA, "Sem frango. Atum em lata resolve", ["atum"]), (self.NADA, "sem frango, com atum", ["atum"]), (self.NADA, "sem frango, peixe ou bacon", []), (self.NADA, "farofa com bacon", ["bacon"]), ("Você não come carne vermelha", "frango e picanha", ["picanha"]),
                          ("Você não come nada com lactose", "leite de coco e queijo", ["queijo"]), ("Você não come nada com lactose", "iogurte sem lactose", []), ("Sobre comida, você contou: alergia a camarão", "risoto de camarão", ["camarão"]), ("Sobre comida, você contou: detesto coentro", "salsa e coentro", ["coentro"]), ("Você come de tudo", "bife", []),
                          ("Você não come nada de origem animal", "omelete com mel", ["omelete", "mel"]), ("Você não come nada com glúten", "macarrão e arroz", ["macarrão"]), ("Você é vegetariana", "bife acebolado", ["bife"]), (self.NADA, "", [])):
            with self.subTest(r): self.assertEqual(me.fura_limite([{"texto": lim, "tipo": "gosto"}], r), e)
    def test_assunto_delicado_nunca_entra_sozinho(self):
        for f in ("Você tem diabetes", "Você toma remédio pra pressão", "Você é evangélico", "Você vota no partido x", "Você é gay", "O seu salário é 3000", "Você faz terapia", "Você é ateu"):
            with self.subTest(f): self.assertTrue(me.DELICADO.search(me.sa(f)))
        for f in ("Você mora em Curitiba", "Você gosta de samba", "Você trabalha com vídeo", "Você prefere ir a pé", "O seu cachorro se chama Thor"):
            with self.subTest(f): self.assertFalse(me.DELICADO.search(me.sa(f)))

if __name__ == "__main__": unittest.main()
