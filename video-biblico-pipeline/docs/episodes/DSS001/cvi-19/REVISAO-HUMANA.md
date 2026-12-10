# DSS001 — registro de revisão humana do recorte CVI de 19 cenas

## Histórico de decisões

### DEC-001 — decisão inicial de revisão

Em 10/12/2026, o proprietário do projeto autorizou a transição **PENDENTE → REQUER AJUSTE** para as cinco cenas abaixo. A decisão autorizava revisão das composições; não aprovava o episódio nem autorizava geração.

| Cena | Estado anterior | Estado registrado | Autoridade | Data |
|---:|---|---|---|---|
| 1 | PENDENTE | REQUER AJUSTE | Proprietário do projeto | 10/12/2026 |
| 8 | PENDENTE | REQUER AJUSTE | Proprietário do projeto | 10/12/2026 |
| 10 | PENDENTE | REQUER AJUSTE | Proprietário do projeto | 10/12/2026 |
| 11 | PENDENTE | REQUER AJUSTE | Proprietário do projeto | 10/12/2026 |
| 19 | PENDENTE | REQUER AJUSTE | Proprietário do projeto | 10/12/2026 |

As outras 14 cenas ficaram fora dessa decisão. O campo `cvi` preserva as avaliações computacionais históricas, separadas do parecer humano.

### DEC-002 — decisão editorial posterior do proprietário

Em 10/12/2026, o proprietário registrou a seguinte decisão sobre as composições revisadas no storyboard CVI de 19 cenas:

| Cena | Decisão vigente | Escopo e limite |
|---:|---|---|
| 1 | **APROVADA EDITORIALMENTE** | Aprovação da composição e do prompt revisados, sem autorização de geração. |
| 8 | **MANTER REPRESENTAÇÃO GENÉRICA** | Não representar visualmente um fac-símile identificável de `1QIsaᵃ`. Uma representação específica exige referência visual autorizada e nova revisão humana. |
| 10 | **APROVADA EDITORIALMENTE** | Aprovação da composição e do prompt revisados, sem autorização de geração. |
| 11 | **APROVADA EDITORIALMENTE** | Aprovação da composição e do prompt revisados, sem autorização de geração. |
| 19 | **APROVADA EDITORIALMENTE** | Aprovação da composição e do prompt revisados, sem autorização de geração. |

Esta decisão posterior não apaga nem reescreve a decisão histórica DEC-001. Ela registra a deliberação subsequente e prevalece para o estado editorial atual das cinco composições.

**Autorização operacional:** NÃO CONCEDIDA. A aprovação editorial dos prompts não autoriza geração de imagens, TTS/narração real, renderização, publicação, chamadas pagas ou qualquer outra produção de mídia. Cada uma dessas ações permanece sujeita ao gate operacional existente e a autorização explícita separada do proprietário.

**Integridade vinculada:** a decisão refere-se à cópia revisada do storyboard CVI de 19 cenas, SHA-256 informado no registro de trabalho: `c2b2376e8e809ff964e895e4ea9ff833e36359ef3bd17da9fe31ab0fa2b958fa`. Esse hash identifica o storyboard revisado; não substitui a validação de hashes individuais de prompts nem a aprovação selada operacional do pipeline.

## Proveniência e integridade

- **Origem** · `CVI-DSS001-RECUPERACAO.zip`, entrada `workspace/episodios/DSS001/storyboard.json`, SHA-256 `74145d5f7504bbffff62beaa1c7365050a49022620431f7dc0b73b853bc81f7b`.
- **Cópia revisada** · `storyboard-revisado.json`, SHA-256 `c2b2376e8e809ff964e895e4ea9ff833e36359ef3bd17da9fe31ab0fa2b958fa`. Alterados apenas `descricao` e `prompt_imagem` nas cenas 1, 8, 10, 11 e 19.
- **Roteiro recuperado** · SHA-256 `a96637d4afb7582b9ac5fe81848e0fc5a346e719cd86d665bf3721711af3a608`.
- **Roteiro oficial em JSON** · SHA-256 `4c9eca144e98ad0da1b7c64a76486aea61efb305d8dadd2cec7d2ae587ef54e6`.
- **Storyboard editorial de 27 cenas** · SHA-256 `d4c80e86a95c09c7257f5515ea30b9b282451221304786f8fa35f6ad80c5d275`.
- **Fixture de regressão CVI** · SHA-256 `23acaa1edafd5845806389ecc6edb686a4d5c6ea2f77e5bd7338c32a9e79a42a`.

Os roteiros recuperado e oficial têm linhagens e hashes próprios. Os IDs, textos e categorias das 19 cenas conferem entre o recorte recuperado e o fixture. O storyboard editorial de 27 cenas permanece separado.

[Relatório técnico e prompts](RELATORIO-CENAS.md) · [Cópia revisada](storyboard-revisado.json) · [Storyboard editorial](../storyboard.json)
