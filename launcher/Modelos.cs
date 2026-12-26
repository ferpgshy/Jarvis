// As IAs locais que a pessoa pode escolher, e a página em que ela escolhe. A lista vem do modelos_ia.py.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

class ModeloIA
{
    public string Id, Nome, Feita, Lema = "", Ganha, Perde, Notas = ""; public double GB, Mem;  // GB: o que baixa. Mem: quanto ocupa na memória trabalhando
    public string[] Testada = null;  // feita por terceiros: o SHA-256 de cada parte da que foi testada. Só entra se for exatamente ela
}

// quatro barrinhas em vez de um monte de número: rapidez, conversa, Code e voz. O número exato fica no balãozinho
class Medidores : Control
{
    readonly KeyValuePair<string, int>[] v;
    public Medidores(ModeloIA m)
    {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.SupportsTransparentBackColor, true); TabStop = false;
        var n = Regex.Matches(m.Notas, @"\d+").Cast<Match>().Select(x => int.Parse(x.Value)).ToArray(); Func<string, int, KeyValuePair<string, int>> p = (k, x) => new KeyValuePair<string, int>(k, Math.Min(100, x));
        v = n.Length < 7 ? new KeyValuePair<string, int>[0] : new[] { p("Rapidez", n[6] * 100 / 110), p("Conversa", n[0] * 100 / n[1]), p("Code", n[2] * 100 / n[3]), p("Voz", n[4] * 100 / n[5]) };
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias; if (v.Length == 0) return;
        float vao = Height * 0.8f, alt = Math.Max(3, Height * 0.2f), y = (Height - alt) / 2;
        var ts = v.Select(q => TextRenderer.MeasureText(g, q.Key, Font, Size, TextFormatFlags.NoPadding).Width + Height * 0.4f).ToArray(); float b = Math.Max(10, (Width - vao * 3 - ts.Sum()) / 4), x = 0;  // as quatro do mesmo tamanho: dá pra comparar uma com a outra
        for (int i = 0; i < 4; x += ts[i] + b + vao, i++)
        {
            float t = ts[i];
            TextRenderer.DrawText(g, v[i].Key, Font, new Rectangle((int)x, 0, (int)t + 2, Height), Cor.Sub, TextFormatFlags.NoPadding | TextFormatFlags.VerticalCenter | TextFormatFlags.Left);
            using (var f = new SolidBrush(Color.FromArgb(44, 44, 52))) g.FillRectangle(f, x + t, y, b, alt);
            using (var f = new SolidBrush(Cor.Ciano)) g.FillRectangle(f, x + t, y, b * v[i].Value / 100, alt);
        }
    }
}

static partial class IAs  // a lista fica em ListaIAs.cs
{
    public static ModeloIA Ficha(string id) { return Todas.FirstOrDefault(m => m.Id == id) ?? new ModeloIA { Id = id, Nome = id, Feita = "escolhida no config.json", Ganha = "", Perde = "", GB = 0, Mem = id.ToLower().Contains("9b") ? 6.5 : 4.2 }; }
    public static string Baixa(ModeloIA m) { return m.GB > 0 ? Numero(m.GB) + " GB" : "a IA"; }
    public static string Numero(double v) { return v.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture).Replace('.', ','); }
    /// O que foi baixado é o mesmo que foi testado? O Ollama confere cada parte com o número dela; aqui se confere se os números são os de sempre.
    public static bool EhATestada(string id, string manifesto)
    {
        var t = Ficha(id).Testada; if (t == null) return true;
        var achou = Regex.Matches(manifesto, "sha256:([0-9a-f]{64})").Cast<Match>().Select(m => m.Groups[1].Value).Distinct().ToList(); return t.All(achou.Contains) && achou.All(x => LISTAS.Contains(x) || t.Contains(x));
    }
    /// Cabe inteira na placa deste PC? 0 = a IA não usa placa aqui, 1 = cabe, 2 = um pedaço fica no processador. O Windows e os programas abertos já ocupam uns 1,5 GB dela.
    public static int NaPlaca(ModeloIA m) { return !N.PlacaUsavel() ? 0 : m.Mem + 1.5 <= N.PlacaDeVideoGB() ? 1 : 2; }
}

partial class Janela
{
    // ---------- IA local: qual IA responde na voz, no chat e no Code ----------
    Label lIA; Botao bIAacao, bIApara; Barra barraIA; Cartao cIA; bool erroIA; readonly List<CartaoIA> cartoesIA = new List<CartaoIA>();
    class CartaoIA { public ModeloIA M; public Cartao C; public Label Cabe; public Botao Usar; }

    void MontaIA()
    {
        pIA = Pagina(); pIA.AutoScroll = true; pIA.HandleCreated += (s, e) => TemaEscuro(pIA); if (pIA.IsHandleCreated) TemaEscuro(pIA);
        int W = pIA.Width - S(22), col = (W - S(16)) / 2, alt = S(166);  // a página rola: sobra a faixa da barra
        Rotulo(pIA, "IA local", 20, true, Cor.Texto, 0, 0, S(300), S(40));
        Rotulo(pIA, "Escolha a IA que responde na voz, no chat e no Code. Todas rodam dentro deste PC, de graça e sem limite de uso.", 9.5f, false, Cor.Sub, S(2), S(40), W, S(20));

        // o andamento: instalar, baixar, trocar
        cIA = new Cartao { Location = new Point(0, S(72)), Size = new Size(W, S(72)) }; pIA.Controls.Add(cIA);
        lIA = Rotulo(cIA, "", 10.5f, true, Cor.Texto, S(18), S(14), W - S(240), S(22)); barraIA = new Barra { Location = new Point(S(18), S(46)), Size = new Size(W - S(240), S(6)) }; cIA.Controls.Add(barraIA);
        bIAacao = NovoBotao(cIA, "", Botao.Estilo.Principal, W - S(204), S(16), S(186), S(40), 10.5f); bIAacao.Click += (s, e) => AcaoIA();
        bIApara = NovoBotao(cIA, "Parar", Botao.Estilo.Normal, W - S(204), S(16), S(186), S(40), 10); bIApara.Click += (s, e) => { bIApara.Enabled = false; N.ParaDeBaixar(); };

        for (int i = 0; i < IAs.Todas.Length; i++)
        {
            var m = IAs.Todas[i]; var c = new Cartao { Location = new Point(i % 2 * (col + S(16)), S(160) + i / 2 * (alt + S(14))), Size = new Size(col, alt), Tag = m.Id }; pIA.Controls.Add(c);
            var k = new CartaoIA { M = m, C = c }; cartoesIA.Add(k); int bw = S(132), dentro = col - S(36);
            Rotulo(c, m.Nome, 12, true, Cor.Texto, S(18), S(14), dentro - bw - S(10), S(24)); Rotulo(c, m.Lema, 9, false, Cor.Sub, S(18), S(38), dentro - bw - S(10), S(18));
            k.Usar = NovoBotao(c, "", Botao.Estilo.Normal, col - S(18) - bw, S(15), bw, S(34), 9.5f); k.Usar.Click += (s, e) => EscolheIA(m); k.Usar.AccessibleDescription = "Usar a IA " + m.Nome;
            GanhaPerde(c, m.Ganha, m.Perde, S(18), S(68), dentro);
            var med = new Medidores(m) { Location = new Point(S(18), S(110)), Size = new Size(dentro, S(20)), Font = Desenho.Fonte(8.5f, false), BackColor = c.BackColor, AccessibleName = m.Notas }; c.Controls.Add(med); new ToolTip().SetToolTip(med, m.Notas);
            var feita = Rotulo(c, "por " + m.Feita, 8.5f, false, Cor.Sub, S(18), S(134), dentro, S(17)); int lf = TextRenderer.MeasureText(feita.Text, feita.Font).Width + S(4); feita.Width = lf; feita.Left = S(18) + dentro - lf; feita.TextAlign = ContentAlignment.MiddleRight;
            k.Cabe = Rotulo(c, "", 8.5f, false, Cor.Sub, S(18), S(134), dentro - lf - S(8), S(17));
        }
        int pe = S(160) + (IAs.Todas.Length + 1) / 2 * (alt + S(14));
        Rotulo(pIA, "As notas são da mesma prova pra todas, feita com o Jarvis numa RTX 5070: perguntas no chat, pedidos no Code e pedidos por voz.\nA nota de voz é só da IA. No dia a dia, a maioria dos comandos é resolvida por regra, antes dela, e sai igual com qualquer uma.", 8.5f, false, Cor.Sub, S(2), pe, W, S(38));
    }

    bool IaPronta() { return N.OllamaInstalado() && N.ModeloIAInstalado(); }
    bool IaLigada() { var c = Convert.ToString(N.ConfigEfetiva("cerebro")); return c == "local" || (c == "auto" && IaPronta()); }

    void AcaoIA()
    {
        if (ocupado) return; if (IaPronta()) { N.SalvarConfig("cerebro", "local"); AtualizaIA(); return; }
        BaixaIA(N.ModeloAtual());
    }

    void EscolheIA(ModeloIA m)
    {
        if (ocupado || m.Id == N.ModeloAtual() && IaPronta()) return; bool tem = N.ModeloInstalado(m.Id);
        var cabe = IAs.NaPlaca(m) == 2 ? "\n\nEla não cabe inteira na placa de vídeo deste PC: um pedaço fica no processador, e ela responde bem mais devagar." : "";
        var texto = "Trocar pra IA " + m.Nome + "?\n\nGanha: " + m.Ganha + "\nPerde: " + m.Perde + cabe + "\n\n" + (tem ? "Ela já está neste PC." : "Baixa " + IAs.Baixa(m) + ". A de hoje continua funcionando até a nova ficar pronta.") + " Depois da troca, a de hoje é apagada pra não ocupar espaço.";
        if (MessageBox.Show(this, texto, "Jarvis", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes) BaixaIA(m.Id);
    }

    void BaixaIA(string id)
    {
        ocupado = true; erroIA = false; barraIA.Valor = 0; bIApara.Enabled = true; lIA.ForeColor = Cor.Texto; lIA.Text = "Preparando"; Extras(N.Instalado()); AtualizaIA(); pIA.AutoScrollPosition = Point.Empty;
        Action<string> msg = m => BeginInvoke((Action)(() => lIA.Text = m)); Action<double> prog = p => BeginInvoke((Action)(() => barraIA.Valor = p));
        Task.Factory.StartNew(() =>
        {
            string erro = null; bool parou = false;
            try { N.InstalarIA(msg, prog, id); }
            catch (OperationCanceledException) { parou = true; }
            catch (Exception ex) { N.Log("ERRO IA: " + ex); erro = ex.Message; }
            BeginInvoke((Action)(() =>
            {
                ocupado = false; Extras(N.Instalado()); erroIA = erro != null || parou;
                if (parou) { lIA.ForeColor = Cor.Sub; lIA.Text = "Parei de baixar. O que já veio fica guardado, e continua daí na próxima."; }
                else if (erro != null) { lIA.ForeColor = Cor.Vermelho; lIA.Text = erro; }
                AtualizaIA();
            }));
        }, TaskCreationOptions.LongRunning);
    }

    void AtualizaIA()
    {
        bool pronta = IaPronta(), ligada = IaLigada(); var atual = N.ModeloAtual(); var minha = IAs.Ficha(atual);
        barraIA.Visible = bIApara.Visible = ocupado; bIAacao.Visible = !ocupado && !(pronta && ligada); bIAacao.Text = pronta ? "Ligar a IA" : "Instalar · " + IAs.Baixa(minha);
        if (!ocupado && !erroIA) { lIA.ForeColor = pronta && ligada ? Cor.Verde : Cor.Texto; lIA.Text = pronta ? (ligada ? "Usando a " + minha.Nome + ". Pode perguntar o que quiser." : "A IA está instalada, mas desligada.") : "Falta baixar a IA. Dá pra continuar usando o PC enquanto baixa."; }
        lIA.Top = ocupado ? S(14) : (cIA.Height - lIA.Height) / 2;
        foreach (var k in cartoesIA)
        {
            bool usa = k.M.Id == atual && pronta, tem = N.ModeloInstalado(k.M.Id); int placa = IAs.NaPlaca(k.M);
            k.Usar.Text = usa ? "Em uso" : tem ? "Usar" : "Baixar " + IAs.Baixa(k.M); k.Usar.Enabled = !usa && !ocupado; k.C.Borda = usa ? Cor.Ciano : Color.FromArgb(34, 34, 42); k.C.Invalidate();
            k.Cabe.ForeColor = placa == 1 ? Cor.Verde : placa == 2 ? Cor.Amarelo : Cor.Sub;
            k.Cabe.Text = placa == 1 ? "Cabe inteira na sua placa de vídeo" : placa == 2 ? "Não cabe inteira na sua placa: bem mais lenta neste PC" : "Neste PC roda no processador e ocupa uns " + IAs.Numero(k.M.Mem) + " GB da RAM";
        }
    }

    void AbreIA() { if (!ocupado) erroIA = false; AtualizaIA(); Mostra(pIA); }
}
