"""Contagem na ilha, anotações, área de transferência, FPS/ping/temperatura, arquivos, ditado, resumo do dia e mensagem.
Tudo com dublês: nada é digitado, nenhuma mensagem é mandada, a área de transferência de verdade não é tocada e nenhum arquivo é aberto."""
import builtins, datetime, os, pathlib, sys, tempfile, time, types, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
os.environ.setdefault("JARVIS_DADOS", tempfile.mkdtemp())
from comandos import interpretar
import relogio, notas, transferencia, arquivos, diario, sensores, mensagem

def um(frase):
    r = interpretar(frase); return r[0] if r and len(r) == 1 else r

class Regras(unittest.TestCase):
    CASOS = {
        # anotações
        "anota comprar ração": ("nota", {"cmd": "anotar", "texto": "comprar ração"}), "anota aí que eu preciso ligar pro João": ("nota", {"cmd": "anotar", "texto": "eu preciso ligar pro João"}),
        "toma nota: pagar o boleto": ("nota", {"cmd": "anotar", "texto": "pagar o boleto"}), "o que eu anotei?": ("nota", {"cmd": "ler"}), "lê minhas anotações": ("nota", {"cmd": "ler"}),
        "qual foi a última anotação": ("nota", {"cmd": "ler", "quantas": 1}), "apaga a última anotação": ("nota", {"cmd": "apagar", "qual": "ultima"}),
        "apaga a anotação do boleto": ("nota", {"cmd": "apagar", "texto": "boleto"}), "apaga todas as anotações": ("nota", {"cmd": "apagar", "qual": "todas"}),
        # área de transferência
        "lê o que eu copiei": ("area", {"cmd": "ler"}), "o que tá na área de transferência?": ("area", {"cmd": "ler"}), "o que eu copiei antes?": ("area", {"cmd": "anterior"}),
        "copia de novo o anterior": ("area", {"cmd": "restaurar"}), "copia isso": ("area", {"cmd": "copiar_selecao"}), "copia o que você falou": ("area", {"cmd": "copiar_fala"}),
        "limpa a área de transferência": ("area", {"cmd": "limpar"}),
        # sensores
        "quantos fps": ("sensor", {"cmd": "fps"}), "qual o FPS do jogo?": ("sensor", {"cmd": "fps"}), "quanto tá o ping": ("sensor", {"cmd": "ping"}), "tô com lag?": ("sensor", {"cmd": "ping"}),
        "como tá a internet": ("sensor", {"cmd": "ping"}), "temperatura da placa de vídeo": ("sensor", {"cmd": "temperatura"}), "a CPU tá esquentando?": ("sensor", {"cmd": "temperatura"}),
        # arquivos
        "abre o último download": ("arquivo", {"cmd": "ultimo", "acao": "abrir"}), "qual foi o último download?": ("arquivo", {"cmd": "ultimo", "acao": "dizer"}),
        "mostra o último download": ("arquivo", {"cmd": "ultimo", "acao": "mostrar"}), "abre a pasta onde salvou": ("arquivo", {"cmd": "onde"}),
        "procura o arquivo relatório final": ("arquivo", {"cmd": "buscar", "nome": "relatório final"}), "procura a planilha de gastos no PC": ("arquivo", {"cmd": "buscar", "nome": "gastos"}),
        "abre o arquivo currículo": ("arquivo", {"cmd": "buscar", "nome": "currículo", "abrir": True}),
        # resumo do dia
        "o que eu fiz hoje?": ("diario", {"foco": "tudo", "dia": "hoje"}), "resumo do dia": ("diario", {"foco": "tudo"}), "quanto tempo eu joguei hoje?": ("diario", {"foco": "jogo"}),
        "o que eu mais ouvi hoje": ("diario", {"foco": "musica"}), "o que eu fiz ontem": ("diario", {"dia": "ontem"}), "como foi meu dia": ("diario", {"foco": "tudo"}),
        # ditado
        "escreve": ("ditado", {}), "modo ditado": ("ditado", {}), "escreve o que eu falar": ("ditado", {}), "vou ditar um texto": ("ditado", {}),
        "escreve bom dia pessoal": ("digitar", {"texto": "bom dia pessoal"}),
        # mensagem
        "manda uma mensagem pro João no Discord dizendo que tô chegando": ("mensagem", {"app": "discord", "nome": "João", "texto": "tô chegando"}),
        "manda no zap pra Maria que eu já vou": ("mensagem", {"app": "whatsapp", "nome": "Maria", "texto": "eu já vou"}),
        "fala pro Pedro no Discord que eu vou atrasar": ("mensagem", {"app": "discord", "nome": "Pedro", "texto": "eu vou atrasar"}),
        "manda um oi pro Pedro no zap": ("mensagem", {"app": "whatsapp", "nome": "Pedro", "texto": "oi"}),
        "responde o Lucas no Discord dizendo beleza": ("mensagem", {"app": "discord", "nome": "Lucas", "texto": "beleza"}),
        "pergunta pro João no WhatsApp se ele vem hoje": ("mensagem", {"app": "whatsapp", "nome": "João", "texto": "ele vem hoje?"}),
        # o que não pode mudar
        "volta pra anterior": ("midia", {}), "coloca a anterior": ("midia", {}), "abre o discord": ("abrir", {"nome": "discord"}), "como tá o pc": ("status_pc", {}),
        "copia o link": None, "fala pro joão que eu já vou": ("mensagem", {"app": "", "nome": "joão", "texto": "eu já vou"}),
    }
    def test_frases(s):
        for f, e in s.CASOS.items():
            with s.subTest(f=f):
                r = um(f)
                if e is None: s.assertTrue(r is None or r[0] not in ("mensagem", "area"), f"{f!r} -> {r}"); continue
                s.assertTrue(r and r[0] == e[0], f"{f!r} -> {r}")
                if e[0] == "midia": continue
                for k, v in e[1].items(): s.assertEqual(r[1].get(k), v, f"{f!r} campo {k} -> {r}")

class Contagem(unittest.TestCase):
    def setUp(s):
        relogio.AVISOS.clear(); relogio.TOCANDO.clear(); relogio.CRONO.update(inicio=None, acumulado=0.0, voltas=[]); s.t = [1_000_000.0]; relogio.agora = lambda: s.t[0]
    def tearDown(s): relogio.AVISOS.clear(); relogio.CRONO.update(inicio=None, acumulado=0.0); relogio.agora = time.time
    def test_timer_e_cronometro(s):
        s.assertIsNone(relogio.contagem())
        relogio.timer(300, "miojo", "o"); relogio.timer(600); s.t[0] += 61
        c = relogio.contagem(); s.assertEqual((c["texto"], c["rotulo"]), ("3:59", "miojo +1")); s.assertAlmostEqual(c["prog"], 239 / 300, 2)
        s.t[0] += 235; s.assertTrue(relogio.contagem()["pouco"])
        relogio.AVISOS.clear(); relogio.crono("iniciar"); s.t[0] += 3725
        s.assertEqual(relogio.contagem()["texto"], "1:02:05")
    def test_pausado(s):
        relogio.timer(90); relogio.pausar(); c = relogio.contagem(); s.assertEqual((c["texto"], c["rotulo"], c["pausado"]), ("1:30", "pausado", True))

class Notas(unittest.TestCase):
    def test_anota_le_apaga_e_salva(s):
        with tempfile.TemporaryDirectory() as d:
            notas.iniciar(pathlib.Path(d) / "notas.json")
            s.assertEqual(notas.anotar("comprar ração"), "Anotado. Você tem 1 anotação.")
            notas.anotar("ligar pro João"); notas.anotar("pagar o boleto")
            s.assertEqual(notas.ler(), "Você tem 3 anotações: Pagar o boleto; Ligar pro João; Comprar ração.")
            s.assertEqual(notas.ler(1), "A última, de hoje: Pagar o boleto.")
            s.assertEqual(notas.apagar(texto="racao"), "Apaguei: Comprar ração.")
            s.assertEqual(notas.apagar(), "Apaguei: Pagar o boleto.")
            notas.iniciar(pathlib.Path(d) / "notas.json"); s.assertEqual(notas.ler(), "Você tem 1 anotação: Ligar pro João.")  # voltou do arquivo
            s.assertEqual(notas.apagar(qual="todas"), "Apaguei as 1 anotações."); s.assertEqual(notas.ler(), "Você não tem nenhuma anotação.")
            notas.ARQ[0] = None
    def test_apagar_todas_pergunta_antes(s):
        import acoes; s.assertEqual(acoes.pergunta_antes("nota", {"cmd": "apagar", "qual": "todas"}), "Apagar todas as anotações? Confirma?")

class Transferencia(unittest.TestCase):
    def setUp(s):
        s.mem = ["primeiro"]; transferencia.HIST.clear()
        transferencia.iniciar(lambda t: s.mem.__setitem__(0, t) or True, lambda: s.mem[0], vigiar=False)
    def test_le_anterior_e_restaura(s):
        transferencia._guarda("primeiro"); s.mem[0] = "segundo"; transferencia._guarda("segundo")
        s.assertEqual(transferencia.ler(), "O que está copiado é: segundo"); s.assertEqual(transferencia.anterior(), "Antes você copiou: primeiro")
        s.assertEqual(transferencia.restaurar(), "Pronto, copiei de novo o anterior. É só colar."); s.assertEqual(s.mem[0], "primeiro")
    def test_texto_longo_link_e_vazio(s):
        s.mem[0] = " ".join(["x"] * 50); s.assertTrue(transferencia.ler().endswith("e mais 10 palavras"))
        s.mem[0] = "https://www.youtube.com/watch?v=abc"; s.assertEqual(transferencia.ler(), "É um link: youtube.com.")
        s.mem[0] = None; s.assertIn("não é texto", transferencia.ler())
    def test_historico_limitado_e_sem_repetir(s):
        for i in range(15): transferencia._guarda(f"t{i}")
        transferencia._guarda("t3"); s.assertEqual(len(transferencia.HIST), 10); s.assertEqual(transferencia.HIST[-1], "t3")
    def test_copiar_fala_e_selecao_em_jogo(s):
        transferencia.ULTIMA_FALA[0] = "Dá 42."; transferencia.copiar_fala(); s.assertEqual(s.mem[0], "Dá 42.")
        apertou = []; s.assertIn("anti-cheat", transferencia.copiar_selecao(lambda: True, lambda: apertou.append(1))); s.assertEqual(apertou, [])

class AreaDeTransferencia(unittest.TestCase):
    """colado() com um Windows de mentira: a área de transferência de verdade não é tocada."""
    def roda(s, texto=True, ocupada=0):
        import ctypes, acoes; from unittest import mock
        b = ctypes.create_unicode_buffer("oi, tudo bem?"); s.visto = visto = []
        u, k = mock.MagicMock(), mock.MagicMock()
        u.IsClipboardFormatAvailable.side_effect = lambda f: visto.append("pergunta") or texto
        def abre(h): visto.append("abre"); return visto.count("abre") > ocupada
        u.OpenClipboard.side_effect = abre; u.CloseClipboard.side_effect = lambda: visto.append("fecha"); u.GetClipboardData.return_value = 1; k.GlobalLock.return_value = ctypes.addressof(b)
        with mock.patch.object(acoes, "u32", u), mock.patch.object(acoes, "k32", k), mock.patch.object(acoes.time, "sleep", lambda t: visto.append(t)): return acoes.colado()
    def test_imagem_nem_abre(s):
        """O PrintScreen abre a área duas vezes seguidas: com imagem, o Jarvis não pode estar segurando ela."""
        s.assertIsNone(s.roda(texto=False)); s.assertEqual(s.visto, ["pergunta"])
    def test_texto_abre_e_fecha_uma_vez(s): s.assertEqual(s.roda(), "oi, tudo bem?"); s.assertEqual((s.visto.count("abre"), s.visto.count("fecha")), (1, 1))
    def test_ocupada_tenta_de_novo_e_nao_perde_o_texto(s):
        for n in (1, 3, 9):
            with s.subTest(n): s.assertEqual(s.roda(ocupada=n), "oi, tudo bem?"); s.assertEqual((s.visto.count("abre"), s.visto.count("fecha")), (n + 1, 1))
    def test_ocupada_sempre_desiste_em_meio_segundo(s): s.assertIsNone(s.roda(ocupada=99)); s.assertEqual((s.visto.count("abre"), s.visto.count("fecha")), (10, 0)); s.assertAlmostEqual(sum(x for x in s.visto if isinstance(x, float)), .5)

class Sensores(unittest.TestCase):
    def test_fps_escolhe_o_jogo(s):
        velho_apps, velho_frente = sensores.fps_apps, sensores._pid_da_frente
        try:
            sensores.fps_apps = lambda: [(1, "WhatsApp.Root.exe", 18.0), (2, "VALORANT-Win64-Shipping.exe", 287.4), (3, "Medal.exe", 30.0)]
            sensores._pid_da_frente = lambda: 99; s.assertEqual(sensores.fps(), "Valorant a 287 FPS.")
            sensores._pid_da_frente = lambda: 3; s.assertEqual(sensores.fps(), "Medal a 30 FPS.")  # o que está na frente
            sensores.fps_apps = lambda: None; s.assertIn("RivaTuner", sensores.fps())
            sensores.fps_apps = lambda: [(1, "WhatsApp.Root.exe", 18.0)]; sensores._pid_da_frente = lambda: 99; s.assertEqual(sensores.fps(), "Não tem jogo rodando agora pra medir o FPS.")
        finally: sensores.fps_apps, sensores._pid_da_frente = velho_apps, velho_frente
    def test_ping_le_saida_do_windows(s):
        saida = ("\r\nDisparando 1.1.1.1 com 32 bytes de dados:\r\nResposta de 1.1.1.1: bytes=32 tempo=12ms TTL=57\r\nResposta de 1.1.1.1: bytes=32 tempo=14ms TTL=57\r\n"
                 "Esgotado o tempo limite do pedido.\r\nResposta de 1.1.1.1: bytes=32 tempo=13ms TTL=57\r\n\r\nEstatísticas do Ping para 1.1.1.1:\r\n    Pacotes: Enviados = 4, Recebidos = 3, Perdidos = 1 (25% de\r\n             perda),\r\n").encode("cp850")
        velho = sensores.subprocess.run
        try:
            sensores.subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout=saida)
            s.assertEqual(sensores.ping(), "O ping está em 13 milissegundos até a internet, ótimo. Perdeu 25% dos pacotes.")
        finally: sensores.subprocess.run = velho
    def test_aviso_de_temperatura_uma_vez(s):
        ditos = []; cfg = {"limite_temp_gpu": 85, "limite_temp_cpu": 90}; sensores._AVISO.update(gpu=0.0, cpu=0.0, acima=set(), seguidas={})
        sensores.checa(cfg, ditos.append, (70, 92), 980); sensores.checa(cfg, ditos.append, (70, 70), 990); s.assertEqual(ditos, [])  # pico de um instante: não avisa
        sensores.checa(cfg, ditos.append, (86, 70), 1000); s.assertEqual(ditos, [])  # 1ª leitura quente: ainda não
        sensores.checa(cfg, ditos.append, (87, 70), 1020); sensores.checa(cfg, ditos.append, (87, 70), 1030)
        s.assertEqual(ditos, ["Atenção: a placa de vídeo chegou a 87 graus."])
        sensores.checa(cfg, ditos.append, (79, 70), 1040); sensores.checa(cfg, ditos.append, (86, 91), 1060); sensores.checa(cfg, ditos.append, (86, 91), 1080)  # esfriou e voltou a esquentar
        s.assertEqual(ditos[-1], "Atenção: a placa de vídeo chegou a 86 graus e o processador chegou a 91 graus.")
        sensores.checa(cfg, ditos.append, (86, 91), 1700); s.assertEqual(len(ditos), 3)  # 10 min depois ainda quente: lembra de novo

class Arquivos(unittest.TestCase):
    def test_ultimo_download_ignora_incompleto(s):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); (d / "foto.png").write_text("x"); time.sleep(0.05); (d / "setup.exe").write_text("x"); time.sleep(0.05); (d / "filme.mkv.crdownload").write_text("x")
            p = arquivos.ultimo_download(d); s.assertEqual(p.name, "setup.exe"); s.assertTrue(arquivos.perigoso(p))
    def test_procura_por_nome_sem_acento_e_pula_pastas_de_sistema(s):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); (d / "sub").mkdir(); (d / "node_modules").mkdir()
            (d / "Relatório Final.pdf").write_text("x"); (d / "sub" / "relatorio final v2.docx").write_text("x"); (d / "node_modules" / "relatorio final.js").write_text("x")
            s.assertEqual([p.name for p in arquivos.procurar("relatorio final", raizes_=[d])], ["Relatório Final.pdf", "relatorio final v2.docx"])
            s.assertEqual(arquivos.procurar("nada disso", raizes_=[d]), [])
    def test_programa_baixado_pergunta_antes(s):
        import acoes
        velho = arquivos.ultimo_download
        try:
            arquivos.ultimo_download = lambda *a: types.SimpleNamespace(name="setup.exe", suffix=".exe", is_file=lambda: True)
            s.assertEqual(acoes.pergunta_antes("arquivo", {"cmd": "ultimo", "acao": "abrir"}), "O último download é um programa, setup.exe. Abrir mesmo?")
            s.assertIsNone(acoes.pergunta_antes("arquivo", {"cmd": "ultimo", "acao": "mostrar"}))
        finally: arquivos.ultimo_download = velho

class Diario(unittest.TestCase):
    def test_resumo_e_salva(s):
        with tempfile.TemporaryDirectory() as d:
            diario.PASTA[0] = pathlib.Path(d); diario.DIA.clear()
            diario.registrar("VALORANT-Win64-Shipping.exe", True, 7800, "Música A — Artista X", 600)
            diario.registrar("Discord.exe", False, 3600, "Música B — Artista Y", 300); diario.registrar("chrome.exe", False, 1500); diario.registrar("LockApp.exe", False, 999)
            diario.pedido(); diario.pedido()
            r = diario.resumo()
            s.assertTrue(r.startswith("Hoje você usou o PC por 3 horas e 35 minutos. Mais usados: Valorant, duas horas e 10 minutos; Discord, uma hora; Chrome, 25 minutos. Jogou duas horas e 10 minutos."), r)
            s.assertTrue(r.endswith("E você falou comigo 2 vezes."))
            s.assertEqual(diario.resumo(foco="jogo"), "Hoje você jogou duas horas e 10 minutos de Valorant.")
            diario.salvar(); hoje = datetime.date.today().isoformat(); s.assertTrue((pathlib.Path(d) / f"{hoje}.json").exists())
            s.assertEqual(diario.carregar(hoje)["apps"]["discord"], 3600)
            s.assertEqual(diario.resumo(dia="ontem"), "De ontem eu não tenho registro.")
            diario.PASTA[0] = None; diario.DIA.clear()

class Mensagem(unittest.TestCase):
    def roda(s, titulo_depois="@joao - Discord", sim=True, jogo=False, foco_ok=True):
        feito = []; estado = {"titulo": "Discord"}
        def janelas(): return [(111, estado["titulo"], "Discord.exe")]
        def tecla(c):
            feito.append(("tecla", c))
            if c == "enter" and estado["titulo"] == "Discord": estado["titulo"] = titulo_depois
        velhos = mensagem.focar, mensagem.u32
        mensagem.focar = lambda h: foco_ok
        mensagem.u32 = types.SimpleNamespace(GetForegroundWindow=lambda: 111, GetWindowRect=lambda h, r: None, IsIconic=lambda h: False)
        try:
            r = mensagem.enviar("discord", "joão", "tô chegando", lambda p: feito.append(("pergunta", p)) or sim, lambda: jogo, janelas, lambda t: feito.append(("digita", t)), tecla, espera=0)
        finally: mensagem.focar, mensagem.u32 = velhos
        return r, feito
    def test_manda_depois_do_sim(s):
        r, f = s.roda(); s.assertEqual(r, "Mandei.")
        s.assertEqual(f, [("tecla", "ctrl+k"), ("digita", "joão"), ("tecla", "enter"), ("digita", "tô chegando"), ("pergunta", "Escrevi pra joao no Discord: tô chegando. Mando?"), ("tecla", "enter")])
    def test_nao_manda_sem_sim(s):
        r, f = s.roda(sim=False); s.assertIn("não mandei", r); s.assertEqual([x for x in f if x == ("tecla", "enter")], [("tecla", "enter")])  # só o Enter da busca
    def test_conversa_errada_nao_digita(s):
        r, f = s.roda(titulo_depois="#geral | Servidor - Discord"); s.assertIn("Não achei a conversa", r)
        s.assertNotIn(("digita", "tô chegando"), f); s.assertEqual(f[-1], ("tecla", "esc"))
    def test_mesma_conversa(s):
        for n, tt, ok in (("nossogrupo22", "@Nosso Grupo - Discord", True), ("joão", "@joao - Discord", True), ("Ana Paula", "@Ana - Discord", True), ("léo", "#geral | Servidor - Discord", False), ("nossogrupo22", "@Nosso Time - Discord", False), ("bia", "Amigos - Discord", False), ("léo", "Discord", False), ("", "@x - Discord", False)):
            with s.subTest(n + " / " + tt): s.assertEqual(mensagem.mesma_conversa(n, tt), ok)
    def test_jogo_e_foco(s):
        r, f = s.roda(jogo=True); s.assertIn("Tem jogo na tela", r); s.assertEqual(f, [])
        r, f = s.roda(foco_ok=False); s.assertIn("Não mandei nada", r); s.assertEqual(f, [])
    def test_ia_nao_manda(s):
        os.environ["JARVIS_DADOS"] = os.environ.get("JARVIS_DADOS") or tempfile.mkdtemp(); sys.argv = ["jarvis.py", "--texto"]
        import jarvis as J
        s.assertEqual(J.executar("mensagem", {"app": "discord", "nome": "x", "texto": "y"}, quieto=True), "mensagem só vale por pedido de voz")

class Ditado(unittest.TestCase):
    def test_escreve_ate_pronto(s):
        sys.argv = ["jarvis.py", "--texto"]; import jarvis as J, acoes
        falas = iter(["Bom dia, pessoal.", "Hoje tem reunião.", "apaga isso", "Amanhã tem reunião.", "nova linha", "Abraço. Pronto."])
        digitado, teclas, ditos = [], [], []
        velhos = builtins.input, acoes.digitar, acoes.tecla, acoes.em_jogo, J.falar
        builtins.input = lambda *_: next(falas); acoes.digitar = digitado.append; acoes.tecla = teclas.append; acoes.em_jogo = lambda: False; J.falar = ditos.append
        try: r = J.ditar()
        finally: builtins.input, acoes.digitar, acoes.tecla, acoes.em_jogo, J.falar = velhos
        s.assertEqual(digitado, ["Bom dia, pessoal.", " Hoje tem reunião.", " Amanhã tem reunião.", "Abraço."])
        s.assertEqual(teclas, ["backspace"] * len(" Hoje tem reunião.") + ["enter"])
        s.assertEqual(r, "Pronto, escrevi 3 frases.")
    def test_jogo_nao_escreve(s):
        sys.argv = ["jarvis.py", "--texto"]; import jarvis as J, acoes
        velhos = acoes.em_jogo, J.falar; acoes.em_jogo = lambda: True; ditos = []; J.falar = ditos.append
        try: s.assertEqual(J.ditar(), "jogo")
        finally: acoes.em_jogo, J.falar = velhos
        s.assertIn("anti-cheat", ditos[0])

if __name__ == "__main__": unittest.main()

class MusicaAleatoria(unittest.TestCase):
    def test_regra(s):
        for f in ("toca uma música aleatória pra mim no Spotify", "bota um som aleatório", "toca algo aleatório", "coloca uma música aleatória", "sorteia uma música", "toca uma música qualquer"):
            s.assertEqual(um(f), ("tocar", {"busca": "", "tipo": "aleatoria"}), f)
        s.assertEqual(um("toca aleatória do DJ Patrick")[1]["tipo"], "track")  # a música que se chama "Aleatória"
        s.assertEqual(um("toca alguma coisa")[1]["tipo"], "retomar")
    def test_retomar_diz_o_que_toca_e_mostra_a_capa(s):
        import spotify
        class R:
            def __init__(s2, st, d): s2.status_code, s2._d, s2.ok, s2.content = st, d, st < 300, b"x"
            def json(s2): return s2._d
        def api(cid, metodo, caminho, **k):
            if caminho == "/me/player": return R(200, {"item": {"name": "Faixa", "artists": [{"name": "Artista"}], "album": {"images": []}}})
            return R(204, {})
        capas = []; velhos = spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.SEM_PREMIUM, spotify.time.sleep
        spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.SEM_PREMIUM, spotify.time.sleep = api, lambda c: "dev", capas.append, False, lambda x: None
        try: r = spotify.tocar("", "retomar", "cid")
        finally: spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.SEM_PREMIUM, spotify.time.sleep = velhos
        s.assertEqual(r, "Tocando Faixa, de Artista."); s.assertEqual(len(capas), 1)
        s.assertEqual(um("coloque uma música pra mim"), ("tocar", {"busca": "", "tipo": "retomar"}))
    def test_sorteia_das_curtidas_e_liga_aleatorio(s):
        import spotify, json as J
        chamadas = []
        class R:
            def __init__(s2, st, d): s2.status_code, s2._d, s2.ok, s2.content = st, d, st < 300, b"x"
            def json(s2): return s2._d
        def api(cid, metodo, caminho, **k):
            chamadas.append((metodo, caminho, k.get("params", {}).get("offset"), (k.get("json") or {}).get("offset")))
            if caminho == "/me/tracks": return R(200, {"total": 50, "items": [{"track": {"uri": "spotify:track:abc", "name": "Faixa", "artists": [{"name": "Artista"}]}}]})
            if caminho == "/me": return R(200, {"id": "eu"})
            return R(204, {})
        velhos = spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.ARQ, spotify.SEM_PREMIUM
        with tempfile.TemporaryDirectory() as d:
            arq = pathlib.Path(d) / "t.json"; arq.write_text(J.dumps({"scope": spotify.ESCOPOS}))
            spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.ARQ, spotify.SEM_PREMIUM = api, lambda c: "dev", lambda it: None, arq, False
            try: r = spotify.tocar("", "aleatoria", "cid")
            finally: spotify._api, spotify._dispositivo, spotify._baixa_capa, spotify.ARQ, spotify.SEM_PREMIUM = velhos
        s.assertEqual(r, "Tocando Faixa, de Artista, sorteada das suas curtidas.")
        s.assertIn(("PUT", "/me/player/shuffle", None, None), chamadas)
        s.assertIn(("PUT", "/me/player/play", None, {"uri": "spotify:track:abc"}), chamadas)  # começa pela sorteada, dentro das curtidas
        s.assertTrue(any(c[1] == "/me/tracks" and c[2] is not None for c in chamadas))
