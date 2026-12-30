# Formato de retenção do roteiro

**MVP 7, etapa 2.** Todo roteiro novo do MVP 7 precisa passar nesta conferência. É código, não recomendação.

| Regra | O que reprova |
| --- | --- |
| Começo rápido | Primeira frase maior que 10 segundos de fala |
| Motivo do clique | Os 10 primeiros segundos não retomam o assunto do título ou da capa |
| Sem enrolação | Saudação, apresentação ou "neste vídeo" |
| Resposta no fim | A dúvida do gancho é respondida antes de 60% da narração |
| Etapas | Menos de duas partes ou frase repetida |
| Uma pessoa só | "Pessoal", "galera", "vocês" |
| Convite no fim | Pedido de curtida ou inscrição antes da conclusão |

## Onde é obrigatório

1. **No Estúdio:** `formato_retencao = true` em `config/pipeline.studio.example.toml`. O pedido vai para o modelo e o código confere. Se reprovar, o modelo tenta de novo; no limite de tentativas, o vídeo para com o motivo.
2. **No repositório:** todo `docs/mvp7/roteiros/*.json` é conferido pelos testes. Reprovado, a PR fica vermelha.

Conferir à mão: `python scripts/check_retention.py docs/mvp7/roteiros/exemplo-abraao.roteiro.json`

Lista de fatos (`fatos.json`) com o formato ligado precisa trazer `retencao.pergunta` e `retencao.resposta`.

## Limites

- Confere a forma. **Não diz se a história é boa**: a nota é do fundador e a prova é a retenção no YouTube.
- 10 segundos e 60% são pontos de partida, sem medição própria. Ajustar depois dos primeiros vídeos publicados.
- Ainda não foi testado com o modelo real do Estúdio. Se ele reprovar demais, `formato_retencao = false` desliga.
- O vídeo da etapa 1 (PR #413) usa um roteiro já aprovado e não muda.
