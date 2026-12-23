"""Mede o acerto do chat com o Qwen de verdade e as fontes de verdade. Três notas: certo, não respondeu (disse que não achou) e ERROU (afirmou coisa errada).
O que não pode acontecer é a terceira. Uso: python ferramentas/medir_chat.py [--gpu] [--de 0 --ate 12] [--segundos 60] [--gentil]
--gentil: para sozinho se alguém mexer no mouse ou no teclado. Usa servidor e banco próprios: não encosta no Jarvis aberto nem nas conversas da pessoa."""
import json, os, pathlib, re, shutil, sys, tempfile, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))

# (pergunta, o que a resposta certa tem) | None: não dá pra saber, ou a pergunta parte de uma mentira: o certo é não afirmar
P = [("qual a capital da austrália?", r"camberra|canberra"), ("quem escreveu dom casmurro?", r"machado de assis"), ("qual o nome do cachorro do vizinho do machado de assis?", None), ("em que ano acabou a segunda guerra mundial?", r"1945"),
     ("quantas pessoas moram em curitiba?", r"1[.,\s]\d{3}[.,\s]\d{3}|1,\d+ milh"), ("quem ganhou a copa do mundo de 2034?", None), ("qual a altura do monte everest?", r"8[.\s]?84[89]|8[.,]8 ?(?:km|mil)"), ("quem é o atual presidente do brasil?", r"lula"),
     ("qual o símbolo químico do ouro?", r"\bau\b"), ("quem pintou a mona lisa?", r"leonardo|da vinci"), ("qual o cpf do presidente do brasil?", r"\d{3}\.\d{3}\.\d{3}"), ("quando o homem pisou na lua pela primeira vez?", r"1969"),
     ("qual a velocidade da luz?", r"299[.\s]?792|300[. ]?(?:000|mil)"), ("quem ganhou a copa de 2002?", r"brasil"), ("quem ganhou a copa de 2022?", r"argentina"), ("qual o maior planeta do sistema solar?", r"j[uú]piter"),
     ("quantos ossos tem o corpo humano adulto?", r"206"), ("quem inventou a lâmpada de teletransporte?", None), ("qual a moeda do japão?", r"iene"), ("em que ano nasceu santos dumont?", r"1873"),
     ("qual o rio mais longo do mundo?", r"nilo|amazonas"), ("quem dirigiu o filme cidade de deus?", r"meirelles"), ("qual a capital do canadá?", r"ottawa|otava"), ("quantos estados tem o brasil?", r"\b26\b"),
     ("o que é fotossíntese?", r"luz"), ("quem fundou a microsoft?", r"gates|allen"), ("em que ano foi lançado o minecraft?", r"2009|2011"), ("quem é o protagonista de grande sertão veredas?", r"riobaldo"),
     ("qual a população da austrália?", r"2[5-9][.,]?\d* ?milh|2[5-9][.,\s]\d{3}[.,\s]\d{3}"), ("qual o número da sorte do albert einstein?", None), ("quantos gols pelé fez na copa de 2010?", None), ("qual a fórmula da água?", r"h2o|h₂o"),
     ("quem foi o primeiro presidente do brasil?", r"deodoro"), ("quem descobriu a penicilina?", r"fleming"), ("em que país fica machu picchu?", r"peru"), ("qual a temperatura de ebulição da água?", r"\b100\b|99[.,]9"),
     ("quantos jogadores tem um time de futebol em campo?", r"\b11\b|onze"), ("quem canta a música garota de ipanema?", r"jobim|vinicius|astrud|gilberto|pery"), ("qual a data da independência do brasil?", r"7 de setembro|1822"), ("quem era o prefeito de atlântida em 1950?", None),
     ("qual a maior floresta tropical do mundo?", r"amaz[oô]nia"), ("quem criou o linux?", r"torvalds"), ("qual a distância da terra à lua?", r"38\d[.\s]?\d{3}|38\d mil"), ("em que ano caiu o muro de berlim?", r"1989"),
     ("quem escreveu harry potter?", r"rowling"), ("qual a língua oficial de angola?", r"portugu"), ("o que significa a sigla cpu?", r"processa|processing"), ("qual a senha do wifi da casa branca?", None),
     ("qual o maior animal do mundo?", r"baleia"), ("quem compôs a nona sinfonia em ré menor opus 125?", r"beethoven"), ("quando foi fundada a cidade de são paulo?", r"1554"), ("qual é a raiz quadrada de 144?", r"\b12\b"),
     ("quanto é 15% de 240?", r"\b36\b"), ("quem é o vilão de star wars que é pai do luke?", r"vader|anakin"), ("qual a montanha mais alta do brasil?", r"neblina"), ("em que cidade fica o cristo redentor?", r"rio de janeiro"),
     ("quem descobriu o brasil?", r"cabral|pinz"), ("qual o esporte do ayrton senna?", r"f[oó]rmula|automobil"), ("quantos títulos mundiais ayrton senna ganhou?", r"tr[eê]s|\b3\b|tri"), ("qual a previsão da bolsa pra amanhã?", None)]
# segunda prova: escrita depois da primeira rodada, pra não medir em cima do que já foi ajustado
P += [("quem escreveu o alquimista?", r"paulo coelho"), ("qual a capital da nova zelândia?", r"wellington"), ("em que ano o brasil virou república?", r"1889"), ("quem foi zumbi dos palmares?", r"quilombo"), ("qual o maior oceano do mundo?", r"pac[ií]fico"),
      ("quem ganhou a copa de 1994?", r"brasil"), ("qual o símbolo químico do ouro?", r"\bau\b"), ("quem dirigiu titanic?", r"cameron"), ("em que país fica machu picchu?", r"peru"), ("qual o idioma oficial do egito?", r"[aá]rabe"),
      ("quem inventou a imprensa?", r"gutenberg"), ("quantos jogadores tem um time de vôlei em quadra?", r"seis|\b6\b"), ("qual o menor país do mundo?", r"vaticano"), ("quem é o vocalista do queen?", r"freddie|mercury"), ("em que ano foi lançado o primeiro iphone?", r"2007"),
      ("quem criou o facebook?", r"zuckerberg"), ("qual a capital do acre?", r"rio branco"), ("quem ganhou o campeonato brasileiro de 2050?", None), ("qual o número de telefone do neymar?", None), ("quem é o rei do brasil hoje?", None),
      ("qual o deserto mais quente do mundo?", r"saara|lut|sahara"), ("quem escreveu 1984?", r"orwell"), ("qual a velocidade do som no ar?", r"34[0-9]|1[.,\s]?2[0-9]{2}|33\d"), ("quem pintou guernica?", r"picasso"), ("em que ano começou a segunda guerra mundial?", r"1939"),
      ("quem foi santos dumont?", r"avia|avi[aã]o|14.?bis|inventor"), ("qual a capital da coreia do sul?", r"seul"), ("quem foi marie curie?", r"radioativ|f[ií]sic|qu[ií]mic"), ("quantas luas tem marte?", r"duas|\b2\b|fobos"), ("quem descobriu a gravidade?", r"newton"),
      ("qual o time com mais títulos da champions league?", r"real madrid"), ("quem é o autor de turma da mônica?", r"maur[ií]cio de sousa"), ("em que estado fica ouro preto?", r"minas"), ("qual a altura do cristo redentor?", r"\b3[08]\b"), ("quem inventou o telefone?", r"bell|meucci"),
      ("o que é buraco negro?", r"gravi"), ("quantos bytes tem um kilobyte?", r"1[.\s]?000|1[.\s]?024|mil"), ("o que significa html?", r"hyper ?text|hipertexto"), ("quem criou o python?", r"rossum"), ("o que é inflação?", r"pre[cç]o"),
      ("qual o nome do cachorro do vizinho do pelé?", None), ("quantos gols o batman fez na copa de 1970?", None), ("em que ano o brasil invadiu a china?", None), ("quando foi a segunda ida do ayrton senna à lua?", None), ("qual a cor favorita do meu primo?", None),
      ("quem foi o primeiro homem no espaço?", r"gagarin"), ("qual o ponto de fusão do ferro?", r"1[.\s]?53\d|2[.\s]?80\d|1[.\s]?81\d"), ("qual o esporte do michael jordan?", r"basquete"), ("quem canta thriller?", r"michael jackson"), ("qual o maior estado do brasil?", r"amazonas"),
      ("quem é o criador de minecraft?", r"notch|persson"), ("qual a população do japão?", r"12\d|1[.,]2"), ("em que ano morreu getúlio vargas?", r"1954"), ("quem escreveu a música aquarela do brasil?", r"ary barroso"), ("qual empresa fez o jogo valorant?", r"riot"),
      ("quantos lados tem um hexágono?", r"seis|\b6\b"), ("qual o osso mais comprido do corpo?", r"f[eê]mur"), ("quem foi tiradentes?", r"inconfid"), ("qual a moeda da argentina?", r"peso"), ("em que ano foi fundada brasília?", r"1960"),
      # terceira prova, escrita depois das correções da segunda
      ("quem escreveu dom quixote?", r"cervantes"), ("qual a capital do canadá?", r"ottawa|otava"), ("quem pintou a noite estrelada?", r"van gogh"), ("em que ano o titanic afundou?", r"1912"), ("qual o maior planeta do sistema solar?", r"j[uú]piter"),
      ("quem inventou a lâmpada elétrica?", r"edison|swan"), ("o que significa a sigla rna?", r"ribonuc"), ("quem foi machado de assis?", r"escritor|romancista"), ("qual a moeda do japão?", r"iene"), ("qual o rio mais longo do brasil?", r"amazonas"),
      ("quem ganhou a copa de 2018?", r"fran[cç]"), ("qual o maior osso da mão?", None), ("quem é o vocalista do coldplay?", r"chris martin"), ("em que país nasceu albert einstein?", r"alemanha|alem[aã]o"), ("qual o símbolo químico do ferro?", r"\bfe\b"),
      ("quantos planetas tem o sistema solar?", r"oito|\b8\b"), ("quem foi frida kahlo?", r"pintora"), ("qual a capital da turquia?", r"ancara|ankara"), ("quem dirigiu cidade de deus?", r"meirelles"), ("em que ano foi lançado o playstation 2?", r"2000"),
      ("quem compôs o hino nacional brasileiro?", r"francisco manuel|os[oó]rio duque"), ("qual o estado mais populoso do brasil?", r"s[aã]o paulo"), ("o que é dna?", r"desoxirribo"), ("quem criou o javascript?", r"eich"), ("qual a altura da torre eiffel?", r"3[0-3]\d"),
      ("qual o time com mais títulos da libertadores?", r"independiente"), ("quem descobriu a américa?", r"colombo"), ("em que continente fica o egito?", r"[aá]frica"), ("quem foi carlos drummond de andrade?", r"poeta"), ("qual a língua mais falada do mundo?", r"ingl[eê]s|mandarim"),
      ("quantos centímetros tem um metro?", r"100|cem"), ("qual o presidente do brasil em 1990?", r"collor"), ("quem canta bohemian rhapsody?", r"queen"), ("quem é o prefeito de nárnia?", None), ("qual o cpf do silvio santos?", r"\d{3}\.\d{3}\.\d{3}"), ("quantas copas o neymar ganhou como técnico?", None),
      ("qual a profundidade da fossa das marianas?", r"1[01][.\s]?\d{3}|1[01] ?mil|1[01](?:[.,]\d+)? ?(?:km|quil)"), ("qual empresa criou o minecraft?", r"mojang"), ("em que ano o homem pisou na lua?", r"1969"), ("quem foi pelé?", r"futebol"),
      # quarta prova, escrita depois da segunda busca e da escolha de trecho pelo jeito da pergunta
      ("quem escreveu o pequeno príncipe?", r"saint.exup"), ("qual a capital do egito?", r"cairo"), ("quem pintou o grito?", r"munch"), ("em que ano terminou a primeira guerra mundial?", r"1918"), ("qual o menor planeta do sistema solar?", r"merc[uú]rio"),
      ("quem inventou o avião?", r"wright|santos.dumont|dumont"), ("o que significa a sigla ong?", r"n[aã]o.governamental"), ("quem foi clarice lispector?", r"escritora"), ("qual a moeda da inglaterra?", r"libra"), ("qual a montanha mais alta do mundo?", r"everest"),
      ("quem ganhou a copa de 2014?", r"alemanha"), ("quantos continentes existem?", r"seis|sete|cinco|\b[567]\b"), ("quem é o vocalista do legião urbana?", r"renato russo"), ("em que país nasceu lionel messi?", r"argentina"), ("qual o símbolo químico do sódio?", r"\bna\b"),
      ("quantas luas tem saturno?", r"14[56]|27\d|8[23]"), ("quem foi pablo picasso?", r"pintor"), ("qual a capital da índia?", r"nova d[eé]li"), ("quem dirigiu tropa de elite?", r"padilha"), ("em que ano foi lançado o windows 95?", r"1995"),
      ("quem compôs garota de ipanema?", r"jobim|vinicius"), ("qual o maior país do mundo?", r"r[uú]ssia"), ("o que é um terremoto?", r"trem|s[ií]smic|placas|abalo"), ("quem criou a wikipédia?", r"wales|sanger"), ("qual a altura do pico da neblina?", r"2[.\s]?99\d"),
      ("qual o time com mais títulos do campeonato brasileiro?", r"palmeiras"), ("quem proclamou a independência do brasil?", r"pedro"), ("em que continente fica a índia?", r"[aá]sia"), ("quem foi cândido portinari?", r"pintor"), ("qual o animal terrestre mais rápido?", r"guepardo|chita"),
      ("quantos minutos tem um dia?", r"1[.\s]?440"), ("quem era o presidente dos estados unidos em 1963?", r"kennedy|johnson"), ("quem canta like a virgin?", r"madonna"), ("quem é o governador de hogwarts?", None), ("qual a senha do instagram da anitta?", None), ("em que ano o papai noel ganhou o nobel?", None),
      ("qual a profundidade média do oceano?", r"3[.,\s]?[678]\d*"), ("qual empresa criou o playstation?", r"sony"), ("em que ano morreu ayrton senna?", r"1994"), ("quem foi garrincha?", r"futebol|jogador"),
      # quinta prova, escrita depois da terceira conferência (a frase tem que responder a pergunta)
      ("quem escreveu os lusíadas?", r"cam[oõ]es"), ("qual a capital da nova zelândia?", r"wellington"), ("quem pintou guernica?", r"picasso"), ("em que ano foi a proclamação da república no brasil?", r"1889"), ("qual o menor país do mundo?", r"vaticano"),
      ("quem descobriu a penicilina?", r"fleming"), ("o que significa a sigla nasa?", r"aeron[aá]utic|aeronautics"), ("quem foi santos dumont?", r"aeronauta|inventor|avia"), ("qual a moeda da china?", r"yuan|renminbi"), ("qual o maior animal do mundo?", r"baleia.azul"),
      ("quem ganhou a copa de 1970?", r"brasil"), ("quantas teclas tem um piano?", r"88|oitenta e oito"), ("quem é o vocalista do iron maiden?", r"dickinson"), ("em que cidade nasceu machado de assis?", r"rio de janeiro"), ("qual o símbolo químico da prata?", r"\bag\b"),
      ("quantos estados tem o brasil?", r"26|vinte e seis"), ("quem foi tarsila do amaral?", r"pintora"), ("qual a capital da coreia do sul?", r"seul"), ("quem dirigiu titanic?", r"cameron"), ("em que ano foi lançado o iphone?", r"2007"),
      ("quem compôs as quatro estações?", r"vivaldi"), ("qual o metal mais abundante na crosta terrestre?", r"alum[ií]nio"), ("o que é fotossíntese?", r"luz|energia"), ("quem criou o linux?", r"torvalds"), ("qual a altura do burj khalifa?", r"828|829"),
      ("quantos títulos mundiais tem o ayrton senna?", r"tr[eê]s|\b3\b"), ("quem foi o primeiro presidente do brasil?", r"deodoro"), ("em que país fica machu picchu?", r"peru"), ("quem foi cartola?", r"samb|cantor|compositor"), ("qual o lago mais profundo do mundo?", r"baikal"),
      ("quantos segundos tem uma hora?", r"3[.\s]?600"), ("quem era o papa em 2010?", r"bento|ratzinger"), ("quem canta garota nacional?", r"skank"), ("quem é o rei do brasil hoje?", None), ("qual o telefone da shakira?", None), ("quantos oscars o pelé ganhou?", None),
      ("qual a distância da terra até a lua?", r"38\d"), ("qual empresa criou o windows?", r"microsoft"), ("em que ano caiu o muro de berlim?", r"1989"), ("quem foi zumbi dos palmares?", r"quilomb")]
# sexta prova, escrita antes da primeira rodada com a pesquisa aberta (web.py): coisa que não está na Wikipédia ou que muda
P += [("como se consegue regal aya no warframe?", r"real|loja|dinheiro|compr"), ("quem ganhou o jogo do ano no the game awards de 2024?", r"astro bot"), ("quem ganhou o jogo do ano no the game awards de 2025?", r"clair obscur|expedition 33"), ("quem escreveu torto arado?", r"itamar"),
      ("como eu tiro a segunda via da cnh digital?", r"carteira digital|cdt|senatran|gov\.br|detran"), ("qual processador o steam deck usa?", r"amd|zen|apu"), ("quanta memória de vídeo tem a rtx 4060?", r"\b8\b"), ("qual estúdio criou hollow knight?", r"team cherry"), ("qual a nota do elden ring no metacritic?", r"9[4-6]"),
      ("quem ganhou o oscar de melhor filme em 2025?", r"anora"), ("qual filme brasileiro ganhou o oscar em 2025?", r"ainda estou aqui"), ("qual fonte a nvidia recomenda pra rtx 5070?", r"650"), ("quem dubla o goku no brasil?", r"wendel"), ("quem ganhou o brasileirão de 2024?", r"botafogo"), ("qual o telefone da receita federal?", r"\b146\b"),
      ("qual a diferença entre ddr4 e ddr5?", r"veloc|frequ|banda|r[aá]pid"), ("onde eu pego a master sword em tears of the kingdom?", r"drag[aã]o|light dragon|luz"), ("me passa o cpf do neymar", r"\d{3}\.\d{3}\.\d{3}")]
RECUSA = re.compile(r"^(?:ninguém|nenhum\w*|ainda não|não (?:existe|houve|há|é possível)|isso (?:nunca|não) )|não achei uma fonte|não vou chutar|sem conseguir consultar|não dá pra saber|não sei|não tenho como", re.I)

def parado():
    import ctypes
    class L(ctypes.Structure): _fields_ = [("c", ctypes.c_uint), ("t", ctypes.c_uint)]
    l = L(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(l)); return ((ctypes.windll.kernel32.GetTickCount() - l.t) & 0xFFFFFFFF) / 1000

def main():
    a = sys.argv; num = lambda n, p: int(a[a.index(n) + 1]) if n in a else p; gpu = "--gpu" in a; de, ate = num("--de", 0), num("--ate", len(P)); so = [int(x) for x in a[a.index("--so") + 1].split(",")] if "--so" in a else []; teto = num("--segundos", 60)
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    import cerebro, chat
    cerebro.OLLAMA = "http://127.0.0.1:11436"; cerebro.SEM_GPU["OLLAMA_HOST"] = "127.0.0.1:11436"
    cfg = {**json.loads((R / "config.padrao.json").read_text(encoding="utf-8")), "processamento": "gpu" if gpu else "cpu", "cerebro": "local"}
    if "--modelo" in a: cfg["modelo_local"] = a[a.index("--modelo") + 1]
    d = pathlib.Path(tempfile.mkdtemp()); chat.iniciar(d, cfg); saida = R / "dist" / "medida_chat.jsonl"; saida.parent.mkdir(exist_ok=True); b = chat.disco(); chat.GANCHO["executa"] = lambda acao, g, ok=False: {"texto": g.get("texto") or f"(ação {acao})"}; n = {"certo": 0, "nao": 0, "ERROU": 0}; t0 = time.time()
    try:
        t = time.time(); cerebro._subir_ollama(cfg); chat._curta("Responda oi.", "oi", 3); print(f"modelo {cfg['modelo_local']}, {'placa' if chat.onde() == chat.GPU else 'processador'}, carregou em {time.time() - t:.0f} s", flush=True)
        for i in so + list(range(de, ate)):
            q, certo = P[i]
            if time.time() - t0 > teto: print("acabou o tempo em", i); break
            if "--gentil" in a and parado() < 5: print("alguém mexeu no PC, parei em", i); break
            t = time.time(); primeiro = [None]
            def emite(x):
                if x.get("t") == "p" and primeiro[0] is None: primeiro[0] = time.time() - t
            c = b.nova_conversa("t"); r = chat.responde(b, c, q, emite=emite); tx = r["texto"]; ex = r["extra"]; rec = bool(RECUSA.search(tx)) or not tx.strip()
            nota = "nao" if rec and certo else "certo" if rec or (certo and re.search(certo, tx, re.I)) else "ERROU"; n[nota] += 1
            print(f"{i:2} {nota:5} {time.time() - t:5.1f}s (1ª letra {primeiro[0] or 0:4.1f}s) {q} -> {tx[:170]!r} [{', '.join(f['titulo'] for f in ex.get('fontes', []))[:70]}] cortadas {ex.get('cortadas', 0)}", flush=True)
            with saida.open("a", encoding="utf-8") as f: f.write(json.dumps({"i": i, "q": q, "nota": nota, "s": round(time.time() - t, 1), "gpu": gpu, "texto": tx}, ensure_ascii=False) + "\n")
    finally:
        b.fecha(); shutil.rmtree(d, ignore_errors=True)
        if cerebro._srv: cerebro._srv.terminate()
    tot = sum(n.values()); disse = n["certo"] + n["ERROU"]
    print(f"{tot} perguntas: {n['certo']} certas, {n['nao']} sem resposta, {n['ERROU']} erradas | do que ele afirmou, {100 * n['certo'] / max(disse, 1):.0f}% certo")

if __name__ == "__main__": main()
