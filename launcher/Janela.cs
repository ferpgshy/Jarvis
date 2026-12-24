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
    public int Simbolo;  // 1 minimizar, 2 fechar, 3 maximizar, 4 restaurar: desenhados com linhas (texto de fontes diferentes ficava cada um numa altura)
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
        if (Simbolo > 0)
        {
            float cx = r.X + r.Width / 2, cy = r.Y + r.Height / 2, m = Math.Min(r.Width, r.Height) * 0.2f;
            using (var p = new Pen(texto, Math.Max(1.3f, Height / 20f)) { StartCap = LineCap.Round, EndCap = LineCap.Round })
            {
                if (Simbolo == 1) g.DrawLine(p, cx - m, cy, cx + m, cy);
                else if (Simbolo == 3) g.DrawRectangle(p, cx - m, cy - m, 2 * m, 2 * m);
                else if (Simbolo == 4) { g.DrawRectangle(p, cx - m, cy - m * 0.5f, 1.5f * m, 1.5f * m); g.DrawLines(p, new[] { new PointF(cx - m * 0.4f, cy - m), new PointF(cx + m, cy - m), new PointF(cx + m, cy + m * 0.4f) }); }
                else { g.DrawLine(p, cx - m, cy - m, cx + m, cy + m); g.DrawLine(p, cx - m, cy + m, cx + m, cy - m); }
            }
            return;
        }
        TextRenderer.DrawText(g, Text, Font, Rectangle.Round(r), texto, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);
    }
}

/// Item do menu: ícone (Segoe MDL2) com o nome embaixo; selecionado fica com fundo ciano escuro.
class NavItem : Control
{
    public bool Selecionado; public string Icone = ""; bool sobre;
    public NavItem() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); Cursor = Cursors.Hand; }
    protected override void OnMouseEnter(EventArgs e) { sobre = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { sobre = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnEnabledChanged(EventArgs e) { Cursor = Enabled ? Cursors.Hand : Cursors.Default; Invalidate(); base.OnEnabledChanged(e); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); int h = Height;
        if (Selecionado || (sobre && Enabled))
            using (var p = Desenho.Arredondado(new RectangleF(0, 0, Width - 1, h - 1), h / 4.2f)) using (var b = new SolidBrush(Selecionado ? Color.FromArgb(23, 38, 43) : Color.FromArgb(27, 27, 33))) g.FillPath(b, p);
        var cor = !Enabled ? Color.FromArgb(82, 82, 90) : Selecionado || sobre ? Cor.Texto : Cor.Sub;
        const TextFormatFlags MEIO = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding | TextFormatFlags.NoPrefix; int ic = (int)(h * 0.58);
        using (var f = new Font("Segoe MDL2 Assets", 13.5f)) TextRenderer.DrawText(g, Icone, f, new Rectangle(0, (int)(h * 0.06), Width, ic), Selecionado && Enabled ? Cor.Ciano : cor, MEIO);
        float tam = 8.5f; Font t = Desenho.Fonte(tam, false); while (tam > 6.5f && TextRenderer.MeasureText(g, Text, t, new Size(9999, 99), MEIO).Width > Width - 4) { t.Dispose(); t = Desenho.Fonte(tam -= 0.5f, false); }  // "Configurações" cabe inteiro em qualquer escala
        TextRenderer.DrawText(g, Text, t, new Rectangle(0, (int)(h * 0.56), Width, (int)(h * 0.36)), cor, MEIO); t.Dispose();
    }
}

/// Chave liga/desliga (no lugar dos botões "✓ Ligado").
class Chave : Control
{
    bool ligado; public bool Ligado { get { return ligado; } set { ligado = value; AccessibleName = ligado ? "Ligado" : "Desligado"; Invalidate(); } }
    public Chave() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); Cursor = Cursors.Hand; AccessibleRole = AccessibleRole.CheckButton; }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); float h = Height - 1, w = Width - 1;
        using (var p = Desenho.Arredondado(new RectangleF(0, 0, w, h), h / 2)) using (var b = new SolidBrush(ligado ? Cor.Ciano : Color.FromArgb(58, 58, 68))) g.FillPath(b, p);
        float d = h - 6, x = ligado ? w - d - 3 : 3;
        using (var b = new SolidBrush(Color.White)) g.FillEllipse(b, x, 3, d, d);
    }
}

/// Controle deslizante (0 a 100, de 5 em 5): arrasta ou clica; Mudando avisa enquanto arrasta, Soltou quando solta.
class Deslizador : Control
{
    int valor = 50; bool arrastando; public int Min = 5, Max = 100, Passo = 5;
    public event Action<int> Mudando, Soltou;
    public int Valor { get { return valor; } set { valor = Math.Max(Min, Math.Min(Max, value)); AccessibleName = valor + "%"; Invalidate(); } }
    public Deslizador() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw | ControlStyles.Selectable, true); Cursor = Cursors.Hand; AccessibleRole = AccessibleRole.Slider; TabStop = true; }
    float X0 { get { return Height / 2f; } } float Larg { get { return Width - Height; } }
    int DoMouse(int x) { double f = Math.Max(0, Math.Min(1, (x - X0) / Larg)); int v = (int)Math.Round((Min + f * (Max - Min)) / Passo) * Passo; return Math.Max(Min, Math.Min(Max, v)); }
    void Poe(int v) { if (v == valor) return; Valor = v; if (Mudando != null) Mudando(valor); }
    protected override void OnMouseDown(MouseEventArgs e) { if (e.Button != MouseButtons.Left) return; Focus(); arrastando = true; Capture = true; Poe(DoMouse(e.X)); }
    protected override void OnMouseMove(MouseEventArgs e) { if (arrastando) Poe(DoMouse(e.X)); }
    protected override void OnMouseUp(MouseEventArgs e) { if (!arrastando) return; arrastando = false; Capture = false; if (Soltou != null) Soltou(valor); }
    protected override bool IsInputKey(Keys k) { return k == Keys.Left || k == Keys.Right || base.IsInputKey(k); }
    protected override void OnKeyDown(KeyEventArgs e)
    {
        int d = e.KeyCode == Keys.Left ? -Passo : e.KeyCode == Keys.Right ? Passo : 0; if (d == 0) return;
        Poe(valor + d); if (Soltou != null) Soltou(valor); e.Handled = true;
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor);
        float cy = Height / 2f, f = (valor - Min) / (float)(Max - Min), xb = X0 + f * Larg, alt = Math.Max(4, Height / 6f);
        using (var p = Desenho.Arredondado(new RectangleF(X0, cy - alt / 2, Larg, alt), alt / 2)) using (var b = new SolidBrush(Color.FromArgb(58, 58, 68))) g.FillPath(b, p);
        using (var p = Desenho.Arredondado(new RectangleF(X0, cy - alt / 2, Math.Max(alt, xb - X0), alt), alt / 2)) using (var b = new SolidBrush(Cor.Ciano)) g.FillPath(b, p);
        float r = Height * 0.32f; using (var b = new SolidBrush(Color.White)) g.FillEllipse(b, xb - r, cy - r, 2 * r, 2 * r);
        if (Focused) using (var c = new Pen(Color.FromArgb(120, Cor.Ciano), 2)) g.DrawEllipse(c, xb - r - 2, cy - r - 2, 2 * r + 4, 2 * r + 4);
    }
    protected override void OnGotFocus(EventArgs e) { Invalidate(); base.OnGotFocus(e); }
    protected override void OnLostFocus(EventArgs e) { Invalidate(); base.OnLostFocus(e); }
}

/// Menu suspenso escuro (caixa de seleção do microfone), no estilo do launcher.
class MenuEscuro : ToolStripProfessionalRenderer
{
    class Cores : ProfessionalColorTable
    {
        public override Color ToolStripDropDownBackground { get { return Color.FromArgb(24, 24, 29); } }
        public override Color ImageMarginGradientBegin { get { return Color.FromArgb(24, 24, 29); } }
        public override Color ImageMarginGradientMiddle { get { return Color.FromArgb(24, 24, 29); } }
        public override Color ImageMarginGradientEnd { get { return Color.FromArgb(24, 24, 29); } }
        public override Color MenuBorder { get { return Color.FromArgb(48, 48, 56); } }
        public override Color MenuItemBorder { get { return Color.FromArgb(40, 70, 80); } }
        public override Color MenuItemSelected { get { return Color.FromArgb(30, 52, 60); } }
        public override Color CheckBackground { get { return Color.FromArgb(24, 24, 29); } }
        public override Color CheckSelectedBackground { get { return Color.FromArgb(30, 52, 60); } }
        public override Color CheckPressedBackground { get { return Color.FromArgb(30, 52, 60); } }
    }
    public MenuEscuro() : base(new Cores()) { RoundedEdges = false; }
    protected override void OnRenderItemText(ToolStripItemTextRenderEventArgs e) { e.TextColor = Cor.Texto; base.OnRenderItemText(e); }
    protected override void OnRenderItemCheck(ToolStripItemImageRenderEventArgs e)
    {
        var r = e.ImageRectangle; e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
        using (var p = new Pen(Cor.Ciano, 2)) e.Graphics.DrawLines(p, new[] { new PointF(r.Left + 3, r.Top + r.Height / 2f), new PointF(r.Left + r.Width * 0.42f, r.Bottom - 4), new PointF(r.Right - 3, r.Top + 4) });
    }
}

/// Cartão arredondado: fundo próprio (os controles de dentro se pintam com ele) e cantos com a cor de fora.
class Cartao : Panel
{
    public Color Borda = Color.FromArgb(34, 34, 42), Fora = Cor.Fundo; public float Raio = 14;
    public Cartao() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); BackColor = Cor.Cartao; }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Fora);
        using (var p = Desenho.Arredondado(new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f), Raio)) using (var b = new SolidBrush(BackColor)) using (var c = new Pen(Borda)) { g.FillPath(b, p); g.DrawPath(c, p); }
    }
}

/// Bolinha de situação: 0 pronto (verde), 1 falta (âmbar), 2 opcional (tracejada).
class Marca : Control
{
    int tipo; public int Tipo { get { return tipo; } set { tipo = value; Invalidate(); } }
    public Marca() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor); float s = Math.Min(Width, Height) - 1;
        if (tipo == 2) { using (var p = new Pen(Color.FromArgb(78, 78, 88), 2) { DashStyle = DashStyle.Dash }) g.DrawEllipse(p, 1, 1, s - 2, s - 2); return; }
        var c = tipo == 0 ? Cor.Verde : Color.FromArgb(255, 181, 71);
        using (var b = new SolidBrush(tipo == 0 ? Color.FromArgb(17, 48, 28) : Color.FromArgb(51, 39, 15))) g.FillEllipse(b, 0, 0, s, s);
        using (var p = new Pen(c, s * 0.09f) { StartCap = LineCap.Round, EndCap = LineCap.Round })
        {
            if (tipo == 0) g.DrawLines(p, new[] { new PointF(s * 0.29f, s * 0.52f), new PointF(s * 0.44f, s * 0.67f), new PointF(s * 0.72f, s * 0.37f) });
            else { g.DrawLine(p, s / 2, s * 0.27f, s / 2, s * 0.56f); using (var b = new SolidBrush(c)) g.FillEllipse(b, s / 2 - s * 0.06f, s * 0.67f, s * 0.12f, s * 0.12f); }
        }
    }
}

/// O núcleo do Jarvis (versão 2) desenhado dentro do launcher: casca 3D de neurônios ligados, núcleo de energia,
/// órbitas com faísca e anel de barras. Lê o estado de verdade do Jarvis (dados/nucleo_estado.txt); só anima enquanto aparece.
class NucleoVivo : Control
{
    readonly System.Windows.Forms.Timer tm = new System.Windows.Forms.Timer { Interval = 33 }; readonly Stopwatch rel = Stopwatch.StartNew();
    readonly float[] px, py, pz, fase, X, Y, Z; readonly int[] la, lb; readonly float[] barras = new float[72];
    readonly List<float[]> raios = new List<float[]>(); readonly List<float> ondas = new List<float>(); readonly Random rnd = new Random(7);
    float ultSilaba, ultT, ang; double lido = -1; public string Estado = "parado"; public bool Dormindo, LerDoJarvis = true;
    public NucleoVivo(int n)
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        px = new float[n]; py = new float[n]; pz = new float[n]; fase = new float[n]; X = new float[n]; Y = new float[n]; Z = new float[n];
        double ouro = Math.PI * (3 - Math.Sqrt(5));
        for (int i = 0; i < n; i++) { double y = 1 - i / (double)(n - 1) * 2, r = Math.Sqrt(1 - y * y), th = i * ouro; px[i] = (float)(Math.Cos(th) * r); py[i] = (float)y; pz[i] = (float)(Math.Sin(th) * r); fase[i] = (float)(rnd.NextDouble() * 6.28); }
        double lim = 0.022 * 640.0 / n; var A = new List<int>(); var B = new List<int>();
        for (int i = 0; i < n; i++)
        {
            var viz = new List<KeyValuePair<double, int>>();
            for (int j = i + 1; j < n; j++) { double d = (px[i] - px[j]) * (px[i] - px[j]) + (py[i] - py[j]) * (py[i] - py[j]) + (pz[i] - pz[j]) * (pz[i] - pz[j]); if (d < lim) viz.Add(new KeyValuePair<double, int>(d, j)); }
            foreach (var v in viz.OrderBy(v => v.Key).Take(3)) { A.Add(i); B.Add(v.Value); }
        }
        la = A.ToArray(); lb = B.ToArray();
        tm.Tick += (s, e) => { if (!Visible || Form.ActiveForm == null) return; if (LerDoJarvis && rel.Elapsed.TotalSeconds - lido > 0.25) { lido = rel.Elapsed.TotalSeconds; LeEstado(); } Invalidate(); };
    }
    protected override void OnVisibleChanged(EventArgs e) { if (Visible) tm.Start(); else tm.Stop(); base.OnVisibleChanged(e); }
    protected override void Dispose(bool d) { if (d) tm.Dispose(); base.Dispose(d); }
    void LeEstado()
    {
        if (!N.Instalado() || !N.JarvisRodando()) { Dormindo = N.Instalado(); Estado = "parado"; return; }
        Dormindo = false;
        try
        {
            var p = File.ReadAllText(Path.Combine(N.Dados, "nucleo_estado.txt")).Trim().Split(' ');
            double ate = double.Parse(p[1], System.Globalization.CultureInfo.InvariantCulture), agora = (DateTime.UtcNow - new DateTime(1970, 1, 1)).TotalSeconds;
            Estado = ate > 0 && agora > ate ? "parado" : p[0];
        }
        catch { Estado = "parado"; }
    }
    static float Voz(float t)  // a voz de verdade fica no Jarvis; aqui, sílabas com pausas no mesmo ritmo
    {
        double s = Math.Max(0, Math.Sin(t * 9.3) * 0.6 + Math.Sin(t * 3.1) * 0.5 + Math.Sin(t * 17) * 0.2);
        return (float)Math.Min(1, s * (0.6 + 0.4 * Math.Pow(Math.Sin(t * 0.7), 2)));
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; g.Clear(Parent.BackColor);
        float t = (float)rel.Elapsed.TotalSeconds, dt = Math.Min(0.1f, t - ultT), q = dt * 60; ultT = t; string est = Estado;
        Color cor = est == "pensando" ? Color.FromArgb(255, 181, 71) : est == "falando" ? Color.FromArgb(165, 243, 252) : est == "erro" ? Color.FromArgb(255, 90, 90) : est == "ouvindo" ? Color.FromArgb(56, 232, 255) : Color.FromArgb(34, 211, 238);
        float dim = Dormindo ? 0.45f : 1f;
        float nivel = est == "ouvindo" || est == "falando" ? Voz(t) : est == "pensando" ? 0.35f : 0.08f + 0.06f * (float)Math.Sin(t * 1.3);
        float giro = est == "pensando" ? 0.9f : est == "ouvindo" ? 0.22f : est == "falando" ? 0.3f : est == "erro" ? 0.05f : 0.12f; ang += giro * dt * (Dormindo ? 0.4f : 1f);
        float Wd = Math.Min(Width, Height), sc = Wd / 600f, R = 170 * sc * (1 + (est == "parado" ? 0.025f * (float)Math.Sin(t * 1.4) : 0.05f * nivel));
        float jit = est == "erro" && Math.Sin(t * 23) > 0.6 ? (float)(rnd.NextDouble() - 0.5) * 14 * sc : 0, Cx = Width / 2f + jit, Cy = Height / 2f;
        Func<float, int> A = a => Math.Max(0, Math.Min(255, (int)(a * 255 * dim)));
        Func<float, Color> tom = a => Color.FromArgb(A(a), cor);
        using (var gp = new GraphicsPath())  // halo
        {
            float hr = 290 * sc; gp.AddEllipse(Cx - hr, Cy - hr, 2 * hr, 2 * hr);
            using (var pb = new PathGradientBrush(gp) { CenterColor = tom(0.16f + 0.22f * nivel), SurroundColors = new[] { Color.FromArgb(0, cor) } }) g.FillPath(pb, gp);
        }
        using (var pen = new Pen(cor, Math.Max(1.2f, 3 * sc)) { StartCap = LineCap.Round, EndCap = LineCap.Round })  // anel de barras
            for (int i = 0; i < 72; i++)
            {
                float alvo = nivel * (0.35f + 0.65f * (float)Math.Abs(Math.Sin(i * 0.7 + t * 4 + Math.Sin(i) * 3)));
                barras[i] += (alvo - barras[i]) * Math.Min(1, 0.25f * q);
                double a = i / 72.0 * Math.PI * 2 + t * 0.15; float r0 = R + 46 * sc, r1 = r0 + (6 + barras[i] * 46) * sc;
                pen.Color = tom(0.16f + barras[i] * 0.7f);
                g.DrawLine(pen, Cx + (float)Math.Cos(a) * r0, Cy + (float)Math.Sin(a) * r0, Cx + (float)Math.Cos(a) * r1, Cy + (float)Math.Sin(a) * r1);
            }
        // casca 3D
        double ax = 0.42 + Math.Sin(t * 0.3) * 0.12; float cy_ = (float)Math.Cos(ang), sy_ = (float)Math.Sin(ang), cx_ = (float)Math.Cos(ax), sx_ = (float)Math.Sin(ax);
        bool onda = est == "ouvindo" || est == "falando";
        for (int i = 0; i < px.Length; i++)
        {
            float o = 1 + (onda ? 0.09f * nivel * (float)Math.Sin(py[i] * 9 + t * 7 + fase[i]) : 0) + (est == "pensando" ? 0.03f * (float)Math.Sin(fase[i] + t * 5) : 0);
            float x = px[i] * o, y = py[i] * o, z = pz[i] * o, x1 = x * cy_ + z * sy_, z1 = -x * sy_ + z * cy_, y1 = y * cx_ - z1 * sx_, z2 = y * sx_ + z1 * cx_, f = 1 / (1.9f - z2 * 0.55f);
            X[i] = Cx + x1 * R * f * 1.25f; Y[i] = Cy + y1 * R * f * 1.25f; Z[i] = Math.Max(0, Math.Min(1, (z2 + 1) / 2));
        }
        var canetas = new Pen[6]; for (int k = 0; k < 6; k++) canetas[k] = new Pen(tom(0.08f + 0.42f * k / 5f), Math.Max(0.6f, sc * 1.3f));
        for (int i = 0; i < la.Length; i++) { int a = la[i], b = lb[i]; g.DrawLine(canetas[(int)((Z[a] + Z[b]) / 2 * 5.99f)], X[a], Y[a], X[b], Y[b]); }
        foreach (var c in canetas) c.Dispose();
        var pinceis = new SolidBrush[6]; for (int k = 0; k < 6; k++) { float p = k / 5f; pinceis[k] = new SolidBrush(Color.FromArgb(A(0.25f + 0.75f * p), Math.Min(255, cor.R + (int)(70 * p)), Math.Min(255, cor.G + (int)(40 * p)), Math.Min(255, cor.B + (int)(40 * p)))); }
        for (int i = 0; i < px.Length; i++) { float r = Math.Max(0.5f, (0.35f + Z[i] * 1.15f) * sc * 1.5f); g.FillEllipse(pinceis[(int)(Z[i] * 5.99f)], X[i] - r, Y[i] - r, 2 * r, 2 * r); }
        foreach (var b in pinceis) b.Dispose();
        for (int k = 0; k < 2; k++)  // órbitas com faísca
        {
            double inc = k == 1 ? 1.1 : -0.55, rot = inc + t * 0.05; float rr = R * (k == 1 ? 0.92f : 1.12f), vel = (k == 1 ? 1.4f : -0.9f) * (1 + giro);
            var st = g.Save(); g.TranslateTransform(Cx, Cy); g.RotateTransform((float)(rot * 180 / Math.PI)); g.ScaleTransform(1, 0.32f);
            using (var pen = new Pen(tom(0.22f), Math.Max(0.8f, 1.4f * sc))) g.DrawEllipse(pen, -rr, -rr, 2 * rr, 2 * rr);
            g.Restore(st);
            double fa = t * vel; float fx = rr * (float)Math.Cos(fa), fy = rr * 0.32f * (float)Math.Sin(fa), sx = Cx + fx * (float)Math.Cos(rot) - fy * (float)Math.Sin(rot), sy = Cy + fx * (float)Math.Sin(rot) + fy * (float)Math.Cos(rot), fr = 16 * sc;
            using (var gp = new GraphicsPath()) { gp.AddEllipse(sx - fr, sy - fr, 2 * fr, 2 * fr); using (var pb = new PathGradientBrush(gp) { CenterColor = Color.FromArgb(A(1), Color.White), SurroundColors = new[] { Color.FromArgb(0, cor) } }) g.FillPath(pb, gp); }
        }
        if (est == "pensando" && rnd.NextDouble() < 0.18 * q) raios.Add(new float[] { rnd.Next(px.Length), 1 });  // raios do centro até a casca
        raios.RemoveAll(r => (r[1] -= 0.06f * q) <= 0);
        foreach (var r in raios)
        {
            int alvo = (int)r[0]; var pts = new PointF[7]; pts[0] = new PointF(Cx, Cy);
            for (int s2 = 1; s2 <= 6; s2++) { float u = s2 / 6f; pts[s2] = new PointF(Cx + (X[alvo] - Cx) * u + (float)(rnd.NextDouble() - 0.5) * 14 * sc * (1 - u), Cy + (Y[alvo] - Cy) * u + (float)(rnd.NextDouble() - 0.5) * 14 * sc * (1 - u)); }
            using (var pen = new Pen(Color.FromArgb(A(r[1]), Math.Min(255, cor.R + 60), Math.Min(255, cor.G + 50), Math.Min(255, cor.B + 50)), Math.Max(1, 1.6f * sc))) g.DrawLines(pen, pts);
        }
        if (est == "falando" && nivel > 0.55f && t - ultSilaba > 0.22f) { ondas.Add(0); ultSilaba = t; }  // ondas de choque a cada sílaba
        for (int i = ondas.Count - 1; i >= 0; i--) { ondas[i] += 0.018f * q; if (ondas[i] >= 1) ondas.RemoveAt(i); }
        foreach (var o in ondas) { float ro = R * (0.4f + o * 1.3f); using (var pen = new Pen(tom((1 - o) * 0.7f), Math.Max(0.6f, (2.5f * (1 - o) + 0.5f) * sc * 1.4f))) g.DrawEllipse(pen, Cx - ro, Cy - ro, 2 * ro, 2 * ro); }
        float rn = (34 + nivel * 26 + (est == "parado" ? 4 * (float)Math.Sin(t * 1.4) : 0)) * sc * 2.6f;  // núcleo de energia
        using (var gp = new GraphicsPath())
        {
            gp.AddEllipse(Cx - rn, Cy - rn, 2 * rn, 2 * rn);
            using (var pb = new PathGradientBrush(gp))
            {
                pb.InterpolationColors = new ColorBlend { Colors = new[] { Color.FromArgb(0, cor), tom(0.28f), Color.FromArgb(A(0.9f), Math.Min(255, cor.R + 90), Math.Min(255, cor.G + 60), Math.Min(255, cor.B + 40)), Color.FromArgb(A(0.97f), Color.White) }, Positions = new[] { 0f, 0.5f, 0.82f, 1f } };
                g.FillPath(pb, gp);
            }
        }
        if (jit != 0) using (var b = new SolidBrush(Color.FromArgb(30, 255, 90, 90))) g.FillRectangle(b, 0, (float)rnd.NextDouble() * Height, Width, 6 + (float)rnd.NextDouble() * 18);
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
    [DllImport("user32")] static extern short GetKeyState(int vk);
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
        if (GetKeyState(0x5B) < 0 || GetKeyState(0x5C) < 0) partes.Add("win"); if ((dados & Keys.Control) != 0) partes.Add("ctrl"); if ((dados & Keys.Alt) != 0) partes.Add("alt"); if ((dados & Keys.Shift) != 0) partes.Add("shift");
        partes.Add(n); Combo = string.Join("+", partes); if (Mudou != null) Mudou(); return true;
    }
}

/// Orbe animado do Jarvis (só anima com a janela aberta).
class Orbe : Control
{
    readonly System.Windows.Forms.Timer t = new System.Windows.Forms.Timer { Interval = 33 }; readonly Stopwatch rel = Stopwatch.StartNew();
    public bool Ativo = true;
    public Orbe() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); t.Tick += (s, e) => { if (Visible && Form.ActiveForm != null) Invalidate(); }; t.Start(); }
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

partial class Janela : Form
{
    [DllImport("dwmapi")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);
    [DllImport("user32")] static extern bool ReleaseCapture();
    [DllImport("user32")] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, IntPtr l);

    readonly string[] args; readonly bool modoAtualizar, modoInstalar, modoDesinstalar, fecharAoTerminar;
    readonly float k; string maisNova; bool ocupado;
    Botao bProcurar; Label lVerDica; readonly System.Windows.Forms.Timer confere = new System.Windows.Forms.Timer { Interval = 10 * 60 * 1000 };
    Orbe orbe; NucleoVivo nucleoHero, nucleoGrande; Label lTitulo, lSub, lVersoes, lVerSide, lStatus, lNovTitulo, lNovidades, lChecTitulo, lConta; Panel novidades; Barra barra; Botao principal, bDormir, bNucleo; Label lFale, lFaleSub; bool? acordado; bool dormindo;
    NavItem navInicio, navIA, navCon, navJogos, navDes, navCfg, navChat; readonly List<ItemChk> itens = new List<ItemChk>();
    class ItemChk { public Cartao C; public Marca M; public Label T, D; public Botao B; }
    Cartao cNome; TextBox tNome; Label lNomeDica;
    void MostraNome()
    {
        var n = Convert.ToString(N.ConfigEfetiva("nome_usuario") ?? "");
        if (!tNome.Focused) tNome.Text = n;
        lNomeDica.Text = n.Length == 0 ? "Como ele te chama?" : "Ele usa às vezes";
        cNome.Borda = n.Length == 0 ? Cor.Ciano : Color.FromArgb(34, 34, 42); cNome.Invalidate();
    }
    readonly System.Windows.Forms.Timer vigia = new System.Windows.Forms.Timer { Interval = 1500 };
    Panel pPrincipal, pCalibrar, pSpotify, pIA, pDesinstalar;

    int S(float v) { return (int)Math.Round(v * k); }

    readonly string chatInicial;
    public Janela(string[] a, string chat = null)
    {
        args = a; chatInicial = chat; junto = a.Contains("/abrir"); modoAtualizar = a.Contains("/atualizar"); modoInstalar = a.Contains("/instalar"); modoDesinstalar = a.Contains("/desinstalar"); fecharAoTerminar = a.Contains("/fechar-ao-terminar");
        // 15% mais espaço que antes (botões, margens, janela); o texto continua do mesmo tamanho, então nada fica espremido.
        // Nunca maior que 88% da altura da tela (notebook com escala alta).
        using (var g = CreateGraphics()) k = Math.Min(g.DpiX / 96f, Screen.PrimaryScreen.WorkingArea.Height * 0.9f / 800f);
        Text = "Jarvis"; AutoScaleMode = AutoScaleMode.None; FormBorderStyle = FormBorderStyle.Sizable; StartPosition = FormStartPosition.Manual; BackColor = Cor.Fundo; ForeColor = Cor.Texto;
        DoubleBuffered = true; Font = Desenho.Fonte(10, false);
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        MontaTitulo(); MontaPrincipal(); MontaCalibrar(); MontaSpotify(); MontaDiscord(); MontaIA(); MontaConexoes(); MontaNucleo(); MontaConfig(); MontaAr(); MontaAtalhos(); MontaMudo(); MontaRelato(); MontaClipes(); MontaJogos(); MontaDesempenho(); MontaConta(); MontaDesinstalar();
        AchaLugar(); Mostra(pPrincipal); Arruma();
        Shown += (s, e) => { Arruma(); ComecaNoChat(); Inicia(); EscutaFechar(); };
    }

    /// Quebra o texto só entre palavras (o Windows cortava "botã|o" no acento com esta fonte).
    static string Quebra(string t, Font f, int largura)
    {
        var r = new List<string>(); Func<string, int> mede = x => TextRenderer.MeasureText(x, f, new Size(int.MaxValue, 100), TextFormatFlags.NoPrefix | TextFormatFlags.SingleLine).Width;
        foreach (var p in (t ?? "").Replace("\r", "").Split('\n'))
        {
            var linha = "";
            foreach (var w in p.Split(' ')) { var j = linha.Length == 0 ? w : linha + " " + w; if (linha.Length > 0 && mede(j) > largura - 4) { r.Add(linha); linha = w; } else linha = j; }
            r.Add(linha);
        }
        return string.Join("\n", r);
    }
    /// Quantas linhas cabem na altura do rótulo; o que passar sai, com "…".
    static string Encaixa(string t, Label l)
    {
        var ls = Quebra(t, l.Font, l.Width).Split('\n').ToList(); int h = TextRenderer.MeasureText("Ág", l.Font).Height, cabe = Math.Max(1, l.Height / h); if (ls.Count <= cabe) return string.Join("\n", ls);
        ls = ls.Take(cabe).ToList(); ls[cabe - 1] = ls[cabe - 1].TrimEnd(' ', ',', ';', '.', ':') + "…"; return string.Join("\n", ls);
    }

    Label Rotulo(Control pai, string t, float tam, bool neg, Color c, int x, int y, int w, int h)
    {
        var l = new Label { Text = t, Font = Desenho.Fonte(tam, neg), ForeColor = c, BackColor = Color.Transparent, Location = new Point(x, y), Size = new Size(w, h), AutoEllipsis = true };
        pai.Controls.Add(l); return l;
    }

    /// Toda escolha do launcher diz o que a pessoa ganha e o que perde com ela ligada. Devolve os dois textos, pra trocar quando a escolha muda.
    Label[] GanhaPerde(Control pai, string ganha, string perde, int x, int y, int w)
    {
        int lb = S(44); Rotulo(pai, "Ganha", 8.5f, true, Cor.Verde, x, y, lb, S(17)); Rotulo(pai, "Perde", 8.5f, true, Cor.Amarelo, x, y + S(17), lb, S(17));
        return new[] { Rotulo(pai, ganha, 8.5f, false, Cor.Sub, x + lb, y, w - lb, S(17)), Rotulo(pai, perde, 8.5f, false, Cor.Sub, x + lb, y + S(17), w - lb, S(17)) };
    }

    Botao NovoBotao(Control pai, string t, Botao.Estilo e, int x, int y, int w, int h, float tam)
    {
        var b = new Botao { Text = t, Tipo = e, Location = new Point(x, y), Size = new Size(w, h), Font = Desenho.Fonte(tam, e == Botao.Estilo.Principal) };
        pai.Controls.Add(b); return b;
    }

    void Mostra(Panel p)
    {
        if (pPrincipal != null && pPrincipal.Name.Length == 0) foreach (var par in new Dictionary<string, Panel> { { "Início", pPrincipal }, { "Calibrar", pCalibrar }, { "Spotify", pSpotify }, { "Discord", pDiscord }, { "IA local", pIA }, { "Configurações", pConfig }, { "Ar", pAr }, { "Atalhos", pAtalhos }, { "Mutar a call", pMudo }, { "Contar um problema", pRelato }, { "Conexões", pConexoes }, { "Núcleo", pNucleo }, { "Clipes", pClipes }, { "Jogos", pJogos }, { "Desempenho", pDes }, { "Conta", pConta } }) if (par.Value != null) par.Value.Name = par.Key;
        foreach (var x in new[] { pPrincipal, pCalibrar, pSpotify, pDiscord, pIA, pConfig, pAr, pAtalhos, pMudo, pRelato, pDesinstalar, pConexoes, pNucleo, pClipes, pJogos, pDes, pConta }) if (x != null) x.Visible = x == p;
        area.Visible = p != pChat; pChat.Visible = p == pChat; if (p != pChat) { area.AutoScrollPosition = Point.Empty; ArrumaPagina(); } if (navInicio == null) return;
        navChat.Selecionado = p == pChat;
        navInicio.Selecionado = p == pPrincipal || p == pCalibrar || p == pNucleo || p == pRelato; navIA.Selecionado = p == pIA; navCon.Selecionado = p == pConexoes || p == pDiscord || p == pSpotify || p == pAr;
        navCfg.Selecionado = p == pConfig || p == pAtalhos || p == pMudo || p == pDesinstalar; navClipes.Selecionado = p == pClipes; navJogos.Selecionado = p == pJogos; navDes.Selecionado = p == pDes; navConta.Selecionado = p == pConta;
        foreach (var n in menu) n.Invalidate();
        if (p == pPrincipal && !ocupado && N.Instalado()) { AtualizaChecklist(); AtualizaHero(); }  // voltou pro Início: a lista mostra o que acabou de ser feito (antes só reabrindo o launcher)
    }

    string telaAgora = "?";
    void MontaPrincipal()
    {
        // o menu fininho da esquerda
        Func<string, string, Action, NavItem> nav = (texto, icone, abre) =>
        {
            var n = new NavItem { Text = texto, Icone = icone, AccessibleName = texto, AccessibleRole = AccessibleRole.MenuItem }; menu.Add(n);
            n.Click += (s, e) => { if (!ocupado && !calObrigatoria) abre(); }; Controls.Add(n); return n;
        };
        navInicio = nav("Início", "", () => Mostra(pPrincipal));
        navChat = nav("Chat", "\uE8F2", () => AbreChat());
        navCon = nav("Conexões", "", () => AbreConexoes());
        navClipes = nav("Clipes", "\uE714", () => AbreClipes());
        navJogos = nav("Jogos", "\uE7FC", () => AbreJogos());
        navIA = nav("IA local", "", () => AbreIA());
        navDes = nav("Desempenho", "\uE9D9", () => AbreDesempenho());
        navConta = nav("Conta", "\uE77B", () => AbreConta());
        navCfg = nav("Configurações", "", () => AbreConfig());
        vigia.Tick += (s, e) => VeSeAcordado(); vigia.Start(); confere.Tick += (s, e) => ConfereSozinho(); confere.Start();
        // se a janela parar de responder por 6 s, o launcher avisa (de quem autorizou) em que tela foi
        new Thread(() =>
        {
            Thread.Sleep(1200);
            while (!IsDisposed)
            {
                var ok = new ManualResetEvent(false); var cro = Stopwatch.StartNew();
                try { BeginInvoke((Action)(() => { try { telaAgora = new[] { pPrincipal, pCalibrar, pSpotify, pDiscord, pIA, pConfig, pAr, pAtalhos, pMudo, pRelato, pConexoes, pNucleo, pClipes, pJogos, pDes, pConta, pChat }.Where(x => x != null && x.Visible).Select(x => x.Name).FirstOrDefault() ?? "?"; ok.Set(); } catch { } })); } catch { return; }
                if (!ok.WaitOne(6000)) { N.Log("a janela parou de responder em: " + telaAgora); N.Sinal("Launcher travou", telaAgora, "travou", "a janela ficou sem responder", new Dictionary<string, object> { { "Parado há mais de", "6 s" }, { "Fazendo", ocupado ? "instalando ou atualizando" : "parado" } }); ok.WaitOne(120000); }
                Thread.Sleep(3000);
            }
        }) { IsBackground = true, Name = "vigia-janela" }.Start();
        System.Threading.Tasks.Task.Factory.StartNew(() => { try { N.LimparSobras(); } catch (Exception ex) { N.Log("limpar: " + ex.Message); } });  // sobras de quando usava a placa de vídeo

        pPrincipal = Pagina(); var W = pPrincipal.Width;
        // cartão do topo: o estado do Jarvis e o que fazer
        var hero = new Cartao { Location = new Point(0, 0), Size = new Size(W, S(148)), BackColor = Color.FromArgb(16, 30, 36), Borda = Color.FromArgb(31, 58, 66), Raio = S(18) }; pPrincipal.Controls.Add(hero);
        nucleoHero = new NucleoVivo(220) { Location = new Point(S(14), S(18)), Size = new Size(S(112), S(112)) }; hero.Controls.Add(nucleoHero);  // o núcleo de verdade, pequeno
        lTitulo = Rotulo(hero, "Jarvis", 16, true, Cor.Texto, S(140), S(28), W - S(140) - S(236), S(54));
        lSub = Rotulo(hero, "", 9.5f, false, Color.FromArgb(180, 180, 188), S(140), S(84), W - S(140) - S(236), S(42));
        principal = NovoBotao(hero, "…", Botao.Estilo.Principal, W - S(222), S(24), S(202), S(46), 11); principal.Enabled = false;
        principal.Click += (s, e) => AcaoPrincipal();
        bNucleo = NovoBotao(hero, "Ver o núcleo", Botao.Estilo.Normal, W - S(222), S(80), S(98), S(38), 9); bNucleo.Visible = false;
        bNucleo.Click += (s, e) => { if (!ocupado) Mostra(pNucleo); };
        bDormir = NovoBotao(hero, "Dormir", Botao.Estilo.Normal, W - S(118), S(80), S(98), S(38), 9); bDormir.Visible = false;
        bDormir.Click += (s, e) => Dormir();
        lStatus = Rotulo(pPrincipal, "", 9.5f, false, Cor.Sub, S(2), S(156), W, S(22));
        barra = new Barra { Location = new Point(0, S(182)), Size = new Size(W, S(6)), Visible = false }; pPrincipal.Controls.Add(barra);
        // o que está configurado: cada item com a sua situação e um botão
        lChecTitulo = Rotulo(pPrincipal, "O que está configurado", 11, true, Cor.Texto, 0, S(196), W - S(160), S(26));
        lConta = Rotulo(pPrincipal, "", 9, false, Cor.Sub, W - S(160), S(200), S(160), S(20)); lConta.TextAlign = ContentAlignment.MiddleRight;
        int cw = (W - S(12)) / 2;
        Action<string, Action> item = (titulo, clique) =>
        {
            int i = itens.Count; var c = new Cartao { Location = new Point((i % 2) * (cw + S(12)), S(228) + (i / 2) * S(72)), Size = new Size(cw, S(62)) }; pPrincipal.Controls.Add(c);
            var it = new ItemChk { C = c };
            it.M = new Marca { Location = new Point(S(16), S(16)), Size = new Size(S(30), S(30)) }; c.Controls.Add(it.M);
            it.T = Rotulo(c, titulo, 10, true, Cor.Texto, S(58), S(11), cw - S(58) - S(110), S(21));
            it.D = Rotulo(c, "", 8.5f, false, Cor.Sub, S(58), S(32), cw - S(58) - S(110), S(19));
            it.B = NovoBotao(c, "", Botao.Estilo.Normal, cw - S(100), S(14), S(86), S(34), 9); it.B.Click += (s, e) => { if (!ocupado) clique(); };
            itens.Add(it);
        };
        item("Voz calibrada", () => AbreCalibrar());
        item("Microfone", () => AbreConfig());
        item("Spotify", () => AbreSpotify());
        item("IA local", () => AbreIA());
        item("Ar-condicionado LG", () => AbreAr());
        {   // seu nome: o Jarvis chama você por ele de vez em quando. Fica no lugar livre da lista, com borda ciano pra chamar atenção.
            cNome = new Cartao { Location = new Point(cw + S(12), S(228) + 2 * S(72)), Size = new Size(cw, S(62)), Borda = Cor.Ciano, BackColor = Color.FromArgb(16, 30, 36) }; pPrincipal.Controls.Add(cNome);
            Rotulo(cNome, "Seu nome", 10, true, Cor.Texto, S(16), S(11), S(150), S(21));
            lNomeDica = Rotulo(cNome, "", 8.5f, false, Cor.Sub, S(16), S(32), S(160), S(19));
            tNome = new TextBox { Location = new Point(S(184), S(17)), Size = new Size(cw - S(184) - S(100), S(28)), Font = Desenho.Fonte(10.5f, false), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, MaxLength = 30, AccessibleName = "Seu nome" };
            cNome.Controls.Add(tNome);
            var bNome = NovoBotao(cNome, "Salvar", Botao.Estilo.Principal, cw - S(90), S(14), S(76), S(34), 9);
            Action salva = () =>
            {
                var v = string.Join(" ", tNome.Text.Trim().Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
                if (v != Convert.ToString(N.ConfigEfetiva("nome_usuario") ?? "")) N.SalvarConfig("nome_usuario", v);
                tNome.Text = v; MostraNome(); pPrincipal.Focus();
            };
            bNome.Click += (s2, e2) => salva();
            tNome.KeyDown += (s2, e2) => { if (e2.KeyCode == Keys.Enter) { e2.SuppressKeyPress = true; salva(); } };
            tNome.TextChanged += (s2, e2) => lNomeDica.Text = tNome.Text.Trim() != Convert.ToString(N.ConfigEfetiva("nome_usuario") ?? "") ? "Enter ou Salvar" : lNomeDica.Text;
        }
        // novidades da versão
        novidades = new Cartao { Location = new Point(0, S(452)), Size = new Size(cw, pPrincipal.Height - S(452)) }; pPrincipal.Controls.Add(novidades);
        lNovTitulo = Rotulo(novidades, "Novidades", 10, true, Cor.Texto, S(18), S(12), cw - S(36), S(22));
        lNovidades = Rotulo(novidades, "", 9.5f, false, Cor.Sub, S(18), S(38), cw - S(36), novidades.Height - S(48)); lNovidades.AutoEllipsis = false;  // sem a dica automática do Windows (mostrava tudo numa linha gigante)
        // você fala, a gente conserta: o que já foi resolvido com a ajuda de quem usa, e onde contar o próximo
        cFala = new Cartao { Location = new Point(cw + S(12), S(452)), Size = new Size(cw, pPrincipal.Height - S(452)) }; pPrincipal.Controls.Add(cFala);
        Rotulo(cFala, "Você fala, a gente conserta", 10, true, Cor.Texto, S(18), S(12), cw - S(36), S(22));
        lFala = Rotulo(cFala, "", 9.5f, false, Cor.Sub, S(18), S(36), cw - S(36), cFala.Height - S(92)); lFala.AutoEllipsis = false;
        var bContar = NovoBotao(cFala, "Contar um problema", Botao.Estilo.Normal, S(18), cFala.Height - S(46), S(170), S(32), 9); bContar.Click += (s, e) => { if (!ocupado) AbreRelato(); };
        foreach (var c in new Control[] { novidades, lNovidades, lNovTitulo }) { c.Cursor = Cursors.Hand; c.Click += (s, e) => { try { Process.Start(N.Base + "/releases/latest"); } catch { } }; }  // clique: notas completas
    }

    Cartao cFala; Label lFala;
    void MostraFala()
    {
        var aqui = N.ResolvidosAqui(); var todos = N.Resolvidos(); var l = new List<string>();
        foreach (var f in aqui.Take(2)) l.Add("✓  Você pediu \"" + f + "\" e ele não entendeu. Agora entende.");
        foreach (var r in todos.Take(Math.Max(2, 14 - l.Count))) l.Add("✓  " + r[1] + ". Resolvido na " + r[0] + ".");
        if (l.Count == 0) l.Add("Deu algum problema? Conta aqui: chega direto pra quem faz o Jarvis.");
        while (l.Count > 1 && Encaixa(string.Join("\n", l), lFala) != Quebra(string.Join("\n", l), lFala.Font, lFala.Width)) l.RemoveAt(l.Count - 1);
        lFala.Text = Encaixa(string.Join("\n", l), lFala);
    }

    // ---------- contar um problema: vira um relato pra quem faz o Jarvis, sem precisar de conta em lugar nenhum ----------
    Panel pRelato; TextBox tRelato; Label lRelato, lResolvidos; Botao bMandar; bool ideia;
    void MontaRelato()
    {
        pRelato = Pagina(); var W = pRelato.Width;
        Rotulo(pRelato, "Você fala, a gente conserta", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pRelato, "Conta do seu jeito, como se fosse pra um amigo. Chega direto pra quem faz o Jarvis, e a correção volta numa atualização.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        var c = new Cartao { Location = new Point(0, S(80)), Size = new Size(W, S(262)) }; pRelato.Controls.Add(c);
        var bProb = NovoBotao(c, "", Botao.Estilo.Normal, S(18), S(16), S(130), S(32), 9); var bIdeia = NovoBotao(c, "", Botao.Estilo.Normal, S(156), S(16), S(130), S(32), 9);
        Action tipo = () => { bProb.Text = (ideia ? "" : "✓ ") + "Problema"; bIdeia.Text = (ideia ? "✓ " : "") + "Ideia"; bProb.Invalidate(); bIdeia.Invalidate(); };
        bProb.Click += (s, e) => { ideia = false; tipo(); }; bIdeia.Click += (s, e) => { ideia = true; tipo(); }; tipo();
        tRelato = new TextBox { Location = new Point(S(18), S(60)), Size = new Size(W - S(36), S(110)), Multiline = true, AcceptsReturn = true, MaxLength = 1500, Font = Desenho.Fonte(10.5f, false), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, AccessibleName = "O que aconteceu" }; c.Controls.Add(tRelato);
        bMandar = NovoBotao(c, "Mandar", Botao.Estilo.Principal, S(18), S(184), S(150), S(38), 10); bMandar.Click += (s, e) => MandaRelato();
        lRelato = Rotulo(c, "", 10, false, Cor.Sub, S(184), S(193), W - S(204), S(24));
        Rotulo(c, "Vai só o que você escrever, a versão do Jarvis e a do Windows. Não coloque senha nem dado pessoal.", 8.5f, false, Cor.Sub, S(18), S(232), W - S(36), S(18));
        var r = new Cartao { Location = new Point(0, S(358)), Size = new Size(W, S(272)) }; pRelato.Controls.Add(r);
        Rotulo(r, "Já resolvidos com a ajuda de quem usa", 10.5f, true, Cor.Texto, S(18), S(14), W - S(36), S(22));
        lResolvidos = Rotulo(r, "", 9.5f, false, Cor.Sub, S(18), S(42), W - S(36), S(220)); lResolvidos.AutoEllipsis = false;
        var voltar = NovoBotao(pRelato, "Voltar", Botao.Estilo.Normal, 0, S(646), S(150), S(34), 9.5f); voltar.Click += (s, e) => { pRelato.Focus(); Mostra(pPrincipal); };
    }

    void AbreRelato()
    {
        lRelato.Text = ""; lRelato.ForeColor = Cor.Sub; Mostra(pRelato); MostraResolvidos(); tRelato.Focus();
    }
    void MostraResolvidos()
    {
        var l = N.ResolvidosAqui().Take(2).Select(f => "✓  No seu PC: \"" + f + "\" agora funciona.").Concat(N.Resolvidos().Select(r => "✓  " + r[1] + ". " + r[2] + "  (" + r[0] + ")")).ToList();
        while (l.Count > 1 && Encaixa(string.Join("\n", l), lResolvidos) != Quebra(string.Join("\n", l), lResolvidos.Font, lResolvidos.Width)) l.RemoveAt(l.Count - 1);
        lResolvidos.Text = Encaixa(string.Join("\n", l), lResolvidos);
    }

    void MandaRelato()
    {
        var t = tRelato.Text.Trim(); lRelato.ForeColor = Cor.Sub;
        if (t.Length < 8) { lRelato.Text = "Conta um pouquinho mais, pra dar pra entender."; tRelato.Focus(); return; }
        bMandar.Enabled = false; lRelato.Text = "Mandando…"; bool id = ideia;
        Task.Factory.StartNew(() =>
        {
            bool ok = N.Relato(t, id);
            BeginInvoke((Action)(() =>
            {
                bMandar.Enabled = true; lRelato.ForeColor = ok ? Cor.Verde : Cor.Vermelho;
                lRelato.Text = ok ? "Chegou. Obrigado por contar, isso melhora o Jarvis pra todo mundo." : "Não deu pra mandar agora. O texto continua aí: tenta de novo daqui a pouco.";
                if (ok) tRelato.Text = "";
            }));
        });
    }

    bool SoMinhaVoz() { var v = N.ConfigEfetiva("so_minha_voz"); return v == null || Convert.ToString(v).ToLower() == "true"; }

    /// O cartão do topo diz em uma frase como o Jarvis está e o que falta.
    void AtualizaHero()
    {
        if (lTitulo == null) return;
        bool inst = N.Instalado(); int v = inst ? Vivo() : 0; bool rodando = v == 2; var est = Estado();
        if (!inst) { lTitulo.Text = "Vamos instalar o Jarvis"; lSub.Text = "Tudo que ele precisa, inclusive a IA (uns 4 GB), é baixado e configurado sozinho, sem administrador."; }
        else if (est == "Instalar a IA") { lTitulo.Text = "Falta a IA do Jarvis"; lSub.Text = "Ela é parte dele: responde perguntas e pedidos livres, no seu PC. Uns 4 GB, uma vez só."; }
        else if (est == "Atualizar e abrir") { lTitulo.Text = "Versão nova: " + maisNova; lSub.Text = "Atualizar leva menos de um minuto, e o launcher já volta com as novidades."; }
        else if (!N.Calibrado()) { lTitulo.Text = "Falta calibrar a sua voz"; lSub.Text = "Um minuto, uma vez só: você fala \"Ei Jarvis\" algumas vezes."; }
        else if (rodando)
        {
            var m = Convert.ToString(N.ConfigEfetiva("microfone") ?? "");
            lTitulo.Text = "Tudo pronto. Fale \"Ei Jarvis\".";
            lSub.Text = "Ouvindo pelo " + (m.Length == 0 ? "microfone padrão" : m) + (SoMinhaVoz() ? " · só a sua voz" : "") + (N.AbreComWindows() ? " · abre com o Windows" : "");
        }
        else if (v == 1) { lTitulo.Text = "O Jarvis está acordando…"; lSub.Text = "Carregando o ouvido e a voz. Leva uns segundos."; }
        else { lTitulo.Text = "O Jarvis está dormindo"; lSub.Text = "Clique em \"Acordar o Jarvis\" pra ele voltar a ouvir."; }
    }

    void AtualizaChecklist()
    {
        if (itens.Count < 5) return;
        Action<ItemChk, int, string, string> poe = (it, tipo, desc, botao) => { it.M.Tipo = tipo; it.D.Text = desc; it.B.Text = botao; it.B.Invalidate(); };
        bool cal = N.Calibrado(); poe(itens[0], cal ? 0 : 1, cal ? (SoMinhaVoz() && File.Exists(N.VozDono) ? "Só a sua voz ativa ele" : "Qualquer voz ativa ele") : "Falta calibrar (1 minuto)", cal ? "Refazer" : "Calibrar");
        var mic = Convert.ToString(N.ConfigEfetiva("microfone") ?? ""); poe(itens[1], 0, mic.Length == 0 ? "Padrão do Windows" : mic, "Trocar");
        bool spot = File.Exists(Path.Combine(N.Dados, "spotify_token.json")); poe(itens[2], spot ? 0 : 2, spot ? "Conectado" : "Opcional · toca a música exata", spot ? "Ver" : "Conectar");
        bool pronta = N.OllamaInstalado() && N.ModeloIAInstalado(); var cc = Convert.ToString(N.ConfigEfetiva("cerebro")); bool ligada = cc == "local" || (cc == "auto" && pronta);
        poe(itens[3], pronta && ligada ? 0 : 1, pronta ? (ligada ? "Ligada · " + (N.Processamento() == "cpu" ? "só no processador" : N.Processamento() == "gpu" ? "na placa de vídeo" : "na placa quando livre") : "Instalada, mas desligada") : "Faltando · parte do Jarvis (≈ 4 GB)", pronta ? (ligada ? "Ver" : "Ligar") : "Instalar");
        bool lg = N.LGConfigurado(); poe(itens[4], lg ? 0 : 2, lg ? "Conectado" : "Opcional", lg ? "Ver" : "Conectar");
        lConta.Text = itens.Count(i => i.M.Tipo == 0) + " de " + itens.Count + " prontos"; MostraNome(); MostraFala();
    }

    /// Jarvis aberto ou dormindo: o orbe pulsa ou apaga, e o botão "Fazer o Jarvis dormir" só aparece com ele aberto.
    int vivo = -1, semSinal = 0;  // 2 acordado, 1 acordando ou reiniciando, 0 dormindo
    int VivoAgora()
    {
        if (!N.Instalado()) return 0;
        if (N.JarvisRodando()) { semSinal = 0; return 2; }
        if (N.JarvisIniciando()) { semSinal = 0; return 1; }
        return ++semSinal >= 2 || vivo <= 0 ? 0 : 1;  // sumiu numa conferida só (reinício rápido): espera a próxima antes de dizer "dormindo"
    }
    int Vivo() { return vivo >= 0 ? vivo : N.JarvisRodando() ? 2 : 0; }

    bool surdo;
    void VeSeAcordado()
    {
        if (esperandoInstalacao && !N.InstalandoAgora()) { esperandoInstalacao = false; MostraEstado(maisNova, maisNova != null ? N.Novidades(maisNova) : null); }
        if (dormindo) return;
        int v = VivoAgora(); bool r = v == 2, su = N.Surdo();
        if (su == surdo && v == vivo && acordado.HasValue && bDormir.Visible == (r && !ocupado)) return;
        vivo = v; acordado = r; surdo = su; orbe.Ativo = v > 0 || !N.Instalado();
        lFaleSub.Text = !N.Instalado() ? "ainda não instalado" : v == 2 && surdo ? "acordado, mas você mandou parar de ouvir" : v == 2 ? "acordado, fale \"Ei Jarvis\"" : v == 1 ? "acordando…" : "dormindo, não está ouvindo"; ArrumaTopo(); pChat.Diz(EstadoDoChat());
        bDormir.Visible = r && !ocupado; bNucleo.Visible = N.Instalado() && !ocupado; AtualizaHero(); AtualizaPrincipal();
    }

    /// O botão grande acompanha o Jarvis: dormindo = Acordar; acordando = espera; acordado = Fechar o launcher (ele segue rodando).
    string TextoPrincipal(string est)
    {
        int v = Vivo();
        if (est == "Instalar") return "Instalar o Jarvis";
        if (est == "Instalar a IA") return "Instalar a IA (≈ 4 GB)";
        if (est != "Abrir") return est;
        if (!N.Calibrado()) return "Calibrar a voz e abrir";
        return v == 2 ? "Fechar o launcher" : v == 1 ? "Acordando…" : "Acordar o Jarvis";
    }
    void AtualizaPrincipal()
    {
        if (principal == null || ocupado || esperandoInstalacao) return;
        var est = Estado(); var t = TextoPrincipal(est);
        bool liga = est != "Abrir" || Vivo() != 1;  // sempre confere o ligado/desligado, mesmo com o texto igual (antes ficava desligado pra sempre)
        if (principal.Text == t && principal.Enabled == liga) return;
        principal.Text = t; principal.Enabled = liga; principal.Invalidate();
    }

    /// Fecha só o Jarvis (igual a falar "Ei Jarvis, dormir"); o PC não é tocado.
    void Dormir()
    {
        dormindo = true; bDormir.Enabled = false; bDormir.Text = "Dormindo…";
        Task.Factory.StartNew(() =>
        {
            N.FecharJarvis();
            BeginInvoke((Action)(() =>
            {
                dormindo = false; bDormir.Enabled = true; bDormir.Text = "Dormir";
                if (!N.JarvisRodando()) { semSinal = 2; vivo = 1; }  // acabou de fechar: já é "dormindo", sem passar por "Acordando…"
                VeSeAcordado();
                N.Log("Jarvis foi dormir pelo launcher");
            }));
        });
    }

    void Extras(bool instalado)
    {
        foreach (var n in new[] { navChat, navIA, navCon, navJogos, navDes, navConta, navCfg }) n.Enabled = instalado && !ocupado;
        bool lista = instalado && !ocupado; lChecTitulo.Visible = lConta.Visible = cNome.Visible = lista; foreach (var it in itens) it.C.Visible = lista;
        novidades.Location = new Point(0, lista ? S(452) : S(196)); novidades.Width = lista ? cFala.Left - S(12) : pPrincipal.Width; cFala.Visible = lista; novidades.Height = pPrincipal.Height - novidades.Top; lNovidades.Height = novidades.Height - S(48);
        if (lista) AtualizaChecklist();
        AtualizaHero();
    }

    // ---------- estado e botão principal ----------
    void Inicia()
    {
        var aux = Application.ExecutablePath + ".old"; try { if (File.Exists(aux)) File.Delete(aux); } catch { }
        Extras(N.Instalado()); lStatus.Text = "Conferindo se há versão nova…"; tGuarda.Start();
        Task.Factory.StartNew(() =>
        {
            var v = N.VersaoMaisNova();
            if (N.AutoAtualizar(v, pChat.Visible && !args.Contains("/reaberto") ? args.Concat(new[] { "/reaberto" }).ToArray() : args, Programa.VERSAO)) { Invoke((Action)(() => { ocupado = false; Close(); })); return; }
            var nov = v != null ? N.Novidades(v) : null;
            Invoke((Action)(() => MostraEstado(v, nov)));
        });
    }

    bool junto;  // aberto pelo atalho "Jarvis" ou com o Windows (/abrir): a janela aparece e o Jarvis acorda junto
    string Estado()
    {
        if (!N.Instalado()) return "Instalar";
        if (maisNova != null && N.Compara(maisNova, N.VersaoInstalada()) > 0) return "Atualizar e abrir";
        if (!(N.OllamaInstalado() && N.ModeloIAInstalado())) return "Instalar a IA";  // a IA é parte do Jarvis: sem ela, falta um pedaço
        return "Abrir";
    }

    /// Com o launcher aberto: a cada 10 min vê se saiu versão nova. Só mexe na tela se saiu (ou se a internet voltou).
    void ConfereSozinho()
    {
        if (ocupado || esperandoInstalacao) return;
        Task.Factory.StartNew(() =>
        {
            var v = N.VersaoMaisNova(); if (v == null || v == maisNova) return; var nov = N.Novidades(v);
            BeginInvoke((Action)(() => { if (!ocupado && !IsDisposed) MostraEstado(v, nov, false); }));
        });
    }

    /// Botão "Tentar de novo" (estava sem internet): confere agora (além da conferência automática) e mostra o resultado.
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
                bProcurar.Enabled = true; MostraBotaoVersao();
            }));
        });
    }

    /// O cartão da versão só tem botão quando existe o que fazer. Em dia, nada: o launcher confere sozinho, e "Procurar atualização" parecia não fazer nada.
    void MostraBotaoVersao()
    {
        var est = Estado(); bool faz = est == "Atualizar e abrir" || (est == "Instalar" && maisNova != null);
        bProcurar.Tipo = faz ? Botao.Estilo.Principal : Botao.Estilo.Normal;
        bProcurar.Text = ocupado ? "Aguarde…" : est == "Atualizar e abrir" ? "Atualizar agora" : faz ? "Instalar" : "Tentar de novo";
        bProcurar.Enabled = !ocupado; bProcurar.Visible = !esperandoInstalacao && (faz || maisNova == null); bProcurar.Invalidate();
        var au = N.ConfigEfetiva("atualizar_sozinho"); lVerDica.Text = bProcurar.Visible || esperandoInstalacao || (au is bool && !(bool)au) ? "" : "· atualiza sozinho";
        ArrumaTopo();
    }

    bool esperandoInstalacao;
    void MostraEstado(string v, string nov, bool inicio = true)
    {
        if (!ocupado && N.InstalandoAgora())  // a pasta está sendo trocada: não mostrar "Instalada: nenhuma"
        {
            maisNova = v; esperandoInstalacao = true; principal.Text = "Atualizando em segundo plano…"; principal.Enabled = false; principal.Invalidate();
            lVersoes.Text = "Atualizando…"; lVersoes.ForeColor = Cor.Ciano; lStatus.Text = "O Jarvis está se atualizando. Esta tela se atualiza sozinha quando terminar.";
            Extras(false); MostraBotaoVersao(); return;
        }
        maisNova = v; var inst = N.VersaoInstalada(); var est = Estado();
        principal.Text = TextoPrincipal(est); principal.Enabled = !(est == "Instalar" && maisNova == null && v == null) && !(est == "Abrir" && Vivo() == 1);
        lVerSide.Text = "Versão " + (inst ?? "—");
        bool nova = v != null && inst != null && N.Compara(v, inst) > 0;
        lVersoes.Text = v == null ? "Sem internet agora" : inst == null ? "Mais nova: " + v : nova ? "Versão nova: " + v : "Em dia";
        lVersoes.ForeColor = v == null ? Cor.Sub : nova || inst == null ? Color.FromArgb(255, 181, 71) : Cor.Verde; MostraBotaoVersao();
        lNovTitulo.Text = (v != null ? "Novidades da " + v : "Novidades") + "  ·  clique pra ver tudo";
        novCru = nov != null ? Limpa(nov) : null; lNovidades.Text = nov != null ? Encaixa(novCru, lNovidades) : v == null ? (inst != null ? "Sem internet: dá pra abrir a versão instalada normalmente." : "Sem internet. Conecte e abra o launcher de novo pra instalar.") : "—";
        lStatus.Text = v == null && inst != null ? "Sem internet agora. O Jarvis abre a versão instalada." : est == "Instalar" ? "Vai ficar em " + N.Raiz : "";
        Extras(inst != null && N.Instalado());
        N.Log("ESTADO: " + est + " | instalada " + (inst ?? "-") + " | mais nova " + (v ?? "offline"));
        if (junto) { junto = false; if ((est == "Abrir" || est == "Instalar a IA") && N.Calibrado() && !N.JarvisRodando() && !N.JarvisIniciando()) AcordaAqui(); }  // uma vez só: quem botou ele pra dormir depois não é contrariado. Sem a IA ele acorda igual: os comandos comuns não dependem dela
        if (!inicio) return;  // conferir de novo só atualiza a tela, não repete o que veio pela linha de comando
        if (modoDesinstalar && N.Instalado()) { Mostra(pDesinstalar); if (args.Contains("/sim")) bSim.Clicar(); }
        else if (args.Contains("/calibrar") && N.Instalado()) { AbreCalibrar(!N.Calibrado()); bComecar.Clicar(); }
        else if (N.Instalado() && !N.Calibrado() && est == "Abrir") AbreCalibrar(true);  // nunca calibrou: começa por aqui
        else if (args.Contains("/ia") && N.Instalado()) AbreIA();
        else if (args.Contains("/config") && N.Instalado()) AbreConfig();
        else if (args.Contains("/jogos") && N.Instalado()) AbreJogos();
        else if (args.Contains("/conta") && N.Instalado()) AbreConta();
        else if (args.Contains("/clipes") && N.Instalado()) AbreClipes();
        else if (args.Contains("/desempenho") && N.Instalado()) AbreDesempenho();
        else if (args.Contains("/discord") && N.Instalado()) AbreDiscord();
        else if (args.Contains("/conexoes") && N.Instalado()) AbreConexoes();
        else if (args.Contains("/spotify") && N.Instalado()) AbreSpotify();
        else if (args.Contains("/nucleo") && N.Instalado()) Mostra(pNucleo);
        else if (args.Contains("/ar") && N.Instalado()) AbreAr();
        else if (args.Contains("/atalhos") && N.Instalado()) AbreAtalhos();
        else if (args.Contains("/mudo") && N.Instalado()) AbreMudo();
        else if (args.Contains("/contar") && N.Instalado()) AbreRelato();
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
        var linhas = md.Replace("**", "").Replace("`", "").Split('\n').Select(l => l.Trim()).Where(l => l.Length > 0).Select(l => l.StartsWith("- ") || l.StartsWith("* ") ? "•  " + l.Substring(2) : l.TrimStart('#', ' '));
        return string.Join("\n", linhas.Take(7));
    }

    void AcaoPrincipal()
    {
        var est = Estado();
        if (est == "Abrir" && !N.Calibrado()) { AbreCalibrar(true); return; }  // primeiro uso: calibrar é obrigatório
        if (est == "Abrir" && Vivo() == 2) { Close(); return; }  // já acordado: o botão só fecha o launcher (antes a ilha mostrava "Já estou rodando")
        if (est == "Abrir" && Vivo() == 1) return;               // acordando: espera
        if (est == "Abrir") { AcordaAqui(); if (N.IniciaMinimizado()) Close(); return; }
        if (est == "Instalar a IA")
        {
            Roda("Instalando a IA", (msg, prog) => N.InstalarIA(msg, prog), () =>
            {
                if (!N.Calibrado()) { Extras(true); AbreCalibrar(true); return; }
                N.AbrirJarvis(null); principal.Text = "Jarvis aberto"; lStatus.Text = "IA instalada. Pode perguntar o que quiser: \"Ei Jarvis, ...\""; Extras(true);
            });
            return;
        }
        Roda(est == "Instalar" ? "Instalando" : "Atualizando", (msg, prog) =>
        {
            bool semIA = !(N.OllamaInstalado() && N.ModeloIAInstalado());  // o kit inteiro: o Jarvis e a IA dele
            N.InstalarOuAtualizar(maisNova, msg, p => prog(semIA ? p * 0.25 : p));
            if (semIA) N.InstalarIA(msg, p => prog(0.25 + p * 0.75));
        }, () =>
        {
            if (est == "Instalar" && !N.AbreComWindows()) N.DefineAbrirComWindows(true);  // padrão: abre com o Windows (dá pra desligar no botão)
            if (!N.Calibrado()) { Extras(true); AbreCalibrar(true); return; }  // instalou: antes de abrir, calibra a voz (obrigatório)
            N.AbrirJarvis(null);
            principal.Text = "Jarvis aberto"; lStatus.Text = "Pronto! Fale \"Ei Jarvis\". Pode fechar esta janela.";
            if (fecharAoTerminar || modoAtualizar) { Close(); return; }
            if (est != "Instalar") { N.ReabrirLauncher(); Close(); }  // atualizou: reinicia pra mostrar a interface nova
        });
    }

    /// Acorda o Jarvis e deixa esta janela na tela. O botão já vira "Acordando…": sem isso dava pra clicar duas vezes enquanto ele carrega.
    void AcordaAqui()
    {
        try { N.AbrirJarvis(maisNova == null ? "Sem internet: não deu pra conferir atualização" : null); }
        catch (Exception e) { N.Log("ERRO ao acordar: " + e); lStatus.Text = "Não consegui acordar o Jarvis. Clique em Acordar o Jarvis pra tentar de novo."; return; }
        vivo = 1; semSinal = -6; acordado = null; VeSeAcordado();
    }

    /// Roda um trabalho pesado fora da tela, com barra e mensagens; erro em português com o caminho do log.
    void Roda(string titulo, Action<Action<string>, Action<double>> trabalho, Action fim)
    {
        ocupado = true; principal.Enabled = false; principal.Text = titulo + "…"; barra.Visible = true; barra.Valor = 0; Extras(false); MostraBotaoVersao(); var etapa = titulo; var rel = Stopwatch.StartNew();
        Action<string> msg = m => { etapa = m; BeginInvoke((Action)(() => lStatus.Text = m)); };
        Action<double> prog = p => BeginInvoke((Action)(() => barra.Valor = p));
        Task.Factory.StartNew(() =>
        {
            try { trabalho(msg, prog); BeginInvoke((Action)(() => { ocupado = false; barra.Valor = 1; Extras(N.Instalado()); MostraBotaoVersao(); principal.Enabled = true; if (fim != null) fim(); })); }
            catch (Exception ex)
            {
                N.Log("Deu erro (" + titulo + "): " + ex); N.MandaInstalacao(titulo, etapa, ex, rel.Elapsed.TotalMinutes, false);
                BeginInvoke((Action)(() =>
                {
                    ocupado = false; MostraBotaoVersao(); barra.Visible = false; principal.Enabled = true; principal.Text = "Tentar de novo"; Extras(N.Instalado());
                    lStatus.ForeColor = Cor.Vermelho; lStatus.Text = "Deu erro: " + ex.Message + "  Detalhes em " + N.LogPath;
                    if (fecharAoTerminar) { Close(); return; }
                    if (!N.PodeMandar() && MessageBox.Show(this, "Deu um erro e a gente quer consertar.\n\nPosso mandar só este erro pra quem faz o Jarvis? Vai a mensagem do erro, a versão do Jarvis e a do Windows.", "Jarvis", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
                        Task.Factory.StartNew(() => N.MandaInstalacao(titulo, etapa, ex, rel.Elapsed.TotalMinutes, true));
                }));
            }
        }, TaskCreationOptions.LongRunning);
    }

    // ---------- calibrar a voz ----------
    Notas notas; Label lCalib, lSugestao; Botao bComecar, bSalvarCal; Process procCal; double sugerido = 0.3; bool reabrirDepois, vozGravada, semVoz;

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
        bSalvarCal.Click += (s, e) =>
        {
            ParaCalibrar();
            if (!semVoz && !N.OficializaVozDono()) { lSugestao.Text = "Não consegui salvar a sua voz agora. Clique em Salvar de novo."; return; }  // antes voltava calado e ficava pendente
            N.SalvarConfig("sensibilidade", sugerido); N.SalvarConfig("calibrado", true); FechaCalibrar();
        };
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
        bComecar.Enabled = false; bComecar.Text = "Preparando o microfone…"; vozGravada = semVoz = false;
        Task.Factory.StartNew(() =>
        {
            reabrirDepois = reabrirDepois || N.JarvisRodando(); N.FecharJarvis();  // o Jarvis aberto responderia a cada "Ei Jarvis"
            procCal = N.Iniciar(Path.Combine(N.Py, "python.exe"), "\"" + Path.Combine(N.App, "jarvis.py") + "\" --calibrar-json", N.App, l => BeginInvoke((Action)(() => LinhaCalib(l))));
        });
    }

    void LinhaCalib(string l)
    {
        if (l.StartsWith("PRONTO")) { bComecar.Text = "Ouvindo… fale \"Ei Jarvis\""; return; }
        if (l.StartsWith("SEMVOZ")) { semVoz = true; bSalvarCal.Enabled = notas.Valores.Count >= 3; return; }  // sem o modelo de voz: vale só a sensibilidade
        if (l.StartsWith("VOZ ")) { vozGravada = true; bSalvarCal.Enabled = notas.Valores.Count >= 3; lSugestao.Text += "\nSua voz foi gravada (" + l.Substring(4).Trim() + " vezes): com \"Só a minha voz\", outra pessoa não ativa ele."; return; }
        if (!l.StartsWith("NOTA ")) return;
        double n; if (!double.TryParse(l.Substring(5), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out n)) return;
        if (n < 0.15) return;  // som parecido, não um "Ei Jarvis"
        notas.Valores.Add(n); notas.Invalidate();
        var ord = notas.Valores.OrderBy(x => x).ToList(); var q = ord[ord.Count / 4];
        sugerido = q >= 0.45 ? 0.3 : Math.Max(0.25, Math.Round(q * 0.7, 2));
        lSugestao.Text = notas.Valores.Count + " tentativa(s), notas de " + ord.First().ToString("0.00") + " a " + ord.Last().ToString("0.00") + ".  Limite sugerido: " + sugerido.ToString("0.00") + (notas.Valores.Count < 4 ? "  (fale mais algumas vezes)" : "");
        bSalvarCal.Enabled = notas.Valores.Count >= 3 && (vozGravada || semVoz);  // só depois de a voz estar gravada: salvar antes disso deixava pendente pra sempre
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
        var link = NovoBotao(pSpotify, "Como pegar o Client ID: passo a passo com prints", Botao.Estilo.Normal, 0, S(140), S(420), S(36), 9.5f);
        link.Click += (s, e) => Process.Start(new ProcessStartInfo("https://ei-jarvis.vercel.app/#spotify") { UseShellExecute = true });
        tCid = new TextBox { Location = new Point(0, S(196)), Size = new Size(W, S(34)), Font = Desenho.Fonte(12, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
        pSpotify.Controls.Add(tCid);
        lSpot = Rotulo(pSpotify, "", 10, false, Cor.Sub, S(2), S(244), W, S(60));
        var conectar = NovoBotao(pSpotify, "Conectar", Botao.Estilo.Principal, 0, S(370), S(420), S(52), 12.5f);
        var voltar = NovoBotao(pSpotify, "Voltar", Botao.Estilo.Normal, 0, S(436), S(150), S(36), 9.5f);
        voltar.Click += (s, e) => AbreConexoes();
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

    // ---------- Discord (canal local oficial: a pessoa cria um app grátis e autoriza dentro do próprio Discord) ----------
    Panel pDiscord; TextBox tDcId; Label lDc; Botao bDcLiga;
    static bool DiscordConectado() { return File.Exists(Path.Combine(N.Dados, "discord_token.json")); }
    void MontaDiscord()
    {
        pDiscord = Pagina(); var W = pDiscord.Width;
        Rotulo(pDiscord, "Discord (opcional)", 20, true, Cor.Texto, 0, 0, W - S(236), S(40));
        Rotulo(pDiscord, "Entra e sai de call, te muta, abaixa uma pessoa e diz quem está na call, sem abrir nada e até no meio do jogo.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        var prints = NovoBotao(pDiscord, "Passo a passo com prints", Botao.Estilo.Normal, W - S(222), S(2), S(222), S(36), 9.5f); prints.Click += (s, e) => Process.Start(new ProcessStartInfo("https://ei-jarvis.vercel.app/#discord-tutorial") { UseShellExecute = true });
        string[,] passos = {
            { "Crie um app no site do Discord", "Clique em Novo aplicativo (New Application), escreva Jarvis, marque a caixinha e clique em Criar." },
            { "Na aba OAuth2, ligue Cliente público (Public Client)", "Clique em Adicionar Redirect, cole http://127.0.0.1/callback e clique em Salvar alterações." },
            { "Copie o ID do aplicativo (Application ID)", "Fica na aba Informações gerais. É só um número: não precisa de senha nem de chave secreta." },
            { "Cole aqui embaixo e clique em Conectar", "Com o Discord aberto, aparece nele uma janela perguntando se o Jarvis pode. Clique em Autorizar." } };
        for (int i = 0; i < 4; i++)
        {
            var c = new Cartao { Location = new Point(0, S(84) + i * S(76)), Size = new Size(W, S(66)) }; pDiscord.Controls.Add(c); int bw = i < 2 ? S(160) : 0;
            Rotulo(c, (i + 1).ToString(), 15, true, Cor.Ciano, S(18), S(17), S(30), S(32));
            Rotulo(c, passos[i, 0], 10.5f, true, Cor.Texto, S(56), S(11), W - S(80) - bw, S(22)); Rotulo(c, passos[i, 1], 9, false, Cor.Sub, S(56), S(34), W - S(80) - bw, S(20));
            if (i == 0) { var b = NovoBotao(c, "Abrir o site", Botao.Estilo.Normal, W - S(158), S(16), S(142), S(34), 9); b.Click += (s, e) => Process.Start(new ProcessStartInfo("https://discord.com/developers/applications") { UseShellExecute = true }); }
            if (i == 1) { var b = NovoBotao(c, "Copiar endereço", Botao.Estilo.Normal, W - S(158), S(16), S(142), S(34), 9); b.Click += (s, e) => { try { Clipboard.SetText("http://127.0.0.1/callback"); b.Text = "Copiado"; } catch { } }; }
        }
        Rotulo(pDiscord, "ID do aplicativo", 9.5f, true, Cor.Texto, S(2), S(400), W, S(20));
        tDcId = new TextBox { Location = new Point(0, S(424)), Size = new Size(W - S(172), S(34)), Font = Desenho.Fonte(13, false), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, MaxLength = 24, AccessibleName = "ID do aplicativo do Discord" }; pDiscord.Controls.Add(tDcId);
        bDcLiga = NovoBotao(pDiscord, "Conectar", Botao.Estilo.Principal, W - S(160), S(420), S(160), S(40), 10.5f);
        lDc = Rotulo(pDiscord, "", 10, false, Cor.Sub, S(2), S(474), W, S(46));
        var voltar = NovoBotao(pDiscord, "Voltar", Botao.Estilo.Normal, 0, S(532), S(160), S(36), 9.5f); voltar.Click += (s, e) => AbreConexoes();
        tDcId.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; bDcLiga.Clicar(); } };
        bDcLiga.Click += (s, e) =>
        {
            var id = tDcId.Text.Trim();
            if (!System.Text.RegularExpressions.Regex.IsMatch(id, "^[0-9]{17,20}$")) { lDc.ForeColor = Cor.Amarelo; lDc.Text = "O ID do aplicativo é um número de 17 a 20 algarismos. Copie de novo da aba Informações gerais."; return; }
            N.SalvarConfig("discord_client_id", id); bDcLiga.Enabled = false; lDc.ForeColor = Cor.Sub; lDc.Text = "Olhe o Discord: ele está perguntando se o Jarvis pode. Clique em Autorizar.";
            Task.Factory.StartNew(() =>
            {
                string fim = "";
                var cod = N.Rodar(Path.Combine(N.Py, "python.exe"), "-c \"import discord_local; discord_local.conectar_pelo_launcher()\"", N.App, l => { if (l.StartsWith("DISCORD ")) fim = l.Substring(8).Trim(); });
                BeginInvoke((Action)(() => { bDcLiga.Enabled = true; lDc.ForeColor = cod == 0 ? Cor.Verde : Cor.Vermelho; lDc.Text = cod == 0 ? "Conectado na conta " + fim + ". Pode pedir: \"Ei Jarvis, entra na call...\"" : fim.Length > 0 ? fim : "Não deu pra conectar. Confira se o Discord está aberto e tente de novo."; }));
            });
        };
    }
    void AbreDiscord() { tDcId.Text = Convert.ToString(N.ConfigEfetiva("discord_client_id") ?? ""); lDc.ForeColor = Cor.Sub; lDc.Text = DiscordConectado() ? "Já conectado." : ""; Mostra(pDiscord); }

    // ---------- IA local ----------
    Label lIA, lAgente; Botao bIAacao, bLogin; Barra barraIA; readonly Dictionary<string, Botao> bAgente = new Dictionary<string, Botao>();
    readonly Label[] lEtapa = new Label[4]; int etapaIA = -1; bool erroIA;
    static readonly string[] ETAPAS = { "Baixar e instalar o motor de IA (Ollama)", "Ligar o motor", "Baixar o modelo de IA", "Pronta pra usar" };
    void MontaIA()
    {
        pIA = Pagina(); var W = pIA.Width;
        Rotulo(pIA, "IA local", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pIA, "Parte do Jarvis: responde perguntas e pedidos fora do comum. Usa a placa de vídeo quando ela está livre, e senão o processador. Uns 4 GB, uma vez só. A primeira pergunta demora mais: veja os avisos em Desempenho.", 10, false, Cor.Sub, S(2), S(44), W, S(42));
        var card = new Cartao { Location = new Point(0, S(98)), Size = new Size(W, S(206)) }; pIA.Controls.Add(card);
        for (int i = 0; i < 4; i++) lEtapa[i] = Rotulo(card, "", 10.5f, false, Cor.Sub, S(22), S(18) + i * S(46), W - S(44), S(24));
        barraIA = new Barra { Location = new Point(S(56), S(18) + 2 * S(46) + S(27)), Size = new Size(W - S(78), S(6)), Visible = false }; card.Controls.Add(barraIA);
        lIA = Rotulo(pIA, "", 10, false, Cor.Texto, S(2), S(318), W, S(46));
        bIAacao = NovoBotao(pIA, "", Botao.Estilo.Principal, 0, S(376), W, S(52), 12.5f);
        bIAacao.Click += (s, e) =>
        {
            var pronta = N.OllamaInstalado() && N.ModeloIAInstalado(); var c = Convert.ToString(N.ConfigEfetiva("cerebro")); var ligada = c == "local" || (c == "auto" && pronta);
            if (pronta) { if (!ligada) N.SalvarConfig("cerebro", "local"); AtualizaIA(); return; }
            ocupado = true; erroIA = false; bIAacao.Enabled = false; bIAacao.Text = "Instalando…"; Extras(N.Instalado());
            Action<string> msg = m => BeginInvoke((Action)(() => { lIA.ForeColor = Cor.Sub; lIA.Text = m; MarcaEtapa(m); }));
            Action<double> prog = p => BeginInvoke((Action)(() => barraIA.Valor = p));
            Task.Factory.StartNew(() =>
            {
                try { N.InstalarIA(msg, prog); BeginInvoke((Action)(() => { ocupado = false; bIAacao.Enabled = true; Extras(N.Instalado()); AtualizaIA(); })); }
                catch (Exception ex)
                {
                    N.Log("ERRO IA: " + ex);
                    BeginInvoke((Action)(() => { ocupado = false; erroIA = true; bIAacao.Enabled = true; bIAacao.Text = "Tentar de novo"; Extras(N.Instalado()); DesenhaEtapas(); lIA.ForeColor = Cor.Vermelho; lIA.Text = "Deu erro: " + ex.Message + "  Detalhes em " + N.LogPath; }));
                }
            }, TaskCreationOptions.LongRunning);
        };
    }

    void MarcaEtapa(string m)
    {
        var t = m.ToLower();
        etapaIA = t.Contains("pronta") ? 4 : t.Contains("modelo") ? 2 : t.Contains("ligando") ? 1 : t.Contains("motor") ? 0 : etapaIA;
        DesenhaEtapas();
    }

    void DesenhaEtapas()
    {
        bool pronta = N.OllamaInstalado() && N.ModeloIAInstalado();
        for (int i = 0; i < 4; i++)
        {
            int e = pronta || i < etapaIA ? 2 : i == etapaIA ? (erroIA ? 3 : 1) : 0;  // 0 falta, 1 agora, 2 feito, 3 erro
            lEtapa[i].Text = (e == 2 ? "✓    " : e == 1 ? "●    " : e == 3 ? "!     " : "○    ") + ETAPAS[i];
            lEtapa[i].ForeColor = e == 2 ? Cor.Verde : e == 1 ? Cor.Ciano : e == 3 ? Cor.Vermelho : Cor.Sub;
        }
        barraIA.Visible = ocupado && etapaIA >= 0 && etapaIA < 4;
    }

    void AtualizaIA()
    {
        var pronta = N.OllamaInstalado() && N.ModeloIAInstalado(); var cc = Convert.ToString(N.ConfigEfetiva("cerebro")); var ligada = cc == "local" || (cc == "auto" && pronta);  // "auto": ligada se instalada
        if (!ocupado) { etapaIA = pronta ? 4 : -1; if (pronta) erroIA = false; }
        DesenhaEtapas();
        if (erroIA) return;
        lIA.ForeColor = pronta && ligada ? Cor.Verde : Cor.Sub;
        lIA.Text = pronta ? (ligada ? "Instalada e ligada. Pode perguntar o que quiser." : "Instalada, mas desligada.") : "Ainda não instalada. Pode continuar usando o PC enquanto baixa.";
        bIAacao.Text = pronta ? (ligada ? "A IA está pronta" : "Ligar a IA local") : "Instalar a IA local (≈ 4 GB)"; bIAacao.Enabled = !(pronta && ligada) && !ocupado;
    }

    void AbreIA() { AtualizaIA(); Mostra(pIA); }

    // ---------- conexões: Spotify, ar LG e as IAs que executam tarefas ----------
    Panel pConexoes; Label lSpotStatus, lArStatus, lDcStatus; Botao bSpotCfg, bArCfg, bDcCfg;
    void MontaConexoes()
    {
        pConexoes = Pagina(); var W = pConexoes.Width; int cw = (W - S(24)) / 3;
        Rotulo(pConexoes, "Conexões", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pConexoes, "Tudo é instalado pelo launcher. Só quando o serviço pede uma chave sua aparece o passo a passo.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        Func<int, string, Cartao> cartao = (x, titulo) => { var c = new Cartao { Location = new Point(x, S(84)), Size = new Size(cw, S(118)) }; pConexoes.Controls.Add(c); Rotulo(c, titulo, 12, true, Cor.Texto, S(18), S(14), cw - S(36), S(26)); return c; };
        var cs = cartao(0, "Spotify"); lSpotStatus = Rotulo(cs, "", 9.5f, false, Cor.Sub, S(18), S(42), cw - S(36), S(20));
        bSpotCfg = NovoBotao(cs, "", Botao.Estilo.Normal, S(16), S(72), S(150), S(32), 9.5f); bSpotCfg.Click += (s, e) => AbreSpotify();
        var cd = cartao(cw + S(12), "Discord"); lDcStatus = Rotulo(cd, "", 9.5f, false, Cor.Sub, S(18), S(42), cw - S(36), S(20));
        bDcCfg = NovoBotao(cd, "", Botao.Estilo.Normal, S(16), S(72), S(150), S(32), 9.5f); bDcCfg.Click += (s, e) => AbreDiscord();
        var ca = cartao(2 * (cw + S(12)), "Ar-condicionado LG"); lArStatus = Rotulo(ca, "", 9.5f, false, Cor.Sub, S(18), S(42), cw - S(36), S(20));
        bArCfg = NovoBotao(ca, "", Botao.Estilo.Normal, S(16), S(72), S(150), S(32), 9.5f); bArCfg.Click += (s, e) => AbreAr();
        Rotulo(pConexoes, "IA que executa tarefas", 13, true, Cor.Texto, 0, S(222), W, S(28));
        Rotulo(pConexoes, "\"Ei Jarvis, pede pro Claude organizar os Downloads\". Ela mostra o plano e só age depois do seu sim. Usa a sua conta, sem API paga.", 9.5f, false, Cor.Sub, S(2), S(252), W, S(40));
        int aw = (W - S(30)) / 4;
        for (int i = 0; i < N.Agentes.Length; i++)
        {
            var ia = N.Agentes[i]; var b = NovoBotao(pConexoes, N.NomeAgente(ia), Botao.Estilo.Normal, i * (aw + S(10)), S(300), aw, S(42), 9.5f); bAgente[ia] = b;
            b.Click += (s, e) => ClicaAgente(ia);
        }
        lAgente = Rotulo(pConexoes, "", 9.5f, false, Cor.Sub, S(2), S(352), W - S(190), S(44));
        bLogin = NovoBotao(pConexoes, "Entrar na conta", Botao.Estilo.Normal, W - S(180), S(354), S(180), S(36), 9.5f);
        bLogin.Click += (s, e) => { var ia = Convert.ToString(N.ConfigEfetiva("agente")); if (N.AgenteExe(ia) != null) N.LoginAgente(ia); };
    }

    // ---------- o núcleo, grande, dentro do launcher ----------
    Panel pNucleo; Label lNucEstado; readonly System.Windows.Forms.Timer tNuc = new System.Windows.Forms.Timer { Interval = 300 };
    void MontaNucleo()
    {
        pNucleo = Pagina(); var W = pNucleo.Width; int lado = Math.Min(pNucleo.Height, S(470));
        nucleoGrande = new NucleoVivo(640) { Location = new Point(0, (pNucleo.Height - lado) / 2), Size = new Size(lado, lado) }; pNucleo.Controls.Add(nucleoGrande);
        int x = lado + S(18), w = W - x;
        Rotulo(pNucleo, "Núcleo", 20, true, Cor.Texto, x, S(40), w, S(40));
        lNucEstado = Rotulo(pNucleo, "", 10.5f, true, Cor.Ciano, x, S(84), w, S(24));
        Rotulo(pNucleo, "Reage ao que o Jarvis está fazendo:", 9.5f, false, Cor.Sub, x, S(124), w, S(20));
        var leg = new[] { new { n = "Parado", d = "respira devagar", c = Cor.Ciano }, new { n = "Ouvindo", d = "ondula com a voz", c = Color.FromArgb(56, 232, 255) }, new { n = "Pensando", d = "âmbar, com raios", c = Color.FromArgb(255, 181, 71) }, new { n = "Falando", d = "ondas a cada sílaba", c = Color.FromArgb(165, 243, 252) }, new { n = "Erro", d = "vermelho, com falha", c = Color.FromArgb(255, 90, 90) } };
        for (int i = 0; i < leg.Length; i++)
        {
            Rotulo(pNucleo, "●", 10, false, leg[i].c, x, S(152) + i * S(28), S(20), S(24));
            Rotulo(pNucleo, leg[i].n + " · " + leg[i].d, 9.5f, false, Cor.Texto, x + S(22), S(153) + i * S(28), w - S(22), S(22));
        }
        var soltar = NovoBotao(pNucleo, "Soltar na área de trabalho", Botao.Estilo.Normal, x, S(320), w, S(36), 9);
        soltar.Click += (s, e) => { if (!N.AlternarNucleo()) lNucEstado.Text = "Acorde o Jarvis pra soltar o núcleo"; };
        var voltar = NovoBotao(pNucleo, "Voltar", Botao.Estilo.Normal, x, S(364), w, S(36), 9);
        voltar.Click += (s, e) => Mostra(pPrincipal);
        tNuc.Tick += (s, e) =>
        {
            if (!pNucleo.Visible) return;
            var nomes = new Dictionary<string, string> { { "parado", "Parado: esperando \"Ei Jarvis\"" }, { "ouvindo", "Ouvindo" }, { "pensando", "Pensando" }, { "falando", "Falando" }, { "erro", "Deu erro" } };
            string est; lNucEstado.Text = !N.Instalado() ? "" : nucleoGrande.Dormindo ? "Dormindo" : nomes.TryGetValue(nucleoGrande.Estado, out est) ? est : nucleoGrande.Estado;
            lNucEstado.ForeColor = nucleoGrande.Dormindo ? Cor.Sub : nucleoGrande.Estado == "pensando" ? Color.FromArgb(255, 181, 71) : nucleoGrande.Estado == "erro" ? Color.FromArgb(255, 90, 90) : Cor.Ciano;
        };
        tNuc.Start();
    }

    void AbreConexoes()
    {
        bool dc = DiscordConectado(); lDcStatus.Text = dc ? "Conectado · call por voz" : "Opcional · entra em call por voz"; lDcStatus.ForeColor = dc ? Cor.Verde : Cor.Sub; bDcCfg.Text = dc ? "Ver conexão" : "Conectar";
        bool spot = File.Exists(Path.Combine(N.Dados, "spotify_token.json")), lg = N.LGConfigurado();
        lSpotStatus.Text = spot ? "Conectado · toca a música exata" : "Opcional · toca a música exata"; lSpotStatus.ForeColor = spot ? Cor.Verde : Cor.Sub; bSpotCfg.Text = spot ? "Ver conexão" : "Conectar";
        lArStatus.Text = lg ? "Conectado" : "Opcional · pede uma chave da LG"; lArStatus.ForeColor = lg ? Cor.Verde : Cor.Sub; bArCfg.Text = lg ? "Ver conexão" : "Conectar";
        Mostra(pConexoes); N.EsquecerAgentes();  // a página abre na hora; as IAs instaladas são procuradas em segundo plano
        Task.Factory.StartNew(() => { foreach (var ia in N.Agentes) N.AgenteExe(ia); })
            .ContinueWith(t => { if (!IsDisposed) AtualizaAgentes(); }, TaskScheduler.FromCurrentSynchronizationContext());
    }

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

    const string MUDO_GANHA = "A call não ouve o que você pede pro Jarvis", MUDO_PERDE = "Enquanto você pede, a call não escuta nada de você";
    void MontaConfig()
    {
        pConfig = Pagina(); var W = pConfig.Width - S(22);  // a página rola: sobra a faixa da barra
        pConfig.AutoScroll = true; pConfig.HandleCreated += (s, e) => TemaEscuro(pConfig); if (pConfig.IsHandleCreated) TemaEscuro(pConfig);
        int col = (W - S(16)) / 2, h = S(43), hg = S(74), dy = (h - S(38)) / 2, y = 0, cw = 0; Cartao card = null;  // hg: linha com Ganha e Perde
        Rotulo(pConfig, "Configurações", 20, true, Cor.Texto, 0, 0, S(300), S(40));
        var bDes = NovoBotao(pConfig, "Desinstalar…", Botao.Estilo.Perigo, W - S(130), S(4), S(130), S(32), 9); bDes.Click += (s, e) => { pConfig.Focus(); Mostra(pDesinstalar); };
        Func<string, bool> liga = k => { var v = N.ConfigEfetiva(k); return v is bool ? (bool)v : v != null && Convert.ToString(v).ToLower() == "true"; };
        Rotulo(pConfig, "Embaixo de cada escolha: o que você ganha e o que perde com ela.", 9.5f, false, Cor.Sub, S(2), S(40), W, S(20));
        Action<string, int, int, int, int> grupo = (titulo, x, yy, w, linhas) =>  // linhas: a altura das linhas somadas
        {
            card = new Cartao { Location = new Point(x, yy), Size = new Size(w, S(38) + linhas + S(10)) }; pConfig.Controls.Add(card); cw = w; y = S(38);
            Rotulo(card, titulo.ToUpper(), 8, true, Cor.Sub, S(18), S(14), w - S(36), S(18));
        };
        Action<string, string, int> rotulos = (texto, dica, larg) =>
        {
            Rotulo(card, texto, 10, false, Cor.Texto, S(18), y + dy + S(1), larg, S(19));
            Rotulo(card, dica, 8.5f, false, Cor.Sub, S(18), y + dy + S(20), larg, S(17));
        };
        Action<string, string, string, Func<bool>, Action<bool>> chave = (texto, ganha, perde, ler, gravar) =>
        {
            Rotulo(card, texto, 10, false, Cor.Texto, S(18), y + S(4), cw - S(90), S(20)); GanhaPerde(card, ganha, perde, S(18), y + S(27), cw - S(36));
            var c = new Chave { Location = new Point(cw - S(18) - S(42), y + S(1)), Size = new Size(S(42), S(24)), AccessibleDescription = texto }; card.Controls.Add(c);
            Action mostra = () => c.Ligado = ler();
            c.Click += (s, e) => { gravar(!ler()); mostra(); }; atualizaConfig.Add(mostra); y += hg;
        };
        Func<string, int, Func<string[]>, Botao> escolha = (texto, bw, gp) =>  // botão que alterna entre opções: o Ganha e o Perde são os da opção atual
        {
            Rotulo(card, texto, 10, false, Cor.Texto, S(18), y + S(4), cw - S(40) - bw, S(20)); var l = GanhaPerde(card, "", "", S(18), y + S(27), cw - S(36));
            var b = NovoBotao(card, "", Botao.Estilo.Normal, cw - S(18) - bw, y - S(3), bw, S(28), 9); y += hg;
            Action diz = () => { var t = gp(); l[0].Text = t[0]; l[1].Text = t[1]; }; b.TextChanged += (s, e) => diz(); atualizaConfig.Add(diz); return b;
        };
        Func<string, string, int, Botao> botao = (texto, dica, bw) =>
        {
            rotulos(texto, dica, cw - S(40) - bw);
            var b = NovoBotao(card, "", Botao.Estilo.Normal, cw - S(18) - bw, y + dy + S(4), bw, S(30), 9); y += h; return b;
        };
        Func<string, string, int, TextBox> campo = (texto, dica, larg) =>
        {
            rotulos(texto, dica, cw - S(44) - larg);
            var t = new TextBox { Location = new Point(cw - S(18) - larg, y + dy + S(5)), Size = new Size(larg, S(28)), Font = Desenho.Fonte(10.5f, false), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
            card.Controls.Add(t); y += h; return t;
        };

        grupo("Voz", 0, S(72), W, h);  // a voz é fixa (a que a pessoa criou): só microfone e volume
        {   // microfone: caixa de seleção (Padrão do Windows + os microfones); volume da voz: controle deslizante (5% a 100%)
            rotulos("Microfone e volume", "Quem ouve e a altura da voz", S(210));
            int xVol = W - S(18) - S(320);
            var bMic = NovoBotao(card, "", Botao.Estilo.Normal, S(232), y + dy + S(4), xVol - S(232) - S(24), S(30), 9);
            var lVol = Rotulo(card, "", 9, true, Cor.Texto, xVol, y + dy + S(9), S(116), S(20));
            var dVol = new Deslizador { Location = new Point(xVol + S(120), y + dy + S(5)), Size = new Size(S(200), S(28)), AccessibleDescription = "Volume da voz do Jarvis" }; card.Controls.Add(dVol);
            Func<int> vol = () => { int v; return int.TryParse(Convert.ToString(N.ConfigEfetiva("volume_voz") ?? "100"), out v) ? Math.Max(5, Math.Min(100, v)) : 100; };
            Action mostraVol = () => { dVol.Valor = vol(); lVol.Text = "Volume " + dVol.Valor + "%"; };
            dVol.Mudando += v => lVol.Text = "Volume " + v + "%";
            dVol.Soltou += v => { if (v != vol()) N.SalvarConfig("volume_voz", v); N.TocarPrevia(); };
            atualizaConfig.Add(mostraVol);
            Func<string> micAtual = () => Convert.ToString(N.ConfigEfetiva("microfone") ?? "");
            Action mostraMic = () => { var m = micAtual(); bMic.Text = (m.Length == 0 ? "Padrão do Windows" : m) + "   ▾"; bMic.Invalidate(); };
            bMic.Click += (s, e) =>
            {
                if (mics == null || mics.Count == 0) mics = N.Microfones();
                var menu = new ContextMenuStrip { Renderer = new MenuEscuro(), ShowImageMargin = true, Font = Desenho.Fonte(9.5f, false) };
                var atual = micAtual(); var opcoes = new List<string> { "" }; opcoes.AddRange(mics);
                foreach (var o in opcoes)
                {
                    var valor = o; bool marcado = valor.Length == 0 ? atual.Length == 0 : atual.Length > 0 && (valor.StartsWith(atual) || atual.StartsWith(valor));
                    var it = new ToolStripMenuItem(valor.Length == 0 ? "Padrão do Windows" : valor) { Checked = marcado, AutoSize = false, Size = new Size(Math.Max(bMic.Width, S(260)), S(32)) };
                    it.Click += (s2, e2) => { N.SalvarConfig("microfone", valor); mostraMic(); };
                    menu.Items.Add(it);
                }
                menu.Closed += (s2, e2) => BeginInvoke((Action)(() => menu.Dispose()));
                menu.Show(bMic, new Point(0, bMic.Height + S(2)));
            };
            atualizaConfig.Add(mostraMic); y += h;
        }

        int y1 = S(72) + S(48) + h + S(16), alto1 = Math.Max(5 * hg, 4 * hg + 2 * h), y2 = y1 + S(48) + alto1 + S(16);
        grupo("Ilha", 0, y1, col, alto1);
        chave("Ilha no topo da tela", "Você vê o que ele ouviu, a resposta e os timers", "Um pedacinho do topo da tela enquanto ela aparece", () => liga("ilha"), v => N.SalvarConfig("ilha", v));
        {   // tema da ilha: Escura, Clara, Automático (segue o tema do Windows)
            string[] temas = { "escuro", "claro", "auto" }; string[] nomesT = { "Escura", "Clara", "Automático" };
            Func<int> tema = () => { int i = Array.IndexOf(temas, Convert.ToString(N.ConfigEfetiva("tema_ilha") ?? "escuro").ToLower()); return i < 0 ? 0 : i; };
            var gT = new[] { new[] { "Discreta, boa pra jogo e pra noite", "Destoa se o seu Windows é claro" }, new[] { "Combina com o Windows claro", "Chama mais atenção à noite e no jogo" }, new[] { "Acompanha o tema do Windows sozinha", "Ela muda de cor quando o Windows muda" } };
            var bTema = escolha("Tema da ilha", S(110), () => gT[tema()]);
            Action mostraTema = () => { bTema.Text = nomesT[tema()]; bTema.Invalidate(); };
            bTema.Click += (s, e) => { N.SalvarConfig("tema_ilha", temas[(tema() + 1) % temas.Length]); mostraTema(); };
            atualizaConfig.Add(mostraTema);
        }
        {   // tamanho da ilha: Pequena, Normal, Grande, Enorme
            string[] tams = { "pequena", "normal", "grande", "enorme" };
            Func<int> tam = () => { int i = Array.IndexOf(tams, Convert.ToString(N.ConfigEfetiva("tamanho_ilha") ?? "normal").ToLower()); return i < 0 ? 1 : i; };
            var gS = new[] { new[] { "Cobre o mínimo da tela", "Letra pequena, mais difícil de ler" }, new[] { "Dá pra ler bem sem ocupar muito", "Em tela 4K pode parecer pequena" }, new[] { "Fácil de ler de longe ou em 4K", "Cobre mais do topo da tela" }, new[] { "Dá pra ler do outro lado do quarto", "Cobre bastante do topo da tela" } };
            var bTam = escolha("Tamanho da ilha", S(110), () => gS[tam()]);
            Action mostraTam = () => { var t = tams[tam()]; bTam.Text = char.ToUpper(t[0]) + t.Substring(1); bTam.Invalidate(); };
            bTam.Click += (s, e) => { N.SalvarConfig("tamanho_ilha", tams[(tam() + 1) % tams.Length]); mostraTam(); };
            atualizaConfig.Add(mostraTam);
        }
        chave("Por cima de jogos", "As respostas aparecem sem sair do jogo", "Cobre um pedaço do topo. Só em janela sem bordas", () => liga("ilha_em_jogo"), v => N.SalvarConfig("ilha_em_jogo", v));
        chave("Música tocando", "Nome e capa da música sempre à vista", "A ilha fica na tela enquanto a música toca", () => liga("ilha_musica"), v => N.SalvarConfig("ilha_musica", v));

        grupo("Comportamento", 0, y2, col, 6 * hg);
        chave("Abrir com o Windows", "Já ouve \"Ei Jarvis\" assim que o PC liga", "Usa memória o tempo todo (veja em Desempenho)", () => N.AbreComWindows(), v => N.DefineAbrirComWindows(v));
        chave("Iniciar minimizado", "Ele acorda quieto, só com o ícone perto do relógio", "A janela não aparece: abra por esse ícone ou pelo atalho", () => N.IniciaMinimizado(), v => N.SalvarConfig("iniciar_minimizado", v));
        chave("Só a minha voz", "Outra pessoa ou um vídeo não acordam ele", "Rouco ou em outro microfone, pode falhar", () => SoMinhaVoz(), v => N.SalvarConfig("so_minha_voz", v));
        chave("Mutar a call enquanto falo", MUDO_GANHA, MUDO_PERDE, () => MudoLigado(), v => LigaMudo(v));
        chave("Confirmar antes de desligar", "O PC não desliga nem reinicia por engano", "Você precisa responder \"sim\" toda vez", () => liga("confirmar_desligar"), v => N.SalvarConfig("confirmar_desligar", v));
        chave("Atualizar sozinho", "Consertos e novidades chegam sem você fazer nada", "Ele reinicia sozinho pra atualizar. Nunca durante jogo", () => liga("atualizar_sozinho"), v => N.SalvarConfig("atualizar_sozinho", v));

        int x2 = col + S(16);
        grupo("Privacidade e IA", x2, y1, col, alto1);
        chave("Ajudar a melhorar o Jarvis", "Problema no seu PC vira conserto sem você contar", "Envia o erro e dados técnicos do PC. Nunca a sua voz", () => liga("telemetria"), v => N.SalvarConfig("telemetria", v));
        {   // a IA: modelo (4b leve, padrão; 9b mais esperta; 4b e 9b sem trava) e onde roda (Só CPU, Misto, Só placa). Trocar o modelo apaga o outro.
            var bMod = escolha("IA", S(130), () => N.ModeloAtual() == N.MODELO_IA_LIVRE ? new[] { "Não recusa pedido nem dá sermão", "É de terceiros, e bem mais lenta sem a placa" } : N.ModeloAtual() == N.MODELO_IA_LIVRE_4B ? new[] { "Não recusa pedido, e responde rápido", "É de terceiros, e entende menos que a 9b" } : N.ModeloAtual() == N.MODELO_IA_GRANDE ? new[] { "Entende melhor os pedidos complicados", "Bem mais lenta sem a placa, e baixa 6,6 GB" } : new[] { "Responde mais rápido e usa menos memória", "Entende menos os pedidos complicados" });
            string[] modos = { "cpu", "misto", "gpu" }; string[] nomes = { "Só CPU", "Misto", "Só placa" };
            Func<int> atual = () => { int k = Array.IndexOf(modos, N.Processamento()); return k < 0 ? 1 : k; };
            var gP = new[] { new[] { "A placa de vídeo fica livre o tempo todo", "IA e voz mais lentas, e pesam no processador" }, new[] { "Rápido com a placa livre, e no jogo a placa é do jogo", "Com jogo aberto, a IA responde mais devagar" }, new[] { "IA e voz rápidas até no meio do jogo", "Ocupa a memória da placa e pode baixar o FPS" } };
            var bProc = escolha("Processamento", S(130), () => gP[atual()]);
            Action mostraProc = () => { bProc.Text = nomes[atual()]; bProc.Invalidate(); bMod.Text = N.NomeModelo(N.ModeloAtual()) + "  ▾"; bMod.Invalidate(); };
            Action prepara = () =>  // baixa o que falta (se falta) e apaga o que deixou de ser usado
            {
                if (ocupado || !N.Instalado()) return;
                if (!N.ModeloIAInstalado()) { Mostra(pPrincipal); Roda("Preparando a IA", (msg, prog) => N.InstalarIA(msg, prog), null); return; }
                System.Threading.Tasks.Task.Factory.StartNew(() =>
                {
                    var gb = N.LimparSobras();
                    if (gb > 0.05) BeginInvoke((Action)(() => MessageBox.Show(this, string.Format("Apaguei o que não é mais usado. Liberei {0:0.0} GB.", gb), "Jarvis", MessageBoxButtons.OK, MessageBoxIcon.Information)));
                });
            };
            bProc.Click += (s2, e2) =>
            {
                var prox = modos[(atual() + 1) % modos.Length];
                if (prox != "cpu" && !N.PlacaUsavel() && !(N.PlacaNvidia() && N.PlacaDeVideoGB() >= 3.5))
                    MessageBox.Show(this, "Não achei uma placa NVIDIA com 4 GB ou mais. Nesse modo, a IA continua na CPU.", "Jarvis", MessageBoxButtons.OK, MessageBoxIcon.Information);
                N.SalvarConfig("processamento", prox); mostraProc(); prepara();
            };
            bMod.Click += (s2, e2) =>
            {
                var menu = new ContextMenuStrip { Renderer = new MenuEscuro(), ShowImageMargin = true, Font = Desenho.Fonte(9.5f, false) };
                foreach (var o in new[] { N.MODELO_IA, N.MODELO_IA_GRANDE, N.MODELO_IA_LIVRE_4B, N.MODELO_IA_LIVRE })
                {
                    var novo = o; var it = new ToolStripMenuItem(N.NomeModelo(novo) + (novo == N.MODELO_IA ? " · responde mais rápido" : novo == N.MODELO_IA_GRANDE ? " · entende melhor" : novo == N.MODELO_IA_LIVRE_4B ? " · leve, não recusa" : " · não recusa pedido")) { Checked = novo == N.ModeloAtual(), AutoSize = false, Size = new Size(S(280), S(32)) };
                    it.Click += (s3, e3) =>
                    {
                        if (novo == N.ModeloAtual()) return;
                        var texto = "Trocar pra IA " + N.NomeModelo(novo) + "?\n\n" + (novo == N.MODELO_IA ? "Ganha: responde mais rápido e usa menos memória.\nPerde: entende menos os pedidos complicados."
                            : novo == N.MODELO_IA_GRANDE ? "Ganha: entende melhor os pedidos complicados.\nPerde: na CPU, responde bem mais devagar."
                            : novo == N.MODELO_IA_LIVRE_4B ? "Ganha: não recusa pedido por causa do assunto, responde rápido e usa menos memória.\nPerde: é uma versão do Qwen feita por terceiros (coder3101) e entende menos os pedidos complicados."
                            : "Ganha: não recusa pedido por causa do assunto e não dá sermão.\nPerde: é uma versão do Qwen feita por terceiros (huihui-ai), cai mais em pergunta com pegadinha e, na CPU, responde bem mais devagar.")
                            + "\n\nBaixa " + N.TamanhoModelo(novo) + " se precisar. A que você usa hoje é apagada depois que a nova estiver pronta.";
                        if (MessageBox.Show(this, texto, "Jarvis", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
                        N.SalvarConfig("modelo_local", novo); mostraProc(); prepara();
                    };
                    menu.Items.Add(it);
                }
                menu.Closed += (s3, e3) => BeginInvoke((Action)(() => menu.Dispose()));
                menu.Show(bMod, new Point(0, bMod.Height + S(2)));
            };
            atualizaConfig.Add(mostraProc);
        }
        chave("IA pronta quando sobra RAM", IARAM_GANHA, IaRamPerde(), () => IaComRam(), v => N.SalvarConfig("ia_com_ram_sobrando", v));
        Label lCidade;  // só mostra: quem acha e atualiza a cidade é o Jarvis (lugar.py)
        { int lw = S(170); rotulos("Cidade do clima", "Previsão até depois de amanhã", cw - S(44) - lw); lCidade = Rotulo(card, "", 10, true, Cor.Texto, cw - S(18) - lw, y + dy + S(9), lw, S(20)); lCidade.TextAlign = ContentAlignment.TopRight; lCidade.AutoEllipsis = true; y += h; }
        var tLimite = campo("Limite da IA por dia", "Chamadas no máximo", S(70));
        tLimite.Leave += (s, e) => { int n; if (int.TryParse(tLimite.Text.Trim(), out n) && n >= 0 && n <= 10000) N.SalvarConfig("limite_chamadas_dia", n); else tLimite.Text = Convert.ToString(N.ConfigEfetiva("limite_chamadas_dia")); };
        tLimite.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; pConfig.Focus(); } };
        atualizaConfig.Add(() => { var cid = Convert.ToString(N.ConfigEfetiva("cidade") ?? ""); bool tem = cid != "" && Convert.ToString(N.ConfigEfetiva("cidade_ponto") ?? "") != ""; lCidade.Text = tem ? cid : "Procurando…"; lCidade.ForeColor = tem ? Cor.Texto : Cor.Sub; tLimite.Text = Convert.ToString(N.ConfigEfetiva("limite_chamadas_dia") ?? ""); });

        grupo("Atalhos", x2, y2, col, 6 * hg);
        chave("No Menu Iniciar", "Você acha o launcher pesquisando no Iniciar", "Nada: é só um atalho", () => N.AtalhoNoIniciar(), v => N.DefineAtalhoIniciar(v));
        chave("Na área de trabalho", "Abre o launcher com dois cliques", "Um ícone a mais na área de trabalho", () => N.AtalhoNaArea(), v => N.DefineAtalhoArea(v));
        var bFixar = botao("Fixar no Iniciar", "O Windows pede que você mesmo fixe", S(100)); bFixar.Text = "Mostrar…"; bFixar.Click += (s, e) => N.MostraAtalhoPraFixar();
        var bTeclaMudo = botao("Tecla de mutar a call", "A mesma no Jarvis e no Discord", S(100)); bTeclaMudo.Click += (s, e) => { pConfig.Focus(); AbreMudo(); };
        if (TemAtalhos()) { var bAtalhos = botao("Atalhos de voz antigos", "Os que você já cadastrou; clipe agora é na aba Clipes", S(100)); bAtalhos.Text = "Abrir…"; bAtalhos.Click += (s, e) => { pConfig.Focus(); AbreAtalhos(); }; }
        atualizaConfig.Add(() => { var c = TeclaMudo(); bTeclaMudo.Text = c.Length == 0 ? "Escolher…" : c.Length <= 10 ? c.ToUpper() : "Mudar…"; bTeclaMudo.Invalidate(); });

        int y3 = y2 + S(48) + 6 * hg + S(16);
        grupo("Chat", 0, y3, W, 2 * hg); int meio = y;  // duas colunas dentro do mesmo cartão
        Rotulo(card, "Atalho do chat rápido", 10, false, Cor.Texto, S(18), y + S(4), col - S(220), S(20)); GanhaPerde(card, "Pergunta sobre o texto marcado, sem trocar de janela", "Outro programa que use a mesma tecla não recebe ela", S(18), y + S(27), col - S(36));
        var tChat = new CapturaTecla { Location = new Point(col - S(18) - S(160), y - S(2)), Size = new Size(S(160), S(28)), Font = Desenho.Fonte(10, true), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, AccessibleDescription = "Atalho do chat rápido" }; card.Controls.Add(tChat);
        new ToolTip().SetToolTip(tChat, "Clica e aperta a combinação. Backspace desliga o atalho.");
        tChat.Mudou += () => { if (tChat.Combo != "" && !System.Text.RegularExpressions.Regex.IsMatch(tChat.Combo, "ctrl|alt|win")) { tChat.Combo = Convert.ToString(N.ConfigEfetiva("chat_atalho") ?? ""); return; } N.SalvarConfig("chat_atalho", tChat.Combo); pConfig.Focus(); };  // letra sozinha não vira atalho: você não conseguiria mais digitar ela
        atualizaConfig.Add(() => tChat.Combo = Convert.ToString(N.ConfigEfetiva("chat_atalho") ?? "")); y += hg;
        cw = col; chave("Lembrar de você no chat", "Ele não pergunta de novo o que você já contou", "O que você mandar guardar fica num arquivo deste PC", () => liga("chat_memoria"), v => N.SalvarConfig("chat_memoria", v));
        int dir = col + S(16); y = meio;
        {   // à direita: guardar os papos por voz, e abrir a janela
            Rotulo(card, "Guardar os papos por voz", 10, false, Cor.Texto, dir + S(18), y + S(4), col - S(90), S(20)); GanhaPerde(card, "A conversa do \"Ei Jarvis\" aparece no chat e continua lá", "O que você falou com ele fica escrito neste PC", dir + S(18), y + S(27), col - S(36));
            var c = new Chave { Location = new Point(W - S(18) - S(42), y + S(1)), Size = new Size(S(42), S(24)), AccessibleDescription = "Guardar os papos por voz" }; card.Controls.Add(c);
            c.Click += (s, e) => { N.SalvarConfig("chat_voz", !liga("chat_voz")); c.Ligado = liga("chat_voz"); }; atualizaConfig.Add(() => c.Ligado = liga("chat_voz")); y += hg;
            Rotulo(card, "Chat", 10, false, Cor.Texto, dir + S(18), y + S(4), col - S(180), S(20)); Rotulo(card, "Ou fala \"Ei Jarvis, abre o chat\". Nada do que você escreve sai do PC, só o assunto da pesquisa.", 8.5f, false, Cor.Sub, dir + S(18), y + S(27), col - S(36), S(36));
            var ab = NovoBotao(card, "Abrir", Botao.Estilo.Normal, W - S(18) - S(100), y - S(3), S(100), S(28), 9); ab.Click += (s, e) => { pConfig.Focus(); AbreChat(); };
        }

    }

    void AbreConfig() { mics = null; foreach (var a in atualizaConfig) a(); Mostra(pConfig); }

    // ---------- ar-condicionado LG (API oficial ThinQ: a pessoa gera o token no site da LG e cola aqui) ----------
    Panel pAr; TextBox tToken; Label lAr; Botao bSalvarAr;

    void MontaAr()
    {
        pAr = Pagina(); var W = pAr.Width;
        Rotulo(pAr, "Ar-condicionado LG", 22, true, Cor.Texto, 0, S(2), W, S(46));
        Rotulo(pAr, "Pra controlar por voz o ar que você já usa no app LG ThinQ. Uma vez só:\n" +
            "1. Abra o site da LG, escolha Brazil no topo e entre com a conta do app ThinQ.\n" +
            "2. Clique em CREATE NEW TOKEN, depois em SELECT ALL e em CREATE TOKEN.\n" +
            "3. Copie o token e cole aqui embaixo.", 10, false, Cor.Sub, S(2), S(54), W, S(92));
        var site = NovoBotao(pAr, "Abrir o site da LG", Botao.Estilo.Normal, 0, S(150), S(200), S(34), 9.5f);
        site.Click += (s, e) => Process.Start(new ProcessStartInfo("https://connect-pat.lgthinq.com") { UseShellExecute = true });
        var tut = NovoBotao(pAr, "Passo a passo com prints", Botao.Estilo.Normal, S(210), S(150), S(220), S(34), 9.5f);
        tut.Click += (s, e) => Process.Start(new ProcessStartInfo("https://ei-jarvis.vercel.app/#ar") { UseShellExecute = true });
        Rotulo(pAr, "Token da LG", 10, false, Cor.Texto, S(2), S(200), W, S(22));
        tToken = new TextBox { Location = new Point(0, S(224)), Size = new Size(W, S(30)), Font = Desenho.Fonte(10.5f, false), BackColor = Cor.Cartao, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, UseSystemPasswordChar = true };
        pAr.Controls.Add(tToken);
        lAr = Rotulo(pAr, "", 10, false, Cor.Sub, S(2), S(262), W, S(46));
        Rotulo(pAr, "Depois é só falar: \"Ei Jarvis, liga o ar\", \"ar em 23\", \"modo frio\",\n\"ventilação alta\", \"aumenta o ar\", \"como tá o ar\".", 9, false, Cor.Sub, S(2), S(316), W, S(44));
        bSalvarAr = NovoBotao(pAr, "Salvar e testar", Botao.Estilo.Principal, 0, S(374), S(420), S(48), 12);
        var voltar = NovoBotao(pAr, "Voltar", Botao.Estilo.Normal, 0, S(436), S(150), S(36), 9.5f);
        voltar.Click += (s, e) => { if (!ocupado) AbreConexoes(); };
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
    Panel pAtalhos; readonly List<TextBox> aFrase = new List<TextBox>(); readonly List<CapturaTecla> aTecla = new List<CapturaTecla>(); Chave cEmJogo;

    void MontaAtalhos()
    {
        pAtalhos = Pagina(); var W = pAtalhos.Width;
        Rotulo(pAtalhos, "Atalhos de voz", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pAtalhos, "Você inventa a frase e ele aperta as teclas. Exemplo: \"Ei Jarvis, abre o chat\" aperta Shift+Tab.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        var lista = new Cartao { Location = new Point(0, S(80)), Size = new Size(W, S(290)) }; pAtalhos.Controls.Add(lista); int xt = W - S(16) - S(38) - S(8) - S(210);
        Rotulo(lista, "QUANDO EU FALAR", 8, true, Cor.Sub, S(18), S(14), S(300), S(18)); Rotulo(lista, "ELE APERTA", 8, true, Cor.Sub, xt, S(14), S(200), S(18));
        var campo = Color.FromArgb(15, 15, 18);
        for (int i = 0; i < 5; i++)
        {
            int y = S(42) + i * S(40);
            var f = new TextBox { Location = new Point(S(18), y), Size = new Size(xt - S(18) - S(10), S(28)), Font = Desenho.Fonte(10.5f, false), BackColor = campo, ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle, AccessibleName = "Frase " + (i + 1) };
            var t = new CapturaTecla { Location = new Point(xt, y), Size = new Size(S(210), S(28)), Font = Desenho.Fonte(10.5f, true), BackColor = campo, ForeColor = Cor.Ciano, BorderStyle = BorderStyle.FixedSingle, AccessibleName = "Teclas " + (i + 1) };
            var x = NovoBotao(lista, "✕", Botao.Estilo.Normal, W - S(16) - S(38), y, S(38), S(28), 9);
            lista.Controls.Add(f); lista.Controls.Add(t); aFrase.Add(f); aTecla.Add(t);
            f.Leave += (s, e) => SalvaAtalhos(); t.Mudou += SalvaAtalhos;
            x.Click += (s, e) => { f.Text = ""; t.Combo = ""; SalvaAtalhos(); };
        }
        Rotulo(lista, "Pra marcar as teclas, clique no campo da direita e aperte a combinação. Mais de um jeito de falar? Separe com |", 8.5f, false, Cor.Sub, S(18), S(256), W - S(36), S(18));
        var outros = new Cartao { Location = new Point(0, S(386)), Size = new Size(W, S(133)) }; pAtalhos.Controls.Add(outros);
        Rotulo(outros, "Funcionar durante jogos", 10, false, Cor.Texto, S(18), S(16), W - S(200), S(19)); GanhaPerde(outros, "Os seus atalhos de voz funcionam no meio da partida", "O anti-cheat pode notar tecla simulada. Na dúvida, desligue", S(18), S(36), W - S(120));
        cEmJogo = new Chave { Location = new Point(W - S(18) - S(42), S(22)), Size = new Size(S(42), S(24)), AccessibleDescription = "Atalhos de voz durante jogos" }; outros.Controls.Add(cEmJogo);
        cEmJogo.Click += (s, e) => { N.SalvarConfig("atalhos_em_jogo", !EmJogoLigado()); MostraEmJogo(); };
        Rotulo(outros, "Clipar, gravar e marcar", 10, false, Cor.Texto, S(18), S(82), W - S(200), S(19)); Rotulo(outros, "Já vêm prontos, não precisa cadastrar aqui", 8.5f, false, Cor.Sub, S(18), S(101), W - S(200), S(17));
        var bClipes = NovoBotao(outros, "Abrir Clipes", Botao.Estilo.Normal, W - S(18) - S(120), S(87), S(120), S(30), 9); bClipes.Click += (s, e) => { SalvaAtalhos(); AbreClipes(); };
        var voltar = NovoBotao(pAtalhos, "Voltar", Botao.Estilo.Normal, 0, S(535), S(150), S(34), 9.5f);
        voltar.Click += (s, e) => { SalvaAtalhos(); pAtalhos.Focus(); AbreConfig(); };
    }

    // ---------- mutar a call: do "Ei Jarvis" até ele entender o pedido, o microfone do Discord fica mudo ----------
    Panel pMudo; CapturaTecla tMudo; Botao bModo; Chave cMudo; Label lAcao; Label[] lModos;
    string ModoMudo() { var v = Convert.ToString(N.ConfigEfetiva("mutar_chamada_modo") ?? ""); return v == "segurar" ? "segurar" : "alternar"; }
    string TeclaMudo() { return Convert.ToString(N.ConfigEfetiva("mutar_chamada_teclas") ?? "").Trim(); }
    /// Ligado = a pessoa quer (mutar_chamada) e existe uma tecla. Sem tecla, o Jarvis não tem o que apertar.
    bool MudoLigado() { var v = N.ConfigEfetiva("mutar_chamada"); return TeclaMudo().Length > 0 && (!(v is bool) || (bool)v); }
    void LigaMudo(bool v)
    {
        bool primeira = v && TeclaMudo().Length == 0; if (primeira) N.SalvarConfig("mutar_chamada_teclas", "f13");
        N.SalvarConfig("mutar_chamada", v);
        if (primeira) AbreMudo();  // primeira vez: falta gravar a mesma tecla no Discord, e a tela ensina
    }

    void MontaMudo()
    {
        pMudo = Pagina(); var W = pMudo.Width; int xd = W - S(18);
        Rotulo(pMudo, "Mutar a call", 20, true, Cor.Texto, 0, 0, W, S(40));
        Rotulo(pMudo, "Quando você fala \"Ei Jarvis\", ele muta o seu microfone no Discord e desmuta assim que entende o pedido.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        Func<int, int, string, string, Cartao> cartao = (y, alt, titulo, dica) =>
        {
            var c = new Cartao { Location = new Point(0, y), Size = new Size(W, alt) }; pMudo.Controls.Add(c);
            Rotulo(c, titulo, 10.5f, true, Cor.Texto, S(18), S(15), W - S(330), S(21)); if (dica.Length > 0) Rotulo(c, dica, 9, false, Cor.Sub, S(18), S(37), W - S(330), S(36)); return c;
        };
        var c0 = cartao(S(74), S(80), "Mutar enquanto falo com o Jarvis", ""); GanhaPerde(c0, MUDO_GANHA, MUDO_PERDE, S(18), S(38), W - S(120));
        cMudo = new Chave { Location = new Point(xd - S(42), S(23)), Size = new Size(S(42), S(24)), AccessibleDescription = "Mutar a call enquanto falo com o Jarvis" }; c0.Controls.Add(cMudo);
        cMudo.Click += (s, e) => { LigaMudo(!MudoLigado()); MostraMudo(); };

        var c1 = cartao(S(162), S(84), "1.  Escolha uma tecla", "Uma que você não usa. A F13 é a melhor: nem existe no teclado, então nada atrapalha.");
        tMudo = new CapturaTecla { Location = new Point(xd - S(104) - S(8) - S(170), S(28)), Size = new Size(S(170), S(28)), Font = Desenho.Fonte(10.5f, true), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Ciano, BorderStyle = BorderStyle.FixedSingle, AccessibleName = "Tecla de mutar" };
        c1.Controls.Add(tMudo); tMudo.Mudou += () => { N.SalvarConfig("mutar_chamada_teclas", tMudo.Combo); MostraMudo(); };
        var bF13 = NovoBotao(c1, "Usar F13", Botao.Estilo.Normal, xd - S(104), S(27), S(104), S(30), 9);
        bF13.Click += (s, e) => { N.SalvarConfig("mutar_chamada_teclas", "f13"); MostraMudo(); };

        var c2 = cartao(S(258), S(136), "2.  Grave a mesma tecla no Discord", "");
        lAcao = Rotulo(c2, "", 9.5f, false, Cor.Texto, S(18), S(41), W - S(240), S(84));
        var bTesta = NovoBotao(c2, "Apertar em 3 s", Botao.Estilo.Principal, xd - S(190), S(50), S(190), S(36), 9.5f);
        bTesta.Click += (s, e) =>
        {
            var c = TeclaMudo(); if (c.Length == 0) return; bTesta.Text = "Clique no campo do Discord…"; bTesta.Invalidate();
            Task.Factory.StartNew(() => { Thread.Sleep(3000); N.ApertaTeclas(c); BeginInvoke((Action)(() => { bTesta.Text = "Apertar em 3 s"; bTesta.Invalidate(); })); });
        };

        var c3 = cartao(S(406), S(84), "Jeito de mutar", ""); lModos = GanhaPerde(c3, "", "", S(18), S(39), W - S(240));
        bModo = NovoBotao(c3, "", Botao.Estilo.Normal, xd - S(130), S(27), S(130), S(30), 9);
        bModo.Click += (s, e) => { N.SalvarConfig("mutar_chamada_modo", ModoMudo() == "alternar" ? "segurar" : "alternar"); MostraMudo(); };
        var voltar = NovoBotao(pMudo, "Voltar", Botao.Estilo.Normal, 0, S(506), S(150), S(34), 9.5f); voltar.Click += (s, e) => { pMudo.Focus(); AbreConfig(); };
    }

    void MostraMudo()
    {
        bool seg = ModoMudo() == "segurar"; cMudo.Ligado = MudoLigado(); tMudo.Combo = TeclaMudo();
        bModo.Text = seg ? "Segurar" : "Alternar"; bModo.Invalidate();
        lModos[0].Text = seg ? "Soltou a tecla, você volta pra call sempre. Nunca fica mudo sem querer" : "É o mais simples: um toque muta, outro volta";
        lModos[1].Text = seg ? "Precisa de outra ação no Discord: troque lá também" : "Se um toque se perder, você fica mudo na call. Trocou aqui, troque no Discord também";
        lAcao.Text = "No Discord: Configurações → Teclas de atalho → Adicionar.\nEm \"Ação\", escolha \"" + (seg ? "Pressionar para silenciar" : "Ativar/desativar microfone") + "\".\nClique em \"Apertar em 3 s\" aqui, depois em \"Gravar\" lá: o Jarvis aperta a tecla por você.";
    }
    void AbreMudo() { MostraMudo(); Mostra(pMudo); }

    /// Só quem já cadastrou algum ainda vê a tela: pra clipe existe a aba Clipes.
    static bool TemAtalhos() { var l = N.ConfigEfetiva("atalhos_voz") as System.Collections.IEnumerable; return l != null && l.Cast<object>().Any(); }
    bool EmJogoLigado() { var v = N.ConfigEfetiva("atalhos_em_jogo"); return !(v is bool) || (bool)v; }
    void MostraEmJogo() { cEmJogo.Ligado = EmJogoLigado(); }

    void SalvaAtalhos()
    {
        var lista = new List<Dictionary<string, object>>();
        for (int i = 0; i < aFrase.Count; i++)
            if (aFrase[i].Text.Trim().Length > 0 && aTecla[i].Combo.Length > 0) lista.Add(new Dictionary<string, object> { { "frase", aFrase[i].Text.Trim() }, { "teclas", aTecla[i].Combo } });
        N.SalvarConfig("atalhos_voz", lista.Concat(atalhosFora).ToList());
    }
    readonly List<Dictionary<string, object>> atalhosFora = new List<Dictionary<string, object>>();  // a tela mostra 5; os outros (trazidos da conta) continuam valendo

    void AbreAtalhos()
    {
        var lido = N.ConfigEfetiva("atalhos_voz") as System.Collections.IEnumerable; int i = 0;
        foreach (var f in aFrase) f.Text = ""; foreach (var t in aTecla) t.Combo = ""; atalhosFora.Clear();
        if (lido != null) foreach (var item in lido)
        {
            var d = item as IDictionary<string, object>; if (d == null) continue; if (i >= aFrase.Count) { atalhosFora.Add(new Dictionary<string, object>(d)); continue; }
            aFrase[i].Text = Convert.ToString(d.ContainsKey("frase") ? d["frase"] : ""); aTecla[i].Combo = Convert.ToString(d.ContainsKey("teclas") ? d["teclas"] : ""); i++;
        }
        MostraEmJogo(); Mostra(pAtalhos);
    }

    // ---------- desinstalar ----------
    Botao bSim;
    // ---------- jogos: com um destes aberto, o modo Misto deixa a placa de vídeo pro jogo ----------
    Panel pJogos, pLista; Label lJogosModo, lJogosConta; TextBox tCaminho; Botao bProcJogos; List<Jogo> jogos = new List<Jogo>();
    readonly Dictionary<string, Image> iconesJogo = new Dictionary<string, Image>(StringComparer.OrdinalIgnoreCase);
    void MontaJogos()
    {
        pJogos = Pagina(); var W = pJogos.Width;
        Rotulo(pJogos, "Jogos", 20, true, Cor.Texto, 0, 0, W, S(40));
        GanhaPerde(pJogos, "Com um jogo ligado aqui aberto, a placa de vídeo fica inteira pra ele (modo Misto)", "Enquanto ele está aberto, a IA e a voz do Jarvis usam o processador e respondem mais devagar", S(2), S(40), W);
        var topo = new Cartao { Location = new Point(0, S(80)), Size = new Size(W, S(122)) }; pJogos.Controls.Add(topo);
        lJogosModo = Rotulo(topo, "", 9.5f, false, Cor.Texto, S(16), S(10), W - S(220), S(40));
        var bModo = NovoBotao(topo, "Mudar o processamento", Botao.Estilo.Normal, W - S(196), S(14), S(180), S(32), 9); bModo.Click += (s, e) => AbreConfig();
        // outras IAs (Claude, ChatGPT, Gemini, LM Studio...) abertas: a pessoa escolhe se o Jarvis larga a placa ou segue nela
        Rotulo(topo, "Outras IAs abertas liberam a placa", 10, false, Cor.Texto, S(16), S(58), W - S(120), S(19));
        GanhaPerde(topo, "Claude, ChatGPT, Gemini, LM Studio e parecidas ficam com a placa inteira", "Com uma delas aberta, o Jarvis usa só o processador e responde mais devagar", S(16), S(79), W - S(120));
        var cIA = new Chave { Location = new Point(W - S(16) - S(42), S(64)), Size = new Size(S(42), S(24)), AccessibleDescription = "Outras IAs abertas liberam a placa" }; topo.Controls.Add(cIA);
        Func<bool> iaCpu = () => Convert.ToString(N.ConfigEfetiva("outra_ia") ?? "placa").ToLower() == "cpu";
        cIA.Ligado = iaCpu(); cIA.Click += (s, e) => { N.SalvarConfig("outra_ia", iaCpu() ? "placa" : "cpu"); cIA.Ligado = iaCpu(); };
        // adicionar: procurar sozinho, escolher no Explorer ou colar o caminho
        bProcJogos = NovoBotao(pJogos, "Procurar jogos", Botao.Estilo.Principal, 0, S(216), S(150), S(36), 9.5f); bProcJogos.Click += (s, e) => ProcuraJogos();
        var bExp = NovoBotao(pJogos, "Escolher no Explorer…", Botao.Estilo.Normal, S(160), S(216), S(180), S(36), 9.5f);
        bExp.Click += (s, e) =>
        {
            using (var d = new OpenFileDialog { Title = "Escolha o .exe do jogo", Filter = "Jogo (*.exe)|*.exe", CheckFileExists = true })
                if (d.ShowDialog(this) == DialogResult.OK) AdicionaJogo(d.FileName);
        };
        tCaminho = new TextBox { Location = new Point(S(352), S(220)), Size = new Size(W - S(352) - S(112), S(28)), Font = Desenho.Fonte(10f, false), BackColor = Color.FromArgb(15, 15, 18), ForeColor = Cor.Texto, BorderStyle = BorderStyle.FixedSingle };
        pJogos.Controls.Add(tCaminho);
        var bAdd = NovoBotao(pJogos, "Adicionar", Botao.Estilo.Normal, W - S(102), S(216), S(102), S(36), 9.5f);
        bAdd.Click += (s, e) => AdicionaJogo(tCaminho.Text);
        tCaminho.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; AdicionaJogo(tCaminho.Text); } };
        Rotulo(pJogos, "ou cole o caminho do jogo (.exe ou pasta) e clique em Adicionar", 8.5f, false, Cor.Sub, S(352), S(252), W - S(352), S(18));
        lJogosConta = Rotulo(pJogos, "", 9, true, Cor.Sub, S(2), S(276), W, S(20));
        var caixa = new Cartao { Location = new Point(0, S(300)), Size = new Size(W, pJogos.Height - S(300)) }; pJogos.Controls.Add(caixa);
        pLista = new Panel { Location = new Point(S(6), S(6)), Size = new Size(W - S(12), caixa.Height - S(12)), BackColor = Cor.Cartao, AutoScroll = true }; caixa.Controls.Add(pLista);
        pLista.HandleCreated += (s, e) => TemaEscuro(pLista); if (pLista.IsHandleCreated) TemaEscuro(pLista);
    }

    [System.Runtime.InteropServices.DllImport("uxtheme.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
    static extern int SetWindowTheme(IntPtr janela, string app, string idLista);
    /// Barra de rolagem escura (o tema escuro do próprio Windows), combinando com o launcher.
    static void TemaEscuro(Control c) { try { SetWindowTheme(c.Handle, "DarkMode_Explorer", null); } catch { } }

    void AbreJogos()
    {
        var m = N.Processamento();
        lJogosModo.Text = m == "misto" ? "Processamento em Misto: com um jogo ligado aqui aberto, a IA vai pra CPU e a placa fica toda pro jogo."
            : m == "gpu" ? "Processamento em Só placa: a IA fica na placa até durante o jogo. Pra a lista valer, mude pra Misto."
            : "Processamento em Só CPU: o Jarvis nunca usa a placa. A lista vale quando você usar o Misto.";
        jogos = Jogos.Salvos(); Mostra(pJogos); DesenhaJogos();
        ProcuraJogos();  // varre de novo toda vez (jogo instalado depois entra sozinho); o liga/desliga de cada um é mantido
    }

    void ProcuraJogos()
    {
        bProcJogos.Enabled = false; bProcJogos.Text = "Procurando…"; lJogosConta.Text = "Procurando jogos na Steam, Epic, Riot, GOG, Ubisoft, Xbox e no Windows…";
        System.Threading.Tasks.Task.Factory.StartNew(() =>
        {
            List<Jogo> achados; try { achados = Jogos.Procurar(); } catch (Exception ex) { N.Log("jogos: " + ex); achados = new List<Jogo>(); }
            BeginInvoke((Action)(() =>
            {
                jogos = Jogos.Atualizar(jogos, achados); Jogos.Salvar(jogos);
                bProcJogos.Enabled = true; bProcJogos.Text = "Procurar jogos"; DesenhaJogos();
                N.Log("jogos: " + achados.Count + " achados, " + jogos.Count + " na lista");
            }));
        });
    }

    void AdicionaJogo(string caminho)
    {
        var j = Jogos.Manual(caminho);
        if (j == null) { MessageBox.Show(this, "Não achei esse arquivo ou pasta. Confira o caminho.", "Jarvis", MessageBoxButtons.OK, MessageBoxIcon.Information); return; }
        var lista = new List<Jogo>(jogos) { j };
        jogos = Jogos.Atualizar(lista, lista.Where(x => !x.Manual).ToList()); Jogos.Salvar(jogos); tCaminho.Text = ""; DesenhaJogos();
    }

    void DesenhaJogos()
    {
        var y0 = -pLista.AutoScrollPosition.Y;  // refazer com a lista rolada: as linhas vão em posição absoluta e a rolagem volta no fim
        pLista.SuspendLayout(); pLista.AutoScrollPosition = new Point(0, 0); foreach (Control c in pLista.Controls.Cast<Control>().ToList()) c.Dispose(); pLista.Controls.Clear();
        ContaJogos();
        int y = 0, h = S(52), w = pLista.ClientSize.Width - SystemInformation.VerticalScrollBarWidth;
        foreach (var jg in jogos)
        {
            var j = jg; var linha = new Panel { Location = new Point(0, y), Size = new Size(w, h), BackColor = Cor.Cartao }; pLista.Controls.Add(linha);
            var ico = new PictureBox { Location = new Point(S(10), S(12)), Size = new Size(S(28), S(28)), SizeMode = PictureBoxSizeMode.Zoom, BackColor = Cor.Cartao }; linha.Controls.Add(ico);
            Image img; if (iconesJogo.TryGetValue(j.Pasta, out img)) ico.Image = img;
            else System.Threading.Tasks.Task.Factory.StartNew(() =>
            {
                var ic = Jogos.Icone(j.Pasta); Image b = null; if (ic != null) using (ic) b = ic.ToBitmap();
                try { BeginInvoke((Action)(() => { iconesJogo[j.Pasta] = b; if (!ico.IsDisposed) ico.Image = b; })); } catch { }
            });
            var lNome = Rotulo(linha, j.Nome, 10, true, j.Ativo ? Cor.Texto : Cor.Sub, S(50), S(7), w - S(170), S(20));
            Rotulo(linha, j.Origem + " · " + j.Pasta, 8, false, Cor.Sub, S(50), S(27), w - S(170), S(18));
            var c = new Chave { Location = new Point(w - S(104), S(14)), Size = new Size(S(42), S(24)), Ligado = j.Ativo, AccessibleDescription = j.Nome }; linha.Controls.Add(c);
            c.Click += (s, e) => { j.Ativo = !j.Ativo; Jogos.Salvar(jogos); c.Ligado = j.Ativo; lNome.ForeColor = j.Ativo ? Cor.Texto : Cor.Sub; ContaJogos(); };  // sem refazer a lista: não mexe na rolagem
            if (j.Manual)  // os achados sozinhos voltam na próxima busca: pra eles, o liga/desliga
            {
                var x = NovoBotao(linha, "×", Botao.Estilo.Normal, w - S(52), S(12), S(32), S(28), 11); x.AccessibleName = "Tirar " + j.Nome + " da lista";
                x.Click += (s, e) => { jogos.Remove(j); Jogos.Salvar(jogos); DesenhaJogos(); };
            }
            y += h;
        }
        pLista.ResumeLayout();
        pLista.AutoScrollPosition = new Point(0, Math.Max(0, Math.Min(y0, y - pLista.ClientSize.Height)));
    }

    void ContaJogos()
    {
        int ativos = jogos.Count(j => j.Ativo);
        lJogosConta.Text = jogos.Count == 0 ? "Nenhum jogo na lista ainda." : jogos.Count + (jogos.Count == 1 ? " jogo" : " jogos") + " · " + ativos + " deixando a placa pro jogo";
    }

    void MontaDesinstalar()
    {
        pDesinstalar = Pagina(); var W = pDesinstalar.Width;
        Rotulo(pDesinstalar, "Desinstalar o Jarvis?", 24, true, Cor.Texto, 0, S(6), W, S(48));
        var l = Rotulo(pDesinstalar, "Remove o programa, o Python embutido, os modelos de voz, os atalhos e a abertura com o Windows.\n\nSuas configurações (Spotify, calibração, correções) ficam guardadas em " + N.Dados + ", caso você instale de novo.", 10.5f, false, Cor.Sub, S(2), S(64), W, S(150));
        var sim = NovoBotao(pDesinstalar, "Desinstalar", Botao.Estilo.Perigo, 0, S(370), S(420), S(52), 12.5f); bSim = sim;
        var nao = NovoBotao(pDesinstalar, "Cancelar", Botao.Estilo.Normal, 0, S(436), S(150), S(36), 9.5f);
        nao.Click += (s, e) => { if (modoDesinstalar) Close(); else AbreConfig(); };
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

    /// "Fechar o Jarvis" no ícone perto do relógio fecha tudo: esta janela também. No meio de uma instalação ou da calibragem ela fica.
    void EscutaFechar()
    {
        if (N.EVENTO == "" && Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_PRINT") == "1") return;  // teste de tela: não pega o aviso do launcher de verdade
        var ev = new EventWaitHandle(false, EventResetMode.AutoReset, "Local\\JarvisLauncherFecha" + N.EVENTO);
        new Thread(() =>
        {
            while (true)
            {
                ev.WaitOne();
                try { BeginInvoke((Action)(() => { if (ocupado || procCal != null) { N.Log("o Jarvis fechou pela bandeja, mas esta janela está no meio de uma tarefa: fica aberta"); return; } N.Log("fechando junto com o Jarvis (ícone da bandeja)"); Close(); })); }
                catch (InvalidOperationException) { return; }  // a janela já se foi
            }
        }) { IsBackground = true }.Start();
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (procCal != null) { try { if (!procCal.HasExited) procCal.Kill(); } catch { } N.EncerraProcessosDoRuntime(); if (reabrirDepois && N.Calibrado()) N.AbrirJarvis(null); }
        base.OnFormClosing(e); if (e.Cancel) return; SalvaLugar(); pChat.Solta();
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        using (var p = new Pen(Color.FromArgb(29, 29, 35))) { e.Graphics.DrawLine(p, 0, S(40), ClientSize.Width, S(40)); e.Graphics.DrawLine(p, MENU, S(40), MENU, ClientSize.Height); }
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
        Application.ThreadException += (s, e) => N.Log("ERRO não tratado: " + e.Exception);  // antes fechava com a tela de erro do Windows e ninguém ficava sabendo
        AppDomain.CurrentDomain.UnhandledException += (s, e) => { N.Log("ERRO fatal: " + e.ExceptionObject); System.Threading.Thread.Sleep(2500); };  // dá tempo de mandar
        if (args.Contains("/rapido")) { try { Rapido.Abre(); } catch (Exception e) { N.Log("chat rápido: " + e); } return; }  // a janelinha do chat: outro processo, não disputa com o launcher aberto
        string convite = null;  // /chat: quem chama é o Jarvis, com um convite de uso único na variável JARVIS_CHAT (não aparece na lista de tarefas). 2 = convite torto, 3 = PC sem WebView2, o Jarvis abre pelo Edge
        if (args.Contains("/chat"))
        {
            convite = Environment.GetEnvironmentVariable("JARVIS_CHAT"); Environment.SetEnvironmentVariable("JARVIS_CHAT", null);
            if (convite == null ? !args.Contains("/reaberto") : !Janela.EnderecoDoChat(convite)) { Environment.ExitCode = 2; return; }
            if (!WV.Tem()) { Environment.ExitCode = 3; return; }
        }
        bool soPrint = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_PRINT") == "1";  // teste de tela (área de trabalho escondida): não mexe no launcher aberto
        bool criado; var unico = new Mutex(true, Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_UNICO") ?? (soPrint ? "Local\\JarvisLauncherPrint" + Process.GetCurrentProcess().Id : "Local\\JarvisLauncher"), out criado);  // o teste de tela não ocupa o lugar do launcher de verdade
        if (!criado && args.Contains("/reaberto"))  // reiniciando depois de atualizar: espera a janela antiga fechar e assume o lugar dela
        {
            try { criado = unico.WaitOne(20000); } catch (AbandonedMutexException) { criado = true; }
        }
        if (!criado && !soPrint && !args.Contains("/atualizar") && !args.Contains("/silencioso"))  // só um launcher por vez: traz pra frente o que já está aberto
        {
            // sem janela pra mostrar, quem ocupa é uma atualização em segundo plano: espera ela acabar e segue. Antes desistia calado: a pessoa clicava e não acontecia nada
            var eu = Process.GetCurrentProcess(); var ate = DateTime.UtcNow.AddMinutes(5); bool avisou = false;
            while (!criado)
            {
                bool achou = false;
                foreach (var p in Process.GetProcessesByName(eu.ProcessName)) if (p.Id != eu.Id && p.MainWindowHandle != IntPtr.Zero && !N.EhChat(p)) { achou = true; if (convite != null && Janela.EntregaChat(p.MainWindowHandle, convite) == 1) return; Janela.EntregaPagina(p.MainWindowHandle, args); ShowWindow(p.MainWindowHandle, 9); SetForegroundWindow(p.MainWindowHandle); }
                if (achou || DateTime.UtcNow > ate) return;
                if (!avisou) { avisou = true; N.Log("esperando a atualização em segundo plano terminar pra abrir"); }
                try { criado = unico.WaitOne(300); } catch (AbandonedMutexException) { criado = true; }
            }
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
            try { Dictionary<string, Guardado.Situacao> s; if (Guardado.Algum()) Guardado.EmDia(out s); } catch (Exception e) { N.Log("conta: " + e.GetType().Name); }  // o que mudou por voz (anotações) vai pra conta de quem ligou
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
                    if (!(N.OllamaInstalado() && N.ModeloIAInstalado()))  // quem já tinha o Jarvis ganha a IA (parte do kit), com ele já aberto de novo
                        try { N.InstalarIA(m => N.Log("  IA: " + m), p => { }); } catch (Exception e) { N.Log("IA em segundo plano: " + e.Message + " (tenta de novo na próxima)"); }
                    if (reabrir) N.ReabrirLauncher();  // estava aberta: volta já com a interface nova
                }
                else N.Log("silencioso: nada pra atualizar (" + (v ?? "sem internet") + ")");
                if (N.ModeloIAInstalado()) N.LimparSobras();  // a IA que ficou pra trás sai mesmo pra quem nunca abre a janela
            }
            catch (Exception e) { N.Log("ERRO na atualização em segundo plano: " + e); }
            return;
        }

        // atalho "Jarvis" e abrir com o Windows (/abrir): a janela aparece e acorda o Jarvis junto (MostraEstado). Com "Iniciar minimizado" ligado, ou com um jogo
        // ocupando a tela, só acorda ele e fica o ícone perto do relógio. A janela ainda abre se ele já estiver acordado, se tiver atualização ou se faltar instalar.
        if (args.Contains("/abrir") && (N.IniciaMinimizado() || N.JogoNaTela()) && N.Instalado() && !N.JarvisRodando() && N.Calibrado())
        {
            var v = N.VersaoMaisNova();
            if (N.AutoAtualizar(v, args, VERSAO)) return;
            if (v == null) { N.AbrirJarvis("Sem internet: não deu pra conferir atualização"); return; }
            if (N.Compara(v, N.VersaoInstalada()) <= 0) { N.AbrirJarvis(null); return; }
        }
        Application.Run(new Janela(args, convite));
        GC.KeepAlive(unico);
    }
}
