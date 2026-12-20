"""Verbo no jeito que as regras conhecem: "desconecte", "desconectar", "pode desconectar", "quero que você desconecte" -> "desconecta".
Só entra quando a frase não casou com regra nenhuma, então nunca muda o que já funciona."""
import re
_AR = ("abaixa ajusta acelera acende acessa acorda adiciona adia agenda alterna aperta apaga ativa atrasa atualiza aumenta avanca avisa baixa bloqueia bota busca cala cancela carrega clica clipa coloca comeca compra conecta conta configura copia corta cria cuida cutuca deixa deleta "
       "desativa desbloqueia descansa desconecta desinstala desliga desmuta desmuda destrava digita direciona diminui edita elimina encerra ensurdece envia esconde escuta esfria espera esquece esquenta esvazia executa explica fala fecha filma fixa foca forca formata gela grava guarda "
       "inicia inicializa instala joga lanca larga lembra leva libera liga limpa lista localiza manda marca maximiza mede minimiza mostra move muda muta navega nota olha ordena organiza para pausa pega pergunta pesquisa procura programa pula puxa reativa recarrega recomeca reinicia remarca repete reseta restaura retoma "
       "roda responde salva seleciona silencia solta sorteia tenta tira toca trava troca vira volta verifica zera").split()
_OUTRO = {"abre": "abra abrir abram", "sobe": "suba subir subam", "desce": "desca descer", "diminui": "diminua diminuir diminuam", "reduz": "reduza reduzir", "poe": "ponha por ponham", "faz": "faca fazer facam", "diz": "diga dizer digam", "ve": "veja ver vejam", "sai": "saia sair saiam", "le": "leia ler", "escreve": "escreva escrever",
          "exclui": "exclua excluir", "repete": "repita repetir", "segue": "siga seguir", "traz": "traga trazer", "vai": "va ir vao", "da": "de dar", "reproduz": "reproduza reproduzir", "responde": "responda responder", "esconde": "esconda esconder", "move": "mova mover", "esquece": "esqueca esquecer", "ensurdece": "ensurdeca ensurdecer",
          "descreve": "descreva descrever", "resume": "resuma resumir", "ouve": "ouca ouvir", "acende": "acenda acender", "traduz": "traduza traduzir", "mantem": "mantenha manter", "interrompe": "interrompa interromper", "remove": "remova remover", "restabelece": "restabeleca restabelecer", "corre": "corra correr", "para": "pare parar parem"}
_MAPA = {}
for _b in _AR:
    if _b in _OUTRO or not _b.endswith("a"): continue
    r = _b[:-1]; e = r[:-1] + "qu" if r.endswith("c") and _b not in ("avanca", "comeca", "recomeca", "lanca", "forca") else r + "u" if r.endswith("g") else r
    for f in (e + "e", e + "em", r + "ar", r + "ando"): _MAPA[f] = _b
for _b, fs in _OUTRO.items():
    for f in fs.split(): _MAPA[f] = _b
for f in ("de", "por", "va", "para", "nota", "conta", "marca", "lista", "compra", "ir"): _MAPA.pop(f, None)  # são palavras de outra coisa no começo da frase
# "eu quero trocar de carro" fala da pessoa; só "quero que você troque" é pedido
_PEDE = r"(?:(?:eu )?(?:quero|queria|gostaria|preciso) que (?:voce|vc|tu)|(?:(?:voce|vc|tu) )?(?:pode|podia|poderia|consegue|conseguiria)(?: (?:voce|vc|me))?|da pra(?: (?:voce|vc))?|tem como(?: (?:voce|vc))?|e pra(?: (?:voce|vc))?|vamos|bora|va|vai|por favor|agora|ja|entao|mano|cara)"
def base(t):
    """Frase sem acento -> a mesma com o primeiro verbo no jeito base, ou None se não tem o que trocar."""
    x = t
    for _ in range(3):
        m = re.match(_PEDE + r" (?=\S+)", x)
        if not m: break
        x = x[m.end():]
    me = re.match(r"(?:(?:me|se|nos) )?", x).group(0); ps = x[len(me):].split(" ", 1)
    if not ps[0]: return None
    v = re.sub(r"-?(?:me|lo|la)$", "", ps[0]) if "-" in ps[0] else ps[0]
    b = _MAPA.get(v)
    if not b and v not in _MAPA.values(): return None
    r = me + " ".join([b or v] + ps[1:])
    return r if r != t else None
def flexiona(b):
    """Pra testes: "toca" -> ["toque", "tocar"]."""
    return [f for f, x in _MAPA.items() if x == b and not f.endswith(("em", "am", "ando"))]
