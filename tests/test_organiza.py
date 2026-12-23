"""Organizar pasta por voz: dezenas de jeitos de pedir, e nunca apagar nem passar por cima de arquivo nenhum."""
import json, os, pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import acoes, comandos, organiza as O

R = lambda p: [("organizar", {"pasta": p})]
CASOS = {
    "downloads": """
        organize a minha pasta downloads | organiza a minha pasta downloads | organiza minha pasta de downloads | organiza a pasta downloads | organizar pasta downloads | organiza meus downloads | organiza os downloads
        organiza a downloads | organiza downloads | organiza a minha pasta de download | organize os arquivos da pasta downloads | organiza os arquivos do download | arruma a pasta downloads | arruma minha pasta de downloads
        arruma meus downloads | arrume a pasta de downloads | ajeita a pasta downloads | ajeita meus downloads | ordena a pasta downloads | separa os arquivos da pasta downloads | separa meus downloads por tipo
        separa os downloads em pastas | classifica os arquivos da downloads | categoriza a pasta downloads | põe ordem na pasta downloads | coloca ordem na minha pasta downloads | bota ordem nos downloads | bota uma ordem na pasta downloads
        deixa a pasta downloads organizada | deixa meus downloads organizados | deixa minha pasta de downloads arrumada | dá uma organizada na pasta downloads | dá uma organizada nos meus downloads | dá uma arrumada na pasta downloads
        dá uma ajeitada na pasta de downloads | dá uma geral na pasta downloads | dá uma limpa na pasta downloads | faz uma faxina na pasta downloads | faz uma limpeza na pasta downloads | limpa a pasta downloads | limpa meus downloads
        mano, organiza minha pasta downloads | cara, organiza a pasta downloads aí | organiza a pasta downloads pra mim | organiza minha pasta downloads por favor | você pode organizar minha pasta downloads | pode organizar a pasta downloads
        consegue organizar minha pasta de downloads | quero que você organize minha pasta downloads | queria que você organizasse a pasta downloads | preciso que você organize meus downloads | Jarvis, organiza minha pasta downloads
        organiza as coisas que eu baixei | organiza os arquivos que eu baixei | arruma os arquivos baixados | organiza a pasta de transferências | reorganiza a pasta downloads | organiza a pasta downloads do meu pc
        organiza minha pasta dowloads | organiza a pasta donloads | tem como organizar minha pasta downloads | vai lá e organiza a pasta downloads | então organiza a pasta downloads agora | organiza tudo na pasta downloads""",
    "desktop": """
        organiza minha área de trabalho | organiza a área de trabalho | arruma minha área de trabalho | arruma a área de trabalho | dá uma organizada na área de trabalho | dá uma arrumada na minha área de trabalho
        organiza os arquivos da área de trabalho | organiza meu desktop | arruma o desktop | separa os arquivos da área de trabalho em pastas | põe ordem na área de trabalho | deixa minha área de trabalho organizada
        ajeita a área de trabalho | faz uma faxina na área de trabalho | você pode organizar minha área de trabalho | organiza a pasta área de trabalho pra mim | organiza as coisas da área de trabalho""",
    "documentos": "organiza a pasta documentos | organiza minha pasta de documentos | arruma a pasta documentos | organiza os arquivos da pasta documentos | dá uma organizada na pasta documentos | separa os arquivos da pasta documentos",
    "imagens": "organiza a pasta imagens | organiza minha pasta de imagens | arruma a pasta de fotos | organiza minha pasta de fotos | organiza os arquivos da pasta imagens",
    "videos": "organiza a pasta vídeos | organiza minha pasta de vídeos | arruma a pasta de vídeos",
    "musicas": "organiza a pasta músicas | organiza minha pasta de músicas | arruma a pasta de músicas",
    "": "organiza minha pasta | organiza uma pasta | organiza meus arquivos | arruma meus arquivos | organiza os arquivos | organiza uma pasta pra mim | organiza as pastas",
}
DESFAZ = """desfaz a organização | desfaça a organização | desfazer a organização | desfaz a organização da pasta downloads | desfaz a organização dos downloads | cancela a organização da pasta | desfaz a arrumação
    volta os arquivos como estavam | volta a pasta downloads como estava | volta a pasta downloads como era | põe os arquivos de volta, volta tudo pro lugar na pasta | volta os arquivos pro lugar | volta os arquivos pra onde estavam
    desorganiza a pasta downloads | reverte a organização | volta minha área de trabalho como estava | desfaz a organização aí | desfaz essa organização que você fez | volta os arquivos de volta pro lugar"""
NAO = """abre a pasta downloads | abre meus downloads | qual foi o último download | abre o último download | como eu organizo a pasta downloads? | qual o melhor jeito de organizar a pasta downloads? | organiza meu dia | organiza minha agenda
    organiza minhas ideias | organiza a playlist | organiza as janelas | arruma a janela | apaga a pasta downloads | apaga tudo da pasta downloads | deleta meus downloads | limpa a lixeira | esvazia a lixeira | quantos arquivos tem na downloads
    organiza minhas músicas | toca música | separa uma música boa | limpa o histórico | desfaz | volta | volta a música | organiza esse texto | mostra a área de trabalho | minimiza tudo | baixa o volume | arruma o texto | procura o arquivo contrato"""
frases = lambda t: [f.strip() for l in t.strip().split("\n") for f in l.split("|") if f.strip()]

class Fala(unittest.TestCase):
    def test_dezenas_de_jeitos(s):
        for p, t in CASOS.items():
            for f in frases(t):
                with s.subTest(f): s.assertEqual(comandos.interpretar(f), R(p))
    def test_desfazer(s):
        for f in frases(DESFAZ):
            with s.subTest(f): s.assertEqual(comandos.interpretar(f), [("organizar", {"cmd": "desfazer"})])
    def test_o_que_nao_e(s):
        for f in frases(NAO):
            with s.subTest(f): s.assertNotIn("organizar", [a for a, _ in comandos.interpretar(f) or []])

class Pasta(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.p = pathlib.Path(t.name) / "Downloads"; s.p.mkdir()
        for alvo, novo in ((O.arquivos, "downloads"),): m = mock.patch.object(alvo, novo, lambda: s.p); m.start(); s.addCleanup(m.stop)
        m = mock.patch.object(O, "ARQ", [pathlib.Path(t.name) / "organizado.json"]); m.start(); s.addCleanup(m.stop)
    def poe(s, *nomes):
        for n in nomes: q = s.p / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(n, "utf-8")
    def tudo(s): return {str(q.relative_to(s.p)).replace("\\", "/"): q.read_text("utf-8") for q in s.p.rglob("*") if q.is_file()}

    def test_separa_e_desfaz_igualzinho(s):
        s.poe("foto.PNG", "nota.pdf", "clipe.mp4", "som.mp3", "jogo.zip", "instala.exe", "coisa.qqq", "sem extensao", "Meu projeto/dentro.txt"); antes = s.tudo()
        s.assertEqual(O.pergunta("downloads"), "Tem 8 arquivos soltos na Downloads: 2 de outros tipos, 1 imagem, 1 vídeo, 1 áudio, 1 documento, 1 compactado e 1 programa. Separo em pastas por tipo, sem apagar nada?")
        r = O.organizar("downloads"); s.assertTrue(r.startswith("Pronto, separei 8 arquivos em 7 pastas."), r)
        s.assertEqual(set(s.tudo()), {"Imagens/foto.PNG", "Documentos/nota.pdf", "Vídeos/clipe.mp4", "Músicas/som.mp3", "Compactados/jogo.zip", "Programas/instala.exe", "Outros/coisa.qqq", "Outros/sem extensao", "Meu projeto/dentro.txt"})
        s.assertIsNone(O.pergunta("downloads")); s.assertEqual(O.organizar("downloads"), "Não tem arquivo solto na Downloads, já está tudo em pastas.")
        s.assertEqual(O.desfazer(), "Pronto, 8 arquivos voltaram pro lugar."); s.assertEqual(s.tudo(), antes); s.assertEqual([q.name for q in s.p.iterdir() if q.is_dir()], ["Meu projeto"])
        s.assertEqual(O.desfazer(), "Não tem organização minha pra desfazer.")
    def test_mesmo_nome_nao_passa_por_cima(s):
        s.poe("a.png", "Imagens/a.png"); (s.p / "a.png").write_text("novo", "utf-8"); O.organizar("downloads")
        s.assertEqual(s.tudo(), {"Imagens/a.png": "Imagens/a.png", "Imagens/a (2).png": "novo"}); O.desfazer(); s.assertEqual(s.tudo(), {"Imagens/a.png": "Imagens/a.png", "a.png": "novo"})
    def test_o_que_fica_quieto(s):
        s.poe("baixando.crdownload", "metade.part", "atalho.lnk", "site.url", "desktop.ini", ".oculto", "~$aberto.docx"); os.system(f'attrib +h "{s.p / "metade.part"}"')
        s.assertIsNone(O.pergunta("downloads")); antes = set(s.tudo()); O.organizar("downloads"); s.assertEqual(set(s.tudo()), antes); s.assertEqual([q for q in s.p.iterdir() if q.is_dir()], [])
    def test_arquivo_aberto_fica_no_lugar(s):
        s.poe("a.png", "b.png"); f = open(s.p / "a.png", "r+b"); 
        try: r = O.organizar("downloads")
        finally: f.close()
        s.assertIn("separei 1 arquivo em 1 pasta. 1 ficou no lugar, porque está aberto", r); s.assertEqual(set(s.tudo()), {"a.png", "Imagens/b.png"})
    def test_desfazer_com_arquivo_que_sumiu(s):
        s.poe("a.png", "b.png"); O.organizar("downloads"); os.remove(s.p / "Imagens/a.png")
        s.assertEqual(O.desfazer(), "Pronto, 1 arquivo voltou pro lugar. Um eu não achei mais onde tinha deixado."); s.assertEqual(set(s.tudo()), {"b.png"})
    def test_pergunta_antes(s):
        s.poe("a.png"); s.assertIn("sem apagar nada?", acoes.pergunta_antes("organizar", {"pasta": "downloads"})); s.assertIsNone(acoes.pergunta_antes("organizar", {"cmd": "desfazer"}))
        s.assertEqual(O.comando(pasta=""), "Organizar qual pasta?")

if __name__ == "__main__": unittest.main()
