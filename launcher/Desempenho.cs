// Página Desempenho: o que o Jarvis está usando do PC, ao vivo (processador, memórias, placa, disco, energia, armazenamento).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Management;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

/// Uma parte do Jarvis (núcleo, voz na placa, IA local) e o que ela usa agora.
class Parte
{
    public string Nome; public double Cpu, Gpu; public long Ram, Reservada, VramDed, VramComp, Le, Grava; public int Proc, Threads, Handles;
}

class Amostra
{
    public Parte[] Partes; public Parte Total = new Parte();
    public DateTime? Inicio; public string Prioridade = "";
    public bool Nvidia; public double PlacaW, PlacaWTotal, PlacaUsoTotal; public long PlacaTotal;
    public double LeBps, GravaBps, PcCpu; public long RamLivre;  // do PC inteiro, pros avisos
}

/// Mede os processos do Jarvis: o Python do runtime (núcleo e voz na placa) e o servidor de IA (Ollama/llama-server),
/// com os filhos de cada um. Processador e disco por diferença entre duas leituras; placa pelos contadores do Windows
/// (os mesmos do Gerenciador de Tarefas); potência da placa pela NVIDIA (NVML). Só lê: não muda nada em processo nenhum.
class Medidor
{
    static readonly string[] NOMES = { "Jarvis (ouvido, regras, voz leve)", "Voz na placa", "IA local (Ollama)", "Chat" };
    readonly Dictionary<int, TimeSpan> cpuAntes = new Dictionary<int, TimeSpan>();
    readonly Dictionary<int, ulong[]> ioAntes = new Dictionary<int, ulong[]>();
    Dictionary<string, CounterSample> gpuAntes = new Dictionary<string, CounterSample>();
    DateTime quando = DateTime.MinValue;

    [StructLayout(LayoutKind.Sequential)] struct IO_COUNTERS { public ulong LeOps, GravaOps, OutrasOps, Le, Grava, Outras; }
    [DllImport("kernel32.dll")] static extern bool GetProcessIoCounters(IntPtr h, out IO_COUNTERS c);
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint acesso, bool herda, int pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    [StructLayout(LayoutKind.Sequential)] struct NvUso { public uint gpu, memoria; }
    [StructLayout(LayoutKind.Sequential)] struct NvMem { public ulong total, livre, usada; }
    [DllImport("nvml.dll")] static extern int nvmlInit_v2();
    [DllImport("nvml.dll")] static extern int nvmlDeviceGetHandleByIndex_v2(uint i, out IntPtr d);
    [DllImport("nvml.dll")] static extern int nvmlDeviceGetPowerUsage(IntPtr d, out uint mw);
    [DllImport("nvml.dll")] static extern int nvmlDeviceGetUtilizationRates(IntPtr d, out NvUso u);
    [DllImport("nvml.dll")] static extern int nvmlDeviceGetMemoryInfo(IntPtr d, out NvMem m);
    static IntPtr nv = IntPtr.Zero; static bool nvTentou;
    [StructLayout(LayoutKind.Sequential)] struct MemPc { public uint tam, carga; public ulong total, livre, totalPag, livrePag, totalVirt, livreVirt, ext; }
    [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref MemPc m);
    [DllImport("kernel32.dll")] static extern bool GetSystemTimes(out long ocioso, out long nucleo, out long usuario);
    long ocAntes, totAntes; readonly Queue<double> pcs = new Queue<double>();
    /// Processador do PC inteiro (média das últimas 3 leituras, pra não piscar o aviso) e a RAM livre.
    void LePc(Amostra a)
    {
        var m = new MemPc { tam = (uint)Marshal.SizeOf(typeof(MemPc)) }; if (GlobalMemoryStatusEx(ref m)) a.RamLivre = (long)m.livre;
        long o, k, u; if (!GetSystemTimes(out o, out k, out u)) return; long tot = k + u;  // o tempo de núcleo já inclui o ocioso
        if (totAntes > 0 && tot > totAntes) { pcs.Enqueue(Math.Max(0, 100.0 * (1 - (double)(o - ocAntes) / (tot - totAntes)))); if (pcs.Count > 3) pcs.Dequeue(); }
        ocAntes = o; totAntes = tot; a.PcCpu = pcs.Count > 0 ? pcs.Average() : 0;
    }

    static int QualParte(string nome, string cmd)
    {
        nome = nome.ToLowerInvariant();
        if (nome.StartsWith("ollama") || nome.StartsWith("llama-server")) return 2;
        if ((nome == "jarvis-launcher.exe" && Regex.IsMatch(cmd, @"/(chat|rapido)\b", RegexOptions.IgnoreCase)) || (nome == "msedge.exe" && cmd.IndexOf("--app=http://127.0.0.1", StringComparison.OrdinalIgnoreCase) >= 0)) return 3;
        if (!nome.StartsWith("python")) return -1;
        return cmd.IndexOf("voz_placa", StringComparison.OrdinalIgnoreCase) >= 0 ? 1 : 0;
    }

    /// pid -> parte (0 núcleo, 1 voz na placa, 2 IA, 3 chat). Quem nasce da IA ou do chat segue o pai. Programa que o
    /// Jarvis só abriu (Spotify, navegador, jogo) fica de fora: a memória é dele. Mesma regra do vigia.py.
    public static Dictionary<int, int> Processos(out int raiz)
    {
        var r = new Dictionary<int, int>(); raiz = 0;
        var filhos = new Dictionary<int, List<int>>(); var pais = new Dictionary<int, int>(); var info = new Dictionary<int, string[]>();
        using (var q = new ManagementObjectSearcher("SELECT ProcessId, ParentProcessId, Name, ExecutablePath, CommandLine FROM Win32_Process"))
            foreach (ManagementObject o in q.Get())
            {
                int pid = Convert.ToInt32(o["ProcessId"]), pai = Convert.ToInt32(o["ParentProcessId"]);
                pais[pid] = pai; info[pid] = new[] { Convert.ToString(o["Name"] ?? ""), Convert.ToString(o["ExecutablePath"] ?? ""), Convert.ToString(o["CommandLine"] ?? "") };
                List<int> l; if (!filhos.TryGetValue(pai, out l)) filhos[pai] = l = new List<int>(); l.Add(pid);
            }
        var fila = new Queue<int>();
        foreach (var kv in info)
        {
            string nome = kv.Value[0].ToLowerInvariant(), exe = kv.Value[1], cmd = kv.Value[2];
            bool py = nome == "python.exe" || nome == "pythonw.exe";
            bool doJarvis = py && (exe.StartsWith(N.Runtime, StringComparison.OrdinalIgnoreCase) || cmd.IndexOf(N.App, StringComparison.OrdinalIgnoreCase) >= 0);
            string[] pai; if (nome == "msedgewebview2.exe" && info.TryGetValue(pais[kv.Key], out pai) && pai[0].Equals("Jarvis-Launcher.exe", StringComparison.OrdinalIgnoreCase)) { r[kv.Key] = 3; fila.Enqueue(kv.Key); continue; }  // o chat é uma página desta janela
            bool ia = nome == "ollama.exe" || nome == "llama-server.exe";
            if (!doJarvis && !ia) continue;
            r[kv.Key] = QualParte(nome, cmd); fila.Enqueue(kv.Key);
            if (doJarvis && cmd.IndexOf("jarvis.py", StringComparison.OrdinalIgnoreCase) >= 0) raiz = kv.Key;
        }
        while (fila.Count > 0)
        {
            int p = fila.Dequeue(); List<int> l; if (!filhos.TryGetValue(p, out l)) continue;
            foreach (var f in l) if (!r.ContainsKey(f)) { var i = info[f]; int q = r[p] >= 2 ? r[p] : QualParte(i[0], i[2]); if (q < 0) continue; r[f] = q; fila.Enqueue(f); }
        }
        return r;
    }

    static int PidDaInstancia(string inst)
    {
        if (!inst.StartsWith("pid_")) return -1; int f = inst.IndexOf('_', 4); int p;
        return f > 4 && int.TryParse(inst.Substring(4, f - 4), out p) ? p : -1;
    }

    public Amostra Ler()
    {
        var a = new Amostra { Partes = NOMES.Select(n => new Parte { Nome = n }).ToArray() };
        var agora = DateTime.UtcNow; double dt = quando == DateTime.MinValue ? 0 : (agora - quando).TotalSeconds; quando = agora;
        int raiz; var pids = Processos(out raiz);
        var cpuNovo = new Dictionary<int, TimeSpan>(); var ioNovo = new Dictionary<int, ulong[]>();
        foreach (var kv in pids)
        {
            var parte = a.Partes[kv.Value];
            try
            {
                using (var p = Process.GetProcessById(kv.Key))
                {
                    parte.Proc++; parte.Ram += p.WorkingSet64; parte.Reservada += p.PrivateMemorySize64; parte.Threads += p.Threads.Count; parte.Handles += p.HandleCount;
                    try
                    {
                        var t = p.TotalProcessorTime; cpuNovo[kv.Key] = t; TimeSpan v;
                        if (dt > 0 && cpuAntes.TryGetValue(kv.Key, out v)) parte.Cpu += Math.Max(0, (t - v).TotalSeconds) / dt / Environment.ProcessorCount * 100;
                    }
                    catch { }
                    if (kv.Key == raiz) { try { a.Inicio = p.StartTime; a.Prioridade = Prioridade(p.PriorityClass); } catch { } }
                }
                var h = OpenProcess(0x1000, false, kv.Key);
                if (h != IntPtr.Zero)
                {
                    IO_COUNTERS c; if (GetProcessIoCounters(h, out c)) { ioNovo[kv.Key] = new[] { c.Le, c.Grava }; ulong[] v;
                        if (dt > 0 && ioAntes.TryGetValue(kv.Key, out v)) { parte.Le += (long)(c.Le - Math.Min(c.Le, v[0])); parte.Grava += (long)(c.Grava - Math.Min(c.Grava, v[1])); } }
                    CloseHandle(h);
                }
            }
            catch { }
        }
        cpuAntes.Clear(); foreach (var kv in cpuNovo) cpuAntes[kv.Key] = kv.Value;
        ioAntes.Clear(); foreach (var kv in ioNovo) ioAntes[kv.Key] = kv.Value;
        LerPlaca(a, pids);
        foreach (var p in a.Partes)
        {
            p.Cpu = Math.Min(100, p.Cpu); p.Gpu = Math.Min(100, p.Gpu);
            var T = a.Total; T.Cpu += p.Cpu; T.Gpu += p.Gpu; T.Ram += p.Ram; T.Reservada += p.Reservada; T.VramDed += p.VramDed; T.VramComp += p.VramComp;
            T.Proc += p.Proc; T.Threads += p.Threads; T.Handles += p.Handles; T.Le += p.Le; T.Grava += p.Grava;
        }
        a.Total.Cpu = Math.Min(100, a.Total.Cpu); a.Total.Gpu = Math.Min(100, a.Total.Gpu);
        if (dt > 0) { a.LeBps = a.Total.Le / dt; a.GravaBps = a.Total.Grava / dt; }
        LerPotencia(a);
        LePc(a); return a;
    }

    static string Prioridade(ProcessPriorityClass c)
    {
        switch (c)
        {
            case ProcessPriorityClass.Idle: return "baixa";
            case ProcessPriorityClass.BelowNormal: return "abaixo do normal";
            case ProcessPriorityClass.Normal: return "normal";
            case ProcessPriorityClass.AboveNormal: return "acima do normal";
            default: return "alta";
        }
    }

    /// Uso da placa por processo: maior motor (3D, Compute, cópia...) de cada processo, como o Gerenciador de Tarefas.
    void LerPlaca(Amostra a, Dictionary<int, int> pids)
    {
        try
        {
            var dados = new PerformanceCounterCategory("GPU Engine").ReadCategory()["Utilization Percentage"];
            var novo = new Dictionary<string, CounterSample>(); var maior = new Dictionary<int, double>();
            if (dados != null)
                foreach (InstanceData d in dados.Values)
                {
                    int pid = PidDaInstancia(d.InstanceName); if (pid < 0 || !pids.ContainsKey(pid)) continue;
                    novo[d.InstanceName] = d.Sample; CounterSample v;
                    if (!gpuAntes.TryGetValue(d.InstanceName, out v)) continue;
                    double u = CounterSample.Calculate(v, d.Sample); double m; maior.TryGetValue(pid, out m); maior[pid] = Math.Max(m, u);
                }
            gpuAntes = novo;
            foreach (var kv in maior) a.Partes[pids[kv.Key]].Gpu += kv.Value;
        }
        catch { }
        try
        {
            var cat = new PerformanceCounterCategory("GPU Process Memory").ReadCategory();
            foreach (var nome in new[] { "Dedicated Usage", "Shared Usage" })
            {
                var dados = cat[nome]; if (dados == null) continue;
                foreach (InstanceData d in dados.Values)
                {
                    int pid = PidDaInstancia(d.InstanceName); if (pid < 0 || !pids.ContainsKey(pid)) continue;
                    var p = a.Partes[pids[pid]]; if (nome == "Dedicated Usage") p.VramDed += d.RawValue; else p.VramComp += d.RawValue;
                }
            }
        }
        catch { }
    }

    /// Potência da placa NVIDIA (medida) e a fatia do Jarvis: a parte do uso da placa que é dele.
    static void LerPotencia(Amostra a)
    {
        try
        {
            if (!nvTentou) { nvTentou = true; IntPtr d; if (nvmlInit_v2() == 0 && nvmlDeviceGetHandleByIndex_v2(0, out d) == 0) nv = d; }
            if (nv == IntPtr.Zero) return;
            uint mw; NvUso u; NvMem m;
            if (nvmlDeviceGetPowerUsage(nv, out mw) != 0) return;
            a.Nvidia = true; a.PlacaWTotal = mw / 1000.0;
            if (nvmlDeviceGetUtilizationRates(nv, out u) == 0) a.PlacaUsoTotal = u.gpu;
            if (nvmlDeviceGetMemoryInfo(nv, out m) == 0) a.PlacaTotal = (long)m.total;
            double base_ = Math.Max(Math.Max(a.PlacaUsoTotal, a.Total.Gpu), 1);
            a.PlacaW = a.Total.Gpu <= 0.05 ? 0 : a.PlacaWTotal * Math.Min(1, a.Total.Gpu / base_);
        }
        catch { nv = IntPtr.Zero; }
    }

    // ---------- armazenamento ----------

    /// Tamanho de uma pasta, sem seguir atalhos de pasta (junções): nada é contado duas vezes.
    public static long Tamanho(string dir)
    {
        long t = 0; var pilha = new Stack<DirectoryInfo>();
        try { if (Directory.Exists(dir)) pilha.Push(new DirectoryInfo(dir)); } catch { }
        while (pilha.Count > 0)
        {
            var d = pilha.Pop();
            try { foreach (var f in d.EnumerateFiles()) try { t += f.Length; } catch { } } catch { }
            try { foreach (var s in d.EnumerateDirectories()) if ((s.Attributes & FileAttributes.ReparsePoint) == 0) pilha.Push(s); } catch { }
        }
        return t;
    }

    /// Bytes do modelo de IA que o Jarvis usa (as camadas listadas no manifesto do Ollama).
    public static long TamanhoIA(string modelo)
    {
        try
        {
            var raiz = Environment.GetEnvironmentVariable("OLLAMA_MODELS");
            if (string.IsNullOrEmpty(raiz)) raiz = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".ollama", "models");
            var partes = modelo.Split(':'); var arq = Path.Combine(raiz, "manifests", "registry.ollama.ai", partes[0].Contains("/") ? partes[0].Replace('/', Path.DirectorySeparatorChar) : Path.Combine("library", partes[0]), partes.Length > 1 ? partes[1] : "latest");
            if (!File.Exists(arq)) return 0;
            var js = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(arq)); long t = 0;
            var lista = new List<object>(); object cfg;
            if (js.TryGetValue("config", out cfg) && cfg != null) lista.Add(cfg);
            object camadas; if (js.TryGetValue("layers", out camadas) && camadas is System.Collections.IEnumerable) foreach (var c in (System.Collections.IEnumerable)camadas) lista.Add(c);
            foreach (var c in lista) { var d = c as Dictionary<string, object>; object s; if (d != null && d.TryGetValue("size", out s)) t += Convert.ToInt64(s); }
            return t;
        }
        catch { return 0; }
    }

    // ---------- texto ----------

    static readonly CultureInfo BR = new CultureInfo("pt-BR");
    public static string Bytes(double b)
    {
        if (b < 1024 * 1024) return (b / 1024).ToString("0", BR) + " KB";
        if (b < 1024.0 * 1024 * 1024) return (b / 1024 / 1024).ToString("0", BR) + " MB";
        return (b / 1024 / 1024 / 1024).ToString(b < 10.0 * 1024 * 1024 * 1024 ? "0.0" : "0", BR) + " GB";
    }
    public static string Taxa(double bps) { return bps < 1024 ? "0 KB/s" : Bytes(bps) + "/s"; }
    public static string Pct(double p) { return p.ToString(p < 10 ? "0.0" : "0", BR) + "%"; }
    public static string Watts(double w) { return w.ToString(w < 10 ? "0.0" : "0", BR) + " W"; }
}

/// Linha do tempo pequena (últimos ~90 s): linha de 2 px com área clara embaixo.
class Grafico : Control
{
    readonly List<double> v = new List<double>(); public int Max = 60; public double Teto = 100; public bool AutoTeto; public Color Tinta = Cor.Ciano;
    public Grafico() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true); }
    public void Poe(double x) { v.Add(Math.Max(0, x)); if (v.Count > Max) v.RemoveAt(0); Invalidate(); }
    public void Limpa() { v.Clear(); Invalidate(); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; Desenho.Suave(g); g.Clear(Parent.BackColor);
        float w = Width - 1, h = Height - 2;
        using (var l = new Pen(Cor.Linha)) g.DrawLine(l, 0, h + 1, w, h + 1);
        if (v.Count < 2) return;
        double teto = AutoTeto ? Math.Max(v.Max() * 1.25, 1e-9) : Teto;
        var pts = new PointF[v.Count];
        for (int i = 0; i < v.Count; i++) pts[i] = new PointF((i + Max - v.Count) * w / (Max - 1), (float)(h - (h - 2) * Math.Min(1, v[i] / teto)) + 1);
        using (var area = new GraphicsPath())
        {
            area.AddLines(pts); area.AddLine(pts[pts.Length - 1].X, h + 1, pts[0].X, h + 1); area.CloseFigure();
            using (var b = new SolidBrush(Color.FromArgb(38, Tinta))) g.FillPath(b, area);
        }
        using (var p = new Pen(Tinta, 2f) { LineJoin = LineJoin.Round }) g.DrawLines(p, pts);
    }
}

partial class Janela
{
    Panel pDes; readonly System.Windows.Forms.Timer tDes = new System.Windows.Forms.Timer { Interval = 1500 };
    readonly Medidor medidor = new Medidor(); bool medindo; DateTime armazenamentoEm = DateTime.MinValue;
    Label[] dValor = new Label[4], dSub = new Label[4]; Grafico[] dGraf = new Grafico[4];
    Label[] memVal = new Label[6], armVal = new Label[6], armNome = new Label[6]; Label armTotal, dRodape, dAviso;
    Label[,] parteVal = new Label[4, 4];

    void MontaDesempenho()
    {
        pDes = Pagina(); var W = pDes.Width - S(22);  // a página rola: sobra a faixa da barra
        pDes.AutoScroll = true; pDes.HandleCreated += (s, e) => TemaEscuro(pDes); if (pDes.IsHandleCreated) TemaEscuro(pDes);
        Rotulo(pDes, "Desempenho", 20, true, Cor.Texto, 0, 0, W, S(40));
        dAviso = Rotulo(pDes, "Quanto o Jarvis está usando do seu PC agora. Atualiza sozinho a cada 1,5 s.", 10, false, Cor.Sub, S(2), S(44), W, S(24));
        // quatro números grandes, cada um com a linha do tempo
        string[] tit = { "Processador", "Memória (RAM)", "Placa de vídeo", "Energia" };
        int tw = (W - S(36)) / 4, th = S(116);
        for (int i = 0; i < 4; i++)
        {
            var c = new Cartao { Location = new Point(i * (tw + S(12)), S(80)), Size = new Size(tw, th) }; pDes.Controls.Add(c);
            Rotulo(c, tit[i], 9, false, Cor.Sub, S(14), S(10), tw - S(20), S(18));
            dValor[i] = Rotulo(c, "—", 17, true, Cor.Texto, S(12), S(28), tw - S(20), S(32));
            dSub[i] = Rotulo(c, "", 8, false, Cor.Sub, S(14), S(60), tw - S(20), S(17));
            dGraf[i] = new Grafico { Location = new Point(S(12), S(82)), Size = new Size(tw - S(24), S(26)), AutoTeto = i == 1 }; c.Controls.Add(dGraf[i]);
        }
        // memórias e disco | armazenamento
        int y = S(208) + MontaAvisos(S(208), W) + S(12), cw = (W - S(12)) / 2, ch = S(200);
        var cm = new Cartao { Location = new Point(0, y), Size = new Size(cw, ch) }; pDes.Controls.Add(cm);
        Rotulo(cm, "Memória e disco", 10, true, Cor.Texto, S(14), S(12), cw - S(28), S(20));
        string[] mem = { "RAM em uso", "Memória reservada", "Memória da placa (dedicada)", "Memória da placa (compartilhada)", "Disco: lendo", "Disco: gravando" };
        for (int i = 0; i < 6; i++)
        {
            Rotulo(cm, mem[i], 9, false, Cor.Sub, S(14), S(42) + i * S(25), cw - S(130), S(20));
            memVal[i] = Rotulo(cm, "—", 9, true, Cor.Texto, cw - S(124), S(42) + i * S(25), S(110), S(20)); memVal[i].TextAlign = ContentAlignment.MiddleRight;
        }
        var ca = new Cartao { Location = new Point(cw + S(12), y), Size = new Size(cw, ch) }; pDes.Controls.Add(ca);
        Rotulo(ca, "Armazenamento", 10, true, Cor.Texto, S(14), S(12), S(140), S(20));
        armTotal = Rotulo(ca, "calculando…", 8.5f, false, Cor.Sub, S(140), S(14), cw - S(154), S(18)); armTotal.TextAlign = ContentAlignment.MiddleRight;
        for (int i = 0; i < 6; i++)
        {
            armNome[i] = Rotulo(ca, "", 9, false, Cor.Sub, S(14), S(42) + i * S(25), cw - S(130), S(20));
            armVal[i] = Rotulo(ca, "", 9, true, Cor.Texto, cw - S(124), S(42) + i * S(25), S(110), S(20)); armVal[i].TextAlign = ContentAlignment.MiddleRight;
        }
        // por parte
        y += ch + S(12);
        var cp = new Cartao { Location = new Point(0, y), Size = new Size(W, S(154)) }; pDes.Controls.Add(cp);
        string[] col = { "Processador", "RAM", "Placa", "Memória da placa" };
        int c0 = W - S(4 * 118) - S(14);
        Rotulo(cp, "Por parte", 10, true, Cor.Texto, S(14), S(12), S(200), S(20));
        for (int j = 0; j < 4; j++) { var l = Rotulo(cp, col[j], 8.5f, false, Cor.Sub, c0 + j * S(118), S(14), S(112), S(18)); l.TextAlign = ContentAlignment.MiddleRight; }
        string[] partes = { "Jarvis (ouvido, regras, voz leve)", "Voz na placa", "IA local (Ollama)", "Chat" };
        for (int i = 0; i < 4; i++)
        {
            Rotulo(cp, partes[i], 9, false, Cor.Sub, S(14), S(44) + i * S(26), c0 - S(20), S(20));
            for (int j = 0; j < 4; j++) { parteVal[i, j] = Rotulo(cp, "—", 9, true, Cor.Texto, c0 + j * S(118), S(44) + i * S(26), S(112), S(20)); parteVal[i, j].TextAlign = ContentAlignment.MiddleRight; }
        }
        dRodape = Rotulo(pDes, "", 8.5f, false, Cor.Sub, S(2), y + S(162), W, S(18));
        tDes.Tick += (s, e) => { if (pDes.Visible) Mede(); else tDes.Stop(); };
    }

    Label avAgora, avPonto, avPerde; Chave avRam;
    const string IARAM_GANHA = "Por 15 min, a próxima pergunta não espera carregar";
    static string IaRamPerde() { return "Segura uns " + (N.ModeloGrande(N.ModeloAtual()) ? "6,5" : "3,5") + " GB. Só com 8 GB livres, e sai se faltar"; }
    /// Avisos sobre a IA: o que esperar dela, com o estado deste PC agora. Devolve a altura do cartão.
    int MontaAvisos(int y, int W)
    {
        int alt = S(262), m = S(18), cw = (W - 2 * m - S(28)) / 2;
        var c = new Cartao { Location = new Point(0, y), Size = new Size(W, alt) }; pDes.Controls.Add(c);
        Rotulo(c, "Avisos sobre a IA", 11, true, Cor.Texto, m, S(14), W - 2 * m, S(22));
        avPonto = Rotulo(c, "●", 10, false, Cor.Sub, m, S(41), S(18), S(20));
        avAgora = Rotulo(c, "Vendo como está o seu PC…", 9.5f, false, Cor.Texto, m + S(18), S(42), W - 2 * m - S(18), S(38));
        string[,] av = {
            { "A primeira pergunta demora mais", "Ela precisa carregar a IA: uns 5 a 7 s num PC rápido, e pode passar de 30 com o PC no limite. As perguntas seguintes saem mais rápido." },
            { "Jogo pesado deixa a IA lenta", "Com jogo aberto (nos modos Misto e Só CPU) a IA usa o processador, e o jogo tem prioridade. Se ele usa tudo, ela espera a vez." },
            { "Comando não espera a IA", "Abrir programa, volume, música, timer e clima respondem sem ela. Só pergunta, conversa e pedido fora do comum dependem da IA." },
            { "IA pronta quando sobra RAM", "" } };
        for (int i = 0; i < 4; i++)
        {
            int x = m + (i % 2) * (cw + S(28)), yy = S(92) + (i / 2) * S(82), lg = i == 3 ? cw - S(56) : cw;
            Rotulo(c, av[i, 0], 10, true, Cor.Texto, x, yy, lg, S(20));
            if (i != 3) { var l = Rotulo(c, "", 8.5f, false, Cor.Sub, x, yy + S(22), cw, S(54)); l.Text = Encaixa(av[i, 1], l); continue; }
            avPerde = GanhaPerde(c, IARAM_GANHA, IaRamPerde(), x, yy + S(23), cw)[1];
            avRam = new Chave { Location = new Point(x + cw - S(42), yy - S(1)), Size = new Size(S(42), S(24)), AccessibleDescription = av[i, 0] }; c.Controls.Add(avRam); avRam.BringToFront();
            avRam.Click += (s, e) => { N.SalvarConfig("ia_com_ram_sobrando", !IaComRam()); avRam.Ligado = IaComRam(); };
        }
        return alt;
    }
    static bool IaComRam() { var v = N.ConfigEfetiva("ia_com_ram_sobrando"); return v == null || Convert.ToString(v).ToLower() == "true"; }

    /// O aviso do momento (texto e cor). Só leitura, separado da tela pra dar pra conferir cada caso.
    static Tuple<string, Color> AvisoAgora(bool vivo, bool iaLigada, double pc, long livre, long iaRam, long iaPlaca, bool deixa)
    {
        const long GB = 1024L * 1024 * 1024; string l = Medidor.Bytes(livre) + " de RAM livres";
        bool naRam = iaRam > GB && iaPlaca < GB, na = naRam || iaPlaca >= GB;
        if (!vivo) return Tuple.Create("O Jarvis está dormindo. Quando abrir, este aviso mostra se a IA está pronta ou se vai demorar.", Cor.Sub);
        if (!iaLigada) return Tuple.Create("A IA está desligada: o Jarvis só atende comandos. Pra ligar, abra a página IA local.", Cor.Sub);
        if (pc >= 90) return Tuple.Create("Seu processador está em " + Medidor.Pct(pc) + " agora: resposta da IA pode demorar bastante. Os comandos continuam funcionando.", Cor.Amarelo);
        if (naRam && livre < 6e9) return Tuple.Create("Só " + l + ": a IA vai sair da memória logo, e a próxima pergunta carrega ela de novo.", Cor.Amarelo);
        if (na) return Tuple.Create("A IA está pronta na memória " + (naRam ? "(" + Medidor.Bytes(iaRam) + " de RAM)" : "da placa (" + Medidor.Bytes(iaPlaca) + ")") + ": a próxima pergunta não espera carregar.", Cor.Verde);
        return Tuple.Create("A IA não está na memória: a próxima pergunta vai demorar mais, porque carrega ela primeiro. " + l + (!deixa || livre < 11.5e9 ? "." : ", dá pra manter ela pronta depois."), Cor.Ciano);
    }

    void AbreDesempenho()
    {
        avRam.Ligado = IaComRam(); avPerde.Text = IaRamPerde();
        Mostra(pDes); foreach (var g in dGraf) g.Limpa(); Mede(); tDes.Start();
        if ((DateTime.Now - armazenamentoEm).TotalSeconds > 60) MedeArmazenamento();
    }

    void Mede()
    {
        if (medindo) return; medindo = true;
        Task.Factory.StartNew(() => { try { return medidor.Ler(); } catch (Exception ex) { N.Log("desempenho: " + ex.Message); return null; } })
            .ContinueWith(t => { medindo = false; if (t.Result != null && !IsDisposed) MostraDesempenho(t.Result); }, TaskScheduler.FromCurrentSynchronizationContext());
    }

    static string Nivel(double cpu, double gpu)
    {
        double x = Math.Max(cpu, gpu * 0.6);
        return x < 1 ? "Muito baixo" : x < 5 ? "Baixo" : x < 20 ? "Moderado" : x < 50 ? "Alto" : "Muito alto";
    }

    void MostraDesempenho(Amostra a)
    {
        var T = a.Total; bool vivo = T.Proc > 0;
        var cer = Convert.ToString(N.ConfigEfetiva("cerebro")); var av = AvisoAgora(vivo, cer == "local" || cer == "claude" || (cer == "auto" && N.ModeloIAInstalado()), a.PcCpu, a.RamLivre, a.Partes[2].Ram, a.Partes[2].VramDed, IaComRam());
        var avt = Encaixa(av.Item1, avAgora); if (avAgora.Text != avt) avAgora.Text = avt; avPonto.ForeColor = av.Item2;
        dAviso.Text = vivo ? "Quanto o Jarvis está usando do seu PC agora. Atualiza sozinho a cada 1,5 s." : "O Jarvis está dormindo: não está usando nada agora. Só o armazenamento continua ocupado.";
        dValor[0].Text = Medidor.Pct(T.Cpu); dSub[0].Text = "do processador (" + Environment.ProcessorCount + " núcleos)";
        dValor[1].Text = Medidor.Bytes(T.Ram); dSub[1].Text = Medidor.Bytes(T.Reservada) + " reservada";
        dValor[2].Text = Medidor.Pct(T.Gpu);
        dSub[2].Text = "memória: " + Medidor.Bytes(T.VramDed) + (a.PlacaTotal > 0 ? " de " + Medidor.Bytes(a.PlacaTotal) : "");
        dValor[3].Text = vivo ? Nivel(T.Cpu, T.Gpu) : "Nenhum";
        dSub[3].Text = a.Nvidia ? "placa: " + Medidor.Watts(a.PlacaW) + " de " + Medidor.Watts(a.PlacaWTotal) : "como no Gerenciador de Tarefas";
        dGraf[0].Poe(T.Cpu); dGraf[1].Poe(T.Ram); dGraf[2].Poe(T.Gpu); dGraf[3].Poe(Math.Max(T.Cpu, T.Gpu * 0.6));  // mesma escala do nível (0 a 100)
        long[] m = { T.Ram, T.Reservada, T.VramDed, T.VramComp };
        for (int i = 0; i < 4; i++) memVal[i].Text = Medidor.Bytes(m[i]);
        memVal[4].Text = Medidor.Taxa(a.LeBps); memVal[5].Text = Medidor.Taxa(a.GravaBps);
        for (int i = 0; i < 4; i++)
        {
            var p = a.Partes[i]; bool tem = p.Proc > 0;
            parteVal[i, 0].Text = tem ? Medidor.Pct(p.Cpu) : "parada agora"; parteVal[i, 1].Text = tem ? Medidor.Bytes(p.Ram) : "—";
            parteVal[i, 2].Text = tem ? Medidor.Pct(p.Gpu) : "—"; parteVal[i, 3].Text = tem ? Medidor.Bytes(p.VramDed) : "—";
            parteVal[i, 0].ForeColor = tem ? Cor.Texto : Cor.Sub;
        }
        var rod = new List<string> { T.Proc + (T.Proc == 1 ? " processo" : " processos"), T.Threads + " threads", T.Handles + " identificadores" };
        if (a.Inicio.HasValue) { var d = DateTime.Now - a.Inicio.Value; rod.Add("aberto há " + (d.TotalHours >= 1 ? (int)d.TotalHours + " h " + d.Minutes + " min" : Math.Max(1, (int)d.TotalMinutes) + " min")); }
        if (a.Prioridade != "") rod.Add("prioridade " + a.Prioridade);
        dRodape.Text = vivo ? string.Join(" · ", rod) : "";
    }

    void MedeArmazenamento()
    {
        armazenamentoEm = DateTime.Now; var modelo = N.ModeloAtual();
        Task.Factory.StartNew(() =>
        {
            var vozPlaca = Path.Combine(N.Modelos, "voz_placa"); long vp = Medidor.Tamanho(vozPlaca);
            long raizSolta = 0; try { foreach (var f in new DirectoryInfo(N.Raiz).GetFiles()) raizSolta += f.Length; } catch { }
            var l = new List<KeyValuePair<string, long>>
            {
                new KeyValuePair<string, long>("Programa e launcher", Medidor.Tamanho(N.App) + raizSolta),
                new KeyValuePair<string, long>("Python embutido", Medidor.Tamanho(N.Runtime)),
                new KeyValuePair<string, long>("Ouvido e voz leve", Medidor.Tamanho(N.Modelos) - vp),
                new KeyValuePair<string, long>("Voz na placa", vp),
                new KeyValuePair<string, long>("IA " + N.NomeModelo(modelo), Medidor.TamanhoIA(modelo)),
                new KeyValuePair<string, long>("Seus dados e registros", Medidor.Tamanho(N.Dados)),
            };
            long livre = -1; string disco = ""; try { var d = new DriveInfo(Path.GetPathRoot(N.Raiz)); livre = d.AvailableFreeSpace; disco = d.Name.TrimEnd('\\'); } catch { }
            return Tuple.Create(l, livre, disco);
        }).ContinueWith(t =>
        {
            if (IsDisposed || t.Result == null) return; var l = t.Result.Item1;
            for (int i = 0; i < 6; i++) { armNome[i].Text = l[i].Key; armVal[i].Text = l[i].Value > 0 ? Medidor.Bytes(l[i].Value) : "nada"; armVal[i].ForeColor = l[i].Value > 0 ? Cor.Texto : Cor.Sub; }
            armTotal.Text = "total " + Medidor.Bytes(l.Sum(x => x.Value)) + (t.Result.Item2 >= 0 ? " · " + Medidor.Bytes(t.Result.Item2) + " livres no " + t.Result.Item3 : "");
        }, TaskScheduler.FromCurrentSynchronizationContext());
    }
}
