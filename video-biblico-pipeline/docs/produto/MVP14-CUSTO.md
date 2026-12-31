# MVP14: custo-benefício

**É o controle de custos da empresa (I12 no AVP), com os tokens como item principal.** Começa em 01/01/2027, sem esperar 12 vídeos publicados, depois do merge da FD-048 no AVP. A ordem da FD-048 vale sobre a tabela de tarefas abaixo.

**O que os 12 vídeos ainda decidem:** confirmar ou corrigir a regra de escolha. Até lá, ela é hipótese, feita com os nossos números e com referências do mercado, sempre com a fonte.

**Pergunta que responde:** para este vídeo, qual motor e qual IA usar para chegar à nota 4 gastando menos?

## O que o Founder espera ver

Ele informa tema, duração e para quando precisa. O sistema responde: "Use o motor, na máquina gratuita, fica pronto amanhã, R$ 0" ou "Use o Sandeco, fica pronto hoje, vai gastar cerca de tantos tokens". Sempre com o motivo e a prova.

## Regra de escolha

1. Sai quem não tem uso comercial permitido.
2. Sai quem não chega à nota 4 naquele tipo de vídeo.
3. Sai quem não termina no prazo.
4. Entre os que sobraram, vence o **mais barato por vídeo aprovado**, contando os refeitos.
5. O segundo vira reserva. IA paga só com autorização, valor e teto.

**Custo por vídeo aprovado** = tudo o que foi gasto, inclusive nos recusados, dividido pelos vídeos com nota 4 ou mais. Quatro números, sem misturar: reais, tokens do Claude, horas de máquina e minutos do Founder. Construir o sistema fica fora dessa conta e aparece separado.

## Tabela de partida

Vem do que já foi medido até 31/12/2026. É palpite até o passo 3 confirmar.

| Situação | Quem faz |
| --- | --- |
| Precisa sair hoje, até cerca de 1 minuto | Sandeco |
| Personagem 3D ou infantil | Sandeco |
| Pode esperar horas ou dias | Motor, com IA aberta no GitHub |
| Vídeo longo | Motor, depois de aprender capítulos |
| Pós-jogo | Nenhum ainda. Precisa de modelo pronto, que só troca placar, gols e frase |

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Juntar os números** dos vídeos publicados e recusados, por tipo | Uma tabela com o custo por vídeo aprovado; o que não foi medido fica vazio |
| 2 | **Testar o que mais pesa.** Escolher as duas tarefas mais caras ou mais fracas e comparar IAs às cegas | Cada uma com titular e reserva |
| 3 | **Ligar a regra** ao formulário, com motivo e estimativa | Acerta a escolha em dez casos já conhecidos |
| 4 | **Gastar menos tokens no Sandeco.** Personagens e cenários prontos; o Claude escreve só o que muda | Um vídeo com nota 4 e metade dos tokens |
| 5 | **Depender menos do Claude e do Sandeco.** Tirar uma etapa por vez, na ordem da escada abaixo | Um vídeo com nota 4 ou mais feito sem o Claude e sem o computador do Founder |
| 6 | **Vigia de limite das IAs.** Programa sem IA que avisa, para e retoma, como descrito abaixo | Num teste com limite simulado, a tarefa para antes de estourar, informa quando volta e continua sem refazer o que estava pronto |
| 7 | **Central em uma página.** Custo, eficiência e margem por vídeo, e a nota de cada IA por tarefa | O Founder responde em um minuto: qual IA gasta mais, qual acerta mais e se o canal dá lucro. Receita e margem ficam fora deste repositório, que é público |

## Vigia de limite das IAs

Pedido do Founder em 31/12/2026: a produção continuar no ar mesmo quando o limite de uma IA acaba.

1. **Antes de cada chamada,** ver quanto resta de tokens, chamadas e reais, com folga para terminar a etapa.
2. **Perto do fim,** não começar etapa nova: salvar o ponto e avisar "use outra ou espere; renova às __h".
3. **Trocar** só para a reserva já aprovada naquela tarefa, com nota mínima e licença. Sem reserva, esperar.
4. **Quando renovar,** conferir com uma chamada pequena e retomar de onde parou, com número máximo de tentativas.
5. **Registrar** consumo, pausas, trocas e nota do resultado, para a central da tarefa 7.

- **Reaproveitar:** `vbp/budget.py` já para no limite; `config/rotas-mvp3.toml` tem nota mínima por tarefa, mas o motor ainda não lê. Falta o horário de renovação e a retomada.
- **Quando a IA não informa a renovação,** mostrar "estimado" ou "não sei". Nunca inventar horário.
- **Crédito pago que acabou não renova com o tempo.** Parar e avisar; nunca comprar sozinho.
- **Não somar contas grátis** para passar do limite: pode violar as regras do serviço.
- **Assinatura e API são contas separadas.** O uso do ChatGPT e do Claude no plano mensal é medido à parte.

## Depender menos, uma etapa por vez

Pedido do Founder em 31/12/2026: pensar como empresa. Primeiro o produto funciona; depois se olha a margem e se corta custo. **Margem = o que o vídeo rende menos o que ele custa.** Gasto fixo, como assinatura de voz, é dividido pelos vídeos aprovados do mês.

Baratear e depender menos são metas diferentes: uma ferramenta barata que só funciona com o Claude continua sendo dependência.

| Degrau | O que sai do Claude | Quem assume |
| --- | --- | --- |
| 1 | O que se repete igual: montagem, legenda e ficha | Programa comum, sem IA |
| 2 | Personagens e cenários refeitos a cada vídeo | Biblioteca de peças prontas, com código próprio |
| 3 | Roteiro e escolha das peças | IA gratuita ou local, com nota mínima |
| 4 | Rodar no computador do Founder | Máquina gratuita na nuvem |

- **Só sobe um degrau** se a nota continuar em 4 ou mais. Se cair, volta ao anterior.
- Os degraus 2 e 3 são a [junção](README.md#sandeco-ou-motor), ainda não testada. O código do Antares não é copiado.
- **O Claude pode continuar** para construir e consertar. O que ele não pode é ser necessário para cada vídeo.
- **O Founder continua** aprovando antes de publicar.

## Reaproveitar, sem reabrir MVP

- **MVP2:** `scripts/benchmark_models.py`, `vbp/budget.py`, `docs/modelos/MODEL-BENCHMARK-RUNBOOK.md`. O teste é usado só à mão; não está ligado ao motor.
- **MVP3:** `config/rotas-mvp3.toml` e `scripts/mvp3_routes.py`: nota mínima, limite e reserva por tarefa. O motor ainda não lê.
- **MVP7:** "Regra de custo" e "Benchmark por tarefa" do [escopo](../mvp7/MVP7-PRODUCT-SCOPE.md#benchmark-por-tarefa), já aplicada à voz.
- **AVP:** ideia I12, custo e horas por entrega aceita, e `docs/ideias/AVP-AI-INTELLIGENCE-HUB-GUIA-APIS-IDES.md`.

**O que já se sabe sobre tokens:** numa rodada medida do MVP7, 98% dos 1,64 milhão de tokens eram releitura da conversa, que custa um décimo; pela tabela da API, cerca de 70% do custo. Por isso, comparar **custo**, não só número de tokens, e começar por conversas mais curtas.

## Fora daqui

Criar plataforma de IAs, cadastrar muitas chaves, trocar de IA sem teste e repetir teste que já tem resposta.

**Parar se:** duas rodadas não baixarem o custo por vídeo aprovado, ou se a nota cair abaixo de 4.

## Texto para começar

```text
Passo 4 do roteiro do Biblr, MVP14: custo-benefício. Tarefa 1: juntar os números.
Leia AGENTS.md e video-biblico-pipeline/docs/produto/ROTEIRO.md e MVP14-CUSTO.md. Confirme no AVP que há decisão autorizando o MVP14. Se não houver, pare e me avise.

Primeiro faça só o reconhecimento, sem código:
1. O que há de medido por vídeo: nota, reais, tokens, horas de máquina e meus minutos. O que falta fica vazio, sem estimar.
2. O que reaproveitar dos MVPs 2, 3 e 7, e se ainda funciona hoje.
3. Onde está o maior gasto por vídeo aprovado e onde está a pior nota.
4. O que você vai fazer, o que não vai fazer e como eu vou conferir.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

R$ 0, sem publicação e sem merge. Resultado do canal não entra no repositório público. Não comece a tarefa 2.
```
