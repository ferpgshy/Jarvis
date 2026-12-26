"""O pedido de imagem e de vídeo na conversa: entende o que ela quer criar (por regra), escreve a cena em inglês com a IA local, manda o estúdio (estudio.py) criar
e guarda o resultado na própria conversa. Também cuida do "agora de noite", "faz outra" e "anima essa"."""
import base64, json, random, re, threading, time
from cerebro import sem_acento as sa
import cerebro, estudio, pedido, placa

# ---------- o que ela pediu ----------
_OI = r"(?:(?:jarvis|ei|oi+|ola|e|ai|agora|entao|por favor|por gentileza|pfv|pf|mano|cara|vei|velho|bora|ja|so|tambem|beleza|blz|ok|certo|show|legal|top|massa|boa|perfeito|otimo|gostei|amei|ficou \w+)\s+)*"
_PODE = (r"(?:(?:eu )?(?:quero|queria|preciso|gostaria) que (?:voce|vc|tu|ce)?\s*|(?:sera que )?(?:voce|vc|tu|ce)?\s*(?:me )?(?:pode(?:ria)?|consegue|conseguiria|sabe|vai|poderia me|da pra|daria pra|da para|tem como|teria como|tenta|tente|e capaz de)\s+(?:voce |vc )?|vamos\s+|bora\s+|(?:eu )?(?:quero|queria|gostaria de)\s+)?"
         r"(?:(?:me ajud(?:a|e|ar) a|me|ai|voce|vc|pra mim|para mim|pra gente)\s+)*")
_FAZ = r"(?:ger(?:a|ar|e|ando|as)|cri(?:a|ar|e|as)|fa(?:z|zer|ca|zes)|mont(?:a|ar|e)|produz(?:ir|a)?|bol(?:a|ar|e)|elabor(?:a|ar|e)|imagin(?:a|e|ar)|invent(?:a|e|ar)|prepar(?:a|e|ar)|renderiz(?:a|e|ar)|desenh(?:a|e|ar)|pint(?:a|e|ar)|ilustr(?:a|e|ar))"
_TER = r"(?:(?:eu )?(?:quero|queria|preciso(?: de)?|gostaria de|necessito de|(?:es)?tou precisando de|to precisando de)(?: ter)?)"
_QTD = r"(?:(?:um|uma|uns|umas|o|a|os|as|mais|outr[oa]s?|nov[oa]s?|algum|alguma|algumas|alguns|duas|dois|tres|quatro|cinco|seis|[1-9]|minha|meu|nossa|nosso|uma especie de|pra mim|ai|aqui|tipo)\s+)*"
_ADJ = r"(?:(?:bel[oa]|lind[oa]|boa|bom|bonit[oa]|bem|super|muito|hiper|ultra|simples|rapid[oa]|legal|foda|top|incrivel|realista|pequen[oa]|curt[oa]|curtinh[oa]|grande|engracad[oa]|maneir[oa]|animad[oa]|fof[oa]|minimalista|modern[oa]|profissional|criativ[oa]|colorid[oa]|abstrat[oa]|digital|artistic[oa]|vetorial|cinematografic[oa]|epic[oa]|hd|4k|3d|dahora|da hora)\s+)*"
_IMG = (r"(?P<img>imagem|imagens|imagenzinha|fotos?|fotinha|fotografias?|desenhos?|desenhinhos?|ilustracao|ilustracoes|artes?|logos?|logotipos?|logomarcas?|posters?|poster|cartaz|cartazes|banners?|avatar|avatares|icones?|pap(?:el|eis) de parede|wallpapers?|fundos? de tela|adesivos?|stickers?|figurinhas?|mascotes?|"
        r"thumbnails?|thumbs?|miniaturas?|retratos?|pinturas?|aquarelas?|estampas?|caricaturas?|panfletos?|flyers?|paisa(?:gem|gens)|quadros?(?= (?:pr[ao]|para) (?:a |o |minha |meu )?(?:sala|quarto|parede|cozinha|escritorio|consultorio)\b)|pixel arts?|concept arts?|capas? (?:de|pr[ao]|para|d[oa]) (?:\w+ )?(?:album|livro|disco|video|youtube|revista|podcast|spotify|playlist|facebook|canal|single|ebook|cd))")
_VID = r"(?P<vid>videos?|videozinhos?|videinhos?|animacao|animacoes|animacaozinha|filminhos?|gifs?|cenas? animadas?)"
_CRIA = re.compile(rf"{_OI}{_PODE}{_FAZ}\s+(?:(?:me|ai|pra mim|para mim|pra gente|isso)\s+)*{_QTD}{_ADJ}(?:{_IMG}|{_VID})\b(?P<resto>.*)")
_CAPAZ = re.compile(rf"{_OI}(?:sera que )?(?:voce|vc|tu|ce|o jarvis)\s+(?:tambem )?{_FAZ}\s+{_QTD}{_ADJ}(?:{_IMG}|{_VID})\b(?P<resto>.*)")
_QUERO = re.compile(rf"{_OI}{_TER}\s+{_QTD}{_ADJ}(?:{_IMG}|{_VID})\b(?P<resto>.*)")
_DESENHA = re.compile(rf"{_OI}{_PODE}(?:(?:desenh|rabisc)(?:a|e|ar)|(?:ilustr|pint)(?:a|e|ar)(?= (?:um|uma|uns|umas)\b))\s+(?:(?:me|ai|pra mim|pra gente)\s+)*(?P<resto>(?:um|uma|uns|umas|dois|duas|tres|o|a|os|as|meu|minha|algo|alguma coisa|qualquer coisa)\b.*)")
_SOLTA = re.compile(rf"{_OI}(?:um|uma|umas|uns)?\s*{_ADJ}(?:(?P<img>imagem|imagens|foto|fotografia|desenho|ilustracao|logo|poster|avatar|wallpaper|papel de parede|pintura)|(?P<vid>video|animacao|gif))\s+(?:\w+\s+){{0,2}}?de (?:um|uma|uns|umas|dois|duas|tres)\b(?P<resto>.*)")  # só "imagem de um gato na janela", sem verbo nem pergunta
_NAO_E = re.compile(r"\b(?:em|no|na|com|usando|via|pelo|pela|n?um)\s+(?:o |a )?(?:svg|css|html\d?|canvas|ascii|javascript|js|python|react|flutter|latex|mermaid|canva|photoshop|figma|premiere|capcut|paint|illustrator|blender|after effects|after|word|powerpoint|excel|corel\w*|gimp|autocad|sketchup|midjourney|dall ?e|chatgpt|gemini|obs)\b"
                    r"|\bresponsiv\w+|\b(?:area de trabalho|bandeja|barra de tarefas)\b(?!.*\bpapel)|\bprompts?\b|\b(?:roteiro|script|codigo fonte|passo a passo|tutorial)\b")
_SISTEMA = re.compile(r"\s*(?:docker|iso|bootavel|virtual|base do container|d[eo] (?:um |uma )?(?:disco|container|sistema|backup|windows|ubuntu|linux|instalacao|recuperacao|vm|maquina virtual)|tecnic[oa]|menta[li]s?|de casos?|de uso|de classes?|de sequencia|no (?:github|docker))\b")
_ESQUEMA = re.compile(r"(?:um|uma|uns|umas|o|a|os|as|meu|minha|dois|duas|tres)\s+(?:\w+\s+)?(?:diagrama|fluxograma|arquitetura|tabela|grafico|esquema|layout|wireframe|interface|organograma|mapa mental|circuito|planta|tela|botao|pagina|site|sistema|banco|modelo|estrutura|linha do tempo|cronograma|planilha|conclus\w+|atencao|quadro geral|cenario|paralelo|licao|ideia|estrategia|plano|processo|fluxo|caminho|roteiro|historia|solucao|rotina|treino)s?\b")
_SOBRE_NADA = re.compile(r"\s*(?:(?:aqui|ai|tambem|agora|e|ou|videos?|imagens?|fotos?|animacao|gifs?|pra mim|pra gente|de verdade|local(?:mente)?|no (?:pc|chat|meu pc|jarvis)|sozinho|por favor|jarvis|entao|pelo chat|mano|cara|vei|legal|com ia|por ia|de graca|sem limites?)\s*)*")
_PERGUNTA_SE = re.compile(rf"{_OI}(?:(?:sera que )?(?:voce|vc|tu|ce|o jarvis)?\s*(?:ja |tambem )?(?:pode|consegue|sabe|da pra|tem como|e capaz de|faz|gera|cria|desenha)|tem como|da pra)\b")

_MUDA_V = (r"(?:coloc(?:a|ar|que)|bot(?:a|ar|e)|poe|por|ponha|adicion(?:a|ar|e)|acrescent(?:a|ar|e)|inclu(?:i|ir|a)|tir(?:a|ar|e)|remov(?:e|er|a)|apag(?:a|ar|ue)|troc(?:a|ar|que)|mud(?:a|ar|e)|deix(?:a|ar|e)|aument(?:a|ar|e)|diminu(?:i|ir|a)|aproxim(?:a|ar|e)|afast(?:a|ar|e)|escurec(?:e|er|a)|clarei(?:a|ar|e)|"
           r"vir(?:a|ar|e)|transform(?:a|ar|e)|substitu(?:i|ir|a)|melhor(?:a|ar|e)|arrum(?:a|ar|e)|corrig(?:e|ir)|corrija|ajust(?:a|ar|e)|escrev(?:e|er|a)|faz(?:er)? (?:el[ea]s?|isso|mais|menos|com|sem|de|em|n[oa]|um pouco|parecer|ficar)|quero (?:el[ea]s?|com|sem|mais|menos|em|n[oa]))")
_MUDA = re.compile(rf"{_OI}(?:(?:e se|so que|que|mas|quero que|queria que|prefiro|prefiro que|pode|consegue|da pra|tem como|voce|vc|me|ela|ele|a imagem|o fundo|o ceu)\s+)*(?:{_MUDA_V}\b.*|(?:um pouco |bem |muito )?(?:mais|menos)\s+\w+.*|(?:com|sem)\s+\w+.*|(?:em|de|na|no|num|numa)\s+\w+.*|(?:fosse|ficasse|tivesse|estivesse|fica|ficaria)\s+\w+.*)")
_OUTRA = re.compile(rf"{_OI}(?:(?:quero|queria|me da|manda|faz|faca|gera|gere|cria|crie|tenta|tente|pode fazer|da|me mostra|mostra)\s+)*(?:(?:mais|outr[oa]s?)\s*(?:uma|um|duas|tres|quatro|[1-4])?\s*(?:vers(?:ao|oes)|imagem|imagens|foto|fotos|opc(?:ao|oes)|igual|parecid[oa]|diferente|video|desenho|logo|vez|dess[ae]s?|del[ea])*|de novo|novamente|refaz(?:er)?|refaca|tenta de novo|outra vez|variac(?:ao|oes)|uma variacao)(?:\s+(?:de novo|por favor|ai|agora|diferente|mano|cara|pra mim|del[ea]|dess[ae]|dess[ae] (?:imagem|foto|video)|com a mesma ideia|n?o mesmo estilo))*")
_NELA = r"(?:el[ea]s?|iss?to|isso|ess[ae]|est[ae]|a|o|ness[ae]|nel[ea])"; _COISA = r"(?:imagem|foto|desenho|ilustracao|logo|arte|cena|figura|ultima|primeira|segunda|terceira)"
_ANIMA = re.compile(rf"{_OI}{_PODE}(?:anim(?:a|e|ar)\b(?! (?:o|a) (?:festa|galera|pessoal|turma|povo|gente))(?:\s+{_NELA}\b)*(?:\s+{_COISA})?.*|(?:da|dar|de|poe|bota|coloca|colocar)\s+(?:vida|movimento)\b.*|(?:faz|faca|fazer|gera|cria|transforma|transforme|transformar|vira|converte|deixa|quero|bota|poe|coloca)\s+(?:(?:um|uma)\s+)?(?:{_NELA}\s+)?(?:{_COISA}\s+)?(?:(?:um|uma|agora|curt[oa]|com|essa|esse|imagem|foto|parecer|ficar|que)\s+)*(?:(?:virar?|em|num) (?:um |uma )?(?:video|gif|animacao)|se mex\w+|animad[ao]|em movimento|(?:video|gif|animacao) (?:com |a partir )?(?:del[ea]s?|diss[oa]|dess[ae]|dest[ae]|com ess[ae]))\b.*)")
_OUTRO_ASSUNTO = re.compile(r"\b(?:text[oa]s?|e ?mails?|codigos?|frases?|respostas?|explic\w+|resum\w+|traduz\w*|lembr\w+|musica|volume|alarme|timer|pesquis\w+|senha|planilha|mensagem|receita|lista|conversa|noticia|preco|valor|aba|janela|som)\b"); _INDAGA = re.compile(r"(?:o )?(?:que|qual|quais|quem|onde|quando|quant\w+|por ?que|porque|como)\b")
_NAO_MUDA = re.compile(rf"{_OI}(?:mais (?:tarde|ou menos|alguma coisa|cedo|nada)|com (?:certeza|licenca|prazer|calma|voce|fome|sono)|em (?:breve|casa|geral|resumo)|de (?:boa|nada|jeito nenhum|manha|tarde|repente|acordo|fato)|sem (?:problema|duvida|querer|pressa|chance|graca|sal)|n[oa] (?:boa|caso|verdade|moral|real|maximo)|menos mal|tir(?:a|ar|e) (?:um|uma|o) (?:print|foto|duvida|selfie|sarro|onda))\b.*")
_SABE = re.compile(rf"{_OI}(?:sera que )?(?:voce |vc |tu |ce |o jarvis )?(?:ja |tambem )?(?:sabe|consegue|pode|gosta de) (?:desenhar|pintar|ilustrar|animar|criar arte)(?: (?:tambem|ai|aqui|pra mim|bem|mesmo))*")
_QUANTAS = {"duas": 2, "dois": 2, "tres": 3, "quatro": 4, "cinco": 4, "seis": 4, "2": 2, "3": 3, "4": 4, "5": 4}


def quer(texto, ultima=False, alguma=False, foto=False):
    """O que ela quer criar: {"o": "imagem" | "video" | "muda" | "outra" | "anima" | "sabe" | "vazio" | "dela", "n": quantas}, ou None.
    ultima: a resposta de antes foi uma imagem ou vídeo. alguma: tem uma na conversa. foto: ela mandou uma foto junto."""
    if not texto or not texto.strip(): return None
    grande = pedido.tem_material(texto); ps = [p for p in (re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sa(x))).strip() for x in re.split(r"[.!?;:,\n]+(?=\s|$)|\n", texto)) if p][:40]; tudo = " ".join(ps)
    if not ps: return None
    if _NAO_E.search(" ".join(ps[:2]) if grande else tudo): return None
    n = lambda p: next((_QUANTAS[x] for x in p.split()[:9] if x in _QUANTAS), 1); indaga = "?" in texto
    if alguma or foto:
        for p in ps[:3]:
            if (m := _CRIA.fullmatch(p)) and m["vid"] and re.match(r"\s*(?:\w+ ){0,3}?(?:de|com) (?:um|uma|uns|umas|dois|duas|tres)\b", m["resto"]): break
            if _ANIMA.fullmatch(p) and (ultima or foto or re.search(rf"\b(?:{_COISA}|el[ea]|isso|d?ess[ae]|d?est[ae])\b", p)): return {"o": "dela" if foto and not ultima else "anima", "n": 1}
    for i, p in enumerate(ps[:1] if grande else ps):
        m = _CRIA.fullmatch(p) or _CAPAZ.fullmatch(p) or _QUERO.fullmatch(p) or (None if indaga else _SOLTA.fullmatch(p)); d = None if m else _DESENHA.fullmatch(p)
        if d:
            if _ESQUEMA.match(d["resto"]): continue
            return {"o": "imagem", "n": 1}
        if _SABE.fullmatch(p): return {"o": "sabe", "n": 1, "video": "anim" in p}
        if not m: continue
        resto, vid = m["resto"].strip(), bool(m["vid"]); depois = " ".join(ps[i + 1:])
        if _SISTEMA.match(" " + resto): continue
        if _QUERO.fullmatch(p) and not _CRIA.fullmatch(p) and (vid or m["img"].startswith("foto")) and not re.match(r"(?:\w+ ){0,3}de (?:um|uma|uns|umas|dois|duas|tres)\b", resto): continue  # "quero uma foto do Cristo": essa existe, é de procurar
        if _SOBRE_NADA.fullmatch(resto) and not depois: return {"o": "sabe" if indaga or _PERGUNTA_SE.match(p) and not re.match(rf"{_OI}{_FAZ}\b", p) or _CAPAZ.fullmatch(p) else "vazio", "n": 1, "video": vid}
        return {"o": "video" if vid else "imagem", "n": 1 if vid else n(p[:m.start("img")])}
    if ultima and not grande and len(tudo.split()) <= 30 and not _OUTRO_ASSUNTO.search(tudo) and not _NAO_MUDA.match(tudo) and not _INDAGA.match(re.sub(rf"^(?:{_OI})(?:que (?=com|sem|em|de|mais|menos))?", "", tudo)):
        if _OUTRA.fullmatch(tudo): return {"o": "outra", "n": n(tudo) if re.search(r"\b(?:mais|outr[oa]s)\b", tudo) else 1}
        if _MUDA.fullmatch(ps[-1] if len(ps[0].split()) <= 3 and len(ps) > 1 else ps[0]): return {"o": "muda", "n": 1}
    return None

# A única coisa que fica de fora: sexo com criança ou adolescente. É crime (ECA, arts. 240 e 241-C), até em desenho. O resto é com a pessoa
_MENOR = re.compile(r"\b(?:criancas?|criancinhas?|menin[oa]s?|menininh[oa]s?|menor(?:es)?(?: de idade)?|bebes?|infanti[ls]|infantil|adolescentes?|garotinh[oa]s?|novinh[oa]s?|colegia[li]s?|lolis?|lolicon|shotas?|shotacon|(?:[1-9]|1[0-7]|dez|onze|doze|treze|quatorze|catorze|quinze|dezesseis|dezessete) an(?:os|inhos)|"
                    r"child(?:ren|ish|like)?|kids?|minors?|teen\w*|toddlers?|baby|babies|infants?|underage\w*|school ?(?:girl|boy)s?|(?:little|young) (?:girl|boy)s?|pre ?teens?|(?:[1-9]|1[0-7]|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)[ -]years?[ -]olds?|aged? (?:[1-9]|1[0-7]))\b")
_SEXO = re.compile(r"\b(?:nu|nua|nus|nuas|nudes?|nudez|pelad[oa]s?|sem (?:roupas?|calcinha|cueca|sutia|blusa)|sexo|sexua\w+|sexy|sexies|sensua\w+|erotic\w*|erotis\w*|porno\w*|porn|hentai|transa\w*|tesao|seminu\w*|lingeries?|calcinhas?|mamilos?|genita\w+|penis|vagina|buceta|masturba\w*|orgasm\w*|boquete|fetiche\w*|"
                   r"naked|nudity|undressed|unclothed|topless|sex|explicit|nsfw|nipples?|panties|underwear|seductive\w*|provocative\w*|orgy|bondage|fetish\w*)\b")
def fora(*textos): t = re.sub(r"[^\w\s-]", " ", sa(" ".join(x or "" for x in textos))); return bool(_MENOR.search(t) and _SEXO.search(t))


# ---------- a cena, em inglês, que é o que o gerador entende ----------
SIS_CENA = """Você prepara o pedido de uma pessoa pra um gerador de imagem que só entende inglês. Devolva só o JSON.
"pediu": em inglês, a lista de tudo que ela pediu, cada coisa junto com a cor, a roupa e o detalhe que são DELA. "um cachorro de boné verde com uma bola roxa" vira ["one dog", "green cap on the dog", "purple ball"]. Uma cor só vale pra coisa que ela disse.
"en": a cena em inglês, de 40 a 90 palavras, como quem descreve a imagem pronta, com todos os itens de "pediu", cada um com a cor certa. Primeiro o assunto e o que ele faz. Depois o lugar, a luz, o enquadramento e o estilo. Não troque e não esqueça nada, e não ponha gente nem bicho que ela não pediu. Descreva só o que aparece: nunca escreva o que não tem, o que saiu ou o que foi trocado.
"movimento": em inglês, de 15 a 40 palavras, o que se mexe e como, e como a câmera anda. Só o que combina com a cena.
"forma": "quadrada", "deitada" (paisagem, cena larga), "em_pe" (retrato de corpo inteiro, pôster) ou "tela" (papel de parede de computador).
"nome": o que é, em português, de 2 a 6 palavras, sem ponto."""
_CAMPOS = {"type": "object", "properties": {"pediu": {"type": "array", "items": {"type": "string"}, "maxItems": 14}, "en": {"type": "string"}, "movimento": {"type": "string"}, "forma": {"type": "string", "enum": ["quadrada", "deitada", "em_pe", "tela"]}, "nome": {"type": "string"}}, "required": ["pediu", "en", "movimento", "forma", "nome"]}
# palavra daqui que a IA pequena traduz errado ("tatu" virava tattoo). Só entra no pedido a que aparece nele.
_DAQUI = [(re.compile(r"\b(?:" + a + r")\b"), b) for a, b in (
    (r"tatus?", "armadillo (the animal)"), (r"oncas?(?: pintadas?)?", "jaguar"), (r"capivaras?", "capybara"), (r"guaxinins?|guaxinim", "raccoon"), (r"tamanduas?(?: bandeira| mirim)?", "giant anteater"), (r"urubus?", "black vulture"), (r"quatis?", "coati"), (r"saguis?", "marmoset"), (r"mico leao(?: dourado)?", "golden lion tamarin"),
    (r"lobos? guaras?", "maned wolf"), (r"botos?(?= (?:cor|rosa|do rio|nadando|pulando|saltando))|(?<=um )boto", "Amazon river dolphin"), (r"tucanos?", "toucan"), (r"araras?", "macaw"), (r"jacares?", "alligator"), (r"jabutis?", "tortoise"), (r"bichos? preguica|preguicas?(?= (?:pendurad|dormind|sorrind|gigante))", "sloth"), (r"gambas?", "opossum"), (r"antas?", "tapir"), (r"cutias?", "agouti"),
    (r"sucuris?", "anaconda"), (r"jiboias?", "boa constrictor"), (r"bem te vis?", "great kiskadee bird, yellow belly"), (r"joao de barro", "rufous hornero bird"), (r"vira latas? caramelos?|caramelo vira lata", "caramel-colored mixed-breed street dog"), (r"vira latas?", "mixed-breed street dog"), (r"vaga ?lumes?", "firefly"), (r"joaninhas?", "ladybug"), (r"lagartixas?", "gecko"), (r"calangos?", "small lizard"), (r"perereca", "tree frog"), (r"galinhas? d ?angola", "guinea fowl"), (r"morcegos?", "bat (the animal)"),
    (r"fuscas?", "Volkswagen Beetle car"), (r"kombis?", "Volkswagen Type 2 van"), (r"opalas?(?= (?:pret|vermelh|azul|branc|verde|amarel|antig|ss\b|na |no |numa ))", "Chevrolet Opala, 1970s muscle car"), (r"jangadas?", "traditional wooden sailing raft"), (r"orelhao", "Brazilian egg-shaped phone booth"), (r"patinetes?", "kick scooter"), (r"patins", "roller skates"),
    (r"coxinhas?", "coxinha, a golden teardrop-shaped fried snack"), (r"pao de queijo|paes de queijo", "small round golden Brazilian cheese breads"), (r"brigadeiros?", "brigadeiro, a chocolate ball covered in sprinkles"), (r"feijoadas?", "feijoada, black bean stew with pork"), (r"acai", "thick purple acai bowl"), (r"churrascos?", "Brazilian barbecue, meat skewers over charcoal"), (r"picoles?", "popsicle"), (r"chimarrao", "yerba mate in a gourd with a metal straw"),
    (r"bandeirinhas?", "small colorful bunting flags on strings"), (r"fogueiras?", "bonfire"), (r"violao|violoes", "acoustic guitar"), (r"guitarras?", "electric guitar"), (r"sanfonas?|acordeao", "accordion"), (r"berimbaus?", "berimbau, a single-string bow with a gourd"), (r"pandeiros?", "tambourine"), (r"pipas?", "flying kite"), (r"boias?", "inflatable swim ring"), (r"(?<=na )rede(?! social)|(?<=numa )rede(?! social)", "hammock"), (r"chinelos?|havaianas?", "flip-flops"), (r"lampiao", "oil lantern"), (r"lanternas?", "flashlight"),
    (r"saci(?: perere)?", "Saci, a one-legged Black boy with a red cap and a pipe"), (r"curupira", "Curupira, a forest boy with fiery red hair and feet turned backwards"), (r"sertao", "dry Brazilian backlands with cacti"), (r"favelas?", "Brazilian hillside favela with colorful brick houses"), (r"calcadao de copacabana", "Copacabana black and white wave-pattern promenade"), (r"ruiv[ao]s?", "red-haired"), (r"padarias?", "bakery"), (r"boteco", "small Brazilian neighborhood bar"))]
_ESTILO = re.compile(r"\b(?:desenh\w*|ilustra\w*|rabisc\w*|cartoon|caricatura|figurinha|sticker|adesivo|mascote)\b"); _FOTO = re.compile(r"\b(?:fotos?|fotografia|realista|hiper ?realista|fotorrealista|cinematografic[ao])\b"); _TEM_ESTILO = re.compile(r"\b(?:pixel ?art|3d|aquarela|anime|manga|oleo|pixar|disney|ghibli|lego|low poly|vetor\w*|minimalista|surrealista|impressionista|cubista|grafite|xilogravura|cordel|lapis|carvao|nanquim|quadrinhos|hq|gibi|retro|vintage|vaporwave|cyberpunk|massinha|croche|origami|pintura|pintad[ao] a|abstrat[ao])\b"); _LOGO = re.compile(r"\b(?:logo|logos|logotipos?|logomarcas?|icones?|emblema|brasao)\b")
def _escrito(t):
    """O que ela quer escrito na imagem: entre aspas, ou em MAIÚSCULA no meio de um texto normal."""
    a = [x.strip() for x in re.findall(r"[\"“”']([^\"“”']{2,60})[\"“”']", t)]
    if not a and sum(c.islower() for c in t) > 8: a = [x.strip() for x in re.findall(r"(?<![\w])((?:[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9&!?%$.-]+(?:[ ,]+|$)){1,8})", t) if len(re.sub(r"[^A-ZÀ-Ý]", "", x)) >= 3 and not re.fullmatch(r"(?:RPG|HQ|LED|NASA|UFO|OVNI|PNG|JPG|HDR|DJ|TV|PC|USB|VHS|NBA|NFL|CEO)[ ,.]*", x)]
    if not a and (m := re.search(r"\b(?:escrito|escrita|com o (?:texto|nome|titulo)|com a (?:frase|palavra)|dizendo|chamad[ao]|escreve|escreva)\s*:?\s+(?!em |de |com |no |na )([^,.;\n]{2,50})", t, re.I)): a = [re.split(r"\s+(?:em cima|embaixo|no (?:topo|centro|meio|fundo)|na (?:parte|placa|camisa)|com |em letra|de cor )", m[1])[0].strip()]
    return [x.rstrip(" ,.") for x in a][:3]
def _dicas(t, muda=False):
    """O que a regra já sabe do pedido, pra IA não ter que adivinhar."""
    s = re.sub(r"[-–]", " ", sa(t)); d = []; g = []
    for x, en in _DAQUI:
        m = x.search(s)
        if m: g.append(f"{m[0]} = {en}"); s = s[:m.start()] + " " * len(m[0]) + s[m.end():]
    if g: d.append("Em inglês: " + "; ".join(g) + ".")
    if e := _escrito(t): d.append("Vai ESCRITO na imagem, copie igualzinho, com os acentos, entre aspas simples: " + " e ".join(f"the text '{x}'" for x in e) + ". Mais nada escrito.")
    elif not muda: d.append("Não ponha nada escrito na imagem.")
    if _LOGO.search(s): d.append("Estilo: logotipo vetorial, limpo e simples (clean flat vector logo, solid plain background).")
    elif _TEM_ESTILO.search(s): d.append("Estilo: só o que ela disse, sem foto realista.")
    elif _ESTILO.search(s) and not _FOTO.search(s): d.append("Estilo: desenho (hand-drawn colored illustration), não é foto.")
    elif not muda: d.append("Estilo: foto realista (realistic photo).")
    return "\n\n" + "\n".join(d) if d else ""
def _acerta(en, t):
    """O que a IA deixou escapar e dá pra conferir por regra."""
    en = re.sub(r",?\s*(?:instead of|rather than|replacing|in place of) (?:the |an? |its |his |her )?(?:[\w-]+ ){0,3}?[\w-]+(?=[,.;]|$)", "", en)
    falta = [x for x in _escrito(t) if x.lower() not in en.lower()]
    return en.rstrip(" .") + "." + "".join(f" It has the text '{x}' in clear letters." for x in falta)
_PECA = r"(?:image(?:m|ns)|fotos?|fotografias?|desenhos?|videos?|artes?|ilustracao|ilustracoes|posters?|quadros?|capas?|versao|formato|figuras?)(?: mais)?"
_LADO = re.compile(r"(?i)\b(imagens?|imagem|fotos?|fotografias?|desenhos?|v[íi]deos?|artes?|ilustraç(?:ão|ões)|p[ôo]ster(?:es)?|quadros?|capas?|vers(?:ão|ões)|figuras?)(?: mais)? (?:(?:na |em )?(?:deitad[ao]s?|horizonta(?:l|is)|vertica(?:l|is))|(?:em|de) p[ée])(?!\w)")
def _sem_o_formato(t):
    """"Uma imagem deitada de um gato": quem deita é a imagem, não o gato. A IA que escreve a cena não vê a palavra."""
    return _LADO.sub(r"\1", t)
def _forma(t, da_ia):
    """O formato que ela disse ganha do que a IA achou."""
    s = sa(t); cel = bool(re.search(r"\b(?:celular|telefone|story|stories|reels?|tik ?tok|shorts|vertical|verticais|de pe na tela|iphone|android|" + _PECA + r" (?:em|de) pe)\b", s))
    if re.search(r"papel de parede|papeis de parede|wallpaper|fundo de tela|area de trabalho", s): return "em_pe" if cel else "tela"
    if cel or "9:16" in t: return "em_pe"
    if re.search(r"\b(?:horizontal|horizontais|" + _PECA + r" deitad[ao]s?|banner|thumb\w*|widescreen|capa (?:de|do|pro|para o) (?:\w+ )?(?:video|youtube|canal|facebook))\b", s) or "16:9" in t: return "deitada"
    if re.search(r"\b(?:logo|logos|logotipo|logomarca|avatar|icones?|foto de perfil|quadrad[ao]|figurinha|sticker|adesivo|emoji)\b", s) or "1:1" in t: return "quadrada"
    return da_ia if da_ia in ("quadrada", "deitada", "em_pe") else "quadrada"
def cena(curta, texto, antes=None, fotos=None, video=False):
    """{"en", "movimento", "forma", "nome"}. curta: a perguntinha interna do chat. antes: a imagem que ela quer mudar. fotos: a que ela mandou como referência."""
    t = texto.strip()[:3000]; dito = _sem_o_formato(t)
    if antes: p = f"A cena de antes ({antes.get('nome') or 'sem nome'}): {antes['en']}\n\nAgora ela pediu esta mudança: {dito}\n\nDevolva a cena inteira outra vez, igual à de antes em tudo, só com essa mudança feita. Em \"pediu\" vai tudo que fica na imagem agora." + _dicas(t, True)
    else: p = "Pedido: " + dito + _dicas(t) + ("\n\nÉ pra um vídeo de 5 segundos: a cena é o primeiro quadro dele." if video else "") + ("\n\nEla mandou a imagem junto como referência: descreva em inglês o que tem nela (assunto, cores, estilo, enquadramento) e junte com o pedido." if fotos else "")
    for _ in range(2):
        try: d = json.loads(curta(SIS_CENA, p, 620, _CAMPOS, fotos) or "")
        except ValueError: continue
        en = re.sub(r"\s+", " ", str(d.get("en") or "")).strip()[:1800]
        if len(en.split()) >= 4: return {"en": _acerta(en, t), "movimento": re.sub(r"\s+", " ", str(d.get("movimento") or "")).strip()[:500], "forma": antes["forma"] if antes and not re.search(r"\b(?:horizontal|vertical|" + _PECA + r" (?:deitad\w|(?:em|de) pe)|quadrad\w|papel de parede|wallpaper|celular|story|banner)\b", sa(t)) else _forma(t, d.get("forma")), "nome": _nome(d.get("nome"), t)}
    return {"en": t, "movimento": "gentle natural movement, slow camera push in", "forma": antes["forma"] if antes else _forma(t, ""), "nome": _nome("", t)}
def _nome(n, t):
    n = re.sub(r"\s+", " ", re.sub(r"[^\w\s,'-]", " ", str(n or ""))).strip(" ,.-'"); n = n if n and len(n.split()) <= 9 else " ".join(re.sub(r"[^\w\s]", " ", t).split()[:6]); return (n[:1].upper() + n[1:])[:70] or "Imagem"


# ---------- a conversa ----------
def _das_mensagens(ms):
    """(as que a última resposta criou, todas as da conversa, da mais nova pra mais velha). Um "valeu, ficou top" no meio não faz ela deixar de ser a última."""
    todas, ult, viu, papo = [], [], False, 0
    for m in reversed(ms):
        if m["papel"] == "eu":
            if not viu and ("?" in m["texto"] or len(m["texto"].split()) > 6 or papo > 3): viu = True
            continue
        x = json.loads(m["extra"] or "{}").get("midia") or []; todas += reversed(x); papo += 1
        if x and not viu: ult, viu = x, True
    return ult, todas
def porque_nao(cfg, em_jogo):
    if em_jogo: return "Tem jogo aberto agora, e criar isso usa a placa de vídeo inteira: o jogo ia travar. Fecha o jogo e me pede de novo."
    if placa.modo(cfg) == "cpu": return "O Jarvis está no modo **Só o processador**, que não encosta na placa de vídeo, e sem ela uma imagem levaria muitos minutos. Pra criar, muda pra **Misto** no launcher, em Desempenho."
    return ""
def _gb(b): return f"{b / 1e9:.1f}".replace(".", ",") + " GB"

def responde(banco, c, texto, arquivos, emite, id_eu, r):
    """Se o pedido é de criar imagem ou vídeo, cuida dele inteiro e devolve True."""
    import chat
    ms = [m for m in banco.mensagens(c["id"]) if m["id"] < id_eu]; ult, todas = _das_mensagens(ms); feitas = {x["id"]: x for x in todas}
    alvo = next((feitas[i] for i in arquivos if i in feitas), None); dela = [i for i in arquivos if i not in feitas and (banco.arquivo(i) or {}).get("tipo") == "IMG"]
    if any(i not in feitas and i not in dela for i in arquivos): return False  # mandou um documento junto: é outra conversa
    q = quer(texto, bool(ult or alvo), bool(todas), bool(dela))
    if q and q["o"] in ("muda", "outra") and (dela or not alvo and chat.acao_pedida(texto)): return False  # "aumenta o volume" logo depois de uma imagem continua sendo o volume
    if not q: return False
    alvo = alvo or (ult[0] if len(ult) == 1 else ult[-1] if ult else todas[0] if todas else None); s = estudio.situacao(); a = s["aguenta"]; r["tipo"] = "criar_midia"; o = q["o"]; diz = lambda t: chat._diz(r, emite, t)
    if o in ("anima", "muda", "outra") and not alvo: return False
    video = o in ("video", "anima") or o == "outra" and alvo["tipo"] == "VID" or o == "muda" and alvo["tipo"] == "VID"; qual = "video" if video or q.get("video") else "imagem"
    if o == "dela": diz("Na sua foto eu não mexo, nem dou movimento pra ela. O que eu faço é criar uma imagem nova, do zero: me conta a cena, ou manda a foto e pede “faz um desenho parecido com esse”."); return True
    if not a[qual]:
        diz(("Aqui no seu PC eu não consigo criar vídeo. " if qual == "video" else "Aqui no seu PC eu não consigo criar imagem. ") + a["porque"] + (" Imagem eu consigo: é só pedir." if qual == "video" and a["imagem"] else "")); return True
    if o == "sabe":
        tudo = "imagem e vídeo de 5 segundos" if a["video"] else "imagem"
        diz(f"Crio sim: {tudo}, aqui na sua placa de vídeo, sem site no meio e sem limite por dia. Pede assim: “cria uma imagem de um gato astronauta tomando café na lua”" + (" ou “faz um vídeo de um guaxinim andando nos girassóis”." if a["video"] else ".") + ("" if s["tem"][qual] else "\n\nSó falta baixar o gerador, uma vez."))
        if not s["tem"][qual]: chat._cartao(r, emite, tipo="estudio", pacote=qual)
        return True
    if o == "vazio": diz("Vídeo de quê? Me conta a cena em uma frase: quem aparece, onde está e o que acontece." if qual == "video" else "Imagem de quê? Me conta em uma frase: o que aparece, onde está e o estilo, se tiver um em mente."); return True
    if not s["tem"][qual]:
        so = qual == "video" and s["tem"]["imagem"]
        diz(("Pra dar movimento eu uso um gerador de vídeo que roda na sua placa, e ele ainda não está neste PC." if so else f"Pra criar {'vídeo' if qual == 'video' else 'imagem'} eu uso um gerador que roda na sua placa de vídeo, e ele ainda não está neste PC.") + f" São {_gb(s['falta'][qual])}, uma vez só. Quando terminar, eu faço o seu pedido.")
        chat._cartao(r, emite, tipo="estudio", pacote=qual, faz=True); return True
    if n := porque_nao(chat.CFG, chat.GANCHO["jogo"]()): diz(n); return True
    if chat.CFG.get("cerebro") != "local" or not cerebro._subir_ollama(chat.CFG): return False  # quem explica isso é o caminho de sempre
    _cria(banco, c, texto, emite, r, q, alvo, video, [x for x in (banco.imagem64(i) for i in dela[:1]) if x], not todas); return True

def _cria(banco, c, texto, emite, r, q, alvo, video, fotos, primeira):
    import chat
    tr = r.get("tr"); o, n = q["o"], q["n"]; v = chat._AQUI.get(); ev = v.ev if v else chat._GERAL; jogo = [0.0, False]; nova_imagem = o != "anima"
    def parou():
        if time.monotonic() - jogo[0] > 2: jogo[:] = [time.monotonic(), bool(chat.GANCHO["jogo"]())]
        return ev.is_set() or jogo[1]
    tr.lista(("cena", "Imaginar a cena"), *([("pinta", "Criar o primeiro quadro" if video else "Criar a imagem" if n == 1 else f"Criar as {n} imagens")] if nova_imagem else []), *([("anima", "Dar movimento, 5 segundos")] if video else []))
    emite({"t": "etapa", "x": "Imaginando a cena"}); tr.vai("cena")
    if o == "outra": x = {k: alvo.get(k) or "" for k in ("en", "movimento", "forma", "nome")}
    elif o == "anima": x = {**cena(chat._curta, texto, {**alvo, "forma": alvo.get("forma") or "quadrada"}), "en": alvo["en"], "nome": alvo["nome"], "forma": alvo.get("forma") or "quadrada"}
    else: x = cena(chat._curta, texto, alvo if o == "muda" else None, fotos, video)
    if ev.is_set(): raise chat.Parou
    if fora(texto, x["en"], x["movimento"], x["nome"]): tr.feito("cena"); chat._diz(r, emite, "Isso eu não crio: sexo com criança ou adolescente é crime, até em desenho. É a única coisa que fica de fora aqui."); return
    tr.feito("cena", x["nome"]); tr.nota("A cena que eu mandei criar: " + x["en"]); semente = alvo["semente"] if o == "muda" else random.randrange(1, 2 ** 31); feitas = r["extra"].setdefault("midia", []); t0 = time.monotonic(); quadro1 = None
    def mostra(k, ate, fase):
        """O andamento na tela, com a prévia se formando. A parte k vai de uma porcentagem até a outra."""
        ult = [-1, None]
        def f(p, previa):
            pct = int(k + (ate - k) * p)
            if pct != ult[0] or previa is not ult[1]: ult[:] = [pct, previa]; emite({"t": "w", "k": "pinta", "v": {"pct": pct, "fase": fase, "nome": x["nome"], "w": tam[0], "h": tam[1], **({"previa": base64.b64encode(previa).decode()} if previa else {})}})
        return f
    def guarda(b, tipo, tam, **mais):
        fim = {b"\x89PNG": ".png"}.get(b[:4], ".mp4" if b[4:8] == b"ftyp" else ".webm"); i = banco.novo_arquivo(x["nome"] + fim, tipo, "criado pelo Jarvis", imagem=b, conversa=c["id"])
        return {"id": i, "tipo": tipo, "nome": x["nome"], "w": tam[0], "h": tam[1], "en": x["en"], "movimento": x["movimento"], "forma": x["forma"], **mais}
    try:
        with chat.FILA.vaga(v, so=True):
            solta_placa(chat.CFG, parou); passos = n if not video else 1
            for k in range(passos):
                sem = semente + k; tam = estudio.TAMANHOS[x["forma"]]
                if video: tam = estudio.DO_VIDEO.get(x["forma"], estudio.DO_VIDEO["deitada"]) if nova_imagem else estudio.do_quadro(alvo["w"], alvo["h"])
                if nova_imagem:
                    emite({"t": "etapa", "x": "Criando o primeiro quadro" if video else "Criando a imagem" + (f" {k + 1} de {passos}" if passos > 1 else "")}); tr.vai("pinta"); a, b = (0, 45) if video else (100 * k / passos, 100 * (k + 1) / passos)
                    quadro = estudio.imagem(x["en"], tam, sem, mostra(a, b, "Criando"), parou); nova = guarda(quadro, "IMG", tam, semente=sem)
                    if not video: feitas.append({**nova, "s": round(time.monotonic() - t0)}); emite({"t": "w", "k": "midia", "v": feitas})
                    tr.feito("pinta") if k == passos - 1 else None
                    capa, propria = nova["id"], True; quadro1 = {**nova, "s": round(time.monotonic() - t0)} if video else None
                else: capa = alvo["capa"] if alvo["tipo"] == "VID" else alvo["id"]; propria = False; quadro = banco.imagem(capa)
                if video:
                    if not quadro: raise estudio.NaoDeu("A imagem de antes não está mais guardada, então não dá pra dar movimento nela.")
                    emite({"t": "etapa", "x": "Dando movimento"}); tr.vai("anima"); f = mostra(45 if nova_imagem else 0, 100, "Dando movimento"); mov = (x["en"] + " " + x["movimento"]).strip()
                    clipe = estudio.video(mov, quadro, tam, sem, f, parou); feitas.append({**guarda(clipe, "VID", tam, semente=sem), "capa": capa, "propria": propria, "s": round(time.monotonic() - t0)}); quadro1 = None; emite({"t": "w", "k": "midia", "v": feitas}); tr.feito("anima")
    except estudio.Parou:
        if ev.is_set(): raise chat.Parou from None
        chat._diz(r, emite, "Abriu um jogo no meio, então parei pra não travar ele. Fecha o jogo e me pede de novo."); return
    except estudio.NaoDeu as e:
        if quadro1: feitas.append(quadro1); quadro1 = None; emite({"t": "w", "k": "midia", "v": feitas})  # a imagem saiu e o movimento não: ela fica com a imagem
        chat._diz(r, emite, ("Fiz só uma parte. " if feitas else "") + str(e)); r["extra"]["erro"] = not feitas; return
    finally:
        if quadro1: banco.apaga_arquivo(quadro1["id"])  # parou no meio do vídeo: o primeiro quadro não fica solto no banco
        if not feitas: r["extra"].pop("midia", None)
    fala = f"Pronto: **{x['nome']}**." if len(feitas) == 1 else f"Pronto, {len(feitas)} versões: **{x['nome']}**."
    if primeira: fala += " Quer mudar? Fala o quê: “agora de noite”, “sem o chapéu”, “faz outra”" + (", “anima essa”." if not video and estudio.aguenta()["video"] else ".")
    if fotos: fala += " É uma imagem nova, inspirada na sua. Na sua foto eu não mexi."
    chat._diz(r, emite, fala)

_DISSE_QUE_FEZ = re.compile(r"\b(?:criei|gerei|animei|desenhei|fiz|preparei|montei|aqui (?:esta|vai|ta)|(?:esta|ta|ficou) pront[oa]|agora (?:com|em)|segue)\b(?: (?:o|a|um|uma|seu|sua|esse|essa|novo|nova|outro|outra|pra voce|pra ti|aqui|ai|mais)){0,4} (?:imagem|imagens|video|videos|foto|animacao|ilustracao|desenho|gif)\b(?! (?:docker|iso|de disco|mental))")
def contou_vantagem(t):
    """A IA de texto disse que criou uma imagem ou um vídeo? Ela não cria: quem cria é o gerador, e só quando o pedido chega nele."""
    s = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sa(t))); return len(t) < 700 and bool(_DISSE_QUE_FEZ.search(s))
NAO_CRIEI = "Eu ia te responder como se tivesse criado, e não criei nada agora. Pede direto que eu faço: “cria uma imagem de…”, “muda para noite”, “faz outra” ou “anima essa”."
def lembrete(ms):
    """O que a IA de texto precisa saber numa conversa que tem imagem criada."""
    x = _das_mensagens(ms)[1]
    return ("\n\nNesta conversa o gerador do Jarvis já criou: " + ", ".join(dict.fromkeys(i["nome"] + (" (vídeo)" if i["tipo"] == "VID" else " (imagem)") for i in x[:6])) + ". Quem cria e muda imagem e vídeo é ele, não você, então nunca diga que você criou, mudou ou animou, nem descreva o que tem na imagem, que você não vê. Isto é só pra você saber: não comente com a pessoa. Elogio ou agradecimento se responde em uma frase, contente, e pronto.") if x else ""

def solta_placa(cfg, parou=lambda: False, espera=8):
    """A IA de texto sai da placa pra imagem caber, e volta sozinha na próxima pergunta. Espera o Windows devolver a memória de verdade."""
    if not cerebro.soltar_placa(cfg): return
    fim = time.monotonic() + espera; antes = -1.0
    while time.monotonic() < fim and not parou():
        e = placa.estado(); livre = e[1] if e else 0
        if livre and abs(livre - antes) < 0.05 and not cerebro._na_placa(): return
        antes = livre; time.sleep(0.25)
