# Jarvis

Assistente de voz em português que controla o seu PC. Fale **"Ei Jarvis"** e peça: abrir programas, organizar janelas, abrir vídeos e sites, mexer no volume e na música, lembretes, clima e perguntas livres. Roda no seu computador, leve e sem usar a placa de vídeo.

### [⬇ Baixar o Jarvis para Windows](https://github.com/ferpgshy/Jarvis/releases/latest/download/Jarvis-Launcher.exe)

Um arquivo só, o `Jarvis-Launcher.exe`. Dois cliques e ele instala, atualiza e abre o Jarvis numa janela própria, sem tela preta e sem pedir administrador. Site com tudo que ele faz: **https://ei-jarvis.vercel.app**

## Windows avisou que o arquivo não é reconhecido?

O launcher ainda não tem assinatura digital paga, então o SmartScreen avisa na primeira vez. Clique em **Mais informações** e depois em **Executar assim mesmo**.

Para conferir que o arquivo é o original, compare o SHA-256 (no PowerShell: `Get-FileHash .\Jarvis-Launcher.exe`):

<!--sha-->`25DC423EBA94C4B41A8FF1F5DBD0B8597443B17129109D25B3ADD8BDEFFCF03C` (versão 1.0.21)<!--/sha-->

## O que o launcher faz

- **Instalar / Abrir / Atualizar e abrir**: o botão muda conforme o estado e mostra as novidades da versão nova.
- **Calibrar voz**: você fala "Ei Jarvis" algumas vezes e ele ajusta a sensibilidade pra sua voz.
- **Spotify (opcional)**: cole o Client ID do seu app do Spotify pra ele tocar a música exata ([como pegar](https://ei-jarvis.vercel.app/#spotify)).
- **IA local (opcional)**: instala uma IA que roda só no processador, pra perguntas e pedidos fora do comum.
- **IA que executa tarefas**: escolha Claude, Codex, Antigravity ou Copilot (ele instala e abre o login da sua conta). Aí é só falar "Ei Jarvis, pede pro Claude organizar os Downloads": a IA mostra o plano, só faz depois do seu "sim" e avisa quando termina. "Cancela" para no meio.
- **Mutar a call**: no "Ei Jarvis" ele segura a tecla de "Pressionar para silenciar" do Discord até terminar de responder, então a call não ouve o que você fala pra ele (Atalhos de voz > Mutar a call; botão pra gravar a tecla no Discord).
- **Atalhos de voz**: "clipa" aperta Alt+F8 do Medal (ou o que você cadastrar), até em jogo. Prontos pra Medal, NVIDIA e Xbox Game Bar; a tecla você marca apertando.
- **Ar LG (opcional)**: cole o token da sua conta LG ThinQ e fale "liga o ar", "ar em 23", "modo frio" ([como pegar](https://ei-jarvis.vercel.app/#ar)).
- **Configurações**: ilha (no topo, por cima de jogos, música), confirmar antes de desligar, atualizar sozinho, abrir com o Windows, microfone, cidade do clima e limite de chamadas de IA. Muda na hora.
- **Desinstalar**: remove tudo e guarda as suas configurações em `%LOCALAPPDATA%\Jarvis\dados`.

Instala em `%LOCALAPPDATA%\Jarvis`, com Python embutido (você não instala nada à mão), um atalho "Jarvis" na Área de Trabalho e no Menu Iniciar (dormindo, acorda; acordado, abre o launcher) e abertura com o Windows (dá pra desligar no launcher). Ele se atualiza sozinho.

## Para quem desenvolve

- Código do Jarvis na raiz; launcher em `launcher/` (C# + WinForms, .NET Framework 4.x, compilado com o `csc.exe` do Windows: `python launcher/compilar.py`).
- Versão num lugar só: `versao.py`. Tem que bater com o topo do `CHANGELOG.md` e com a tag `vX.Y.Z` (`python ferramentas/verificar_versao.py vX.Y.Z`).
- Publicar: `python ferramentas/publicar.py` (compila, testa, procura segredos, cria o release só com o launcher e confere o zip da tag).
- Testar o launcher sem publicar: `python ferramentas/github_falso.py` e abrir o launcher com `JARVIS_LAUNCHER_BASE=http://127.0.0.1:8765`.
- Testes: `.venv\Scripts\python -m unittest discover -s tests` · voz sintética ponta a ponta: `.venv\Scripts\python tests\voz_sintetica.py`.
- Rodar da pasta do projeto com console: `jarvis.bat` (modo texto: `jarvis.bat --texto`). A config padrão é `config.padrao.json`; a sua, o token do Spotify, o log e os modelos ficam em `dados/` (não vai pro GitHub). Ex.: `dados/config.json` (não vai pro GitHub).

## Dicas

- **Não ativa ou ativa sozinho:** no launcher, **Calibrar voz**. Música alta por cima é o que mais atrapalha.
- **Ei Jarvis, dormir** fecha só o Jarvis, nunca o PC. Pra abrir de novo, o atalho "Jarvis".
- **Cérebro** (pedidos fora dos comandos prontos), campo `cerebro` da config: `local` (IA no próprio PC, só processador, instalada pelo launcher), `claude` (usa o seu plano do Claude Code, depois de `npm install -g @anthropic-ai/claude-code` e login) ou `nenhum` (só os comandos prontos). `limite_chamadas_dia` trava o gasto.

## Achou um problema ou tem uma ideia?

[Abra uma issue](https://github.com/ferpgshy/Jarvis/issues/new). Conte o que você falou, o que ele fez e, se puder, anexe o log `%LOCALAPPDATA%\Jarvis\dados\jarvis.log` (o caminho também aparece no launcher quando dá erro).

## Créditos

Criado por [ferpgshy](https://github.com/ferpgshy). Projeto independente, sem ligação com a Marvel, o Spotify ou a Microsoft.
