# Autonomia com limites

O owner escreve uma autorização permanente. O motor só trabalha sozinho dentro dela.

    config/autonomia.toml  ->  cada etapa é conferida  ->  vídeo pronto para revisão  ->  SUA aprovação para publicar

## Duas aprovações, dois significados

| | Técnica automática | Humana |
|---|---|---|
| Quem decide | critérios verificáveis da política | você (`approve` ou `/aprovar`) |
| Onde fica | `technical_review:<episódio>`, com `human: false` | tabela `approvals` |
| Libera | imagens, narração e montagem para revisão | também a publicação |
| Vale para | história original (`tipo_conteudo = "ficcao"`) | qualquer conteúdo |
| Cai quando | conteúdo ou política mudam, política vence ou é revogada | o conteúdo muda |

Conteúdo bíblico, documental ou com pesquisa sempre espera você: fidelidade e fatos precisam de uma pessoa.
Um pedido de ajuste seu vale mais que a aprovação técnica. Direitos, licenças, voz e publicação nunca são
decididos pela política.

## Critérios da aprovação técnica

Os mesmos testes do roteiro (que para ficção incluem conteúdo para todos os públicos), mais: ortografia pelo
dicionário pt-BR, todas as cenas com quadro dirigido, nenhuma narração repetida, acentos
corretos e nenhum risco bloqueante no storyboard. Qualquer reprovação devolve o episódio para você.

## Limites

| Limite | Efeito ao atingir |
|---|---|
| `custo_brl_execucao`, `_dia`, `_mes` (0) | para antes da próxima etapa |
| `chamadas_llm_dia`, `imagens_dia`, `minutos_dia` | para até o dia seguinte (UTC) |
| `falhas_dia` | para até o dia seguinte |
| provedor fora de `[provedores]` | nem começa a etapa |
| episódio fora de `[escopo]` | nem começa |
| `expira_em` (até um ano) ou `revogada = true` | para tudo |

Os limites são conferidos entre etapas, então uma etapa em andamento pode passar um pouco do teto diário de
imagens ou de tempo. O custo tem outra trava: `[orcamento] max_custo_brl` recusa a chamada antes de fazê-la.
Os limites de cada provedor e as opções LIVE continuam valendo.

## Usar

```powershell
Copy-Item config\autonomia.example.toml config\autonomia.toml   # confira datas e limites
```

No `pipeline.toml`: `[autonomia]` com `enabled = true`. Cada decisão fica em `workspace/runs/*/events.jsonl`
(`autonomy_decision`, `technical_review`). Para revogar, mude `revogada` para `true`.

## Voz pelo tom da história

Com `kokoro_voz = "auto"`, o roteiro de ficção declara um tom e ele escolhe voz, velocidade e pausa:
íntimo, tenso, épico ou terno. **A tabela é uma hipótese**: ninguém comparou as vozes de ouvido ainda.
