// Jarvis-Launcher: interface. Janela própria (sem borda do Windows), desenhada com bordas suaves, no visual do Jarvis.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

static class Cor
{
    public static readonly Color Fundo = Color.FromArgb(11, 11, 13), Cartao = Color.FromArgb(20, 20, 24), Linha = Color.FromArgb(38, 38, 44);
    public static readonly Color Texto = Color.FromArgb(245, 245, 247), Sub = Color.FromArgb(161, 161, 170), Ciano = Color.FromArgb(34, 211, 238);
    public static readonly Color Verde = Color.FromArgb(48, 209, 88), Amarelo = Color.FromArgb(255, 214, 10), Vermelho = Color.FromArgb(255, 69, 58);
}

static class Desenho
{
    public static GraphicsPath Arredondado(RectangleF r, float raio)
    {
        var p = new GraphicsPath(); float d = Math.Min(raio * 2, Math.Min(r.Width, r.Height));
        if (d <= 0) { p.AddRectangle(r); return p; }
        p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
        p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90); p.CloseFigure(); return p;
    }
    public static void Suave(Graphics g) { g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit; g.PixelOffsetMode = PixelOffsetMode.HighQuality; }
    public static Font Fonte(float tam, bool negrito) { return new Font("Segoe UI Variable Text", tam, negrito ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Point); }
}

/// Botão arredondado: principal (branco), normal (cinza escuro) ou perigo (texto vermelho).
class Botao : Control
{
    public enum Estilo { Principal, Normal, Perigo }
    public Estilo Tipo = Estilo.Normal; bool sobre, apertado;
    public void Clicar() { if (Enabled) OnClick(EventArgs.Empty); }
    public Botao() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw | ControlStyles.SupportsTransparentBackColor, true); Cursor = Cursors.Hand; BackColor = Color.Transparent; }
    protected override void OnMouseEnter(EventArgs e) { sobre = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { sobre = apertado = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnMouseDown(MouseEventArgs e) { apertado = true; Invalidate(); base.OnMouseDown(e); }
    protected override void OnMouseUp(MouseEventArgs e) { apertado = false; Invalidate(); base.OnMouseUp(e); }
    protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
    protected override void OnEnabledChanged(EventArgs e) { Cursor = Enabled ? Cursors.Hand : Cursors.Default; Invalidate(); base.OnEnabledChanged(e); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent != null ? Parent.BackColor : Cor.Fundo);
        var r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f); if (apertado) r.Inflate(-1, -1);
        Color fundo, texto, borda;
        if (Tipo == Estilo.Principal) { fundo = !Enabled ? Color.FromArgb(70, 70, 76) : sobre ? Color.White : Color.FromArgb(240, 240, 242); texto = Enabled ? Color.Black : Color.FromArgb(150, 150, 155); borda = fundo; }
        else { fundo = sobre && Enabled ? Color.FromArgb(36, 36, 42) : Color.FromArgb(26, 26, 31); texto = !Enabled ? Color.FromArgb(90, 90, 96) : Tipo == Estilo.Perigo ? Cor.Vermelho : Cor.Texto; borda = Color.FromArgb(48, 48, 56); }
        using (var p = Desenho.Arredondado(r, Height / 2.6f))
        using (var b = new SolidBrush(fundo)) using (var c = new Pen(borda)) { g.FillPath(b, p); g.DrawPath(c, p); }
        TextRenderer.DrawText(g, Text, Font, Rectangle.Round(r), texto, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);
    }
}

/// Barra de progresso fina e arredondada, ciano.
class Barra : Control
{
    double valor; public double Valor { get { return valor; } set { valor = Math.Max(0, Math.Min(1, value)); Invalidate(); } }
    public Barra() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); float h = Height - 1;
        using (var p = Desenho.Arredondado(new RectangleF(0, 0, Width - 1, h), h / 2)) using (var b = new SolidBrush(Color.FromArgb(36, 36, 42))) g.FillPath(b, p);
        if (valor > 0) using (var p = Desenho.Arredondado(new RectangleF(0, 0, Math.Max(h, (float)((Width - 1) * valor)), h), h / 2)) using (var b = new SolidBrush(Cor.Ciano)) g.FillPath(b, p);
    }
}

/// Caixa que grava a combinação apertada ("Alt + F8") em vez de texto. Pega até Alt+F4 sem fechar a janela.
class CapturaTecla : TextBox
{
    public event Action Mudou; string combo = "";
    public CapturaTecla() { ReadOnly = true; ShortcutsEnabled = false; Cursor = Cursors.Hand; TextAlign = HorizontalAlignment.Center; }
    public string Combo { get { return combo; } set { combo = value ?? ""; Text = Bonito(combo); } }
    static string Bonito(string c) { return string.Join(" + ", c.Split(new[] { '+' }, StringSplitOptions.RemoveEmptyEntries).Select(p => p.Length <= 3 ? p.ToUpper() : char.ToUpper(p[0]) + p.Substring(1))); }
    static string Nome(Keys k)
    {
        if (k >= Keys.F1 && k <= Keys.F24) return "f" + (k - Keys.F1 + 1);
        if (k >= Keys.D0 && k <= Keys.D9) return ((char)('0' + (k - Keys.D0))).ToString();
        if (k >= Keys.A && k <= Keys.Z) return k.ToString().ToLower();
        switch (k)
        {
            case Keys.Return: return "enter"; case Keys.Escape: return "esc"; case Keys.Tab: return "tab"; case Keys.Space: return "espaco";
            case Keys.Up: return "cima"; case Keys.Down: return "baixo"; case Keys.Left: return "esquerda"; case Keys.Right: return "direita";
            case Keys.Home: return "home"; case Keys.End: return "end"; case Keys.Delete: return "delete"; case Keys.Insert: return "insert";
            case Keys.PageUp: return "pageup"; case Keys.PageDown: return "pagedown"; case Keys.PrintScreen: return "printscreen";
        }
        return null;
    }
    protected override bool ProcessCmdKey(ref Message msg, Keys dados)
    {
        if (msg.Msg != 0x100 && msg.Msg != 0x104) return base.ProcessCmdKey(ref msg, dados);  // só KEYDOWN / SYSKEYDOWN
        var k = dados & Keys.KeyCode;
        if (k == Keys.ControlKey || k == Keys.ShiftKey || k == Keys.Menu || k == Keys.LWin || k == Keys.RWin) return true;  // espera a tecla principal
        if (k == Keys.Back && (dados & Keys.Modifiers) == 0) { Combo = ""; if (Mudou != null) Mudou(); return true; }
        var n = Nome(k); if (n == null) return true;
        var partes = new List<string>();
        if ((dados & Keys.Control) != 0) partes.Add("ctrl"); if ((dados & Keys.Alt) != 0) partes.Add("alt"); if ((dados & Keys.Shift) != 0) partes.Add("shift");
        partes.Add(n); Combo = string.Join("+", partes); if (Mudou != null) Mudou(); return true;
    }
}

/// Orbe animado do Jarvis (só anima com a janela aberta).
class Orbe : Control
{
    readonly System.Windows.Forms.Timer t = new System.Windows.Forms.Timer { Interval = 33 }; readonly Stopwatch rel = Stopwatch.StartNew();
    public bool Ativo = true;
    public Orbe() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); t.Tick += (s, e) => Invalidate(); t.Start(); }
    protected override void Dispose(bool d) { if (d) t.Dispose(); base.Dispose(d); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor);
        float s = Math.Min(Width, Height), cx = Width / 2f, cy = Height / 2f, tt = (float)rel.Elapsed.TotalSeconds;
        float pulso = Ativo ? (float)(0.5 + 0.5 * Math.Sin(tt * 2.2)) : 0.3f;
        for (int i = 4; i >= 1; i--)  // brilho em camadas
        {
            float r = s * (0.30f + i * 0.035f + pulso * 0.012f);
            using (var b = new SolidBrush(Color.FromArgb((int)(10 + 9 * (5 - i) * (0.6 + 0.4 * pulso)), Cor.Ciano))) g.FillEllipse(b, cx - r, cy - r, 2 * r, 2 * r);
        }
        float ra = s * 0.30f;
        using (var p = new Pen(Cor.Ciano, s * 0.07f)) g.DrawEllipse(p, cx - ra, cy - ra, 2 * ra, 2 * ra);
        using (var p = new Pen(Color.FromArgb(120, 165, 243, 252), s * 0.012f) { DashStyle = DashStyle.Dash })
        {
            float rb = s * 0.21f; g.TranslateTransform(cx, cy); g.RotateTransform(tt * 25); g.DrawEllipse(p, -rb, -rb, 2 * rb, 2 * rb); g.ResetTransform();
        }
        float rm = s * (0.10f + 0.012f * pulso);
        using (var b = new SolidBrush(Color.FromArgb(165, 243, 252))) g.FillEllipse(b, cx - rm, cy - rm, 2 * rm, 2 * rm);
    }
}

/// Notas da calibração: uma barra por "Ei Jarvis", com a linha do limite.
class Notas : Control
{
    public readonly List<double> Valores = new List<double>(); public double Limite = 0.3;
    public Notas() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor);
        using (var p = Desenho.Arredondado(new RectangleF(0, 0, Width - 1, Height - 1), 14)) using (var b = new SolidBrush(Cor.Cartao)) using (var c = new Pen(Cor.Linha)) { g.FillPath(b, p); g.DrawPath(c, p); }
        float base_ = Height - 26, topo = 16, alt = base_ - topo; int n = Math.Max(10, Valores.Count); float larg = (Width - 40f) / n;
        float yl = base_ - (float)Limite * alt;
        using (var p = new Pen(Color.FromArgb(120, Cor.Amarelo)) { DashStyle = DashStyle.Dash }) g.DrawLine(p, 16, yl, Width - 16, yl);
        TextRenderer.DrawText(g, "limite " + Limite.ToString("0.00"), Desenho.Fonte(8, false), new Point(18, (int)yl - 18), Cor.Amarelo);
        for (int i = 0; i < Valores.Count; i++)
        {
            float h = Math.Max(4, (float)Valores[i] * alt), x = 20 + i * larg + larg * 0.2f, w = larg * 0.6f;
            using (var p = Desenho.Arredondado(new RectangleF(x, base_ - h, w, h), Math.Min(6, w / 2))) using (var b = new SolidBrush(Valores[i] >= Limite ? Cor.Ciano : Cor.Amarelo)) g.FillPath(b, p);
        }
        if (Valores.Count == 0) TextRenderer.DrawText(g, "As suas tentativas aparecem aqui", Desenho.Fonte(10, false), new Rectangle(0, 0, Width, Height), Cor.Sub, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
    }
}

class Janela : Form
{
    [DllImport("dwmapi")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);
    [DllImport("user32")] static extern bool ReleaseCapture();
    [DllImport("user32")] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, IntPtr l);

    readonly string[] args; readonly bool modoAtualizar, modoInstalar, modoDesinstalar, fecharAoTerminar;
    readonly float k; string maisNova; bool ocupado;
    Botao bProcurar;
    Orbe orbe; Label lTitulo, lSub, lVersoes, lStatus, lNovTitulo, lNovidades; Panel novidades; Barra barra; Botao principal, bCalibrar, bSpotify, bIA, bAr, bDesinstalar, bAbrirWin, bDormir, bConfig, bNucleo; Label lFale; bool? acordado; bool dormindo;
    readonly System.Windows.Forms.Timer vigia = new System.Windows.Forms.Timer { Interval = 1500 };
    Panel pPrincipal, pCalibrar, pSpotify, pIA, pDesinstalar;

    int S(float v) { return (int)Math.Round(v * k); }

    protected override CreateParams CreateParams { get { var c = base.CreateParams; c.ClassStyle |= 0x20000; return c; } }  // sombra

    public Janela(string[] a)
    {
        args = a; modoAtualizar = a.Contains("/atualizar"); modoInstalar = a.Contains("/instalar"); modoDesinstalar = a.Contains("/desinstalar"); fecharAoTerminar = a.Contains("/fechar-ao-terminar");
        // 15% mais espaço que antes (botões, margens, janela); o texto continua do mesmo tamanho, então nada fica espremido.
        // Nunca maior que 88% da altura da tela (notebook com escala alta).
        using (var g = CreateGraphics()) k = Math.Min(g.DpiX / 96f * 1.15f, Screen.PrimaryScreen.WorkingArea.Height * 0.88f / 580f);
        Text = "Jarvis"; FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.CenterScreen; BackColor = Cor.Fundo; ForeColor = Cor.Texto;
        ClientSize = new Size(S(860), S(580)); DoubleBuffered = true; Font = Desenho.Fonte(10, false);
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        MontaTitulo(); MontaPrincipal(); MontaCalibrar(); MontaSpotify(); MontaIA(); MontaConfig(); MontaAr(); MontaAtalhos(); MontaDesinstalar();
        Mostra(pPrincipal);
        Shown += (s, e) => Inicia();
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        try { int v = 2; DwmSetWindowAttribute(Handle, 33, ref v, 4); int esc = 1; DwmSetWindowAttribute(Handle, 20, ref esc, 4); } catch { }  // cantos redondos e moldura escura no Windows 11
    }

    Label Rotulo(Control pai, string t, float tam, bool neg, Color c, int x, int y, int w, int h)
    {
        var l = new Label { Text = t, Font = Desenho.Fonte(tam, neg), ForeColor = c, BackColor = Color.Transparent, Location = new Point(x, y), Size = new Size(w, h), AutoEllipsis = true };
        pai.Controls.Add(l); return l;
    }

    Botao NovoBotao(Control pai, string t, Botao.Estilo e, int x, int y, int w, int h, float tam)
    {
        var b = new Botao { Text = t, Tipo = e, Location = new Point(x, y), Size = new Size(w, h), Font = Desenho.Fonte(tam, e == Botao.Estilo.Principal) };
        pai.Controls.Add(b); return b;
    }

    void MontaTitulo()
    {
        var barraT = new Panel { Location = new Point(0, 0), Size = new Size(ClientSize.Width, S(44)), BackColor = Cor.Fundo };
        MouseEventHandler arrasta = (s, e) => { if (e.Button == MouseButtons.Left) { ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero); } };
        barraT.MouseDown += arrasta; Controls.Add(barraT);
        var t = Rotulo(barraT, "Jarvis", 10, true, Cor.Texto, S(20), S(13), S(200), S(22)); t.MouseDown += arrasta;
        var fechar = NovoBotao(barraT, "✕", Botao.Estilo.Normal, ClientSize.Width - S(52), S(8), S(36), S(28), 9);
        var min = NovoBotao(barraT, "—", Botao.Estilo.Normal, ClientSize.Width - S(94), S(8), S(36), S(28), 9);
        fechar.Click += (s, e) => { if (ocupado && MessageBox.Show(this, "O Jarvis está sendo instalado. Fechar agora interrompe a instalação.", "Jarvis", MessageBoxButtons.OKCancel) != DialogResult.OK) return; Close(); };
        min.Click += (s, e) => WindowState = FormWindowState.Minimized;
    }

    Panel Pagina()
    {
        var p = new Panel { Location = new Point(S(330), S(54)), Size = new Size(ClientSize.Width - S(360), ClientSize.Height - S(74)), BackColor = Cor.Fundo, Visible = false };
        Controls.Add(p); return p;
    }

    void Mostra(Panel p) { foreach (var x in new[] { pPrincipal, pCalibrar, pSpotify, pIA, pConfig, pAr, pAtalhos, pDesinstalar }) if (x != null) x.Visible = x == p; }

    void MontaPrincipal()
    {
        orbe = new Orbe { Location = new Point(S(43), S(76)), Size = new Size(S(250), S(250)), BackColor = Cor.Fundo }; Controls.Add(orbe);
        lFale = Rotulo(this, "Fale \"Ei Jarvis\"", 11, false, Cor.Sub, S(28), S(340), S(280), S(26)); lFale.TextAlign = ContentAlignment.MiddleCenter;
        bNucleo = NovoBotao(this, "Ver o núcleo", Botao.Estilo.Normal, S(64), S(386), S(208), S(34), 9); bNucleo.Visible = false;  // esfera na área de trabalho
        bNucleo.Click += (s, e) => { if (!N.AlternarNucleo()) lStatus.Text = "O Jarvis precisa estar acordado pra mostrar o núcleo."; };
        bAbrirWin = NovoBotao(this, "", Botao.Estilo.Normal, S(64), S(430), S(208), S(34), 9); bAbrirWin.Visible = false;
        bAbrirWin.Click += (s, e) => { N.DefineAbrirComWindows(!N.AbreComWindows()); AtualizaAbrirWin(); };
        bDormir = NovoBotao(this, "Fazer o Jarvis dormir", Botao.Estilo.Normal, S(64), S(474), S(208), S(34), 9); bDormir.Visible = false;
        bDormir.Click += (s, e) => Dormir();
        bConfig = NovoBotao(this, "Configurações", Botao.Estilo.Normal, S(64), S(518), S(208), S(34), 9); bConfig.Visible = false;
        bConfig.Click += (s, e) => { if (!ocupado) AbreConfig(); };
        vigia.Tick += (s, e) => VeSeAcordado(); vigia.Start();

        pPrincipal = Pagina(); var W = pPrincipal.Width;
        lTitulo = Rotulo(pPrincipal, "Jarvis", 30, true, Cor.Texto, 0, S(6), W, S(60));
        lSub = Rotulo(pPrincipal, "Assistente de voz que controla o seu PC", 12, false, Cor.Sub, S(2), S(66), W, S(28));
        lVersoes = Rotulo(pPrincipal, "Conferindo versões…", 10, false, Cor.Sub, S(2), S(104), W - S(190), S(22));
        bProcurar = NovoBotao(pPrincipal, "Procurar atualização", Botao.Estilo.Normal, W - S(180), S(99), S(180), S(30), 9);
        bProcurar.Click += (s, e) => ProcurarAtualizacao();
        novidades = new Panel { Location = new Point(0, S(138)), Size = new Size(W, S(168)), BackColor = Cor.Fundo }; pPrincipal.Controls.Add(novidades);
        novidades.Paint += (s, e) => { Desenho.Suave(e.Graphics); using (var p = Desenho.Arredondado(new RectangleF(0, 0, novidades.Width - 1, novidades.Height - 1), S(14))) using (var b = new SolidBrush(Cor.Cartao)) using (var c = new Pen(Cor.Linha)) { e.Graphics.FillPath(b, p); e.Graphics.DrawPath(c, p); } };
        lNovTitulo = Rotulo(novidades, "Novidades", 10, true, Cor.Texto, S(18), S(14), W - S(36), S(22)); lNovTitulo.BackColor = Cor.Cartao;
        lNovidades = Rotulo(novidades, "", 9.5f, false, Cor.Sub, S(18), S(40), W - S(36), S(118)); lNovidades.BackColor = Cor.Cartao; lNovidades.AutoEllipsis = false;  // sem a dica automática do Windows (mostrava tudo numa linha gigante)
        foreach (var c in new Control[] { novidades, lNovidades, lNovTitulo }) { c.Cursor = Cursors.Hand; c.Click += (s, e) => { try { Process.Start(N.Base + "/releases/latest"); } catch { } }; }  // clique: notas completas
        lStatus = Rotulo(pPrincipal, "", 9.5f, false, Cor.Sub, S(2), S(322), W, S(22));
        barra = new Barra { Location = new Point(0, S(350)), Size = new Size(W, S(8)), Visible = false }; pPrincipal.Controls.Add(barra);
        principal = NovoBotao(pPrincipal, "…", Botao.Estilo.Principal, 0, S(370), W, S(52), 12.5f); principal.Enabled = false;
        principal.Click += (s, e) => AcaoPrincipal();
        int y = S(436), bw = (W - S(32)) / 5;
        bCalibrar = NovoBotao(pPrincipal, "Calibrar voz", Botao.Estilo.Normal, 0, y, bw, S(36), 9);
        bSpotify = NovoBotao(pPrincipal, "Spotify", Botao.Estilo.Normal, bw + S(8), y, bw, S(36), 9);
        bIA = NovoBotao(pPrincipal, "IA", Botao.Estilo.Normal, 2 * (bw + S(8)), y, bw, S(36), 9);
        bAr = NovoBotao(pPrincipal, "Ar LG", Botao.Estilo.Normal, 3 * (bw + S(8)), y, bw, S(36), 9);
        bDesinstalar = NovoBotao(pPrincipal, "Desinstalar", Botao.Estilo.Perigo, 4 * (bw + S(8)), y, bw, S(36), 9);
        bCalibrar.Click += (s, e) => AbreCalibrar(); bSpotify.Click += (s, e) => AbreSpotify(); bIA.Click += (s, e) => AbreIA(); bAr.Click += (s, e) => AbreAr(); bDesinstalar.Click += (s, e) => Mostra(pDesinstalar);
    }

    /// Jarvis aberto ou dormindo: o orbe pulsa ou apaga, e o botão "Fazer o Jarvis dormir" só aparece com ele aberto.
    void VeSeAcordado()
    {
        if (esperandoInstalacao && !N.InstalandoAgora()) { esperandoInstalacao = false; MostraEstado(maisNova, maisNova != null ? N.Novidades(maisNova) : null); }
        if (dormindo) return;
        bool r = N.Instalado() && N.JarvisRodando();
        if (acordado.HasValue && r == acordado.Value && bDormir.Visible == (r && !ocupado)) return;
        acordado = r; orbe.Ativo = r || !N.Instalado();
        lFale.Text = !N.Instalado() ? "Fale \"Ei Jarvis\"" : r ? "Acordado: fale \"Ei Jarvis\"" : "Dormindo";
        bDormir.Visible = r && !ocupado; bNucleo.Visible = r && !ocupado;
    }

    /// Fecha só o Jarvis (igual a falar "Ei Jarvis, dormir"); o PC não é tocado.
    void Dormir()
    {
        dormindo = true; bDormir.Enabled = false; bDormir.Text = "Fazendo dormir…";
        Task.Factory.StartNew(() =>
        {
            N.FecharJarvis();
            BeginInvoke((Action)(() =>
            {
                dormindo = false; bDormir.Enabled = true; bDormir.Text = "Fazer o Jarvis dormir"; VeSeAcordado();
                if (Estado() == "Abrir") { principal.Text = "Acordar o Jarvis"; principal.Invalidate(); }
                N.Log("Jarvis foi dormir pelo launcher");
            }));
        });
    }

    void AtualizaAbrirWin() { bAbrirWin.Text = (N.AbreComWindows() ? "✓ " : "") + "Abrir com o Windows"; bAbrirWin.Invalidate(); }

    void Extras(bool instalado)
    {
        foreach (var b in new[] { bCalibrar, bSpotify, bIA, bAr, bDesinstalar }) b.Enabled = instalado && !ocupado;
        bAbrirWin.Visible = instalado; if (instalado) AtualizaAbrirWin();
        bConfig.Visible = instalado; bConfig.Enabled = !ocupado;
    }

    // ---------- estado e botão principal ----------
    void Inicia()
    {
        var aux = Application.ExecutablePath + ".old"; try { if (File.Exists(aux)) File.Delete(aux); } catch { }
        Extras(N.Instalado()); lStatus.Text = "Conferindo se há versão nova…";
        Task.Factory.StartNew(() =>
        {
            var v = N.VersaoMaisNova();
            if (N.AutoAtualizar(v, args, Programa.VERSAO)) { Invoke((Action)(() => { ocupado = false; Close(); })); return; }
            var nov = v != null ? N.Novidades(v) : null;
            Invoke((Action)(() => MostraEstado(v, nov)));
        });
    }

    string Estado()
    {
        if (!N.Instalado()) return "Instalar";
        if (maisNova != null && N.Compara(maisNova, N.VersaoInstalada()) > 0) return "Atualizar e abrir";
        return "Abrir";
    }

    /// Botão "Procurar atualização": confere agora (além da conferência automática) e mostra o resultado.
    void ProcurarAtualizacao()
    {
        if (ocupado) return;
        bProcurar.Enabled = false; bProcurar.Text = "Procurando…"; bProcurar.Invalidate();
        Task.Factory.StartNew(() =>
        {
            var v = N.VersaoMaisNova(); var nov = v != null ? N.Novidades(v) : null;
            Invoke((Action)(() =>
            {
                MostraEstado(v, nov, false);
                var inst = N.VersaoInstalada();
                lStatus.Text = v == null ? "Sem internet agora: não deu pra conferir." : inst != null && N.Compara(v, inst) > 0 ? "Tem versão nova (" + v + "). Clique em \"" + principal.Text + "\"." : "Você já está na versão mais nova.";
                bProcurar.Text = "Procurar atualização"; bProcurar.Enabled = true; bProcurar.Invalidate();
            }));
        });
    }

    bool esperandoInstalacao;
    void MostraEstado(string v, string nov, bool inicio = true)
    {
        if (!ocupado && N.InstalandoAgora())  // a pasta está sendo trocada: não mostrar "Instalada: nenhuma"
        {
            maisNova = v; esperandoInstalacao = true; principal.Text = "Atualizando em segundo plano…"; principal.Enabled = false; principal.Invalidate();
            lVersoes.Text = "Mais nova: " + (v ?? "sem internet agora"); lStatus.Text = "O Jarvis está se atualizando. Esta tela se atualiza sozinha quando terminar.";
            Extras(false); return;
        }
        maisNova = v; var inst = N.VersaoInstalada(); var est = Estado();
        principal.Text = est == "Instalar" ? "Instalar o Jarvis" : est == "Abrir" && !N.Calibrado() ? "Calibrar a voz e abrir" : est == "Abrir" && !N.JarvisRodando() ? "Acordar o Jarvis" : est; principal.Enabled = !(est == "Instalar" && v == null);
        lVersoes.Text = "Instalada: " + (inst ?? "nenhuma") + "     ·     Mais nova: " + (v ?? "sem internet agora");
        lNovTitulo.Text = (v != null ? "Novidades da " + v : "Novidades") + "  ·  clique pra ver tudo";
        lNovidades.Text = nov != null ? Cabe(Limpa(nov), lNovidades) : v == null ? (inst != null ? "Sem internet: dá pra abrir a versão instalada normalmente." : "Sem internet. Conecte e abra o launcher de novo pra instalar.") : "—";
        lStatus.Text = v == null && inst != null ? "Sem internet agora. O Jarvis abre a versão instalada." : est == "Instalar" ? "Instala em " + N.Raiz + ". Não precisa de administrador." : "";
        Extras(inst != null && N.Instalado());
        N.Log("ESTADO: " + est + " | instalada " + (inst ?? "-") + " | mais nova " + (v ?? "offline"));
        if (!inicio) return;  // o botão "Procurar atualização" só atualiza a tela, não repete o que veio pela linha de comando
        if (modoDesinstalar && N.Instalado()) { Mostra(pDesinstalar); if (args.Contains("/sim")) bSim.Clicar(); }
        else if (args.Contains("/calibrar") && N.Instalado()) { AbreCalibrar(!N.Calibrado()); bComecar.Clicar(); }
        else if (N.Instalado() && !N.Calibrado() && est == "Abrir") AbreCalibrar(true);  // nunca calibrou: começa por aqui
        else if (args.Contains("/ia") && N.Instalado()) AbreIA();
        else if (args.Contains("/config") && N.Instalado()) AbreConfig();
        else if (args.Contains("/ar") && N.Instalado()) AbreAr();
        else if (args.Contains("/atalhos") && N.Instalado()) AbreAtalhos();
        else if ((modoAtualizar || modoInstalar) && principal.Enabled) AcaoPrincipal();
    }

    /// Corta o texto na última palavra que cabe no rótulo, com "…" (o próprio rótulo não corta sem mostrar a dica gigante).
    static string Cabe(string t, Label l)
    {
        Func<string, bool> cabe = x => TextRenderer.MeasureText(x, l.Font, new Size(l.Width, int.MaxValue), TextFormatFlags.WordBreak).Height <= l.Height;
        if (cabe(t)) return t;
        int a = 0, b = t.Length;
        while (a < b) { int m = (a + b + 1) / 2; if (cabe(t.Substring(0, m).TrimEnd() + "…")) a = m; else b = m - 1; }
        var c = t.Substring(0, a); int sp = c.LastIndexOf(' '); if (sp > a * 0.7) c = c.Substring(0, sp);
        return c.TrimEnd(' ', ',', ';', '(', '·') + "…";
    }

    static string Limpa(string md)
    {
        var linhas = md.Split('\n').Select(l => l.Trim()).Where(l => l.Length > 0).Select(l => l.StartsWith("- ") || l.StartsWith("* ") ? "•  " + l.Substring(2) : l.TrimStart('#', ' '));
        return string.Join("\n", linhas.Take(7));
    }

    void AcaoPrincipal()
    {
        var est = Estado();
        if (est == "Abrir" && !N.Calibrado()) { AbreCalibrar(true); return; }  // primeiro uso: calibrar é obrigatório
        if (est == "Abrir") { N.AbrirJarvis(maisNova == null ? "Sem internet: não deu pra conferir atualização" : null); Close(); return; }
        Roda(est == "Instalar" ? "Instalando" : "Atualizando", (msg, prog) => N.InstalarOuAtualizar(maisNova, msg, prog), () =>
        {
            if (est == "Instalar" && !N.AbreComWindows()) N.DefineAbrirComWindows(true);  // padrão: abre com o Windows (dá pra desligar no botão)
            if (!N.Calibrado()) { Extras(true); AbreCalibrar(true); return; }  // instalou: antes de abrir, calibra a voz (obrigatório)
            N.AbrirJarvis(null);
            principal.Text = "Jarvis aberto"; lStatus.Text = "Pronto! Fale \"Ei Jarvis\". Pode fechar esta janela.";
            if (fecharAoTerminar || modoAtualizar) { Close(); return; }
            if (est != "Instalar") { N.ReabrirLauncher(); Close(); }  // atualizou: reinicia pra mostrar a interface nova
        });
    }

    /// Roda um trabalho pesado fora da tela, com barra e mensagens; erro em português com o caminho do log.
    void Roda(string titulo, Action<Action<string>, Action<double>> trabalho, Action fim)
    {
        ocupado = true; principal.Enabled = false; principal.Text = titulo + "…"; barra.Visible = true; barra.Valor = 0; Extras(false);
        Action<string> msg = m => BeginInvoke((Action)(() => lStatus.Text = m));
        Action<double> prog = p => BeginInvoke((Action)(() => barra.Valor = p));
        Task.Factory.StartNew(() =>
        {
            try { trabalho(msg, prog); BeginInvoke((Action)(() => { ocupado = false; barra.Valor = 1; Extras(N.Instalado()); principal.Enabled = true; if (fim != null) fim(); })); }
            catch (Exception ex)
            {
                N.Log("ERRO: " + ex);
                BeginInvoke((Action)(() =>
                {
                    ocupado = false; barra.Visible = false; principal.Enabled = true; principal.Text = "Tentar de novo"; Extras(N.Instalado());
                    lStatus.ForeColor = Cor.Vermelho; lStatus.Text = "Deu erro: " + ex.Message + "  Detalhes em " + N.LogPath;
                    if (fecharAoTerminar) Close();
                }));
            }
        }, TaskCreationOptions.LongRunning);
    }

    // ---------- calibrar a voz ----------
    Notas notas; Label lCalib, lSugestao; Botao bComecar, bSalvarCal; Process procCal; double sugerido = 0.3; bool reabrirDepois;

    void MontaCalibrar()
    {
        pCalibrar = Pagina(); var W = pCalibrar.Width;
        Rotulo(pCalibrar, "Calibrar a voz", 24, true, Cor.Texto, 0, S(6), W, S(48));
        lCalib = Rotulo(pCalibrar, "Clique em Começar e fale \"Ei Jarvis\" umas 6 vezes, com uma pausa entre elas. Ele também grava a sua voz, pra só você conseguir ativar ele.", 10.5f, false, Cor.Sub, S(2), S(60), W, S(48));
        notas = new Notas { Location = new Point(0, S(118)), Size = new Size(W, S(190)) }; pCalibrar.Controls.Add(notas);
        lSugestao = Rotulo(pCalibrar, "", 10.5f, false, Cor.Texto, S(2), S(318), W, S(44));
        bComecar = NovoBotao(pCalibrar, "Começar", Botao.Estilo.Principal, 0, S(370), W, S(52), 12.5f);
        int b3 = (W - S(20)) / 3;
        bSalvarCal = NovoBotao(pCalibrar, "Salvar e voltar", Botao.Estilo.Normal, 0, S(436), b3, S(36), 9.5f);
        var bSoMinha = NovoBotao(pCalibrar, "", Botao.Estilo.Normal, b3 + S(10), S(436), b3, S(36), 9.5f);  // só a voz calibrada ativa o Jarvis
        voltar = NovoBotao(pCalibrar, "Voltar sem salvar", Botao.Estilo.Normal, 2 * (b3 + S(10)), S(436), b3, S(36), 9.5f);
        Func<bool> soMinha = () => { var v = N.ConfigEfetiva("so_minha_voz"); return v == null || Convert.ToString(v).ToLower() == "true"; };
        Action mostraSo = () => { bSoMinha.Text = soMinha() ? "✓ Só a minha voz" : "Qualquer voz"; bSoMinha.Invalidate(); };
        bSoMinha.Click += (s, e) => { N.SalvarConfig("so_minha_voz", !soMinha()); mostraSo(); }; mostraSo();
        bSalvarCal.Enabled = false;
        bComecar.Click += (s, e) => ComecaCalibrar();
        bSalvarCal.Click += (s, e) => { ParaCalibrar(); N.SalvarConfig("sensibilidade", sugerido); N.OficializaVozDono(); FechaCalibrar(); };
        voltar.Click += (s, e) => FechaCalibrar();
    }

    Botao voltar; bool calObrigatoria;
    const string TEXTO_CALIB = "Clique em Começar e fale \"Ei Jarvis\" umas 6 vezes, com uma pausa entre elas. Ele também grava a sua voz, pra só você conseguir ativar ele.";
    /// obrigatoria: primeiro uso. Sem "Voltar sem salvar"; o Jarvis só abre depois do "Salvar".
    void AbreCalibrar(bool obrigatoria = false)
    {
        calObrigatoria = obrigatoria; voltar.Visible = !obrigatoria; if (obrigatoria) reabrirDepois = true;
        lCalib.Text = obrigatoria ? "Antes de usar, calibre a sua voz (1 minuto, uma vez só): clique em Começar e fale \"Ei Jarvis\" umas 6 vezes, com uma pausa entre elas." : TEXTO_CALIB;
        bSalvarCal.Text = obrigatoria ? "Salvar e abrir o Jarvis" : "Salvar e voltar";
        notas.Valores.Clear(); var lim = N.ConfigEfetiva("sensibilidade"); notas.Limite = lim != null ? Convert.ToDouble(lim) : 0.3; notas.Invalidate();
        lSugestao.Text = ""; bSalvarCal.Enabled = false; bComecar.Enabled = true; bComecar.Text = "Começar"; Mostra(pCalibrar);
    }

    void ComecaCalibrar()
    {
        bComecar.Enabled = false; bComecar.Text = "Preparando o microfone…";
        Task.Factory.StartNew(() =>
        {
            reabrirDepois = reabrirDepois || N.JarvisRodando(); N.FecharJarvis();  // o Jarvis aberto responderia a cada "Ei Jarvis"
            procCal = N.Iniciar(Path.Combine(N.Py, "python.exe"), "\"" + Path.Combine(N.App, "jarvis.py") + "\" --calibrar-json", N.App, l => BeginInvoke((Action)(() => LinhaCalib(l))));
        });
    }

    void LinhaCalib(string l)
    {
        if (l.StartsWith("PRONTO")) { bComecar.Text = "Ouvindo… fale \"Ei Jarvis\""; return; }
        if (l.StartsWith("VOZ ")) { lSugestao.Text += "\nSua voz foi gravada (" + l.Substring(4).Trim() + " vezes): com \"Só a minha voz\", outra pessoa não ativa ele."; return; }
        if (!l.StartsWith("NOTA ")) return;
        double n; if (!double.TryParse(l.Substring(5), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out n)) return;
        if (n < 0.15) return;  // som parecido, não um "Ei Jarvis"
        notas.Valores.Add(n); notas.Invalidate();
        var ord = notas.Valores.OrderBy(x => x).ToList(); var q = ord[ord.Count / 4];
        sugerido = q >= 0.45 ? 0.3 : Math.Max(0.25, Math.Round(q * 0.7, 2));
        lSugestao.Text = notas.Valores.Count + " tentativa(s), notas de " + ord.First().ToString("0.00") + " a " + ord.Last().ToString("0.00") + ".  Limite sugerido: " + sugerido.ToString("0.00") + (notas.Valores.Count < 4 ? "  (fale mais algumas vezes)" : "");
        bSalvarCal.Enabled = notas.Valores.Count >= 3;
    }

    void ParaCalibrar() { try { if (procCal != null && !procCal.HasExited) { procCal.Kill(); procCal.WaitForExit(2000); } } catch { } }

    void FechaCalibrar()
    {
        ParaCalibrar(); N.DescartaVozNova();  // sem "Salvar", a voz gravada agora não vale
        procCal = null; N.EncerraProcessosDoRuntime();
        if (reabrirDepois && N.Calibrado()) { N.AbrirJarvis(null); reabrirDepois = false; if (calObrigatoria) { principal.Text = "Jarvis aberto"; lStatus.Text = "Pronto! Fale \"Ei Jarvis\". Pode fechar esta janela."; } }
        calObrigatoria = false; voltar.Visible = true;
        Mostra(pPrincipal);
    }

    // ---------- Spotify ----------
    TextBox tCid; Label lSpot;
    void MontaSpotify()
    {
        pSpotify = Pagina(); var W = pSpotify.Width;
        Rotulo(pSpotify, "Spotify (opcional)", 24, true, Cor.Texto, 0, S(6), W, S(48));
        Rotulo(pSpotify, "Sem configurar nada, o Jarvis já pausa, pula, mexe no volume e diz que música está tocando. Pra ele tocar a música exata que você pedir, cole aqui o Client ID do seu app do Spotify. Funciona com conta grátis; com Premium fica mais rápido.", 10.5f, false, Cor.Sub, S(2), S(60), W, S(70));
        var link = NovoBotao(pSpotify, "Como pegar o Client ID (2 minutos)", Botao.Estilo.Normal, 0, S(140), W, S(36), 9.5f);
        link.Click += (s, e) => Process.Start(new ProcessStartInfo("https://ei-jarvis.vercel.app/#spotify") { UseShellExecute = true });
        tCid = new TextBox { Location = new Point(0, S(196)), Size = new Size(W, S(34)), Font = Desenho.Fonte(12, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
        pSpotify.Controls.Add(tCid);
        lSpot = Rotulo(pSpotify, "", 10, false, Cor.Sub, S(2), S(244), W, S(60));
        var conectar = NovoBotao(pSpotify, "Conectar", Botao.Estilo.Principal, 0, S(370), W, S(52), 12.5f);
        var voltar = NovoBotao(pSpotify, "Voltar", Botao.Estilo.Normal, 0, S(436), W, S(36), 9.5f);
        voltar.Click += (s, e) => Mostra(pPrincipal);
        conectar.Click += (s, e) =>
        {
            var cid = tCid.Text.Trim();
            if (!System.Text.RegularExpressions.Regex.IsMatch(cid, "^[0-9a-fA-F]{32}$")) { lSpot.ForeColor = Cor.Amarelo; lSpot.Text = "O Client ID tem 32 letras e números. Copie de novo da página do seu app no Spotify."; return; }
            N.SalvarConfig("spotify_client_id", cid); conectar.Enabled = false; lSpot.ForeColor = Cor.Sub;
            lSpot.Text = "Abrindo o Spotify no navegador: clique em Concordo e volte aqui.";
            Task.Factory.StartNew(() =>
            {
                var cod = N.Rodar(Path.Combine(N.Py, "python.exe"), "-c \"import caminhos, spotify; spotify.token(caminhos.config()['spotify_client_id']); print('OK')\"", N.App, null);
                BeginInvoke((Action)(() => { conectar.Enabled = true; lSpot.ForeColor = cod == 0 ? Cor.Verde : Cor.Vermelho; lSpot.Text = cod == 0 ? "Spotify conectado. Pode pedir: \"Ei Jarvis, toca...\"" : "Não deu pra conectar. Confira o Client ID e o endereço de retorno. Detalhes em " + N.LogPath; }));
            });
        };
    }

    void AbreSpotify() { var c = N.ConfigEfetiva("spotify_client_id"); tCid.Text = c != null ? c.ToString() : ""; lSpot.Text = File.Exists(Path.Combine(N.Dados, "spotify_token.json")) ? "Já conectado." : ""; lSpot.ForeColor = Cor.Verde; Mostra(pSpotify); }

    // ---------- IA local ----------
    Label lIA, lAgente; Botao bIAacao, bLogin; Barra barraIA; readonly Dictionary<string, Botao> bAgente = new Dictionary<string, Botao>();
    void MontaIA()
    {
        pIA = Pagina(); var W = pIA.Width;
        Rotulo(pIA, "IA local (opcional)", 18, true, Cor.Texto, 0, S(2), W, S(36));
        Rotulo(pIA, "Pra pedidos fora do comum e perguntas: roda no seu PC, só no processador, sem placa de vídeo. Uns 4 GB.", 10, false, Cor.Sub, S(2), S(40), W, S(44));
        lIA = Rotulo(pIA, "", 10, false, Cor.Texto, S(2), S(86), W, S(24));
        Rotulo(pIA, "IA que executa tarefas", 18, true, Cor.Texto, 0, S(122), W, S(36));
        Rotulo(pIA, "Fale \"Ei Jarvis, pede pro Claude organizar os Downloads\".\nEla mostra o plano e só age depois do seu sim. Usa a sua conta, sem API paga.", 10, false, Cor.Sub, S(2), S(160), W, S(44));
        int aw = (W - S(30)) / 4;
        for (int i = 0; i < N.Agentes.Length; i++)
        {
            var ia = N.Agentes[i]; var b = NovoBotao(pIA, N.NomeAgente(ia), Botao.Estilo.Normal, i * (aw + S(10)), S(210), aw, S(40), 9.5f); bAgente[ia] = b;
            b.Click += (s, e) => ClicaAgente(ia);
        }
        lAgente = Rotulo(pIA, "", 9.5f, false, Cor.Sub, S(2), S(258), W - S(190), S(44));
        bLogin = NovoBotao(pIA, "Entrar na conta", Botao.Estilo.Normal, W - S(180), S(260), S(180), S(36), 9.5f);
        bLogin.Click += (s, e) => { var ia = Convert.ToString(N.ConfigEfetiva("agente")); if (N.AgenteExe(ia) != null) N.LoginAgente(ia); };
        barraIA = new Barra { Location = new Point(0, S(350)), Size = new Size(W, S(8)), Visible = false }; pIA.Controls.Add(barraIA);
        bIAacao = NovoBotao(pIA, "", Botao.Estilo.Principal, 0, S(370), W, S(52), 12.5f);
        var voltar = NovoBotao(pIA, "Voltar", Botao.Estilo.Normal, 0, S(436), W, S(36), 9.5f);
        voltar.Click += (s, e) => { if (!ocupado) Mostra(pPrincipal); };
        bIAacao.Click += (s, e) =>
        {
            var pronta = N.OllamaInstalado() && N.ModeloIAInstalado(); var c = Convert.ToString(N.ConfigEfetiva("cerebro")); var ligada = c == "local" || (c == "auto" && pronta);
            if (pronta) { N.SalvarConfig("cerebro", ligada ? "nenhum" : "local"); AtualizaIA(); return; }
            ocupado = true; bIAacao.Enabled = false; barraIA.Visible = true;
            Action<string> msg = m => BeginInvoke((Action)(() => lIA.Text = m)); Action<double> prog = p => BeginInvoke((Action)(() => barraIA.Valor = p));
            Task.Factory.StartNew(() =>
            {
                try { N.InstalarIA(msg, prog); BeginInvoke((Action)(() => { ocupado = false; barraIA.Visible = false; bIAacao.Enabled = true; AtualizaIA(); })); }
                catch (Exception ex) { N.Log("ERRO IA: " + ex); BeginInvoke((Action)(() => { ocupado = false; bIAacao.Enabled = true; lIA.ForeColor = Cor.Vermelho; lIA.Text = "Deu erro: " + ex.Message + "  Detalhes em " + N.LogPath; })); }
            }, TaskCreationOptions.LongRunning);
        };
    }

    void AtualizaIA()
    {
        var pronta = N.OllamaInstalado() && N.ModeloIAInstalado(); var cc = Convert.ToString(N.ConfigEfetiva("cerebro")); var ligada = cc == "local" || (cc == "auto" && pronta);  // "auto": ligada se instalada
        lIA.ForeColor = pronta && ligada ? Cor.Verde : Cor.Texto;
        lIA.Text = pronta ? (ligada ? "IA local instalada e ligada." : "IA local instalada, mas desligada.") : "IA local não instalada.";
        bIAacao.Text = pronta ? (ligada ? "Desligar a IA local" : "Ligar a IA local") : "Instalar a IA local (≈ 4 GB)";
    }

    void AbreIA() { AtualizaIA(); AtualizaAgentes(); Mostra(pIA); }

    void AtualizaAgentes()
    {
        var escolhida = Convert.ToString(N.ConfigEfetiva("agente") ?? "");
        foreach (var ia in N.Agentes)
        {
            var tem = N.AgenteExe(ia) != null;
            bAgente[ia].Text = (ia == escolhida && tem ? "✓ " : tem ? "" : "+ ") + N.NomeAgente(ia);
            bAgente[ia].Enabled = !ocupado; bAgente[ia].Invalidate();
        }
        var ok = escolhida.Length > 0 && N.AgenteExe(escolhida) != null;
        lAgente.ForeColor = ok ? Cor.Verde : Cor.Sub;
        lAgente.Text = ok ? N.NomeAgente(escolhida) + " escolhida. Se for a primeira vez, entre na sua conta." : "Escolha uma. As com + o launcher instala (a do Antigravity abre a página de download).";
        bLogin.Visible = ok;
    }

    void ClicaAgente(string ia)
    {
        if (ocupado) return;
        if (N.AgenteExe(ia) != null) { N.SalvarConfig("agente", ia); AtualizaAgentes(); return; }
        ocupado = true; foreach (var b in bAgente.Values) b.Enabled = false; lAgente.ForeColor = Cor.Sub;
        Action<string> msg = m => BeginInvoke((Action)(() => lAgente.Text = m));
        Task.Factory.StartNew(() =>
        {
            try
            {
                N.InstalarAgente(ia, msg);
                BeginInvoke((Action)(() => { ocupado = false; if (N.AgenteExe(ia) != null) { N.SalvarConfig("agente", ia); AtualizaAgentes(); N.LoginAgente(ia); } else AtualizaAgentes(); }));
            }
            catch (Exception ex) { N.Log("ERRO agente: " + ex); BeginInvoke((Action)(() => { ocupado = false; AtualizaAgentes(); lAgente.ForeColor = Cor.Vermelho; lAgente.Text = "Deu erro: " + ex.Message + "  Log: " + N.LogPath; })); }
        }, TaskCreationOptions.LongRunning);
    }

    // ---------- configurações (tudo vai pro dados/config.json; o Jarvis aberto percebe e reinicia sozinho) ----------
    Panel pConfig; readonly List<Action> atualizaConfig = new List<Action>(); List<string> mics;

    void MontaConfig()
    {
        pConfig = Pagina(); var W = pConfig.Width; int y = S(56), lw = W - S(170), bw = S(160), h = S(38);
        Rotulo(pConfig, "Configurações", 22, true, Cor.Texto, 0, S(2), S(230), S(46));
        var bAtalhos = NovoBotao(pConfig, "Atalhos de voz (clipe)…", Botao.Estilo.Principal, W - S(230), S(12), S(230), S(34), 9.5f);
        bAtalhos.Click += (s, e) => { pConfig.Focus(); AbreAtalhos(); };
        Action<string, string, Func<bool>, Action<bool>> chave = (texto, dica, ler, gravar) =>
        {
            var l = Rotulo(pConfig, texto, 10, false, Cor.Texto, S(2), y + S(2), lw, S(20));
            Rotulo(pConfig, dica, 8.5f, false, Cor.Sub, S(2), y + S(21), lw, S(18));
            var b = NovoBotao(pConfig, "", Botao.Estilo.Normal, W - bw, y + S(4), bw, S(30), 9);
            Action mostra = () => { var v = ler(); b.Text = v ? "✓ Ligado" : "Desligado"; b.Invalidate(); };
            b.Click += (s, e) => { gravar(!ler()); mostra(); }; atualizaConfig.Add(mostra); y += h;
        };
        Action<string, string, Func<bool>, Action<bool>, string, string> escolha = (texto, dica, ler, gravar, sim, nao) =>
        {
            Rotulo(pConfig, texto, 10, false, Cor.Texto, S(2), y + S(2), lw, S(20));
            Rotulo(pConfig, dica, 8.5f, false, Cor.Sub, S(2), y + S(21), lw, S(18));
            var b = NovoBotao(pConfig, "", Botao.Estilo.Normal, W - bw, y + S(4), bw, S(30), 9);
            Action mostra = () => { b.Text = ler() ? sim : nao; b.Invalidate(); };
            b.Click += (s, e) => { gravar(!ler()); mostra(); }; atualizaConfig.Add(mostra); y += h;
        };
        Func<string, bool> liga = k => { var v = N.ConfigEfetiva(k); return v is bool ? (bool)v : v != null && Convert.ToString(v).ToLower() == "true"; };
        chave("Ilha no topo da tela", "Mostra o que ouviu e respondeu", () => liga("ilha"), v => N.SalvarConfig("ilha", v));
        {   // tamanho da ilha, na mesma linha: Pequena, Normal, Grande, Enorme
            var bTam = NovoBotao(pConfig, "", Botao.Estilo.Normal, W - bw - S(8) - S(124), y - h + S(4), S(124), S(30), 9);
            string[] tams = { "pequena", "normal", "grande", "enorme" };
            Func<int> tam = () => { int i = Array.IndexOf(tams, Convert.ToString(N.ConfigEfetiva("tamanho_ilha") ?? "normal").ToLower()); return i < 0 ? 1 : i; };
            Action mostraTam = () => { var t = tams[tam()]; bTam.Text = "Tamanho: " + char.ToUpper(t[0]) + t.Substring(1); bTam.Invalidate(); };
            bTam.Click += (s, e) => { N.SalvarConfig("tamanho_ilha", tams[(tam() + 1) % tams.Length]); mostraTam(); };
            atualizaConfig.Add(mostraTam); bTam.BringToFront();  // o rótulo da linha é largo e ficaria por cima
        }
        chave("Ilha por cima de jogos", "Aparece mesmo com jogo em tela cheia", () => liga("ilha_em_jogo"), v => N.SalvarConfig("ilha_em_jogo", v));
        chave("Música tocando na ilha", "Mostra a música atual quando ele está quieto", () => liga("ilha_musica"), v => N.SalvarConfig("ilha_musica", v));
        chave("Confirmar antes de desligar", "Pergunta antes de desligar, reiniciar ou sair", () => liga("confirmar_desligar"), v => N.SalvarConfig("confirmar_desligar", v));
        chave("Atualizar sozinho", "Em segundo plano, nunca durante jogo", () => liga("atualizar_sozinho"), v => N.SalvarConfig("atualizar_sozinho", v));
        chave("Ajudar a melhorar o Jarvis", "Manda erros e pedidos não entendidos, nunca a voz", () => liga("telemetria"), v => N.SalvarConfig("telemetria", v));
        {   // voz: qual (Kokoro: Alex, Santa, Dora; ou a antiga do Piper), estilo, efeito "IA" e pronúncia dos nomes em inglês, numa linha só
            Rotulo(pConfig, "Voz", 10, false, Cor.Texto, S(2), y + S(2), S(120), S(20));
            Rotulo(pConfig, "Clique e ouça uma amostra", 8.5f, false, Cor.Sub, S(2), y + S(21), S(160), S(18));
            int bw3 = (W - S(170) - S(18)) / 4; int x0 = S(170);
            var bQual = NovoBotao(pConfig, "", Botao.Estilo.Normal, x0, y + S(4), bw3, S(30), 9);
            var bEst = NovoBotao(pConfig, "", Botao.Estilo.Normal, x0 + bw3 + S(6), y + S(4), bw3, S(30), 9);
            var bEf = NovoBotao(pConfig, "", Botao.Estilo.Normal, x0 + 2 * (bw3 + S(6)), y + S(4), bw3, S(30), 9);
            var bPron = NovoBotao(pConfig, "", Botao.Estilo.Normal, x0 + 3 * (bw3 + S(6)), y + S(4), bw3, S(30), 9);
            string[] ids = { "pm_alex", "pm_santa", "pf_dora", "piper" }, nomes = { "Voz: Alex", "Voz: Santa", "Voz: Dora", "Voz: antiga" };
            Func<int> qual = () => {
                if (Convert.ToString(N.ConfigEfetiva("voz_motor") ?? "kokoro") != "kokoro") return 3;
                int i = Array.IndexOf(ids, Convert.ToString(N.ConfigEfetiva("voz_kokoro") ?? "pm_alex")); return i < 0 ? 0 : i; };
            Func<bool> calmo = () => Convert.ToString(N.ConfigEfetiva("voz_estilo") ?? "calmo") != "natural";
            Func<bool> misto = () => { var v = N.ConfigEfetiva("voz_ingles"); return v == null || liga("voz_ingles"); };
            Action mostraVoz = () => { bQual.Text = nomes[qual()]; bQual.Invalidate(); bEst.Text = calmo() ? "Calmo" : "Natural"; bEf.Text = liga("voz_efeito") ? "✓ Efeito IA" : "Sem efeito"; bPron.Text = misto() ? "Misto" : "Tudo PT"; bEst.Invalidate(); bEf.Invalidate(); bPron.Invalidate(); };
            bQual.Click += (s, e) => {
                int i = (qual() + 1) % ids.Length;
                if (ids[i] == "piper") N.SalvarConfig("voz_motor", "piper");
                else { N.SalvarConfig("voz_motor", "kokoro"); N.SalvarConfig("voz_kokoro", ids[i]); }
                mostraVoz(); N.TocarPrevia(); };
            bEst.Click += (s, e) => { N.SalvarConfig("voz_estilo", calmo() ? "natural" : "calmo"); mostraVoz(); N.TocarPrevia(); };
            bEf.Click += (s, e) => { N.SalvarConfig("voz_efeito", !liga("voz_efeito")); mostraVoz(); N.TocarPrevia(); };
            bPron.Click += (s, e) => { N.SalvarConfig("voz_ingles", !misto()); mostraVoz(); N.TocarPrevia(); };
            atualizaConfig.Add(mostraVoz); y += h;
        }

        // atalhos: Iniciar e Área de Trabalho (liga/desliga) e o "Fixar…" (o Windows só deixa a própria pessoa fixar)
        Rotulo(pConfig, "Atalhos", 10, false, Cor.Texto, S(2), y + S(8), S(120), S(22));
        int tw3 = (W - S(130) - S(16)) / 3;
        var bIni = NovoBotao(pConfig, "", Botao.Estilo.Normal, S(130), y + S(4), tw3, S(30), 9);
        var bArea = NovoBotao(pConfig, "", Botao.Estilo.Normal, S(130) + tw3 + S(8), y + S(4), tw3, S(30), 9);
        var bFixar = NovoBotao(pConfig, "Fixar no Iniciar…", Botao.Estilo.Normal, S(130) + 2 * (tw3 + S(8)), y + S(4), tw3, S(30), 9);
        Action mostraAt = () => { bIni.Text = (N.AtalhoNoIniciar() ? "✓ " : "") + "Menu Iniciar"; bArea.Text = (N.AtalhoNaArea() ? "✓ " : "") + "Área de Trab."; bIni.Invalidate(); bArea.Invalidate(); };
        bIni.Click += (s, e) => { N.DefineAtalhoIniciar(!N.AtalhoNoIniciar()); mostraAt(); };
        bArea.Click += (s, e) => { N.DefineAtalhoArea(!N.AtalhoNaArea()); mostraAt(); };
        bFixar.Click += (s, e) => N.MostraAtalhoPraFixar();
        atualizaConfig.Add(mostraAt); y += h;

        Rotulo(pConfig, "Microfone e volume", 10, false, Cor.Texto, S(2), y + S(8), S(165), S(22));
        var bMic = NovoBotao(pConfig, "", Botao.Estilo.Normal, S(170), y + S(4), W - S(170) - S(196), S(30), 9);
        {   // volume da voz do Jarvis (10% a 100%); cada clique toca a amostra no volume novo
            var bMenos = NovoBotao(pConfig, "−", Botao.Estilo.Normal, W - S(190), y + S(4), S(34), S(30), 11);
            var bVol = NovoBotao(pConfig, "", Botao.Estilo.Normal, W - S(152), y + S(4), S(114), S(30), 9);
            var bMais = NovoBotao(pConfig, "+", Botao.Estilo.Normal, W - S(34), y + S(4), S(34), S(30), 11);
            Func<int> vol = () => { int v; return int.TryParse(Convert.ToString(N.ConfigEfetiva("volume_voz") ?? "100"), out v) ? Math.Max(5, Math.Min(100, v)) : 100; };
            Action mostraVol = () => { bVol.Text = "Volume " + vol() + "%"; bVol.Invalidate(); };
            Action<int> muda = d => { int v = Math.Max(5, Math.Min(100, vol() + d)); N.SalvarConfig("volume_voz", v); mostraVol(); N.TocarPrevia(); };
            bMenos.Click += (s, e) => muda(-5); bMais.Click += (s, e) => muda(5); bVol.Click += (s, e) => N.TocarPrevia();  // de 5 em 5
            atualizaConfig.Add(mostraVol);
        }
        Action mostraMic = () => { var m = Convert.ToString(N.ConfigEfetiva("microfone") ?? ""); bMic.Text = m.Length == 0 ? "Padrão do Windows" : m; bMic.Invalidate(); };
        bMic.Click += (s, e) =>  // cada clique passa pro próximo microfone da lista
        {
            if (mics == null || mics.Count == 0) mics = N.Microfones();
            var opcoes = new List<string> { "" }; opcoes.AddRange(mics);
            var atual = Convert.ToString(N.ConfigEfetiva("microfone") ?? ""); var i = opcoes.FindIndex(o => o.Length > 0 && atual.Length > 0 && (o.StartsWith(atual) || atual.StartsWith(o)));
            N.SalvarConfig("microfone", opcoes[(Math.Max(i, 0) + 1) % opcoes.Count]); mostraMic();
        };
        atualizaConfig.Add(mostraMic); y += h;

        // cidade do clima e limite da IA na mesma linha (a página não cabia mais uma linha com o "Ajudar a melhorar")
        Func<int, int, TextBox> campo = (x, largura) =>
        {
            var t = new TextBox { Location = new Point(x, y + S(5)), Size = new Size(largura, S(28)), Font = Desenho.Fonte(10.5f, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
            pConfig.Controls.Add(t); return t;
        };
        Rotulo(pConfig, "Cidade do clima", 10, false, Cor.Texto, S(2), y + S(2), S(150), S(20));
        Rotulo(pConfig, "vazio = onde você está", 8.5f, false, Cor.Sub, S(2), y + S(21), S(150), S(18));
        var tCidade = campo(S(156), W - S(156) - S(250));
        Rotulo(pConfig, "Limite de IA por dia", 10, false, Cor.Texto, W - S(70) - S(160), y + S(8), S(154), S(22));
        var tLimite = campo(W - S(70), S(70)); y += h;
        tCidade.Leave += (s, e) => N.SalvarConfig("cidade", tCidade.Text.Trim());
        tLimite.Leave += (s, e) => { int n; if (int.TryParse(tLimite.Text.Trim(), out n) && n >= 0 && n <= 10000) N.SalvarConfig("limite_chamadas_dia", n); else tLimite.Text = Convert.ToString(N.ConfigEfetiva("limite_chamadas_dia")); };
        foreach (var t in new[] { tCidade, tLimite }) t.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; pConfig.Focus(); } };
        atualizaConfig.Add(() => { tCidade.Text = Convert.ToString(N.ConfigEfetiva("cidade") ?? ""); tLimite.Text = Convert.ToString(N.ConfigEfetiva("limite_chamadas_dia") ?? ""); });

        var voltar = NovoBotao(pConfig, "Voltar", Botao.Estilo.Normal, 0, S(444), W, S(34), 9.5f);
        voltar.Click += (s, e) => { pConfig.Focus(); Mostra(pPrincipal); };
    }

    void AbreConfig() { mics = null; foreach (var a in atualizaConfig) a(); Mostra(pConfig); }

    // ---------- ar-condicionado LG (API oficial ThinQ: a pessoa gera o token no site da LG e cola aqui) ----------
    Panel pAr; TextBox tToken; Label lAr; Botao bSalvarAr;

    void MontaAr()
    {
        pAr = Pagina(); var W = pAr.Width;
        Rotulo(pAr, "Ar-condicionado LG", 22, true, Cor.Texto, 0, S(2), W, S(46));
        Rotulo(pAr, "Pra controlar por voz o ar que você já usa no app LG ThinQ. Uma vez só:\n" +
            "1. Abra o site da LG e entre com a mesma conta do app ThinQ.\n" +
            "2. Clique em ADD NEW TOKEN, marque todas as opções e CREATE TOKEN.\n" +
            "3. Copie o token e cole aqui embaixo.", 10, false, Cor.Sub, S(2), S(54), W, S(92));
        var site = NovoBotao(pAr, "Abrir o site da LG", Botao.Estilo.Normal, 0, S(150), S(200), S(34), 9.5f);
        site.Click += (s, e) => Process.Start(new ProcessStartInfo("https://connect-pat.lgthinq.com") { UseShellExecute = true });
        var tut = NovoBotao(pAr, "Passo a passo no site", Botao.Estilo.Normal, S(210), S(150), S(220), S(34), 9.5f);
        tut.Click += (s, e) => Process.Start(new ProcessStartInfo("https://ei-jarvis.vercel.app/#ar") { UseShellExecute = true });
        Rotulo(pAr, "Token da LG", 10, false, Cor.Texto, S(2), S(200), W, S(22));
        tToken = new TextBox { Location = new Point(0, S(224)), Size = new Size(W, S(30)), Font = Desenho.Fonte(10.5f, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, UseSystemPasswordChar = true };
        pAr.Controls.Add(tToken);
        lAr = Rotulo(pAr, "", 10, false, Cor.Sub, S(2), S(262), W, S(46));
        Rotulo(pAr, "Depois é só falar: \"Ei Jarvis, liga o ar\", \"ar em 23\", \"modo frio\",\n\"ventilação alta\", \"aumenta o ar\", \"como tá o ar\".", 9, false, Cor.Sub, S(2), S(316), W, S(44));
        bSalvarAr = NovoBotao(pAr, "Salvar e testar", Botao.Estilo.Principal, 0, S(374), W, S(48), 12);
        var voltar = NovoBotao(pAr, "Voltar", Botao.Estilo.Normal, 0, S(436), W, S(36), 9.5f);
        voltar.Click += (s, e) => { if (!ocupado) Mostra(pPrincipal); };
        bSalvarAr.Click += (s, e) =>
        {
            var tk = tToken.Text.Trim();
            if (tk.Length < 20) { lAr.ForeColor = Cor.Vermelho; lAr.Text = "Cole o token inteiro que o site da LG mostrou."; return; }
            N.SalvarLG(tk); ocupado = true; bSalvarAr.Enabled = false; lAr.ForeColor = Cor.Sub; lAr.Text = "Testando com a LG…";
            Task.Factory.StartNew(() =>
            {
                var saida = new System.Text.StringBuilder();
                N.Rodar(Path.Combine(N.Py, "python.exe"), "-c \"import lg; print(lg.testar())\"", N.App, l => { lock (saida) saida.AppendLine(l); });
                var r = saida.ToString().Trim().Split('\n').Last().Trim();
                BeginInvoke((Action)(() =>
                {
                    ocupado = false; bSalvarAr.Enabled = true;
                    if (r.StartsWith("OK ")) { lAr.ForeColor = Cor.Verde; lAr.Text = "Funcionou! Achei: " + r.Substring(3) + ".\nJá pode falar \"Ei Jarvis, liga o ar\"."; tToken.Text = ""; }
                    else { lAr.ForeColor = Cor.Vermelho; lAr.Text = r.Length > 0 ? r : "Não deu pra testar. Detalhes em " + N.LogPath; }
                }));
            }, TaskCreationOptions.LongRunning);
        };
    }

    void AbreAr()
    {
        tToken.Text = ""; lAr.ForeColor = N.LGConfigurado() ? Cor.Verde : Cor.Sub;
        lAr.Text = N.LGConfigurado() ? "Já configurado. Pra trocar de conta, cole um token novo." : "";
        Mostra(pAr);
    }

    // ---------- atalhos de voz: "clipa" = Alt+F8 (Medal) etc. A pessoa cadastra; vale em jogo (é a escolha dela) ----------
    CapturaTecla tMudo; Botao bModo;
    string ModoMudo() { var v = Convert.ToString(N.ConfigEfetiva("mutar_chamada_modo") ?? ""); return v == "segurar" ? "segurar" : "alternar"; }
    void MostraModo() { bModo.Text = ModoMudo() == "segurar" ? "Modo: Segurar" : "Modo: Alternar"; bModo.Invalidate(); }
    Panel pAtalhos; readonly List<TextBox> aFrase = new List<TextBox>(); readonly List<CapturaTecla> aTecla = new List<CapturaTecla>(); Botao bEmJogo;
    static readonly Dictionary<string, string[][]> PRONTOS = new Dictionary<string, string[][]> {
        // teclas de FÁBRICA de cada app (pesquisado em dez/2026); a pessoa ajusta se mudou no app dela
        { "Medal", new[] { new[] { "clipa|clipe|salva o clipe|clipa isso", "f8" }, new[] { "grava|começa a gravar|para de gravar", "alt+f7" } } },
        { "NVIDIA", new[] { new[] { "clipa|clipe|clipa isso|salva o clipe|salva o replay", "alt+f10" }, new[] { "grava|começa a gravar|para de gravar", "alt+f9" } } },
        { "AMD", new[] { new[] { "clipa|clipe|clipa isso|salva o clipe|salva o replay", "ctrl+shift+s" } } },
        { "Xbox", new[] { new[] { "clipa|clipe|clipa isso|salva o clipe|grava isso", "win+alt+g" }, new[] { "grava|começa a gravar|para de gravar", "win+alt+r" } } },
        { "Steam", new[] { new[] { "grava|começa a gravar|para de gravar", "ctrl+f11" }, new[] { "marca|marca isso|marcador", "ctrl+f12" } } } };

    void MontaAtalhos()
    {
        pAtalhos = Pagina(); var W = pAtalhos.Width;
        Rotulo(pAtalhos, "Atalhos de voz", 22, true, Cor.Texto, 0, S(2), W, S(46));
        Rotulo(pAtalhos, "Fale a frase depois do \"Ei Jarvis\" e ele aperta as teclas. Use | pra variações.\nPra marcar a tecla: clique no campo e aperte a combinação. Iguais às do seu app de clipe.", 9, false, Cor.Sub, S(2), S(48), W, S(38));
        Rotulo(pAtalhos, "Prontos:", 9.5f, false, Cor.Texto, S(2), S(98), S(70), S(24));
        int px = S(76);
        int pw = (W - S(76) - 4 * S(6)) / 5;
        foreach (var nome in new[] { "Medal", "NVIDIA", "AMD", "Xbox", "Steam" })
        {
            var n = nome; var b = NovoBotao(pAtalhos, n, Botao.Estilo.Normal, px, S(92), pw, S(30), 9); px += pw + S(6);
            b.Click += (s, e) =>
            {
                var p = PRONTOS[n];
                var atuais = Enumerable.Range(0, aFrase.Count).Where(i => aFrase[i].Text.Trim().Length > 0 && aTecla[i].Combo.Length > 0)
                    .Select(i => "  " + aFrase[i].Text.Trim().Split('|')[0] + " = " + aTecla[i].Combo.ToUpper()).ToList();
                if (atuais.Count > 0)  // nunca apaga os atalhos da pessoa sem perguntar (já trocou Alt+F8 do usuário por F8 de fábrica)
                {
                    var novos = string.Join("\n", p.Select(x => "  " + x[0].Split('|')[0] + " = " + x[1].ToUpper()));
                    var msg = "Trocar os seus atalhos pelos de FÁBRICA do " + n + "?\n\nSaem:\n" + string.Join("\n", atuais) + "\n\nEntram:\n" + novos +
                              "\n\nSe você mudou as teclas no " + n + ", as de fábrica não vão funcionar.";
                    if (MessageBox.Show(this, msg, "Atalhos prontos", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
                }
                for (int i = 0; i < aFrase.Count; i++) { aFrase[i].Text = i < p.Length ? p[i][0] : ""; aTecla[i].Combo = i < p.Length ? p[i][1] : ""; }
                SalvaAtalhos();
            };
        }
        Rotulo(pAtalhos, "Frase", 8.5f, false, Cor.Sub, S(2), S(130), S(200), S(18)); Rotulo(pAtalhos, "Teclas", 8.5f, false, Cor.Sub, W - S(232), S(130), S(150), S(18));
        for (int i = 0; i < 5; i++)
        {
            int y = S(150) + i * S(36);
            var f = new TextBox { Location = new Point(0, y), Size = new Size(W - S(244), S(28)), Font = Desenho.Fonte(10, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
            var t = new CapturaTecla { Location = new Point(W - S(232), y), Size = new Size(S(186), S(28)), Font = Desenho.Fonte(10, true), BackColor = Cor.Cartao, ForeColor = Cor.Ciano, BorderStyle = BorderStyle.FixedSingle };
            var x = NovoBotao(pAtalhos, "✕", Botao.Estilo.Normal, W - S(38), y, S(38), S(28), 9);
            pAtalhos.Controls.Add(f); pAtalhos.Controls.Add(t); aFrase.Add(f); aTecla.Add(t);
            f.Leave += (s, e) => SalvaAtalhos(); t.Mudou += SalvaAtalhos;
            x.Click += (s, e) => { f.Text = ""; t.Combo = ""; SalvaAtalhos(); };
        }
        // mutar a call: o Jarvis SEGURA esta tecla do "Ei Jarvis" até terminar de responder ("Pressionar para silenciar" do Discord)
        Rotulo(pAtalhos, "Mutar a call enquanto fala com o Jarvis", 10, false, Cor.Texto, S(2), S(330), W, S(20));
        Rotulo(pAtalhos, "No Discord, grave a mesma tecla em \"Ativar/desativar microfone\" (Alternar) ou \"Pressionar para silenciar\" (Segurar).", 8.5f, false, Cor.Sub, S(2), S(349), W, S(18));
        tMudo = new CapturaTecla { Location = new Point(0, S(370)), Size = new Size(S(140), S(28)), Font = Desenho.Fonte(10, true), BackColor = Cor.Cartao, ForeColor = Cor.Ciano, BorderStyle = BorderStyle.FixedSingle };
        pAtalhos.Controls.Add(tMudo); tMudo.Mudou += () => N.SalvarConfig("mutar_chamada_teclas", tMudo.Combo);
        var bF13 = NovoBotao(pAtalhos, "Usar F13", Botao.Estilo.Normal, S(148), S(370), S(96), S(28), 9);
        bF13.Click += (s, e) => { tMudo.Combo = "f13"; N.SalvarConfig("mutar_chamada_teclas", "f13"); };
        bModo = NovoBotao(pAtalhos, "", Botao.Estilo.Normal, S(252), S(370), S(110), S(28), 9);
        bModo.Click += (s, e) => { N.SalvarConfig("mutar_chamada_modo", ModoMudo() == "alternar" ? "segurar" : "alternar"); MostraModo(); };
        var bTesta = NovoBotao(pAtalhos, "Apertar em 3 s", Botao.Estilo.Normal, S(370), S(370), W - S(370), S(28), 9);
        bTesta.Click += (s, e) =>
        {
            if (tMudo.Combo.Length == 0) return; var c = tMudo.Combo; bTesta.Text = "Clique no campo do Discord…"; bTesta.Invalidate();
            Task.Factory.StartNew(() => { Thread.Sleep(3000); N.ApertaTeclas(c); BeginInvoke((Action)(() => { bTesta.Text = "Apertar em 3 s"; bTesta.Invalidate(); })); });
        };
        bEmJogo = NovoBotao(pAtalhos, "", Botao.Estilo.Normal, W - S(160), S(408), S(160), S(28), 9);
        Rotulo(pAtalhos, "Atalhos durante jogos", 10, false, Cor.Texto, S(2), S(404), W - S(170), S(20));
        Rotulo(pAtalhos, "Tecla simulada em jogo pode ser notada pelo anti-cheat.", 8.5f, false, Cor.Sub, S(2), S(423), W - S(170), S(18));
        bEmJogo.Click += (s, e) => { N.SalvarConfig("atalhos_em_jogo", !EmJogoLigado()); MostraEmJogo(); };
        var voltar = NovoBotao(pAtalhos, "Voltar", Botao.Estilo.Normal, 0, S(452), W, S(30), 9.5f);
        voltar.Click += (s, e) => { SalvaAtalhos(); pAtalhos.Focus(); AbreConfig(); };
    }

    bool EmJogoLigado() { var v = N.ConfigEfetiva("atalhos_em_jogo"); return !(v is bool) || (bool)v; }
    void MostraEmJogo() { bEmJogo.Text = EmJogoLigado() ? "✓ Ligado" : "Desligado"; bEmJogo.Invalidate(); }

    void SalvaAtalhos()
    {
        var lista = new List<Dictionary<string, object>>();
        for (int i = 0; i < aFrase.Count; i++)
            if (aFrase[i].Text.Trim().Length > 0 && aTecla[i].Combo.Length > 0) lista.Add(new Dictionary<string, object> { { "frase", aFrase[i].Text.Trim() }, { "teclas", aTecla[i].Combo } });
        N.SalvarConfig("atalhos_voz", lista);
    }

    void AbreAtalhos()
    {
        var lido = N.ConfigEfetiva("atalhos_voz") as System.Collections.IEnumerable; int i = 0;
        foreach (var f in aFrase) f.Text = ""; foreach (var t in aTecla) t.Combo = "";
        if (lido != null) foreach (var item in lido)
        {
            var d = item as IDictionary<string, object>; if (d == null || i >= aFrase.Count) continue;
            aFrase[i].Text = Convert.ToString(d.ContainsKey("frase") ? d["frase"] : ""); aTecla[i].Combo = Convert.ToString(d.ContainsKey("teclas") ? d["teclas"] : ""); i++;
        }
        tMudo.Combo = Convert.ToString(N.ConfigEfetiva("mutar_chamada_teclas") ?? ""); MostraModo();
        MostraEmJogo(); Mostra(pAtalhos);
    }

    // ---------- desinstalar ----------
    Botao bSim;
    void MontaDesinstalar()
    {
        pDesinstalar = Pagina(); var W = pDesinstalar.Width;
        Rotulo(pDesinstalar, "Desinstalar o Jarvis?", 24, true, Cor.Texto, 0, S(6), W, S(48));
        var l = Rotulo(pDesinstalar, "Remove o programa, o Python embutido, os modelos de voz, os atalhos e a abertura com o Windows.\n\nSuas configurações (Spotify, calibração, correções) ficam guardadas em " + N.Dados + ", caso você instale de novo.", 10.5f, false, Cor.Sub, S(2), S(64), W, S(150));
        var sim = NovoBotao(pDesinstalar, "Desinstalar", Botao.Estilo.Perigo, 0, S(370), W, S(52), 12.5f); bSim = sim;
        var nao = NovoBotao(pDesinstalar, "Cancelar", Botao.Estilo.Normal, 0, S(436), W, S(36), 9.5f);
        nao.Click += (s, e) => { if (modoDesinstalar) Close(); else Mostra(pPrincipal); };
        sim.Click += (s, e) =>
        {
            sim.Enabled = nao.Enabled = false; ocupado = true;
            Task.Factory.StartNew(() =>
            {
                try { N.Desinstalar(m => BeginInvoke((Action)(() => l.Text = m))); }
                catch (Exception ex) { N.Log("ERRO desinstalar: " + ex); BeginInvoke((Action)(() => l.Text = "Deu erro: " + ex.Message)); }
                BeginInvoke((Action)(() => { ocupado = false; nao.Enabled = true; nao.Text = "Fechar"; nao.Click += (s2, e2) => Close(); if (fecharAoTerminar) Close(); }));
            });
        };
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (procCal != null) { try { if (!procCal.HasExited) procCal.Kill(); } catch { } N.EncerraProcessosDoRuntime(); if (reabrirDepois && N.Calibrado()) N.AbrirJarvis(null); }
        base.OnFormClosing(e);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        using (var p = new Pen(Cor.Linha)) e.Graphics.DrawLine(p, S(310), S(70), S(310), ClientSize.Height - S(30));
    }
}

static class Programa
{
    public const string VERSAO = Versao.TEXTO;
    [DllImport("user32")] static extern bool SetProcessDPIAware();
    [DllImport("user32")] static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h);

    [STAThread]
    static void Main(string[] args)
    {
        System.Net.ServicePointManager.SecurityProtocol |= (System.Net.SecurityProtocolType)3072;  // TLS 1.2
        try { if (Directory.Exists(N.Raiz)) Directory.SetCurrentDirectory(N.Raiz); } catch { }  // aberto pelo Jarvis, herdava a pasta "app" e travava a troca dela na atualização
        try { SetProcessDPIAware(); } catch { }
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        bool criado; var unico = new Mutex(true, "Local\\JarvisLauncher", out criado);
        bool soPrint = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_PRINT") == "1";  // teste de tela (área de trabalho escondida): não mexe no launcher aberto
        if (!criado && args.Contains("/reaberto"))  // reiniciando depois de atualizar: espera a janela antiga fechar e assume o lugar dela
        {
            try { criado = unico.WaitOne(20000); } catch (AbandonedMutexException) { criado = true; }
        }
        if (!criado && !soPrint && !args.Contains("/atualizar") && !args.Contains("/silencioso"))  // só um launcher por vez: traz pra frente o que já está aberto
        {
            var eu = Process.GetCurrentProcess();
            foreach (var p in Process.GetProcessesByName(eu.ProcessName)) if (p.Id != eu.Id && p.MainWindowHandle != IntPtr.Zero) { ShowWindow(p.MainWindowHandle, 9); SetForegroundWindow(p.MainWindowHandle); }
            return;
        }
        N.Log("launcher " + VERSAO + " aberto com: " + string.Join(" ", args) + " | em " + Application.ExecutablePath);

        // /reparar: atalhos, ícone e registro de novo (ex.: depois de copiar uma instalação de outro lugar)
        if (args.Contains("/reparar"))
        {
            if (N.Instalado()) { try { N.Reparar(!args.Contains("/sem-iniciar")); } catch (Exception e) { N.Log("ERRO ao reparar: " + e); } }
            else N.Log("reparar: não tem Jarvis instalado em " + N.Raiz);
            return;
        }

        // /silencioso: atualização em segundo plano, sem janela nenhuma (o Jarvis chama sozinho quando sai versão nova, fora de jogo)
        if (args.Contains("/silencioso"))
        {
            if (!N.Instalado()) return;
            try
            {
                var v = N.VersaoMaisNova();
                if (N.AutoAtualizar(v, args, VERSAO)) return;  // o launcher novo continua o trabalho, também sem janela
                if (v != null && N.Compara(v, N.VersaoInstalada()) > 0)
                {
                    bool acordado = N.JarvisRodando();
                    bool reabrir = N.FecharLaunchersAbertos() | args.Contains("/reabrir-ui");  // a janela velha aberta não fica rodando código antigo
                    N.InstalarOuAtualizar(v, m => N.Log("  " + m), p => { });
                    if (acordado) N.AbrirJarvis(null);
                    N.Log("atualizado em segundo plano para " + v);
                    if (reabrir) N.ReabrirLauncher();  // estava aberta: volta já com a interface nova
                }
                else N.Log("silencioso: nada pra atualizar (" + (v ?? "sem internet") + ")");
            }
            catch (Exception e) { N.Log("ERRO na atualização em segundo plano: " + e); }
            return;
        }

        // atalho "Jarvis" (/abrir): com o Jarvis dormindo, só acorda ele (sem janela); com ele já acordado, abre a janela
        // (onde dá pra fazer ele dormir). Também abre a janela se tiver atualização ou faltar instalar.
        if (args.Contains("/abrir") && N.Instalado() && !N.JarvisRodando() && N.Calibrado())
        {
            var v = N.VersaoMaisNova();
            if (N.AutoAtualizar(v, args, VERSAO)) return;
            if (v == null) { N.AbrirJarvis("Sem internet: não deu pra conferir atualização"); return; }
            if (N.Compara(v, N.VersaoInstalada()) <= 0) { N.AbrirJarvis(null); return; }
        }
        Application.Run(new Janela(args));
        GC.KeepAlive(unico);
    }
}
