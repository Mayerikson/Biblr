# PR #79 — Índice do dossiê de rastreabilidade

## Estado observado

Em 2026-12-11 o PR #79 estava aberto com head público `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. A API do GitHub não encontrou o candidato congelado `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`. Use o SHA, os hashes dos pacotes e o histórico do bundle para identificar revisões locais. Os checks da ref pública cobrem o SHA executado por eles.

## Registro proposto

1. **Primeiro registro, sem atualizar refs** · Após autorização para publicar, usar um comentário no [PR #79](https://github.com/Mayerikson/Biblr/pull/79) com a minuta `COMENTARIO-PR79.md`. Registrar o head público, o candidato local, os três marcos de testes e os gates pendentes. Quando existir uma URL estável do dossiê, acrescentá-la ao comentário. O comentário pode registrar o estado factual antes do parecer de terceiro.
2. **Dossiê persistente** · Mediante autorização específica de push, publicar uma branch exclusivamente documental, por exemplo `docs/pr79-rastreabilidade`, partindo de uma ref pública aprovada. Copiar a estrutura abaixo para `docs/pr79/` e vincular pelo permalink do commit documental no comentário do PR. A branch documental não precisa conter a árvore candidata. Para distribuir o bundle, usar um local de artefatos aprovado e vincular o ZIP intacto e seu digest. O bundle transporta histórico de código e exige autorização de distribuição adequada. Evitar links de download efêmeros como única evidência.
3. **Decisões posteriores** · Acrescentar o parecer do terceiro, assinado e vinculado ao SHA exato, como nova entrada do dossiê. Registrar separadamente CI exata, Windows nativo e homologação do backend real com IDs de execução ou NOT_RUN. Preservar os pareceres históricos, sua autoria, data, escopo e limitações. Publicar uma conclusão de homologação somente quando os gates requeridos estiverem comprovados.

## Estrutura a publicar

| Caminho proposto | Conteúdo | Gate |
| --- | --- | --- |
| `docs/pr79/README.md` e `HISTORICO-E-TESTES.md` | Índice, linha do tempo, commits e relação entre o PR público e o candidato. | Registro factual disponível após autorização editorial. |
| `docs/pr79/relatorios/` | Relatórios das rodadas, auditorias históricas, correção fact e parecer offline. | Publicar após revisar dados sensíveis. Títulos históricos não certificam independência da revisão atual. |
| `docs/pr79/evidencias/` | Log dos 567, JUnit dos 580 e 586, casos focados, ensaio WAV, histórico e digests. | Revisar logs por caminhos pessoais, dados do ambiente e credenciais antes da exposição. Se houver redação, versionar a cópia pública e manter o digest do original separado. |
| `docs/pr79/PR79-8dfcdc1-INTEGRIDADE.md` e `homologacao/` | Integridade, handoff, prontidão, dependências, checklist e bloqueios. | Publicar estado atual com pendências explícitas. |
| Artefato `PR79-8dfcdc1-review.zip` | Código, bundle, histórico e evidências offline do candidato congelado. Pacotes 580396c e c2e2bc1 opcionais para reprodução histórica. | Distribuição autorizada e checksum verificado após disponibilização. |
| `docs/pr79/decisoes/` | Futuro parecer independente do SHA, CI exata e relatório do backend real/Windows. | Adicionar cada decisão ou resultado após execução e evidência verificável. |

Antes de qualquer publicação, reconfirmar o head do PR, verificar hashes, conferir o escopo da branch documental e revisar o material exposto. Esta proposta foi preparada fora do checkout. Nenhum comentário ou mudança remota foi realizado.

Consulte [Estado e decisões](ESTADO-E-DECISOES.md) para a matriz atual e o destino de cada arquivo.
