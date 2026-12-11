# Auditoria final do Voice Lab — PR #78

Branch confirmada no GitHub: `codex/charon-config-homologacao`. Base da revisão: `c26a43b`. As evidências Windows foram fornecidas pelo proprietário; o auditor não abriu os WAVs nem repetiu a execução nativa. Nenhuma síntese, chamada de provedor, seleção real ou atribuição de notas foi executada. O checkout original e os registros DSS001 foram preservados.

## Evidência Windows e inventário

O inspetor retornou PASS para `referencia.wav`, com SHA-256 `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`, PCM24 mono a 48 kHz e 18,74 s. O proprietário informou igualdade do SHA-256 das duas fichas e `selection_seal: NOT_RUN`. O valor individual do digest das fichas e o digest da transcrição não foram fornecidos nesta rodada.

| Artefato | SHA-256 informado |
| --- | --- |
| `referencia.wav` e `A-documentary-48k.wav` | `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d` |
| `charon-benchmark-01.wav` e `A-original.wav` | `4dfe74677846986f61af23b5fa150f663b6be1de0e5f838f6a4048ddd14a2d78` |
| `gemini-kore-baseline.wav` | `54a42ac0d6e8113770c352939fd32334f16b13ae3ab4a63a8291e4f7caaa340d` |
| `gemini.wav` | `06418a78ad60fcb5b890f636127000be4b821d1c65ab90e4dae55fe97e8bbc0c` |
| `B-documentary.wav` | `f8195f56bce796018906c5758f0b9469f8c13cd12f74c21837cd61f41fb236bd` |
| `C-cinematic-48k.wav` | `35c8ed93bf4cb351d69aa032c4ea5f26991ae50c67d69d8fdff3e366fe6e3e6e` |
| `C-cinematic.wav` | `7c4d64d374e7abc9fb0628278e155d90f5b5749c7710d6051aa898eef23d575d` |

Os hashes informados sustentam a identidade binária dos dois pares. Essa identidade não comprova direitos, autoria, método de criação nem a cadeia de transformações. Em particular, `gemini.wav` possui digest diferente do original homologado. Sidecars de amostras/mastering não foram apresentados. Para homologar a cadeia, documente o arquivo de origem e o de saída com seus hashes, parâmetros e ferramenta de masterização, data e responsável. Sidecars gerados pelo pipeline por cena se referem a outro fluxo e não autenticam retroativamente os artefatos Windows.

## Matriz técnica

| Requisito | Resultado | Evidência ou limite |
| --- | --- | --- |
| Inspetor verifica arquivos e metadados esperados | PASS | Valida JSON, YAML no subconjunto JSON, identidade, caminho contido, digest fixo, PCM, mono, 48 kHz, duração e leitura integral. Exige transcrição UTF-8 não vazia e devolve seu hash. Não inspeciona significado do texto, amostras ou mastering. |
| Identidade entre fichas | PASS | Código compara objetos completos e rejeita chaves duplicadas. Windows reportou hashes idênticos. |
| Integridade das fichas e transcrição por hashes individuais | NOT_RUN | Valores individuais e evidência de correspondência textual não fornecidos para esta auditoria. |
| Proteção contra selecionar WAV alternativo | FAIL na base / PASS na correção | A base aceitava fonte explícita ou amostra padrão e podia sobrescrever a referência antes de o pipeline rejeitar. A correção exige Gemini e o caminho canônico da própria referência, confere o digest fixo e preserva WAV e transcrição. Mesmo uma cópia externa byte a byte idêntica não substitui a referência em uso. |
| `voice score` e vínculo com o áudio | FAIL na base / PASS no contrato corrigido | A nota anterior era vinculada ao provedor, sem hash do áudio escutado. Para Charon o caminho explícito e o SHA-256 original são agora exigidos e o hash é registrado na auditoria. Atribuição de notas reais ficou NOT_RUN. |
| `voice select` e separação de direitos | PASS no contrato corrigido | Usa o perfil e provedor auditados, exige auditoria sobre o mesmo hash, grava selo e revisor da seleção na ficha, mantém o auditor nas notas e preserva direitos em verificação pendente. Execução real ficou NOT_RUN. |
| Selo do original | NOT_RUN | O inspetor leu uma ficha legada sem selo. Isso é compatível com PASS na integridade em leitura. A preparação para produção exige selo e auditoria vinculados ao digest. |
| Cache e orçamento cumulativo | FAIL cumulativo na base / PASS após integração | A base do PR tinha cache ligado ao digest e limites locais por lote; `b86c54a` ainda estava separado. Foram integrados os arquivos de runtime e testes do orçamento cumulativo sem mudar os arquivos dessa branch local. |
| Pipeline e outros perfis | PASS em regressão | Charon é opt-in, com modelo e voz verificados; `m-documentario-45` e o catálogo permanecem. Nenhuma síntese real foi tentada. |
| Procedência e sidecars do mastering | NOT_RUN | O inventário de digests foi recebido; os sidecars, parâmetros e registros de cadeia de processamento não foram apresentados. |
| Direitos, consentimento e autorização real | NOT_RUN | Nenhuma autorização inferida a partir do PASS, do selo, de hashes ou de nota auditiva. Transporte permanece bloqueado. |

## Riscos residuais e decisão

- Uma ficha legada pode passar na leitura enquanto permanece bloqueada para uso. O selo ausente e a auditoria sem hash exigem decisão humana sobre o original. Esta entrega não aplicou selo nem notas nas fichas reais.
- A sincronização de duas fichas locais pode ser interrompida entre as gravações. Divergência bloqueia a inspeção e a preparação Charon, e a recuperação deve comparar as duas cópias antes de qualquer normalização.
- O orçamento cumulativo usa o SQLite do workspace e registra estimativas a partir desta versão. Reservas órfãs exigem revisão. Cópias independentes do workspace não compartilham saldo.
- A proveniência da cadeia de mastering continua sem sidecars verificáveis. O hash informado do master coincide com o da referência, e as demais versões devem permanecer como amostras distintas.

**Recomendação:** manter o PR aberto até revisão humana das correções e das evidências. A integridade em leitura do Charon tem evidência Windows positiva. A homologação completa e a autorização de produção permanecem pendentes do selo, da auditoria vinculada, da procedência e dos direitos. Não fazer merge automático.

`independent: false`

## Testes executados

- 71 testes focados em Charon, integridade, direitos, integração, governança e orçamento passaram.
- 407 testes da suíte completa passaram. As duas execuções usaram bloqueio de sockets no kernel e sem credenciais reais.
- `git diff --check` passou. Arquivos editoriais DSS001, fixture CVI e templates de seleção existentes preservados.
