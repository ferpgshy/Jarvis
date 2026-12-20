// Aba Clipes: o programa de captura favorito, as teclas que o Jarvis aperta, as falas que ele aceita (fixas) e os atalhos dos outros programas.
// Quem lê e mexe nos outros programas é o captura.py; aqui é só a tela.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

class AppClipe
{
    public string Id, Nome, Art; public Color Cor; public Dictionary<string, string> Fabrica; public Image Icone; public bool Tem, Aberto, Desligado;
    public string No { get { return "n" + Art; } } public string Do { get { return "d" + Art; } }
}

/// Uma linha da lista: ícone, nome, situação e a estrela. Clicar escolhe como favorito.
class LinhaClipe : Control
{
    public AppClipe A; public bool Favorito; public float K = 1; public int Reserva; bool sobre;
    public LinhaClipe() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); Cursor = Cursors.Hand; AccessibleRole = AccessibleRole.RadioButton; }
    protected override void OnMouseEnter(EventArgs e) { sobre = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { sobre = false; Invalidate(); base.OnMouseLeave(e); }
    static Color Mistura(Color a, Color b, float p) { return Color.FromArgb((int)(a.R * p + b.R * (1 - p)), (int)(a.G * p + b.G * (1 - p)), (int)(a.B * p + b.B * (1 - p))); }
    public Color Fundo { get { return Favorito ? Mistura(A.Cor, Cor.Cartao, 0.10f) : Cor.Cartao; } }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); float k = K; int h = Height;
        using (var p = Desenho.Arredondado(new RectangleF(0.5f, 0.5f, Width - 1.5f, h - 1.5f), 13 * k)) using (var b = new SolidBrush(Fundo)) using (var c = new Pen(Favorito ? A.Cor : sobre ? Color.FromArgb(74, 74, 85) : Color.FromArgb(34, 34, 42))) { g.FillPath(b, p); g.DrawPath(c, p); }
        float L = 32 * k, x = 14 * k, y = (h - L) / 2;
        if (A.Icone != null) { g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.DrawImage(A.Icone, new RectangleF(x, y, L, L)); }
        else using (var p = Desenho.Arredondado(new RectangleF(x, y, L, L), 7 * k)) using (var b = new SolidBrush(A.Cor)) g.FillPath(b, p);
        int tx = (int)(x + L + 13 * k), fim = Width - Reserva; var u = TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis | TextFormatFlags.NoPadding;
        using (var f = Desenho.Fonte(10.5f, true)) TextRenderer.DrawText(g, A.Nome, f, new Rectangle(tx, (int)(8 * k), fim - tx - (int)(160 * k), (int)(21 * k)), A.Tem ? Cor.Texto : Color.FromArgb(120, 120, 128), u);
        using (var f = Desenho.Fonte(9, false)) TextRenderer.DrawText(g, !A.Tem ? "Não está instalado" : A.Id == "xbox" ? "Vem no Windows" : A.Aberto ? "Aberto agora" : "Instalado", f, new Rectangle(tx, (int)(29 * k), fim - tx - (int)(160 * k), (int)(18 * k)), Cor.Sub, u);
        float ex = fim - 30 * k, ey = h / 2f;
        using (var f = Desenho.Fonte(9.5f, false)) TextRenderer.DrawText(g, Favorito ? "Seu favorito" : A.Tem ? "Usar este" : "", f, new Rectangle((int)(ex - 128 * k), 0, (int)(116 * k), h), Favorito ? Cor.Texto : Color.FromArgb(140, 140, 149), TextFormatFlags.Right | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
        if (!A.Tem) return;
        var pts = new PointF[10]; for (int i = 0; i < 10; i++) { double a = -Math.PI / 2 + i * Math.PI / 5; float r = (i % 2 == 0 ? 9.2f : 4.1f) * k; pts[i] = new PointF(ex + r * (float)Math.Cos(a) + 6 * k, ey + r * (float)Math.Sin(a)); }
        using (var p = new Pen(Favorito ? A.Cor : Color.FromArgb(112, 112, 122), 1.5f * k) { LineJoin = LineJoin.Round }) { if (Favorito) using (var b = new SolidBrush(A.Cor)) g.FillPolygon(b, pts); g.DrawPolygon(p, pts); }
    }
}

/// As falas aceitas, em etiquetas que quebram de linha. Só mostra: ninguém edita.
class Etiquetas : Control
{
    public List<string> Falas = new List<string>(); public int Mostra = 8; public float K = 1;
    public Etiquetas() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); }
    readonly Font f = Desenho.Fonte(9.2f, false);
    /// Posição de cada etiqueta; devolve a altura. fimX/fimY: onde entra o botão "ver todos".
    public int Arruma(int larg, List<Rectangle> caixas, out Point fim, int botao)
    {
        int x = 0, y = 0, h = (int)(25 * K), v = (int)(6 * K), n = Math.Min(Mostra, Falas.Count);
        for (int i = 0; i < n; i++)
        {
            int w = TextRenderer.MeasureText(Falas[i], f, Size.Empty, TextFormatFlags.NoPadding).Width + (int)(18 * K);
            if (x > 0 && x + w > larg) { x = 0; y += h + v; }
            if (caixas != null) caixas.Add(new Rectangle(x, y, w, h)); x += w + v;
        }
        if (x > 0 && x + botao > larg) { x = 0; y += h + v; }
        fim = new Point(x, y); return y + h;
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); var cs = new List<Rectangle>(); Point fim; Arruma(Width, cs, out fim, 0);
        using (var b = new SolidBrush(Color.FromArgb(31, 31, 37)))
            for (int i = 0; i < cs.Count; i++)
            {
                if (!e.ClipRectangle.IntersectsWith(cs[i])) continue;
                using (var p = Desenho.Arredondado(cs[i], 7 * K)) g.FillPath(b, p);
                TextRenderer.DrawText(g, Falas[i], f, cs[i], Color.FromArgb(220, 220, 226), TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
            }
    }
}

partial class Janela
{
    Panel pClipes, rolaClipes; NavItem navClipes; Cartao cAceito, cOutros; Chave chOutros; readonly List<LinhaClipe> linhasClipe = new List<LinhaClipe>(); Dictionary<string, List<string>> falasClipe; Dictionary<string, string> noMedal = new Dictionary<string, string>();
    readonly HashSet<string> tudoAberto = new HashSet<string>(); bool mexendoClipes;
    static Dictionary<string, string> F(params string[] p) { var d = new Dictionary<string, string>(); for (int i = 0; i < p.Length; i += 2) d[p[i]] = p[i + 1]; return d; }
    readonly List<AppClipe> appsClipe = new List<AppClipe> {  // os mesmos do captura.py
        new AppClipe { Id = "medal", Nome = "Medal", Art = "o", Cor = Color.FromArgb(233, 233, 231), Fabrica = F("clipar", "alt+f8", "marcar", "f8", "gravar", "alt+f7") },
        new AppClipe { Id = "nvidia", Nome = "NVIDIA App", Art = "o", Cor = Color.FromArgb(118, 185, 0), Fabrica = F("clipar", "alt+f10", "gravar", "alt+f9") },
        new AppClipe { Id = "amd", Nome = "AMD Software", Art = "o", Cor = Color.FromArgb(255, 51, 85), Fabrica = F("clipar", "ctrl+shift+s", "gravar", "") },
        new AppClipe { Id = "xbox", Nome = "Xbox Game Bar", Art = "o", Cor = Color.FromArgb(155, 240, 11), Fabrica = F("clipar", "win+alt+g", "gravar", "win+alt+r") },
        new AppClipe { Id = "steam", Nome = "Steam", Art = "a", Cor = Color.FromArgb(102, 192, 244), Fabrica = F("marcar", "ctrl+f12", "gravar", "ctrl+f11") } };
    static readonly string[][] ACOES_CLIPE = { new[] { "clipar", "Clipar" }, new[] { "marcar", "Marcar" }, new[] { "gravar", "Começar a gravar" }, new[] { "parar", "Parar de gravar" } };

    AppClipe FavoritoClipe() { var f = Convert.ToString(N.ConfigEfetiva("clipe_app") ?? ""); return appsClipe.FirstOrDefault(a => a.Id == f); }
    string TeclaClipe(AppClipe a, string acao)
    {
        var t = N.ConfigEfetiva("clipe_teclas") as Dictionary<string, object>; object d; var m = t != null && t.TryGetValue(a.Id, out d) ? d as Dictionary<string, object> : null; object v;
        return m != null && m.TryGetValue(acao, out v) ? Convert.ToString(v) : a.Fabrica[acao];
    }
    void SalvaTeclaClipe(AppClipe a, string acao, string combo)
    {
        var t = N.ConfigEfetiva("clipe_teclas") as Dictionary<string, object> ?? new Dictionary<string, object>(); object d;
        var m = t.TryGetValue(a.Id, out d) && d is Dictionary<string, object> ? (Dictionary<string, object>)d : new Dictionary<string, object>(); m[acao] = combo; t[a.Id] = m; N.SalvarConfig("clipe_teclas", t);
    }
    static string Bonita(string c) { return c.Length == 0 ? "sem tecla" : string.Join(" + ", c.Split('+').Select(p => p.Length <= 3 ? p.ToUpper() : char.ToUpper(p[0]) + p.Substring(1))); }

    void MontaClipes()
    {
        pClipes = Pagina(); var W = pClipes.Width;
        Rotulo(pClipes, "Clipes", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pClipes, "Escolha o programa que você usa. O Jarvis aperta as teclas dele e a ilha fica com a cara dele.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        rolaClipes = new Panel { Location = new Point(0, S(78)), Size = new Size(W + S(22), pClipes.Height - S(78)), BackColor = Cor.Fundo, AutoScroll = true }; pClipes.Width = W + S(22); pClipes.Controls.Add(rolaClipes);
        rolaClipes.HandleCreated += (s, e) => TemaEscuro(rolaClipes); if (rolaClipes.IsHandleCreated) TemaEscuro(rolaClipes);
        for (int i = 0; i < appsClipe.Count; i++)
        {
            var a = appsClipe[i]; var l = new LinhaClipe { A = a, K = k, Reserva = S(118), Location = new Point(0, i * S(62)), Size = new Size(W, S(55)), AccessibleName = a.Nome }; rolaClipes.Controls.Add(l); linhasClipe.Add(l);
            var b = new Botao { Text = "Teclas", Location = new Point(W - S(106), S(11)), Size = new Size(S(92), S(33)), Font = Desenho.Fonte(9, false), AccessibleName = "Teclas " + a.Do + " " + a.Nome }; l.Controls.Add(b);
            b.Click += (s, e) => MostraTeclas(a); l.Click += (s, e) => EscolheClipe(a);
        }
        cAceito = new Cartao { Location = new Point(0, appsClipe.Count * S(62) + S(8)), Size = new Size(W, S(300)) }; rolaClipes.Controls.Add(cAceito);
        cOutros = new Cartao { Location = new Point(0, 0), Size = new Size(W, S(200)) }; rolaClipes.Controls.Add(cOutros);
    }

    void AbreClipes()
    {
        Mostra(pClipes); DesenhaClipes(); PerguntaClipes("estado");
    }

    /// Roda o captura.py em segundo plano e redesenha com a resposta ("CLIPES {json}").
    void PerguntaClipes(string cmd)
    {
        Task.Factory.StartNew(() =>
        {
            Dictionary<string, object> r = null;
            try { N.Rodar(Path.Combine(N.Py, "python.exe"), "captura.py " + cmd, N.App, l => { if (l.StartsWith("CLIPES ")) r = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(l.Substring(7)); }); } catch (Exception e) { N.Log("clipes: " + e.Message); }
            BeginInvoke((Action)(() =>
            {
                mexendoClipes = false;
                if (r != null)
                {
                    Func<string, HashSet<string>> lista = c => new HashSet<string>(r.ContainsKey(c) && r[c] is System.Collections.IEnumerable ? ((System.Collections.IEnumerable)r[c]).Cast<object>().Select(Convert.ToString) : new string[0]);
                    var tem = lista("tem"); var ab = lista("abertos"); var des = lista("desligados");
                    foreach (var a in appsClipe) { a.Tem = tem.Contains(a.Id); a.Aberto = ab.Contains(a.Id); a.Desligado = des.Contains(a.Id); if (a.Icone == null) a.Icone = IconeClipe(a.Id); }
                    var m = r.ContainsKey("no_app") ? r["no_app"] as Dictionary<string, object> : null; noMedal = m == null ? new Dictionary<string, string>() : m.ToDictionary(p => p.Key, p => Convert.ToString(p.Value));
                }
                DesenhaClipes();
            }));
        });
    }
    static Image IconeClipe(string id) { try { var p = Path.Combine(N.Dados, "icones_clipe", id + ".png"); if (File.Exists(p)) using (var m = new MemoryStream(File.ReadAllBytes(p))) return new Bitmap(m); } catch { } return null; }

    void DesenhaClipes()
    {
        var fav = FavoritoClipe(); int W = cAceito.Width, topo = -rolaClipes.AutoScrollPosition.Y; rolaClipes.SuspendLayout();
        foreach (var l in linhasClipe) { l.Favorito = l.A == fav; l.AccessibleDescription = l.Favorito ? "Seu favorito" : ""; ((Botao)l.Controls[0]).Enabled = l.A.Tem || l.Favorito; l.BackColor = l.Fundo; l.Invalidate(); l.Controls[0].Invalidate(); }
        foreach (Control c in cAceito.Controls.Cast<Control>().ToList()) c.Dispose(); foreach (Control c in cOutros.Controls.Cast<Control>().ToList()) c.Dispose();
        int y = S(14);
        if (fav != null)
        {
            Rotulo(cAceito, "O que você fala, e o que ele faz " + fav.No + " " + fav.Nome, 11, true, Cor.Texto, S(16), y, W - S(290), S(24));
            var ab = NovoBotao(cAceito, "Abrir os atalhos " + fav.No + " " + fav.Nome, Botao.Estilo.Normal, W - S(268), S(12), S(252), S(34), 9); ab.Click += (s, e) => PerguntaClipes("abre " + fav.Id);
            Rotulo(cAceito, "As falas são fixas e valem pra qualquer programa. A tecla é a que o Jarvis aperta: tem que ser a mesma que está " + fav.No + " " + fav.Nome + ".\nMudar aqui não muda lá.", 9, false, Cor.Sub, S(16), S(46), W - S(32), S(38)); y = S(92);
            foreach (var q in ACOES_CLIPE)
            {
                var acao = q[0]; var ch = acao == "parar" ? "gravar" : acao; bool tem = fav.Fabrica.ContainsKey(ch);
                cAceito.Controls.Add(new Panel { Location = new Point(S(16), y), Size = new Size(W - S(32), 1), BackColor = Color.FromArgb(34, 34, 40) });
                Rotulo(cAceito, q[1], 10.5f, true, Cor.Texto, S(16), y + S(12), S(160), S(22)); int esq = S(40);
                if (!tem) { Rotulo(cAceito, fav.Nome + " não tem essa tecla", 8.8f, false, Cor.Sub, S(16), y + S(35), S(166), S(34)); esq = S(70); }
                else if (acao == "parar") { Rotulo(cAceito, "a mesma de gravar", 9, false, Cor.Sub, S(16), y + S(35), S(160), S(18)); esq = S(56); }
                else { CampoTecla(cAceito, fav, acao, S(16), y + S(37), S(142)); esq = S(88); }
                var et = new Etiquetas { K = k, Location = new Point(S(190), y + S(12)), Falas = Falas(acao), Mostra = tudoAberto.Contains(acao) ? 999 : acao == "clipar" ? 8 : 6 }; int lb = S(124), larg = W - S(206); Point fim; int alt = et.Arruma(larg, null, out fim, lb);
                et.Size = new Size(larg, alt); cAceito.Controls.Add(et);
                var bv = new Botao { Text = tudoAberto.Contains(acao) ? "mostrar menos" : "ver os " + et.Falas.Count + " jeitos", Location = fim, Size = new Size(lb, S(25)), Font = Desenho.Fonte(8.8f, false) }; et.Controls.Add(bv);
                bv.Click += (s, e) => { if (!tudoAberto.Remove(acao)) tudoAberto.Add(acao); BeginInvoke((Action)DesenhaClipes); };
                y += Math.Max(esq, alt + S(24));
            }
            y += S(6);
        }
        else { Rotulo(cAceito, "Escolha um programa aí em cima.", 10, false, Cor.Sub, S(16), y, W - S(32), S(24)); y += S(38); }
        cAceito.Height = y; cOutros.Top = cAceito.Top + y + S(12); DesenhaOutros(fav, W);
        int rola; if (int.TryParse(Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_ROLA"), out rola) && rola > 0) topo = S(rola);  // prints de teste
        rolaClipes.ResumeLayout(); rolaClipes.AutoScrollPosition = new Point(0, topo);
    }

    List<string> Falas(string acao)
    {
        if (falasClipe == null)
            try { falasClipe = new JavaScriptSerializer().Deserialize<Dictionary<string, List<string>>>(File.ReadAllText(Path.Combine(N.App, "falas_clipe.json"), Encoding.UTF8)); } catch { falasClipe = null; }
        return falasClipe != null && falasClipe.ContainsKey(acao) ? falasClipe[acao] : new List<string>();
    }

    /// Campo que grava a tecla; embaixo, se bate com a do Medal (o único que dá pra ler por fora).
    void CampoTecla(Control pai, AppClipe a, string acao, int x, int y, int w)
    {
        var t = new CapturaTecla { Location = new Point(x, y), Size = new Size(w, S(26)), Font = Desenho.Fonte(9.5f, true), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Ciano, BorderStyle = BorderStyle.FixedSingle, Combo = TeclaClipe(a, acao), AccessibleName = "Tecla de " + acao + " " + a.Do + " " + a.Nome };
        pai.Controls.Add(t); var l = Rotulo(pai, "", 8.3f, false, Cor.Sub, x, y + S(29), w + S(26), S(17)); string real; bool sei = a.Id == "medal" && noMedal.TryGetValue(acao, out real); real = sei ? noMedal[acao] : "";
        Action diz = () =>
        {
            l.Cursor = Cursors.Default;
            if (t.Combo.Length == 0) { l.ForeColor = Cor.Amarelo; l.Text = "clique e aperte a tecla"; }
            else if (!sei) l.Text = "clique pra mudar";
            else if (real == t.Combo) { l.ForeColor = Cor.Verde; l.Text = "✓ igual no Medal"; }
            else { l.ForeColor = Cor.Amarelo; l.Text = "no Medal é " + Bonita(real) + ": usar"; l.Cursor = Cursors.Hand; }
        };
        l.Click += (s, e) => { if (sei && real != t.Combo) { t.Combo = real; SalvaTeclaClipe(a, acao, real); diz(); } };
        t.Mudou += () => { SalvaTeclaClipe(a, acao, t.Combo); diz(); }; diz();
    }

    void DesenhaOutros(AppClipe fav, int W)
    {
        bool lig = N.ConfigEfetiva("clipe_so_o_favorito") is bool && (bool)N.ConfigEfetiva("clipe_so_o_favorito"); var outros = appsClipe.Where(a => a.Tem && a != fav).ToList();
        Rotulo(cOutros, "Desligar os atalhos dos outros", 11, true, Cor.Texto, S(16), S(12), W - S(100), S(24));
        Rotulo(cOutros, "Pra não clipar dobrado quando dois programas usam a mesma tecla. Guardo como estava e devolvo quando você desligar a chave.", 9, false, Cor.Sub, S(16), S(37), W - S(100), S(20));
        chOutros = new Chave { Location = new Point(W - S(16) - S(42), S(18)), Size = new Size(S(42), S(24)), Ligado = lig, Enabled = !mexendoClipes && fav != null, AccessibleDescription = "Desligar os atalhos dos outros programas" }; cOutros.Controls.Add(chOutros);
        chOutros.Click += (s, e) =>
        {
            if (!lig)
            {
                var txt = string.Join("\n", outros.Select(a => "  " + a.Nome + ": " + OQueDesliga(a, false)));
                if (MessageBox.Show(this, "Deixar só " + fav.Art + " " + fav.Nome + " com atalhos de clipe?\n\n" + txt + "\n\nGuardo como estava e devolvo quando você quiser. Se algum estiver aberto, pode ser preciso fechar e abrir ele.", "Clipes", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
            }
            mexendoClipes = true; chOutros.Ligado = !lig; chOutros.Enabled = false; PerguntaClipes(lig ? "devolve" : "desliga");
        };
        int y = S(66);
        foreach (var a in outros)
        {
            var x = a; cOutros.Controls.Add(new Panel { Location = new Point(S(16), y), Size = new Size(W - S(32), 1), BackColor = Color.FromArgb(34, 34, 40) }); Rotulo(cOutros, a.Nome, 9.8f, false, Cor.Texto, S(16), y + S(9), S(180), S(22));
            bool mao = a.Id == "medal" || a.Id == "steam"; var l = Rotulo(cOutros, a.Desligado ? OQueDesliga(a, true) : mao ? OQueDesliga(a, false) : "ligados", 9.3f, false, a.Desligado ? Color.FromArgb(255, 138, 128) : Cor.Sub, S(200), y + S(9), W - S(200) - S(mao ? 136 : 16), S(22)); l.TextAlign = ContentAlignment.TopRight;
            if (mao) { var b = NovoBotao(cOutros, "Abrir atalhos", Botao.Estilo.Normal, W - S(126), y + S(5), S(110), S(28), 8.8f); b.Click += (s, e) => PerguntaClipes("abre " + x.Id); }
            y += S(38);
        }
        if (outros.Count == 0) { Rotulo(cOutros, "Nenhum outro programa de clipe instalado.", 9.5f, false, Cor.Sub, S(16), y, W - S(32), S(22)); y += S(30); }
        cOutros.Height = y + S(8);
    }
    static string OQueDesliga(AppClipe a, bool ja)
    {
        return a.Id == "xbox" ? (ja ? "captura desligada" : "desligo a captura do Windows") : a.Id == "amd" ? (ja ? "teclas de atalho desligadas" : "desligo as teclas de atalho (todas do AMD Software)") : a.Id == "nvidia" ? (ja ? "teclas de clipe desligadas" : "desligo as teclas de clipe e gravação") : "esse só dá pra mudar dentro dele";
    }

    void EscolheClipe(AppClipe a)
    {
        var fav = FavoritoClipe(); if (a == fav || mexendoClipes || !a.Tem) return;
        bool lig = N.ConfigEfetiva("clipe_so_o_favorito") is bool && (bool)N.ConfigEfetiva("clipe_so_o_favorito");
        var msg = "Usar " + a.Art + " " + a.Nome + " pra clipes?\n\nO Jarvis passa a apertar:\n" + string.Join("\n", a.Fabrica.Keys.Select(q => "  " + (q == "gravar" ? "Gravar e parar" : char.ToUpper(q[0]) + q.Substring(1)) + ": " + Bonita(TeclaClipe(a, q)))) + (lig ? "\n\nOs atalhos dos outros continuam desligados, e os " + a.Do + " " + a.Nome + " voltam." : "");
        if (MessageBox.Show(this, msg, "Clipes", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
        mexendoClipes = true; N.SalvarConfig("clipe_app", a.Id); DesenhaClipes(); PerguntaClipes("favorito " + a.Id);
    }

    void MostraTeclas(AppClipe a)
    {
        using (var f = new Form { FormBorderStyle = FormBorderStyle.None, StartPosition = FormStartPosition.CenterParent, BackColor = Cor.Cartao, ShowInTaskbar = false, Text = "Teclas", KeyPreview = true })
        {
            int W = S(440), y = S(92); Rotulo(f, "Teclas " + a.Do + " " + a.Nome, 14, true, Cor.Texto, S(22), S(18), W - S(44), S(30));
            Rotulo(f, "É o que o Jarvis aperta quando você pede. Se mudar aqui, mude igual " + a.No + " " + a.Nome + ".", 9, false, Cor.Sub, S(22), S(50), W - S(44), S(36));
            foreach (var q in a.Fabrica.Keys) { Rotulo(f, q == "gravar" ? "Gravar e parar" : char.ToUpper(q[0]) + q.Substring(1), 10.5f, false, Cor.Texto, S(22), y + S(3), S(180), S(24)); CampoTecla(f, a, q, W - S(22) - S(190), y, S(166)); y += S(56); }
            f.ClientSize = new Size(W, y + S(58)); var ab = NovoBotao(f, "Abrir os atalhos " + a.No + " " + a.Nome, Botao.Estilo.Principal, S(22), y + S(6), S(280), S(38), 9.5f); ab.Click += (s, e) => PerguntaClipes("abre " + a.Id);
            var fe = NovoBotao(f, "Fechar", Botao.Estilo.Normal, W - S(22) - S(104), y + S(6), S(104), S(38), 9.5f); fe.Click += (s, e) => f.Close();
            f.Paint += (s, e) => { using (var p = new Pen(Color.FromArgb(58, 58, 68))) e.Graphics.DrawRectangle(p, 0, 0, f.ClientSize.Width - 1, f.ClientSize.Height - 1); };
            f.HandleCreated += (s, e) => { try { int v = 2; DwmSetWindowAttribute(f.Handle, 33, ref v, 4); } catch { } }; f.ShowDialog(this);
        }
        DesenhaClipes();
    }
}
