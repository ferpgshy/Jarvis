"""Qual skill ajuda no que a pessoa está pedindo. Primeiro por regra, na hora, enquanto ela escreve; a IA deste PC só entra quando a regra não conhece o pedido,
e só escolhe dentro desta lista. O que a pessoa escreve não sai do PC: o catálogo só é aberto quando ela clica em ler ou em usar.
Cada skill daqui foi lida antes de entrar na lista: funciona sem programa nem conta de fora, e nenhuma auditoria do skills.sh reprovou."""
import json, re, time
import catalogo, skills
from cerebro import sem_acento as sa

# ---------- o que a pessoa está fazendo ----------
_FAZER = (r"cri(?:a|e|ar|ando|em)|faz(?:er|endo|ia|em)?|fa[cz]a(?:m|mos)?|refaz\w*|refaca|refac\w*|mont\w+|escrev\w+|reescrev\w+|redig\w+|desenh\w+|redesenh\w+|melhor(?:a|e|ar|ando|ada|ias?)|arrum\w+|ajeit\w+|ajust\w+|deix\w+|ger(?:a|e|ar)|prepar\w+"
          r"|organiz\w+|planej\w+|elabor\w+|constr\w+|desenvolv\w+|implement\w+|adicion\w+|acrescent\w+|inclu\w+|colo(?:ca|que|car|quei|co)|bot(?:a|e|ar)|poe|por|ponha|quero|queria|preciso|precisava|precisando|gostaria|ajud\w+|transform\w+|convert\w+"
          r"|revis\w+|corrig\w+|corrij\w+|consert\w+|resolv\w+|otimiz\w+|analis\w+|suger\w+|sugir\w+|mand(?:a|e)|bora|vamo|vamos|da um (?:jeito|trato|grau|tapa|up)|caprich\w+|embelez\w+|moderniz\w+|profissionaliz\w+|program\w+|codifi\w+|trein\w+|pratic\w+|simul\w+"
          r"|estud\w+|aprend\w+|pens(?:a|e|ar)|bola(?:r)?|invent(?:a|ar)|inici(?:a|ar)|comec(?:a|ar)|termin\w+|finaliz\w+|limp\w+|troc\w+|mud(?:a|e|ar)|alter\w+|aument\w+|aceler\w+|refator\w+|document(?:a|e|ar)|test(?:a|e|ar)|separ(?:a|e|ar)|divid\w+|tir(?:a|e|ar)"
          r"|anim(?:a|e|ar)|estiliz\w+|padroniz\w+|personaliz\w+|adapt\w+|calcul\w+|decor(?:a|ar)|memoriz\w+|escolh\w+|defin\w+|diz|me da|me de|tem como|da pra|dava pra|consegue|pode|poderia|falta(?:m|ndo)?|vou ter|tenho (?:um|uma)|conecta\w*|integra(?:r|do|ndo)?|liga(?:r)?|sobe|subir|publica\w*|fala|passa|lanc\w+|vend(?:a|e|er)")
_QUEIXA = r"\b(?:ta|tao|esta|estao|ficou|ficaram|anda|achei) (?:tudo |muito |meio |bem |mto |super |todo |toda )*(?:lent\w+|pesad\w+|travando|fei[oa]s?|tort[oa]s?|desalinhad\w+|bagunc\w+|apagad\w+|sem graca|amador\w*|gener\w+)\b"  # reclamar também é pedir
_SO_O_NOME = r"^(?:(?:e|cara|mano|jarvis|entao|oi|ei|opa|ai) )*(?:um |uma |uns |umas |o |a )?(?:cardapio|roteiro|itinerario|ideias?|curriculo|carta|treino|legendas?|posts?|slogans?|plano|cronograma|planilha|anuncio|apresentacao|slides|titulos?|textos?|checklist)\b"  # "cardápio da semana", sem verbo
_PEDE = re.compile(r"\b(?:" + _FAZER + r")\b|" + _QUEIXA + "|" + _SO_O_NOME)
_FATO = re.compile(r"^(?:(?:e|mas|jarvis|cara|mano|entao|oi|ola|ei|me (?:diz|fala|conta))\s+)*(?:quem|quando|onde|quant[oa]s?|qual|quais|o que (?:e|eh|sao|significa|foi|era|quer dizer)|que (?:dia|horas?)|por ?que|pra que serve|para que serve|existe|e verdade|sabe (?:quem|quando|onde|o que)|voce (?:conhece|sabe|gosta))\b")
_COMO_FAZ = re.compile(r"\b(?:como (?:que )?(?:eu |a gente |se |posso |devo |da pra )*(?:fac\w+|faz\w*|cri\w+|mont\w+|escrev\w+|deix\w+|melhor\w+|comec\w+|arrum\w+|coloc\w+|consig\w+)|(?:qual (?:e )?(?:o|a) )?melhor (?:jeito|forma|maneira) de|que (?:post|texto|legenda|titulo)s? (?:eu )?(?:faco|escrevo|coloco|posto))\b")
_DO_WEB = r"\b(?:sites?|paginas?|landing|html|css|tailwind|react|vite|next|javascript|js|jsx|componentes?|botao|botoes|menu|header|front ?end|layout|interface|telas?|loja virtual|e ?commerce|blog|web|app|dashboard|modal)\b"
_CODIGO = r"\b(?:codigos?|scripts?|programa|python|javascript|typescript|js|java|php|sql|html|css|react|node|funcao|funcoes|api|sites?|paginas?|app|aplicativo|terminal|console|build|npm|servidor|banco de dados|componente|deploy|git)\b"

# (id, nome, vale: "code" | "chat" | "os dois", o que ela está fazendo, skills da melhor pra pior, e o que mais precisa bater)
_L = [
    ("jogo3d", "fazer um jogo ou cena em 3D", "os dois", r"\bthree ?js\b|\bwebgl\b|\b(?:cena|jogo|joguinho|game|visual|mundo|carro|objeto|modelo|globo|planeta)s? (?:em |no )?3 ?d\b|\b3 ?d (?:no (?:site|navegador)|interativ\w+)", ("cloudai-x/threejs-skills/threejs-fundamentals",), {}),
    ("jogo", "fazer um jogo pro navegador", "os dois", r"\b(?:jogo|jogos|joguinho|games?|gamezinho|minigame)\b|\b(?:cobrinha|snake|tetris|flappy|pac ?man|space invaders|campo minado|jogo da velha|breakout|quebra blocos|pong)\b",
        ("github/awesome-copilot/game-engine",), {"com": r"\b(?:cri(?:a|e|ar|ando)|faz|faca|fazer|fazendo|mont\w+|program\w+|desenvolv\w+|constr\w+|codifi\w+|gera|refaz|quero (?:um|uma))\b", "sem": r"\b(?:jogar|recomend\w+|indic\w+|baixar|comprar|abr[ea]|abrir|roda(?:r)? (?:no|na) (?:meu|minha)|fps|lista de jogos|loja de jogos|site de jogos|resenha|review|analise)\b"}),
    ("checkout", "montar formulário, checkout ou pagamento", "os dois", r"\bcheck ?out\b|\b(?:finaliza\w*|fecha\w*|conclu\w+) (?:a |da |de |o |do )?(?:compra|pedido)|\b(?:tela|pagina|etapa|parte|fluxo|area) (?:de|do) (?:pagamento|pedido|compra|entrega)\b|\bformularios?\b|\bform (?:de|do|da|pra)\b|\bcampos? (?:de|do|da) (?:endereco|cartao|entrega|contato|cep|formulario)\b|\bnewsletter\b",
        ("coreyhaines31/marketingskills/form-cro",), {"chat": _DO_WEB + r"|\bcheck ?out\b"}),
    ("seo", "fazer o site aparecer no Google", "os dois", r"\bseo\b|\bmeta ?tags?\b|\bmeta descriptions?\b|\bsite ?map\b|\brobots ?txt\b|\brich snippets?\b|\bdados estruturados\b|\bopen graph\b|\b(?:aparec\w+|ranque\w+|posicion\w+|subir|achar?|encontr\w+|indexa\w*|bem|melhor|primeir\w+)\b.{0,30}\b(?:no|pelo|do) google\b|\bgoogle (?:achar?|encontr\w+|indexa\w*|mostr\w+)\b", ("affaan-m/ecc/seo",), {}),
    ("acessibilidade", "deixar a página acessível", "os dois", r"\bacessibilidade\b|\bacessive(?:l|is)\b|\bleitor(?:es)? de tela\b|\bwcag\b|\baria(?: label)?\b|\bnave\w+ (?:so )?(?:com |pelo |por |usando )?(?:o )?teclado\b|\bdaltonic\w+\b|\b(?:cego|cegos|deficien\w+ visua\w+)\b", ("ibelick/ui-skills/fixing-accessibility",), {"chat": _DO_WEB}),
    ("animacao", "animar a interface", "os dois", r"\banima(?:cao|coes|r|da|do|das|dos|de|e|)\b|\btransic(?:ao|oes)\b|\bmicro ?interac\w+\b|\befeitos?\b.{0,25}\b(?:hover|scroll|rolar|rolagem|passar o mouse|entrada|clique|clicar|surgir|aparecer)\b|\bhover\b|\bparallax\b|\bframer(?: motion)?\b|\bfade\b|\bdeslizar?\b.{0,20}\b(?:suave|entrar|aparecer)\b", ("emilkowalski/skills/emil-design-eng",), {"chat": _DO_WEB}),
    ("tema", "criar o tema e os componentes no Tailwind", "os dois", r"\bdesign ?system\b|\bdesign tokens?\b|\btokens? (?:de|do|da)\b|\btema (?:claro|escuro|do site|da loja|do projeto|padrao)\b|\bmodo (?:escuro|claro|noturno|dark)\b|\bdark ?mode\b|\bpadroniz\w+ (?:os |as |todos os |todas as )?(?:componentes|estilos|cores|botoes|espac\w+|fontes)\b|\btailwind\b", ("wshobson/agents/tailwind-design-system",), {"pilha": "tailwind"}),
    ("cores", "escolher e acertar as cores", "os dois", r"\bpaletas?\b|\besquema de cor\w*\b|\b(?:as |das |nas )?cores\b|\bcor (?:principal|primaria|do site|da loja|da marca|de destaque|do botao|do fundo|de fundo)\b|\bdegrad[ea]s?\b|\bgradientes?\b|\bcontraste\b|\bmodo (?:escuro|claro|noturno)\b|\bdark ?mode\b", ("jakubkrehel/skills/better-colors",), {"chat": _DO_WEB}),
    ("responsivo", "acertar o layout e o celular", "os dois", r"\bresponsiv\w+\b|\b(?:no|pro|para o|pelo|em|versao) (?:celular|mobile|telefone|tablet)\b|\btelas? (?:pequenas?|menor(?:es)?|grandes?)\b|\b(?:alinh\w+|desalinhad\w+|espacament\w+|margem|margens|sobrepost\w+|encavalad\w+|apertad\w+|estourand\w+|vazand\w+|cortad[oa])\b", ("jakubkrehel/skills/better-layout",), {"chat": _DO_WEB}),
    ("testes", "escrever os testes", "os dois", r"\btestes (?:que faltam|automatizad\w+|unitari\w+|de integracao|pr[ao]|para|d[oae]s?|n[oa]s?|em|com)\b|\b(?:os|uns|mais|alguns|sem|faltam?|escrev\w+|cri\w+|faz\w*|faca|adicion\w+|ger\w+) testes?\b|\bteste (?:unitario|automatizado|de integracao)\b|\bcobertura (?:de|dos) testes?\b|\b(?:jest|vitest|cypress|playwright|testing library|e2e)\b",
        ("wshobson/agents/javascript-testing-patterns",), {"chat": r"\b(?:unitari\w+|automatizad\w+|codigo|javascript|typescript|js|react|node|jest|vitest|cypress|playwright|componentes?|funcao|funcoes)\b", "nao_pilha": "python", "sem": r"\bpython|pytest\b"}),
    ("erro", "achar e consertar um erro", "os dois", r"\b(?:arrum|consert|corrig|corrij|resolv|ajeit)\w* .{0,45}\bque (?:nao|parou de) \w+|\b(?:sa[iu]\w*|ta|tao|esta|estao|fic\w+|vem|vindo|veio|aparec\w+|calcul\w+|som\w+|mostr\w+) (?:tudo |todo |sempre |o \w+ )?errad[oa]s?\b|\bem branco\b|\b(?:erros?|bugs?|bugad\w+|bugou|quebr(?:ou|ado|ada|ando)|crash\w*|crashou|exception|undefined|traceback|stack ?trace)\b|\bnao (?:ta |esta |estao |tao )?(?:funcion\w+|abr\w+|carreg\w+|rod(?:a|ou|ando)|aparec\w+|compil\w+|salv\w+|atualiz\w+|respond\w+|conect\w+|clic\w+|acontece nada|mostr\w+)\b|\b(?:parou|para) de (?:funcionar|carregar|rodar|abrir|aparecer)\b|\btela (?:branca|preta|em branco|toda branca)\b|\b(?:fica|ta|esta|ficou|ficando) (?:tudo |toda |em )?branc[oa]\b|\bdeu (?:ruim|pau|erro)\b|\b(?:ta|esta) (?:dando|com) (?:erro|problema|pau|falha)\b|\bfalh(?:a|ou|ando)\b",
        ("obra/superpowers/systematic-debugging",), {"chat": _CODIGO, "pergunta": True, "sem": r"\b(?:tratamento de erros?|pagina de erro|mensage\w+ de erro|tela de erro|erro 404)\b"}),
    ("refatorar", "organizar o código sem mudar o que ele faz", "os dois", r"\brefator\w+\b|\brefactor\w*\b|\b(?:limp\w+|organiz\w+|arrum\w+|melhor\w+|simplific\w+|enxug\w+) (?:o |esse |este |meu |todo o |um pouco o )?(?:codigo|projeto|arquivos?)\b|\bcodigo (?:mais |muito |todo |ta |esta |ficou )*(?:bagunc\w+|duplicad\w+|repetid\w+|enorme|gigante|suj\w+|limpo|organizad\w+|legivel|confus\w+)\b|\b(?:tir\w+|elimin\w+|remov\w+) (?:o |os |as )?(?:codigos? )?(?:duplicad\w+|repetid\w+|repetic\w+|codigo morto)\b|\b(?:separ\w+|divid\w+|quebr(?:a|ar|e)) .{0,30}\b(?:em|nos?) (?:varios |menores |outros |mais )?(?:componentes?|arquivos?|funcoes|modulos?)\b|\barquivo (?:gigante|enorme|muito grande)\b|\bboas praticas\b",
        ("github/awesome-copilot/refactor",), {"chat": _CODIGO}),
    ("banco", "modelar e acelerar o banco de dados", "os dois", r"\bbanco de dados\b|\bpostgres\w*\b|\bsupabase\b|\bsql\b|\bmigrations?\b|\btabelas? (?:no|do|de|pro) (?:banco|usuarios|produtos|pedidos|clientes)\b|\bquer(?:y|ies)\b|\bconsultas? (?:lentas?|sql|no banco|ao banco)\b|\bprisma\b|\bdrizzle\b", ("supabase/agent-skills/supabase-postgres-best-practices",), {"sem": r"\b(?:mongo\w*|firebase|firestore|mysql|sqlite|sql ?server|oracle|access)\b"}),
    ("backend", "montar a API e o servidor", "os dois", r"\bapis?\b|\bend ?points?\b|\bback ?end\b|\brotas? (?:de|do|da|pra|para|que|no|na|nova|post|get|http)\b|\bexpress\b|\bfastify\b|\bweb ?hooks?\b|\bmiddlewares?\b|\bjwt\b|\bautentica\w+\b|\bservidor (?:node|web|http|em node|do site|da loja|pra|para)\b|\bcrud\b", ("wshobson/agents/nodejs-backend-patterns",), {"nao_pilha": "python", "sem": r"\b(?:python|flask|django|fastapi|php|laravel|java|spring|c#|chave d[ao] api|api key)\b", "chat": _CODIGO + r"|\bback ?end\b|\bend ?points?\b"}),
    ("react", "deixar o React rápido e bem feito", "os dois", r"\breact\b|\bnext ?js\b|\buse(?:effect|state|memo|callback|ref|context)\b|\bhooks?\b|\bre ?render\w*\b|\b(?:lento|lenta|lentidao|travando|pesad[oa]|performance|desempenho|otimiz\w+)\b|\bcarreg\w+ (?:mais )?(?:rapido|devagar|lento)\b|\bcomponentes?\b", ("vercel-labs/agent-skills/vercel-react-best-practices",), {"pilha": "react", "chat": r"\b(?:react|next ?js|use(?:effect|state|memo|callback|ref|context)|hooks?)\b"}),
    ("readme", "escrever o README", "os dois", r"\bread ?me\b|\bdocument\w+ (?:o |do |esse |deste |desse |meu )?(?:projeto|repositorio|codigo)\b", ("github/awesome-copilot/create-readme",), {}),
    ("texto", "escrever o texto que vende", "os dois", r"\bcopy(?:writing)?\b|\bheadlines?\b|\bslogans?\b|\bcta\b|\bchamada(?:s)? (?:pr[ao]|para|d[oae]|que|principal|de venda)\b|\b(?:textos?|titulos?|frases?|descric(?:ao|oes)|subtitulos?)\b.{0,40}\b(?:site|pagina|landing|loja|produtos?|vend\w+|botao|botoes|home|banner|hero|sobre nos|convenc\w+|persuasiv\w+)\b",
        ("coreyhaines31/marketingskills/copywriting",), {"sem": r"\b(?:tcc|redacao|artigo cientifico|erro de portugues)\b"}),
    ("tela", "criar ou embelezar a página", "os dois", r"\b(?:sites?|landing(?: ?page)?|paginas?|telas?|home(?: ?page)?|layout|interface|front ?end|vitrine|hero|header|cabecalho|navbar|menu|sidebar|rodape|footer|banners?|cards?|cartoes de produto|secao|secoes|design|visual|botao|botoes|dashboard|painel|portfolio|galeria|carrossel|loja|lojinha|e ?commerce|catalogo|ui|ux|aparencia|html|css|estilo|estilos|fontes?|tipografia|icones?|modal|sac?ola|carrinho|produtos?)\b|\bmais (?:bonit\w+|modern\w+|elegante|profissional|clean|estilos\w+|caprichad\w+)\b|\b(?:ta|esta|ficou|achei) (?:muito |bem |meio )?(?:fei[oa]|pobre|sem graca|amador\w*|generic\w+|simples demais)\b|\bcara de (?:profissional|loja|site|marca|ia|template)\b",
        ("anthropics/skills/frontend-design",), {"chat": r"\b(?:sites?|landing|html|css|front ?end|loja virtual|e ?commerce|home ?page|pagina (?:web|da internet|de vendas?|inicial|pessoal)|dashboard|web ?app|portfolio (?:online|web|na internet))\b", "sem": r"\b(?:abr[ea]|abrir|entra(?:r)? n[oa]|acess(?:a|ar)|pesquis\w+|procur\w+|resum\w+|traduz\w*|tela (?:do|de) (?:pc|computador|bloqueio|celular)|em que site|preco|quanto custa)\b"}),
    # ---------- só no chat ----------
    ("vaga", "adaptar o currículo pra uma vaga", "chat", r"\b(?:curriculo|curriculum|cv)\b.{0,60}\bvagas?\b|\bvagas?\b.{0,60}\b(?:curriculo|curriculum|cv)\b", ("paramchoudhary/resumeskills/resume-tailor",), {"sem": r"\bcarta\b"}),
    ("carta", "escrever a carta de apresentação", "chat", r"\bcarta (?:de )?(?:apresentacao|motivacao|candidatura)\b|\bcover letter\b|\bcarta (?:pra|para|de) (?:a |uma |essa |esta )?(?:vaga|emprego|empresa)\b", ("paramchoudhary/resumeskills/cover-letter-generator",), {}),
    ("curriculo", "fazer ou melhorar o currículo", "chat", r"\bcurriculos?\b|\bcurriculum\b|\bcv\b|\bats\b", ("paramchoudhary/resumeskills/resume-ats-optimizer",), {"sem": r"\bcurriculo (?:escolar|lattes)\b"}),
    ("entrevista", "se preparar pra entrevista de emprego", "chat", r"\bentrevistas?\b", ("paramchoudhary/resumeskills/interview-prep-generator",), {"com": r"\b(?:prepar\w+|simul\w+|trein\w+|pratic\w+|ensai\w+|perguntas?|respond\w+|dicas?|vou ter|tenho|emprego|estagio|vaga|trabalho|rh|recrutador\w*|amanha|ajud\w+|passar)\b", "sem": r"\b(?:entrevista d[oa] (?:presidente|jogador|ator|atriz|cantor|cantora)|podcast|jornal\w*|assist\w+)\b"}),
    ("apresentacao", "montar a apresentação", "chat", r"\bapresentac(?:ao|oes)\b|\bslides?\b|\bpower ?point\b|\bpptx?\b|\bpitch(?: deck)?\b|\bseminario\b", ("jwynia/agent-skills/presentation-design",), {"sem": r"\bcarta de apresentacao\b|\babr[ei]\w*\b"}),
    ("planilha", "resolver a planilha", "chat", r"\bplanilhas?\b|\bexcel\b|\bgoogle sheets\b|\bprocv\b|\bprocx\b|\bvlookup\b|\bsomases?\b|\btabela dinamica\b|\bformulas? (?:que|pra|para|do|no|de) (?:excel|planilha|soma\w*|calcul\w*|cont\w*)\b", ("composio-community/awesome-codex-skills/spreadsheet-formula-helper",), {"sem": r"\babr(?:a|e|ir) (?:o |a |meu |minha )?(?:excel|planilha)\b"}),
    ("treino", "montar o treino", "chat", r"\btreinos?\b|\bficha de (?:treino|academia|musculacao)\b|\b(?:rotina|serie|plano) de (?:exercicios?|academia|musculacao|corrida)\b|\bhipertrofia\b|\btreinar (?:em casa|perna|pernas|peito|costas|braco|gluteo|ombro|na academia)\b|\bcomecar (?:na |a )?(?:academia|correr|malhar)\b", ("tatat/agents-playground/fitness-coach",), {"sem": r"\btreinos? (?:do|da) (?:flamengo|corinthians|palmeiras|sao paulo|selecao|time|barcelona|real)\b|\btreinar (?:uma |a )?(?:ia|rede neural|modelo)\b"}),
    ("cardapio", "montar o cardápio", "chat", r"\bcardapios?\b|\bmarmitas?\b|\bplano alimentar\b|\bmenu (?:da|pra|para) (?:a )?semana\b|\b(?:almocos?|jantar(?:es)?|refeic(?:ao|oes)|comidas?) (?:da|pra|para) (?:a )?(?:semana|toda)\b", ("lyndonkl/claude/chef-assistant",), {"sem": r"\bcardapio (?:do|da) (?:mc ?donalds?|restaurante|burger king|outback|bar)\b"}),
    ("anuncio", "criar o anúncio", "chat", r"\banuncios?\b|\bcriativos? (?:pr[ao]|para|de)\b|\b(?:meta|facebook|google|instagram|tiktok) ads\b|\btrafego pago\b|\bcampanha (?:paga|de anuncios?|no (?:instagram|google|facebook|tiktok))\b", ("coreyhaines31/marketingskills/ad-creative",), {"sem": r"\b(?:bloque\w+|pular|tirar|sem) (?:os |o )?anuncios?\b|\banuncios? d[oa] (?:apple|governo|google|sony|nintendo|rockstar)\b"}),
    ("conteudo", "planejar o conteúdo", "chat", r"\bcalendario (?:editorial|de (?:conteudos?|posts?|postage\w+))\b|\b(?:estrategia|plano|planejamento|linha|cronograma) (?:de |editorial)(?:conteudos?|posts?|postage\w+)?\b.{0,40}\b(?:conteudo|instagram|blog|canal|rede|posts?|perfil|youtube|tiktok|editorial)\b|\bideias? (?:de|pra|para) (?:conteudos?|posts?|blog)\b|\bpautas?\b.{0,20}\b(?:blog|canal|instagram|semana|mes)\b", ("coreyhaines31/marketingskills/content-strategy",), {}),
    ("gancho", "abrir o vídeo ou o post com gancho", "chat", r"\bganchos?\b|\bhooks?\b.{0,20}\b(?:video|reels|tiktok|post)\b|\btitulos? (?:chamativ\w+|vira(?:l|is)|que (?:chama|prende)\w*|(?:pr[ao]|do|de|para o) (?:meu )?(?:video|reels|short|youtube))\b|\b(?:abertura|comeco|inicio) (?:do|de|pro) (?:video|reels|tiktok)\b|\bviraliz\w+\b", ("ognjengt/founder-skills/viral-hook-creator",), {"sem": r"\bgancho (?:de|pra) (?:parede|cortina|chaveiro|rede)\b"}),
    ("post", "escrever o post", "chat", r"\bposts?\b|\bpostage(?:m|ns)\b|\blegendas? (?:pr[ao]|para|d[oa]|de|no) (?:o |a |uma |minha |meu |essa |esta )?(?:instagram|insta|foto|post|reels|linkedin|facebook|tiktok|video)\b|\bcarrossel\b.{0,20}\b(?:instagram|insta|linkedin)\b|\b(?:tweet|thread|artigo pro blog|artigo de blog|newsletter)\b", ("anthropics/knowledge-work-plugins/content-creation",), {"sem": r"\bpost ?it\b|\bpost mortem\b"}),
    ("emailvenda", "escrever a sequência de e-mails", "chat", r"\be ?mails?\b.{0,40}\b(?:vend\w+|clientes?|marketing|leads?|campanha|lista|promoc\w+|carrinho abandonado|boas vindas)\b|\bsequencia de e ?mails?\b", ("coreyhaines31/marketingskills/emails",), {}),
    ("comunicado", "escrever o comunicado", "chat", r"\bcomunicados? (?:de|a|pra|para|oficial|interno|sobre|da|do)\b|\bpress ?release\b|\bnota (?:oficial|a imprensa|de esclarecimento|pra imprensa|para a imprensa)\b|\bassessoria de imprensa\b", ("samber/cc-skills/press-release-writer",), {}),
    ("swot", "fazer a análise SWOT", "chat", r"\bswot\b|\b(?:matriz|analise) (?:swot|fofa)\b|\bpontos fortes e (?:os )?(?:pontos )?fracos\b.{0,40}\b(?:empresa|negocio|loja|marca|produto|projeto|concorrente\w*)\b", ("phuryn/pm-skills/swot-analysis",), {}),
    ("negocio", "montar o modelo de negócio", "chat", r"\b(?:plano|modelo) de negocios?\b|\bbusiness (?:model|plan)\b|\b(?:business model )?canvas\b.{0,30}\b(?:negocio|empresa|startup)\b|\bcanvas (?:do|da|de|pra) (?:negocio|empresa|modelo|minha|meu)\b", ("phuryn/pm-skills/business-model",), {}),
    ("ideia", "achar e testar uma ideia de negócio", "chat", r"\bideias? (?:de|pra|para) (?:um |uma |abrir |criar )*(?:negocios?|startups?|empresas?|apps?|renda extra|ganhar dinheiro|empreender|saas|produto)\b|\babrir (?:um |uma |o meu |a minha |meu |minha )(?:proprio |propria )?(?:negocio|empresa|startup|loja)\b|\bvalid\w+ (?:a |uma |minha |essa )*ideia\b", ("refoundai/lenny-skills/startup-ideation",), {}),
    ("persona", "conhecer o público", "chat", r"\bpersonas?\b|\bpublico alvo\b|\bpesquisa (?:de|com|com os|com meus) (?:clientes?|publico|usuarios)\b|\b(?:entend\w+|conhec\w+) (?:melhor )?(?:os |o |meu |meus )?(?:clientes?|publico)\b|\bfeedbacks? (?:de|dos|do) (?:meus )?clientes?\b", ("coreyhaines31/marketingskills/customer-research",), {}),
    ("marketing", "ter ideias de marketing", "chat", r"\bmarketing\b|\bdivulg\w+ (?:o |a |meu |minha |meus |minhas |essa |esse )|\batrair (?:mais )?(?:clientes?|gente|publico)\b|\b(?:mais|conseguir|captar|ganhar|trazer) (?:mais )?(?:clientes|seguidores|vendas)\b|\bvender mais\b|\bpromov\w+ (?:minha|meu|a|o) (?:loja|negocio|produto|marca|empresa|servico|canal|perfil)\b", ("phuryn/pm-skills/marketing-ideas",), {}),
    ("estudo", "organizar o estudo", "chat", r"\b(?:plano|cronograma|rotina|calendario|planejamento|metodo|tecnicas?) de estudos?\b|\borganiz\w+ (?:os |meus |o |meu )?(?:estudos?|horario de estudo)\b|\b(?:me ajuda a |ajuda pra |como )estudar\b|\bestudar (?:pro|pra|para|pr[ao] o|melhor|sozinh\w+)\b|\b(?:decorar|memorizar|gravar na (?:cabeca|memoria)|nao esquecer) (?:a |as |o |os |essa |esse |isso|tudo|a materia)", ("lyndonkl/claude/memory-retrieval-learning",), {}),
    ("idioma", "treinar outro idioma", "chat", r"\b(?:aprend\w+|estud\w+|pratic\w+|trein\w+|melhor\w+|conversa\w*|aulas?|ensina\w*|professor\w*|licao|licoes|exercicios?|falar)\b.{0,30}\b(?:ingles|espanhol|frances|alemao|italiano|japones|coreano|mandarim|chines|russo|libras|idiomas?|lingua estrangeira)\b", ("jackjin1997/clawforge/language-learning",), {"sem": r"\b(?:traduz\w*|traduc\w+|pro ingles|para o ingles|codigo|curso de)\b"}),
    ("viagem", "planejar a viagem", "chat", r"\b(?:roteiro|itinerario) (?:de |pra |para |em |por |na |no |da |do |pela |pelo )(?:\d+ dias?|viagem|uma viagem|(?!video|reels|tiktok|youtube|podcast|filme|teatro|entrevista|aula|estudo)\w+)\b|\b(?:planej\w+|organiz\w+|mont\w+|prepar\w+|ajud\w+|roteiro)\b.{0,30}\b(?:viagem|viajar|ferias|mochilao|lua de mel)\b|\bviagem (?:pra|para|de|por|com)\b.{0,40}\b(?:dias?|semanas?|orcamento|gastando|barat\w+|familia)\b", ("travisjneuman/.claude/travel-planner",), {"sem": r"\broteiro (?:de|pro|do|pra) (?:um |o |meu )?(?:video|reels|tiktok|youtube|short|filme|podcast|curta)\b|\bno tempo\b"}),
    ("livro", "escrever a história", "chat", r"\b(?:livro|romance|conto|novela|fanfic|capitulos?|personagens?|enredo|ficcao)\b", ("rhavekost/author-toolkit/fiction-workshop",), {"com": r"\b(?:escrev\w+|cri(?:a|e|ar|ando)|desenvolv\w+|mont\w+|melhor\w+|revis\w+|continu\w+|bola\w*|invent\w+)\b", "sem": r"\b(?:resum\w+|resenha|quem escreveu|recomend\w+|indic\w+|sinopse|jogo|site)\b"}),
]
LISTA = [{"id": i, "nome": n, "onde": o, "re": re.compile(r), "skills": k, **{c: re.compile(v) if c in ("com", "sem", "chat") else v for c, v in x.items()}} for i, n, o, r, k, x in _L]
POR_ID = {a["id"]: a for a in LISTA}

def limpo(t): return re.sub(r"\s+", " ", re.sub(r"[^\w\s#+]", " ", sa(t or ""))).strip()
def pilha(pasta_):
    """O que o projeto usa, pelo que está escrito nele. Nada roda. -> {"react", "tailwind", ...}"""
    import pasta_code
    ps, le = set(), lambda n: pasta_code.le(pasta_ / n)[0]
    try: d = json.loads(le("package.json")); ds = {**(d.get("dependencies") or {}), **(d.get("devDependencies") or {})}; ps.add("js")
    except Exception: ds = {}
    for k in ds:
        for nome, r in (("react", r"react|next|preact"), ("tailwind", r"tailwindcss|@tailwindcss/.+"), ("vite", "vite"), ("three", r"three|@react-three/.+"), ("node", r"express|fastify|koa|@nestjs/core|hono"), ("banco", r"pg|postgres|@supabase/supabase-js|prisma|@prisma/client|drizzle-orm")):
            if re.fullmatch(r, k): ps.add(nome)
    for n in ("requirements.txt", "pyproject.toml"):
        try:
            if (pasta_ / n).is_file(): ps.add("python")
        except OSError: pass
    try:
        if (pasta_ / "index.html").is_file(): ps.add("html")
    except OSError: pass
    if "js" in ps: ps.discard("python")
    return ps

def atividades(texto, pilha_=None):
    """O que ela está pedindo, da mais certa pra mais geral. pilha_: o que o projeto usa, ou None fora do Code. Na dúvida, nada."""
    p = limpo(texto); code = pilha_ is not None; saida = []
    if len(p) < 6: return []
    faz = bool(_PEDE.search(p)); fato = bool(_FATO.search(p)) and not _COMO_FAZ.search(p)
    for a in LISTA:
        if a["onde"] == "chat" and code or not a["re"].search(p): continue
        if not (a.get("pergunta") and (code or not fato)) and (fato or not (faz or _COMO_FAZ.search(p))): continue
        if a.get("sem") and a["sem"].search(p) or a.get("com") and not a["com"].search(p): continue
        if not code and a.get("chat") and not a["chat"].search(p): continue
        if a.get("nao_pilha") in (pilha_ or ()): continue
        if a.get("pilha") and a["pilha"] not in (pilha_ or ()) and not re.search(rf"\b{a['pilha']}\b", p): continue
        saida.append(a)
    return saida

# ---------- a que já é dela ----------
def entram(texto, pedida=None, fixa="", projeto=(), pilha_=None, n=1):
    """As skills que valem nesta mensagem: a que ela chamou com /, a que ela fixou na conversa, ou as do projeto que servem pro pedido."""
    if pedida: return [pedida]
    minhas = {s["id"]: s for s in skills.lista() if s["ligada"]}
    if fixa in minhas and _PEDE.search(limpo(texto)) and not _FATO.search(limpo(texto)): return [minhas[fixa]]  # pergunta de fato continua pesquisando e mostrando a fonte
    return das_minhas([minhas[k] for k in projeto if k in minhas], texto, pilha_, n, True)
def _da_loja(): return {v: k for k, v in catalogo._de_onde().items()}  # {id neste PC: id na loja}
def das_minhas(ss, texto, pilha_=None, n=1, vinculadas=False):
    """Das skills que ela já tem, as que servem pra este pedido. vinculadas: ela pôs no projeto, então num pedido que a regra não conhece a primeira entra assim mesmo."""
    loja = _da_loja(); ats = atividades(texto, pilha_); certas = [s for a in ats for k in a["skills"] for s in ss if loja.get(s["id"]) == k]
    certas += [s for s in ss if s not in certas and skills.bate(s, texto)]
    if not certas and vinculadas and not ats and ss and _PEDE.search(limpo(texto)) and not _FATO.search(limpo(texto)): certas = ss[:1]
    return list({s["id"]: s for s in certas}.values())[:n]

# ---------- a que ela ainda não tem ----------
def _arq():
    import chat
    return chat._PASTA[0] / "recomenda.json"
def _nao():
    try: d = json.loads(_arq().read_text("utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError): return {}
def dispensa(id):
    """"Agora não": some por uma semana. Na terceira vez, não aparece mais."""
    if id not in _TODAS: return
    d = _nao(); d[id] = [*d.get(id, []), int(time.time())][-3:]; a = _arq(); a.parent.mkdir(parents=True, exist_ok=True); a.write_text(json.dumps(d), "utf-8")
def _dispensada(id, d): v = d.get(id) or []; return len(v) >= 3 or bool(v) and time.time() - v[-1] < 7 * 86400
_TODAS = {k for a in LISTA for k in a["skills"]}

def ficha(id, a, porque="", minhas=None):
    pt = catalogo._pt(id) or {}; k = (minhas if minhas is not None else catalogo._de_onde()).get(id, "")
    return {"id": id, "titulo": pt.get("titulo") or id.split("/")[-1], "faz": pt.get("faz", ""), "pra": a["nome"], "atividade": a["id"], "porque": porque, "minha": k}
def pra(texto, pilha_=None, usadas=(), atividade=None):
    """A melhor skill que ela ainda não usa pra este pedido, ou None. usadas: as que já entram aqui (ids deste PC)."""
    ats = [POR_ID[atividade]] if atividade in POR_ID else atividades(texto, pilha_); ja = catalogo._de_onde()
    if not ats or any(ja.get(k) in usadas for k in ats[0]["skills"]): return None
    if any(skills.bate(s, texto) for s in skills.lista() if s["ligada"] and s["id"] in usadas): return None  # uma que ela já usa responde por isso
    fora = _nao(); return next((ficha(k, ats[0], minhas=ja) for k in ats[0]["skills"] if not _dispensada(k, fora)), None)

_PROJETO = [("react", "tela", "O projeto tem tela"), ("html", "tela", "O projeto tem tela"), ("tailwind", "tema", "O projeto usa Tailwind"), ("react", "react", "O projeto usa React"), ("three", "jogo3d", "O projeto usa three.js"), ("node", "backend", "O projeto tem servidor em Node"), ("banco", "banco", "O projeto fala com Postgres")]
def pro_projeto(pilha_, nome="", usadas=(), n=4):
    """As que combinam com o que a pasta usa, pra página do projeto."""
    minhas = catalogo._de_onde(); fora = _nao(); saida, ja = [], {k for k, v in minhas.items() if v in usadas}; xs = [(a, p) for k, a, p in _PROJETO if k in pilha_]
    if re.search(r"commerce|loja|shop|store|vitrine|delivery|cardapio", limpo(nome).replace(" ", "")) and pilha_ & {"react", "html", "js"}: xs[1:1] = [("checkout", "Tem cara de loja: ajuda no checkout")]
    for a, p in xs:
        for k in POR_ID[a]["skills"]:
            if k not in ja and not _dispensada(k, fora): ja.add(k); saida.append(ficha(k, POR_ID[a], p, minhas))
    return saida[:n]

# ---------- quando a regra não conhece: a IA deste PC escolhe na mesma lista ----------
_SIS = ("Uma pessoa escreveu um pedido. Diga qual das atividades abaixo ela está pedindo pra fazer AGORA. Só escolha se o pedido for claramente aquilo. Pergunta de curiosidade, conversa, comando de computador ou qualquer coisa fora da lista: nenhuma.\n")
def pela_ia(texto, pergunta, code=False):
    """-> o id da atividade, ou "" . pergunta(sistema, texto, n, formato): a IA local."""
    p = limpo(texto)
    if len(p.split()) < 3 or _FATO.search(p) and not _COMO_FAZ.search(p) or not _PEDE.search(p): return ""
    xs = [a for a in LISTA if (a["onde"] != "chat" if code else True)]; ids = [a["id"] for a in xs]
    r = pergunta(_SIS + "\n".join(f"{a['id']}: {a['nome']}" for a in xs) + "\nnenhuma: qualquer outra coisa", texto[:600], 30, {"type": "object", "properties": {"atividade": {"type": "string", "enum": [*ids, "nenhuma"]}}, "required": ["atividade"]})
    try: a = json.loads(r).get("atividade")
    except (ValueError, AttributeError): return ""
    return a if a in ids else ""
