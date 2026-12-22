// A janela do chat: um quadro do próprio Jarvis, sem a barra do Windows, com a página do chat dentro (WebView2, que já vem com o Windows 11 e
// com o Edge). A barra de cima, os botões e o menu do botão direito são desenhados pela página. Sem WebView2 no PC, sai com o código 3 e o
// Jarvis abre do jeito antigo, numa janela do Edge. As interfaces abaixo são as públicas do WebView2: a ordem dos métodos é o contrato.
using System;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

static class WV
{
    [StructLayout(LayoutKind.Sequential)] public struct Ficha { public long v; }
    [StructLayout(LayoutKind.Sequential)] public struct Caixa { public int l, t, r, b; }

    [ComImport, Guid("4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAmbientePronto { void Invoke(int erro, IAmbiente a); }
    [ComImport, Guid("6c4819f3-c9b7-4260-8127-c9f5bde7f68c"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IControlePronto { void Invoke(int erro, IControle c); }
    [ComImport, Guid("57213f19-00e6-49fa-8e07-898ea01ecbd2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IRecado { void Invoke(IPagina p, IRecadoArgs a); }
    [ComImport, Guid("0f99a40c-e962-4207-9e92-e3d542eff849"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IRecadoArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Origem(); [return: MarshalAs(UnmanagedType.LPWStr)] string Json(); [return: MarshalAs(UnmanagedType.LPWStr)] string Texto(); }
    [ComImport, Guid("9adbe429-f36d-432b-9ddc-f8881fbd76e3"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IVaiNavegar { void Invoke(IPagina p, IVaiNavegarArgs a); }
    [ComImport, Guid("5b495469-e119-438a-9b18-7604f25f2e49"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IVaiNavegarArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Uri(); int DaPessoa(); int Redirecionado(); IntPtr Cabecalhos(); int GetCancela(); void Cancela(int v); }
    [ComImport, Guid("d4c185fe-c81c-4989-97af-2d3fa7ab5651"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IJanelaNova { void Invoke(IPagina p, IJanelaNovaArgs a); }
    [ComImport, Guid("34acb11c-fc37-4418-9132-f9c21d1eafb9"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IJanelaNovaArgs { [return: MarshalAs(UnmanagedType.LPWStr)] string Uri(); void PoeJanela(IPagina p); IPagina Janela(); void Tratei(int v); }
    [ComImport, Guid("79e0aea4-990b-42d9-aa1d-0fcc2e5bc7f1"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ICaiu { void Invoke(IPagina p, ICaiuArgs a); }
    [ComImport, Guid("8155a9a4-1474-4a86-8cae-151b0fa6b8ca"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface ICaiuArgs { int Tipo(); }

    [ComImport, Guid("b96d755e-0319-4e92-a296-23436f46a1fc"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAmbiente { void CriaControle(IntPtr janela, IControlePronto p); }
    [ComImport, Guid("4d00c0d1-9434-4eb6-8078-8697a560334f"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IControle
    {
        int GetVisivel(); void Visivel(int v); Caixa GetLugar(); void Lugar(Caixa c); double GetZoom(); void Zoom(double z); void _a(IntPtr h, out Ficha f); void _b(Ficha f); void LugarEZoom(Caixa c, double z); void Foco(int motivo);
        void _c(IntPtr h, out Ficha f); void _d(Ficha f); void _e(IntPtr h, out Ficha f); void _f(Ficha f); void _g(IntPtr h, out Ficha f); void _h(Ficha f); void _i(IntPtr h, out Ficha f); void _j(Ficha f);
        IntPtr GetMae(); void Mae(IntPtr h); void MaeMexeu(); void Fecha(); IPagina Pagina();
    }
    [ComImport, Guid("76eceacb-0462-4d94-ac83-423a6793775e"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPagina
    {
        IAjustes Ajustes(); [return: MarshalAs(UnmanagedType.LPWStr)] string Endereco(); void Vai([MarshalAs(UnmanagedType.LPWStr)] string uri); void VaiTexto([MarshalAs(UnmanagedType.LPWStr)] string html);
        void AoNavegar(IVaiNavegar h, out Ficha f); void _a(Ficha f); void _b(IntPtr h, out Ficha f); void _c(Ficha f); void _d(IntPtr h, out Ficha f); void _e(Ficha f); void _f(IntPtr h, out Ficha f); void _g(Ficha f); void _h(IntPtr h, out Ficha f); void _i(Ficha f);
        void AoNavegarQuadro(IVaiNavegar h, out Ficha f); void _j(Ficha f); void _k(IntPtr h, out Ficha f); void _l(Ficha f); void _m(IntPtr h, out Ficha f); void _n(Ficha f); void _o(IntPtr h, out Ficha f); void _p(Ficha f);
        void AoCair(ICaiu h, out Ficha f); void _q(Ficha f); void _r(IntPtr js, IntPtr h); void _s(IntPtr id); void _t(IntPtr js, IntPtr h); void _u(int formato, IntPtr s, IntPtr h); void Recarrega(); void _v(IntPtr json);
        void Fala([MarshalAs(UnmanagedType.LPWStr)] string t); void AoFalar(IRecado h, out Ficha f); void _w(Ficha f); void _x(IntPtr m, IntPtr p, IntPtr h); uint Processo(); int _y(); int _z(); void _1(); void _2(); IntPtr _3(IntPtr n); void _4();
        void AoAbrirJanela(IJanelaNova h, out Ficha f);
    }
    // Ajustes3 herda de Ajustes2 e Ajustes: no contrato, os métodos de todos vêm em fila
    [ComImport, Guid("e562e4f0-d7fa-43ac-8d71-c05150499f00"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] public interface IAjustes { }
    [ComImport, Guid("fdb5ab74-af33-4854-84f0-0a631deb5eba"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IAjustes3
    {
        int _a(); void Script(int v); int _b(); void Recados(int v); int _c(); void Dialogos(int v); int _d(); void BarraDeStatus(int v); int _e(); void DevTools(int v); int _f(); void MenuDoNavegador(int v); int _g(); void Objetos(int v); int _h(); void ZoomNaRoda(int v); int _i(); void PaginaDeErro(int v);
        IntPtr _j(); void _k(IntPtr ua); int _l(); void AtalhosDoNavegador(int v);
    }

    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Cria([MarshalAs(UnmanagedType.I1)] bool confere, int tipo, [MarshalAs(UnmanagedType.LPWStr)] string perfil, IntPtr opcoes, IAmbientePronto pronto);
    [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryEx(string f, IntPtr z, uint modo);
    [DllImport("kernel32", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr m, string n);

    /// A pasta da versão instalada do WebView2 (null: este PC não tem).
    static string Motor()
    {
        string arq = Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE") ?? "AMD64"; arq = arq == "ARM64" ? "arm64" : IntPtr.Size == 8 ? "x64" : "x86"; const string ID = @"Microsoft\EdgeUpdate\ClientState\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";
        foreach (var k in new[] { RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry32), RegistryKey.OpenBaseKey(RegistryHive.CurrentUser, RegistryView.Default) })
            using (k) using (var c = k.OpenSubKey(@"SOFTWARE\" + ID))
            {
                var p = c == null ? null : c.GetValue("EBWebView") as string; if (string.IsNullOrEmpty(p)) continue;
                p = Path.Combine(p, @"EBWebView\" + arq + @"\EmbeddedBrowserWebView.dll"); if (File.Exists(p)) return p;
            }
        return null;
    }
    public static bool Tem() { return Environment.GetEnvironmentVariable("JARVIS_SEM_WEBVIEW") == null && Motor() != null; }  // a variável é só pros testes
    public static void Ambiente(string perfil, IAmbientePronto pronto)
    {
        var m = LoadLibraryEx(Motor(), IntPtr.Zero, 0x1100); if (m == IntPtr.Zero) throw new System.ComponentModel.Win32Exception();
        var f = GetProcAddress(m, "CreateWebViewEnvironmentWithOptionsInternal"); if (f == IntPtr.Zero) throw new EntryPointNotFoundException("WebView2");
        Marshal.ThrowExceptionForHR(((Cria)Marshal.GetDelegateForFunctionPointer(f, typeof(Cria)))(true, 0, perfil, IntPtr.Zero, pronto));
    }
}

class JanelaChat : Form, WV.IAmbientePronto, WV.IControlePronto, WV.IRecado, WV.IVaiNavegar, WV.IJanelaNova, WV.ICaiu
{
    [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32")] static extern bool ReleaseCapture();
    [DllImport("user32")] static extern short GetAsyncKeyState(int k);
    [DllImport("user32")] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, IntPtr l);
    [DllImport("user32")] static extern int GetSystemMetrics(int i);
    [DllImport("user32")] static extern bool SetWindowPos(IntPtr h, IntPtr d, int x, int y, int cx, int cy, uint f);
    [DllImport("dwmapi")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);
    [DllImport("shell32", CharSet = CharSet.Unicode)] static extern int SetCurrentProcessExplicitAppUserModelID(string id);
    public static int Saida = 0;
    readonly string endereco, raiz, pasta; WV.IControle controle; WV.IPagina pagina; bool falou;

    JanelaChat(string endereco, string pasta)
    {
        this.endereco = endereco; this.pasta = pasta; raiz = new Uri(endereco).GetLeftPart(UriPartial.Authority) + "/";
        Text = "Chat do Jarvis"; BackColor = Cor.Fundo; AutoScaleMode = AutoScaleMode.None; FormBorderStyle = FormBorderStyle.Sizable; StartPosition = FormStartPosition.Manual;
        using (var i = typeof(JanelaChat).Assembly.GetManifestResourceStream("Jarvis.ico")) if (i != null) Icon = new Icon(i);
        float k; using (var g = CreateGraphics()) k = g.DpiX / 96f; MinimumSize = new Size((int)(420 * k), (int)(420 * k));
        Acha(k); Shown += (s, e) => { SetForegroundWindow(Handle); try { WV.Ambiente(Path.Combine(pasta, "janela_wv"), this); } catch (Exception x) { Falhou(x); } };
    }
    void Falhou(Exception e) { N.Log("janela do chat: " + e.GetType().Name + " " + e.Message); Saida = 3; Close(); }

    // ---------- lugar e tamanho: no meio da tela na primeira vez, e depois onde a pessoa deixou ----------
    string Guardado_ { get { return Path.Combine(pasta, "janela.txt"); } }
    void Acha(float k)
    {
        var t = Screen.FromPoint(Cursor.Position).WorkingArea; int w = Math.Min((int)(1320 * k), t.Width * 92 / 100), h = Math.Min((int)(880 * k), t.Height * 92 / 100); Bounds = new Rectangle(t.X + (t.Width - w) / 2, t.Y + (t.Height - h) / 2, w, h);
        try
        {
            var n = File.ReadAllText(Guardado_).Split(' ').Select(int.Parse).ToArray(); var r = new Rectangle(n[0], n[1], n[2], n[3]); var barra = new Rectangle(r.X + 40, r.Y, Math.Max(1, r.Width - 80), 40);
            if (r.Width >= MinimumSize.Width && r.Height >= MinimumSize.Height && Screen.AllScreens.Any(s => { var i = Rectangle.Intersect(s.WorkingArea, barra); return i.Width > 120 && i.Height > 20; })) { Bounds = r; if (n[4] == 1) WindowState = FormWindowState.Maximized; }
        }
        catch (Exception) { }  // primeira vez, ou arquivo torto: fica no meio
    }
    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        base.OnFormClosing(e); if (e.Cancel) return;
        try { var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds; if (Saida == 0) File.WriteAllText(Guardado_, string.Join(" ", new[] { r.X, r.Y, r.Width, r.Height, WindowState == FormWindowState.Maximized ? 1 : 0 })); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        try { if (controle != null) controle.Fecha(); } catch (COMException) { } controle = null; pagina = null;
    }

    // ---------- o quadro ----------
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e); int escuro = 1, borda = 0x2c2626, canto = 2;  // cor no formato BGR: a borda fina na cor das linhas do chat, e não na cor de destaque do Windows
        DwmSetWindowAttribute(Handle, 20, ref escuro, 4); DwmSetWindowAttribute(Handle, 34, ref borda, 4); DwmSetWindowAttribute(Handle, 33, ref canto, 4);
        SetWindowPos(Handle, IntPtr.Zero, 0, 0, 0, 0, 0x37);  // refaz a moldura já sem a barra
    }
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x83 && m.WParam != IntPtr.Zero)  // WM_NCCALCSIZE: a página começa no topo da janela; dos lados e embaixo o Windows guarda a faixa invisível de redimensionar
        {
            int topo = Marshal.ReadInt32(m.LParam, 4); DefWndProc(ref m); bool max = (GetWindowLong(Handle, -16) & 0x01000000) != 0;
            Marshal.WriteInt32(m.LParam, 4, topo + (max ? GetSystemMetrics(33) + GetSystemMetrics(92) : 0)); return;
        }
        if (m.Msg == 0x2E0) { var r = (WV.Caixa)Marshal.PtrToStructure(m.LParam, typeof(WV.Caixa)); SetWindowPos(Handle, IntPtr.Zero, r.l, r.t, r.r - r.l, r.b - r.t, 0x14); m.Result = IntPtr.Zero; return; }  // foi pra um monitor com outra escala
        if (m.Msg == 0x47)  // o WinForms refaz a conta com a barra que não existe mais: sem isto a janela crescia 31 pontos a cada vez que voltava de maximizada
        {
            WV.Caixa antes, depois; GetWindowRect(Handle, out antes); base.WndProc(ref m); if (IsDisposed || !IsHandleCreated) return; GetWindowRect(Handle, out depois);
            if ((GetWindowLong(Handle, -16) & 0x21000000) == 0 && (antes.r - antes.l != depois.r - depois.l || antes.b - antes.t != depois.b - depois.t)) SetWindowPos(Handle, IntPtr.Zero, antes.l, antes.t, antes.r - antes.l, antes.b - antes.t, 0x14);
            return;
        }
        base.WndProc(ref m);
        if (m.Msg == 3 && controle != null) try { controle.MaeMexeu(); } catch (COMException) { }
    }
    [DllImport("user32")] static extern bool GetWindowRect(IntPtr h, out WV.Caixa r);
    [DllImport("user32")] static extern int GetWindowLong(IntPtr h, int i);
    protected override void OnResize(EventArgs e) { base.OnResize(e); Encaixa(); Conta(); }
    protected override void OnActivated(EventArgs e) { base.OnActivated(e); if (controle != null) try { controle.Foco(0); } catch (COMException) { } catch (ArgumentException) { } }
    void Encaixa()
    {
        if (controle == null) return; bool fora = WindowState == FormWindowState.Minimized; var c = ClientRectangle;
        try { controle.Visivel(fora ? 0 : 1); if (!fora) controle.Lugar(new WV.Caixa { l = 0, t = 0, r = c.Width, b = c.Height }); } catch (COMException) { }
    }
    void Conta() { if (pagina != null && falou && WindowState != FormWindowState.Minimized) try { pagina.Fala(WindowState == FormWindowState.Maximized ? "grande" : "normal"); } catch (COMException) { } }
    void Puxa(int parte) { if (GetAsyncKeyState(1) >= 0 && GetAsyncKeyState(2) >= 0) return; ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)parte, IntPtr.Zero); }  // já soltou o botão: não gruda a janela no mouse

    // ---------- a página ----------
    void WV.IAmbientePronto.Invoke(int erro, WV.IAmbiente a) { if (IsDisposed) return; if (erro < 0 || a == null) { Falhou(new COMException("ambiente", erro)); return; } try { a.CriaControle(Handle, this); } catch (Exception x) { Falhou(x); } }
    void WV.IControlePronto.Invoke(int erro, WV.IControle c)
    {
        if (IsDisposed) return; if (erro < 0 || c == null) { Falhou(new COMException("controle", erro)); return; }
        try
        {
            controle = c; pagina = c.Pagina(); var a = (WV.IAjustes3)pagina.Ajustes(); bool teste = Environment.GetEnvironmentVariable("JARVIS_CHAT_TESTE") == "1";
            a.MenuDoNavegador(0); a.AtalhosDoNavegador(0); a.BarraDeStatus(0); a.Objetos(0); a.DevTools(teste ? 1 : 0);
            WV.Ficha f; pagina.AoNavegar(this, out f); pagina.AoNavegarQuadro(this, out f); pagina.AoAbrirJanela(this, out f); pagina.AoFalar(this, out f); pagina.AoCair(this, out f); Encaixa(); pagina.Vai(endereco); c.Foco(0);
        }
        catch (Exception x) { Falhou(x); }
    }
    void WV.IVaiNavegar.Invoke(WV.IPagina p, WV.IVaiNavegarArgs a) { if (!a.Uri().StartsWith(raiz, StringComparison.Ordinal)) a.Cancela(1); }  // esta janela só abre o chat
    void WV.IJanelaNova.Invoke(WV.IPagina p, WV.IJanelaNovaArgs a) { a.Tratei(1); }
    void WV.ICaiu.Invoke(WV.IPagina p, WV.ICaiuArgs a) { int t = a.Tipo(); N.Log("janela do chat: caiu " + t); BeginInvoke((Action)(() => { if (t == 0) Close(); else if (t == 1 && pagina != null) try { pagina.Recarrega(); } catch (COMException) { } })); }
    void WV.IRecado.Invoke(WV.IPagina p, WV.IRecadoArgs a)
    {
        string t; try { if (!a.Origem().StartsWith(raiz, StringComparison.Ordinal)) return; t = a.Texto(); } catch (ArgumentException) { return; }
        BeginInvoke((Action)(() =>
        {
            if (t == "oi") { falou = true; Conta(); }
            else if (t == "minimiza") WindowState = FormWindowState.Minimized; else if (t == "maximiza") WindowState = WindowState == FormWindowState.Maximized ? FormWindowState.Normal : FormWindowState.Maximized; else if (t == "fecha") Close();
            else if (t == "arrasta") Puxa(2); else if (WindowState == FormWindowState.Normal && (t == "topo" || t == "topo-esq" || t == "topo-dir")) Puxa(t == "topo" ? 12 : t == "topo-esq" ? 13 : 14);
        }));
    }

    /// Quem abre é o Jarvis, com um convite de uso único na variável JARVIS_CHAT (não aparece na lista de tarefas). Uma janela por vez.
    public static int Abre()
    {
        var fora = Environment.GetEnvironmentVariable("JARVIS_CHAT") ?? ""; var pasta = Environment.GetEnvironmentVariable("JARVIS_CHAT_PASTA") ?? ""; Environment.SetEnvironmentVariable("JARVIS_CHAT", null); Uri u;
        if (!Uri.TryCreate(fora, UriKind.Absolute, out u) || u.Scheme != "http" || u.Host != "127.0.0.1" || !Directory.Exists(pasta)) return 2;
        if (!WV.Tem()) return 3;
        bool nova; using (new Mutex(true, "Local\\JarvisChatJanela" + (uint)pasta.ToLowerInvariant().GetHashCode(), out nova))
        {
            if (!nova) return 0;
            try { SetCurrentProcessExplicitAppUserModelID("Jarvis.Chat"); } catch (EntryPointNotFoundException) { }
            Environment.SetEnvironmentVariable("WEBVIEW2_DEFAULT_BACKGROUND_COLOR", "0xFF0B0B0D");  // sem clarão branco ao abrir
            Application.Run(new JanelaChat(fora, pasta)); return Saida;
        }
    }
}
