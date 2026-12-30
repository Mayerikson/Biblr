# Biblr — Baseline Técnico

**Data:** 02/12/2026
**Base:** `Biblr-baseline-audit.zip`, exportado da branch `main` após o `git pull` informado pelo owner. O ZIP não contém `.git`; o hash do commit não pôde ser verificado internamente. O terminal informado indicava `4581201`.
**Escopo:** inspeção estática do código, execução de testes offline, compilação, `doctor`, listagem de renderers e demo E2E. Nenhuma API externa ou publicação foi acionada.

## 1. Resumo executivo

O Biblr 0.3.0 tem uma base funcional de pipeline local-first: pauta → roteiro → storyboard → aprovação humana → imagens → narração → renderização → plano de publicação. Estado SQLite, cache/idempotência, orçamento, observabilidade, compliance, procedência de ativos e registry de renderers já existem.

**Conclusão:** a fundação técnica está validada em cenário offline, mas o produto ainda não está homologado para produzir e distribuir um episódio comercial real de ponta a ponta. A demo utiliza LLM fake, imagens placeholder e áudio silencioso. O principal caminho do MVP ainda precisa integrar mídia e voz reais, criar Shorts verticais e validar qualidade com um episódio real.

## 2. Evidências executadas

| Verificação | Resultado | Limite |
|---|---|---|
| `python -m pytest -q` no snapshot original | **75/75 PASS** | Python 3.13.5, Linux, FFmpeg/FFprobe disponíveis |
| `python -m compileall -q vbp scripts` | **PASS** | Verifica sintaxe/compilação, não comportamento |
| `python scripts/vbp.py doctor` | **PASS parcial** | Python, FFmpeg, FFprobe, Pillow, workspace e renderer PASS; LLM local NOT_RUN; chave Gemini ausente |
| `python scripts/vbp.py renderers` | **PASS** | FFmpeg builtin disponível e selecionado |
| `python scripts/vbp.py demo` | **PASS** | Primeira execução bloqueada no gate; segunda executada após aprovação isolada da demo |
| Demo repetida | **PASS** | Mesmo comportamento em duas execuções |
| `ffprobe` do MP4 de demo | **PASS** | H.264 640×360, AAC, legenda mov_text, 47,183 s |

Após a correção de configuração descrita na seção 5, a suíte passou a **78/78 PASS** e a demo continuou PASS.

### Interpretação da demo

A demo configurada em `vbp/cli.py::cmd_demo` usa `FakeProvider`, resolução 640×360, imagens `placeholder` e narração `silencio`. O arquivo final comprova que a montagem FFmpeg funciona, mas não comprova qualidade editorial, naturalidade de voz, qualidade visual, sincronização com fala real ou duração de vídeo longo.

## 3. Inventário funcional

### Implementado no código

- CLI para inicializar configuração, importar/adicionar pautas, executar episódios, aprovar/rejeitar, explicar execução e gerar relatórios.
- SQLite para episódios, eventos, artefatos, aprovações, cache e estado.
- Eventos append-only e contratos versionados.
- Abstração de LLM com provedores OpenAI-compatible/Gemini e provedor fake para testes.
- Validação determinística de roteiro e referências bíblicas.
- Storyboard com regras determinísticas de enquadramento, movimentos, seeds e descrições assistidas por LLM.
- Gate humano vinculado a hash do roteiro/storyboard.
- Provedores de imagem `placeholder`, `a1111` e `externo`.
- Provedores de narração `silencio`, `piper`, `edge` e `externo`.
- Renderização FFmpeg por cena, movimentos Ken Burns, concatenação, SRT e thumbnail.
- Registry de renderers e FFmpeg builtin.
- DRY_RUN de publicação e código de upload para YouTube mediante `--live`, OAuth, aprovação e compliance.
- Checklist de compliance, registro de procedência/licenças, pacote de evidências.
- Voice Lab separado para geração de amostras Gemini, Fish Audio e ElevenLabs, com teto de custo e DRY_RUN padrão.

### Parcialmente implementado / requer homologação real

- LLM externo: adaptadores existem, mas não foram testados com credenciais reais neste baseline.
- Imagens: A1111 e arquivos externos são suportados pelo código, mas não houve geração real.
- Narração: Piper/Edge/externo estão no pipeline; Voice Lab gera amostras com Gemini/Fish/ElevenLabs, mas essa biblioteca de vozes ainda não está conectada à etapa `media.make_narration`.
- YouTube: existe código de OAuth/upload/thumbnail/legendas, mas OAuth e upload real estão NOT_RUN.
- Telegram: código de revisão/polling existe; integração real NOT_RUN.
- Compliance: checklist e bloqueio LIVE existem; não substituem revisão audiovisual humana.

### Planejado ou não encontrado no runtime

- Geração de 3–5 Shorts independentes a partir do episódio longo.
- Reenquadramento e exportação 9:16 como derivados do mesmo episódio.
- Adaptadores de publicação para Instagram, Facebook, TikTok e Bilibili.
- Google Trends e conectores de pesquisa de tendências.
- Monitoramento automatizado de canais concorrentes.
- Analytics pós-publicação e importação de métricas por plataforma.
- Affiliate Commerce e atribuição de cliques/comissões.
- Produção/localização PT, EN, ES, RU e ZH.
- Runtime de agentes, orquestrador multiagente e execução de ferramentas sob contratos Bloom.
- Dashboard computer-first, notificações por e-mail/celular e controle remoto do computador.
- DevOps Agent, Innovation Agent e Cybersecurity Agent.

Os documentos de arquitetura descrevem essas direções, mas não foram encontrados serviços/runtime correspondentes no pacote Python auditado.

## 4. Achados prioritários

### P1 — Configuração de duração e cenas não era aplicada corretamente

O template `config/pipeline.example.toml` definia `duracao_alvo_min`, `palavras_por_minuto` e `palavras_por_cena` dentro de `[render]`. O código de `vbp/script.py`, `vbp/storyboard.py`, `vbp/media.py` e `vbp/pipeline.py` lia esses campos de `[video]`.

Efeito: alterações desses valores em `[render]` podiam ser ignoradas e o hash de configuração podia não refletir a mudança. Os valores padrão coincidiam com os fallbacks, mascarando o defeito nos testes anteriores. O template também usava 20 minutos, acima da faixa de 8–15 minutos definida para o MVP; o novo padrão passa a 12 minutos.

**Correção aplicada neste pacote:** mover os campos canônicos para `[video]` e migrar valores de arquivos locais legados em `[render]`, respeitando a precedência de `[video]`. Foram adicionados três testes de regressão.

### P1 — A demo não representa a entrega comercial do MVP

A demo é intencionalmente sintética. Não deve ser usada como prova de um vídeo longo real. O MVP precisa de um episódio de validação com:
- LLM real ou roteiro humano importado e rastreável;
- imagens reais com licença/procedência;
- narração real com direitos comerciais confirmados;
- vídeo 16:9 de 8–15 minutos;
- reprodução integral e revisão humana;
- custo e tempo medidos.

### P1 — Voice Lab ainda não alimenta a narração do pipeline

`vbp/voices.py` implementa geração/avaliação de amostras e seleção de referência. `vbp/pipeline.py::stage_narration` ainda chama `vbp.media.make_narration`, cujos provedores são `silencio`, `piper`, `edge` e `externo`. Não há integração direta comprovada entre as vozes selecionadas do Voice Lab e o áudio por cena do episódio.

### P1 — Não existe fluxo de Shorts/derivados verticais

A renderização atual gera um `video.mp4` com uma única resolução configurada. Não foi encontrado módulo para selecionar trechos, gerar roteiros independentes curtos, reenquadrar 9:16, aplicar safe areas ou exportar lotes de derivados.

### P2 — Distribuição está concentrada em YouTube

O código de publicação está em `vbp/publish.py` e usa YouTube Data API. As demais plataformas aparecem em documentação/avaliação, sem adaptadores de publicação no runtime.

### P2 — Pesquisa, audiência e monetização ainda são documentos

Não foram encontrados conectores executáveis de Google Trends, inteligência competitiva, YouTube Analytics, TikTok/Meta/Bilibili Analytics, affiliate links ou atribuição de comissões.

### P2 — Runtime agêntico e Bloom ainda não existem

Há documentação, decisões, contratos conceituais e rubricas. O runtime executável continua sendo um pipeline sequencial Python. Bloom ainda não classifica/valida tarefas durante a execução.

### P2 — Higiene do repositório

O snapshot contém uma segunda cópia do projeto em `biblr/Biblr-main/`, incluindo 76 arquivos e um ZIP antigo do pipeline. Isso parece ser um snapshot redundante e aumenta ambiguidade. Confirmar que não há material exclusivo antes de removê-lo em PR separado.

### P2 — Documentação com estados históricos

- `video-biblico-pipeline/HANDOFF.md` ainda abre com versão 0.2.4, embora o pacote seja 0.3.0.
- `BIBLR_AI_HANDOFF.md` ainda descreve 0.3.0 como “em preparação” e usa o PR #2 como referência histórica.
- `BIBLR_AI_HANDOFF-ADDENDUM.md` registra um estado antigo de `main`.
- `docs/ANTARES-INTEGRATION-ASSESSMENT.md` afirma que branch/commit/push não foram executados e que nenhuma alteração foi feita em `main`, embora o documento já esteja na `main`.

A documentação precisa de reconciliação para não induzir próximas sessões de IA a repetir etapas ou operar sobre estados Git antigos.

### P2 — Licença do repositório

O README informa que a licença ainda não foi definida. Antes de aceitar contribuições ou reutilizar componentes externos, definir a política de licença do próprio projeto e revisar licenças de dependências/ativos.

## 5. Primeiro ciclo de implementação incluído

Arquivos alterados:
- `config/pipeline.example.toml`
- `vbp/config.py`
- `tests/test_config.py` (novo)
- `CHANGELOG.md`
- `HANDOFF.md`

Comportamento:
1. Campos de duração e segmentação ficam em `[video]`.
2. Arquivos locais antigos que ainda tenham os campos em `[render]` continuam compatíveis.
3. Valores explícitos em `[video]` vencem valores legados em `[render]`.
4. Os testes cobrem template padrão, migração legada e precedência.

**Validação após alteração:** 78 testes PASS; demo E2E PASS.

## 6. Próximo backlog recomendado

| Ordem | Entrega | Critério de aceite |
|---|---|---|
| 1 | Configuração e documentação coerentes | 78+ testes PASS; estados de handoff reconciliados |
| 2 | Amostra real de voz | áudio de 1–2 min, naturalidade aprovada, custo reconciliado e direitos confirmados |
| 3 | Pipeline de mídia real | imagens registradas com licença/hash; episódio de teste sem placeholders/silêncio |
| 4 | Episódio longo 16:9 | 8–15 min, áudio/vídeo sincronizados, MP4 validado por ffprobe e revisão integral |
| 5 | Shorts/Reels/TikTok | 3–5 derivados 9:16 com ganchos e narrativas independentes, revisados |
| 6 | Pacote de publicação | título, descrição, thumbnail, legendas, créditos e checklist por plataforma |
| 7 | Publicação YouTube controlada | primeiro upload privado após OAuth, revisão e autorização explícita |
| 8 | Analytics e distribuição adicional | só após dados reais do primeiro ciclo; cada plataforma com adaptador próprio |

## 7. Fora do caminho crítico do MVP

Não iniciar antes de validar o fluxo de produção:
- framework Antares integral;
- agentes DevOps, Cybersecurity e Innovation autônomos;
- machine learning preditivo;
- testes A/B com pouca amostra;
- migração ampla para cloud;
- publicação automática em todas as plataformas;
- dashboard avançado.

A infraestrutura híbrida deve começar simples: execução local como autoridade, backup/artefatos em cloud apenas quando houver necessidade e orçamento demonstrados.

## 8. Limitações desta auditoria

- O ZIP não contém histórico Git; o hash de commit é baseado no terminal informado pelo owner, não em metadados internos.
- Testes foram executados em ambiente Linux com Python 3.13.5, não no Windows do owner.
- Não foram utilizadas chaves, contas, credenciais ou APIs externas.
- Não foi realizada revisão independente por segundo engenheiro/agente.
- Não foi executada análise dinâmica de segurança, teste de penetração ou auditoria de licenças completa.
