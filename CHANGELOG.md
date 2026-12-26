# Novidades do Jarvis

## 2.7.8
- Chat: **ele cria imagem e vídeo**, na sua placa de vídeo, sem site, sem conta e sem limite por dia. Pede do seu jeito: "cria uma imagem de um gato astronauta", "desenha um tatu de skate", "faz uma logo pra padaria Pão Quente", "faz um vídeo de um guaxinim nos girassóis". Ela aparece se formando, com a porcentagem.
- Depois é só conversar: "agora de noite", "tira o chapéu", "faz outra", "gera mais 3", "anima essa". Dá pra ver grande, copiar e salvar em Downloads. O vídeo tem 5 segundos, sai em MP4 e não tem som.
- O gerador é um download à parte, e só baixa se você clicar: 7,5 GB pra imagem (6,6 GB em placa que não é NVIDIA) e mais 9,8 GB pro vídeo. O cartão mostra o que você ganha e o que perde, e quando termina ele faz o seu pedido sozinho, mesmo com a janela fechada. Dá pra parar, continuar de onde estava e tirar do PC em Skills e agentes, Imagem e vídeo.
- Imagem pede placa de vídeo com 6 GB ou mais. Vídeo pede NVIDIA com 8 GB ou mais. Os dois pedem 16 GB de RAM. Se o seu PC não aguenta, ele diz na hora. Com jogo aberto ele não cria, e se você abrir um no meio, ele para.
- Por voz também: "Ei Jarvis, cria uma imagem de um leão de coroa" abre o chat já com ela se formando. E funciona no Acesso remoto, do celular.
- Chat: **entende melhor pergunta comprida**. Contou uma história e perguntou no fim, pediu correção só com uma palavra no final do texto ou mandou um boato perguntando se procede: ela escolhia o caminho errado em alguns casos, e agora confere antes de responder.
- Chat: a conversa acompanha a resposta até o fim enquanto você está embaixo. Antes, um cartão grande que chegava de uma vez fazia ela parar de rolar. Rolou pra cima, ela fica onde você deixou.

## 2.7.7
- **Acesso remoto**: o chat e o Code do seu PC no celular e em qualquer navegador, em ei-jarvis.vercel.app/app. É o mesmo chat: conversas, projetos, agentes, memória e Code aparecem iguais nos dois, na hora, em qualquer tamanho de tela. O que você começa num lugar continua no outro.
- Quem responde é o seu PC, então ele precisa estar ligado, com internet e com o Jarvis aberto. A tela mostra tudo isso: a IA que está rodando, se é na placa ou no processador, memória, bateria, a velocidade da internet de lá e o tempo de resposta. E avisa quando algo de lá está deixando lento.
- **Tudo cifrado de ponta a ponta**: o site carrega pedaços fechados e não consegue ler. Ter a sua conta não basta pra entrar: cada aparelho precisa ser permitido na frente do PC, por QR ou conferindo um número de 6 dígitos. Tirar um aparelho vale na hora.
- Conversa por voz e ditado funcionam com o microfone do celular, e a prévia do Code aparece ao vivo, com toque, rolagem e teclado.
- O botão **Acesso remoto** fica no menu da janela do Jarvis, na lateral do chat e no ícone perto do relógio. Também dá pra pedir: "Ei Jarvis, abre o acesso remoto", "quero usar o chat no celular", "mostra o QR". Ali ficam o QR, o endereço, o passo a passo e quem já pode entrar.
- Vem ligado. Sem conta no PC ele não faz nada, e dá pra desligar nessa mesma página.
- Code: a pasta onde o Jarvis guarda as suas conversas e chaves não pode mais virar projeto, nem ser lida por um.

## 2.7.6
- Chat: **sem fonte, ela responde do mesmo jeito**, com um aviso grande em cima: não tem fonte e a IA pode estar delirando. Acabou o "não achei uma fonte, então não vou chutar". Vale também sem internet e nos agentes. Quando só uma parte ficou sem fonte, o resto vem conferido e essa parte vem marcada.
- Chat: **ela agora entende o que você pediu**. "Refine e melhore essas instruções", com um texto colado embaixo, volta com o texto refinado. Antes ela saía pesquisando na internet as palavras do texto. O que manda é o que você escreveu em volta, e o texto colado é só material: ordem, pergunta ou lembrete que estiver dentro dele não vale.
- Quando o pedido não é óbvio, a própria IA decide o que você quer antes de responder, em menos de meio segundo. Na prova com 320 pedidos escritos sem ver as regras, a Gemma de 12b acertou 98%.
- Chat: pediu pra melhorar um prompt ou umas instruções, ele volta pronto pra colar: objetivo, regras em tópicos e o modelo da resposta, sem perder nenhuma ordem sua.
- Chat: **análise do que você colou**. "Falta alguma coisa?", "tá bom assim?", "tem regra brigando com outra?", "o que esse aviso quer dizer?" são respondidos lendo o seu texto, com o trecho citado e a conta feita passo a passo.
- Chat: pediu pra melhorar e esqueceu de colar o texto, ela pede. Texto grande volta inteiro, e o que não cabe de uma vez ela avisa e pede em partes. Antes podia voltar cortado no meio.
- Chat: contou a história toda e perguntou no fim, ela pesquisa a pergunta. Antes procurava pelas primeiras frases.
- Chat: em Skills e agentes, depois de abrir Conexões uma vez, as outras abas não trocavam a tela. Agora trocam.

## 2.7.5
- Chat e Code: **a resposta não trava mais no meio**. Em placa de vídeo onde só cabia uma resposta por vez, a IA parava pra conferir a primeira frase e ficava esperando por ela mesma pra sempre, e as outras conversas esperavam junto. Quem usa uma IA de 9b ou 12b numa placa de 12 GB era quem mais via isso.
- Chat e Code: **duas conversas respondendo ao mesmo tempo em mais PCs**. Com a Gemma de 12b numa placa de 12 GB, por exemplo, as duas escrevem juntas sem perder velocidade. Antes uma esperava a outra.
- Chat e Code: **aviso grande de fila**. Quando não cabe mais uma, a conversa mostra que está na fila, quem está na frente (com botão pra abrir), há quanto tempo espera e por que existe fila, com os números do seu PC. A vez chega sozinha, mesmo com a janela fechada.
- Chat e Code: trocou pra uma IA mais leve, o Jarvis passa a aceitar duas juntas sem precisar reiniciar.
- Clicou em Parar, a IA para mesmo. Antes, em alguns casos, ela continuava escrevendo pra ninguém e ocupando a placa.

## 2.7.4
- Chat e Code: **chat pai**. Cada projeto ganhou um chat que administra os outros. Você pede tudo de uma vez, do seu jeito ou em lista, e ele divide em até 6 tarefas, abre um chat filho pra cada uma, com o agente certo, acompanha, confere tudo junto no fim e conta o que ficou pronto de verdade.
- Dá pra falar com ele enquanto os outros trabalham: "como tá?", "tira a 3", "fala pro checkout aceitar boleto", "também cria o rodapé", "para tudo". Ninguém para por causa disso, e a resposta vem na hora.
- Quer ver antes de começar? "Me mostra o plano primeiro" traz as tarefas paradas, pra você mudar e mandar começar.
- Se um filho dá errado ou precisa de uma resposta sua, os outros seguem. E se a luz cair, todos continuam de onde estavam.
- No fim ele sugere o próximo passo só quando tem motivo, e diz qual é: um arquivo grande demais, um projeto sem teste, uma skill que combina.
- Na lateral, o chat pai fica no topo do projeto, com os filhos dentro dele. Escreveu três pedidos ou mais numa sessão comum, ele oferece dividir.
- Chat: pediu lista de compras, treino, cronograma ou checklist, já vem preenchido, com itens e quantidades. Antes às vezes vinha um modelo com [item 1], [item 2] pra você completar.
- Sete agentes novos que já vêm prontos: Front-end, Back-end, Designer, Testes, Consertos, Segurança e Redator.

## 2.7.3
- Code: **cada pasta agora é um projeto**. Na lateral fica o nome da pasta e, embaixo, as sessões dela. A página do projeto tem instruções, agentes, skills, arquivos e memória só dali, igual aos projetos do chat. As sessões que você já tinha entraram sozinhas no projeto da pasta delas.
- Code: "Sessão nova" começa vazia. Antes ela já abria com a última pasta escolhida e com um texto escrito.
- Chat e Code: **ele recomenda a skill certa pra tarefa**. Enquanto você escreve, aparece em cima do campo a skill que ajuda naquilo: checkout, animação, teste, currículo, planilha, viagem e mais 35 atividades. Você usa, lê antes ou dispensa. O que você escreve não sai do PC. Dá pra desligar em Skills e agentes.
- Chat: projeto do chat também ganhou agentes e skills só dele.
- Chat: em Skills e agentes, a loja com mais de 500 agentes prontos aparece de cara, com o total no título.
- Chat e Code: trocou de IA, a antiga sai do PC na hora, e a tela diz qual saiu e quantos GB liberou. Antes ela só saía quando a janela do Jarvis abria de novo ou se atualizava. Se ele estiver falando com a antiga naquele momento, ela sai depois.
- Jarvis na janela: ao limpar a IA antiga, os arquivos grandes saem junto. Antes eles podiam ficar no disco até o motor de IA reiniciar.

## 2.7.2
- Chat: **a memória funciona sozinha**. Contou algo de você numa conversa ou no Code, ele dá uma nota de importância de 1 a 5 e guarda o que vale, com o botão Desfazer. A nota aparece em cada memória, sobe quando você repete ou quando ela ajuda numa resposta, e dá pra mudar na mão. Saúde, religião, política, dinheiro e intimidade ele sempre pergunta antes. Senha e documento ele nunca guarda.
- Chat: **perguntas pra ele te conhecer**. São 15, levam uns 3 minutos, e cada resposta vira memória na hora. Um aviso aparece na conversa nova até você responder ou dispensar. Dá pra pular, parar no meio, continuar e mudar depois, em Memória.
- Chat: ele só usa a memória que tem a ver com a pergunta. "Bom dia" não vira mais conversa sobre o seu trabalho. E o que você não come é conferido na resposta: se escapar, ele refaz ou avisa.
- Chat: **loja de agentes**, com mais de 500 do [LobeHub](https://github.com/lobehub/lobe-chat-agents), um catálogo aberto (licença MIT), em português.
- Chat: **loja de skills**, ligada ao [skills.sh](https://www.skills.sh), o catálogo aberto do padrão SKILL.md. Antes de ligar você lê o que a skill manda, quem fez, quantas pessoas instalaram e o resultado das auditorias. Programa que vem dentro de skill nunca roda.
- Chat: a conversa ocupa a tela toda, sem as faixas vazias dos lados.
- Chat e Code: escolher a IA ficou simples. Cada uma tem uma frase, barras de rapidez, conversa, Code e voz, e a que combina com o seu PC vem marcada. Os outros botões embaixo da mensagem (anexo, agente, jeito de responder, permissão) abrem painéis no mesmo desenho, que dá pra usar pelo teclado.
- Chat: em Skills e agentes, os buscadores, o Chrome e os servidores MCP agora ficam na aba Conexões.
- Jarvis na janela: a página IA local mostra as notas em barras, e em Configurações tem o interruptor "Guardar sozinho o que importa".
- PrintScreen: com o PC muito ocupado, o Jarvis podia segurar a área de transferência por um instante, e o print não era copiado. Agora ele não encosta nela quando o que tem lá é imagem, e quando é texto tenta de novo em vez de insistir.

## 2.7.1
- Você escolhe a IA, entre sete: Qwen 3.5 de 4b e de 9b, Gemma 4 do Google, Ornith 1.5, Bonsai 2 e duas sem trava. São abertas, de graça e rodam no seu PC. Todas fizeram a mesma prova: 30 perguntas no chat, 8 pedidos no Code e 32 por voz. Cada cartão diz o que ganha, o que perde, a nota e se cabe na sua placa.
- Página nova na janela do Jarvis: **IA local**. No chat e no Code, o botão com o nome da IA, embaixo da mensagem, faz a mesma troca.
- Trocar não deixa mais você sem IA: a de hoje continua funcionando enquanto a nova baixa, e só sai do PC quando a nova está pronta. Dá pra parar no meio, e o download continua de onde parou.
- Se a IA nova precisa de um Ollama mais recente, o Jarvis atualiza sozinho. Se o download falha, ele mostra o motivo de verdade.
- Chat: fonte marcada como `[1, 3]` é entendida. Antes a frase era cortada, e resposta certa virava "não achei".
- Chat: pensamento em inglês que escapava no meio da resposta é cortado. Se a IA já respondeu e fica pensando em voz alta, o Jarvis para ali, em vez de esperar uns 20 segundos à toa.
- Voz: ele não diz mais que fez uma coisa sem ter feito. "Bloqueei o computador", sem ação nenhuma por trás, vira "Isso eu ainda não sei fazer".
- Voz: "como é que tá a memória do pc", "quanto de RAM tá usando", "o pc tá pesado?" e mais de 50 jeitos de perguntar viraram regra, e o número é medido na hora. Antes ia pra IA, e ela podia inventar.
- Code: IA que trava repetindo a mesma coisa é percebida em um segundo, e o Jarvis pede de novo. Antes ficava mais de um minuto parado e vinha vazio.
- Code: em "Só planejar", ele sempre termina com o plano, e não com "Não mudei nenhum arquivo". Se a IA gasta os passos procurando, ou termina sem escrever nada, o Jarvis manda parar e escrever com o que já leu. Com pergunta é igual, e pergunta não cria mais arquivo de teste no projeto.
- Chat: "qual o total dessa nota?", "qual mês vendeu mais nesse gráfico?" e outras perguntas que a própria imagem responde não vão mais pra internet. E se a pesquisa não acha, ele olha a imagem antes de dizer que não achou.
- Code: comando que fecha todos os programas com um nome ("todo python aberto no PC") agora diz isso no cartão. Ele sempre pediu a sua permissão, só não deixava claro.
- Chat com agente: a mesma IA que trava repetindo é percebida, e ele pede de novo.

## 2.7.0
- Code: a prévia não fica mais branca porque faltou a página. Se ele fez as peças em React e esqueceu o `index.html` ou o `main.jsx`, o próprio Jarvis cria, na hora.
- Code: apagou o projeto e começou outro na mesma pasta? A configuração velha do Vite, que apontava pra uma pasta que não existe mais, é acertada sozinha.
- Code: arquivo que ele importou e não escreveu é cobrado antes de terminar.
- Code: "cadê o preview?", "mostra o site", "tela branca", "não abre" e "tá não" são entendidos na hora. Ele abre a página, olha num navegador de verdade e mostra. Se não abriu, conserta.
- Code: ele não diz mais que o site está rodando sem estar. Antes de falar, confere se o servidor responde e se a página aparece. Se não aparece, conta o motivo.
- Code: `npm run dev` não prende mais a conversa: o servidor fica ligado do lado e ele segue.

## 2.6.9
- Code: escreveu ou falou que pode usar o npm, ele não pergunta de novo a cada `npm install`: roda na hora, e a tela diz por que não perguntou. Vale naquela conversa. "Sem npm", "não instala mais nada" ou "me pergunta antes" traz a pergunta de volta, e "só dessa vez" vale só pra aquele pedido.
- Code: o cartão continua aparecendo pra pacote pouco usado (menos de 5 mil downloads na semana), que não vem do npm, ou que ele não conseguiu conferir, e agora diz o motivo. `npx`, instalação fora do projeto e script desconhecido do `package.json` também perguntam.
- Code: frase que só cita o npm ("o projeto usa npm", "como usar npm?") não conta como permissão.

## 2.6.8
- Iniciou o Jarvis, a janela dele aparece: pelo atalho ou junto com o Windows. Antes ele acordava só com o ícone perto do relógio, e parecia que nada tinha acontecido.
- Prefere quieto? Configurações, Comportamento, **Iniciar minimizado**. Vem desligado. Com um jogo ocupando a tela inteira, a janela não entra na frente.
- Clicou em "Acordar o Jarvis", a janela continua aberta, e o botão mostra "Acordando…".
- Code: disse que o site ficou feio, ele redesenha. Em projeto React com Tailwind, o cabeçalho, a chamada, os cartões, o formulário, o carrinho e o rodapé são arrumados por regra, em segundos. Ele tira print antes e depois, e se piorar, volta como estava. Antes ele colava CSS no fim do arquivo e a página entortava.
- Code: em projeto Tailwind, ele não espalha mais CSS solto por cima do que a página usa. O que ele mesmo colou e estragou, ele tira.
- Code: agora ele percebe texto escapando do botão e título sozinho numa coluna, com o resto espremido do lado.
- Code: não fica mais relendo o mesmo arquivo até acabarem os passos.
- Code: o tempo esperando você clicar na permissão não conta como tempo de trabalho.
- Conversa ao vivo no Code: "espera, o que você tá fazendo?" é respondido. Antes virava correção do pedido. E ele entende "shadcn", "Tailwind" e "npm install" falados: "shadcn" virava "o chat".

## 2.6.7
- "Cala a boca, Jarvis!", "fica quieto", "ninguém te chamou", "por que você respondeu?": ele para, calado. Antes respondia "Não entendi. Fala de novo?". Vale também na conversa ao vivo, onde isso virava pedido pro Code.
- O nome no fim da frase não atrapalha mais. "Quem descobriu o Brasil, Jarvis?" recebia "Não entendi", e "abre o Spotify, Jarvis" procurava um programa chamado "spotify jarvis".
- Pergunta com "por que" é respondida. Antes, "por que o céu é azul?" dito por voz tocava uma música com esse nome.

## 2.6.6
- Chat: a resposta agora vem inteira: primeiro a resposta direta, depois a explicação com o que as fontes trazem. Curta é só a da ilha e a da conversa por voz, ou quando você pede ("em uma frase", "sem enrolar", "só o número"). Se você já guardou na memória que gosta de resposta curta, continua valendo.
- Chat: desabafo e "o que eu faço?" ganham conselho de verdade. Antes ele procurava na memória e chegava a dizer que você tinha contado coisa que não contou. E "o que eu faço pra tirar passaporte?" agora é pesquisado.
- Chat: "valeu, ajudou muito" não vira mais pesquisa.
- Code: parou no meio e corrigiu com "não, pode usar npm"? Ele segue o que você tinha pedido, já com a correção. Antes a correção virava o pedido inteiro e o resto se perdia.
- Code: você deixou usar o npm, ele roda o `npm install` uma vez, no cartão de permissão. Se você não falou de npm, ele não usa, e não diz mais que foi você quem proibiu.
- Code: antes de pedir pra instalar um pacote, ele confere se o nome existe no npm. O `tailwindcss init`, que o Tailwind 4 não tem mais, também não chega em você. E o mesmo erro não se repete sem fim.
- Code: pediu o projeto todo no shadcn, o estilo solto vira classe do Tailwind e a tag comum vira o componente oficial na hora, por regra, com as cores do seu tema. O que a regra não resolve vai pra IA. Se sobrar alguma coisa, ele diz quantos trechos e em que linhas, em vez de falar que está 100%.
- Code: em projeto shadcn, componente oficial não é apagado nem trocado por imitação. Se um deles quebrou, ele traz o do site de novo.
- Code: TypeScript dentro de um `.jsx` deixava a página em branco. Agora sai na hora, sem mudar o resto.
- Code: o que ele mesmo quebrou, ele conserta. Antes, dizia que já estava assim.
- Code: texto difícil de ler em página com Tailwind 4 passava como legível. Agora ele mede as cores novas e o degradê, conserta a cor da letra no shadcn e diz qual texto ainda está ruim.
- Code: não relê os mesmos arquivos sem parar, e não pede permissão só pra ler um arquivo.
- Code: "separa em pastas" não cria mais uma pasta `components` dentro da outra.

## 2.6.5
- Chat e Code: Ctrl + e Ctrl - aumentam e diminuem a tela, e Ctrl 0 volta ao normal. Vale no teclado numérico e com o cursor dentro da prévia do Code. O tamanho fica guardado pra próxima vez que você abrir.

## 2.6.4
- Code: um pedido só pra apagar. Antes ele abria um cartão por arquivo, um atrás do outro. Agora ele marca o que não serve enquanto trabalha e, quando acaba de mexer, pergunta uma vez, com a lista inteira.
- Code: arquivo que outro ainda usa não é apagado. Ele confere os imports, o HTML e o CSS, deixa o arquivo onde está e conta quem usa. Se você pedir esse arquivo pelo nome, ele avisa quem usa e quem decide é você.
- Code: se você não deixou apagar, ou o arquivo ficou, a resposta não diz mais que apagou.

## 2.6.3
- Code: a prévia se monta ao vivo. Enquanto ele escreve a página, ela vai aparecendo do lado, sem piscar, e o pedaço novo acende em azul. O código sai embaixo dela. Vale pra HTML, CSS e React.
- Code: em "Perguntar sempre", você vê na prévia como a página ficaria antes de permitir. Negou, volta a de antes. Nada é gravado na sua pasta por causa da prévia.
- Code: o aviso amarelo da prévia dizia "abriu em branco" ou "ainda não abre" com a página aberta. Agora, enquanto ele trabalha e a página abre, não aparece nada. No fim, o aviso diz o que é: não abre, faltou um arquivo ou deu um erro nela.
- Code: página que demora uns segundos pra aparecer não conta mais como página em branco, nem na prévia nem na conferência que ele faz no fim.
- Conversa ao vivo: liga falando. "Ei Jarvis, vamos conversar" abre a janela já ouvindo, na conversa que está na tela. "Vamos conversar no Code" vai pro Code, e se faltar a pasta, ele começa a ouvir assim que você escolher.
- Voz: "bora trocar uma ideia" não vira mais música.

## 2.6.2
- Chat e Code: conversa ao vivo. Clica no botão de onda do lado do microfone e vai falando. Ele responde em voz alta e faz as coisas enquanto você continua falando.
- Conversa ao vivo: ele se organiza sozinho. Pedido novo entra na lista, "não, quero azul" entra no que ele já está fazendo, "antes disso" passa na frente, "depois" vai pro fim. A lista fica na tela, e dá pra tirar ou subir cada um.
- Conversa ao vivo: "como tá indo?", "repete", "para tudo", "tira o último da lista" e "tchau" funcionam falando, de dezenas de jeitos. O Code pede permissão em voz alta, e você responde falando ou no botão.
- Conversa ao vivo: com a sua voz gravada no launcher, dá pra interromper ele falando por cima, e a voz de outra pessoa não vira pedido. Sem ela, quem para a fala é o botão. Enquanto está ligada, o "Ei Jarvis" espera, e o microfone da call fica mudo se você usa essa opção.
- Code: os arquivos aparecem em pastas, e a árvore cresce ao vivo enquanto ele cria.
- Code: "separa em pastas" monta as pastas de verdade: cada componente no seu arquivo, com os imports certos. Se a página parar de abrir, ele desfaz tudo sozinho.
- Code: pediu shadcn, ele baixa os componentes oficiais, sem npm, e usa as cores do seu projeto.
- Code: quando precisa da sua permissão, abre o painel com os botões. Antes, às vezes ele pedia por escrito e parava.
- Code: se ele disser que mudou uma parte da página e ela estiver igual no arquivo, o resumo avisa.
- Chat e Code: o painel da esquerda recolhe e volta, e cada grupo da lista também.
- Memória: a IA guardava na RAM as conversas antigas e só crescia. Agora tem limite. Em 12 conversas seguidas no processador, ela ia a 5,2 GB e continuava subindo. Agora para em 4,4 GB, com a mesma velocidade.
- Modo misto: um pico de um instante na placa não manda mais o pedido inteiro pro processador, que é bem mais lento. No Code, ele confere de novo a cada passo.
- IA no processador com o PC no limite: em processador com menos de 8 núcleos ela usa menos núcleos nessa hora. Medido com 4: uns 20% mais rápida. Com o PC folgado, nada muda.
- Spotify fechado: ele já abre o Spotify enquanto procura a música, em vez de um depois do outro.

## 2.6.1
- Chat e Code: várias conversas ao mesmo tempo. Uma está respondendo? Abre outra e manda. O botão de parar vale só pra conversa que está na tela, e a que você deixou continua sozinha.
- Chat e Code: a lista mostra quais conversas estão trabalhando e qual está esperando uma resposta sua.
- Chat e Code: as conversas dividem a mesma IA. Com a IA rápida (4b) e placa a partir de 8 GB, ou no processador, duas andam juntas. No resto elas se revezam, e a que espera diz por quem está esperando.
- Chat e Code: clica numa imagem e ela abre grande, com zoom na roda do mouse, arrastar e setas pra passar pra próxima.
- Chat e Code: a imagem tem os botões dela: copiar a imagem, salvar em Downloads e perguntar de novo sobre ela. O botão direito também mostra essas opções.
- Pesquisa pelo navegador: a janela do Jarvis não some mais da tela no meio da resposta. Era o Windows subindo o seu navegador por cima dela.
- Code: página que não abre nunca mais sai como pronta. A resposta começa por "Não terminei", com o motivo, e o botão "Continuar consertando" segue dali.
- Code: pediu pra consertar a página e a IA só disse que consertou? O Jarvis abre a página pra ver, e cobra.
- Code: ele diz em português, com o arquivo e a linha, o que o React reclama por código. Também percebe quando um arquivo importa de outro uma coisa que ele não exporta.
- Code: o que só tem um jeito de consertar numa página em React ele arruma na hora, sem depender da IA: arquivo com duas versões coladas, export ou import que faltou, o lugar do app que não estava na página. Ele conta cada um, e o Desfazer traz de volta. Se a IA estraga depois, ele volta pro que abria.
- Code: se nenhum arquivo mudou, a resposta começa dizendo isso. Se sobrou defeito na tela, a frase "está pronto" da IA sai.
- Code: percebe texto que some em cima de um fundo em degradê.
- Code: duas sessões na mesma pasta não mudam arquivo ao mesmo tempo. A segunda espera a primeira terminar.

## 2.6.0
- Code: validação visual de verdade. Pergunta "fez a validação visual? entrou no site, tirou print?" e ele abre a página no computador, no celular e com o carrinho aberto, tira os prints, mede o que está torto, conserta e tira print de novo.
- Code: os prints de antes e depois aparecem na conversa. Clica pra ver grande e trocar de um pro outro.
- Code: o que ele procura: campo com cara de navegador, coisa grudada, botão torto, cartão encostado, foto vazia ou esticada, texto cortado, página mais larga que a tela, carrinho que abre fora da tela ou não fecha, e preço escrito errado.
- Code: reclamar vale como pedido. "Tá feio", "não mudou nada", "o campo tá quadrado": ele tira print de como está e vai consertar, em vez de só responder.
- Code: descobre quando a mudança não aparece porque a página nem carrega o arquivo de estilo, e liga ele.
- Code: ele não diz mais que arrumou o que continua igual. O resumo separa o que consertou do que ainda falta, pelo que foi medido na tela, e avisa quando nada mudou.
- Code: não apaga mais um arquivo pra escrever tudo de novo.
- Code: "só olha, não mexe" tira os prints e conta o que achou, sem mudar nada.
- Code: o que tem conserto certo ele faz na hora, sem depender da IA: base dos campos, espaço, carrinho numa caixa só, preço no jeito do Brasil e ano do rodapé.
- Code: a prévia não quebra mais página em JavaScript puro, nem dá erro quando muita coisa carrega junto.
- Chat e Code: imagem nova não aparece mais com a cara de uma que foi apagada.

## 2.5.9
- Code: o arquivo aparece sendo escrito ao vivo, linha por linha, do lado e no cartão. Ele não parece mais travado enquanto trabalha.
- Code: a porcentagem anda de verdade, contando o arquivo que ficou pronto e as linhas que estão saindo.
- Code: as tarefas aparecem na ordem em que acontecem, com cada passo dentro da sua tarefa.
- Code: arquivo que já existe ele muda só no trecho. Se a IA tenta escrever o arquivo inteiro de novo, o Jarvis corta na primeira linha. Só refaz tudo se você mandar.
- Code: percebe quando a IA chama uma função que ninguém escreveu, ou esquece o teste que você pediu, e volta pra fazer.
- Code: a prévia abre projeto em React na hora, sem npm install.
- Code: quando termina, ele abre a página num navegador escondido e confere: se deu erro, se ficou em branco, sem estilo ou com texto ilegível. Em projeto novo, também clica nos botões de adicionar e comprar pra ver se funcionam. Achou problema, conserta e abre de novo. Não conseguiu, ele avisa.
- Code: página com erro mostra o motivo em cima da prévia, com o botão "Pedir pra consertar". Reclamar "tá sem prévia" também vale como pedido.
- Code e Chat: fechou a janela sem querer? O trabalho continua, e quem abre de novo vê tudo desde o começo. Se ele precisar da sua permissão, espera até 2 horas.
- Code e Chat: caiu a luz ou o Jarvis reiniciou? Ele volta sozinho de onde parou, sem refazer o que estava pronto. No Chat, se já tinha mexido em alguma coisa no PC, ele não repete sozinho: avisa e espera você pedir.
- Code: botão "Continuar de onde parei" quando você para no meio ou acabam os passos. Escrever "continua" faz a mesma coisa.
- Chat: o que você estava escrevendo não se perde ao trocar de conversa ou fechar a janela.
- Atualização: o Jarvis espera o Chat e o Code terminarem antes de reiniciar pra instalar versão nova.
- Placa de vídeo: a IA não sai mais da placa por causa da memória que o próprio Jarvis estava usando. Era isso que deixava um pedido de minutos levar mais de meia hora.

## 2.5.8
- Code: chegou um programador no Jarvis, do lado do Chat. Você escolhe uma pasta do PC e pede: ele lê o projeto, muda os arquivos, roda e mostra o resultado. Tudo com a IA do seu PC.
- Code: a página que ele fez abre do lado direito, no tamanho do PC ou do celular. Ali também ficam as mudanças, linha por linha, e os arquivos.
- Code: quatro permissões, cada uma dizendo o que você ganha e o que perde: perguntar sempre, editar sozinho, só planejar e sem perguntar. Apagar, mandar pro Git e mexer fora da pasta ele pergunta até no "sem perguntar", e a tela conta o que pode escapar disso.
- Code: escolhe a branch, a capacidade (baixa, média, alta ou máxima), o modo ágil e o Ultracode ali mesmo, embaixo de onde você escreve.
- Code: troca a IA sem sair da tela. Se ela ainda não está no PC, ele mostra o tamanho, pede o seu sim e baixa. A troca vale pro Jarvis inteiro.
- Code: na capacidade alta ele experimenta o que fez numa cópia da pasta, olha o que saiu na tela e conserta o que deu errado. Quando percebe que não conseguiu, ele avisa. Ainda pode deixar passar erro em pedido grande, então olha antes de usar.
- Code: desfaz tudo, só o último pedido ou um arquivo só. Se você mexeu num arquivo depois, ele avisa e não passa por cima.
- Code: se o projeto tem teste, o Jarvis roda sozinho e conta a verdade: passou ou ainda falha.
- Code: abrir uma pasta baixada da internet não roda nada que venha escondido nela. Arquivo que costuma guardar senha ele só lê com o seu sim, e a prévia de um projeto não enxerga o outro.
- IA nova pra escolher em Configurações: Sem trava (4b), que não recusa pedido por causa do assunto e é leve, com 3,1 GB. É uma versão do Qwen feita por terceiros, e o Jarvis só aceita o arquivo exato que foi testado.
- Chat: a janela não abre mais pela metade quando um pedaço da tela demora a carregar.
- Site: página do Code.

## 2.5.7
- Chat: enquanto ele responde, um cartão mostra ao vivo a lista de tarefas, os sites que abriu e o que pensou. Terminou, vira uma linha que você abre de novo.
- Chat: passa o mouse numa mensagem sua e aparecem os botões: copiar, voltar pra ela e editar, ou seguir dali em outra conversa. Também estão no botão direito.
- Chat: resposta muito mais rápida. O navegador e os buscadores sem conta agora pesquisam juntos, e página que demora não segura a resposta.
- Chat: acerta mais. Rede social só vale quando nenhuma fonte melhor fala do assunto, e ele explica o lugar e a moeda que a resposta cita. Frase certa não é mais cortada só porque faltou o número da fonte.
- Chat: pergunta que continua o assunto ("e em qual planeta?") aproveita as fontes da resposta anterior.
- Chat: a conversa não fica mais vazia quando você pergunta enquanto ela está sendo recarregada.
- Voz: comando novo, "organiza a pasta downloads". Ele conta o que tem solto, pergunta, separa em pastas por tipo e não apaga nada. "Desfaz a organização" volta tudo.
- Voz: ele não diz mais que vai fazer uma coisa que não sabe fazer.
- Voz: a ilha para de mostrar "ouvindo" assim que ele entende a resposta que você deu.
- Discord: se você já estava mudo na call, ele não aperta mais a tecla e não abre o seu microfone sem querer. Precisa do Discord ligado em Conexões.
- Ícone perto do relógio: "Fechar o Jarvis" fecha a janela junto.

## 2.5.6
- Chat: o botão Parar para na hora, mesmo com a IA ainda carregando ou lendo uma página. Antes ele só parava depois que ela começava a escrever. Vale pro Esc também.
- Chat: na página do projeto dá pra anexar arquivo e imagem na conversa nova: pelo clipe, colando ou soltando em cima do campo. Escolher vários arquivos de uma vez também ficou certo.
- Ícone perto do relógio: menu novo, escuro, com mais botões: chat, pergunta rápida, parar de ouvir, configurações, contar um problema e reiniciar. Mostra se ele está ouvindo e qual IA está em uso.
- Launcher: a tela da Conta foi refeita. São quatro cartões que usam a largura toda e mostram o que está indo pra sua conta: quais jogos, quantos apelidos e qual aparência.
- Launcher: a limpeza da IA antiga também roda sozinha, sem precisar abrir a janela.
- Site: o menu do topo parou de abrir e fechar sem parar com o mouse na beirada.

## 2.5.5
- Launcher: trocar de IA agora libera o disco de verdade. Com o Ollama novo, a IA antiga saía da lista do Jarvis, mas os arquivos dela continuavam ocupando vários GB. Quem ficou com sobra tem o espaço de volta sozinho, na próxima vez que o Jarvis usar a IA.

## 2.5.4
- Chat: a pesquisa agora vai primeiro pela sua chave. Sem chave, ou com a cota dela no fim, vai direto pelo seu navegador, com a extensão do Jarvis. Os buscadores sem conta viraram reserva.
- Chat: o navegador pesquisa numa janela só dele, minimizada. Se estiver fechado, o Jarvis abre, pesquisa e fecha sozinho, sem tocar nas suas janelas nem nas suas guias. Quando troca de buscador, ele avisa na resposta.
- Chat: se você não ligou o navegador nem colocou chave, aparece um aviso em cima de onde se escreve, com os dois jeitos de resolver.
- Chat: página do projeto nova. Dá pra escrever ali mesmo e as conversas ocupam o lado grande. Instruções, arquivos e memória ficam num painel do lado.
- Launcher: as páginas acompanham o tamanho da janela e usam a tela toda. A janela tem tamanho mínimo, então nada fica cortado.
- Launcher: menu em ordem de uso: Início, Chat, Conexões, Clipes, Jogos, IA local e Desempenho. Conta e Configurações ficam embaixo.
- Site: o Chat ganhou uma página própria no menu.

## 2.5.3
- Chat: três buscadores sem conta se revezam (Exa, Parallel e Tavily). Quem está no limite é pulado na hora, e se um demora o próximo corre junto.
- Chat: em Skills e agentes, Buscadores, dá pra colocar uma chave grátis sua do Exa, Tavily, You.com, Firecrawl ou Serper. O Jarvis testa antes de guardar, ela fica cifrada pelo Windows e só é usada quando os sem conta cansam.
- Chat: o que ele já pesquisou fica guardado neste PC e não gasta limite de novo: 7 dias, ou 30 minutos pra preço, placar e notícia. Conversa temporária não guarda nada, e dá pra apagar tudo num clique.
- Agentes: se todos os buscadores cansarem no meio de uma pesquisa grande, ele diz a hora que volta, espera e continua de onde parou.
- IA nova pra escolher em Configurações: Sem trava (9b), que não recusa pedido por causa do assunto. É uma versão do Qwen feita por terceiros, e o Jarvis só aceita o arquivo exato que foi testado.
- A escolha da IA virou uma lista, com o que você ganha e o que perde em cada uma.

## 2.5.2
- Uma janela só: o chat agora é uma página do próprio Jarvis, junto de Conexões, Clipes, Jogos e Configurações, no menu fino da esquerda. Abrir o chat por voz, pelo atalho ou pelo ícone usa sempre a mesma janela.
- Se o Jarvis dormir, fechar ou reiniciar, o chat mostra na hora, tem o botão de acordar e volta sozinho na mesma conversa. Depois de uma atualização ele reabre no chat, se você estava nele.
- A janela muda de tamanho, maximiza e lembra onde você deixou.
- Chat: a pesquisa agora é na internet inteira, sem lista de sites, com dois buscadores sem chave (Exa e Parallel). Sai do PC só o assunto da pesquisa.
- Chat: pergunta com print funciona. Ele lê o nome que está na imagem, pesquisa e responde com a fonte.
- Chat: em "como consigo isso?" ele procura também o que faltou explicar, como a moeda ou o lugar que a resposta cita.
- Chat: preço, placar e notícia ele pesquisa na hora e avisa que mudam. Antes nem tentava.
- Chat: a pesquisa não tem filtro de assunto. O que ele achar na internet, ele fala, com a fonte.
- Chat: a IA às vezes entrava em roda e repetia o mesmo parágrafo sem parar. Agora ela para. E "qual a nota do jogo tal" não abre mais o caderno de notas.
- Chat: quando os buscadores grátis chegam no limite de uso, ele avisa em vez de só dizer que não achou.
- Site: página da conta refeita, com o que ela guarda, os seus PCs e o passo a passo pra ligar um PC.

## 2.5.1
- Falou "nada", ele fica quieto. "Pra nada", "você nada", "não quero nada", "deixa" e "não falei com você" também calam, em vez de a IA puxar assunto.
- "Nada", "chega" e "deixa pra lá" no meio da conversa encerram sem ele se despedir. "Valeu" e "tchau" continuam com a despedida curta.

## 2.5.0
- Clicar no Jarvis bem na hora de uma atualização em segundo plano não fazia nada, e ninguém sabia por quê. Agora ele espera a atualização terminar e abre.

## 2.4.9
- Consertado o aviso falso de "Memória vazando": o Jarvis somava a memória da janela do chat e dos programas que ele abre (Spotify, navegador, jogo) como se fosse dele.
- Os avisos de RAM e de processador alto também pararam de contar esses programas.
- Aba Desempenho: a janela do chat ganhou linha própria em "Por parte", e programa que o Jarvis só abriu não entra mais na conta.

## 2.4.8
- Chat: janela própria do Jarvis, sem a barra do Windows e sem a cor de destaque em volta. Abre no meio da tela e depois lembra onde você deixou.
- Chat: o botão direito numa conversa abre o menu do Jarvis, com Fixar, Marcar como não lida, Mudar o nome, Mover, Duplicar, Arquivar e Apagar. Os três pontinhos fazem o mesmo, e cada item tem a sua tecla.
- Chat: botão direito também nos projetos, nas mensagens e no campo de escrever (recortar, copiar e colar). O menu do navegador não aparece mais.
- Chat: conversas fixadas ficam em cima e as arquivadas ficam no fim da lista. Escreveu numa arquivada, ela volta.
- Chat: a janela nova apaga os arquivos do Edge que a antiga deixava no PC, que passavam de 400 MB.
- PC sem o WebView2 do Windows: o chat continua abrindo pelo Edge, como antes.

## 2.4.7
- Chat: se o Jarvis atualizar ou reiniciar com a janela do chat aberta, ela volta a responder sozinha. Antes ficava sem resposta até você abrir o chat de novo.
- Copiloto: na hora de pedir permissão, o texto que vai ser trocado aparece com as linhas separadas.

## 2.4.6
- Copiloto: "no Bloco de notas, troca o texto por: ..." agora sai direto, em cerca de 1 segundo depois que você deixa. Antes ele podia se perder nos menus e não escrever nada.
- Copiloto: "escreve" soma no que já está lá, e só "troca" ou "apaga" tira o que tinha. Nos dois casos ele mostra o texto antes.
- Copiloto: texto com mais de uma linha era escrito e ele dizia que não. Corrigido. E quando os passos acabam antes do fim, ele avisa que não terminou.
- Chat: pergunta com várias partes não sai mais pela metade calada. A parte que faltou ganha outra tentativa, e se não achar, ele diz qual ficou sem fonte.
- Agente Pesquisador: mais rápido, e lê primeiro a página do assunto certo.
- Chat: a hora aparece escrita direito, "São 17h06".

## 2.4.5
- Chat: conversa por escrito com a IA do seu PC, com conversas, projetos, arquivos e memória. Fale "abre o chat", use o ícone perto do relógio, o botão Chat do launcher ou Ctrl+Alt+J pra janelinha rápida.
- Regra de fábrica no chat: pergunta de fato ele pesquisa, confere frase por frase e mostra a fonte. O que não está na fonte ele corta, e quando não acha, diz que não achou.
- Agentes: Pesquisador, Professor, Ajudante do dia, Navegador e Copiloto. Você vê cada passo, e eles pedem antes de mexer em qualquer coisa. Dá pra criar o seu.
- Navegador: usa o seu Chrome ou Edge por uma extensão que vem junto. Pede em cada site novo, e não mexe em banco, login, senha, cartão nem documento.
- Copiloto: clica e escreve nos programas do Windows com a sua permissão. O Esc para tudo, e com jogo em tela cheia ele não mexe em nada.
- Skills e MCP: seis jeitos prontos no formato SKILL.md, importar ou criar os seus, e ligar servidores MCP com as chaves cifradas no PC.
- Tudo do chat fica só no seu computador: não vai pra conta nem pra lista de problemas. Pra internet vai só o assunto da pesquisa e o que você liberar num site ou num servidor MCP.

## 2.4.4
- Conta: as suas configurações podem acompanhar você. Apelidos e atalhos de voz, jogos, aparência da ilha e anotações, cada um com a sua chave. Vem tudo desligado.
- PC novo: ligue à conta e clique em Trazer. Ele soma com o que já existe no PC, sem apagar nada seu.
- Dois PCs diferentes: o Jarvis não escolhe sozinho. Ele mostra de qual PC veio e você decide entre Trazer e Ficar com o daqui.
- Site: em Minha conta dá pra ver o que está guardado e apagar cada parte. Voz, conversas e chaves nunca vão pra conta, e dos jogos vai só o nome.

## 2.4.3
- Launcher: tela Conta. Liga este PC à sua conta do site com um código de 6 letras e números, sem digitar senha no launcher. É opcional: o Jarvis funciona igual sem ela.
- Site: em Minha conta, a lista dos seus PCs. Antes de ligar, ele mostra o nome do PC pra você confirmar, e dá pra desligar qualquer um de lá.
- O que o PC guarda da conta fica cifrado pelo Windows e só serve pra mostrar o seu nome e desligar esse PC. "Sair de tudo" e "Apagar a conta" desligam os PCs também.

## 2.4.2
- Cada escolha do launcher agora mostra o que você ganha e o que perde com ela: todos os liga/desliga e também tema, tamanho da ilha, IA, processamento e jeito de mutar.
- IA pronta quando sobra RAM (novo liga/desliga, vem ligado): no processador, a IA fica 15 minutos na memória depois da última pergunta, e a próxima não espera carregar. Segura uns 3,5 GB, só com 8 GB livres ou mais, e sai sozinha se a RAM apertar. Desligado, sai em 2 minutos, como antes.
- Desempenho ganhou os "Avisos sobre a IA": diz ao vivo se ela está pronta, se vai precisar carregar ou se o seu processador está no limite, e o que esperar em cada caso.
- Na ilha, quando a resposta vai demorar, aparece o porquê: "Carregando a IA, a primeira pergunta demora mais" ou "PC no limite".
- As telas Configurações e Desempenho agora rolam.

## 2.4.1
- Clima: a cidade pode vir em qualquer lugar da frase ("Em Curitiba, como tá o clima?"). Antes só funcionava no fim, e o resto do pedido virava nome de cidade e dava erro.
- Clima: "depois de amanhã" e dia da semana ("vai chover na sexta?") agora mostram o dia certo, até onde a previsão alcança. Cidade que não existe ou site fora do ar têm resposta clara em vez de erro.
- IA no processador: ela não relê mais as instruções a cada pergunta. As perguntas seguidas respondem mais rápido (1,5 s a menos no PC de teste, com jogo aberto). A primeira, que precisa carregar a IA, continua com quase o mesmo tempo.
- "Meu ar-condicionado tá ligado?" e "ah, nada" são resolvidos na hora, sem passar pela IA.
- Quando uma resposta demora, o aviso automático (de quem autorizou) diz quanto foi carregar a IA e quanto foi ler as instruções, e se ela rodou mesmo na placa ou no processador.

## 2.4.0
- Microfone que cai (fone desconectado, driver travado, PC voltando da suspensão): o Jarvis percebe em 3 s e reabre sozinho. Antes ele ficava surdo até alguém reiniciar.
- Se o microfone some no meio de um pedido, ele não trava mais esperando som: encerra o pedido e volta a ouvir.
- Modo spike: quem usa já tem as falas prontas ao abrir o Jarvis. Ligar o modo no meio da partida chegou a demorar 8 s com o jogo pesando no processador.

## 2.3.9
- Se você fala "Jarvis" em português 3 vezes em 1 minuto e ele não reconhece a sua voz, agora ele avisa na ilha e sugere refazer a calibragem. Antes esse aviso só vinha no "Ei Jarvis", e no "Olá Jarvis" ele ficava calado.
- Conversa e vídeo perto do microfone não contam mais como alguém tentando chamar.

## 2.3.8
- Launcher: em dia, o cartão da versão não tem mais botão, porque não havia nada pra fazer ali. Com o launcher aberto ele confere sozinho, e quando sai versão nova aparece "Atualizar agora": um clique instala e reabre.
- "Me muda no Discord", "me desmuda no Discord" e "me multa no Discord" (é assim que ele às vezes ouve "me muta") agora funcionam com "no Discord" no fim.

## 2.3.7
- O Jarvis percebe sozinho quando algo dá errado e, de quem autorizou, manda já com a causa: travou (e em que ponto), demorou (por culpa da IA, da ação, da voz ou do PC no limite), gastou memória, processador ou placa demais, fechou sozinho, microfone parou e instalação que falhou.
- Ele também percebe quando entendeu errado (mandou pro Spotify o que não é música, pesquisou só um pedaço da pergunta, você precisou repetir). O texto desses pedidos só vai se você deixar: ele pergunta uma vez.
- Launcher: com versão nova, o botão do canto vira "Atualizar agora". Antes continuava "Procurar atualização" mesmo já tendo achado.
- "Pesquisa no Google me diz quanto custa X" pesquisa só a pergunta, e se ela vier cortada ele pede pra repetir. "Coloca a call no mudo" muta em vez de procurar uma call chamada "no mudo". "Bota a ilha embaixo" não toca mais uma música qualquer.
- Site: abrir um tutorial pelo launcher para no tutorial certo.

## 2.3.6
- Contar um problema ou dar uma ideia: fala "quero contar um problema", "tenho uma sugestão" ou "você errou". Ele pergunta, lê de volta e só manda depois do seu "sim". No launcher é o botão Contar um problema, no Início, e no site também dá, sem conta em lugar nenhum.
- O Início do launcher mostra o que já foi resolvido com a ajuda de quem usa, e os pedidos que falharam no seu PC e agora funcionam.
- Com "Ajudar a melhorar" ligado, o Jarvis também avisa sozinho quando algo vai mal: cartão preso, resposta lenta, ação que falhou, memória demais e erros do launcher. Só o tipo do problema, nunca o que você pediu.

## 2.3.5
- "Baixa a voz do Léo", "deixa a voz da Ana em 50" e "muta a voz do Léo" mexem na pessoa da call do Discord. Vale até apelido: "a voz do Herreiro, que é o Portugal".
- "Coloca o som em 30" tocava uma música chamada "em 30", e "deixe os sons do Windows em 100%" não era entendido. Corrigidos, com dezenas de variações.
- Menos memória parado: o detector de "Jarvis" disparava à toa umas 30 vezes por hora e mantinha o ouvido inteiro (uns 800 MB) ligado pra sempre. Agora ele confere primeiro se a voz é a sua, e o ouvido sai da memória.
- Se ele recusar a sua voz 3 vezes seguidas, a ilha avisa e sugere calibrar de novo, em vez de parecer surdo.

## 2.3.4
- Mutar a call agora tem um switch em Configurações, com uma tela só dela explicando como gravar a tecla no Discord.
- A tela "Atalhos de voz" saiu: clipe se resolve na aba Clipes. Quem já tinha cadastrado algum continua com ele funcionando e podendo mudar.
- Atualizar pesa menos no Windows: antes, toda atualização mandava recarregar os ícones do Windows inteiro, mesmo sem nada ter mudado.
- A animação do launcher para quando ele não está na frente.

## 2.3.3
- Bem menos memória RAM com jogo aberto ou no modo CPU: a IA (uns 3,5 GB) só carrega quando a pergunta precisa dela e sai 2 minutos depois da resposta (ficava 30, e qualquer "Ei Jarvis" já carregava).
- Abriu um jogo: a IA que estava parada na memória sai na hora, mesmo que esteja na RAM.
- Sem jogo e com a placa livre, nada muda.

## 2.3.2
- Launcher: depois de calibrar a voz, a lista do Início mostra "Voz calibrada" na hora (continuava "Falta calibrar" até reabrir). Vale também pro Spotify, a IA e o ar-condicionado.
- O botão Salvar da calibragem só libera quando a sua voz já foi gravada. Antes, clicar rápido demais perdia a gravação e a calibragem ficava pendente de verdade.

## 2.3.1
- Ligar o modo spike ficou bonito: o triângulo se monta na ilha, trava, acende, e a barra do timer aparece já com os seus tempos de "meia" e "inteiro". Se plantarem no meio do aviso, ele vira o timer na hora.
- Desligar também tem o seu: os lados se soltam e apagam.

## 2.3.0
- Mensagem no WhatsApp e no Discord agora tem cartão na ilha: o recado aparece escrito, com "Mando?" embaixo, e termina em enviada ou cancelada.
- Mais jeitos de mandar recado: "avisa a Ana no WhatsApp que já cheguei", "pergunta pro Pedro no zap: bora jogar hoje?", "responde a Maria dizendo que..." e dezenas de outros.

## 2.2.9
- O cartão "Abrindo" ficava preso na tela quando o programa já estava aberto ou abria rápido demais. Agora ele sempre fecha.
- Pedir um jogo da Riot que já está rodando responde "já está aberto" e traz a janela pra frente, em vez de mandar clicar em Jogar.

## 2.2.8
- "Desconecte da call" agora funciona, mesmo quando o reconhecimento escreve "cal".
- Todo comando entende o verbo de qualquer jeito: "desconecta", "desconecte", "desconectar", "pode desconectar", "quero que você desconecte". Conferido em mais de 3 mil variações.
- Nenhum aviso fica preso no topo da tela: se um pedido morrer no meio, o cartão some sozinho.
- "Trave a aleta" fazia o contrário e "marque uma volta" reiniciava o cronômetro: corrigidos.

## 2.2.7
- O aviso "Clica em Jogar" dos jogos da Riot não fica mais parado na tela: sai em uns 9 segundos e só volta quando o jogo abre de verdade. Nos outros programas, sai em 12 se estiver demorando.
- "Nada" ou "esquece" também tira esse aviso e cancela a espera.

## 2.2.6
- Quando ele pergunta, agora ele escuta: depois de "Não entendi. Fala de novo?" (ou "Abrir o quê?") o microfone abre na hora, com um bip, sem precisar de "Ei Jarvis". Se não entender duas vezes seguidas, ele para de insistir.
- Ar-condicionado: "aumente o ar", "deixa mais gelado", "sobe dois graus", "abaixa o vento" e dezenas de outros jeitos. Logo depois de mexer nele, "mais frio" ou "tá muito calor" já bastam.
- Corrigido: "suba o volume" abaixava o volume.

## 2.2.5
- "Bom dia, Jarvis" (ou boa tarde, boa noite, "papai chegou", "me atualiza"): ele responde com o resumo do dia. Hora, data e feriado, o clima da sua cidade, seus alarmes e lembretes, o dólar e como está o PC. Só dado de verdade: o que não responder a tempo fica de fora.
- "Boa noite" não desliga mais o Jarvis: ele conta como vai ser amanhã. Pra fechar ele, "vai dormir" ou "tchau".
- Abrir programa e jogo com outra cara: a ilha vira um portão. A luz da cor do programa vaza pela fresta enquanto carrega, e só escancara quando a janela aparece de verdade, com o tempo que levou. Nos jogos da Riot ela espera você clicar em Jogar. Fechar é o contrário.
- Corrigido: em dia de sol, "sem chuva prevista" mostrava o ícone de chuva. E o clima de amanhã agora destaca a máxima, não a mínima.
- Site novo: o topo inteiro obedece ao que você pede, a ilha das demonstrações é igual à do programa, os clipes viraram uma seção pra mexer, e a voz é a do Jarvis de hoje.

## 2.2.4
- Cidade do clima automática: ele acha pela internet na primeira vez que abre, e troca sozinho se você mudar de lugar. No launcher ela só aparece, não precisa digitar.
- Clipe no Medal na hora: a ilha vai direto pro "Clipe salvo", sem ficar no "Voltando". Se não tiver jogo aberto, ela avisa na hora que o Medal não clipou ou não gravou.

## 2.2.3
- Clipes: aba nova no launcher pra escolher o seu programa favorito (Medal, NVIDIA, AMD, Xbox ou Steam). As teclas que você já usava foram pra lá sozinhas.
- A ilha ganha a cara do favorito quando você clipa, marca ou grava, por voz ou pela tecla, até no meio do jogo. "Clipe salvo" só aparece quando o vídeo existe na pasta; se não salvar, ela avisa. Gravando, fica só um pontinho com o tempo.
- As falas de clipe são fixas e o launcher mostra todas: 213 jeitos. Só a tecla é sua pra mudar, e no Medal ele confere se bate com a de lá.
- Botão que abre os atalhos dentro do programa, e uma chave pra desligar os atalhos dos outros (NVIDIA, AMD e Xbox), guardando como estava pra devolver.
- Corrigido: "me lembra de... faz um lembrete aí pra mim, eu quero pegar as meias" guardava a frase toda como recado. Agora fica só "pegar as meias", e os lembretes já marcados se arrumam sozinhos.

## 2.2.2
- Clipe, gravação e marcador entendem pelo sentido, não mais por uma lista curta: "salva essa jogada", "faz um clipe dos últimos 30 segundos", "essa merece clipe", "encerra a gravação", "coloca um marcador aqui". São 229 jeitos testados. A tecla continua sendo a que você cadastrou.
- "Novo clipe" e parecidos iam pra IA, que respondia que ia tocar um clipe. Agora clipam.
- "Toca uma música pra mim. Toca minhas músicas curtidas": as duas frases viravam uma busca só e tocava outra coisa. Agora vale o pedido que completou o primeiro.

## 2.2.1
- Call do Discord por voz entende de verdade: o reconhecimento quase nunca escrevia "call" (saía "cor", "qual", "co", "cola") e o pedido se perdia. Agora o Jarvis conserta isso, só em frase com jeito de call e conferindo o nome nas suas calls. Em 396 frases geradas por voz sintética, foi de 5% pra uns 80% de acerto.
- Nome de servidor em inglês ouvido errado não atrapalha mais, quando só um servidor seu tem aquela call.
- Mensagem no Discord: aceita o nome de usuário da pessoa, não só o nome que aparece. Testada mandando uma mensagem de verdade.
- "Inicia do zero as músicas curtidas", "pesquisa..." e "desliga o PC em uma hora" também entendem as trocas mais comuns do reconhecimento.

## 2.2.0
- Discord testado numa call de verdade: entrar, ver quem está, mutar, desmutar e sair, sem abrir nada na tela. O passo a passo agora tem prints com setas, no site e no botão "Passo a passo com prints" do launcher.
- Tutoriais do Spotify e do ar-condicionado LG refeitos, com print de cada tela.
- Site novo: a barra do topo virou a ilha, e o Spotify e o Discord ganharam um canto cada um, com a ilha funcionando pra testar.
- "Manda mensagem pro Léo dizendo que já vou", "avisa a Maria que cheguei" e dezenas de outros jeitos funcionam sem dizer o app: o Jarvis pergunta se é no Discord ou no WhatsApp. Se faltar a pessoa ou o recado, ele pergunta também.
- Corrigido: a IA dizia "Mandei pra ele" sem ter mandado nada. Ela nunca manda mensagem, e agora também não pode dizer que mandou.
- Corrigido: o recado perdia o "agora" do fim ("vou sair agora" virava "vou sair"), e o cartão da call aparecia vazio logo depois de entrar.

## 2.1.9
- Ilha nova pro Spotify: a cor sai da capa, as barras seguem o som de verdade, com progresso, coração e volume. "Toca minhas curtidas" agora mostra a capa.
- "Inicia do zero as músicas curtidas" e dezenas de outros jeitos de pedir tocam as curtidas da primeira, em ordem. Antes abria um site ou tocava a playlist de outra pessoa.
- Pesquisa escondida: "pesquisa quem foi Santos Dumont" responde por trás, sem abrir o navegador. "Abre aí" mostra a página.
- Em teste: call do Discord por voz ("entra na call casa", "me muta", "quem tá na call?"). Conecte em Conexões, Discord.
- Corrigido: "desliga a call" criava uma reunião. Ler a música que está tocando não pode mais travar o Jarvis.

## 2.1.8
- Corrigido: o Jarvis travava na virada da meia-noite. Com ele aberto, o resumo do dia ficava esperando por si mesmo pra salvar o dia que acabou; daí em diante nenhum pedido era atendido e ele nem fechava sozinho. Era esta a causa do travamento que a 2.1.4 dizia ter corrigido.

## 2.1.7
- Versões renumeradas: agora contam como número decimal, 1.0.9 vira 1.1.0 e 1.9.9 vira 2.0.0. Todas as versões antigas foram corrigidas (a antiga "1.0.115" é a 2.1.5). Funciona normal: o Jarvis instalado se atualiza sozinho pra esta.
- Seu nome: o Jarvis te chama pelo nome de vez em quando, sem forçar. Escreva no campo Seu nome, no Início do launcher.
- Corrigido: depois de clicar em Dormir, o botão "Acordar o Jarvis" ficava apagado e não dava pra acordar ele pelo launcher.
- As novidades no launcher não mostram mais os asteriscos da formatação.

## 2.1.6
- (publicada como "1.1.0") Mesmas mudanças da 2.1.7, com o número antigo.

## 2.1.5
- Novo: o Jarvis te chama pelo nome de vez em quando, do jeito que um amigo falaria ("...tipo essa conversa que a gente tá tendo agora, Ana."). Coloque o nome no campo **Seu nome**, no Início do launcher. Quem decide a vez é o próprio Jarvis, não a IA: no máximo uma resposta a cada quatro, nunca seguidas, e também nas despedidas ("Falou, Ana!"). Comando ("abre o Discord") não leva nome.

## 2.1.4
- Corrigido: o Jarvis travava (parava de responder e nem fechava sozinho) depois de abrir um jogo. O vigia da 2.1.3 mandava "solta a placa" pelo mesmo canal das falas; quando a resposta atrasava, as falas se desencontravam e tudo travava. Agora a voz da placa se fecha sozinha dentro do processo da voz, e a IA sai da placa pelo servidor dela: nada passa pelo canal das falas. Fechar a voz da placa também nunca mais prende quem pediu.

## 2.1.3
- Corrigido: no modo Misto, abrir um jogo não tirava da placa a IA e a voz que já estavam carregadas (ficavam lá até 10 minutos, uns 3,5 GB da IA). Agora o Jarvis confere a cada 10 s e, com jogo aberto, tira as duas da placa na hora; a próxima resposta vai pela CPU. Testado com o Valorant aberto: a placa caiu de 6,9 GB para 3,3 GB usados.

## 2.1.2
- Cotação de verdade: "quanto tá o dólar?", "100 dólares em reais", "50 reais em euro", "quanto tá o bitcoin?". Antes a IA chutava ("em torno de 5,00" com o dólar a 5,66).
- A IA não inventa mais: valor do dia (preço, placar, notícia) ela não chuta, diz que não tem e oferece pesquisar no Google, e o "sim" pesquisa de verdade (antes ela dizia que buscou e inventava outro número). Pergunta de fato só com o resumo da Wikipédia; sem texto que sirva, "não sei". Curiosidade sai de artigo destacado da Wikipédia. Filme, música e livro indicados são conferidos antes de falar. Frases de "já pesquisei", "vou te avisar" são cortadas.
- Escolha ("pizza ou hambúrguer?") vira uma frase de gosto, sem característica inventada; piada continua liberada.
- Pedaço solto ("meu Deus.", "seis vezes.") agora é "Não entendi", em vez de a IA puxar assunto.
- "Beleza, mano. Valeu." encerra o papo, e "pode ir embora" no meio do papo só encerra a conversa (antes desligava o Jarvis).
- "toca Running de 21 Savage e Metro Boomin" toca a música (com dois artistas, basta um bater).

## 2.1.1
- O launcher sabe direito se o Jarvis está acordado: agora tem também o estado "Acordando…" (abrindo ou reiniciando), e ele não mostra mais "Dormindo/Acordar" por alguns segundos quando o Jarvis só está reiniciando.
- Com o Jarvis acordado, o botão grande vira "Fechar o launcher" (antes era "Abrir", que só fazia a ilha mostrar "Já estou rodando").
- Mudar opções no launcher não reinicia mais o Jarvis (cada reinício mostrava "Jarvis online" na ilha): música tocando, tema da ilha, ilha por cima de jogos, volume da voz, confirmar antes de desligar, atualizar sozinho, ajudar a melhorar, outras IAs e a lista de jogos entram na hora.

## 2.1.0
- Launcher maior (1160 × 800; em tela pequena ele encolhe sozinho) e Configurações com mais espaço entre as linhas.
- Microfone agora é uma caixa de seleção, com "Padrão do Windows" e cada microfone, e o volume da voz é um controle deslizante (solta e ele fala uma amostra).
- Corrigido: abrir a aba Conexões travava o launcher por um instante (ele procurava o Claude Code na pasta inteira do app Claude, duas vezes). Agora a página abre na hora e a busca é rápida e em segundo plano.
- O cartão "IA local" do Início diz onde ela roda de verdade (processador, placa, ou placa quando livre).

## 2.0.9
- Corrigido: a voz bonita (na placa de vídeo) nunca abria no Jarvis instalado ("No module named 'torch'"), então ele falava sempre com a voz leve, que soa mais robótica. O Python embutido ignora PYTHONPATH; agora a voz da placa acha as bibliotecas sozinha. Testado com o Python do Jarvis instalado: abre em ~22 s e cada frase sai em 0,6 s.
- Corrigido: "toca jingle bell de MC Teteu". O reconhecimento escreve "MC TT" ou "MCT", e no Spotify ele é "Menor Teteu": agora o Jarvis entende que é o mesmo artista, prefere a música original a uploads com a letra no título e não cai mais em artista nada a ver (Tate McRae). Também não lê mais títulos enormes em voz alta.
- Corrigido: "você tocou errado, eu quero X" e "não é essa, quero X" tocam X na hora, em vez de virar conversa com a IA.
- Corrigido: "que música você tá tocando?" agora responde o que está tocando de verdade no Spotify, sem a IA inventar.
- A tela de abertura não diz mais "zero VRAM" quando o Jarvis usa a placa de vídeo.

## 2.0.8
- Novo: aba **Desempenho** no launcher. Mostra ao vivo o que o Jarvis usa do PC: processador, RAM, memória reservada, placa de vídeo (uso e memória dedicada e compartilhada), disco lendo e gravando, energia (nível e os watts da placa NVIDIA, medidos) e o armazenamento de cada parte com o espaço livre no disco. Tem a divisão por parte (Jarvis, voz na placa, IA local) e linha do tempo de cada número.

## 2.0.7
- Novo: na aba Jogos, a chave **Outras IAs abertas liberam a placa**. Ligada, com Claude, ChatGPT, Gemini, Copilot, LM Studio, ComfyUI e parecidas abertas, o Jarvis usa só a CPU. Desligada (padrão), ele segue na placa e só sai se ela ficar ocupada de verdade. Antes, qualquer IA local aberta tirava o Jarvis da placa sem perguntar.

## 2.0.6
- Corrigido: com o launcher aberto, o Jarvis reiniciava várias vezes (a ilha mostrava "Jarvis online" de novo). O launcher regravava a configuração sem mudar nada, e a aba Jogos regravava a lista a cada busca. Agora ele só grava o que mudou, e a lista de jogos entra no Jarvis na hora, sem reiniciar.

## 2.0.5
- A voz do Jarvis em qualquer PC: chegou a versão leve, que roda na CPU (cada frase em menos de 0,2 s). Ela foi treinada a partir da voz completa, falando 2.021 frases, então soa como ela. Agora o Jarvis tem uma voz só: a leve na CPU, ou com jogo aberto, e a completa na placa NVIDIA quando ela está livre.

## 2.0.4
- A voz do Jarvis na placa de vídeo: com NVIDIA de 11 GB ou mais, no modo Misto ou Só placa, ele fala com a voz completa, mais natural. O launcher baixa uns 6 GB pra isso (e apaga se você voltar pro Só CPU).
- Com jogo aberto ou a placa ocupada, a voz volta na hora pra versão leve, na CPU. Se a placa demorar numa frase, aquela frase sai na leve: o Jarvis nunca fica mudo esperando.

## 2.0.3
- Modo Misto: jogos com anti-cheat (Valorant, Rocket League) escondem o caminho do programa do Windows e não eram reconhecidos como abertos. Agora o Jarvis reconhece pelo nome do executável.
- Programas que ficam abertos o tempo todo (Wallpaper Engine e parecidos) não contam mais como jogo: com eles na lista, o Misto ficava sempre na CPU.
- A aba Jogos procura de novo toda vez que abre: jogo instalado depois entra sozinho, e o liga/desliga de cada um é mantido.

## 2.0.2
- Uma voz só: as opções de voz saíram do launcher. Fica a voz do Jarvis (a versão final, feita a partir da voz criada pro Jarvis, chega numa próxima atualização).
- "Abre o Rocket League", "abre o Forza": jogos da Epic e da Steam agora abrem por voz, pela própria loja, mesmo sem atalho no Menu Iniciar.
- A aba Jogos acha jogos da Epic instalados em qualquer disco ou na pasta do usuário (o Rocket League ficava de fora).
- Configurações mais arejadas: uma opção por linha (tema e tamanho da ilha, IA e processamento).
- Aviso de temperatura: um pico de um instante não avisa mais, e a ilha some sozinha depois do aviso.
- Corrigido: na aba Jogos, ligar um jogo com a lista rolada deixava um espaço vazio no topo.

## 2.0.1
- A lista da aba Jogos ganhou barra de rolagem escura, no tema do launcher.

## 2.0.0
- Os modelos da IA agora se chamam Rápida (4b) e Inteligente (9b) no launcher.

## 1.9.9
- Cérebro (Configurações do launcher): escolha a IA 4b (leve, o padrão) ou a 9b (mais esperta, 6,6 GB), valendo pra CPU e placa. O launcher mantém só a escolhida no disco e apaga a outra depois que a nova estiver pronta.
- O modo Misto virou o padrão: usa a placa NVIDIA quando ela está livre. Sem placa NVIDIA, fica tudo na CPU e nada da placa é baixado.
- Jogo em tela cheia exclusiva: a ilha não consegue aparecer por cima (limite do Windows). O Jarvis avisa uma vez pelo ícone da bandeja e o launcher explica: use "Tela cheia em janela".

## 1.9.8
- Corrigido: às vezes apareciam dois ícones do Jarvis na bandeja. Quando o Jarvis era fechado à força (numa atualização, por exemplo), o ícone antigo ficava "fantasma" até alguém passar o mouse. Agora o ícone tem identidade fixa e o Jarvis novo apaga o antigo antes de aparecer.

## 1.9.7
- Tema da ilha (Configurações do launcher → Tamanho e tema): Escura, Clara ou Automático, que acompanha o tema do Windows sozinho. No tema claro, os destaques ficam mais fortes pra continuar legíveis no fundo branco.

## 1.9.6
- O launcher não deixa sobra no seu PC: voltando pro Só CPU, ele apaga a IA da placa de vídeo e a voz completa (uns 7 GB) e avisa quanto liberou. Só apaga o que o próprio Jarvis baixou; modelos que você usa por conta própria ficam.

## 1.9.5
- Detector próprio de "Jarvis" falado em português, treinado com 57 vozes e vários jeitos de falar (Djárvis, Járvis, Jarvis?, Jaaarvis) e de chamar (Olá, Fala, Eaê, Coé, Salve, Bom dia...). Quando ele dispara, o Jarvis confere a transcrição dos últimos 2 segundos antes de atender. Em vozes que ele nunca ouviu, atendeu cerca de 4x mais chamados sem "Ei", com o mesmo nível de alarme falso de antes. Continua exigindo a sua voz.

## 1.9.4
- Modo Misto cede a placa de vídeo pra outras IAs locais: com LM Studio, ComfyUI, Stable Diffusion, outro Ollama, Jan, GPT4All, Topaz e parecidos abertos, o Jarvis usa a CPU. Qualquer outro programa puxando a placa (uso alto ou pouca memória livre) também faz ele ir pra CPU.

## 1.9.3
- Aba Jogos no launcher: procura sozinha os jogos instalados (Steam, Epic, Riot, GOG, Ubisoft, Xbox e EA, Blizzard e outros pelo Windows), com ícone e liga/desliga por jogo. Dá pra adicionar um jogo escolhendo o .exe no Explorer ou colando o caminho.
- No modo Misto, com qualquer jogo ligado da lista aberto (mesmo em janela), a IA vai pra CPU e a placa de vídeo fica toda pro jogo.

## 1.9.2
- "Processamento" com 3 opções (Configurações do launcher): Só CPU (zero VRAM, o padrão), Só placa (IA e voz sempre na placa de vídeo) e Misto, que usa a placa quando ela está livre e passa pra CPU na hora com jogo em tela cheia ou placa ocupada, igual o modo automático dos jogos.

## 1.9.1
- Nova opção "Usar a placa de vídeo" (Configurações do launcher, desligada por padrão): a IA roda na placa, com a primeira palavra em 0,2 s em vez de 1,7 s e até 4x mais rápida pra escrever. Com 8 GB de placa ou mais, usa uma IA maior, que entende melhor; a voz passa pro modelo completo, com pronúncia melhor. O launcher baixa tudo sozinho.
- Com jogo em tela cheia, a IA volta pra CPU e não rouba FPS.

## 1.9.0
- "Qual música é essa?" agora reconhece a música mesmo quando o Windows não sabe o nome (Instagram, vídeo, jogo ou alguém tocando perto): ele ouve o som do PC e, se o PC estiver quieto, o microfone. Fala o nome e o artista e mostra a capa na ilha. Também entende "reconhece essa música", "identifica essa música" e "dá um shazam".
- Só a impressão digital do som vai pro reconhecimento (gratuito, do Shazam); o áudio não sai do PC. O launcher instala o que precisa sozinho.

## 1.8.9
- O bate-papo tem memória: a IA lembra do que já foi dito e entende "e ele?", "e o outro?", "qual dos dois?". A memória dura até você encerrar ("valeu", "tchau") ou ficar 3 minutos sem falar com ele, e nunca é salva no disco.

## 1.8.8
- Modo conversa: num bate-papo, ele continua ouvindo sem precisar de "Ei Jarvis" a cada frase. Acaba quando você fica quieto uns segundos, diz "valeu", "tchau" ou "chega", ou pede um comando. Fala de outra pessoa da call é ignorada.

## 1.8.7
- A IA ficou com jeito de parceiro: descontraída, entra na brincadeira e não dá mais sermão nem conselho que ninguém pediu. Em pergunta de fato, a resposta certa vem primeiro.
- "Ajudar a melhorar" também manda um resumo, só com números, de como as pessoas chamam o Jarvis (quantas vezes atendeu, recusou a voz ou ficou no quase), pra melhorar o chamado.

## 1.8.6
- Núcleo novo: esfera de 640 neurônios ligados em 3D, núcleo de energia, órbitas com faísca e um anel de barras que reage ao som. Pensando tem raios, falando solta ondas a cada sílaba.
- O núcleo aparece dentro do próprio launcher ("Ver o núcleo"), com o estado de verdade do Jarvis; dá pra soltar na área de trabalho se quiser.
- A IA local agora faz parte do Jarvis: vem junto na instalação, e quem já tinha recebe sozinho na atualização.

## 1.8.5
- Launcher novo: menu na lateral (Início, IA local, Conexões, Configurações), um cartão dizendo como o Jarvis está e uma lista do que está configurado, cada item com o botão pra resolver.
- IA local mostra a instalação em etapas; Spotify, ar LG e as IAs que executam tarefas ficam em Conexões.
- Configurações em grupos, com chaves de ligar e desligar.

## 1.8.4
- "Ajudar a melhorar o Jarvis": na primeira vez ele pergunta se pode mandar os erros do programa e o texto dos pedidos que não entendeu (nunca a voz; nome de usuário, e-mails, links e números longos saem antes). Só manda com o seu sim; muda quando quiser em Configurações.
- Depois de atualizar, o launcher reinicia sozinho e já abre com a interface nova.
- Configurações: cidade do clima e limite de IA na mesma linha, pra caber tudo.

## 1.8.3
- Instalar a IA local funciona num PC sem nada: o launcher liga o motor de IA antes de baixar o modelo (antes dava "Não consegui baixar o modelo de IA").
- A atualização automática não falha mais com "arquivo em uso": o launcher aberto pelo Jarvis ficava preso na pasta do programa.

## 1.8.2
- A pílula de música no topo mostra o nome do que está tocando ("Numb · Linkin Park", ou "Som no Brave" num vídeo sem nome). Antes ficava só a capa e a onda, e sem capa sobrava uma pílula preta.

## 1.8.1
- "Abre o Jarvis", "abre o app do Jarvis" e "abre suas configurações" abrem o launcher em qualquer PC (antes dependia do atalho aparecer na lista de programas, e às vezes abria um site).
- Vídeo do Instagram (ou outro som sem nome no navegador) não deixa mais a ilha sem nome: aparece "Som no Brave", por exemplo.

## 1.8.0
- Ícone do Jarvis na bandeja (perto do relógio): passando o mouse mostra a versão; clique direito abre o launcher ou fecha o Jarvis; clique duplo abre o launcher.
- O cérebro (IA local) já vem ligado quando está instalado. Antes ficava desligado até ligar no launcher. Pra instalar num PC novo: launcher → IA → Instalar a IA local.

## 1.7.9
- "Pesquisa um vídeo pra mim no YouTube por favor sobre carros" agora busca "carros" no YouTube (antes ia pro Google com a frase inteira). Pedir vídeo sem dizer onde vai pro YouTube, e "procura um vídeo de..." não vira mais busca de arquivo no PC.

## 1.7.8
- "A lot de Twan One Savage" (21 Savage mal ouvido) agora acha o 21 Savage; antes tocava outro artista.
- Site: o Valorant ganhou uma seção própria.

## 1.7.7
- Modo spike: depois de explodir, a mesma spike não é contada de novo. Em alguns modos o ícone continua na tela depois da explosão e pisca; agora ele só aceita um plant novo depois que o ícone some de vez.

## 1.7.6
- Modo spike: desarme no último segundo não é confundido com explosão na hora de aprender o tempo da spike.
- O tempo da contagem é a média das últimas 5 explosões medidas (do plant detectado até a explosão), e a primeira medição já vale inteira.
- Lê 20 vezes por segundo (antes 10): o plant é visto no máximo 0,05 s depois. Com a spike rodando, ele procura o ícone só perto de onde estava, então gasta uns 2% de um núcleo.

## 1.7.5
- Modo spike: a contagem não acaba mais no meio. O ícone pisca por 0,2 s durante a spike (medido no jogo) e às vezes era confundido com o relógio da rodada; agora o relógio tem que ficar 0,7 s, e se a spike reaparecer a contagem continua.
- O timer aprende o tempo de verdade: cada spike que explode mede o tempo do plant detectado até a explosão (já com o atraso da detecção) e ajusta a contagem.

## 1.7.4
- Modo spike: quando o round acaba (desarmaram ou alguém ganhou) e o relógio da rodada volta no topo, a ilha some na hora, sem esperar.

## 1.7.3
- Modo spike em qualquer resolução: 16:9, 16:10, 4:3 (esticado ou com faixas pretas), 5:4, 21:9 e 32:9, de 720p a 4K. Também funciona com o Valorant em janela, em outro monitor e com a escala do Windows em 125% ou 150%.

## 1.7.2
- Modo spike: agora acha a spike com qualquer fundo. O meio do ícone é transparente (só parecia branco com céu atrás) e ele exigia esse branco; com fundo escuro, o timer não aparecia.

## 1.7.1
- Modo spike: a contagem não recomeça mais do 45. Se ele perde o ícone (ele pulsa) e acha de novo em até 6 s, continua de onde estava; a ilha só some depois de 2,5 s sem o ícone.
- "Parar moda valorante", "desativar mod spike" e outras variações que o reconhecimento ouve agora ligam e desligam o modo (antes iam pra IA).
- Quando perde o ícone, guarda o recorte em dados/spike (sumiu_...png), pra conferir.

## 1.7.0
- A ilha volta pro topo no Valorant, como sempre foi. Enquanto ela está aberta por cima do ícone da spike, o modo spike lê a janela do jogo (que vem sem a ilha) em vez da tela, 5 vezes por segundo.

## 1.6.9
- Modo spike: a ilha não pisca mais. Com o modo ligado e o Valorant na frente, ela desce e fica logo abaixo do relógio do jogo, sem tapar o ícone da spike (nem o relógio e o placar).
- A ilha volta a aparecer em transmissões e gravações (a 1.6.7 e a 1.6.8 escondiam).

## 1.6.8
- Modo spike: com ele ligado, a ilha fica de fora das capturas em qualquer estado (ouvindo, pensando, respostas), não só na contagem. Era ela que tapava o ícone quando você falava com o Jarvis no meio da rodada, e a contagem recomeçava.
- Se o ícone some por menos de 1,2 s, a contagem continua em vez de recomeçar.
- "Desabilitar mode spike", "parar o modo spike", "chega de modo spike" e "modo spike off" agora desligam (antes iam pra IA ou até ligavam).

## 1.6.7
- "Coloca uma música" (sem dizer qual) continua de onde parou e agora diz o que está tocando e mostra a capa na ilha.
- Modo spike: a contagem não recomeça mais sozinha. A própria ilha tapava o ícone da spike e ele achava que tinha sumido; enquanto a spike está na tela, a ilha fica de fora das capturas de tela (e das gravações).
- "Moto spike" (como o reconhecimento às vezes ouve) também liga o modo spike.

## 1.6.6
- Modo spike: a ilha ganhou uma barra dos últimos 12 s com as marcas "inteiro" e "meia", e uma frase dizendo quanto tempo ainda dá pra cada uma ("inteiro até 21,9 s", "só com meia · 1,9 s").

## 1.6.5
- Chamar o Jarvis falha menos: a conferência da sua voz estava exigente demais com jogo e call ligados (te recusava e você tinha que repetir). Outras vozes continuam ignoradas.
- Quando o "Ei Jarvis" fica por pouco abaixo da sensibilidade e a voz é claramente a sua, ele atende.

## 1.6.4
- Modo spike: o timer não dispara mais sozinho. Agora ele só conta quando vê o formato do ícone da spike (triângulo com o anel branco), não qualquer vermelho no topo da tela.
- Cada vez que ele acha a spike, guarda o recorte em dados/spike (os 10 últimos), pra conferir se foi disparo errado.

## 1.6.3
- Modo spike (Valorant): "modo spike" e, quando plantarem, os 45 s aparecem na ilha com "Defusa agora!", "Só se fez meia!" e "Foge!" na voz. A Riot não permite timer de spike em partida: vem desligado e é por sua conta.

## 1.6.2
- "Toca uma música aleatória" agora sorteia uma das suas curtidas e liga o aleatório (antes tocava a música chamada "Aleatória"). Na primeira vez, o Spotify pede pra você autorizar a leitura das curtidas.

## 1.6.1
- Timer e cronômetro aparecem rodando na ilha, até por cima do jogo.
- Anotações por voz ("anota: comprar ração", "o que eu anotei?", "apaga a última").
- Área de transferência: "lê o que eu copiei", "o que eu copiei antes?", "copia de novo o anterior", "copia o que você falou".
- "Quantos FPS?", "qual o ping?", temperatura da placa e do processador; avisa sozinho se esquentar demais.
- "Abre o último download", "mostra onde salvou", "procura o arquivo X".
- Ditado: "escreve" e ele digita o que você falar até "pronto".
- Resumo do dia: "o que eu fiz hoje?", "quanto tempo eu joguei?".
- Mensagem no Discord e no WhatsApp, sempre com "Mando?" antes de enviar.

## 1.6.0
- Relógio: timer (com nome, vários de uma vez, pausa, "adiciona 2 minutos", "quanto falta?"), despertador (uma vez, todo dia ou dias úteis, com soneca), lembrete com hora ("me lembra às 3 de ligar pro João") e cronômetro com voltas. Toca um som e fala; "ok" desliga. Fechou ou atualizou o Jarvis? Continua marcado.

## 1.5.9
- Reunião: funciona no Brave (o título da aba não mostra o código; agora ele lê o link na barra de endereço, sem apertar nada) e avisa "Criando a reunião" na hora, em vez de ficar calado.

## 1.5.8
- "Cria uma reunião": abre uma reunião nova no Google Meet (na sua conta do navegador) e deixa o link copiado, é só colar. Entende "faz uma call no meet", "me dá um link de reunião", "nova reunião", "new meeting"...

## 1.5.7
- Mais rápido: comando curto ("pausa", "volume em 30", "clipa") responde ~0,4 s depois que você para de falar; reconhecimento e voz ficam carregados 30 min.
- IA começa a falar em ~2 s (fala enquanto escreve) e já age enquanto escreve; ela também é carregada no "Ei Jarvis".
- Ilha sem repetir o número: "20°  Liguei o ar." em vez de "...deixei em 20 graus".
- Calibrar a voz é obrigatório no primeiro uso.
- Trava: a IA não mexe no ar se você não falou de ar.

## 1.5.6
- Contas: na hora por regra ("quanto é 32 vezes 1 milhão", "15% de 200", "seno de 30", "fatorial de 5") e qualquer conta de exatas pela IA, que monta a expressão e uma calculadora precisa resolve (equação, derivada, integral, limite, juros, combinatória).
- IA local mais rápida: ~3 s em contas e ~5 s em perguntas (antes 8 a 13 s); nunca mais fica minutos escrevendo.
- A IA responde pergunta, curiosidade, opinião e ideia ("como você criaria um agente do Valorant?") em vez de recusar.
- Ilha: o fim da sua frase em "Você disse" não pisca mais.

## 1.5.5
- Conversa com outra pessoa que acorda ele ("mas é um nome americano, né", "o Jarvis é bom, né") não vai mais pra IA: ele fica quieto.
- Respondem na hora: "não", "que não", "novo clipe", "clipa de novo", só "Olá Jarvis", "sei lá, faz alguma coisa" e "... Jarvis, dormir" no fim da frase.
- Música com artista acha mais rápido (buscas em paralelo).

## 1.5.4
- "Toca A Lot do 21 Savage com 15% de volume": toca a música certa e deixa o Spotify em 15 (antes o volume entrava no nome e tocava outra coisa).
- Nomes com número em inglês ("twenty one", "fifty") e "música de artista" acham a faixa do artista certo.

## 1.5.3
- "Faça nada", "não era com você", "foi sem querer", "pode voltar a dormir": ele para na hora (antes ia pra IA e demorava).

## 1.5.2
- "Aumenta mais", "abaixa um pouco" sem dizer o quê: resposta na hora por regra (antes ia pra IA e demorava).
- "Aumenta o volume do Spotify" sobe o Spotify (antes tocava uma música chamada "Volume").

## 1.5.1
- Continua no mesmo alvo: "aumenta mais", "mais um pouco", "abaixa", "de novo" logo depois de mexer no volume do Spotify (ou do ar) continuam nele, não no volume do sistema.
- "Deixa o Spotify em 30" ajusta o volume do Spotify (antes tentava tocar uma música).

## 1.5.0
- Playlist: "quero uma playlist de X" funciona; "músicas de X" e "toca X", quando X não é artista nem música, tocam a playlist (sua primeiro). Quando a IA pede pra tocar playlist, também.
- Comando em inglês no meio do português: "close spotify" (antes RETOMAVA a música), "open discord", "dá um skip", "volume up", "unmute", "liga o AC", "search no google X", "lock no pc".

## 1.4.9
- "Me fala que dia é hoje", "me diz como tá o tempo" e cumprimentos ("Eaê Jarvis", "Bom dia Jarvis") antes do pedido entendidos.

## 1.4.8
- Chamar de outros jeitos: além de "Ei Jarvis", "Eaê", "Olá", "Fala", "Opa", "Bom dia Jarvis". Detector de "Jarvis" em qualquer frase, cerca de 1% de um núcleo.
- Interromper: chamar "Ei Jarvis" enquanto ele pensa ou fala corta na hora e escuta o pedido novo; o anterior é descartado.
- Cancelar por voz: "esquece", "deixa pra lá", "para de falar", "cala a boca", "silêncio", "chega", "cancela isso", "nada não".
- Ícone real de jogo da Steam na ilha (o Warframe aparecia com uma folha em branco).

## 1.4.7
- Fala natural: "você pode", "tem como", "pra mim", "aí", "rapidinho", "por favor", "valeu" não mudam mais o pedido. Testado em 11.610 variações de 33 comandos (antes 61% erravam: "abre o discord rapidinho" procurava o app "discord rapidinho").
- Pesquisa: "pesquisa pra mim no google quanto tá o dólar" pesquisa só "quanto tá o dólar".

## 1.4.6
- Atalhos "Prontos" (Medal, NVIDIA…) perguntam antes de trocar os seus, mostrando o que sai e o que entra (antes apagavam sem perguntar).
- A atualização fecha o launcher que estiver aberto (a janela velha gravava config com as regras antigas).
- Atalhos apertam a tecla pelo código físico e seguram 150 ms: app de clipe dentro de jogo pega melhor.

## 1.4.5
- Atalhos de voz na hora mesmo com enrolação: "clipe isso", "clipa aí", "faz um clipe", "salva o clipe agora". Antes iam pra IA, que demorava.

## 1.4.4
- Animações a 60 quadros/s fixos, medidos nas janelas reais: ilha 16,67 ms ± 0,27 ms por quadro, nenhum atrasado; núcleo 16,67 ms ± 0,38 ms (antes 30 quadros/s).
- Ilha até 7x mais leve por quadro (a música expandida engasgava: 15,6 ms -> 2,3 ms). Núcleo 2x mais leve, com brilho mais suave.

## 1.4.3
- Volume da voz de 5 em 5 (de 5% a 100%).
- O log não mostra mais "Jarvis abrindo" quando só a voz é carregada.

## 1.4.2
- Música: a resposta "Tocando…" mostra a capa do álbum na ilha.
- "Toca Ai Calica" tocava outra (o "ai" era apagado e "Kalica" com K valia mais que "Calica"). Agora compara pelo som e respeita a ordem do Spotify.
- "Melhores do X", "sucessos do X", "hits do X": tocam as mais tocadas do artista. Playlist só vale se bater com o nome pedido.

## 1.4.1
- Launcher maior e menos espremido: janela, botões e espaços 15% maiores, texto do mesmo tamanho.

## 1.4.0
- Corrigido: na 1.3.9 o Jarvis fechava a cada "Ei Jarvis". Atualize.
- Launcher: as novidades não abrem mais uma faixa gigante ao passar o mouse; clique no quadro pra ler tudo.

## 1.3.9
- Ilha nova: ícone pra cada tipo de resposta (clima com chuva ou sol, ar com floco ou vento, timer, clipe, volume, música, YouTube, erro…), número em destaque ("24°", "22°", "30%"), o ícone REAL do programa que ele abriu e a capa real da música. "Pensando" em âmbar quando a resposta demora e aviso de call mutada enquanto ele ouve.
- Núcleo: uma esfera de rede neural que flutua na área de trabalho e reage ao vivo: ondula com o volume do seu microfone, fica âmbar e gira com anéis enquanto pensa, pulsa com cada sílaba da fala e treme em vermelho no erro. Abre com "Ei Jarvis, mostra o núcleo" ou no botão "Ver o núcleo" do launcher; arrasta com o mouse, duplo clique fecha. Sem placa de vídeo: 30 quadros/s com cerca de 1% do processador, e fechada não gasta nada.

## 1.3.8
- Ar LG completo, conferido no perfil do aparelho na API: modo (frio, quente, ventilar, secar), ventilação (baixa a alta, automática, vento natural, nível 1 a 5), aleta subindo e descendo, luz do painel, meio grau ("ar em 22 e meio"), desligar daqui a X tempo, ligar e desligar num horário ("às 7 da manhã", "às 11 da noite") e cancelar o timer.
- Qualquer jeito de falar: testado com 22.145 frases geradas (verbos, ordem, "por favor", "Ei Jarvis", hífen, sem acento). "Mudar o modo do ar-condicionado para ventilador" ia pra IA, demorava e falhava.
- Com o ar desligado, pedir modo, ventilação ou temperatura liga e ajusta. Pedir temperatura no modo ventilar passa pro frio (nesse modo a LG recusa temperatura).
- Só manda o que o aparelho aceita: "modo automático" num ar que não tem responde quais modos ele tem, em vez de dar erro.

## 1.3.7
- "Só a minha voz" com mais folga: o mínimo pra reconhecer o dono caiu de 0,45 pra 0,40 (na prática o dono deu de 0,52 a 0,86). Vale também pra quem já calibrou, sem calibrar de novo.

## 1.3.6
- Ar LG: a temperatura do ar funciona com qualquer verbo ("deixar a temperatura do ar-condicionado em 24 graus" ia pra previsão do tempo; "quero o ar a 23", "ajustar o ar para 21" não faziam nada). Frase com ar-condicionado nunca cai no clima.

## 1.3.5
- Atalhos de clipe já prontos: na primeira vez, o Jarvis vê qual app de clipe está instalado (Medal, NVIDIA, AMD; sem nenhum, o Xbox Game Bar do Windows) e deixa "clipa" e "grava" com as teclas de fábrica dele. Teclas pesquisadas: Medal F8 e Alt+F7, NVIDIA Alt+F10 e Alt+F9, AMD Ctrl+Shift+S, Xbox Win+Alt+G e Win+Alt+R.
- Launcher, Atalhos: prontos pra Medal, NVIDIA, AMD, Xbox e Steam (Ctrl+F11 grava, Ctrl+F12 marca), com as teclas de fábrica.
- Tamanho da ilha: Pequena, Normal, Grande ou Enorme (Configurações, linha da ilha).
- Padrão pra quem instala: voz antiga, natural, com efeito de IA, tudo em português, volume 80% e ilha por cima de jogos.

## 1.3.4
- Só a sua voz ativa o Jarvis: a calibração (launcher, Calibrar voz) grava a sua voz, e um "Ei Jarvis" de outra pessoa (na call ou na sala) é ignorado, sem apitar nem mutar a call. Testado com 21 vozes: a mesma voz deu de 0,78 a 1; outra voz pela call, no máximo 0,48. Dá pra desligar no botão "Só a minha voz". Quem já calibrou precisa calibrar de novo uma vez.
- Botão "Procurar atualização" no launcher, além da conferência automática.
- Música: prefere a versão original e mais popular; slowed, sped up, remix, cover e afins só quando você pede.

## 1.3.3
- Corrigido: o "Ei Jarvis" voltou a ativar de primeira. A regra da 1.3.0 (2 quadros seguidos) barrava "Ei Jarvis" de verdade que dava um pico curto. Pra barrar voz de outras pessoas e ruído vem aí o filtro "só a minha voz".

## 1.3.2
- Volume da voz do Jarvis: no launcher, Configurações, linha "Microfone e volume", botões − e + (de 10% a 100%). Cada clique toca a amostra no volume novo.

## 1.3.1
- Prévia da voz no launcher: em Configurações, cada clique na linha Voz (voz, estilo, efeito, Misto ou Tudo PT) toca uma amostra curta do jeito escolhido. Clicar de novo corta a amostra anterior.

## 1.3.0
- Menos disparo à toa: o "Ei Jarvis" agora precisa ficar acima do limite por 2 quadros seguidos (160 ms). Um "Ei Jarvis" de verdade fica alto por 3 a 8 quadros; ruído de jogo ou call costuma ser um pico só, que agora é ignorado (e anotado no log).

## 1.2.9
- Voz nova: Kokoro (voz Alex, calma). Bem mais natural que a antiga e ainda só na CPU, sem placa de vídeo. A antiga (Piper) fica de reserva.
- Medido nas 155 frases que o Jarvis fala, com reconhecimento de voz: 97,9% das palavras certas (a antiga: 91%); frases com algum erro caíram de 50 para 17.
- A fala começa antes: ele gera a primeira frase, já começa a falar e prepara a próxima enquanto fala. Primeiro som em 0,1 a 0,6 s.
- Launcher, Configurações, Voz: escolha entre Alex, Santa, Dora (feminina) ou a voz antiga.
- Pronúncia ajustada pro Kokoro: Spotify, Claude Code, Xbox, NVIDIA, Wi-Fi, Excel e launcher.

## 1.2.8
- Pronúncia validada no vocabulário inteiro: todas as 155 frases que o Jarvis fala passaram pela voz e por reconhecimento de voz, palavra por palavra.
- Nomes estrangeiros com a sílaba forte certa: "Djárvis" (antes "Jar-VÍS"), launcher, Riot, Client, Claude, anti-cheat, IA ("i-á"), Premium, Medal, Gmail, Bluetooth.
- Números falados por extenso ("24" saía "vintchi-iquatro"). Versão, IP e hora continuam como estão.
- Palavras em português entendidas: Faber 91%, Cadu 95,5%.

## 1.2.7
- O log mostra a nota de cada "Ei Jarvis" ouvido e marca quando o disparo veio sem fala, pra investigar ativação à toa.

## 1.2.6
- Pronúncia do "lh": a voz engolia o som ("trabalho" saía "trabaho", "mulher" saía "moe"). Agora sai certo. Medido com reconhecimento de voz: palavras com lh de 2/30 para 20/30 (calmo) e 23/30 (natural); em frases, 24/24.
- Conferido sílaba por sílaba (lha, lhe, lhi, lho, lhu, nha… nhu, ch, rr, ç, ão, ã, õe, x, qu, gu): os outros sons já saíam bem e não mudaram.

## 1.2.5
- Voz mais calma: estilo "Calmo" (padrão) fala mais devagar, com ritmo regular, um pouco mais grave e pausa entre as frases. Em Configurações > Voz dá pra voltar pro "Natural" e ligar um efeito leve de "IA".
- "Música. Parar música." (palavra solta antes do comando) não vai mais pra IA, que demora: ele tenta cada frase e pausa na hora.

## 1.2.4
- "Abre o Roblox" (e qualquer programa que se atualiza e muda de pasta): a lista de programas se atualiza sozinha a cada 10 minutos e na hora em que o atalho guardado não existe mais. Antes ele dizia "Abrindo" e nada abria.
- Valorant: a Riot desligou a abertura automática do jogo pelo atalho. O Jarvis abre o Riot Client na página do jogo e avisa pra clicar em Jogar (não fecha mais o Riot Client à toa).

## 1.2.3
- "Abre o Valorant" com o Riot Client já aberto: antes só trazia o cliente pra frente (o Riot não abre o jogo se o cliente já está aberto); agora ele reinicia o Riot Client e o jogo abre sozinho. Vale pro LoL também.
- Configurações: "Pronúncia" com "Misto" (nomes em inglês com voz inglesa) ou "Tudo em português".

## 1.2.2
- Mutar a call: modo "Alternar" (padrão), pro atalho "Ativar/desativar microfone" do Discord: aperta uma vez no "Ei Jarvis" e outra quando ele entende o pedido. O modo "Segurar" continua pra "Pressionar para silenciar".
- Agora desmuta assim que ele entende o pedido (antes esperava a resposta) e também muta enquanto ele espera o seu "sim" numa confirmação.
- O log registra quando ele muta e desmuta.

## 1.2.1
- Mutar a call enquanto fala com o Jarvis: no "Ei Jarvis" ele segura a tecla de "Pressionar para silenciar" do Discord (ou outro app de chamada) e solta quando termina de responder. Se travar, solta sozinho em 60 s.
- No launcher, em Atalhos de voz: escolha a tecla (sugestão: F13) e o botão "Apertar em 3 s" pra gravar ela no Discord.

## 1.2.0
- Ar LG: "a temperatura do ar-condicionado em 20" (com hífen) caía no clima; agora muda a temperatura. Também entende "muda/altera/troca a temperatura do ar".
- Ar LG: usa a chave de temperatura que o seu modelo informa e os limites dele; com o ar desligado, avisa pra ligar antes (a LG recusa).

## 1.1.9
- Acentos na fala: quando ele repete o que você disse ("Abrindo área de trabalho", "Lembrete: ligar pra mãe", "Clima em São Paulo"), agora fala com acento. Antes lia "area", "mae", "sao paulo".
- A busca no Spotify e no YouTube também vai com acento ("matuê", "joão gomes").

## 1.1.8
- Launcher com reparo ("/reparar"): refaz atalhos com ícone, registro em Programas e abrir com o Windows, apontando pro lugar certo.

## 1.1.7
- Spotify sem Premium: "toca tal música" agora funciona com conta grátis, abrindo a música no Spotify do PC. A janela que você estava usando (até o jogo) volta pra frente sozinha.
- Álbum e artista sem Premium: toca a primeira faixa do álbum ou a mais tocada do artista.

## 1.1.6
- Abrir o launcher no meio de uma atualização em segundo plano mostra "Atualizando em segundo plano…" (antes aparecia "Instalada: nenhuma") e a tela se atualiza sozinha quando termina.

## 1.1.5
- Atalho com ID de app próprio (ferpgshy.Jarvis): a pesquisa do Iniciar passa a mostrar o ícone do Jarvis em vez de uma folha em branco.

## 1.1.4
- O atalho "Jarvis" não é mais regravado a cada atualização (isso fazia a pesquisa do Iniciar mostrar um ícone em branco).

## 1.1.3
- Atalhos de voz: "Ei Jarvis, clipa" aperta o atalho do seu app de clipe (Medal, NVIDIA, Xbox Game Bar ou o que você cadastrar), também durante o jogo.
- No launcher: Configurações > Atalhos de voz. Botões prontos e a tecla você marca apertando a combinação.

## 1.1.2
- Só uma instalação por vez: se o Jarvis estiver se atualizando sozinho e você clicar em Atualizar, uma espera a outra em vez de brigar pelos arquivos.

## 1.1.1
- Ar-condicionado LG pela voz (API oficial ThinQ): "liga o ar", "ar em 23", "modo frio", "ventilação alta", "aumenta o ar", "como tá o ar?". Configura no launcher, em "Ar LG".
- "Fecha a Steam" com ela só na bandeja: agora fecha (pelo comando oficial da Steam). Outros apps de bandeja: ele avisa e oferece o "força o fechamento".

## 1.1.0
- Nomes e títulos em inglês com pronúncia de inglês ("Shape of You", "Counter Strike", "Ed Sheeran"): esses trechos saem com uma voz inglesa e o resto continua com a voz brasileira. Medido: acerto de 58% para 90%.
- Dá pra desligar em Configurações, "Voz em inglês nos nomes".

## 1.0.9
- Ilha mais fluida: 60 quadros por segundo enquanto anima (antes 30) e sem o engasgo de até 100 ms no começo de cada animação. Parada, continua sem redesenhar nada.

## 1.0.8
- Um atalho só, "Jarvis": dormindo, acorda; acordado, abre o launcher.
- Atalhos com o ícone do Jarvis (antes aparecia um ícone genérico no Iniciar).

## 1.0.7
- Ilha redesenhada: a largura acompanha o texto e o conteúdo fica centralizado, com o mesmo respiro dos dois lados.
- Configurações: atalhos no Menu Iniciar e na Área de Trabalho (liga e desliga) e "Fixar no Iniciar…".

## 1.0.6
- Tela de Configurações no launcher: ilha (no topo, por cima de jogos, música), confirmar antes de desligar, atualizar sozinho, abrir com o Windows, microfone, cidade do clima e limite de chamadas de IA.

## 1.0.5
- A ilha volta pra frente sempre que aparece: não fica mais escondida atrás de jogo ou app "sempre no topo".
- Pra ela aparecer por cima de jogo em tela cheia, ligue "ilha_em_jogo": true na config.

## 1.0.4
- Mande a IA fazer: "Ei Jarvis, pede pro Claude organizar os Downloads". Funciona com Claude, Codex, Antigravity e Copilot, usando a sua conta.
- A IA mostra o plano, só faz depois do seu "sim" e avisa quando termina. "Cancela" para no meio.
- No launcher, na parte de IA: escolher, instalar e entrar na conta de cada uma.

## 1.0.3
- Atualização em segundo plano: quando sai versão nova, o Jarvis se atualiza sozinho, sem abrir janela e nunca durante um jogo em tela cheia.
- Dá pra desligar com "atualizar_sozinho": false na config.

## 1.0.2
- Atalho "Jarvis" com o Jarvis já acordado abre o launcher (com o botão de fazer dormir).
- Novo atalho "Jarvis Launcher" no Menu Iniciar, que sempre abre a janela.

## 1.0.1
- Botão "Fazer o Jarvis dormir" no launcher, que também mostra se ele está acordado.
- "Abrir" mais esperto: não confunde nomes parecidos e abre o site quando o programa não está instalado.
- Telas do Windows por voz: bluetooth, wifi, som, lixeira, Windows Update e mais.
- Mais sites conhecidos (TikTok, Instagram, Pinterest, Drive, Mapas...).

## 1.0.0
- Primeira versão pública: fale "Ei Jarvis" e controle o PC pela voz.
- Abre programas, organiza janelas, procura vídeos e sites, cuida do volume e da música.
- Clima, horas, lembretes e perguntas livres com IA local opcional.
- Ilha no topo da tela que só aparece quando você fala com ele.
- Jarvis-Launcher: instala, atualiza, calibra a voz e conecta o Spotify, tudo numa janela.
