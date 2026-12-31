# Prompts para colar

**Como usar:** ache a linha do que você quer fazer, confira o **só use quando** e copie o texto. Se a condição não estiver cumprida, não cole.

**Onde:** Claude → Code → conversa nova → repositório **Biblr**. Uma conversa por tarefa.

## Qual usar agora

| O que fazer | Só use quando | Texto |
| --- | --- | --- |
| **MVP7, tarefa 4:** prova dos três vídeos | O crítico (#440) e a conferência de corpo estiverem na `main` | [Prova](#mvp7-tarefa-4-a-prova) |
| **MVP12, tarefa 3:** horário | A tarefa 2, dos textos, estiver na `main` | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **MVP12, tarefa 4:** conferência e escolha | A tarefa 3 estiver na `main` | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **MVP12, tarefa 5:** botão | O primeiro vídeo estiver publicado | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **Escolher o canal e ensaiar tudo** | A prova terminar, com o motor ou com o Sandeco | [Passo 2 do roteiro](ROTEIRO.md#passo-2-pôr-no-ar) |
| **MVP13, tarefa 3:** diagnóstico | Houver **cinco vídeos publicados** com leitura de 7 dias | [Diagnóstico](#mvp13-tarefa-3-diagnóstico) |
| **MVP13, tarefa 4:** ligar ao canal | O canal existir e postar à mão estiver cansando | [Ligar ao canal](#mvp13-tarefa-4-ligar-ao-canal) |
| **MVP13, tarefa 5:** agendar de verdade | A tarefa 4 estiver aceita | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **MVP11, tarefa 3:** mais assuntos | O canal estiver escolhido e a tarefa 2 na `main` | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **MVP11, tarefa 4:** aprender | Houver **12 vídeos publicados** com resultado | [Geral](#texto-geral-para-a-próxima-tarefa) |
| **MVP14:** custo-benefício | Os 12 vídeos existirem e houver decisão no AVP | [MVP14](MVP14-CUSTO.md#texto-para-começar) |
| Conversa ficou longa | A qualquer momento | [Ponto de parada](#ponto-de-parada-quando-a-conversa-ficar-longa) |
| Organizar e conferir tudo | A qualquer momento | [Conversa central](#conversa-central-nova) |

Quem fecha uma tarefa atualiza esta tabela: tira a linha feita e confere a condição da próxima.

## Mesma aba ou aba nova?

| Situação | Onde |
| --- | --- |
| Responder PODE SEGUIR, dar nota ou pedir ajuste da mesma tarefa | **Mesma aba** |
| A tarefa terminou, ou o merge foi feito | **Aba nova** para a próxima |
| O assunto mudou, mesmo que pareça rápido | **Aba nova** |
| A conversa avisou que foi compactada ou resumida | Peça o **ponto de parada** e abra **aba nova** |
| Só fazer merge, rodar um botão ou assistir a um vídeo | **Sem IA** |

## Quem autoriza

O texto não dá permissão. Os MVPs 7, 11, 12 e 13 foram autorizados pelo merge da FD-042. Você libera cada tarefa digitando **PODE SEGUIR**, depois do reconhecimento. Publicar, ligar canal, criar conta e gastar pedem o seu sim na hora, sempre.

## Texto geral, para a próxima tarefa

Troque só os números.

```text
Você cuida só do MVP__. Tarefa __.
Leia AGENTS.md e, em video-biblico-pipeline/docs/produto/, ROTEIRO.md, README.md, PROMPTS.md e o escopo desse MVP. Confirme no AVP que ele está autorizado. Confira também se a condição "só use quando" desta tarefa está cumprida, com a prova. Se faltar qualquer uma, pare e me diga o que falta.

Primeiro faça só o reconhecimento, sem código:
1. O que já existe no Biblr, no AVP, nos MVPs congelados e nas PRs fechadas sem merge. Pesquise por palavra-chave.
2. Uma pesquisa curta na internet por opção gratuita com uso comercial.
3. O que você vai fazer, o que não vai fazer e como eu vou conferir.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

R$ 0, sem publicar, sem conectar conta e sem merge. Altere só os arquivos desse MVP. No fim, entregue o relatório do AGENTS.md, atualize o ponto de parada do ROTEIRO.md e a tabela do PROMPTS.md em uma PR pequena, e não comece a tarefa seguinte.
```

## MVP7, tarefa 4: a prova

**Só use quando** o crítico (#440) e a conferência de corpo estiverem na `main`.

```text
Você cuida só do MVP7, o motor. Tarefa 4: a prova.
Leia AGENTS.md e, em video-biblico-pipeline/docs/, produto/ROTEIRO.md, produto/README.md, mvp7/ORDEM-DE-EXECUCAO.md e mvp7/MOTOR.md. Confirme no AVP que a FD-042 está em vigor. Confira na main a câmera calma, a conferência de corpo e o crítico. Se faltar algo, pare e me diga.

São três vídeos de cerca de 1 minuto, feitos só pelo motor, sem ajuste à mão, um por vez:
1. Céu vermelho, continuando a folha aprovada 52874496009.
2. Coruja, continuando a prévia 52881512619. Me mostre a folha antes do vídeo.
3. Obsidiana do Minecraft na vida real, só se a conferência do MVP11 disser que há filmagem suficiente. Se não houver, sugira um tema trocado e espere.

Voz: no céu vermelho, faça também uma versão com a voz Puck, do Gemini, na cota gratuita. Só a voz muda. Não peça a chave no chat: diga em qual tela do GitHub eu guardo. Se não der, diga e siga com a voz atual.

Rode o crítico em cada vídeo, mas não me mostre o resultado antes da minha nota. Me entregue o vídeo e pergunte: nota geral, imagem, som e roteiro, e o que mais incomodou.
Não faça o próximo antes da minha nota. Dois com nota 4 ou mais: a prova passou. Se não, pare e não tente um quarto.
Registre por vídeo: nota, horas de máquina, tokens medidos e o que precisou refazer.
R$ 0, sem publicação e sem merge. Primeiro diga o plano em meia página e espere eu digitar PODE SEGUIR.
```

## MVP13, tarefa 3: diagnóstico

**Só use quando** houver cinco vídeos publicados, com leitura de 7 dias. **Depende dos outros:** MVP7 ou Sandeco faz o vídeo, MVP12 faz o pacote e o Founder publica. Antes disso, não há o que comparar.

```text
Você cuida só do MVP13. Tarefa 3: diagnóstico.
Leia AGENTS.md e, em video-biblico-pipeline/docs/produto/, ROTEIRO.md, README.md e MVP13-PUBLICACAO.md. Confirme no AVP que a FD-042 está em vigor. Conte quantos vídeos publicados têm leitura de 7 dias. Com menos de cinco, pare e me diga quantos faltam.

Quero uma página em português que diga, por vídeo: qual o problema mais provável (tema, capa, abertura ou ritmo), a prova e um único teste para o próximo.
Compare com a mediana do próprio canal, no mesmo formato, só com o arquivo exportado do YouTube Studio. Não misture com dados da API. Em Shorts, a medida principal é quem ficou, não o CTR. Leia a seção 12 da PR #206, fechada sem merge, e "CTR, retenção e quando investir" no escopo do MVP7.

Primeiro faça só o reconhecimento, sem código, em até uma página, e espere eu digitar PODE SEGUIR.
Causa é hipótese, não certeza. O que não foi medido fica vazio. Resultado do canal não entra no repositório, que é público.
R$ 0, sem merge. Altere só os arquivos do MVP13 e não comece a tarefa 4.
```

## MVP13, tarefa 4: ligar ao canal

**Só use quando** o canal existir, houver um vídeo com nota 4 ou mais e postar à mão estiver cansando.

```text
Você cuida só do MVP13. Tarefa 4: ligar ao canal, com um envio privado de teste.
Leia AGENTS.md e, em video-biblico-pipeline/docs/produto/, ROTEIRO.md, README.md e MVP13-PUBLICACAO.md. Confirme no AVP que a FD-042 está em vigor.

Primeiro só o reconhecimento, sem código e sem conectar nada:
1. Como evitar que a permissão do Google vença em 7 dias, em fonte oficial. Se não houver saída gratuita, recomende continuar à mão.
2. Onde guardar o registro de envios, para o mesmo vídeo não sair duas vezes, mesmo exportado de novo.
3. O passo a passo com cliques para eu conectar a conta. Senha e chave nunca passam pelo chat.
Até uma página. Depois espere eu digitar PODE SEGUIR.

Antes do envio de teste, mostre canal, vídeo, título e que ele vai PRIVADO, e espere eu digitar ENVIAR TESTE. Um envio só. Eu mesmo apago depois.
R$ 0, sem merge e sem começar a tarefa 5.
```

## Ponto de parada, quando a conversa ficar longa

```text
Vamos parar aqui e continuar em outra conversa. Não comece nada novo.
Escreva o ponto de parada em até 15 linhas: tarefa, o que está pronto com link, o que falta, decisões que eu tomei, o que não repetir e o próximo passo único. Salve na descrição da PR da tarefa e me mostre. Depois escreva o texto exato para eu colar na conversa nova.
```

## Conversa central nova

```text
Você é a conversa central do Biblr: audita e organiza. Não escreve código do motor, do radar, do pacote nem da publicação.
Leia AGENTS.md e video-biblico-pipeline/docs/produto/ROTEIRO.md e README.md, a página portfolio/AGORA.md do AVP e as PRs abertas. Não leia o histórico inteiro.

Eu colo aqui as respostas das outras conversas. Para cada uma: confira no GitHub o que ela afirma, diga se posso fazer o merge, aponte erro e risco, e me dê o texto exato do próximo passo. Se a análise transversal faltou, faça você.
Português simples e curto, com tabela quando ajudar. Diga sempre onde abrir, o que clicar e o que digitar.
Em toda instrução, comece por ABA NOVA, MESMA ABA ou SEM IA, com o motivo em uma frase, o modelo sugerido e o texto pronto. Eu tendo a fazer tudo numa conversa só: quando esta ficar longa ou o assunto mudar, me avise antes de responder e entregue o ponto de parada. Seja crítico e corrija a si mesmo quando errar.
Nenhum merge, publicação ou gasto sem mim. Mantenha o ponto de parada do roteiro atualizado, em PR.
Comece dizendo, em até dez linhas, onde estamos e o meu próximo passo.
```
