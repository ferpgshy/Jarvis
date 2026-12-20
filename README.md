# Jarvis

Assistente de voz em português que controla o seu PC. Fale **"Ei Jarvis"** (ou "Eaê Jarvis", "Olá Jarvis", "Fala Jarvis", "Coé Jarvis", até "Djárvis" ou "Jarvis?": um detector próprio treinado no português, com conferência pela transcrição) e peça: abrir programas, organizar janelas, abrir vídeos e sites, mexer no volume e na música, clipar o jogo, ar-condicionado, timer, alarme, cronômetro, lembretes, anotações, ditado, mensagens no Discord e no WhatsApp, FPS e temperatura, clima e perguntas livres. Fale do seu jeito, com "pra mim", "por favor" ou inglês no meio ("dá um skip"). Roda no seu computador, leve e sem usar a placa de vídeo.

### [⬇ Baixar o Jarvis para Windows](https://github.com/ferpgshy/Jarvis/releases/latest/download/Jarvis-Launcher.exe)

Um arquivo só, o `Jarvis-Launcher.exe`. Dois cliques e ele instala, atualiza e abre o Jarvis numa janela própria, sem tela preta e sem pedir administrador. Site com tudo que ele faz: **https://ei-jarvis.vercel.app**

## Windows avisou que o arquivo não é reconhecido?

O launcher ainda não tem assinatura digital paga, então o SmartScreen avisa na primeira vez. Clique em **Mais informações** e depois em **Executar assim mesmo**.

Para conferir que o arquivo é o original, compare o SHA-256 (no PowerShell: `Get-FileHash .\Jarvis-Launcher.exe`):

<!--sha-->`43FD8BC7DF626E3DC18408C82DC1906407754EBA4B967A0E4468A35B6D7FFF41` (versão 2.2.2)<!--/sha-->

## O que o launcher faz

- **Instalar / Abrir / Atualizar e abrir**: o botão muda conforme o estado e mostra as novidades da versão nova.
- **Launcher**: menu na lateral (Início, IA local, Conexões, Configurações); o Início mostra o que está configurado e o que falta, cada item com o botão pra resolver.
- **Calibrar voz** (obrigatório no primeiro uso, leva 1 minuto): você fala "Ei Jarvis" algumas vezes e ele ajusta a sensibilidade pra sua voz. Com **Só a minha voz** ligado, ele guarda a sua impressão de voz e ignora outras pessoas (na call, na live, no vídeo). Se o "Ei Jarvis" sair fraco mas a voz for claramente a sua, ele atende mesmo assim.
- **Voz do Jarvis**: uma voz só, a do Jarvis, em qualquer PC: na CPU fala a versão leve (treinada a partir da voz completa, uns 60 MB, cada frase em menos de 0,2 s). Com placa NVIDIA de 11 GB ou mais (modo Misto ou Só placa), ela fala na versão completa, mais natural, gerada na placa; com jogo aberto ou placa ocupada, volta pra versão leve na CPU na hora, e se a placa demorar numa frase, aquela frase sai na leve (o Jarvis nunca fica mudo esperando). O launcher baixa uns 6 GB pra isso e apaga se você sair da placa. Em Configurações → Voz, o microfone é uma caixa de seleção (Padrão do Windows ou qualquer um) e o volume é um controle deslizante, de 5 em 5.
- **Ver o núcleo**: mostra, dentro do launcher, a esfera de 640 neurônios com núcleo de energia, órbitas e anel que reage ao som; ela muda com o que o Jarvis está fazendo (ouvindo, pensando, falando, erro). Dá pra soltar na área de trabalho, ou pedir por voz: "mostra o núcleo".
- **Procurar atualização**: confere na hora, além da verificação automática.
- **Spotify (opcional)**: cole o Client ID do seu app do Spotify pra ele tocar a música exata ([passo a passo com prints](https://ei-jarvis.vercel.app/#spotify)).
- **Curtidas do zero**: "inicia do zero as músicas curtidas", "toca minhas curtidas do começo", "recomeça as curtidas": toca da primeira, em ordem, com o aleatório desligado. Vale também pra playlist e álbum ("toca a playlist treino do começo").
- **Discord por voz (opcional)**: "entra na call casa", "sai da call", "me muta", "quem tá na call?", "abaixa o Fulano", sem abrir nada e até com jogo aberto. Usa o canal local oficial do Discord: em Conexões → Discord, crie um app grátis, cole o ID do aplicativo e autorize, sem senha nem chave secreta ([passo a passo com prints](https://ei-jarvis.vercel.app/#discord-tutorial); `discord_client_id`).
- **Ilha com a cara de cada app**: no Spotify a ilha pega a cor da capa, com barras que seguem o som de verdade, progresso, coração e volume; na call do Discord mostra quem está nela e quem está mudo; na pesquisa, as páginas lidas e a resposta. Com jogo aberto, tudo vira uma linha só.
- **IA local (parte do Jarvis)**: vem junto na instalação (uns 4 GB, uma vez só) e quem já tinha o Jarvis recebe na próxima atualização. Roda só no processador, pra perguntas e pedidos fora do comum.
- **Abrir o Jarvis**: "abre o Jarvis", "abre o app do Jarvis" ou "abre suas configurações" abrem o launcher.
- **Cérebro e placa de vídeo**: em Configurações → Cérebro você escolhe a IA (**Rápida, 4b**, o padrão, 3,3 GB; ou **Inteligente, 9b**, 6,6 GB) e onde ela roda: **Misto** (padrão: usa a placa NVIDIA quando ela está livre e volta pra CPU com jogo ou placa ocupada), Só placa ou Só CPU (zero VRAM). Sem placa NVIDIA, fica tudo na CPU. Na placa, a primeira palavra sai em 0,2 s (1,7 s na CPU). O launcher mantém só o que está em uso: trocou de 4b pra 9b, ele apaga a 4b (e vice-versa); saiu da placa, apaga o que era só dela (`modelo_local`, `processamento`: cpu, misto ou gpu).
- **Abrir jogos por voz**: "abre o Rocket League", "abre o Forza": jogos da Epic e da Steam abrem pela própria loja, mesmo sem atalho no Menu Iniciar.
- **Aba Desempenho**: mostra ao vivo (a cada 1,5 s) o que o Jarvis usa do seu PC: processador, RAM, memória reservada, uso e memória da placa de vídeo (dedicada e compartilhada), disco lendo e gravando, energia (nível como no Gerenciador de Tarefas e os watts da placa NVIDIA, medidos) e o armazenamento de cada parte (programa, Python, vozes, IA, seus dados) com o espaço livre. Tem a divisão por parte (Jarvis, voz na placa, IA local), linha do tempo de cada número e quanto tempo ele está aberto. A página só mede enquanto está aberta (custa uns 0,2% do processador).
- **Aba Jogos**: o launcher acha sozinho os jogos instalados (Steam, Epic, Riot, GOG, Ubisoft, Xbox e outros pelo Windows) e você pode adicionar qualquer um pelo .exe ou pela pasta. No modo Misto, com um jogo ligado da lista aberto, mesmo em janela, a IA vai pra CPU e a placa fica toda pro jogo (`jogos`): em até 10 s depois do jogo abrir, a IA e a voz que estavam carregadas saem da placa. Com a placa ocupada por qualquer programa, ele também passa pra CPU. E você escolhe o que acontece com outras IAs abertas (Claude, ChatGPT, Gemini, Copilot, LM Studio, ComfyUI, Stable Diffusion...): na chave **Outras IAs abertas liberam a placa**, ligada, o Jarvis usa só a CPU enquanto elas estão abertas; desligada (padrão), ele segue na placa e só sai se ela ficar ocupada de verdade (`outra_ia`: cpu ou placa).
- **Modo conversa**: num bate-papo com a IA, ele continua ouvindo sem "Ei Jarvis" até você ficar uns segundos quieto, dizer "valeu", "tchau" ou "chega", ou pedir um comando. A IA lembra do que já foi dito na conversa ("e ele?", "qual dos dois?") até você encerrar ou passar 3 minutos sem falar; nada disso vai pro disco. Só a sua voz continua o papo (`modo_conversa`, `papo_segundos`).
- **Seu nome**: no Início do launcher, o campo **Seu nome** (com borda em destaque enquanto está vazio). O Jarvis te chama por ele de vez em quando, sem forçar: no máximo uma resposta a cada quatro, nunca seguidas, dentro da frase ("..., Ana.") e nas despedidas ("Falou, Ana!"). Fica só no seu PC (`nome_usuario`).
- **Ajudar a melhorar o Jarvis (opcional)**: na primeira vez ele pergunta. Com o seu sim, manda os erros do programa, o texto dos pedidos que não entendeu e um resumo só com números de como ele foi chamado (nunca a voz; nome de usuário, e-mails, links e números longos saem antes). Liga e desliga no launcher, em Configurações.
- **Ícone na bandeja**: o Jarvis fica perto do relógio. Passando o mouse mostra a versão; clique direito abre o launcher ou fecha o Jarvis (`icone_bandeja` desliga).
- **IA que executa tarefas**: escolha Claude, Codex, Antigravity ou Copilot (ele instala e abre o login da sua conta). Aí é só falar "Ei Jarvis, pede pro Claude organizar os Downloads": a IA mostra o plano, só faz depois do seu "sim" e avisa quando termina. "Cancela" para no meio.
- **Mutar a call**: no "Ei Jarvis" ele aperta o atalho de mutar do Discord e aperta de novo quando entende o pedido (modo Alternar), ou segura o "Pressionar para silenciar" (modo Segurar). Em Atalhos de voz > Mutar a call.
- **Atalhos de voz**: "clipa" aperta Alt+F8 do Medal (ou o que você cadastrar), até em jogo. Prontos pra Medal, NVIDIA, AMD, Xbox Game Bar e Steam (ele pergunta antes de trocar os seus); a tecla você marca apertando. Entende pelo sentido: "salva essa jogada", "faz um clipe dos últimos 30 segundos", "marca esse momento", "encerra a gravação" e mais de 200 outros jeitos.
- **Ar LG (opcional)**: cole o token da sua conta LG ThinQ e fale "liga o ar", "ar em 23", "modo frio" ([passo a passo com prints](https://ei-jarvis.vercel.app/#ar)).
- **Configurações**: ilha (no topo, por cima de jogos, com ícone real dos apps e capa da música; tema escuro, claro ou automático (segue o Windows); tamanho pequeno, normal ou grande, que também muda o núcleo), confirmar antes de desligar, atualizar sozinho, abrir com o Windows, microfone, cidade do clima e limite de chamadas de IA. Muda na hora.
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

- **Interromper:** chame "Ei Jarvis" enquanto ele pensa ou fala e ele corta na hora pra te ouvir. "Esquece", "para de falar", "chega" e "cancela" param o que ele estiver fazendo.
- **Reunião:** "cria uma reunião" abre um Meet novo e deixa o link copiado (Ctrl+V cola).
- **Contas:** "quanto é 32 vezes 1500", "15% de 200", "seno de 30" respondem na hora. Conta mais difícil (equação, derivada, integral, limite, juros) vai pra IA, que monta a expressão; quem calcula é o Jarvis, sem chute.
- **Cotação de verdade:** "quanto tá o dólar?", "100 dólares em reais", "50 reais em euro", "quanto tá o bitcoin?": vem na hora da AwesomeAPI (e, se ela cair, da referência do dia do open.er-api), grátis e sem chave. Dólar, euro, libra, peso argentino, iene, franco, yuan, dólar canadense e australiano, bitcoin e ethereum. Sem internet ele diz que não conseguiu ver: nunca chuta.
- **Não inventa:** valor que muda (preço, placar, notícia) não vai pra IA: ele diz que não tem o número certo e pergunta se pode pesquisar no Google; o "sim" abre a pesquisa de verdade. Pergunta de fato ("quem ganhou a Copa de 2002?", "o que é Ouroboros?") é respondida só com o resumo da Wikipédia; sem texto que sirva, ele diz que não sabe. Curiosidade sai de um artigo destacado da Wikipédia, e nome de filme, música ou livro indicado é conferido lá antes de ele falar. Ele nunca diz que pesquisou ou que vai avisar depois.
- **Pesquisa escondida:** "pesquisa quem foi Santos Dumont" lê a Wikipédia por trás e responde falando, sem abrir o navegador; "abre aí" abre a página depois. Se a Wikipédia não responde, ou se você pede Google, imagem, preço ou notícia, ele abre o navegador (`pesquisa_escondida`).
- **Relógio:** "timer de 5 minutos pro miojo", "quanto falta?", "pausa o timer", "adiciona 2 minutos no timer". "Me acorda às 7", "alarme de segunda a sexta às 6", "alarme todo dia às 7"; quando tocar, "soneca" ou "mais 5 minutos" adiam e "ok" ou "desliga o alarme" param. "Me lembra às 3 de ligar pro João", "me lembra de tirar a pizza em 15 minutos". Cronômetro: "inicia o cronômetro", "marca uma volta", "quanto tempo passou?", "para o cronômetro", "zera". "Quais alarmes eu tenho?" lista tudo. Timers e alarmes continuam marcados se o Jarvis fechar ou atualizar.
- **Contagem na ilha:** com timer ou cronômetro rodando, a ilha mostra o tempo no topo da tela, até por cima do jogo (dá pra desligar: `contagem_na_ilha` na config).
- **Anotações:** "anota: comprar ração", "o que eu anotei?", "apaga a última anotação", "apaga a anotação do boleto". Ficam em `dados/notas.json`.
- **Área de transferência:** "lê o que eu copiei", "o que eu copiei antes?", "copia de novo o anterior", "copia isso" (o selecionado), "copia o que você falou". O histórico (10 últimos) fica só na memória; senha copiada de gerenciador de senhas é ignorada.
- **Jogo e PC:** "quantos FPS?" (lê o RivaTuner/MSI Afterburner, sem tocar no jogo), "qual o ping?", "temperatura da placa de vídeo". Avisa sozinho se a placa passar de 85 graus ou o processador de 90 (`limite_temp_gpu`, `limite_temp_cpu`, `avisar_temperatura`).
- **Arquivos:** "abre o último download" (programa baixado só abre depois do seu sim), "qual foi o último download?", "mostra onde salvou", "procura o arquivo relatório final".
- **Ditado:** "Ei Jarvis, escreve" e ele digita tudo que você falar onde estiver o cursor, até você dizer "pronto". "Apaga isso" desfaz a última frase, "nova linha" pula linha. Com jogo em tela cheia, não digita.
- **Mensagens:** "manda no Discord pro João que tô chegando", "manda no zap pra Maria: bom dia". Sem dizer o app ("manda mensagem pro Léo dizendo que já vou", "avisa a Maria que cheguei"), ele pergunta se é no Discord ou no WhatsApp, e pergunta também a pessoa ou o recado que faltar. Ele abre a conversa, escreve, lê pra você e só manda depois do seu "sim". No Discord confere se abriu a conversa certa; fora de jogo apenas.
- **Resumo do dia:** "o que eu fiz hoje?", "quanto tempo eu joguei hoje?", "o que eu mais ouvi hoje?", "e ontem?". Ele anota o programa da frente a cada 15 s (parado não conta) e a música tocando, em `dados/diario`, só no seu PC, por 30 dias.
- **Modo spike (Valorant):** "modo spike" liga, "desliga o modo spike" desliga. Com o Valorant na frente, ele lê só o topo da tela (20 vezes por segundo, ~0,5 ms de processador cada) e, quando aparece o ícone da spike plantada (ele confere o formato do ícone, não só a cor), mostra os 45 s na ilha, com uma barra dos últimos 12 s marcando até quando dá pra desarmar inteiro e com meia, e uma frase com o tempo que sobra pra cada um: "DEFUSA AGORA" (último momento de começar o defuse inteiro), "só com meia" e "FOGE", com a voz avisando cada um. Tempos em `spike_defuse` (7) e `spike_folga` (1); o tempo até explodir (45 s) se ajusta sozinho: é a média das últimas 5 explosões medidas, do plant detectado até a explosão (`spike_medidas`). Medido em partida: erra uns 0,05 s, sempre mostrando um pouco menos de tempo do que sobra. Enquanto a ilha está aberta por cima do ícone, ele lê a janela do jogo (que vem sem a ilha) em vez da tela. Quando o round acaba e o relógio da rodada volta, a ilha some na hora. Funciona em qualquer resolução e proporção (16:9, 16:10, 4:3 esticado ou com faixas, 21:9, 32:9), em janela e em qualquer monitor. Use o Valorant em janela sem bordas ou tela cheia comum. **A Riot não permite timer de spike em partida: pode dar punição na conta. Vem desligado e é por sua conta.**
- **Qual música é essa?**: quando o Windows não sabe o nome (Instagram, vídeo, jogo, alguém tocando perto), ele ouve o som do PC e, se o PC estiver quieto, o microfone, e reconhece a música com a capa na ilha. Também entende "reconhece essa música" e "dá um shazam". A impressão digital do som é calculada no PC e só ela vai pro reconhecimento gratuito do Shazam; o áudio não sai do PC (`reconhecer_musica`).
- **Música sem nome:** "coloca uma música" continua de onde parou, diz o que está tocando e mostra a capa.
- **Música aleatória:** "toca uma música aleatória" sorteia uma das suas curtidas e liga o aleatório. Na primeira vez o Spotify pede pra você autorizar a leitura das curtidas.
- **Continuar:** depois de "aumenta o Spotify", "aumenta mais" ou "abaixa" continuam no Spotify (o mesmo vale pro ar).

- **Não ativa ou ativa sozinho:** no launcher, **Calibrar voz**. Música alta por cima é o que mais atrapalha.
- **Ei Jarvis, dormir** fecha só o Jarvis, nunca o PC. Pra abrir de novo, o atalho "Jarvis".
- **Cérebro** (pedidos fora dos comandos prontos), campo `cerebro` da config: `auto` (padrão: liga a IA local sozinho quando ela está instalada), `local` (IA no próprio PC, só processador, instalada pelo launcher), `claude` (usa o seu plano do Claude Code, depois de `npm install -g @anthropic-ai/claude-code` e login) ou `nenhum` (só os comandos prontos). `limite_chamadas_dia` trava o gasto.

## Achou um problema ou tem uma ideia?

[Abra uma issue](https://github.com/ferpgshy/Jarvis/issues/new). Conte o que você falou, o que ele fez e, se puder, anexe o log `%LOCALAPPDATA%\Jarvis\dados\jarvis.log` (o caminho também aparece no launcher quando dá erro).

## Créditos

Criado por [ferpgshy](https://github.com/ferpgshy). Projeto independente, sem ligação com a Marvel, o Spotify ou a Microsoft.
