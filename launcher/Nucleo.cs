// Jarvis-Launcher: parte sem interface. Baixa, instala, atualiza, abre, fecha e desinstala o Jarvis.
// C# 5 (compilador do próprio Windows). Nenhum terminal aparece: todo processo roda com CreateNoWindow.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Management;
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32;

static class N
{
    public static readonly string Raiz = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_RAIZ") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Jarvis");  // a variável é só pra teste de tela
    public static string App { get { return Path.Combine(Raiz, "app"); } }
    public static string Runtime { get { return Path.Combine(Raiz, "runtime"); } }
    public static string Py { get { return Path.Combine(Runtime, "python"); } }
    public static string Dados { get { return Path.Combine(Raiz, "dados"); } }
    // "só a minha voz": a calibração grava a impressão de voz em voz_dono.novo.npz; só vale depois do "Salvar"
    public static string VozDono { get { return Path.Combine(Dados, "voz_dono.npz"); } }
    /// Já calibrou a voz alguma vez? Sem isso o Jarvis não abre: a calibração é obrigatória no primeiro uso.
    public static bool Calibrado() { return File.Exists(VozDono) || Convert.ToString(ConfigEfetiva("calibrado") ?? "").ToLower() == "true"; }
    static string VozNova { get { return Path.Combine(Dados, "voz_dono.novo.npz"); } }
    /// A voz gravada passa a valer. false = não deu (arquivo preso por antivírus, por exemplo): quem chama avisa e deixa tentar de novo.
    public static bool OficializaVozDono()
    {
        for (int i = 0; i < 10; i++)
        {
            try { if (File.Exists(VozNova)) { File.Copy(VozNova, VozDono, true); try { File.Delete(VozNova); } catch { } } return File.Exists(VozDono); }
            catch (Exception e) { Log("voz do dono: " + e.Message); System.Threading.Thread.Sleep(150); }
        }
        return false;
    }
    public static void DescartaVozNova() { try { if (File.Exists(VozNova)) File.Delete(VozNova); } catch { } }          // preservado ao desinstalar
    public static string Modelos { get { return Path.Combine(Raiz, "modelos"); } }
    public static string ExeInstalado { get { return Path.Combine(Raiz, "Jarvis-Launcher.exe"); } }
    public static string LogPath { get { return Path.Combine(Raiz, "launcher.log"); } }
    public static readonly string Base = (Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_BASE") ?? "https://github.com/ferpgshy/Jarvis").TrimEnd('/');
    const string PYTHON_EMBED = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip";
    const string GET_PIP = "https://bootstrap.pypa.io/get-pip.py";
    const string OLLAMA_SETUP = "https://ollama.com/download/OllamaSetup.exe";
    public const string MODELO_IA = "qwen3.5:4b";

    // ---------- registro ----------
    static readonly object travaLog = new object();
    public static void Log(string s)
    {
        try { lock (travaLog) { Directory.CreateDirectory(Raiz); File.AppendAllText(LogPath, DateTime.Now.ToString("dd/MM HH:mm:ss ") + s + "\r\n", Encoding.UTF8); } }
        catch { }
        if (s != null && s.StartsWith("ERRO")) System.Threading.Tasks.Task.Factory.StartNew(() => MandaErro(s, false));  // quem autorizou: o erro vira issue sozinho
    }

    // ---------- problemas que viram issue ----------
    static readonly string URL_TEL = Environment.GetEnvironmentVariable("JARVIS_TELEMETRIA_URL") ?? "https://ei-jarvis.vercel.app/api/telemetria";
    static string ArqTel { get { return Path.Combine(Dados, "telemetria.json"); } }
    public static bool PodeMandar() { return Convert.ToString(ConfigEfetiva("telemetria") ?? "").ToLower() == "true"; }
    /// O mesmo código aleatório que o Jarvis usa: só pra contar quantas pessoas tiveram o mesmo problema.
    static string IdTel()
    {
        var js = new JavaScriptSerializer(); Dictionary<string, object> d = null;
        try { if (File.Exists(ArqTel)) d = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(ArqTel, Encoding.UTF8)); } catch { }
        d = d ?? new Dictionary<string, object>(); var id = d.ContainsKey("id") ? Convert.ToString(d["id"]) : "";
        if (id.Length == 32) return id;
        id = Guid.NewGuid().ToString("N"); d["id"] = id;
        try { Directory.CreateDirectory(Dados); File.WriteAllText(ArqTel, js.Serialize(d), new UTF8Encoding(false)); } catch { }
        return id;
    }
    /// Tira o que identifica a pessoa: pasta e nome do usuário, e-mail, link e número longo (igual ao telemetria.py).
    public static string Limpa(string t, int n)
    {
        t = t ?? ""; var casa = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile); var eu = Environment.UserName;
        if (casa.Length > 3) t = Regex.Replace(t, Regex.Escape(casa), "~", RegexOptions.IgnoreCase);
        if (eu.Length >= 3) t = Regex.Replace(t, Regex.Escape(eu), "<usuario>", RegexOptions.IgnoreCase);
        t = Regex.Replace(t, @"[\w.+-]+@[\w-]+\.[\w.]+", "<email>"); t = Regex.Replace(t, @"https?://\S+|www\.\S+", "<link>"); t = Regex.Replace(t, @"\d{5,}", "<numero>");
        return t.Length > n ? t.Substring(0, n) : t;
    }
    static string Assina(string s) { using (var h = System.Security.Cryptography.SHA1.Create()) return BitConverter.ToString(h.ComputeHash(Encoding.UTF8.GetBytes(s))).Replace("-", "").ToLower().Substring(0, 10); }
    static bool Posta(Dictionary<string, object> ev)
    {
        try
        {
            var corpo = Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(new Dictionary<string, object> { { "id", IdTel() }, { "versao", Programa.VERSAO }, { "windows", Limpa(Environment.OSVersion.ToString(), 60) }, { "eventos", new[] { ev } } }));
            var r = (HttpWebRequest)WebRequest.Create(URL_TEL); r.Method = "POST"; r.ContentType = "application/json"; r.UserAgent = "Jarvis-Launcher"; r.Timeout = 12000; r.ContentLength = corpo.Length;
            using (var s = r.GetRequestStream()) s.Write(corpo, 0, corpo.Length);
            using (var x = (HttpWebResponse)r.GetResponse()) return (int)x.StatusCode < 300;
        }
        catch { return false; }
    }
    /// O que a pessoa escreveu e clicou em mandar. Não depende do "Ajudar a melhorar": foi ela quem mandou.
    public static bool Relato(string texto, bool ideia)
    {
        var t = Limpa(texto.Trim(), 1500); if (t.Length < 4) return false;
        return Posta(new Dictionary<string, object> { { "tipo", "relato" }, { "sig", Assina("relato|" + IdTel() + "|" + t) }, { "texto", t }, { "classe", ideia ? "sugestao" : "problema" }, { "origem", "launcher" }, { "contexto", "Processamento: " + Processamento() } });
    }
    static readonly HashSet<string> jaMandou = new HashSet<string>();
    /// Erro do launcher: vai sozinho se a pessoa autorizou, ou com sim = true quando ela aceitou mandar este.
    public static bool MandaErro(string erro, bool sim)
    {
        if (!sim && !PodeMandar()) return false;
        var l = Limpa(erro, 3000); var linhas = l.Split('\n').Select(x => x.Trim()).Where(x => x.Length > 0).ToList(); if (linhas.Count == 0) return false;
        var onde = linhas.FirstOrDefault(x => Regex.IsMatch(x, @"\b(?:N|Janela|Programa)\.")) ?? ""; var sig = Assina("launcher|" + Regex.Replace(linhas[0], @"\d+", "#") + "|" + Regex.Replace(onde, @"\d+", "#"));
        lock (jaMandou) if (!jaMandou.Add(sig)) return false;  // o mesmo erro, uma vez só por abertura
        linhas.Add(linhas[0]);  // a última linha vira o título da issue
        return Posta(new Dictionary<string, object> { { "tipo", "erro" }, { "sig", sig }, { "onde", "launcher" }, { "detalhe", string.Join("\n", linhas) } });
    }

    /// Um problema que o launcher percebeu sozinho (só de quem autorizou).
    public static bool Sinal(string nome, string detalhe, string area, string causa, Dictionary<string, object> numeros, bool sim = false)
    {
        if (!sim && !PodeMandar()) return false;
        var sig = Assina("sinal|" + nome + "|" + Regex.Replace(detalhe ?? "", @"\d+", "#")); lock (jaMandou) if (!jaMandou.Add(sig)) return false;
        return Posta(new Dictionary<string, object> { { "tipo", "sinal" }, { "sig", sig }, { "nome", nome }, { "detalhe", Limpa(detalhe, 160) }, { "area", area }, { "causa", Limpa(causa, 400) }, { "numeros", (numeros ?? new Dictionary<string, object>()).ToDictionary(k => k.Key, k => (object)Limpa(Convert.ToString(k.Value), 200)) } });
    }
    /// Por que a instalação falhou, em português: é o que separa "a internet dele caiu" de "o Jarvis está quebrado".
    public static string CausaDe(Exception ex)
    {
        for (var e = ex; e != null; e = e.InnerException)
        {
            var w = e as WebException; int h = Marshal.GetHRForException(e) & 0xFFFF;
            if (w != null) { var r = w.Response as HttpWebResponse; return r != null ? "o servidor respondeu " + (int)r.StatusCode : w.Status == WebExceptionStatus.Timeout ? "a internet demorou demais e o download parou" : "sem internet, ou o download foi cortado (" + w.Status + ")"; }
            if (h == 0x70 || h == 0x27) return "disco cheio";
            if (h == 0x20 || h == 0x21) return "um arquivo estava em uso por outro programa";
            if (e is UnauthorizedAccessException || h == 0x5) return "o Windows ou o antivírus não deixou gravar";
            if (e is InvalidDataException) return "o arquivo baixado veio quebrado";
        }
        return "erro no próprio instalador: " + ex.GetType().Name;
    }
    static string LivreEm(string pasta) { try { return new DriveInfo(Path.GetPathRoot(pasta)).AvailableFreeSpace / 1000000000 + " GB"; } catch { return "?"; } }
    public static bool MandaInstalacao(string oque, string etapa, Exception ex, double minutos, bool sim)
    {
        var onde = Regex.Matches(ex.ToString(), @"\b(N|Janela)\.(\w+)\(").Cast<Match>().Select(m => m.Groups[2].Value).Distinct().Take(4);
        return Sinal(oque + " falhou", Regex.Replace(etapa ?? "", @"[\d.,%]+", "#"), "instalação", CausaDe(ex), new Dictionary<string, object> { { "Parou em", etapa }, { "Erro", ex.GetType().Name + ": " + ex.Message }, { "No código", string.Join(" < ", onde) }, { "Depois de", minutos.ToString("0.0") + " min" }, { "Disco livre", LivreEm(Raiz) }, { "Já instalado antes", Instalado() ? "sim, " + (VersaoInstalada() ?? "?") : "não" } }, sim);
    }

    // ---------- o que já foi resolvido (resolvidos.json vem com o programa; dados/resolvidos.json é desta pessoa) ----------
    public static List<string[]> Resolvidos()  // versão, o que era, como ficou
    {
        try { return ((object[])new JavaScriptSerializer().DeserializeObject(File.ReadAllText(Path.Combine(App, "resolvidos.json"), Encoding.UTF8))).Cast<Dictionary<string, object>>().Select(d => new[] { Convert.ToString(d["versao"]), Convert.ToString(d["era"]), Convert.ToString(d["agora"]) }).ToList(); }
        catch { return new List<string[]>(); }
    }
    public static List<string> ResolvidosAqui()
    {
        try { var d = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(Dados, "resolvidos.json"), Encoding.UTF8)); return ((System.Collections.IEnumerable)d["frases"]).Cast<object>().Select(Convert.ToString).ToList(); }
        catch { return new List<string>(); }
    }

    // ---------- versões ----------
    public static int Compara(string a, string b)
    {
        var pa = (a ?? "0").Split('.').Select(x => { int n; return int.TryParse(x, out n) ? n : 0; }).ToList();
        var pb = (b ?? "0").Split('.').Select(x => { int n; return int.TryParse(x, out n) ? n : 0; }).ToList();
        while (pa.Count < pb.Count) pa.Add(0); while (pb.Count < pa.Count) pb.Add(0);
        for (int i = 0; i < pa.Count; i++) if (pa[i] != pb[i]) return pa[i].CompareTo(pb[i]);
        return 0;
    }

    public static string VersaoInstalada()
    {
        var f = Path.Combine(App, "versao.py");
        if (!File.Exists(f)) return null;
        var m = Regex.Match(File.ReadAllText(f), "VERSAO\\s*=\\s*\"([\\d.]+)\"");
        return m.Success ? m.Groups[1].Value : null;
    }

    public static bool Instalado()
    {
        return VersaoInstalada() != null && File.Exists(Path.Combine(Py, "pythonw.exe")) && File.Exists(Path.Combine(Modelos, "parakeet", "ok"));
    }

    /// Versão mais nova publicada: pede /releases/latest SEM seguir o redirecionamento e lê o Location. A API só como reserva. null = sem internet.
    public static string VersaoMaisNova()
    {
        try
        {
            var r = (HttpWebRequest)WebRequest.Create(Base + "/releases/latest");
            r.AllowAutoRedirect = false; r.Timeout = 7000; r.UserAgent = "Jarvis-Launcher";
            using (var resp = (HttpWebResponse)r.GetResponse())
            {
                var m = Regex.Match(resp.Headers["Location"] ?? "", "/tag/v?([\\d.]+)");
                if (m.Success) return m.Groups[1].Value;
            }
        }
        catch (Exception e) { Log("versão (redirecionamento): " + e.Message); }
        if (Base.StartsWith("https://github.com/"))
        {
            try
            {
                using (var w = new WebClient())
                {
                    w.Headers["User-Agent"] = "Jarvis-Launcher";
                    var j = w.DownloadString("https://api.github.com/repos/" + Base.Substring(19) + "/releases/latest");
                    var m = Regex.Match(j, "\"tag_name\"\\s*:\\s*\"v?([\\d.]+)\"");
                    if (m.Success) return m.Groups[1].Value;
                }
            }
            catch (Exception e) { Log("versão (API): " + e.Message); }
        }
        return null;
    }

    /// Novidades da versão: a seção dela no CHANGELOG.md da tag.
    public static string Novidades(string versao)
    {
        try
        {
            string txt;
            using (var w = new WebClient()) { w.Headers["User-Agent"] = "Jarvis-Launcher"; w.Encoding = Encoding.UTF8; txt = w.DownloadString(Base + "/raw/v" + versao + "/CHANGELOG.md"); }
            var m = Regex.Match(txt, "^##\\s*\\[?v?" + Regex.Escape(versao) + "\\]?[^\\n]*\\n(.*?)(?=^##\\s|\\z)", RegexOptions.Multiline | RegexOptions.Singleline);
            return m.Success ? m.Groups[1].Value.Trim() : null;
        }
        catch (Exception e) { Log("novidades: " + e.Message); return null; }
    }

    // ---------- download ----------
    [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool DeleteFile(string p);
    public static void TiraMarcaDaWeb(string arquivo) { DeleteFile(arquivo + ":Zone.Identifier"); }

    public static void Baixar(string url, string destino, Action<long, long> prog)
    {
        Log("baixando " + url);
        var parcial = destino + ".parcial";
        var r = (HttpWebRequest)WebRequest.Create(url);
        r.UserAgent = "Jarvis-Launcher"; r.Timeout = 30000; r.ReadWriteTimeout = 120000; r.AllowAutoRedirect = true;
        using (var resp = r.GetResponse())
        using (var s = resp.GetResponseStream())
        using (var f = File.Create(parcial))
        {
            long total = resp.ContentLength, feito = 0; var buf = new byte[1 << 16]; int n; var t = Stopwatch.StartNew();
            while ((n = s.Read(buf, 0, buf.Length)) > 0)
            {
                f.Write(buf, 0, n); feito += n;
                if (t.ElapsedMilliseconds > 120 && prog != null) { prog(feito, total); t.Restart(); }
            }
            if (prog != null) prog(feito, total);
        }
        if (File.Exists(destino)) File.Delete(destino);
        File.Move(parcial, destino); TiraMarcaDaWeb(destino);
    }

    // ---------- processos escondidos ----------
    public static void Ambiente(ProcessStartInfo psi)
    {
        psi.EnvironmentVariables["JARVIS_DADOS"] = Dados;
        psi.EnvironmentVariables["JARVIS_MODELOS"] = Modelos;
        psi.EnvironmentVariables["JARVIS_LAUNCHER"] = ExeInstalado;
        psi.EnvironmentVariables["JARVIS_REPO_BASE"] = Base;
        psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        psi.EnvironmentVariables["PYTHONUTF8"] = "1";
        psi.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        psi.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";  // nunca usar bibliotecas do Python do usuário: o Jarvis tem as dele
        psi.EnvironmentVariables.Remove("PYTHONPATH"); psi.EnvironmentVariables.Remove("PYTHONHOME");
    }

    public static Process Iniciar(string exe, string args, string pasta, Action<string> linha)
    {
        var psi = new ProcessStartInfo(exe, args)
        {
            UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = pasta,
            RedirectStandardOutput = true, RedirectStandardError = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        Ambiente(psi);
        var p = new Process { StartInfo = psi, EnableRaisingEvents = true };
        DataReceivedEventHandler h = (s, e) => { if (e.Data != null) { Log("  | " + e.Data); if (linha != null) linha(e.Data); } };
        p.OutputDataReceived += h; p.ErrorDataReceived += h;
        Log("rodando: " + exe + " " + args);
        p.Start(); p.BeginOutputReadLine(); p.BeginErrorReadLine();
        return p;
    }

    /// Prévia da voz (Configurações, linha Voz): toca uma amostra com a config atual. Um clique novo corta a amostra anterior.
    static Process previa;
    public static void TocarPrevia()
    {
        try { if (previa != null && !previa.HasExited) previa.Kill(); } catch { }
        var py = Path.Combine(Py, "pythonw.exe"); var script = Path.Combine(App, "previa.py");
        if (!File.Exists(py) || !File.Exists(script)) return;  // ainda não instalado: sem prévia
        try { previa = Iniciar(py, "\"" + script + "\"", App, null); } catch (Exception e) { Log("prévia da voz: " + e.Message); }
    }

    public static int Rodar(string exe, string args, string pasta, Action<string> linha)
    {
        using (var p = Iniciar(exe, args, pasta, linha)) { p.WaitForExit(); Log("saída " + p.ExitCode); return p.ExitCode; }
    }

    // ---------- o Jarvis rodando ----------
    [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr OpenMutex(uint acesso, bool herda, string nome);
    [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr OpenEvent(uint acesso, bool herda, string nome);
    [DllImport("kernel32")] static extern bool SetEvent(IntPtr h);
    [DllImport("kernel32")] static extern bool CloseHandle(IntPtr h);

    /// Abre/fecha o núcleo (esfera) no Jarvis que está rodando, pelo evento com nome que ele escuta. false: Jarvis não está rodando.
    public static bool AlternarNucleo()
    {
        EventWaitHandle ev;
        if (!EventWaitHandle.TryOpenExisting("Local\\JarvisNucleo" + EVENTO, out ev)) return false;
        using (ev) ev.Set();
        return true;
    }

    public static readonly string EVENTO = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_EVENTO") ?? "";  // só pros testes: não cutucar o Jarvis de verdade
    /// Sinaliza um evento com nome que o Jarvis escuta. false: ele não está rodando (ou é uma versão que não conhece esse).
    public static bool Sinaliza(string nome) { EventWaitHandle ev; if (!EventWaitHandle.TryOpenExisting(nome + EVENTO, out ev)) return false; using (ev) ev.Set(); return true; }
    [DllImport("user32")] static extern bool AllowSetForegroundWindow(int pid);
    /// Pede pro Jarvis que está rodando abrir o chat. false: ele não está rodando (ou é uma versão sem chat).
    public static bool AbrirChat()
    {
        EventWaitHandle ev;
        if (!EventWaitHandle.TryOpenExisting("Local\\JarvisChat" + EVENTO, out ev)) return false;
        AllowSetForegroundWindow(-1);  // o clique foi aqui, mas quem abre é o Jarvis: sem isto a janela podia nascer atrás do launcher
        using (ev) ev.Set();
        return true;
    }

    /// A pessoa clicou em "Parar de ouvir" no menu do ícone? (o Jarvis segura este evento enquanto não ouve)
    public static bool Surdo() { System.Threading.EventWaitHandle e; try { if (!System.Threading.EventWaitHandle.TryOpenExisting("Local\\JarvisSurdo", out e)) return false; e.Dispose(); return true; } catch (UnauthorizedAccessException) { return false; } }
    public static bool JarvisRodando()
    {
        var h = OpenMutex(0x00100000, false, Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_TRAVA") ?? "Local\\JarvisAssistenteVoz");  // a variável é só pros testes
        if (h == IntPtr.Zero) return false;
        CloseHandle(h); return true;
    }

    /// O Jarvis está subindo (ou reiniciando) mas ainda não pegou a trava: um pythonw do runtime dele aberto (o Jarvis roda
    /// sempre no pythonw; o instalador usa o python.exe). Leve: só a lista de processos, roda a cada 1,5 s.
    public static bool JarvisIniciando()
    {
        foreach (var p in Process.GetProcessesByName("pythonw"))
            using (p) try { if (p.MainModule.FileName.StartsWith(Runtime, StringComparison.OrdinalIgnoreCase)) return true; } catch { }
        return false;
    }

    static void Avisa(string evento)
    {
        var e = OpenEvent(0x0002, false, evento + EVENTO);
        if (e != IntPtr.Zero) { SetEvent(e); CloseHandle(e); }
    }

    /// Pede pro Jarvis fechar (evento com nome), espera ele sair; só se não sair em 10 s, encerra os processos do runtime.
    public static void FecharJarvis()
    {
        if (JarvisRodando())
        {
            Log("pedindo pro Jarvis fechar"); Avisa("Local\\JarvisAssistenteSair");
            for (int i = 0; i < 40 && JarvisRodando(); i++) Thread.Sleep(250);
        }
        EncerraProcessosDoRuntime();
    }

    /// Processos do Python embutido (Jarvis, voz, pip) e do servidor de IA que o Jarvis abriu: nunca sobrescrever arquivo em uso.
    public static void EncerraProcessosDoRuntime()
    {
        try
        {
            using (var q = new ManagementObjectSearcher("SELECT ProcessId, ExecutablePath, CommandLine FROM Win32_Process WHERE Name='python.exe' OR Name='pythonw.exe'"))
                foreach (ManagementObject o in q.Get())
                {
                    var exe = (o["ExecutablePath"] ?? "").ToString(); var cmd = (o["CommandLine"] ?? "").ToString();
                    if (exe.StartsWith(Runtime, StringComparison.OrdinalIgnoreCase) || cmd.IndexOf(App, StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        try { Process.GetProcessById(Convert.ToInt32(o["ProcessId"])).Kill(); Log("encerrado " + o["ProcessId"]); } catch { }
                    }
                }
        }
        catch (Exception e) { Log("encerrar: " + e.Message); }
        Thread.Sleep(300);
    }

    public static void AbrirJarvis(string aviso)
    {
        if (JarvisRodando()) { Avisa("Local\\JarvisAssistenteMostrar"); return; }
        var psi = new ProcessStartInfo(Path.Combine(Py, "pythonw.exe"), "\"" + Path.Combine(App, "jarvis.py") + "\"") { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = App };
        Ambiente(psi);
        if (aviso != null) psi.EnvironmentVariables["JARVIS_AVISO"] = aviso;
        Log("abrindo o Jarvis" + (aviso != null ? " (" + aviso + ")" : ""));
        Process.Start(psi);
    }

    // ---------- config do usuário (dados/config.json) ----------
    public static Dictionary<string, object> LerConfig()
    {
        var f = Path.Combine(Dados, "config.json");
        try { if (File.Exists(f)) return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(f, Encoding.UTF8)); }
        catch (Exception e) { Log("config: " + e.Message); }
        return new Dictionary<string, object>();
    }

    public static object ConfigEfetiva(string chave)
    {
        var u = LerConfig(); if (u.ContainsKey(chave)) return u[chave];
        return ConfigPadrao(chave);
    }
    public static object ConfigPadrao(string chave)
    {
        try
        {
            var p = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(App, "config.padrao.json"), Encoding.UTF8));
            return p.ContainsKey(chave) ? p[chave] : null;
        }
        catch { return null; }
    }

    /// "Iniciar minimizado" nas Configurações: o Jarvis acorda sem a janela aparecer. Desligado de fábrica.
    public static bool IniciaMinimizado() { var v = ConfigEfetiva("iniciar_minimizado"); return v is bool && (bool)v; }
    [DllImport("shell32")] static extern int SHQueryUserNotificationState(out int estado);
    /// Jogo em tela cheia exclusiva: abrir uma janela agora tiraria a pessoa da partida.
    public static bool JogoNaTela() { int q; try { return SHQueryUserNotificationState(out q) == 0 && q == 3; } catch { return false; } }

    static readonly object travaConfig = new object(); public static Action<ICollection<string>> ConfigMudou;  // a tela Conta quer saber
    public static void SalvarConfig(string chave, object valor) { SalvarConfigs(new Dictionary<string, object> { { chave, valor } }); }
    public static void SalvarConfigs(Dictionary<string, object> novos)
    {
        lock (travaConfig)
        {
            Directory.CreateDirectory(Dados);
            var c = LerConfig(); var js = new JavaScriptSerializer();
            foreach (var k in novos.Keys.ToList()) if (c.ContainsKey(k) && js.Serialize(c[k]) == js.Serialize(novos[k])) novos.Remove(k);  // igual: não regrava (cada gravação faz o Jarvis conferir a config)
            if (novos.Count == 0) return;
            foreach (var x in novos) c[x.Key] = x.Value;
            File.WriteAllText(Path.Combine(Dados, "config.json"), new JavaScriptSerializer().Serialize(c), new UTF8Encoding(false));
            foreach (var x in novos) Log("config: " + x.Key + " = " + x.Value);
        }
        if (ConfigMudou != null) ConfigMudou(novos.Keys);
    }

    // ---------- instalar / atualizar ----------
    static double Faixa(double ini, double fim, long feito, long total) { return total > 0 ? ini + (fim - ini) * Math.Min(1.0, (double)feito / total) : ini; }

    /// Outra instalação está rodando agora (ex.: o Jarvis se atualizando sozinho em segundo plano)?
    public static bool InstalandoAgora()
    {
        try
        {
            Mutex m; if (!Mutex.TryOpenExisting("Local\\JarvisInstalando", out m)) return false;
            using (m) { bool livre = false; try { livre = m.WaitOne(0); } catch (AbandonedMutexException) { livre = true; } if (livre) m.ReleaseMutex(); return !livre; }
        }
        catch { return false; }
    }

    public static void InstalarOuAtualizar(string versao, Action<string> msg, Action<double> prog)
    {
        using (var trava = new Mutex(false, "Local\\JarvisInstalando"))  // uma instalação por vez (ex.: o Jarvis se atualizando sozinho + a pessoa clicando em Atualizar)
        {
            bool minha = false;
            try { minha = trava.WaitOne(TimeSpan.FromMinutes(10)); } catch (AbandonedMutexException) { minha = true; }
            if (!minha) throw new Exception("já tem outra instalação rodando há mais de 10 minutos.");
            try { InstalarOuAtualizarSemTrava(versao, msg, prog); } finally { trava.ReleaseMutex(); }
        }
    }

    static void InstalarOuAtualizarSemTrava(string versao, Action<string> msg, Action<double> prog)
    {
        Directory.CreateDirectory(Raiz); Directory.CreateDirectory(Dados);
        Log("===== instalar/atualizar para " + versao + " =====");
        msg("Fechando o Jarvis, se estiver aberto"); FecharJarvis();

        // 1) o programa: zip da tag
        var tmp = Path.Combine(Path.GetTempPath(), "jarvis-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(tmp);
        try
        {
            var zip = Path.Combine(tmp, "jarvis.zip");
            msg("Baixando o Jarvis " + versao);
            Baixar(Base + "/archive/refs/tags/v" + versao + ".zip", zip, (f, t) => prog(Faixa(0.00, 0.04, f, t)));
            msg("Preparando os arquivos");
            var ext = Path.Combine(tmp, "x"); ZipFile.ExtractToDirectory(zip, ext);
            var pastas = Directory.GetDirectories(ext); var origem = pastas.Length == 1 ? pastas[0] : ext;
            var novo = App + ".novo"; ApagaPasta(novo);
            CopiaPasta(origem, novo, new[] { "site", "launcher", ".github", "tests", "ferramentas", "dist" });
            foreach (var a in Directory.GetFiles(novo, "*", SearchOption.AllDirectories)) TiraMarcaDaWeb(a);
            var velho = App + ".velho"; ApagaPasta(velho);
            if (!Directory.Exists(App)) Directory.Move(novo, App);
            else if (TentaMover(App, velho)) { Directory.Move(novo, App); ApagaPasta(velho); }
            else { Log("a pasta app continua presa (algum programa aberto nela): atualizando por cima"); CopiaPorCima(novo, App); ApagaPasta(novo); }
        }
        finally { ApagaPasta(tmp); }
        prog(0.05);

        // 2) Python embutido (o usuário não instala nada)
        if (!File.Exists(Path.Combine(Py, "python.exe")))
        {
            msg("Baixando o Python embutido");
            var z = Path.Combine(Path.GetTempPath(), "jarvis-python.zip");
            Baixar(PYTHON_EMBED, z, (f, t) => prog(Faixa(0.05, 0.09, f, t)));
            ApagaPasta(Py); Directory.CreateDirectory(Py); ZipFile.ExtractToDirectory(z, Py); File.Delete(z);
            var pth = Directory.GetFiles(Py, "python*._pth").First();
            var linhas = File.ReadAllLines(pth).Select(l => l.Trim() == "#import site" ? "import site" : l).ToList();
            if (!linhas.Contains("..\\..\\app")) linhas.Add("..\\..\\app");  // o código do Jarvis no caminho de importação
            File.WriteAllLines(pth, linhas);
            msg("Preparando o instalador de bibliotecas");
            var gp = Path.Combine(Py, "get-pip.py"); Baixar(GET_PIP, gp, null);
            if (Rodar(Path.Combine(Py, "python.exe"), "\"" + gp + "\" --no-warn-script-location --disable-pip-version-check", Py, null) != 0) throw new Exception("Não consegui preparar o instalador de bibliotecas do Python.");
        }
        prog(0.10);

        // 3) bibliotecas (só quando o requirements.txt mudou)
        var req = Path.Combine(App, "requirements.txt"); var marca = Path.Combine(Runtime, "requisitos.sha");
        var hash = Sha(req);
        if (!File.Exists(marca) || File.ReadAllText(marca) != hash)
        {
            msg("Baixando as bibliotecas do Jarvis");
            int n = 0;
            var r = Rodar(Path.Combine(Py, "python.exe"), "-m pip install --no-warn-script-location --disable-pip-version-check --upgrade -r \"" + req + "\"", App, l =>
            {
                var m = Regex.Match(l, "^(?:Collecting|Downloading)\\s+([A-Za-z0-9_.\\-]+)");
                if (m.Success) { n++; msg("Baixando bibliotecas: " + m.Groups[1].Value); prog(Math.Min(0.45, 0.10 + n * 0.008)); }
                if (l.StartsWith("Installing collected packages")) { msg("Instalando as bibliotecas"); prog(0.46); }
            });
            if (r != 0) throw new Exception("Não consegui instalar as bibliotecas do Python.");
            File.WriteAllText(marca, hash);
        }
        prog(0.50);

        // 4) modelos de voz (uns 700 MB; pula o que já tem)
        msg("Baixando os modelos de voz");
        var etapa = "";
        var rm = Rodar(Path.Combine(Py, "python.exe"), "\"" + Path.Combine(App, "instalar.py") + "\"", App, l =>
        {
            if (l.StartsWith("ETAPA ")) { etapa = l.Substring(6); msg(etapa); }
            var m = Regex.Match(l, "^PROGRESSO (\\d+) (\\d+)");
            if (m.Success)
            {
                long f = long.Parse(m.Groups[1].Value), t = long.Parse(m.Groups[2].Value);
                bool grande = etapa.Contains("reconhecimento");
                prog(grande ? Faixa(0.55, 0.95, f, t) : Faixa(0.50, 0.55, f, t));
                if (t > 0) msg(etapa + " · " + (f >> 20) + " de " + (t >> 20) + " MB");
            }
        });
        if (rm != 0) throw new Exception("Não consegui baixar os modelos de voz.");
        prog(0.96);

        // 5) launcher no lugar certo, atalhos, Programas e Recursos
        msg("Criando os atalhos");
        CopiaLauncher(); Atalhos(); Registro(versao);
        prog(1.0); msg("Pronto");
        Log("instalado " + versao);
    }

    static string Sha(string arq)
    {
        using (var s = SHA256.Create()) return BitConverter.ToString(s.ComputeHash(File.ReadAllBytes(arq))).Replace("-", "");
    }

    /// /reparar: refaz o que fica fora da pasta (launcher no lugar, atalhos com ícone, registro de "Programas", abrir com o Windows).
    public static void Reparar(bool abrirComWindows)
    {
        Log("===== reparar =====");
        CopiaLauncher(); EscreveIcone();
        foreach (var a in new[] { AtalhoArea, AtalhoMenu, AtalhoAntigo }) try { if (File.Exists(a)) File.Delete(a); } catch { }  // recria do zero: aponta pro lugar certo
        Atalhos(); Registro(VersaoInstalada() ?? "0");
        if (abrirComWindows) DefineAbrirComWindows(true);
        Log("reparado");
    }

    static void CopiaLauncher()
    {
        var atual = System.Windows.Forms.Application.ExecutablePath;
        if (string.Equals(Path.GetFullPath(atual), Path.GetFullPath(ExeInstalado), StringComparison.OrdinalIgnoreCase)) return;
        try { if (File.Exists(ExeInstalado)) File.Delete(ExeInstalado); File.Copy(atual, ExeInstalado); TiraMarcaDaWeb(ExeInstalado); }
        catch (Exception e) { Log("copiar launcher: " + e.Message); }
    }

    // Numa pasta de teste (JARVIS_LAUNCHER_RAIZ) nada sai dela: nem os atalhos nem o registro do Jarvis de verdade.
    static readonly bool DeTeste = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_RAIZ") != null;
    static string PastaAtalho(Environment.SpecialFolder f) { if (!DeTeste) return Environment.GetFolderPath(f); var p = Path.Combine(Raiz, "atalhos", f.ToString()); Directory.CreateDirectory(p); return p; }
    static string AtalhoArea { get { return Path.Combine(PastaAtalho(Environment.SpecialFolder.DesktopDirectory), "Jarvis.lnk"); } }
    static string AtalhoMenu { get { return Path.Combine(PastaAtalho(Environment.SpecialFolder.Programs), "Jarvis.lnk"); } }
    // Um atalho só ("Jarvis"): dormindo, acorda; acordado, abre o launcher. O segundo atalho (até a 1.0.7) confundia e é apagado.
    static string AtalhoAntigo { get { return Path.Combine(PastaAtalho(Environment.SpecialFolder.Programs), "Jarvis Launcher.lnk"); } }
    public static string IconeArq { get { return Path.Combine(Raiz, "Jarvis.ico"); } }  // fora do .exe: o .exe é trocado a cada atualização e o Windows guardava ícone vazio
    static void EscreveIcone()
    {
        try
        {
            using (var r = System.Reflection.Assembly.GetExecutingAssembly().GetManifestResourceStream("Jarvis.ico"))
            using (var ms = new MemoryStream()) { r.CopyTo(ms); var b = ms.ToArray(); if (!File.Exists(IconeArq) || !File.ReadAllBytes(IconeArq).SequenceEqual(b)) File.WriteAllBytes(IconeArq, b); }
        }
        catch (Exception e) { Log("ícone: " + e.Message); }
    }
    [DllImport("shell32.dll")] static extern void SHChangeNotify(int ev, uint f, IntPtr a, IntPtr b);
    static void RenovaIcones()  // avisa o Explorer/Iniciar que os ícones mudaram
    {
        try { SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); Process.Start(new ProcessStartInfo("ie4uinit.exe", "-show") { UseShellExecute = false, CreateNoWindow = true }); } catch { }
    }

    // ID de app fixo no atalho (AppUserModelID). Sem ele o Windows inventa um "Microsoft.AutoGenerated.{...}" e a pesquisa do Iniciar
    // ficava presa a um ícone em branco guardado pra esse ID antigo.
    public const string APP_ID = "ferpgshy.Jarvis";
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class ShellLinkCom { }
    [ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPersistFile { void GetClassID(out Guid c); [PreserveSig] int IsDirty(); void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint modo); void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool lembrar); void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f); void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f); }
    [StructLayout(LayoutKind.Sequential, Pack = 4)] struct PROPKEY { public Guid fmt; public uint pid; }
    [StructLayout(LayoutKind.Explicit)] struct PROPVAR { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; [FieldOffset(16)] public IntPtr p2; }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyStore { void GetCount(out uint n); void GetAt(uint i, out PROPKEY k); void GetValue(ref PROPKEY k, out PROPVAR v); void SetValue(ref PROPKEY k, ref PROPVAR v); void Commit(); }
    [DllImport("ole32.dll")] static extern int PropVariantClear(ref PROPVAR v);
    static PROPKEY ChaveAppId { get { return new PROPKEY { fmt = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 }; } }
    static string LeAppId(string arq)
    {
        try
        {
            var o = new ShellLinkCom(); ((IPersistFile)o).Load(arq, 0); var k = ChaveAppId; PROPVAR v; ((IPropertyStore)o).GetValue(ref k, out v);
            var r = v.vt == 31 ? Marshal.PtrToStringUni(v.p) : null; PropVariantClear(ref v); Marshal.FinalReleaseComObject(o); return r;
        }
        catch { return null; }
    }
    static void GravaAppId(string arq, string id)
    {
        var o = new ShellLinkCom(); ((IPersistFile)o).Load(arq, 2);  // STGM_READWRITE
        var k = ChaveAppId; var v = new PROPVAR { vt = 31, p = Marshal.StringToCoTaskMemUni(id) };
        try { var ps = (IPropertyStore)o; ps.SetValue(ref k, ref v); ps.Commit(); ((IPersistFile)o).Save(arq, true); }
        finally { PropVariantClear(ref v); Marshal.FinalReleaseComObject(o); }
    }

    /// true = criou ou mudou o atalho; false = já estava certo.
    static bool CriaAtalho(string arq, string alvo, string args)
    {
        var tipo = Type.GetTypeFromProgID("WScript.Shell");
        dynamic sh = Activator.CreateInstance(tipo);
        dynamic l = sh.CreateShortcut(arq);
        EscreveIcone();
        var icone = (File.Exists(IconeArq) ? IconeArq : alvo) + ",0";
        if (File.Exists(arq) && string.Equals((string)l.TargetPath, alvo, StringComparison.OrdinalIgnoreCase) && (string)l.Arguments == args && string.Equals((string)l.IconLocation, icone, StringComparison.OrdinalIgnoreCase) && LeAppId(arq) == APP_ID)
        { Marshal.FinalReleaseComObject(l); Marshal.FinalReleaseComObject(sh); return false; }  // já está certo: não mexe (regravar a cada atualização fazia a pesquisa do Iniciar guardar ícone em branco)
        l.TargetPath = alvo; l.Arguments = args; l.WorkingDirectory = Raiz; l.IconLocation = (File.Exists(IconeArq) ? IconeArq : alvo) + ",0";
        l.Description = args == "/abrir" ? "Acorda o Jarvis e abre a janela dele." : "Abre o launcher: atualizar, calibrar a voz, IA e configurações.";
        l.Save();
        Marshal.FinalReleaseComObject(l); Marshal.FinalReleaseComObject(sh);
        try { GravaAppId(arq, APP_ID); } catch (Exception e) { Log("AppUserModelID: " + e.Message); }
        return true;
    }

    public static bool AtalhoNoIniciar() { return File.Exists(AtalhoMenu); }
    public static bool AtalhoNaArea() { return File.Exists(AtalhoArea); }
    public static void DefineAtalhoIniciar(bool sim)
    {
        try { if (File.Exists(AtalhoAntigo)) File.Delete(AtalhoAntigo); } catch { }
        if (sim) { if (CriaAtalho(AtalhoMenu, ExeInstalado, "/abrir")) RenovaIcones(); }
        else try { if (File.Exists(AtalhoMenu)) File.Delete(AtalhoMenu); } catch { }
        SalvarConfig("atalho_iniciar", sim);
    }
    public static void DefineAtalhoArea(bool sim)
    {
        if (sim) { if (CriaAtalho(AtalhoArea, ExeInstalado, "/abrir")) RenovaIcones(); } else try { if (File.Exists(AtalhoArea)) File.Delete(AtalhoArea); } catch { }
        SalvarConfig("atalho_area", sim);
    }
    /// O Windows não deixa programa nenhum fixar no Iniciar (dá "acesso negado"). Abre a pasta com o atalho selecionado: botão direito > Fixar em Iniciar.
    public static void MostraAtalhoPraFixar()
    {
        if (!File.Exists(AtalhoMenu)) CriaAtalho(AtalhoMenu, ExeInstalado, "/abrir");
        Process.Start("explorer.exe", "/select,\"" + AtalhoMenu + "\"");
    }

    static void Atalhos()
    {
        try { if (File.Exists(AtalhoAntigo)) File.Delete(AtalhoAntigo); } catch { }
        if (AtalhosSemRenovar()) RenovaIcones();  // recarregar os ícones do Windows inteiro pesa no Explorer: só quando um atalho mudou de verdade (era a cada atualização)
    }
    static bool AtalhosSemRenovar()
    {
        bool iniciar = !(ConfigEfetiva("atalho_iniciar") is bool) || (bool)ConfigEfetiva("atalho_iniciar"), area = !(ConfigEfetiva("atalho_area") is bool) || (bool)ConfigEfetiva("atalho_area");
        bool mudou = false;  // respeita o que a pessoa desligou nas Configurações
        if (area) mudou |= CriaAtalho(AtalhoArea, ExeInstalado, "/abrir");
        if (iniciar) mudou |= CriaAtalho(AtalhoMenu, ExeInstalado, "/abrir");
        return mudou;
    }

    static readonly string CHAVE_DESINSTALAR = DeTeste ? @"Software\JarvisTeste\Desinstalar" : @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis";
    static readonly string CHAVE_INICIO = DeTeste ? @"Software\JarvisTeste\Inicio" : @"Software\Microsoft\Windows\CurrentVersion\Run";

    static void Registro(string versao)
    {
        using (var k = Registry.CurrentUser.CreateSubKey(CHAVE_DESINSTALAR))
        {
            k.SetValue("DisplayName", "Jarvis"); k.SetValue("DisplayVersion", versao); k.SetValue("Publisher", "Jarvis");
            k.SetValue("DisplayIcon", ExeInstalado); k.SetValue("InstallLocation", Raiz);
            k.SetValue("UninstallString", "\"" + ExeInstalado + "\" /desinstalar");
            k.SetValue("NoModify", 1, RegistryValueKind.DWord); k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
    }

    public static bool AbreComWindows()
    {
        using (var k = Registry.CurrentUser.OpenSubKey(CHAVE_INICIO)) return k != null && k.GetValue("Jarvis") != null;
    }

    public static void DefineAbrirComWindows(bool sim)
    {
        using (var k = Registry.CurrentUser.CreateSubKey(CHAVE_INICIO))
        {
            if (sim) k.SetValue("Jarvis", "\"" + ExeInstalado + "\" /abrir"); else if (k.GetValue("Jarvis") != null) k.DeleteValue("Jarvis");
        }
    }

    // ---------- desinstalar (preserva dados) ----------
    public static void Desinstalar(Action<string> msg)
    {
        Log("===== desinstalar =====");
        msg("Fechando o Jarvis"); FecharJarvis();
        msg("Removendo atalhos");
        foreach (var a in new[] { AtalhoArea, AtalhoMenu, AtalhoAntigo, IconeArq }) try { if (File.Exists(a)) File.Delete(a); } catch { }
        DefineAbrirComWindows(false);
        try { Registry.CurrentUser.DeleteSubKeyTree(CHAVE_DESINSTALAR, false); } catch { }
        msg("Removendo os arquivos");
        ApagaPasta(App); ApagaPasta(Runtime); ApagaPasta(Modelos);
        foreach (var f in new[] { LogPath }) try { File.Delete(f); } catch { }
        var atual = System.Windows.Forms.Application.ExecutablePath;
        if (string.Equals(Path.GetFullPath(atual), Path.GetFullPath(ExeInstalado), StringComparison.OrdinalIgnoreCase))
        {
            // o .exe em uso não pode se apagar: um processo escondido apaga depois que este fechar
            var psi = new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & del /f /q \"" + ExeInstalado + "\" & del /f /q \"" + ExeInstalado + ".old\"") { UseShellExecute = false, CreateNoWindow = true };
            Process.Start(psi);
        }
        else { try { File.Delete(ExeInstalado); File.Delete(ExeInstalado + ".old"); } catch { } }
        msg("Jarvis removido. Seus dados ficaram em " + Dados);
    }

    // ---------- o launcher se atualiza ----------
    /// O chat rápido é este mesmo programa em outro processo: atualizar ou abrir o launcher não mexe na janelinha dele. (Até a 2.5.1 o chat inteiro também era.)
    public static bool EhChat(Process p) { return p.MainWindowTitle.StartsWith("Chat do Jarvis") || p.MainWindowTitle.StartsWith("Chat rápido"); }
    /// O chat agora é uma página desta janela: a janela separada que sobrou de uma versão antiga fecha, igual clicar no X.
    public static void FechaChatAntigo()
    {
        var eu = Process.GetCurrentProcess();
        foreach (var p in Process.GetProcessesByName(eu.ProcessName)) using (p) try { if (p.Id != eu.Id && p.MainWindowTitle.StartsWith("Chat do Jarvis")) { Log("fechando a janela antiga do chat (pid " + p.Id + ")"); p.CloseMainWindow(); } } catch (Exception e) { Log("janela antiga do chat: " + e.Message); }
    }
    /// Atualização em segundo plano: fecha as JANELAS de launcher abertas (versão velha na tela, que ainda gravaria config com regras antigas).
    /// Pede pra fechar normalmente; só força se não fechar em 3 s. Processo de launcher sem janela não é tocado.
    public static bool FecharLaunchersAbertos()
    {
        var eu = Process.GetCurrentProcess(); bool fechou = false;
        foreach (var p in Process.GetProcessesByName(eu.ProcessName))
        {
            try
            {
                if (p.Id == eu.Id || p.MainWindowHandle == IntPtr.Zero || EhChat(p)) continue;
                Log("fechando o launcher aberto (pid " + p.Id + ") pra atualizar"); p.CloseMainWindow(); fechou = true;
                if (!p.WaitForExit(3000)) { p.Kill(); p.WaitForExit(2000); }
            }
            catch (Exception e) { Log("fechar launcher aberto: " + e.Message); }
        }
        return fechou;
    }

    /// Abre a janela do launcher de novo (a versão nova, com a interface nova). Ela espera esta sair antes de abrir.
    public static void ReabrirLauncher()
    {
        Log("reabrindo o launcher com a interface nova");
        Process.Start(new ProcessStartInfo(System.Windows.Forms.Application.ExecutablePath, "/reaberto") { UseShellExecute = false, WorkingDirectory = Raiz });
    }

    public static bool AutoAtualizar(string maisNova, string[] args, string versaoLauncher)
    {
        if (maisNova == null || Compara(maisNova, versaoLauncher) <= 0) return false;
        var atual = System.Windows.Forms.Application.ExecutablePath; var novo = atual + ".novo";
        try
        {
            Log("launcher " + versaoLauncher + " -> " + maisNova);
            if (args.Contains("/silencioso") && FecharLaunchersAbertos() && !args.Contains("/reabrir-ui")) args = args.Concat(new[] { "/reabrir-ui" }).ToArray();  // a janela estava aberta: volta depois
            Baixar(Base + "/releases/latest/download/Jarvis-Launcher.exe", novo, null);
            var fv = FileVersionInfo.GetVersionInfo(novo).ProductVersion;
            if (Compara(fv, versaoLauncher) <= 0) { File.Delete(novo); Log("o launcher baixado não é mais novo (" + fv + ")"); return false; }
            var velho = atual + ".old"; if (File.Exists(velho)) File.Delete(velho);
            File.Move(atual, velho); File.Move(novo, atual);  // o .exe em uso pode ser renomeado, não sobrescrito
            Process.Start(new ProcessStartInfo(atual, string.Join(" ", args.Select(a => "\"" + a + "\""))) { UseShellExecute = false });
            return true;
        }
        catch (Exception e) { Log("autoatualizar: " + e.Message); try { File.Delete(novo); } catch { } return false; }
    }

    // ---------- ar-condicionado LG: token (PAT) e um client-id fixo por instalação (a LG pede um id único e estável) ----------
    static string ArqLG { get { return Path.Combine(Dados, "lg.json"); } }
    public static bool LGConfigurado() { try { return File.Exists(ArqLG) && File.ReadAllText(ArqLG).Contains("\"token\""); } catch { return false; } }
    public static void SalvarLG(string token)
    {
        Directory.CreateDirectory(Dados); var js = new JavaScriptSerializer(); var c = new Dictionary<string, object>();
        try { if (File.Exists(ArqLG)) c = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(ArqLG, Encoding.UTF8)) ?? c; } catch { }
        c["token"] = token; if (!c.ContainsKey("client_id")) c["client_id"] = "jarvis-" + Guid.NewGuid().ToString(); if (!c.ContainsKey("pais")) c["pais"] = "BR";
        File.WriteAllText(ArqLG, js.Serialize(c), new UTF8Encoding(false)); Log("token da LG salvo");
    }

    // ---------- apertar uma combinação (pra gravar a tecla de mutar no Discord) ----------
    [DllImport("user32.dll")] static extern void keybd_event(byte vk, byte scan, uint f, UIntPtr x);
    [DllImport("user32.dll")] static extern uint MapVirtualKey(uint c, uint t);
    public static void ApertaTeclas(string combo)
    {
        var vks = new List<byte>();
        foreach (var p in combo.ToLower().Split(new[] { '+', ' ' }, StringSplitOptions.RemoveEmptyEntries))
        {
            byte v = 0; int n;
            if (p == "ctrl") v = 0x11; else if (p == "alt") v = 0x12; else if (p == "shift") v = 0x10; else if (p == "win") v = 0x5B;
            else if (p.Length > 1 && p[0] == 'f' && int.TryParse(p.Substring(1), out n) && n >= 1 && n <= 24) v = (byte)(0x6F + n);
            else if (p.Length == 1 && char.IsLetterOrDigit(p[0])) v = (byte)char.ToUpper(p[0]);
            if (v == 0) return; vks.Add(v);
        }
        foreach (var v in vks) keybd_event(v, (byte)MapVirtualKey(v, 0), 0, UIntPtr.Zero);
        Thread.Sleep(150);
        for (int i = vks.Count - 1; i >= 0; i--) keybd_event(vks[i], (byte)MapVirtualKey(vks[i], 0), 2, UIntPtr.Zero);
    }

    // ---------- microfones (nomes do waveIn: até 31 letras, o Jarvis procura por pedaço do nome) ----------
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct WAVEINCAPS { public ushort mid, pid; public uint ver; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string nome; public uint formatos; public ushort canais, r; }
    [DllImport("winmm.dll")] static extern uint waveInGetNumDevs();
    [DllImport("winmm.dll", CharSet = CharSet.Unicode)] static extern uint waveInGetDevCapsW(UIntPtr id, ref WAVEINCAPS c, uint tam);
    public static List<string> Microfones()
    {
        var l = new List<string>();
        for (uint i = 0; i < waveInGetNumDevs(); i++)
        {
            var c = new WAVEINCAPS();
            if (waveInGetDevCapsW((UIntPtr)i, ref c, (uint)Marshal.SizeOf(c)) == 0 && !string.IsNullOrEmpty(c.nome) && !l.Contains(c.nome.Trim())) l.Add(c.nome.Trim());
        }
        return l;
    }

    // ---------- IA que executa tarefas (CLI de cada IA, com a conta do usuário) ----------
    public static readonly string[] Agentes = { "claude", "codex", "gemini", "copilot" };
    public static string NomeAgente(string ia) { return ia == "claude" ? "Claude" : ia == "codex" ? "Codex" : ia == "gemini" ? "Antigravity" : "Copilot"; }
    static string NoPath(string nome)
    {
        var pastas = (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';').Concat(new[] {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "npm"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Microsoft", "WinGet", "Links"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".local", "bin") });
        foreach (var d in pastas) foreach (var ext in new[] { ".exe", ".cmd" })
            try { var f = Path.Combine(d.Trim(), nome + ext); if (d.Trim().Length > 0 && File.Exists(f)) return f; } catch { }
        return null;
    }
    static readonly Dictionary<string, string> agentes = new Dictionary<string, string>();
    /// Onde está o programa da IA (guardado: a página Conexões pergunta várias vezes). EsquecerAgentes() faz procurar de novo.
    public static string AgenteExe(string ia)
    {
        lock (agentes) { string v; if (agentes.ContainsKey(ia)) { agentes.TryGetValue(ia, out v); return v; } }
        var r = AcharAgente(ia); lock (agentes) agentes[ia] = r; return r;
    }
    public static void EsquecerAgentes() { lock (agentes) agentes.Clear(); }
    static string AcharAgente(string ia)
    {
        if (ia == "gemini") return NoPath("agy") ?? NoPath("gemini");
        var e = NoPath(ia); if (e != null || ia != "claude") return e;
        try  // o Claude Code que vem junto do app Claude (pasta com versão): o mais novo
        {
            var raiz = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Claude-Data");
            if (!Directory.Exists(raiz)) return null;  // só em <perfil>\claude-code (a pasta toda do app é enorme: travava a página Conexões)
            return Directory.GetDirectories(raiz).Select(d => Path.Combine(d, "claude-code")).Where(Directory.Exists)
                .SelectMany(d => Directory.GetFiles(d, "claude.exe", SearchOption.AllDirectories)).OrderBy(f => File.GetLastWriteTime(f)).LastOrDefault();
        }
        catch { return null; }
    }
    /// Instala pelo instalador oficial. Antigravity não tem instalador de linha de comando: abre a página de download.
    public static void InstalarAgente(string ia, Action<string> msg)
    {
        Log("instalar agente " + ia);
        if (ia == "gemini") { Process.Start("https://antigravity.google/download"); msg("Abri a página do Antigravity. Instale e volte aqui."); return; }
        string exe, args;
        if (ia == "codex" && NoPath("npm") != null) { exe = NoPath("npm"); args = "install -g @openai/codex"; }
        else if (ia == "codex") { exe = "powershell.exe"; args = "-NoProfile -ExecutionPolicy Bypass -Command \"irm https://chatgpt.com/codex/install.ps1 | iex\""; }
        else { exe = "winget.exe"; args = "install -e --id " + (ia == "claude" ? "Anthropic.ClaudeCode" : "GitHub.Copilot") + " --silent --accept-source-agreements --accept-package-agreements"; }
        msg("Instalando o " + NomeAgente(ia) + "… pode levar uns minutos.");
        var cod = Rodar(exe, args, Raiz, l => Log("  " + l));
        EsquecerAgentes();
        if (AgenteExe(ia) == null) throw new Exception("o instalador terminou (código " + cod + "), mas não achei o " + NomeAgente(ia) + ". Veja o log.");
    }
    /// Abre um terminal visível com o login da IA (o usuário entra na conta dele pelo navegador).
    public static void LoginAgente(string ia)
    {
        var exe = AgenteExe(ia); if (exe == null) return;
        var cmd = ia == "claude" ? "auth login" : ia == "gemini" && Path.GetFileNameWithoutExtension(exe).ToLower() == "agy" ? "login" : ia == "gemini" ? "" : "login";
        Log("login agente " + ia);
        Process.Start(new ProcessStartInfo("cmd.exe", "/k \"title Entrar no " + NomeAgente(ia) + " & \"" + exe + "\" " + cmd + "\"") { UseShellExecute = true, WorkingDirectory = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile) });
    }

    // ---------- IA local (opcional) ----------
    static string OllamaExe { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Ollama", "ollama.exe"); } }
    public static bool OllamaInstalado() { return File.Exists(OllamaExe); }
    /// O servidor do Ollama está respondendo (porta 11434)?
    public static bool OllamaNoAr()
    {
        try
        {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:11434/"); r.Timeout = 1000; r.Proxy = null;
            using (var resp = (HttpWebResponse)r.GetResponse()) return (int)resp.StatusCode < 500;
        }
        catch { return false; }
    }
    static bool ModeloInstalado(string modelo) { return File.Exists(Manifesto(modelo)); }
    // modo placa de vídeo: IA maior na placa e a voz completa (melhor pronúncia)
    public static string Processamento()
    {
        var m = Convert.ToString(ConfigEfetiva("processamento") ?? "").ToLower();
        if (m == "cpu" || m == "gpu" || m == "misto") return m;
        var v = ConfigEfetiva("placa_de_video"); return v is bool && (bool)v ? "misto" : "cpu";  // config da 1.0.91
    }
    public static bool PlacaLigada() { return Processamento() != "cpu"; }
    /// A placa só é usada de verdade se for NVIDIA com 4 GB ou mais; sem ela, o Misto fica na CPU e nada da placa é baixado.
    public static bool PlacaUsavel() { return PlacaLigada() && PlacaNvidia() && PlacaDeVideoGB() >= 3.5; }
    /// Um modelo de IA só (config "modelo_local"): o 4b é o padrão; o 9b, se a pessoa escolher. O outro é apagado.
    public const string MODELO_IA_GRANDE = "qwen3.5:9b";
    public static string ModeloAtual() { var m = Convert.ToString(ConfigEfetiva("modelo_local") ?? ""); return m == "" ? MODELO_IA : m; }
    /// As sem as recusas de fábrica, feitas por terceiros em cima do mesmo Qwen (a 9b pelo huihui-ai, a 4b pelo coder3101). Só entram se forem exatamente as que foram testadas: os números são o SHA-256 de cada parte.
    public const string MODELO_IA_LIVRE_4B = "hf.co/mradermacher/Qwen3.5-4B-heretic-GGUF:Q4_K_M";
    public const string MODELO_IA_LIVRE = "huihui_ai/qwen3.5-abliterated:9b";
    static readonly string[] LIVRE_4B_TESTADA = { "43ebd830d45f9071496bdeaa3007c133c30f9fb4744a03ef741e90992831d811", "c053dcec1473e31e361dd93e8cddcdc052b521d7d9f6086e4e6f38b657047b38", "e628b1824ca7c466087eede9a311109d3ac73cf3e66eec56210862714d32d3ee" };
    static readonly string[] LIVRE_TESTADA = { "62387fdc497bb2f700b9fc2cd81125d89d163c5dc12c14c7e15668fe1f40731f", "afb54ad43a39f947407f5cabc59856348d70e072baa5c62d436332157c151bcd", "b507b9c2f6ca642bffcd06665ea7c91f235fd32daeefdf875a0f938db05fb315", "7339fa418c9ad3e8e12e74ad0fd26a9cc4be8703f9c110728a992b193be85cb2", "f6417cb1e26962991f8e875a93f3cb0f92bc9b4955e004881251ccbf934a19d2" };
    static readonly string[] LIVRE_LISTAS = { "92a443adb124f5e805bbdee23fdb38fcd22a7bf00a1016b53f764e741369c600", "0fd32bc7087d5d054aace68b89f93818d9446e54750db6c7b67480f7c212de86" };  // a própria lista de partes de cada uma, que o Ollama novo anota junto
    public static bool ModeloLivre(string m) { return m == MODELO_IA_LIVRE || m == MODELO_IA_LIVRE_4B; }
    public static bool ModeloGrande(string m) { return m == MODELO_IA_GRANDE || m == MODELO_IA_LIVRE; }
    public static string TamanhoModelo(string m) { return ModeloGrande(m) ? "6,6 GB" : m == MODELO_IA_LIVRE_4B ? "3,1 GB" : "3,3 GB"; }
    public static string NomeModelo(string m) { return m == MODELO_IA ? "Rápida (4b)" : m == MODELO_IA_GRANDE ? "Inteligente (9b)" : m == MODELO_IA_LIVRE ? "Sem trava (9b)" : m == MODELO_IA_LIVRE_4B ? "Sem trava (4b)" : m; }
    /// O que foi baixado é o mesmo que foi testado? O Ollama confere cada parte com o número dela; aqui se confere se os números são os de sempre.
    public static bool EhATestada(string modelo, string manifesto)
    {
        var achou = Regex.Matches(manifesto, "sha256:([0-9a-f]{64})").Cast<Match>().Select(m => m.Groups[1].Value).Distinct().ToList();
        var testada = modelo == MODELO_IA_LIVRE_4B ? LIVRE_4B_TESTADA : LIVRE_TESTADA; return testada.All(achou.Contains) && achou.All(x => LIVRE_LISTAS.Contains(x) || testada.Contains(x));
    }
    static string VozCompleta { get { return Path.Combine(Modelos, "kokoro", "kokoro-v1.0.onnx"); } }  // obsoleta (a voz completa do Kokoro): só pra apagar
    /// Voz perfeita na placa (a voz que a pessoa criou, com PyTorch): processo Python à parte, bibliotecas e modelo numa pasta só dela.
    static string VozPlaca { get { return Path.Combine(Modelos, "voz_placa"); } }
    /// A voz perfeita na placa: NVIDIA com 11 GB ou mais (ela usa ~5 GB além da IA). "voz_na_placa": false desliga.
    public static bool VozPlacaServe() { var v = ConfigEfetiva("voz_na_placa"); return !(v is bool && !(bool)v) && PlacaUsavel() && PlacaDeVideoGB() >= 11; }
    public static bool VozPlacaInstalada()
    {
        return Directory.Exists(Path.Combine(VozPlaca, "libs", "torch")) && File.Exists(Path.Combine(VozPlaca, "modelo", "model.safetensors"))
            && File.Exists(Path.Combine(VozPlaca, "modelo", "audio_tokenizer", "model.safetensors"));
    }
    static void InstalarVozPlaca(Action<string> msg, Action<double> prog, double ini, double fim)
    {
        var py = Path.Combine(Py, "python.exe"); if (!File.Exists(py)) throw new Exception("O Jarvis não está instalado direito (falta o Python embutido).");
        var libs = Path.Combine(VozPlaca, "libs"); var modelo = Path.Combine(VozPlaca, "modelo"); double meio = ini + (fim - ini) * 0.6;  // bibliotecas (torch, uns 3 GB) e modelo
        if (!Directory.Exists(Path.Combine(libs, "torch")))
        {
            var nome = "Baixando a voz do Jarvis pra placa de vídeo (uns 6 GB)"; msg(nome); Directory.CreateDirectory(libs);
            int n = 0;
            var r = Rodar(py, "-m pip install --no-warn-script-location --disable-pip-version-check --upgrade --target \"" + libs + "\" -r \"" + Path.Combine(App, "voz_placa.txt") + "\" --extra-index-url https://download.pytorch.org/whl/cu128", App, l =>
            {
                var m = Regex.Match(l, "^(?:Collecting|Downloading)\\s+([A-Za-z0-9_.\\-]+)");
                if (m.Success) { n++; msg(nome + " · " + m.Groups[1].Value); prog(Math.Min(meio - 0.02, ini + n * 0.004)); }
                if (l.StartsWith("Installing collected packages")) { msg("Instalando a voz da placa de vídeo"); prog(meio - 0.01); }
            });
            if (r != 0 || !Directory.Exists(Path.Combine(libs, "torch"))) throw new Exception("Não consegui instalar as bibliotecas da voz da placa de vídeo.");
        }
        prog(meio);
        // modelo: a voz brasileira e o tokenizador de áudio (o model.safetensors de cada um é o grosso: o peso diz quanto da barra ele anda)
        var arqs = new List<string[]>();
        foreach (var f in new[] { "config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json", "chat_template.jinja" })
            arqs.Add(new[] { "https://huggingface.co/edwixx/omnivoice-brpt-v15/resolve/main/" + f, Path.Combine(modelo, f), f == "model.safetensors" ? "0.7" : "0.005" });
        foreach (var f in new[] { "config.json", "model.safetensors", "preprocessor_config.json" })
            arqs.Add(new[] { "https://huggingface.co/eustlb/higgs-audio-v2-tokenizer/resolve/main/" + f, Path.Combine(modelo, "audio_tokenizer", f), f == "model.safetensors" ? "0.27" : "0.005" });
        double total = arqs.Sum(a => double.Parse(a[2], System.Globalization.CultureInfo.InvariantCulture)), feito = 0;
        foreach (var a in arqs)
        {
            double peso = double.Parse(a[2], System.Globalization.CultureInfo.InvariantCulture), de = meio + (fim - meio) * feito / total, ate = meio + (fim - meio) * (feito + peso) / total; feito += peso;
            if (File.Exists(a[1])) continue;  // retomada: pula o que já baixou
            Directory.CreateDirectory(Path.GetDirectoryName(a[1]));
            var nome = "Baixando a voz do Jarvis pra placa de vídeo · " + Path.GetFileName(a[1]);
            Baixar(a[0], a[1] + ".parte", (f, t) => { prog(Faixa(de, ate, f, t)); if (t > 1 << 20) msg(nome + " · " + (f >> 20) + " de " + (t >> 20) + " MB"); });
            File.Move(a[1] + ".parte", a[1]);
        }
        prog(fim);
    }
    static readonly string OLLAMA_TESTE = Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_OLLAMA");  // só pros testes
    static string PastaOllama { get { return OLLAMA_TESTE ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".ollama", "models"); } }
    /// A pasta em que o Ollama anota o modelo: "nome" é dele, "dono/nome" é de terceiros, e "site/dono/nome" veio de outro site (hf.co).
    public static string CasaDoModelo(string nome, string site = "registry.ollama.ai")
    {
        var p = nome.Split('/'); var n = nome.Replace('/', Path.DirectorySeparatorChar);
        return p.Length > 2 && p[0].Contains(".") ? n : Path.Combine(site, p.Length > 1 ? n : Path.Combine("library", n));
    }
    static string Manifesto(string modelo, bool novo = false)
    {
        var p = (modelo + ":latest").Split(':'); return novo ? Path.Combine(PastaOllama, "manifests-v2", CasaDoModelo(p[0], "ollama.com"), p[1]) : Path.Combine(PastaOllama, "manifests", CasaDoModelo(p[0]), p[1]);
    }
    /// O Ollama novo anota cada modelo em duas pastas. Sobrando uma das anotações, ele segura os arquivos grandes no disco pra sempre: saem as duas.
    static bool ApagaModelo(string modelo)
    {
        bool tinha = false; foreach (var novo in new[] { false, true }) { var a = Manifesto(modelo, novo); if (File.Exists(a)) { File.Delete(a); tinha = true; } }
        return tinha;
    }
    /// As partes (arquivos em blobs) de que uma anotação do Ollama precisa. A anotação nova pode apontar pra outra anotação, guardada como parte.
    static void Partes(string anotacao, HashSet<string> r)
    {
        foreach (Match m in Regex.Matches(File.ReadAllText(anotacao), "sha256:([0-9a-f]{64})"))
        {
            if (!r.Add(m.Groups[1].Value)) continue; var f = new FileInfo(Path.Combine(PastaOllama, "blobs", "sha256-" + m.Groups[1].Value));
            if (f.Exists && f.Length < 20000) Partes(f.FullName, r);
        }
    }
    static HashSet<string> PartesEmUso()
    {
        var r = new HashSet<string>(); foreach (var p in new[] { "manifests", "manifests-v2" }) { var d = Path.Combine(PastaOllama, p); if (Directory.Exists(d)) foreach (var a in Directory.GetFiles(d, "*", SearchOption.AllDirectories)) Partes(a, r); }
        return r;
    }
    static List<string> BaixadosPeloJarvis()
    {
        var v = ConfigEfetiva("modelos_baixados") as System.Collections.IEnumerable; var r = new List<string>();
        if (v != null && !(v is string)) foreach (var o in v) r.Add(Convert.ToString(o));
        return r;
    }
    /// Limpeza: só fica no disco o que está em uso. Apaga a IA que não é a escolhida (4b ou 9b) e, sem placa que aguente, a voz da placa.
    /// Só mexe no que é do Jarvis; os arquivos grandes do modelo o Ollama limpa sozinho quando abre. Devolve os GB liberados.
    public static double LimparSobras()
    {
        double gb = 0;
        try { if (File.Exists(VozCompleta)) { gb += new FileInfo(VozCompleta).Length / 1e9; File.Delete(VozCompleta); } } catch (Exception e) { Log("limpar voz: " + e.Message); }  // obsoleta
        if (!VozPlacaServe() && Directory.Exists(VozPlaca))  // sem placa que aguente: a voz da placa (uns 6 GB) não é usada
            try
            {
                double t = 0; foreach (var f in Directory.GetFiles(VozPlaca, "*", SearchOption.AllDirectories)) try { t += new FileInfo(f).Length; } catch { }
                ApagaPasta(VozPlaca); if (!Directory.Exists(VozPlaca)) { gb += t / 1e9; Log("limpei a voz da placa (a placa não serve ou está desligada)"); }
            }
            catch (Exception e) { Log("limpar voz da placa: " + e.Message); }
        var atual = ModeloAtual();
        // nunca apaga o velho antes do novo estar pronto. Com a instalação de mentira dos testes, não encosta nos modelos de verdade do PC
        if (ModeloInstalado(atual) && (OLLAMA_TESTE != null || Environment.GetEnvironmentVariable("JARVIS_LAUNCHER_RAIZ") == null))
        {
            var baixados = BaixadosPeloJarvis();
            var doJarvis = new HashSet<string>(baixados) { MODELO_IA, MODELO_IA_GRANDE, MODELO_IA_LIVRE, MODELO_IA_LIVRE_4B };
            var velhoGpu = Convert.ToString(ConfigEfetiva("modelo_local_gpu") ?? ""); if (velhoGpu != "") doJarvis.Add(velhoGpu);  // config da 1.0.91 a 1.0.98
            foreach (var m in doJarvis)
            {
                if (m == atual) continue;
                try
                {
                    var antes = PartesEmUso(); baixados.Remove(m); if (!ApagaModelo(m)) continue;
                    antes.ExceptWith(PartesEmUso()); foreach (var x in antes) { var f = new FileInfo(Path.Combine(PastaOllama, "blobs", "sha256-" + x)); if (f.Exists) gb += f.Length / 1e9; }  // só o que nenhum outro modelo usa
                    Log("limpei o modelo " + m + " (não é o escolhido)");
                }
                catch (Exception e) { Log("limpar " + m + ": " + e.Message); }
            }
            SalvarConfig("modelos_baixados", baixados);
        }
        if (gb > 0.01) Log(string.Format("liberei {0:0.0} GB", gb));
        return gb;
    }

    public static bool ModeloIAInstalado()
    {
        return ModeloInstalado(ModeloAtual()) && (!VozPlacaServe() || VozPlacaInstalada());
    }
    public static bool PlacaNvidia()
    {
        try
        {
            using (var cls = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"))
                foreach (var n in cls.GetSubKeyNames())
                    try { using (var k = cls.OpenSubKey(n)) if (k != null && Convert.ToString(k.GetValue("ProviderName") ?? k.GetValue("DriverDesc") ?? "").ToUpper().Contains("NVIDIA")) return true; } catch { }
        }
        catch { }
        return false;
    }
    /// Memória da maior placa de vídeo, em GB (o Windows guarda no registro; o WMI erra acima de 4 GB). 0 = sem placa.
    public static double PlacaDeVideoGB()
    {
        double maior = 0;
        try
        {
            using (var cls = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"))
                foreach (var n in cls.GetSubKeyNames())
                    try { using (var k = cls.OpenSubKey(n)) { var v = k == null ? null : k.GetValue("HardwareInformation.qwMemorySize"); if (v != null) maior = Math.Max(maior, Convert.ToDouble(v) / 1073741824.0); } } catch { }
        }
        catch { }
        return maior;
    }

    public static void InstalarIA(Action<string> msg, Action<double> prog)
    {
        if (!OllamaInstalado())
        {
            msg("Baixando o motor de IA (Ollama)");
            var setup = Path.Combine(Path.GetTempPath(), "OllamaSetup.exe");
            Baixar(OLLAMA_SETUP, setup, (f, t) => prog(Faixa(0, 0.25, f, t)));
            msg("Instalando o motor de IA");
            Rodar(setup, "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-", Path.GetTempPath(), null);
            try { File.Delete(setup); } catch { }
            // o Jarvis abre o próprio servidor (só CPU, prioridade baixa): o Ollama não precisa ficar aberto com o Windows
            try { File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "Ollama.lnk")); } catch { }
            foreach (var p in Process.GetProcessesByName("ollama app").Concat(Process.GetProcessesByName("ollama"))) try { p.Kill(); } catch { }
        }
        prog(0.3);
        bool vozPlaca = VozPlacaServe() && !VozPlacaInstalada(); double fimIA = vozPlaca ? 0.6 : 1.0;  // com a voz da placa, a barra se divide entre as duas
        if (!ModeloInstalado(ModeloAtual()))
        {
            // o "ollama pull" conversa com o servidor do Ollama: sem ele no ar, dá "conexão recusada" (o instalador acabou de fechar tudo)
            Process servidor = null;
            if (!OllamaNoAr())
            {
                msg("Ligando o motor de IA");
                var psi = new ProcessStartInfo(OllamaExe, "serve") { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Raiz };
                Ambiente(psi); Log("rodando: " + OllamaExe + " serve");
                servidor = Process.Start(psi);
                for (int i = 0; i < 60 && !OllamaNoAr(); i++) System.Threading.Thread.Sleep(500);  // até 30 s pra ele responder
                if (!OllamaNoAr()) Log("o servidor do Ollama não respondeu em 30 s");
            }
            try
            {
                var faltam = new List<string>();
                if (!ModeloInstalado(ModeloAtual())) faltam.Add(ModeloAtual());
                foreach (var mod in faltam)
                {
                    { var b = BaixadosPeloJarvis(); if (!b.Contains(mod)) { b.Add(mod); SalvarConfig("modelos_baixados", b); } }  // do Jarvis: pode apagar se a pessoa trocar
                    var nome = "Baixando a IA (" + TamanhoModelo(mod) + ")";
                    msg(nome);
                    Rodar(OllamaExe, "pull " + mod, Raiz, l =>
                    {
                        var m = Regex.Match(l, "(\\d+)%");
                        if (m.Success) { prog(0.3 + (fimIA - 0.3) * int.Parse(m.Groups[1].Value) / 100.0); msg(nome + " · " + m.Groups[1].Value + "%"); }
                    });
                }
            }
            finally
            {
                if (servidor != null) try { servidor.Kill(); } catch { }
                foreach (var p in Process.GetProcessesByName("ollama")) try { p.Kill(); } catch { }
            }
        }
        var semTrava = ModeloAtual();
        if (ModeloLivre(semTrava) && ModeloInstalado(semTrava) && !EhATestada(semTrava, File.ReadAllText(Manifesto(semTrava))))
        {
            ApagaModelo(semTrava); var volta = ModeloInstalado(MODELO_IA_GRANDE) ? MODELO_IA_GRANDE : MODELO_IA; SalvarConfig("modelo_local", volta); Log("a IA sem trava do site não é a que foi testada: apaguei e voltei pra " + volta);
            throw new Exception("A IA sem trava mudou no site desde o nosso teste, então não usei. Voltei pra " + NomeModelo(volta) + ".");
        }
        if (!ModeloInstalado(ModeloAtual())) throw new Exception("Não consegui baixar o modelo de IA.");
        if (vozPlaca) InstalarVozPlaca(msg, prog, fimIA, 1.0);  // depois da IA: a voz perfeita na placa (só NVIDIA com 8 GB ou mais)
        if (!ModeloIAInstalado()) throw new Exception("Não consegui baixar a voz da placa de vídeo.");
        SalvarConfig("cerebro", "local"); prog(1.0);
        var livre = LimparSobras(); msg(livre > 0.05 ? string.Format("IA local pronta. Liberei {0:0.0} GB do que não é mais usado.", livre) : "IA local pronta");
    }

    // ---------- pastas ----------
    public static void ApagaPasta(string p)
    {
        if (!Directory.Exists(p)) return;
        for (int i = 0; i < 5; i++)
        {
            try { Directory.Delete(p, true); return; }
            catch (Exception e) { if (i == 4) Log("apagar " + p + ": " + e.Message); Thread.Sleep(400); }
        }
    }

    /// Renomear a pasta falha se algum programa está com ela aberta (antivírus olhando, janela do Explorer): tenta por uns 10 s.
    static bool TentaMover(string de, string para)
    {
        for (int i = 1; i <= 10; i++)
        {
            try { Directory.Move(de, para); return true; }
            catch (Exception e) { if (!(e is IOException || e is UnauthorizedAccessException)) throw; Log("trocar a pasta (tentativa " + i + "): " + e.Message); EncerraProcessosDoRuntime(); Thread.Sleep(1000); }
        }
        return false;
    }

    /// Último recurso: copia os arquivos novos por cima dos antigos e apaga os que não existem mais (a pasta app nunca tem dados do usuário).
    static void CopiaPorCima(string de, string para)
    {
        foreach (var f in Directory.GetFiles(de, "*", SearchOption.AllDirectories))
        {
            var alvo = Path.Combine(para, f.Substring(de.Length).TrimStart('\\'));
            Directory.CreateDirectory(Path.GetDirectoryName(alvo));
            for (int i = 0; i < 5; i++) { try { File.Copy(f, alvo, true); break; } catch (Exception e) { if (!(e is IOException || e is UnauthorizedAccessException)) throw; Thread.Sleep(500); } }
        }
        foreach (var f in Directory.GetFiles(para, "*", SearchOption.AllDirectories))
            if (!File.Exists(Path.Combine(de, f.Substring(para.Length).TrimStart('\\')))) try { File.Delete(f); } catch { }
    }

    static void CopiaPasta(string de, string para, string[] pular)
    {
        Directory.CreateDirectory(para);
        var scripts = new[] { ".bat", ".cmd", ".ps1", ".vbs" };  // o usuário final nunca recebe script
        foreach (var f in Directory.GetFiles(de)) if (!scripts.Contains(Path.GetExtension(f).ToLowerInvariant())) File.Copy(f, Path.Combine(para, Path.GetFileName(f)), true);
        foreach (var d in Directory.GetDirectories(de))
        {
            var nome = Path.GetFileName(d);
            if (pular.Contains(nome, StringComparer.OrdinalIgnoreCase)) continue;
            CopiaPasta(d, Path.Combine(para, nome), new string[0]);
        }
    }
}
