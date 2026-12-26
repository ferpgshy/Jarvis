// A moldura da janela única do Jarvis: barra de cima, menu fininho, o lugar de cada página, tamanho livre (com o encaixe do Windows) e o chat,
// que é uma página daqui e não outra janela. Quem manda abrir o chat é o Jarvis, por uma mensagem direto pra esta janela.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

partial class Janela
{
    [DllImport("user32")] static extern int GetSystemMetrics(int i);
    [DllImport("user32")] static extern bool SetWindowPos(IntPtr h, IntPtr d, int x, int y, int cx, int cy, uint f);
    [DllImport("user32")] static extern bool GetWindowRect(IntPtr h, out WV.Caixa r);
    [DllImport("user32")] static extern int GetWindowLong(IntPtr h, int i);
    [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32", CharSet = CharSet.Unicode)] static extern bool SetProp(IntPtr h, string n, IntPtr v);
    [DllImport("user32")] static extern IntPtr SendMessageTimeout(IntPtr h, int m, IntPtr w, ref Pacote l, int f, int ms, out IntPtr r);
    [StructLayout(LayoutKind.Sequential)] struct Pacote { public IntPtr tipo; public int bytes; public IntPtr dados; }
    const int WM_COPYDATA = 0x4A; static readonly IntPtr CHAT = (IntPtr)0x4A31, PAGINA = (IntPtr)0x4A32;

    int LW { get { return S(1160); } } int LH { get { return S(800); } } int MENU { get { return S(92); } }  // o tamanho pra que as páginas foram desenhadas, e a largura do menu
    Panel barraT, area; PainelChat pChat; Botao bMax, bMin, bFechar; readonly List<NavItem> menu = new List<NavItem>(); readonly List<Panel> paginas = new List<Panel>();

    // ---------- lugar e tamanho: no meio da tela na primeira vez, e depois onde a pessoa deixou ----------
    static string ArqJanela { get { return Path.Combine(N.Dados, "launcher_janela.txt"); } }
    static bool SoPrint { get { return Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_PRINT") == "1"; } }
    string paginaSalva = "";
    void AchaLugar()
    {
        int f = GetSystemMetrics(32) + GetSystemMetrics(92); var t = Screen.FromPoint(Cursor.Position).WorkingArea; int w = Math.Min(LW + 2 * f, t.Width), h = Math.Min(LH + f, t.Height);
        MinimumSize = new Size(Math.Min(S(940), t.Width), Math.Min(S(600), t.Height)); Bounds = new Rectangle(t.X + (t.Width - w) / 2, t.Y + (t.Height - h) / 2, w, h);
        var tam = SoPrint ? (Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_TAM") ?? "").Split('x') : new string[0]; if (tam.Length == 2) { Size = new Size(int.Parse(tam[0]), int.Parse(tam[1])); return; }
        foreach (var arq in new[] { ArqJanela, Path.Combine(N.Dados, "chat", "janela.txt") })  // o segundo é de quando o chat era uma janela separada: a primeira vez aproveita o tamanho dela
            try
            {
                if (!File.Exists(arq)) continue; var p = File.ReadAllText(arq).Trim().Split(' '); var n = p.Take(5).Select(int.Parse).ToArray(); var r = new Rectangle(n[0], n[1], n[2], n[3]); var topo = new Rectangle(r.X + 40, r.Y, Math.Max(1, r.Width - 80), 40);
                if (p.Length > 5) paginaSalva = p[5];
                r.Width = Math.Max(r.Width, MinimumSize.Width); r.Height = Math.Max(r.Height, MinimumSize.Height);
                if (Screen.AllScreens.Any(s => { var i = Rectangle.Intersect(s.WorkingArea, topo); return i.Width > 120 && i.Height > 20; })) { Bounds = r; if (n[4] == 1) WindowState = FormWindowState.Maximized; }
                return;
            }
            catch (Exception) { }  // arquivo torto: fica no meio
    }
    void SalvaLugar()
    {
        if (SoPrint || !Directory.Exists(N.Dados)) return;
        try { var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds; File.WriteAllText(ArqJanela, string.Join(" ", new[] { r.X, r.Y, r.Width, r.Height, WindowState == FormWindowState.Maximized ? 1 : 0 }) + (pChat.Visible ? " chat" + (pChat.Onde().Length > 0 ? ":" + pChat.Onde() : "") : "")); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    // ---------- o quadro: sem a barra do Windows, mas com a sombra, o encaixe nos cantos e o redimensionar dele ----------
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        try { int escuro = 1, borda = 0x2c2626, canto = 2; DwmSetWindowAttribute(Handle, 20, ref escuro, 4); DwmSetWindowAttribute(Handle, 34, ref borda, 4); DwmSetWindowAttribute(Handle, 33, ref canto, 4); } catch { }  // cor em BGR: a borda fina na cor das linhas, e não na cor de destaque do Windows
        SetWindowPos(Handle, IntPtr.Zero, 0, 0, 0, 0, 0x37); SetProp(Handle, "JarvisJanela", (IntPtr)1);  // refaz a moldura já sem a barra; e a marca por onde o Jarvis acha esta janela
    }
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x83 && m.WParam != IntPtr.Zero)  // WM_NCCALCSIZE: o conteúdo começa no topo; dos lados e embaixo o Windows guarda a faixa invisível de redimensionar
        {
            int topo = Marshal.ReadInt32(m.LParam, 4); DefWndProc(ref m); bool max = (GetWindowLong(Handle, -16) & 0x01000000) != 0;
            Marshal.WriteInt32(m.LParam, 4, topo + (max ? GetSystemMetrics(33) + GetSystemMetrics(92) : 0)); return;
        }
        if (m.Msg == 0x2E0) { var r = (WV.Caixa)Marshal.PtrToStructure(m.LParam, typeof(WV.Caixa)); SetWindowPos(Handle, IntPtr.Zero, r.l, r.t, r.r - r.l, r.b - r.t, 0x14); m.Result = IntPtr.Zero; return; }  // foi pra um monitor com outra escala
        if (m.Msg == WM_COPYDATA) { var p = (Pacote)Marshal.PtrToStructure(m.LParam, typeof(Pacote)); if (p.tipo == CHAT) { m.Result = (IntPtr)RecebeChat(p.bytes >= 2 && p.bytes < 4096 ? Marshal.PtrToStringUni(p.dados, p.bytes / 2) : ""); return; } if (p.tipo == PAGINA && p.bytes > 0 && p.bytes < 64) { m.Result = (IntPtr)RecebePagina(Marshal.PtrToStringUni(p.dados, p.bytes / 2)); return; } }
        if (m.Msg == 0x47)  // o WinForms refaz a conta com a barra que não existe mais: sem isto a janela crescia 31 pontos a cada vez que voltava de maximizada
        {
            WV.Caixa antes, depois; GetWindowRect(Handle, out antes); base.WndProc(ref m); if (IsDisposed || !IsHandleCreated) return; GetWindowRect(Handle, out depois);
            if ((GetWindowLong(Handle, -16) & 0x21000000) == 0 && (antes.r - antes.l != depois.r - depois.l || antes.b - antes.t != depois.b - depois.t)) SetWindowPos(Handle, IntPtr.Zero, antes.l, antes.t, antes.r - antes.l, antes.b - antes.t, 0x14);
            return;
        }
        base.WndProc(ref m); if (m.Msg == 3 && pChat != null) pChat.Mexeu();
    }
    protected override void OnResize(EventArgs e) { base.OnResize(e); Arruma(); }
    protected override void OnActivated(EventArgs e) { base.OnActivated(e); if (pChat != null && pChat.Visible) pChat.Foco(); }

    void MontaTitulo()
    {
        barraT = new Panel { BackColor = Cor.Fundo }; Controls.Add(barraT); area = new Panel { BackColor = Cor.Fundo, AutoScroll = true }; Controls.Add(area); TemaEscuro(area);
        MouseEventHandler arrasta = (s, e) =>
        {
            if (e.Button != MouseButtons.Left) return; var p = barraT.PointToClient(((Control)s).PointToScreen(e.Location));
            if (e.Clicks == 2) { Maximiza(); return; }
            bool solta = WindowState == FormWindowState.Normal; ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)(!solta || p.Y >= S(5) ? 2 : p.X < S(12) ? 13 : p.X > barraT.Width - S(12) ? 14 : 12), IntPtr.Zero);  // a beirada de cima redimensiona; o resto arrasta
        };
        barraT.MouseDown += arrasta; barraT.MouseMove += (s, e) => barraT.Cursor = WindowState == FormWindowState.Normal && e.Y < S(5) ? Cursors.SizeNS : Cursors.Default;
        orbe = new Orbe { Location = new Point(S(12), S(7)), Size = new Size(S(26), S(26)), BackColor = Cor.Fundo }; barraT.Controls.Add(orbe);
        lFale = Rotulo(barraT, "Jarvis", 10, true, Cor.Texto, S(46), S(10), S(54), S(22)); lFaleSub = Rotulo(barraT, "fale \"Ei Jarvis\"", 9, false, Cor.Sub, S(100), S(11), S(230), S(20));
        lVerSide = Rotulo(barraT, "", 9, false, Cor.Sub, 0, S(11), S(100), S(20)); lVersoes = Rotulo(barraT, "Conferindo…", 9, true, Cor.Sub, 0, S(11), S(120), S(20)); lVerDica = Rotulo(barraT, "", 9, false, Cor.Sub, 0, S(11), S(120), S(20));
        bProcurar = NovoBotao(barraT, "Tentar de novo", Botao.Estilo.Normal, 0, S(6), S(130), S(28), 8.5f); bProcurar.Visible = false;
        bProcurar.Click += (s, e) => { if (ocupado) return; if (bProcurar.Tipo == Botao.Estilo.Principal) { Mostra(pPrincipal); AcaoPrincipal(); } else ProcurarAtualizacao(); };
        foreach (Control c in new Control[] { orbe, lFale, lFaleSub, lVerSide, lVersoes, lVerDica }) c.MouseDown += arrasta;
        bFechar = NovoBotao(barraT, "", Botao.Estilo.Normal, 0, S(6), S(36), S(28), 9); bFechar.Simbolo = 2; bFechar.AccessibleName = "Fechar"; bMax = NovoBotao(barraT, "", Botao.Estilo.Normal, 0, S(6), S(36), S(28), 9); bMax.Simbolo = 3; bMax.AccessibleName = "Maximizar"; bMin = NovoBotao(barraT, "", Botao.Estilo.Normal, 0, S(6), S(36), S(28), 9); bMin.Simbolo = 1; bMin.AccessibleName = "Minimizar";
        bFechar.Click += (s, e) => { if (ocupado && MessageBox.Show(this, "O Jarvis está sendo instalado. Fechar agora interrompe a instalação.", "Jarvis", MessageBoxButtons.OKCancel) != DialogResult.OK) return; Close(); };
        bMin.Click += (s, e) => WindowState = FormWindowState.Minimized; bMax.Click += (s, e) => Maximiza();
        MontaChat();
    }
    void Maximiza() { WindowState = WindowState == FormWindowState.Maximized ? FormWindowState.Normal : FormWindowState.Maximized; }

    Panel Pagina() { var p = new Panel { Size = new Size(LW - MENU - S(64), LH - S(88)), BackColor = Cor.Fundo, Visible = false }; area.Controls.Add(p); paginas.Add(p); return p; }

    /// Põe cada parte no lugar pelo tamanho da janela. A página aberta acompanha a largura e a altura (Fluido.cs); as outras se ajustam quando abrem.
    void Arruma()
    {
        if (barraT == null || pChat == null || WindowState == FormWindowState.Minimized) return;
        int w = ClientSize.Width, h = ClientSize.Height, topo = S(40); barraT.Bounds = new Rectangle(0, 0, w, topo - 1); ArrumaTopo();
        var livre = new Rectangle(MENU + 1, topo + 1, Math.Max(1, w - MENU - 1), Math.Max(1, h - topo - 1)); pChat.Bounds = livre;
        if (area.Bounds != livre) { area.AutoScrollPosition = Point.Empty; area.Bounds = livre; }
        ArrumaPagina();
        int passo = Math.Min(S(66), (h - topo - S(14)) / Math.Max(1, menu.Count));
        for (int i = 0; i < menu.Count; i++) menu[i].Bounds = new Rectangle(S(6), i >= menu.Count - 2 ? h - S(6) - (menu.Count - i) * passo : topo + S(8) + i * passo, MENU - S(12), passo - S(4));  // Conta e Configurações ficam no pé
        Invalidate();
    }
    readonly System.Windows.Forms.Timer assenta = new System.Windows.Forms.Timer { Interval = 180 }; bool assentaLigado;
    void ArrumaPagina()
    {
        var p = paginas.FirstOrDefault(x => x.Visible); if (p == null || !area.Visible) return;
        int lado = area.Width < S(1000) ? S(18) : S(31), w = Math.Min(S(1560), area.Width - 2 * lado), h = area.Height - S(46); bool rola = p.AutoScroll || p == pClipes; if (!rola) h = Math.Max(h, LH - S(88));
        if (h + S(46) > area.Height) w -= SystemInformation.VerticalScrollBarWidth;  // vai aparecer a barra de rolagem
        int antes = p.Width; Fluido.Ajusta(p, w, h); var lugar = new Point(Math.Max(lado, (area.Width - w) / 2), S(23) + (rola ? 0 : area.AutoScrollPosition.Y)); if (p.Location != lugar) p.Location = lugar;
        if (!assentaLigado) { assentaLigado = true; assenta.Tick += (s, e) => { assenta.Stop(); Assentou(); }; }
        if (antes != w || p == pPrincipal) { assenta.Stop(); assenta.Start(); }
    }
    string novCru;
    /// Parou de mexer no tamanho: os textos que são cortados na medida exata do espaço são cortados de novo.
    void Assentou()
    {
        if (ocupado || IsDisposed) return;
        if (pPrincipal.Visible && cFala.Visible) { if (novCru != null) lNovidades.Text = Encaixa(novCru, lNovidades); MostraFala(); }
        if (pRelato.Visible) MostraResolvidos();
        if (pClipes.Visible) DesenhaClipes();
        if (SoPrint && Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_TAM") != null) try { File.WriteAllLines(Path.Combine(N.Dados, "apertados.txt"), paginas.Where(x => x.Visible).SelectMany(x => Fluido.Apertados(x)).ToArray()); } catch (IOException) { }
    }
    void ArrumaTopo()
    {
        if (bFechar == null) return; int x = barraT.Width - S(6);
        foreach (var b in new[] { bFechar, bMax, bMin }) { x -= S(36); b.Left = x; x -= S(4); }
        bool grande = WindowState == FormWindowState.Maximized; if (bMax.Simbolo != (grande ? 4 : 3)) { bMax.Simbolo = grande ? 4 : 3; bMax.AccessibleName = grande ? "Restaurar" : "Maximizar"; bMax.Invalidate(); }
        x -= S(10); if (bProcurar.Visible) { x -= bProcurar.Width; bProcurar.Left = x; x -= S(12); }
        int limite = lFaleSub.Left + TextRenderer.MeasureText(lFaleSub.Text, lFaleSub.Font).Width + S(16);
        foreach (var l in new[] { lVerDica, lVersoes, lVerSide })  // não coube tudo numa janela estreita: some primeiro o que menos importa
        {
            int lw = l.Text.Length == 0 ? 0 : TextRenderer.MeasureText(l.Text, l.Font).Width + S(2); bool cabe = lw > 0 && x - lw >= limite && (l != lVerDica || !bProcurar.Visible);
            l.Width = Math.Max(1, lw); if (cabe) { x -= lw; l.Left = x; x -= S(6); } else l.Left = -S(400);
        }
    }

    // ---------- o chat, dentro da janela ----------
    string irChat = ""; bool pedindo, quieto, noRemoto; int esperou;
    void AcendeChat() { if (navChat == null) return; navChat.Selecionado = pChat.Visible && !noRemoto; navRemoto.Selecionado = pChat.Visible && noRemoto; navChat.Invalidate(); navRemoto.Invalidate(); }
    void MontaChat()
    {
        pChat = new PainelChat(Path.Combine(N.Dados, "chat"), k); Controls.Add(pChat);
        pChat.Mudou = () => { if (IsHandleCreated) SetProp(Handle, "JarvisJanela", (IntPtr)(pChat.Pronto ? 2 : 1)); if (pChat.Pronto) { pedindo = false; pChat.Diz(EstadoDoChat()); } };
        pChat.Recado = t =>
        {
            if (t == "acorda") Task.Factory.StartNew(() => { try { if (!N.JarvisRodando() && !N.JarvisIniciando()) N.AbrirJarvis(null); } catch (Exception e) { N.Log("acordar pelo chat: " + e.Message); } });
            else if (t == "perdido" && !pedindo) { irChat = pChat.Onde(); SetProp(Handle, "JarvisJanela", (IntPtr)1); PedeChat(false, true); }  // o Jarvis voltou em outra porta: pega um convite novo
            else if (t.StartsWith("em:", StringComparison.Ordinal)) { noRemoto = t == "em:remoto"; AcendeChat(); }  // em que página do chat a pessoa está: o menu acompanha
        };
        pChat.Botao = t => { if (t == "Abrir pelo Edge") N.Sinaliza("Local\\JarvisChatEdge"); else PedeChat(true); };
    }
    /// Com o cursor no menu do lado, o Ctrl + e o Ctrl - ainda são do chat que está na tela.
    protected override bool ProcessCmdKey(ref Message m, Keys t) { return m.Msg == 0x100 && pChat != null && pChat.Visible && pChat.Tecla(t) || base.ProcessCmdKey(ref m, t); }
    string EstadoDoChat() { int v = Vivo(); return v == 2 ? "acordado" : v == 1 ? "acordando" : "dormindo"; }

    /// ir: a página que é pra abrir nele ("conhecer"). Vazio: onde ele estava.
    void AbreChat(string ir = "")
    {
        if (ocupado || !N.Instalado()) return;
        if (!WV.Tem()) { if (!N.Sinaliza("Local\\JarvisChatEdge")) lStatus.Text = "Acorda o Jarvis primeiro, e aí o chat abre."; return; }  // PC sem WebView2: o Jarvis abre numa janela do Edge
        if (ir.Length > 0) noRemoto = ir == "remoto"; Mostra(pChat); if (pChat.Pronto) { pChat.Foco(); if (ir.Length > 0) pChat.Diz("ir:" + ir); } else { if (ir.Length > 0) irChat = ir; PedeChat(true); }
    }
    /// Pede ao Jarvis um convite pro chat. Dormindo, ele acorda primeiro. A resposta chega em RecebeChat. baixinho: a pessoa não pediu agora, então a janela não pula na frente.
    void PedeChat(bool acorda, bool baixinho = false)
    {
        if (pedindo) return; pedindo = true; quieto = baixinho; int vez = ++esperou; bool dorme = acorda && !N.JarvisRodando() && !N.JarvisIniciando(); if (!pChat.Pronto) pChat.Avisa(dorme ? "Acordando o Jarvis…" : "Abrindo o chat…");
        Task.Factory.StartNew(() =>
        {
            bool foi = false; try { if (dorme) N.AbrirJarvis(null); for (int i = 0; i < 120 && !(foi = N.AbrirChat()) && (acorda || i < 40 || N.JarvisIniciando()); i++) Thread.Sleep(500); } catch (Exception e) { N.Log("abrir o chat: " + e.Message); }
            if (foi) Thread.Sleep(20000);  // avisou: agora é a página carregar
            try { BeginInvoke((Action)(() => { if (vez != esperou || !pedindo) return; pedindo = false; if (!pChat.Pronto) pChat.Avisa(N.JarvisRodando() ? "O Jarvis não abriu o chat." : "O Jarvis está dormindo.", N.JarvisRodando() ? "Tentar de novo" : "Acordar o Jarvis"); })); } catch (InvalidOperationException) { }
        });
    }
    /// O Jarvis mandou o convite (ou texto vazio: o chat já está carregado, é só mostrar). Devolve 1 se deu, 3 se este PC não tem WebView2, 0 se o endereço não é do Jarvis.
    int RecebeChat(string url)
    {
        if (ocupado || calObrigatoria) return 1; if (!WV.Tem()) return 3;
        if (url.Length > 0 && !EnderecoDoChat(url)) return 0; if (url.Length == 0 && !pChat.Pronto) return 0;
        bool frente = !quieto; quieto = false;
        BeginInvoke((Action)(() =>
        {
            if (url.Length > 0) { if (irChat.Length > 0 && url.IndexOf("&ir=") < 0) url += "&ir=" + irChat; irChat = ""; if (!pChat.Pronto) pChat.Avisa("Abrindo o chat…"); pChat.Abre(url); }
            if (!frente) return; if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal; Mostra(pChat); Frente();
        }));
        return 1;
    }
    void Frente() { if (!SetForegroundWindow(Handle)) { SetWindowPos(Handle, (IntPtr)(-1), 0, 0, 0, 0, 0x13); SetWindowPos(Handle, (IntPtr)(-2), 0, 0, 0, 0, 0x13); } }
    /// Só vale o endereço do Jarvis deste PC: 127.0.0.1, na porta que ele mesmo guardou.
    public static bool EnderecoDoChat(string s)
    {
        Uri u; if (!Uri.TryCreate(s, UriKind.Absolute, out u) || u.Scheme != "http" || u.Host != "127.0.0.1" || u.AbsolutePath != "/entrar" || u.UserInfo.Length > 0) return false;
        try { return System.Text.RegularExpressions.Regex.IsMatch(File.ReadAllText(Path.Combine(N.Dados, "chat", "porta.json")), "\"porta\"\\s*:\\s*" + u.Port + "\\b"); } catch (IOException) { return false; } catch (UnauthorizedAccessException) { return false; }
    }
    /// Entrega o convite pra janela do Jarvis que já está aberta (só existe uma). Devolve o que ela respondeu.
    public static int EntregaChat(IntPtr janela, string url) { return Entrega(janela, url, CHAT); }
    /// O menu do ícone pediu uma página e a janela já está aberta: ela troca de página em vez de só vir pra frente.
    public static void EntregaPagina(IntPtr janela, string[] args) { var p = args.FirstOrDefault(x => x == "/config" || x == "/contar" || x == "/conta"); if (p != null) Entrega(janela, p, PAGINA); }
    int RecebePagina(string p)
    {
        if (ocupado || calObrigatoria || !N.Instalado()) return 1; if (p == "/config") BeginInvoke((Action)(() => AbreConfig())); else if (p == "/contar") BeginInvoke((Action)(() => AbreRelato())); else if (p == "/conta") BeginInvoke((Action)(() => { AbreConta(); Frente(); })); return 1;
    }
    static int Entrega(IntPtr janela, string url, IntPtr tipo)
    {
        var t = Marshal.StringToHGlobalUni(url); try { var p = new Pacote { tipo = tipo, bytes = url.Length * 2, dados = t }; IntPtr r; return SendMessageTimeout(janela, WM_COPYDATA, IntPtr.Zero, ref p, 2, 4000, out r) == IntPtr.Zero ? 0 : (int)r; } finally { Marshal.FreeHGlobal(t); }
    }
    /// Depois de abrir: o convite que veio junto (/chat), ou a volta de uma atualização com o chat na tela.
    void ComecaNoChat()
    {
        N.FechaChatAntigo();
        if (chatInicial != null) { Mostra(pChat); pChat.Avisa("Abrindo o chat…"); pChat.Abre(chatInicial); Frente(); return; }
        if (!args.Contains("/reaberto") || !paginaSalva.StartsWith("chat") || !N.Instalado() || !WV.Tem()) return;
        irChat = paginaSalva.Contains(":") ? paginaSalva.Substring(5) : ""; Mostra(pChat); PedeChat(false, true);
    }
}
