# Roteiro: o que fazer, em que ordem

**Leia quando não souber o próximo passo.** São cinco passos, um por vez. Terminou um, reaudita e vai para o seguinte. Pedido do Founder em 31/12/2026: "eu começo a desenvolver uma coisa, depois penso e desenvolvo outra, e nunca termino".

**Destino:** um canal no ar que produz com nota 4, a um custo conhecido, e melhora com os próprios números.

| Passo | O que acontece | Terminou quando | Meta |
| --- | --- | --- | --- |
| **1. Provar** | Fechar motor, radar e pacote | Dois de três vídeos do motor com nota 4 ou mais | 3 de janeiro |
| **2. Pôr no ar** | Escolher o canal e publicar o primeiro vídeo | Um vídeo público, com pacote e ficha | 10 de janeiro |
| **3. Repetir** | 12 vídeos na mesma linha, sem criar peça nova | 12 publicados e lidos em 7 dias | 4 a 6 semanas |
| **4. Baratear** | Escolher IA e motor por custo e nota (MVP14) | Regra única em uso, com a nota mantida | 1 semana |
| **5. Crescer** | Escolher **um** caminho, com os números | Um caminho provado | Decidir na hora |

As datas são metas, não prazos. **Estamos no passo 1.**

**Mudança do Founder, 31/12/2026: o primeiro vídeo público será o polvo do Sandeco (nota 4,5), sem esperar o motor.** O pacote e a publicação precisam de um vídeo bom, não de um motor específico. A prova do MVP7 continua em paralelo, com a mesma régua. Isto não escolhe o motor principal: a escolha continua depois da prova e do relatório comparativo.

**Canal para crianças, decisão do Founder em 31/12/2026.** Os vídeos serão marcados como feitos para crianças. No YouTube, isso desliga comentários, sininho, telas finais e anúncio personalizado. Nome, promessa e idade foram escolhidos no passo 2A: Turma do Polvo, de 6 a 9 anos. A régua da prova do MVP7 não muda.

## As quatro regras para terminar

1. **Um passo por vez.** Dentro do passo 1, os MVPs 7, 11, 12 e 13 andam juntos. Depois dele, uma frente só. Única exceção: o passo 2, com o polvo do Sandeco, pode andar enquanto a prova do motor roda.
2. **Ideia nova vai para o banco do AVP** e só é lida na reauditoria. A pergunta é: "isto ajuda a terminar o passo atual?". Se não, espera.
3. **Terminar é o Founder ver, usar ou publicar.** PR aprovada não conta como fim de passo.
4. **O passo 2 não espera o motor.** Começa com um vídeo do Sandeco já pronto e com nota 4 ou mais. Não se faz vídeo novo do Sandeco para isso. Antes de publicar: licença da voz, da música e das imagens confirmada, canal escolhido e autorização do Founder.

## Ponto de parada, 31/12/2026 às 14h35

Quem fecha uma tarefa atualiza esta lista. É por ela que uma conversa nova começa, sem reler as antigas.

- **MVP7: PARADO pelo Founder em 31/12/2026.** O que serve, o que falhou e o que falta para voltar: [relatório da parada](../mvp7/RELATORIO-PARADA.md). Não rodar vídeo sem decisão nova. **O Founder esclareceu em 31/12 que não queria parar:** a ordem saiu de um texto pronto da central, colado antes da resposta do MVP11. **Próximo:** o MVP11 busca em várias fontes ([auditoria](../mvp7/FONTES-DE-IMAGEM.md#auditoria-transversal-de-31122026)) e conta as corujas; com 9 boas, uma girando a cabeça, o Founder decide se religa. Histórico: tarefas 1 a 3 prontas (#440 e #445 na `main`). O crítico só ajuda; corpo torcido e braço a mais ainda passam. **Em andamento: tarefa 4, a prova, um vídeo por vez.** Céu vermelho: folha 52957337523, vídeo com a voz Thiago na execução 52959571761, **terminou sem vídeo às 10h47.** O revisor do motor barrou a montagem: imagem parada em 50% do vídeo (limite 40%) e 10,9 s seguidos sem filmagem (limite 6 s). O radar já tinha achado só 1 filmagem de céu vermelho. Sem vídeo, não há nota. Folha nova na execução 52984948333: trocou 6, 7, 8 e 12; a 13 ficou a antiga. Conta da central: 26% de imagem parada e no máximo 4,7 s seguidos, dentro dos limites. A central olhou as cenas e recomenda produzir; fracas: 9 (cabine de avião), 11 (foguete) e 12 (cinza). **Defeito visto:** a folha antiga chamava de filmagem cenas que o revisor contou como paradas; medir o movimento antes de mostrar a folha, depois deste vídeo. O Founder autorizou a etapa `video`; a execução 52998952967 falhou na voz em 1 minuto (`SIGILL`), antes da montagem. Causa provável: o programa de voz foi compilado para o processador de uma máquina, guardado no cache e usado em outra. Não é defeito da folha. **Próximo:** a conversa do MVP7 corrigir a compilação e o cache, e rodar de novo com a mesma folha. Coruja: prévia 52881512619; o vídeo espera a nota do céu vermelho. Terceiro tema: trocar a obsidiana, se o Founder concordar. Notas: gato e polvo do motor, 3,5. **Execução 53000383254: a voz passou com o conserto da PR 462, mas o vídeo foi barrado de novo:** 49% de imagem parada (limite 40%) e 7,3 s seguidos (limite 6). A conta da central, 26%, estava errada. **Causa, pelos registros:** a produção escolhe as cenas de novo e não usa só o que a folha mostrou. Recusou as candidatas das cenas 2, 9 e 13, por corte, tremido, texto ou assunto, e pôs desenhos parados; 6 e 10 já eram fotos. **Segunda produção barrada pelo mesmo motivo: parar.** Próximo, só com o sim do Founder: a folha passar pelas mesmas conferências da produção, e a produção usar exatamente os arquivos aprovados. Não produzir outro vídeo antes disso. **Atualização: céu vermelho encerrado pelo Founder como tentativa sem nota 4.** A coruja e o terceiro vídeo precisam de 4 ou mais; se a coruja ficar abaixo, o motor para. A PR 466 faz a folha conferir os arquivos reais. A folha da coruja (53021102928) deu AINDA NÃO PODE.
- **MVP11:** tarefa 1 pronta; tarefa 2 no ramo `lab/radar-conferir-tema`, sem PR. Na última rodada da obsidiana (52957998690) a máquina não caiu, com a memória solta a cada quatro vídeos. A resposta foi NÃO DEU PARA CONFERIR: 21 de 36 vídeos olhados em 34 minutos, 4 confirmados e nenhum de obsidiana. Defeito visto: recusou um vídeo cujo título diz "Obsidian rock formation". Céu vermelho (52963816489): **SERVE COM RISCO**, em 31 minutos. 8 filmagens confirmadas, e o confortável é 12; só 1 mostra céu vermelho. 23 olhadas, 12 sem olhar por falta de tempo. **Parado:** o Founder não quer mais trabalho nesta parte agora.
- **MVP12:** tarefas 1 a 4 prontas (#446, #449 e #452 na `main`). A demonstração do polvo do motor foi aprovada com o título 1 e a capa 3; a 2 foi vetada. **O Founder não quer decidir por gosto:** o sistema entrega uma capa e um título, e ele só veta. Régua automática na `main` (#467). Passou no teste de aceite na segunda tentativa, com limites escritos em [MVP12-PACOTE](MVP12-PACOTE.md#régua-automática-uma-capa-e-um-título). **Próximo:** usar no polvo do Sandeco (passo 2).
- **Primeiro vídeo programado pelo Founder em 31/12/2026:** "Por que o polvo tem três corações?", no canal [@TurmadoPolvo](https://www.youtube.com/@TurmadoPolvo), público em 03/01/2027 às 10h ([vídeo](https://youtu.be/O63fIHHBPBk)). Conferir no dia se entrou no ar; anotar os números na ficha em 24 h, 7 e 28 dias. O passo 2 só fecha com o vídeo público.
- **MVP13:** tarefas 1 e 2 prontas. Tarefa 3, o diagnóstico, feita com números inventados; com menos de 5 vídeos, diz que é cedo. Tarefa 4 preparada, sem ligar nada: [passo a passo](CONECTAR-O-CANAL.md). O relatório de capa não precisa ser ligado antes do primeiro vídeo. **Próximo:** ler os 7 dias do polvo pelo arquivo do Studio, a partir de 12/01/2027.
- **Voz do canal: Leticia, da Azure (abaixo). Em segundo lugar, "Oito 3.2", criada por descrição na ElevenLabs. Nota 4 do Founder,** que achou o sotaque brasileiro e "brânquias" natural já na versão anterior (2.3). Nenhum defeito citado. Medida no texto do polvo: 250 Hz, variação de 4,9 semitons e cerca de 162 palavras por minuto; sugestão de velocidade 0,95. **TRAVADA pelo contrato, lido em 31/12/2026** (textos e prints trazidos pelo Founder, versão de 09/10/2026). A política de usos proibidos, parte 1, proíbe "apps, products, or experiences directed at individuals under 18" sem avaliação e aprovação **por escrito**. Ela não cita vídeo do YouTube, mas o canal é feito para crianças, então tratamos como proibido até a resposta. O resto serve: uso comercial só no plano pago (Starter, US$ 1 no primeiro mês e US$ 6 depois, mais impostos), sem reembolso e com renovação automática. Voz de menor não pode ser enviada para criar voz. A parte 12 não foi lida. **Próximo:** o Founder pedir a aprovação por escrito; plano B: a Leticia, da Azure, abaixo. O Founder não tem quem grave. Sem assinatura e sem gasto. As outras, em 31/12/2026:
  - **Amazon Polly: Camila reprovada para este canal.** O Founder ouviu a amostra oficial: "não é ruim, mas não é uma voz infantil", parece jornalista. Sem número. Pode servir a um canal adulto. Carolina e Leo não foram ouvidas. Contrato lido na página oficial em 31/12/2026. As [perguntas oficiais](https://aws.amazon.com/polly/faqs/) dizem que pode usar em programas dirigidos a menores de 13 anos, cumprindo os [termos](https://aws.amazon.com/service-terms/) e a COPPA, que o áudio é do cliente e que não há limite para guardar e reusar. [Preço](https://aws.amazon.com/polly/pricing/): US$ 30 por milhão de caracteres; o polvo tem cerca de 830. A [conta nova](https://aws.amazon.com/free/free-tier-faqs/) entra no plano grátis por até 6 meses e pede cartão de crédito ou débito para verificação. Criar conta exige o Founder e registro no AVP, porque a FD-044 só cobre a Azure.
  - **Supertonic 3: reprovada.** O Founder ouviu e achou "muito robótica", pior na palavra "brânquias". Não deu número. Não entra na FD-044, e a mensagem para a Supertone não é necessária.
  - **Leticia, da Azure: escolhida para o canal. Nota 4 do Founder em 31/12/2026,** no começo do texto do polvo, ouvida na galeria oficial, sem cadastro: "ela não soou americana, ela soou criança". Manteve 4 na narração inteira; pior defeito: "brânquias" soa americana. O Founder mandou tirar a palavra. "Guelras" teve quase o mesmo problema e criança também não conhece: foi erro de roteiro. As falas 2, 3 e 9 agora explicam a ideia sem o nome técnico ("ele puxa a água para dentro e tira o oxigênio dela"). **A API funciona** no recurso grátis F0, com a chave no cofre do ambiente do Claude. As 9 falas cabem nas cenas sem acelerar, com 0,3 s entre as frases. A versão com palavras fáceis recebeu nota 4. **AUTORIZO VOZ PAGA escrito pelo Founder em 31/12/2026,** dentro da FD-044: teto de US$ 5, conta com a trava de gasto ligada, consumo só do crédito. **Voz final gerada em 31/12/2026 pela API,** recurso já no S0 segundo o Founder; 30 pedidos seguidos passaram, acima do limite do F0. 770 letras, cerca de US$ 0,01 pela tabela, do crédito. É a única voz em português do Brasil que a [lista oficial](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts) marca como infantil ("Child"). O Founder tem cartão de crédito. A conta grátis e o recurso F0 foram abertos em 31/12/2026, sem gasto. No Brasil, a Azure [aceita apenas cartão de crédito](https://azure.microsoft.com/pt-br/pricing/purchase-options/azure-account), não virtual nem pré-pago. **Licença confirmada no contrato:** os [Product Terms](https://www.microsoft.com/licensing/terms/product/MicrosoftAzureServices/all), item "TTS Service output use rights", permitem uso comercial do áudio das vozes prontas só a cliente do plano pago (S0). Não achamos proibição para vídeo infantil; o contrato não cita o caso. O [código de conduta](https://learn.microsoft.com/en-us/legal/ai-code-of-conduct) exige avisar que a voz é artificial; em conteúdo infantil, a Microsoft [recomenda avisar os pais](https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/speech-service/text-to-speech/concepts-disclosure-patterns). O plano grátis (F0) serve só para teste. **Preço:** [US$ 15 por milhão de caracteres](https://azure.microsoft.com/en-us/pricing/details/speech/), sem imposto. **Trava:** o orçamento da Azure [só avisa, não corta](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets); o corte automático só existe na [conta gratuita](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/spending-limit). A FD-044 continua valendo, sem gasto: só com AUTORIZO VOZ PAGA.
  - **Qwen3-TTS VoiceDesign: reprovada de vez.** Licença boa (Apache-2.0), mas o Founder ouviu a voz de personagem no texto do polvo: "um americano falando como um brasileiro". A entonação agradou; o sotaque, não. Sem número. Já tinha sido reprovada em 30/12. Não testar de novo.
  - **Thiago com efeito de personagem: reprovada.** O Founder ouviu três versões e não gostou de nenhuma. Sem número.
  - **Voz gravada por uma pessoa da família: guardada como ideia** para um segundo personagem, com a Oito 3.2 narrando. Só no passo 5. Se for menor de idade, só com autorização escrita dos responsáveis e sem clonar. Áudio e regras de uso no AVP, que é privado: `docs/ideias/segunda-voz`. Não copiar para cá.
  - **Puck pelo Google Cloud: a dúvida é só de contrato.** A voz existe em português na [Chirp 3 HD](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd); não ouvimos se soa igual à Puck do Gemini. [Preço](https://cloud.google.com/text-to-speech/pricing): 1 milhão de caracteres grátis por mês, depois US$ 30 por milhão, com cobrança ativada. [Pagamento](https://docs.cloud.google.com/billing/docs/how-to/payment-methods): aceita débito Visa ou Mastercard, menos os que exigem dupla confirmação. Os [termos](https://cloud.google.com/terms/service-terms), item 20(d), proíbem IA generativa em serviço online dirigido a menores de 18. A [lista de serviços](https://cloud.google.com/terms/services) põe o Text-to-Speech fora do grupo de IA generativa, mas inclui nele "any generative AI features" de qualquer serviço. **NÃO CONFIRMADO se a Puck num vídeo infantil é permitida.** Só o Google responde. Usar exige resposta por escrito e decisão nova no AVP. A Puck do Gemini (#448, rascunho) fica só para uso privado.
- **Polvo do Sandeco:** pasta conferida pelo relatório da conversa do Sandeco; a central não viu os arquivos. Usar a versão deitada. Falta `dossie.json`. **Som trocado pela Leticia em 31/12/2026** (`polvo-leticia.mp4`, 59,4 s, -16,1 LUFS), segundo a conversa do Sandeco, com `legendas.srt` e ficha. **Nota 4 do Founder para o vídeo.** Pior defeito: pouca movimentação, "basicamente é um slide, mas não estático". Falta: dossiê, pacote e aviso de voz artificial na descrição. **Erro de fato na fala 6,** achado no ensaio 2B: dizia que o polvo tem mais corações porque o sangue leva menos oxigênio. A [Live Science](https://www.livescience.com/how-many-hearts-does-an-octopus-have) trata isso como engano: o sangue perde pressão nas brânquias e precisa de outro empurrão. Corrigido no `polvo-leticia-2.mp4`: "O sangue azul leva menos oxigênio que o nosso. Ele perde força, e o coração grande dá outro empurrão!". **Nota 4 do Founder;** pior defeito: corte aos 31,1 s que parece colagem, porque o polvo pula de posição com o fundo quase igual. **É deitado, então conta como vídeo longo, não Short.** A versão em pé tem legenda antiga gravada, com "brânquias"; precisa ser refeita antes de virar Short. O ensaio do MVP13 não confere a licença da voz: um PRONTO não libera a voz. O código do Antares não entra no GitHub. **Troca de voz preparada, segundo a conversa do Sandeco:** o vídeo não tem música nem efeitos; são 9 falas, com folga de até 0,3 s cada, então 0,95 não serve. O `narracao.txt` está no computador do Founder. **Licença do Antares:** MIT no pacote oficial 0.1.x, conferida no registro público; a versão instalada, 0.2.9, não está nesse registro, mas os agentes dela declaram MIT, segundo a conversa do Sandeco. **Conta do ritmo, estimada pela amostra da Oito 3.2:** cabe com velocidade perto de 1,08 e três frases mais curtas (cenas 4, 6 e 8); sem encurtar, as cenas 6 e 8 pedem 1,12 a 1,13. Só o áudio real confirma.
- **Passo 2A: concluído em 31/12/2026.** O Founder escolheu o **CANAL 1, Turma do Polvo** (`@turmadopolvo`; antes, Oito Porquês), para 6 a 9 anos: [CANAL-OPCOES.md](CANAL-OPCOES.md). Só o polvo está pronto para ele; faltam 11 vídeos para chegar a 12. O céu vermelho é da ovelhinha e não conta. Conta não criada; nome conferido no INPI e no YouTube, sem marca igual. **Próximo: pacote e ensaio com o polvo de voz final**, antes do ensaio 2B. O resto não espera: a voz entra por último.
- **Conversa central:** falta o relatório Sandeco contra motor, depois da prova.

## Gastar menos tokens

1. **Uma conversa por tarefa.** Terminou, fecha. A próxima começa pelo ponto de parada, não pelo chat antigo.
2. **Conversa que passou de muitas idas e vindas:** peça o ponto de parada e abra outra.
3. **Escolha o modelo ao abrir a conversa e não troque no meio.** Trocar faz o Claude reler tudo a preço cheio.
4. **Opus** para motor, crítico e auditoria. **Sonnet** para teste em tarefa simples e bem descrita. Se precisar refazer, a economia acabou: volte ao Opus.
5. **Sem corrente de várias IAs por enquanto.** Quem revisa já é outra conversa, a central. Cada IA a mais relê do zero e dá mais trabalho ao Founder.

**Como a conta funciona:** reler custa [um décimo](https://platform.claude.com/docs/en/about-claude/pricing) do preço de ler pela primeira vez na maioria dos modelos. Numa rodada do MVP7, 98% dos tokens eram releitura, mas isso dá cerca de 70% do custo pela tabela da API. Continua sendo o maior gasto. No plano mensal, o peso exato não foi confirmado.

## Como cada crítica de 31/12 se resolve

| Crítica | Onde se resolve | Prova |
| --- | --- | --- |
| Nada publicado | Passo 2 | Endereço do vídeo público |
| Canal sem nome, público e promessa | Passo 2 | Uma frase aprovada pelo Founder |
| Mais peças começadas do que terminadas | Regras 1 e 2 | Nenhuma frente nova no passo 3 |
| Custo por vídeo não medido | Relatório do passo 1 e MVP14 | Tokens, reais, horas de máquina e minutos do Founder, por vídeo aprovado |
| Só o Founder avalia | Passo 3 | CTR, retenção e quem ficou no Short |

## O que fazer com os MVPs antigos

**Não reabrir nenhum.** Cada um vira peça de um passo:

| MVP | O que serve | Onde entra |
| --- | --- | --- |
| 1 | Aprovação por etapa e ficha | Já em uso |
| 2 | Regras de capa e retenção | Já em uso nos MVPs 7 e 12 |
| 2 | Teste que compara IAs e limite de gasto | Passo 4, MVP14 |
| 3 | Tabela de IA por tarefa, com nota mínima e reserva | Passo 4, MVP14 |
| 3 | Salmos desenhados | Passo 5, como estilo |
| 4 | Pessoas em movimento | Passo 5, como estilo |
| Sandeco | Personagem 3D | Passo 2, primeiro vídeo; depois, conforme o relatório comparativo |

MVP8 (idiomas), MVP9 (música) e MVP10 (Maria Faz a Conta) esperam o passo 5.

## Passo 1: provar

Textos prontos em [PROMPTS.md](PROMPTS.md), cada um com a condição **só use quando**. O que falta:

- **MVP7:** os três vídeos da prova.
- **MVP11:** conferir tema digitado. As tarefas 3 e 4 esperam o passo 3.
- **MVP12:** nada; o botão espera o primeiro vídeo publicado.
- **MVP13:** parado; volta no passo 2.
- **Conversa central:** relatório que compara Sandeco e motor, como manda o [mapa](README.md#sandeco-ou-motor).

## Passo 2: pôr no ar

**2A. Escolher o canal.** Conversa nova:

```text
COMEÇAR PASSO 2, só a parte 2A do roteiro do Biblr: escolher o canal. Só pesquisa e recomendação, sem código.
Já decidi: o canal é para crianças, e o primeiro vídeo é o polvo do Sandeco, se a voz for liberada.
Leia video-biblico-pipeline/docs/produto/ROTEIRO.md e README.md. No AVP, leia docs/ideias/ESTUDIO-ESTILOS-E-CANAIS.md. Confira o que já foi pesquisado antes de ir à internet.

Traga três opções de canal infantil em que o polvo caiba. Para cada uma:
- nome livre no YouTube, idade das crianças e uma frase de promessa para elas e para os pais;
- quem produz: Sandeco, com personagem 3D, ou motor do MVP7, com filmagem real; e o que isso custa em 12 vídeos, com os números já medidos;
- por que alguém assinaria, e não só veria um vídeo;
- dez temas; se for o motor, com filmagem livre suficiente;
- três canais parecidos, o que fazem bem e o que falta neles;
- riscos de direitos e de conteúdo repetido.
Traga também, com link oficial, as regras do YouTube para conteúdo infantil: o que a marcação desliga, como fica a receita e o que derruba um canal infantil. Diga se a tabela de horários do MVP12 serve para crianças.
Recomende uma e diga o que faria você mudar de ideia. Até duas páginas. Não crie conta. Eu escolho.
```

**2B. Ensaio com as quatro partes.** Conversa nova, depois do canal escolhido:

```text
Passo 2B do roteiro do Biblr: um vídeo passa pelas quatro partes sem ninguém corrigir arquivo à mão.
Leia AGENTS.md e video-biblico-pipeline/docs/produto/ROTEIRO.md, README.md, MVP12-PACOTE.md e MVP13-PUBLICACAO.md.

Use um vídeo com nota 4 ou mais: tema.json, vídeo, pacote.json e ensaio de publicação. Conserte só o que impedir a passagem, em PRs pequenas, e liste cada conserto. Não crie função nova.
Entregue a pasta pronta para eu postar à mão, com título, capa, descrição, créditos e horário, e um passo a passo com cliques. Quem publica sou eu.
Primeiro mostre o que vai fazer, em até meia página, e espere eu digitar PODE SEGUIR. R$ 0, sem merge.
```

O primeiro vídeo é postado **à mão**. Ligar a conta (MVP13, tarefa 4) só vale quando postar à mão cansar.

## Passo 3: repetir

**Três vídeos por semana, por quatro semanas.** Mesma linha, mesmo formato, uma mudança por vez. Só se programa o que impedir a próxima postagem.

Uma vez por semana, conversa nova:

```text
Passo 3 do roteiro do Biblr: semana de publicação número __.
Leia video-biblico-pipeline/docs/produto/ROTEIRO.md. Anexei o arquivo exportado do YouTube Studio e as minhas notas.

1. Leia os resultados de 7 dias dos vídeos que já fecharam. O que não souber fica vazio.
2. Diga em cinco linhas: o que foi melhor, o que foi pior e a causa provável. Com menos de cinco vídeos, diga que é cedo para concluir.
3. Sugira os três temas da semana e uma única mudança para testar.
4. Registre por vídeo: nota, tokens, reais, horas de máquina e meus minutos.
Não crie função nova. Resultado do canal não entra no repositório, que é público.
```

**Parar se:** seis vídeos seguidos ficarem abaixo de 4. Nesse caso, reauditar antes de continuar.

## Passo 4: baratear

Escopo e texto pronto em [MVP14-CUSTO.md](MVP14-CUSTO.md). O controle de custos começa em 01/01/2027 (FD-048, depois do merge no AVP), como apoio e sem esperar o passo 3. A regra de escolha fica provisória até os números do passo 3 confirmarem.

## Passo 5: crescer, por um caminho só

| Se os 12 vídeos mostrarem | Caminho |
| --- | --- |
| Boa retenção e gente assinando | Vídeos longos, por capítulos (motor, versão 2) |
| Boa retenção e pouco ganho por visualização | Outro idioma (MVP8) |
| Público que pergunta por produto | Afiliado (MVP10) |
| Capa boa e retenção ruim | Nenhum. Melhorar roteiro e voz primeiro |
| Poucas impressões | Nenhum. Trocar tema ou linha e repetir o passo 3 |

## Reauditoria, no fim de cada passo

Na conversa central, ou em uma nova:

```text
Reauditoria do roteiro do Biblr: terminei o passo __.
Leia video-biblico-pipeline/docs/produto/ROTEIRO.md, a página AGORA do AVP, o banco de ideias e as PRs abertas e fechadas desde o último passo.

1. O passo terminou mesmo? Mostre a prova que eu posso ver. Se não, o que falta?
2. O que aprendemos, o que não repetir e quanto custou: tokens, reais, horas de máquina e meu tempo.
3. O que existe e não está sendo usado? Reaproveitar, guardar ou apagar?
4. Alguma ideia do banco ajuda no próximo passo? No máximo uma.
5. O próximo passo continua certo? Se mudar, diga por quê e atualize o ROTEIRO.md em uma PR, sem merge.
Seja crítico. Até uma página, com um único próximo passo e o texto pronto para colar.
```

## Lembretes por passo

**A IA lê esta tabela ao começar e avisa o Founder do que vale para a tarefa.** Ele não precisa lembrar. Lembrete só avisa: não começa trabalho, não muda a ordem e não cria tarefa.

| Quando | Lembrar | Onde está |
| --- | --- | --- |
| Passo 1, ao mexer no crítico ou julgar um vídeo da prova | Aviso só vira reprovação com notas do Founder. Todo defeito que ele apontar vira exemplo escrito do que reprovar | [Regras do crítico](../mvp7/REGRAS-DO-CRITICO.md) |
| Vídeo do Sandeco, em qualquer passo | A conversa roda no computador do Founder e não lê estas regras sozinha. Todo vídeo precisa de ficha e de voz que possa ser publicada. Código e material do Antares não entram no GitHub. Ao fechar, trazer um resumo para o ponto de parada | [Sandeco ou motor](README.md#sandeco-ou-motor) |
| Passo 2, antes de publicar | Conferir a licença de voz, música e imagens, e o aviso de voz artificial. O ensaio não confere isso | Ponto de parada, nesta página |
| Passo 3, ao escrever cada roteiro | **Teste do final previsível:** mostrar à IA os últimos roteiros e o começo do novo, sem o final. Se ela adivinhar, a história está repetida: mudar o tipo de história ou o final. Só avisa | AVP, `docs/ideias/2026-12-31-lote-videos-youtube-ia.md` |
| Passo 3, ao escrever cada roteiro | **Fato conferido antes da voz:** cada afirmação com fonte aberta e lida, principalmente todo "por isso". No polvo, o erro só apareceu depois do vídeo pronto | Este arquivo, polvo do Sandeco |
| Passo 3, ao escrever cada roteiro | **Palavra que criança usa** (pedido do Founder, 31/12/2026): ensinar pelo fácil. Trocar termo técnico pela ideia, e não por outro termo difícil: nem "brânquias" nem "guelras", e sim "ele tira o oxigênio da água". Perguntar de cada palavra: uma criança de 6 anos fala isso? Trocar também o que a voz artificial erra ou que complica a tradução. Se o termo técnico for indispensável, no máximo um por vídeo, explicado na hora | Este arquivo, voz Leticia |
| Passo 3, ao planejar as cenas | **Corte sem pulo** (defeito visto pelo Founder no polvo, aos 31,1 s): entre duas cenas com o mesmo fundo, continuar o movimento do personagem ou mudar bem o ângulo. Nunca só trocar a posição dele | Este arquivo, polvo do Sandeco |
| Passo 3, antes do segundo vídeo | **Postar sem preencher à mão** (pedido do Founder, 31/12/2026): entregar a pasta do [guia de postagem](GUIA-DE-POSTAGEM.md), com quatro arquivos. Depois do primeiro vídeo no ar, tarefas 4 e 5 do MVP13: envio agendado pela API; o Founder só aprova | Este arquivo |
| Passo 3, ao montar cada vídeo, a partir do segundo | **Marca e convite dentro da imagem** (pedido do Founder, 31/12/2026): logo pequeno e `@TurmadoPolvo` discretos o vídeo todo; no fim, 3 a 4 s com o nome e o convite "Peça a um adulto para se inscrever". Sem sininho: em vídeo infantil, o YouTube [desliga](https://support.google.com/youtube/answer/10456525?hl=en) sininho, tela final e marca d'água dele. Não refazer o polvo. Marca invisível e C2PA (#156) seguem para depois | Este arquivo |
| Passo 3, ao escrever cada roteiro | **Ser lembrado** (pedido do Founder, 31/12/2026; aceito para o segundo vídeo, [Lua](VIDEO-02-LUA.md)): abertura, bordão, som, visual e final sempre iguais | [Marca e audiência](MARCA-E-AUDIENCIA.md) |
| Passo 3, quando a imagem ficar feia | Comparar por números com uma referência: luz, sombra e cor. Não pedir opinião à IA | O mesmo arquivo |
| Passo 3, ao fechar cada vídeo | Anotar o que o Claude e o Founder fizeram à mão e em quantos minutos. Sem isso, o passo 4 não sabe o que cortar primeiro | [Depender menos](MVP14-CUSTO.md#depender-menos-uma-etapa-por-vez) |
| Passo 4, depois de 12 vídeos com nota e retenção | **Assistir cada vez menos** (pedido do Founder, 31/12/2026; proposta, não aprovada): 1) ele vê todos; 2) o crítico dá o parecer antes, às cegas, e, se em 20 vídeos não deixar passar nenhum que ele daria abaixo de 4, ele vê só as dúvidas e 1 em cada 5; 3) publicação automática com 1 em cada 10 conferido e parada se a retenção cair. Cada nível exige decisão dele. Candidato a testar: [VideoScore2](https://github.com/TIGER-AI-Lab/VideoScore2) (código MIT, modelo Apache-2.0). [DOVER](https://github.com/VQAssessment/DOVER) e [Q-Align](https://github.com/Q-Future/Q-Align) têm licença só não comercial. O [SnapUGC](https://github.com/dasongli1/SnapUGC_Engagement) mostra que nota de qualidade não acompanha bem o interesse do público | Este arquivo |
| Passo 4, MVP14 | Auditor semanal de uso de IA (I12) e teste de duas IAs em dupla, três vezes de cada jeito | AVP, `docs/ideias/2026-12-31-lote-agentes-e-eficiencia.md` |
| Depois dos 12 vídeos | **Facebook** (pedido do Founder, 31/12/2026): Reels para os pais, com a versão em pé que também serve ao Shorts. Regra da Meta para conteúdo infantil e ganho: NÃO CONFERIDA em fonte oficial | Biblr #37 |
| Passo 5, ao escolher o caminho | Ideias guardadas: canal "E se...", banda de paródias (I10) e segunda voz para personagem | AVP, `portfolio/BACKLOG.md` e `docs/ideias` |
| Antes de pedir teste, cadastro ou cartão, em qualquer passo | **Custo e uso comercial primeiro** (pedido do Founder, 31/12/2026): ler a documentação e dizer, antes do primeiro clique, se pode uso comercial e infantil, quanto custa, quando começa a cobrar e quais cadastros exige. O vídeo é comercial: ferramenta que não permite isso nem entra no teste | Este arquivo |
| Ligar conta, chave ou publicação automática, em qualquer passo | Segurança: menor permissão possível, chave só no cofre do GitHub e jeito de desligar. O MVP15, que revisa todos os projetos, está reservado e não começou | AVP, `docs/ideias/MVP15-SEGURANCA.md` |

Ideia nova do Founder ganha uma linha aqui só se ajudar um passo. O resto fica no banco do AVP.

## Quando cada passo começa

O merge desta página aprova a **ordem**, não o início. Cada passo começa quando o Founder disser **COMEÇAR PASSO N**. Conta nova, publicação e gasto continuam pedindo autorização na hora. O passo 4 e o passo 5 pedem uma decisão no AVP, porque a FD-042 só cobre os MVPs 7, 11, 12 e 13.
