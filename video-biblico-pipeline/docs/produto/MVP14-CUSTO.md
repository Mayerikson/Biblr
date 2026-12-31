# MVP14: custo-benefício

**Passo 4 do [roteiro](ROTEIRO.md). Reservado, ainda não começou.** Só começa com 12 vídeos publicados, decisão no AVP e o Founder dizendo COMEÇAR PASSO 4.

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
