// Varredura dos jogos instalados (Steam, Epic, Riot, GOG, Ubisoft, Xbox e o registro do Windows) pra aba Jogos.
// Cada jogo vira uma pasta: com qualquer programa de dentro dela aberto, o modo Misto deixa a placa de vídeo pro jogo.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Microsoft.Win32;

class Jogo
{
    public string Nome, Pasta, Origem; public bool Ativo = true, Manual;
    public bool PeloNome;  // nome tirado da pasta ("Rocketleague"): perde pro nome do registro ("Rocket League®") se os dois acharem a mesma pasta
    public Dictionary<string, object> ParaConfig() { return new Dictionary<string, object> { { "nome", Nome }, { "pasta", Pasta }, { "origem", Origem }, { "ativo", Ativo }, { "manual", Manual } }; }
    public static Jogo DeConfig(object o)
    {
        var d = o as Dictionary<string, object>; if (d == null) return null;
        Func<string, string> s = k => d.ContainsKey(k) ? Convert.ToString(d[k]) : "";
        var j = new Jogo { Nome = s("nome"), Pasta = s("pasta"), Origem = s("origem"), Ativo = !d.ContainsKey("ativo") || !(d["ativo"] is bool) || (bool)d["ativo"], Manual = d.ContainsKey("manual") && d["manual"] is bool && (bool)d["manual"] };
        return string.IsNullOrEmpty(j.Pasta) ? null : j;
    }
}

static class Jogos
{
    // ---------- lista salva na config ("jogos") ----------
    public static List<Jogo> Salvos()
    {
        var v = N.ConfigEfetiva("jogos") as System.Collections.IEnumerable; var r = new List<Jogo>();
        if (v != null && !(v is string)) foreach (var o in v) { var j = Jogo.DeConfig(o); if (j != null) r.Add(j); }
        return r;
    }
    public static bool JaProcurou() { return N.ConfigEfetiva("jogos") is System.Collections.IEnumerable && !(N.ConfigEfetiva("jogos") is string); }
    public static void Salvar(List<Jogo> js) { N.SalvarConfig("jogos", js.Select(j => j.ParaConfig()).ToList()); }

    static string Chave(string pasta) { try { return Path.GetFullPath(pasta).TrimEnd('\\', '/').ToLowerInvariant(); } catch { return (pasta ?? "").ToLowerInvariant(); } }

    /// Junta a varredura com o que já estava salvo: mantém o liga/desliga e os manuais; jogo desinstalado some.
    public static List<Jogo> Atualizar(List<Jogo> salvos, List<Jogo> achados)
    {
        var porPasta = salvos.GroupBy(j => Chave(j.Pasta)).ToDictionary(g => g.Key, g => g.First());
        var r = new List<Jogo>();
        foreach (var a in achados) { Jogo s; if (porPasta.TryGetValue(Chave(a.Pasta), out s)) a.Ativo = s.Ativo; r.Add(a); }
        foreach (var s in salvos) if (s.Manual && !r.Any(x => Chave(x.Pasta) == Chave(s.Pasta))) r.Add(s);
        return r.GroupBy(j => Chave(j.Pasta)).Select(g => g.First()).OrderBy(j => j.Nome, StringComparer.CurrentCultureIgnoreCase).ToList();
    }

    public static Jogo Manual(string caminho)
    {
        caminho = (caminho ?? "").Trim().Trim('"');
        if (File.Exists(caminho)) return new Jogo { Nome = Bonito(Path.GetFileNameWithoutExtension(caminho)), Pasta = Path.GetDirectoryName(caminho), Origem = "Adicionado por você", Manual = true };
        if (Directory.Exists(caminho)) return new Jogo { Nome = Bonito(Path.GetFileName(caminho.TrimEnd('\\', '/'))), Pasta = caminho, Origem = "Adicionado por você", Manual = true };
        return null;
    }

    // ---------- varredura ----------
    public static List<Jogo> Procurar()
    {
        var r = new List<Jogo>();
        foreach (var f in new Func<IEnumerable<Jogo>>[] { Steam, Epic, EpicPastas, Riot, Gog, Ubisoft, Xbox, Registro })
            try { r.AddRange(f().Where(j => j != null && !string.IsNullOrEmpty(j.Nome) && !NaoJogo.IsMatch(j.Nome) && Directory.Exists(j.Pasta)).Select(j => { j.Pasta = Path.GetFullPath(j.Pasta).TrimEnd('\\'); return j; })); } catch (Exception e) { N.Log("jogos: " + e.Message); }
        return r.GroupBy(j => Chave(j.Pasta)).Select(g =>
        {
            var j = g.First(); var bom = g.FirstOrDefault(x => !x.PeloNome);
            if (j.PeloNome && bom != null) { j.Nome = bom.Nome; j.PeloNome = false; }  // fica a origem da loja e o nome bonito do registro
            return j;
        }).ToList();
    }

    static readonly Regex NaoJogo = new Regex(@"redistributable|steamworks|proton|runtime|directx|vcredist|launcher|battle\.net|ea app|origin|ubisoft connect|uplay|epic games|riot client|benchmark|dedicated server|sdk|soundtrack|gamesave|vanguard|shader|anti ?cheat|battleye|easyanticheat|wallpaper engine|lively wallpaper|rainmeter", RegexOptions.IgnoreCase);

    static IEnumerable<Jogo> Steam()
    {
        var steam = Convert.ToString(Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam", "SteamPath", null) ?? "");
        if (steam == "" || !Directory.Exists(steam)) yield break;
        var libs = new List<string> { steam };
        var vdf = Path.Combine(steam, "steamapps", "libraryfolders.vdf");
        if (File.Exists(vdf)) foreach (Match m in Regex.Matches(File.ReadAllText(vdf), "\"path\"\\s+\"([^\"]+)\"")) libs.Add(m.Groups[1].Value.Replace("\\\\", "\\"));
        foreach (var lib in libs.Distinct(StringComparer.OrdinalIgnoreCase))
        {
            var apps = Path.Combine(lib, "steamapps"); if (!Directory.Exists(apps)) continue;
            foreach (var acf in Directory.GetFiles(apps, "appmanifest_*.acf"))
            {
                var t = File.ReadAllText(acf);
                var nome = Regex.Match(t, "\"name\"\\s+\"([^\"]+)\"").Groups[1].Value; var dir = Regex.Match(t, "\"installdir\"\\s+\"([^\"]+)\"").Groups[1].Value;
                if (nome == "" || dir == "" || NaoJogo.IsMatch(nome)) continue;
                yield return new Jogo { Nome = nome, Pasta = Path.Combine(apps, "common", dir), Origem = "Steam" };
            }
        }
    }

    static IEnumerable<Jogo> Epic()
    {
        var d = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "Epic", "EpicGamesLauncher", "Data", "Manifests");
        if (!Directory.Exists(d)) yield break;
        var js = new JavaScriptSerializer();
        foreach (var f in Directory.GetFiles(d, "*.item"))
        {
            Dictionary<string, object> m; try { m = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(f)); } catch { continue; }
            var nome = m.ContainsKey("DisplayName") ? Convert.ToString(m["DisplayName"]) : ""; var pasta = m.ContainsKey("InstallLocation") ? Convert.ToString(m["InstallLocation"]) : "";
            if (nome == "" || NaoJogo.IsMatch(nome)) continue;
            yield return new Jogo { Nome = nome, Pasta = pasta, Origem = "Epic Games" };
        }
    }

    /// Epic instalada por usuário (sem a pasta Manifests em ProgramData): as pastas da biblioteca "Epic Games".
    static readonly Regex NaoJogoEpic = new Regex(@"^(launcher|directxredist|epiconlineservices|epic online services)$", RegexOptions.IgnoreCase);
    static IEnumerable<Jogo> EpicPastas()
    {
        var bibs = new List<string> { Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "Epic Games"), @"C:\Program Files\Epic Games", @"C:\Program Files (x86)\Epic Games" };
        foreach (var d in DriveInfo.GetDrives().Where(x => x.DriveType == DriveType.Fixed && x.IsReady)) bibs.Add(Path.Combine(d.RootDirectory.FullName, "Epic Games"));
        foreach (var b in bibs.Distinct(StringComparer.OrdinalIgnoreCase))
        {
            if (!Directory.Exists(b)) continue;
            foreach (var g in Directory.GetDirectories(b))
            {
                var n = Path.GetFileName(g); if (NaoJogoEpic.IsMatch(n) || NaoJogo.IsMatch(n)) continue;
                yield return new Jogo { Nome = Bonito(n), Pasta = g, Origem = "Epic Games", PeloNome = true };
            }
        }
    }

    static IEnumerable<Jogo> Riot()
    {
        var d = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "Riot Games", "Metadata");
        if (!Directory.Exists(d)) yield break;
        var nomes = new Dictionary<string, string> { { "valorant", "VALORANT" }, { "league_of_legends", "League of Legends" }, { "bacon", "Legends of Runeterra" }, { "lion", "2XKO" }, { "teamfighttactics", "Teamfight Tactics" } };
        foreach (var f in Directory.GetFiles(d, "*.product_settings.yaml", SearchOption.AllDirectories))
        {
            var m = Regex.Match(File.ReadAllText(f), "product_install_full_path:\\s*\"?([^\"\\r\\n]+)"); if (!m.Success) continue;
            var prod = Path.GetFileName(f).Split('.')[0]; string nome; if (!nomes.TryGetValue(prod, out nome)) nome = Bonito(prod);
            if (prod == "riot_client") continue;
            if (Path.GetFileName(f).Contains(".pbe.")) nome += " (PBE)";
            yield return new Jogo { Nome = nome, Pasta = m.Groups[1].Value.Trim().Replace('/', '\\'), Origem = "Riot" };
        }
    }

    static IEnumerable<Jogo> Gog()
    {
        using (var k = Registry.LocalMachine.OpenSubKey(@"SOFTWARE\WOW6432Node\GOG.com\Games"))
        {
            if (k == null) yield break;
            foreach (var n in k.GetSubKeyNames()) using (var g = k.OpenSubKey(n))
                if (g != null) yield return new Jogo { Nome = Convert.ToString(g.GetValue("gameName") ?? ""), Pasta = Convert.ToString(g.GetValue("path") ?? ""), Origem = "GOG" };
        }
    }

    static IEnumerable<Jogo> Ubisoft()
    {
        using (var k = Registry.LocalMachine.OpenSubKey(@"SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"))
        {
            if (k == null) yield break;
            foreach (var n in k.GetSubKeyNames()) using (var g = k.OpenSubKey(n))
            {
                var p = g == null ? "" : Convert.ToString(g.GetValue("InstallDir") ?? "").Replace('/', '\\').TrimEnd('\\');
                if (p != "") yield return new Jogo { Nome = Bonito(Path.GetFileName(p)), Pasta = p, Origem = "Ubisoft", PeloNome = true };
            }
        }
    }

    static IEnumerable<Jogo> Xbox()
    {
        foreach (var d in DriveInfo.GetDrives().Where(x => x.DriveType == DriveType.Fixed && x.IsReady))
        {
            var x = Path.Combine(d.RootDirectory.FullName, "XboxGames"); if (!Directory.Exists(x)) continue;
            foreach (var g in Directory.GetDirectories(x)) if (!NaoJogo.IsMatch(Path.GetFileName(g))) yield return new Jogo { Nome = Bonito(Path.GetFileName(g)), Pasta = g, Origem = "Xbox", PeloNome = true };
        }
    }

    // jogos de EA, Blizzard, Rockstar, Bethesda etc. pela lista de programas instalados do Windows
    static readonly Regex Editora = new Regex(@"electronic arts|blizzard|activision|rockstar|bethesda|ubisoft|2k|bandai|capcom|square enix|sega|cd projekt|hoyoverse|mihoyo|krafton|wargaming|valve|riot|epic games|warner bros|thq|focus|paradox|devolver|kakao|nexon|garena|pubg|psyonix", RegexOptions.IgnoreCase);
    // pasta de biblioteca de jogos: vale qualquer editora (menos a pasta do próprio launcher, ex.: AppData\Local\Epic Games\Launcher)
    static readonly Regex PastaDeJogo = new Regex(@"\\(epic games|steamapps\\common|riot games|xboxgames)\\[^\\]+", RegexOptions.IgnoreCase);
    static readonly Regex PastaDeLauncher = new Regex(@"\\appdata\\|\\epic games\\launcher(\\|$)", RegexOptions.IgnoreCase);
    static IEnumerable<Jogo> Registro()
    {
        foreach (var raiz in new[] { Registry.LocalMachine, Registry.CurrentUser })
            foreach (var cam in new[] { @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", @"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall" })
                using (var k = raiz.OpenSubKey(cam))
                {
                    if (k == null) continue;
                    foreach (var n in k.GetSubKeyNames()) using (var g = k.OpenSubKey(n))
                    {
                        if (g == null) continue;
                        var nome = Convert.ToString(g.GetValue("DisplayName") ?? ""); var ed = Convert.ToString(g.GetValue("Publisher") ?? ""); var pasta = Convert.ToString(g.GetValue("InstallLocation") ?? "").Trim('"');
                        bool deJogo = PastaDeJogo.IsMatch(pasta) && !PastaDeLauncher.IsMatch(pasta);
                        if (nome == "" || pasta == "" || !(Editora.IsMatch(ed) || deJogo) || NaoJogo.IsMatch(nome) || g.GetValue("SystemComponent") != null) continue;
                        yield return new Jogo { Nome = nome, Pasta = pasta.TrimEnd('\\'), Origem = ed };
                    }
                }
    }

    static string Bonito(string s)
    {
        s = Regex.Replace(s ?? "", @"[_\-.]+", " ").Trim(); if (s == "") return s;
        return string.Join(" ", s.Split(' ').Where(p => p != "").Select(p => p.Length > 3 && p.ToUpper() == p ? p : char.ToUpper(p[0]) + p.Substring(1)));
    }

    /// Ícone do jogo: o .exe maior da pasta (até 3 níveis). Sem .exe, null.
    public static Icon Icone(string pasta)
    {
        try
        {
            string melhor = null; long tam = 0; var fila = new Queue<Tuple<string, int>>(); fila.Enqueue(Tuple.Create(pasta, 0)); int vistos = 0;
            var ruim = new Regex(@"unins|crash|setup|redist|helper|report|update|launcher|eac|easyanticheat|be_service|cef|vc_|dxsetup|install", RegexOptions.IgnoreCase);
            while (fila.Count > 0 && vistos < 400)
            {
                var a = fila.Dequeue(); vistos++;
                foreach (var f in Directory.GetFiles(a.Item1, "*.exe")) { var fi = new FileInfo(f); if (!ruim.IsMatch(fi.Name) && fi.Length > tam) { tam = fi.Length; melhor = f; } }
                if (a.Item2 < 3) foreach (var d in Directory.GetDirectories(a.Item1)) fila.Enqueue(Tuple.Create(d, a.Item2 + 1));
            }
            return melhor == null ? null : Icon.ExtractAssociatedIcon(melhor);
        }
        catch { return null; }
    }
}
