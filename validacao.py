"""A validação visual do Code: entender quando a pessoa pede, dizer pra IA o que está errado e como se conserta, e contar no fim só o que o navegador mediu.
Quem abre, tira print e mede é o olha_code.py. Aqui não tem opinião: o que não dá pra medir não vira defeito nem elogio."""
import re, unicodedata

def limpo(texto):
    """Minúsculo e sem acento, letra por letra: o tamanho não muda, e a pontuação fica (é ela que separa um pedido do outro)."""
    return "".join(c if c == "\n" or c.isascii() and c.isprintable() else " " for c in (unicodedata.normalize("NFD", x.lower())[:1] or " " for x in texto or ""))

# ---------- o que a pessoa pediu ----------
_ONDE = r"(?:sites?|paginas?|telas?|navegador|browser|loja|app|layout|leiaute|visual|design|aparencia|preview|previa|resultado|front|landing|interface|ui)"
_COMO = r"como (?:e que )?(?:ficou|ta|tá|esta|saiu|que ficou|que ta|aparece)"
_CONFERE = r"(?:valid|verific|confer|confir|chec|inspe|inspec|analis|avali|revis|vistori|examin|test|audit)\w*"
_PRINT = r"(?:prints?|printscreens?|print ?screens?|screenshots?|screen ?shots?|(?:foto|captura|imagem)s? (?:d[aeo] )?(?:tela|site|pagina|loja))"
_VISTORIA = [re.compile(x) for x in (
    rf"\b{_CONFERE}\b[^.!?\n]{{0,25}}\b(?:visual(?:mente)?|visu|aparencia|layout|leiaute|design|responsiv\w+|(?:no|pelo) (?:celular|cel|mobile|telefone)|interface)\b",
    rf"\b(?:visual|layout|aparencia|design)\b[^.!?\n]{{0,15}}\b(?:foi |ta |esta |ja )?{_CONFERE}\b",
    rf"\b(?:tir(?:a|ar|e|ou|aste|ando)|bat(?:e|er|a|eu)|fez|faz|faca|pega|pegou|mand(?:a|e|ou)|mostr(?:a|e|ou)|cad[ea]|vi|quero|com|tem|teve|pelo|n?o)\b(?: (?:um|uns|umas|uma|o|a|me|ai|la|ver))*\s+{_PRINT}\b", r"\bprint(?:a|ou|ar|e|ei|ando)\b(?! (?:n[oa] (?:console|terminal)|o (?:valor|resultado|texto|nome|numero|total)|a (?:variavel|lista|mensagem|saida)))",
    rf"\b(?:entrou|abriu|acessou|visitou|navegou|olhou|viu|conferiu|checou|testou|espiou|reparou)\b[^.!?\n]{{0,22}}\b(?:{_ONDE}|{_COMO})\b",
    rf"\b(?:d[aáeê]|de) uma? (?:olhada|olhadinha|conferida|checada|geral|espiada|analisada|revisada|passada)\b[^.!?\n]{{0,25}}\b(?:{_ONDE}|{_COMO})\b",
    rf"\b(?:olh[ae]r?|ve|ver|veja|confer[ei]r?|confira|chec[ae]r?|cheque|verifi(?:ca|que|car)|analis[ae]r?|inspecion[ae]r?|revis[ae]r?|avali[ae]r?|examin[ae]r?)\b[^.!?\n]{{0,20}}\b(?:{_COMO}|(?:o|a|n[oa]|d[oa]) (?:sites?|paginas?|telas?|loja|layout|visual|design|aparencia|interface|navegador))\b",
    r"\b(?:irregularidades?|defeitos?|imperfeic\w+|inconsistencias?|problemas?|erros?|bugs?|falhas?|detalhes?|coisas? (?:tort|errad|feia|estranh|quebrad|fora do lugar)\w*)\b[^.!?\n]{0,14}\b(?:visua(?:l|is)|de (?:layout|design|aparencia)|n[ao] (?:site|pagina|tela|layout|visual|design|aparencia))\b",
    r"\b(?:procur|ach|busc|cac|cat|list|apont|identific|analis|encontr|v)\w*\b[^.!?\n]{0,16}\b(?:irregularidades?|imperfeic\w+|inconsistencias?)\b",
    r"\b(?:ve|ver|veja|olha|confere|confira|checa|verifica|garante|certifica)\w*\b[^.!?\n]{0,12}\b(?:se|que)\b[^.!?\n]{0,25}\b(?:alinhad|tort|bonit|feio|feia|quebrad|cortad|desalinhad|responsiv|colad|grudad|legivel|certinh|no lugar)\w*",
    r"\b(?:ta|esta|ficou)\b[^.!?\n]{0,14}\b(?:alinhad|responsiv|certinh|no lugar)\w*[^.!?\n]{0,14}\?")]
# "validação visual nos campos" é formulário, "print no console" é código, "um botão que tira print" é coisa pra fazer
_NAO = re.compile(r"\b(?:valid\w+|mascara)\b[^.!?\n]{0,30}\b(?:d[oae]s?|n[oa]s?|em|pr[oa]s?|com|cada) (?:\w+ )?(?:campos?|formulari\w*|forms?|inputs?|cpf|cnpj|e-?mails?|senhas?|cep|telefone|celular|login|cadastro|cartao|dados|entradas?|token|json|schema)\b|\b(?:campos?|formulari\w*|inputs?|cpf|cnpj|email|senha|cep)\b[^.!?\n]{0,14}\bvalid\w+"
                  rf"|\b(?:botao|funcao|funcionalidade|recurso|opcao|atalho|comando|script|programa|menu)\b[^.!?\n]{{0,30}}\b{_PRINT}\b|\b(?:os|todos|cada) prints?\b|\bprints?\b[^.!?\n]{{0,12}}\b(?:d[oe]|n[oe]) (?:codigo|console|terminal|log|script|python|funcao)\b|\b(?:codigo|funcao|console|terminal)\b[^.!?\n]{{0,16}}\bprint")
_SO_OLHA = re.compile(r"\b(?:so|somente|apenas)\s+(?:me\s+)?(?:olh|ve\b|ver\b|veja|analis|confer|confir|diz|diga|fal|mostr|tir|list|avali|chec|apont|quero (?:ver|saber))\w*|\bsem (?:mexer|mudar|alterar|corrigir|consertar|arrumar|editar|tocar)\b|\bnao (?:mexe|mexa|mexer|mude|altere|altera|corrija|corrige|conserte|conserta|arrume|arruma|edite|edita|toque|toca)\b")
# "conserta o que achar" faz parte da validação; "coloca um rodapé" é outro pedido
_CONSERTA = re.compile(r"\b(?:consert|corrig|corrij|arrum|ajust|resolv|acert|melhor|conclu|termin|finaliz)\w*\b")
_OUTRO = re.compile(r"\b(?:cri[ae]r?|faz(?:er)?|faca|mud[ae]r?|troc(?:a|ar|que)|adicion[ae]r?|coloc(?:a|ar|que)|bot[ae]r?|poe|remov[ae]r?|apag(?:a|ar|ue)|renome\w+|refator\w+|implement\w+|atualiz[ae]r?|escrev[ae]r?|mont[ae]r?|deix[ae]r?|aument[ae]r?|diminu\w+|instal[ae]r?|traduz\w*|convert\w+|desenvolv\w+|invent[ae]r?|ger[ae]r?|constru\w+|inclu\w+|acrescent\w+)\b")
_CORTE = re.compile(r"[.!?;\n]+|,|\b(?:e|ai|dai|entao|depois)\b(?=\s+(?:\w+\s+){0,2}?(?:" + _CONFERE + r"|tir|entr|abr|olh|v[ei]|print|faz|faca|fac|d[ae]|mand|mostr)\w*)|\b(?:pos|apos|depois|quando|assim)\s+(?:que\s+)?(?:voce\s+|vc\s+|tu\s+)?(?:termin|acab|pront|finaliz|conclu|faz|fizer)\w*")

def pede(texto):
    """-> (tipo, o pedido sem essa parte). tipo: "" não pediu; "so" é só isso (abre, analisa e conserta); "olha" é só pra contar, sem mexer; "junto" veio no meio de outro pedido."""
    t = limpo(texto)
    if not _bate(t): return "", texto
    fica, i = [], 0
    for m in [*_CORTE.finditer(t), None]:
        a, b = i, m.start() if m else len(t); i = m.end() if m else b; x = t[a:b]
        if x.strip(" ,.") and not _bate(x) and not _RABO.fullmatch(x.strip()) and not _SOZINHO.fullmatch(x): fica.append((texto[a:b].strip(" ,"), x))
    if not any(_OUTRO.search(x) for _, x in fica): return ("olha" if _SO_OLHA.search(t) else "so"), texto
    return "junto", ", ".join(a for a, _ in fica)
_RABO = re.compile(r"(?:(?:(?:entr|abr|acess|vai|vá)\w* (?:la )?(?:no|na|o|a) (?:sites?|paginas?|navegador|loja)|e|ai|dai|depois|entao|tambem|tb|no fim|no final|por favor|pfv|pf|blz|ok|mano|cara|vei|jarvis|ele|voce|vc|tu)\b\s*)*")
_SOZINHO = re.compile(rf"\W*(?:(?:ai|depois|tudo|tambem|e|no fim|no final)\W+)*{_CONFERE}(?:\W+(?:tudo|ai|bem|direitinho|depois|no fim|no final|se (?:ta|esta|ficou) (?:tudo )?(?:certo|bom|ok)))*\W*")
def _bate(t): return not _NAO.search(t) and any(x.search(t) for x in _VISTORIA)

_FEIO = re.compile(r"\b(?:fei[oa]s?|feinh[oa]|horrive(?:l|is)|horroros[oa]|amador(?:a|es)?|sem graca|pai[ao]s?|zoad[oa]s?|zuad[oa]s?|tosc[oa]s?|breg[oa]s?|cafona|datad[oa]|mal ?feit[oa]|ridicul[oa]|patetic[oa]|tort[oa]s?|desalinhad[oa]s?|desproporciona(?:l|is)|espremid[oa]s?|apertad[oa]s?|colad[oa]s?|grudad[oa]s?|amontoad[oa]s?|embolad[oa]s?|baguncad[oa]s?|quadrad[oa]s?|cortad[oa]s?|cortando|vazando|sobrepost[oa]s?|estourad[oa]s?|sem espaco|espacamento|fora do lugar|sem estilo|cru|crua|(?:pequen|grand)\w+ demais|ilegive(?:l|is)|desorganizad[oa]s?|poluid[oa]s?)\b"
                   r"|\bnao (?:mud(?:ou|aram|a)|alter(?:ou|a)|melhorou|atualizou|apareceu) (?:nada|nadinha|porra nenhuma|merda nenhuma|quase nada|em nada|o visual|a tela|a pagina|o site)\b|\bnada (?:mudou|muda|mudo)\b|\b(?:ta|esta|ficou|continua|segue|permanece|ainda ta)\s+(?:(?:tudo|toda?|a|na|o|do|no)\s+)*(?:mesm[ao] (?:coisa|jeito|merda|bosta|cara)|igual(?:zinho)?)\b|\bcade (?:a|as|o)? ?(?:mudancas?|melhorias?|diferencas?)\b|\bnao (?:vi|vejo|notei|percebi) (?:nenhuma )?(?:diferenca|mudanca)\b"
                   rf"|\b(?:melhor|capric|embelez|moderniz|refin|estiliz)\w*\b[^.!?\n]{{0,18}}\b{_ONDE}\b|\b(?:melhor|capric|embelez|moderniz)\w*(?:\s+(?:isso|ai|tudo|mais|muito|vei|mano|cara|por favor))*\s*$|\bmais (?:bonit|modern|profissiona|elegante|estilos|clean|premium|chique|vivo|caprichad)\w*|\bd[ae] um (?:trato|talento|tapa|grau|up|jeito)\b|\b(?:redesign|redesenh|repagin)\w*"
                   r"|\b(?:nao|nem)\s+(?:parec\w+|sint\w+|vej\w+|lembr\w+|tem (?:a |nada )?(?:cara|jeito|pinta)|(?:ta|esta|ficou) com (?:a )?(?:cara|jeito))\b[^.!?\n]{0,45}\b(?:shad ?cn|site de verdade|profissiona(?:l|is)|loja de verdade|app de verdade|site serio)\b|\bcade (?:o |esse )?shad ?cn\b"
                   r"|\b(?:nao|nem|nada|longe de)\s+(?:(?:ta|esta|ficou|fica|achei|e|era|ser|estar|parece|muito|tao|nada|isso|o site|a pagina)\s+){0,4}(?:bonit[oa]s?|lind[oa]s?|profissiona(?:l|is)|modern[oa]s?|elegantes?|caprichad[oa]s?|apresentave(?:l|is))\b"
                   r"|\b(?:nao (?:gostei|curti|gosto|curto)|odiei|detestei|nao me agrad\w+)\b[^.!?\n]{0,24}\b(?:visual|layout|design|aparencia|cara|estilo|como (?:ficou|ta|esta)|jeito que (?:ficou|ta|esta)|resultado|tela|pagina|site)\b"
                   r"|\bparec\w+ (?:um |uma |ate )?(?:site|trabalho|coisa|pagina|projeto) d[eao]s? (?:19\d\d|20[01]\d|anos|escola|crianca|iniciante|faculdade|estagiario|amador)|\bcara de (?:amador|trabalho|escola|template|iniciante|velho|antigo)\b"
                   r"|\b(?:visual|layout|design|site|pagina|tela|aparencia)\b[^.!?\n]{0,16}\b(?:frac[oa]|fraquinh[oa]|pobre|simples demais|basic[oa] demais)\b|\b(?:frac[oa]|fraquinh[oa]|pobre)\b[^.!?\n]{0,12}\b(?:visual|layout|design|site|pagina|tela|aparencia)\b|^\W*(?:(?:isso|ai|cara|mano|ainda)\s+)*(?:ta|esta|ficou|achei)\s+(?:muito |bem |meio |tao |mt )?(?:pobre|simples|basico|fraco|fraquinho)(?: demais)?\W*$"
                   r"|\b(?:fique|ficar|ficasse|deixa|deixe|deixar)\b[^.!?\n]{0,20}\b(?:lind|bonit|modern|profissiona|elegante|impecavel|chique)\w*|\bvisual (?:mais |bem )?(?:limp|modern|bonit|lind|clean|profissiona)\w*")
_CODIGO = re.compile(r"\b(?:codigo|funcao|funcoes|variave(?:l|is)|classe|api|banco|query|backend|testes?|script|commit|readme|json)\b")
def visual(texto):
    """Reclamou da cara da página, ou de que nada mudou nela?"""
    t = limpo(texto); return bool(_FEIO.search(t)) and not _CODIGO.search(t)

AVISO = "\n\n(A validação visual quem faz sou eu, o sistema, quando você terminar: abro a página, tiro print no computador e no celular e te digo o que ficou errado. Isso NÃO é validação de formulário e NÃO é texto pra aparecer na página.)"

# ---------- o que a vistoria acha: como se conserta, e com que palavras a IA diria que consertou ----------
SOBRE = {
    "erro": ("ache a causa no código e conserte primeiro.", r"carreg|erro|funciona"),
    "vazia": ("ache por que nada aparece.", r"carreg|aparec"),
    "campo": ("no CSS que a página carrega, dê estilo de verdade a input, select e textarea: font: inherit, padding de uns 12px, border: 1px solid, border-radius de uns 10px, width: 100% dentro de formulário, e um :focus visível.", r"input|campo|quadrad|arredond|formular"),
    "botao": ("no CSS que a página carrega, dê estilo a esses botões: border: 0, border-radius, padding, cor de fundo da página e cursor: pointer.", r"bot(?:ao|oes)|button"),
    "letra": ("ponha font-family no body, com uma fonte sem serifa e system-ui de reserva.", r"font|letra|tipograf"),
    "semestilo": ("a página não carrega CSS nenhum: crie o arquivo de estilo e ligue ele na página.", r"estilo|css|visual|design"),
    "colado": ("ponha espaço entre eles: margin no campo, ou display: flex/grid com gap no pai.", r"espac|grudad|colad|gap|margin"),
    "rotulo": ("ponha o nome em cima do campo (label com display: block e margin-bottom de uns 6px), ou dê uns 10px entre os dois.", r"label|rotul|espac|formular"),
    "titulo": ("dê margin-top a esse título, uns 40px.", r"titulo|espac|margin"),
    "encosta": ("dê margin-top a esse bloco, uns 40px.", r"espac|margin|encost"),
    "fura": ("ele está mais largo que o espaço que tem: width: 100%, box-sizing: border-box e nada de margin-left ou margin-right.", r"alinhad|margin|bot(?:ao|oes)"),
    "vaza": ("deixe o botão crescer com o texto: width: 100%, height: auto, white-space: normal, ou mais largura pro cartão.", r"bot(?:ao|oes)|texto|vaz"),
    "metade": ("tire a grade de quem segura o título e o conteúdo: o título fica em cima, e o conteúdo embaixo ocupa a largura toda.", r"metade|buraco|vazi|espac|grade|grid"),
    "imagem": ("conserte o endereço da imagem ou troque por uma que existe.", r"image|foto"),
    "esticada": ("use object-fit: cover na imagem.", r"image|foto"),
    "semfoto": ("preencha a caixa de cada produto com o símbolo (emoji) que combina com ele, com font-size de uns 80px, no meio, em cima de um fundo em degradê. Ou uma imagem que existe na pasta, com <img>. Não invente endereço de imagem.", r"image|foto|icone|emoji"),
    "cortado": ("deixe a caixa crescer com o texto, ou quebre a linha.", r"cortad|texto"),
    "miudo": ("aumente a letra pra 13px ou mais.", r"letra|font|legiv"),
    "sobra": ("ache esse texto no código (html ou js) e troque por uma frase de verdade, que combine com o site.", r"texto|conteudo"),
    "preco": ("escreva o preço no jeito do Brasil, com toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'}), ou o texto já com o ponto: R$ 2.999,90.", r"preco|valor|moeda|r\$"),
    "virgula": ("escreva o preço no jeito do Brasil, com toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'}).", r"preco|valor|moeda|r\$"),
    "ano": ("ponha o ano de hoje, ou new Date().getFullYear().", r"rodape|ano|copyright"),
    "sozinho": ("no CSS do pai deles, se são 4, use grid-template-columns: repeat(2, minmax(0, 1fr)), com uma coluna só no celular em @media (max-width: 600px). Se é outro número, use display: flex, flex-wrap: wrap e justify-content: center, e nos filhos flex: 0 1 280px: a última linha fica no meio.", r"grid|grade|colun|card|cartao"),
    "viewport": ("ponha <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> no head.", r"responsiv|celular|mobile"),
    "dedo": ("dê min-height de 40px aos botões.", r"celular|mobile|toque|bot(?:ao|oes)"),
    "largo": ("tire a largura fixa. Se é uma grade de cartões, no pai deles use grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); se é uma linha, flex-wrap: wrap. Nada pode ter largura maior que a tela.", r"responsiv|celular|mobile|adapta"),
    "cor": ("troque a cor da letra ou a do fundo.", r"cor|contraste|legiv"),
    "apagado": ("deixe a letra mais forte.", r"cor|contraste|legiv"),
    "em cima": ("separe os dois: um não pode ficar por cima do outro.", r"sobrep|espac"),
    "abre": ("o carrinho tem que abrir na frente da pessoa, com tudo dele (título, itens, total e botão) dentro de UMA caixa só, com fundo sólido e padding: um painel com position: fixed; top: 0; right: 0; height: 100vh; width: 400px; z-index alto; display: flex; flex-direction: column.", r"carrinho|modal|sacola"),
    "preso": ("ponha um botão de fechar (✕) no alto da caixa do carrinho, que esconde ela, ou deixe o botão que abriu à vista.", r"fechar|carrinho|modal")}

def achados(v):
    """O que a vistoria estranhou, um por tipo, o mais grave na frente: [{"id", "t", "leve"}]"""
    saida = {}
    for t in (v or {}).get("telas", ()):
        for x in t["acha"]:
            if x["id"] not in saida: saida[x["id"]] = {**x, "t": x["t"] + ("" if t["nome"] == "Computador" or x["id"] == "abre" or "celular" in x["t"] else " (no celular)" if t["nome"] == "Celular" else " (com o carrinho aberto)")}
    return sorted(saida.values(), key=lambda x: (x["id"] not in ("erro", "vazia"), x["leve"]))
def nota(v): return sum(100 if x["id"] in ("erro", "vazia") else 30 if x["id"] == "largo" else 1 if x["leve"] else 10 for x in achados(v))  # quanto menor, melhor
def fala_de(x, pedido):
    """A pessoa reclamou disto com as palavras dela? Vai na frente."""
    return bool(re.search(SOBRE.get(x["id"], ("", r"\b\B"))[1], limpo(pedido)))
# as mesmas coisas, ditas pra quem mexe em Tailwind: em CSS solto elas brigariam com as classes da tela
_TW = {"titulo": "ponha mt-10 no className desse título.", "encosta": "ponha mt-10 no className desse bloco, ou gap-6 no pai dos dois.", "sozinho": "no className do pai deles, se são 4, use grid gap-6 sm:grid-cols-2 lg:grid-cols-4. Se é outro número, use flex flex-wrap justify-center gap-6.", "colado": "ponha espaço no className: grid gap-2 em volta do nome e do campo, e grid gap-5 no formulário.", "rotulo": "ponha grid gap-2 no className de quem segura o nome e o campo.", "fura": "ponha w-full no className dele, e tire ml- e mr-.", "largo": "tire a largura fixa do className (w-[400px], min-w-...) e use w-full com max-w-. Se é uma linha, flex-wrap.", "esticada": "ponha object-cover no className da imagem.", "miudo": "troque text-[10px] ou text-xs por text-sm.", "dedo": "ponha min-h-10 no className do botão.",
       "vaza": "o botão é estreito pro texto: ponha w-full h-auto whitespace-normal no className dele, ou dê mais largura pro cartão.", "metade": "tire a grade de quem segura o título e o conteúdo: o título fica em cima, e o conteúdo embaixo ocupa a largura toda. Formulário fica com mx-auto w-full max-w-xl."}
def pra_ia(xs, tw=False): return "\n".join(f"{i + 1}. {x['t']}\n   Como consertar: {tw and _TW.get(x['id']) or SOBRE[x['id']][0]}" if x["id"] in SOBRE else f"{i + 1}. {x['t']}" for i, x in enumerate(xs))
def iguais(a, b):
    """Os prints saíram idênticos? Aí nada mudou na tela, com certeza."""
    f = lambda v: [t["foto"] for t in (v or {}).get("telas", ()) if t["nome"] != "Carrinho aberto"]; return bool(f(a)) and f(a) == f(b)

# ---------- a base que faltava ----------
_CAMPO = "input:not([type=checkbox], [type=radio], [type=range], [type=color], [type=file], [type=submit], [type=button]), select, textarea"
def receita(xs, tom=None):
    """O CSS que conserta campo, botão e espaço sem depender da IA. Tudo em :where(), que perde pra qualquer estilo que a página já tenha: só preenche o que estava sem nada. "" se não é caso."""
    ids = {x["id"]: x for x in xs}; fundo, letra = tom if tom and len(tom) == 2 and all(re.fullmatch(r"rgb\(\d{1,3}, \d{1,3}, \d{1,3}\)", str(c)) for c in tom) else ("#2563eb", "#fff"); s = []
    if "campo" in ids: s += [f":where({_CAMPO}) {{ font: inherit; color: inherit; max-width: 100%; box-sizing: border-box; padding: 10px 14px; border: 1px solid color-mix(in srgb, currentColor 28%, transparent); border-radius: 10px; background: color-mix(in srgb, currentColor 4%, transparent); }}", f":where(input, select, textarea):focus-visible {{ outline: 2px solid {fundo}; outline-offset: 2px; }}"]
    if "botao" in ids: s.append(f":where(button, input[type=submit], input[type=button]) {{ font: inherit; padding: 10px 18px; border: 0; border-radius: 10px; background: {fundo}; color: {letra}; cursor: pointer; }}")
    if "colado" in ids or "rotulo" in ids: s += [f":where({_CAMPO}) {{ margin-block: 6px 14px; }}", ":where(label) { display: inline-block; margin-right: 10px; }", ":where(label) > :where(input, select, textarea) { margin-left: 10px; }", f":where(form) :where({_CAMPO}) {{ width: 100%; }}"]
    if "titulo" in ids and re.fullmatch(r"h[1-3](?:\.[\w-]+)?", ids["titulo"].get("sel") or ""): s.append(f":where({ids['titulo']['sel']}) {{ margin-top: 40px; }}")
    if "encosta" in ids and re.fullmatch(r"[a-z][a-z0-9]*(?:\.[\w-]+)?", ids["encosta"].get("sel") or ""): s.append(f"{ids['encosta']['sel']} {{ margin-top: 40px; }}")
    if "sozinho" in ids and re.fullmatch(r"[a-z][a-z0-9]*\.[\w-]+", ids["sozinho"].get("sel") or ""): s.append(f"@media (min-width: 1000px) {{ {ids['sozinho']['sel']} {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} }}")
    s = ["/* Base dos campos, botões e espaços que estavam sem estilo */", *s] if s else []; q, pe, escuro, existia = ids.get("abre", {}).get("caixa") or ("", 0, False, False)
    if re.fullmatch(r"[.#][A-Za-z][\w-]*", q):  # o carrinho: uma caixa só, na frente, com fundo, embaixo do botão que abre (que continua à vista pra fechar). Este precisa ganhar do que estava torto. Se a caixa já existia escondida, o display é da página: mexer nele deixaria ela aberta pra sempre
        s += ["/* O que abre na frente da página: uma caixa só, com fundo */", f"{q} {{ position: fixed; inset: {pe + 12}px 16px auto auto; z-index: 1000; {'' if existia else 'display: flex; flex-direction: column; align-items: stretch; justify-content: flex-start; gap: 14px; '}box-sizing: border-box; width: min(420px, calc(100vw - 32px)); height: auto; min-height: 0; max-height: calc(100vh - {pe + 28}px); margin: 0; padding: 24px; overflow: auto; transform: none; border-radius: 18px; background: {'#1b1b20' if escuro else '#fff'}; color: {'#f4f4f5' if escuro else '#1f2937'}; box-shadow: 0 24px 70px rgb(0 0 0 / 0.35); }}",
              f"{q} > * {{ flex: none; width: auto; min-width: 0; max-width: 100%; margin: {'0 0 14px' if existia else '0'}; }}", f"{q} :is(h1, h2, h3, h4) {{ color: inherit; -webkit-text-fill-color: currentColor; }}", f"@media (max-width: 600px) {{ {q} {{ inset: auto 16px 12px; width: auto; max-height: 75vh; }} }}"]
    return "\n".join(s) + "\n" if s else ""

_PT = ".toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })"
LE_DA_TELA = re.compile(r"(?:textContent|innerText|innerHTML)[^;\n]{0,80}(?:parseFloat|Number|replace)|(?:parseFloat|parseInt|Number)\([^;\n]{0,80}(?:textContent|innerText|innerHTML)")  # o código faz conta com o preço escrito na tela: mudar o jeito de escrever quebraria a conta
def troca_certa(linha, ids, ano):
    """Preço e ano numa linha do código: a troca é sempre a mesma, então não precisa da IA. Devolve a linha, igual se não é caso."""
    if ids & {"preco", "virgula"}:
        linha = re.sub(r"""\.toFixed\(2\)\.replace\((?:'\.'|"\."|/\\\./g?),\s*(?:','|",")\)""", lambda m: _PT, linha)
        if re.search(r"R\$", linha): linha = re.sub(r"\.toFixed\(2\)(?!\s*\.)", lambda m: _PT, linha)
        linha = re.sub(r"(R\$\s*)(\d{1,9})([.,])(\d\d)(?![\d.,]*\d)", lambda m: f"{m[1]}{int(m[2]):,}".replace(",", ".") + "," + m[4], linha)
    if "ano" in ids: linha = re.sub(r"(?i)((?:©|&copy;|copyright)\D{0,12})(20\d\d)(?!\s*[-–]\s*20)(?!\d)", lambda m: m[1] + str(ano) if int(m[2]) < ano else m[0], linha)
    return linha

# ---------- a conta no fim ----------
_GABOU = re.compile(r"\bvalida\w* visua|\b(?:abri|acessei|entrei|carregou|carrega|abre) [^.]{0,30}(?:sem erro|navegador|site|pagina)|\bprints?\b|\bscreenshot|\b(?:testei|verifiquei|conferi|validei|chequei|analisei)\b|\b(?:vou|preciso|deixa eu|irei) (?:agora )?(?:verificar|conferir|checar|olhar|ver|analisar)\b|\b(?:tudo|todos os elementos) (?:esta|estao|ta|tem|funciona)")
def sem_mentira(t, val):
    """Tira da fala da IA o que o navegador desmente, e o que ela diz que conferiu sem ter como. -> (texto, cortou?)"""
    fala = lambda xs: [re.compile(SOBRE[x["id"]][1]) for x in xs if x["id"] in SOBRE]; falta = fala(val["falta"]); tudo = fala(val["achou"]) + falta; cortou = False; saida = []
    def sai(x):  # do que eu medi, quem conta sou eu: ela falou antes do último print. Só fica a frase em que ela admite uma falta que continua lá
        if _GABOU.search(x): return True
        admite = re.search(r"\b(?:nao|falta|faltou|ainda|precisa)\b", x) and any(r.search(x) for r in falta); return not admite and any(r.search(x) for r in tudo)
    if val["igual"] or val.get("desfiz"): return "", bool(t.strip())  # nada mudou, ou voltei atrás do que ela fez: o que ela conta não vale mais
    for bloco in re.split(r"(```.*?```|\n)", t, flags=re.S):
        if bloco.startswith("```") or bloco == "\n" or not bloco.strip(): saida.append(bloco); continue
        fica = [f for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ú`*])", bloco) if not sai(limpo(f))]
        novo = " ".join(fica); cortou |= novo != bloco; saida.append(novo)
    t = "".join(saida)
    if cortou: t = re.sub(r"(?m)^([ \t]*)\d+[.)][ \t]+", r"\1- ", re.sub(r"(?m)^[ \t]*(?:\d+[.)]|[-*•])[ \t]*$\n?", "", t))  # sobrou o número do item, ou a conta pulou
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return re.sub(r"(?m)^[^\n]{0,60}:\s*\Z", "", t).strip(), cortou  # sobrou só o "O site agora tem:"

def _lista(xs): return "\n".join("- " + x["t"] for x in xs)
def onde(v):
    ns = [t["nome"] for t in (v or {}).get("telas", ())]; p = [x for x, n in (("no computador", "Computador"), ("no celular", "Celular"), ("com o carrinho aberto", "Carrinho aberto")) if n in ns]
    return ", ".join(p[:-1]) + (" e " if len(p) > 1 else "") + p[-1] if p else ""
def conta(val, so, antes, mexido):
    """O texto do que aconteceu, montado só com o que foi medido. antes: o que ele tinha feito no pedido anterior ("print", "abriu" ou "")."""
    n = sum(1 for _ in val["v"]["telas"]); s = []; achou, falta = val["achou"], val["falta"]; foi = [x for x in achou if x["id"] not in {y["id"] for y in falta}]
    if so:
        s.append({"print": "Sim, no pedido anterior eu já tinha tirado print. Olhei de novo agora:", "abriu": "Não do jeito certo: no pedido anterior eu abri a página e vi se carregava, mas não tirei print nem analisei o visual. Agora fiz:", "": "Ainda não tinha feito. Fiz agora:"}[antes] + f" abri a página {onde(val['v'])}, tirei {n} prints e medi o que aparece.")
    else: s.append(f"Abri a página {onde(val['v'])}, tirei {n} prints e medi o que aparece.")
    if val["igual"] and mexido: s.append("**Nada mudou na tela.** Mexi em " + ", ".join(f"`{x}`" for x in mexido[:4]) + ", mas o print de antes e o de depois saíram idênticos" + (": a página não carrega " + ", ".join(f"`{x}`" for x in val["fora"][:3]) if val["fora"] else "") + ".")
    if val["ligou"]: s.append("**Por que nada mudava:** a página não carregava " + " nem ".join(f"`{x}`" for x in val["ligou"]) + ", então mexer ali não aparecia. Liguei na página.")
    if not achou and not falta: s.append("Não achei nada torto, cortado, colado, ilegível nem com a cara padrão do navegador.")
    if foi: s.append("**Achei e consertei**\n" + _lista(foi))
    if falta: s.append(("**Achei isto" + ("" if val["so_olhou"] else " e ainda não consegui consertar") + "**\n" if so or foi or not mexido else "**Ainda está errado**\n") + _lista(falta))
    if val["so_olhou"] and falta: s.append("Não mexi em nada" + (", porque a permissão está em só planejar" if val["so_olhou"] == "plano" else ", como você pediu") + ". Se quiser, manda \"conserta\" que eu arrumo.")
    return "\n\n".join(s)
