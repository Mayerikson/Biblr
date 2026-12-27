# M4-03 · Lote 8 — revisão offline de capacidade e integridade declarada

26/12/2026 · FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, P0, IN-SCOPE. WIP=1, R$0 incremental. Founder confirmou merge #386 e continuidade. Janela até 30/12/2026 ou cinco horas cumulativas do Founder, o primeiro; saldo confirmado anteriormente, consumo exato/quotas UNKNOWN. MVP1/2 congelados, MVP3 pausado para Claude. Motor MVP4 independente de tema; legado intacto.

## Preflight e recuperação

- [Biblr #386 integrada](https://github.com/Mayerikson/Biblr/pull/386) em `fa8a5b79a7192baecb5e46dcb341fe7323dce112`; [CI pós-merge 52044984440 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52044984440). [AVP #106 integrada](https://github.com/Mayerikson/ai-venture-powerhouse/pull/106) em `6accaccb26c70a544e26de311f91673f79cb829b`, [CI 52044710526 SUCCESS](https://github.com/Mayerikson/ai-venture-powerhouse/actions/runs/52044710526). [FD-017](https://github.com/Mayerikson/ai-venture-powerhouse/blob/6accaccb26c70a544e26de311f91673f79cb829b/portfolio/active-delivery.yml), Focus Lock, CURRENT, handoff, escopo, roadmap v1.2 e [matriz por fase](M4-03-REUSO-E-EVIDENCIAS.md). ICS pausado, PIA congelado; estado central não alterado.
- [Parecer AVP #106](https://github.com/Mayerikson/ai-venture-powerhouse/blob/6accaccb26c70a544e26de311f91673f79cb829b/docs/PORTFOLIO-IDEA-REVIEW-AGENT-HARNESS-COMPUTE-CRO-2026-12-26.md): REUSE de plano, diff, regressão, contraprovas e CI; B07/B10/B14 de contexto, portabilidade, custo e qualidade. Ferramentas, provedores, infraestrutura e GPU HOLD, contorno de cotas REJECT. Nenhuma tarefa nova, instalação, conta ou gateway.
- Preserve os contratos de [compute profiles](../../vbp/compute_profiles.py), [compute evidence](../../vbp/compute_evidence.py), [compute runtime](../../vbp/compute_runtime.py) e [asset registry](../../vbp/asset_registry.py). Lacuna: comparar metadados declarados de capacidade, integridade e armazenamento temporário sem acessar o host. Alternativas: revisão offline isolada (baixo acoplamento), copiar probes ativos (BLOCK por efeitos laterais), serviço/GPU (HOLD). A revisão não altera runtime, registry, ADR nem implementação de provedor.

## Recuperação por fase do AVP #106

Recorte do parecer público; CAPTURE-ONLY, sem nova tarefa ou mudança de prioridade.

| Marco | Decisão e gatilho |
|---|---|
| M4-03/04 · G0 | REUSE dos princípios de Tirion/Opik: plano, revisão de diff, regressão e contraprovas; reaproveitar Git/CI/handoffs e contratos de compute. Não instalar ferramentas; só reconsiderar após lacuna real, direitos e autorização. |
| M4-05/06 | REUSE da comparação no mesmo briefing, custo/qualidade por trecho aceito e princípio da separação editável de assets, câmera, luz e ação. AetherHub, Codespaces, Lapilli, llama.blood, GNM, Sound, GPU e outras ferramentas HOLD; avaliar elegibilidade, licença, limites e evidência antes de qualquer ativação autorizada. |
| M4-07/08 · G1/G2 | REUSE de critérios de áudio original, voz elegível, sincronismo, continuidade e aprovação humana. Ferramentas externas HOLD até gate pertinente. |
| M4-09/10 · G3/G4 | REUSE de critérios de recuperação localizada, continuidade, custo total, latência, retrabalho e aceite de duração. Duração não prova receita. |
| M4-11 → MVP5–8 | Recuperar falhas, contraprovas e critérios anteriores; direção/3D/câmera/identidade (MVP5), continuidade longa (MVP6), escala/custo/filas após repetibilidade (MVP7), idiomas/localização/mercados com evidências (MVP8). Nenhuma promoção automática. |

Este documento também funciona como checkpoint isolado do lote 8. A matriz e os handoffs históricos não foram regravados nesta proposta; para manter a proteção das fontes, usar este adendo e o registro público AVP até futura atualização documental autorizada.

## Entrega e proteção das fontes

[Implementação](../../labs/mvp4/oi/storage_review.py) e [testes](../../tests/test_mvp4_oi_storage_review.py) são isolados e utilizam dados sintéticos. Quatro candidatos originais abordados parcialmente: comparação de inventário/modelos, limite de armazenamento temporário, capacidade e testes de fronteira. Não foram copiados manifestos reais, pesos, registros privados, URLs de aquisição ou metadados individuais de modelos. A origem privada foi conferida no contexto autorizado; seus identificadores, conteúdos, inventário detalhado e hashes não são publicados neste lote. Direitos do código não inferem direitos de conteúdo, pesos, modelos ou serviços.

## Contrato e limites

- JSON UTF-8 bounded; negativa para duplicidade, paths não canônicos, tipos inválidos, tamanho negativo, overflow, total inconsistente e observação fora de inventário. Os paths são identificadores, nunca resolvidos ou acessados. Erros não incluem valores brutos; SHA de snapshot é do JSON de entrada, não pesos.
- `review_capacity`: inventário completo e reserva conservadora de armazenamento comparados aos limites declarados restantes. Não desconta arquivos existentes. Se algum limite conhecido é insuficiente, DECLARED_INSUFFICIENT; ambos suficientes, DECLARED_SUFFICIENT; dados ausentes, UNKNOWN. Não representa quota, RAM/VRAM ou espaço real.
- `review_models`: compara declarações de tamanho e hash esperado/observado. NOT_REPORTED quando ausência de observação; UNVERIFIED se declaração necessária está ausente; MISMATCH para divergência; DECLARED_MATCH só quando ambas as declarações coincidem. Não comprova presença, integridade, proveniência ou licença.
- `review_scratch`: snapshot de metadados de arquivos regulares, deduplicação declarada por dispositivo/inode, rejeição de inconsistência e symlink. Soma de bytes lógicos, completude declarada; sem varrer filesystem, criar diretório ou limpar dados. Não significa blocos alocados ou quota.
- **Invariantes:** download_allowed=False, execution_eligible=False, rights/quota/memory/actual_integrity=NOT_ASSESSED. Nenhuma elegibilidade, submissão, reuso operacional ou G0. Sem acesso a pesos, host e serviços.

## Evidências

- PASS — 18 novos testes, `python -m unittest discover -s tests -p test_mvp4_oi_storage_review.py -v`: fronteiras, valores inválidos, claims, ausência de observações, scratch; invariantes de não autorização.
- PASS — comparação controlada da função de cálculo anterior, isolada por AST, com fonte de capacidade sintética. 4/4 casos equivalentes e 4/4 falsos aceites recusados (negativos, string coercível, bool, duplicidade de destino). A revisão de fonte não equivale à execução original e não mede armazenamento.
- PASS — `python -m unittest discover -s tests -v`: 76 testes focados (58 anteriores + 18 novos); helpers reduzidos de media/registry verificados por AST com main; testes anteriores usam clipes sintéticos temporários CPU. PASS compileall. BLOCKED pytest local indisponível; CI integral do head a conferir. Não é regressão integral, revisão própria independent: false. NOT_RUN quota, host/GPU, integridade de pesos reais, modelo/provedor, geração/benchmark, runtime integrado e homologação. Benefício econômico e artístico NÃO MEDIDOS.
- 18/35 candidatos abordados na main, 22/35 após integração deste lote, 13 restantes. 62,9% por contagem de candidatos abordados, inclusive adaptações parciais e referências, não progresso por horas nem completude do produto. M4-00/01/02 integrados (3/12, 25% por contagem de marcos); M4-03 parcial, G0 pendente, nenhum MP4 integral MVP4 homologado. R$0 incremental autorizado; consumo econômico/horas UNKNOWN. Sem instalação, download, publicação audiovisual, arquivamento de origem ou merge automático. Rollback por descarte/revert.

**Próxima ação única:** Founder revisar diff e checks desta PR e decidir merge. Após integração e revalidação FD-017/saldo/prazo, main/CURRENT e AVP, retomar M4-03 por triagem offline dos testes de aquisição e contratos de inferência, separando validação de metadados/contratos da execução bloqueada. Não promover para G0 ou M4-05 sem revisão e autorização pertinentes.
