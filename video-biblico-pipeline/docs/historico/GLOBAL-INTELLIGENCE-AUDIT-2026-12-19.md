# Biblr — auditoria de inteligência editorial global
**Data:** 2026-12-19
**Tipo:** auditoria documental e estática; sem alteração de runtime
**Escopo:** Google Trends, Google Alerts/RSS, fontes locais de busca, histórico, mercados e localização multilíngue
**Orçamento incremental:** R$ 0; nenhum serviço pago, coleta externa ou credencial foi ativado nesta auditoria.

## 1. Parecer executivo

**Não escolher entre CSV e RSS.** Eles são métodos complementares e não substitutos:

- RSS de tendências: descoberta de assuntos em alta no momento.
- CSV histórico: backfill e análise de séries de termos selecionados.
- Dataset público Google Trends/BigQuery: descoberta internacional ampla de termos gerais e em ascensão.
- Google Trends API oficial: caminho futuro para consultas programáticas customizadas, caso o acesso alpha seja concedido.
- Google Alerts e outros RSS/Atom: sinais de novas publicações/menções, não medidas de volume de busca.
- Fontes locais (Baidu, Yandex, Naver): cobertura complementar em mercados nos quais o Google não é suficiente.

A arquitetura recomendada é **um Biblr Global Intelligence Core, com adaptadores independentes por fonte e mercado**, uma identidade canônica de tópico e um único Research Store factual. Não criar cinco pipelines, cinco bancos nem um score global somando índices incompatíveis.

## 2. Estado real encontrado no repositório

### 2.1 Código presente em main

- `vbp/trend_intelligence.py`: coletor Google Trending Now RSS, importação CSV histórica, relatórios e estado.
- `vbp/alert_intelligence.py`: ingestão curada RSS/Atom, deduplicação e importação explícita para Research.
- `vbp/global_topic_intelligence.py`: triagem que cruza Trends, feeds associados a um perfil editorial e evidências do Research Store.
- `vbp/cli.py`: comandos `trends`, `alerts`, `topics` e `localization`.
- `vbp/localization.py`: catálogo de idiomas, planejamento de variantes e validação de pacotes.

### 2.2 Limites comprovados

| Componente | Estado real | Limite |
|---|---|---|
| Trends RSS | Código presente; padrão BR, US, GB, CA, AU, IN, JP; aceita códigos ISO adicionais, até 32 mercados por coleta | Descobre somente itens em alta no feed; acesso real já foi bloqueado por HTTP 403 no ambiente anterior; homologação real continua pendente |
| Trends CSV | Importador presente; até 100 termos, 250 mil observações e 10 MB por arquivo; mercado informado explicitamente | Importação real de exportações oficiais ainda não foi homologada nesta linha de trabalho |
| Alerts | RSS/Atom genérico com URL adicionada manualmente, perfil editorial, deduplicação e confirmação explícita de rede | Não cria alertas automaticamente na conta Google; não existe API pública de Google Alerts integrada |
| Global Topic | Cruza Trends, alertas e Research para um perfil ativo | O perfil atual é `biblr-biblical`; associação de alertas usa correspondência heurística de título, não identidade semântica multilíngue |
| Localization | `pt-BR`, `en`, `es`, `zh-CN`, `ru` cadastrados | Planeja e valida pacotes; não executa tradução, geração de mídia ou publicação multilíngue |
| Perfil editorial | Perfil bíblico ativo em `pt-BR` | Não há catálogo de mercados/variantes regionais de idioma equivalente ao catálogo de idiomas |

A PR #56 permanece aberta em Draft. A PR #57, que adiou Trend Intelligence para uma fase posterior ao MVP audiovisual, está merged. **Não mesclar a branch antiga #56 diretamente**: aproveitar os módulos atualmente presentes em main e validar os contratos contra a base atual.

### 2.3 Dados existentes

O SQLite inspecionado anteriormente passou em `PRAGMA integrity_check` (`ok`) e não apresentou violações de foreign keys. Porém, não contém tabelas/snapshots de Trends nem feeds/entradas de Alerts. O snapshot atual registra 8 fontes e 22 evidências de Research.

A busca nos arquivos acessíveis encontrou os registros e decisões históricos do projeto, mas não os CSVs originais de exportação. Isso não prova que os arquivos não existam no computador do owner; significa apenas que ainda não estão disponíveis no workspace auditado.

## 3. Avaliação das fontes

| Fonte | Melhor função | Cobertura/retrospectiva | Acesso e restrições | Parecer |
|---|---|---|---|---|
| Google Trends RSS | Descoberta de tendências atuais por país | Atual; sem série histórica | Feed público sem chave, sujeito à disponibilidade e bloqueios | Manter como sinal de tempo real; não tratar como histórico nem garantir cobertura |
| Google Trends CSV (Explore) | Histórico de termos selecionados por mercado | Depende do intervalo e granularidade efetivamente exportados | Exportação manual oficial | Manter para backfill e auditoria; preservar cada CSV original, hash, termo, país, intervalo e consulta |
| Google Trends público no BigQuery | Descoberta internacional ampla | Top 25 geral e Top 25 Rising; diário; janela móvel de 5 anos; EUA e aproximadamente 50 países adicionais | Dataset público; BigQuery free tier documentado e BigQuery Sandbox sem cartão | **Melhor candidato para primeira camada global de descoberta**, sem exigir scraper nem API privada |
| Google Trends API oficial | Monitoramento programático de termos customizados | Janela móvel de 5 anos; diário, semanal, mensal e anual; região/sub-região | Ainda em alpha com acesso limitado por candidatura | Candidato futuro; não construir dependência antes de obter aprovação |
| Google Alerts | Novas páginas, notícias, blogs, vídeos, livros e discussões sobre entidades/termos | Eventos novos; não é histórico de procura | UI permite idioma, região, frequência e fontes. RSS deve ser tratado como feed fornecido pelo operador e validado, não como API pública estável | Manter como sinal de acontecimentos/menções; complementar, nunca substituir Trends |
| Baidu Index | Procura local na China | Série e recortes regionais na interface | A ajuda oficial informa que não oferece API aberta | Não fazer scraping de endpoints não documentados. Usar exportação/manual ou fonte pública alternativa com direitos verificados |
| Yandex Wordstat | Procura local na Rússia e regiões | Dinâmica e distribuição regional conforme acesso concedido | OAuth, ClientId, solicitação de acesso à API e quotas | Adaptador futuro, condicionado a acesso e custo/termos confirmados |
| Naver DataLab | Procura local na Coreia do Sul | Histórico desde 2016; diário/semanal/mensal | API oficial, Client ID/Secret, limite documentado de 1.000 chamadas/dia | Opcional; Coreia não é um dos cinco idiomas iniciais |
| YouTube Data API | Atenção e consumo de vídeos por região | Ranking regional e dados de vídeos/canais, não volume de busca web | Quotas gratuitas documentadas; `search.list` tem bucket próprio de 100 chamadas/dia | Sinal de audiência complementar, fase posterior; não confundir com Trends |

### 3.1 Google Trends: distinções obrigatórias

O Google Trends não entrega volume absoluto de buscas. O índice é amostrado, agregado e normalizado por geografia e período, em escala 0–100. O mesmo índice em dois países não representa necessariamente o mesmo número de buscas. Portanto:

- Não somar diretamente valores 0–100 de países diferentes.
- Não somar índices de provedores diferentes (Google, Baidu, Yandex, Naver).
- Comparar evolução dentro de cada mercado/provedor e usar percentis ou variações relativas com metodologia documentada para visão internacional.
- Distinguir ausência de dados, volume abaixo do limiar e valor zero observado.
- Tratar picos isolados como sinais que exigem corroboracão, não como prova de popularidade.

A API oficial em alpha e o dataset público BigQuery documentam janelas móveis de cinco anos. O objetivo histórico de até 15 anos permanece válido **somente quando existirem exportações/arquivos históricos comparáveis, com procedência e granularidade verificáveis**. Não prometer 15 anos via API atual nem preencher lacunas por inferência.

## 4. Modelo internacional recomendado

### 4.1 Separar quatro dimensões

1. **Tópico canônico:** ID estável para o conceito/entidade, por exemplo `topic.dead-sea-scrolls`.
2. **Mercado:** país/região observada (`geo`, ISO 3166), independentemente do idioma do conteúdo.
3. **Locale:** idioma + variante regional de produção, por exemplo `pt-BR`, `en-US`, `en-GB`, `es-ES`, `es-MX`, `zh-CN`, `ru-RU`.
4. **Fonte/métrica:** Google Trends, Baidu, Yandex, Naver, YouTube, Alert/RSS etc., cada qual com sua própria unidade, cobertura e limites.

Idioma de produção não é sinônimo de país de pesquisa. Um conteúdo em inglês pode ter sinais distintos nos EUA, Reino Unido, Canadá, Austrália e Índia. Espanhol exige variantes e vocabulário por país. Chinês simplificado e russo exigem termos nativos e fontes locais.

### 4.2 Registro canônico de tópico

Cada tópico deve manter:
- ID canônico e descrição factual;
- aliases e consultas nativas por idioma/mercado;
- entidades, sinônimos, variantes ortográficas e transliterações;
- termos ambíguos e termos negativos para reduzir falsos positivos;
- fonte de cada tradução/alias e revisão linguística;
- relação entre evento, entidade e assunto perene.

Não usar apenas tradução literal nem correspondência de título como identidade do tópico. A correspondência atual do Global Topic é suficiente para triagem inicial dentro de um perfil, mas não para correlação semântica confiável entre alfabetos e mercados.

### 4.3 Envelope comum de observação

Todo adaptador deve entregar um contrato normalizado com:
- `topic_id`, `provider`, `metric`, `geo`, `locale/query_language`;
- consulta original, consulta normalizada e versão do mapeamento;
- início/fim do período, granularidade e instante da coleta;
- valor original, unidade, escala e método de normalização;
- URL/identificador de origem em armazenamento apropriado, hash do payload e proveniência;
- cobertura, estado de acesso, quota, limitações e confiança;
- licença/termos aplicáveis e política de retenção.

Guardar o valor original e o valor derivado separadamente. O contrato não pode fingir que métricas diferentes são equivalentes.

### 4.4 Separar sinais de procura e sinais de acontecimento

- **Procura/demanda:** Trends, Baidu, Wordstat, Naver.
- **Acontecimento/menção:** Google Alerts, RSS de instituições, museus, periódicos, agências e órgãos públicos.
- **Atenção audiovisual:** YouTube e outras plataformas, quando houver acesso oficial.
- **Evidência factual:** Research Store, fontes primárias, artigos e documentos verificáveis.

Um alerta de notícia não aumenta automaticamente um índice de procura. Uma tendência não verifica a verdade de uma notícia.

## 5. Mercados e sequência de implantação

### Descoberta global ampla

Usar o dataset público internacional do Google Trends no BigQuery como primeira fonte exploratória, pois cobre aproximadamente 50 países com termos Top/Rising diários em janela de cinco anos. Isso descobre temas sem exigir uma lista fixa de palavras-chave nem um coletor por país.

### Pesquisa aprofundada inicial

Para validar consultas, linguagem e potencial de localização, começar por:
- Brasil — `pt-BR`;
- EUA e Reino Unido — `en-US`, `en-GB`;
- Espanha e México — `es-ES`, `es-MX`;
- China continental — `zh-CN`;
- Rússia — `ru-RU`;
- Canadá, Austrália e Índia — variantes inglesas adicionais.

A lista é uma proposta de piloto, não um limite permanente. A descoberta global pode cobrir mais países; a pesquisa aprofundada e a produção são priorizadas por evidência, acesso e capacidade editorial.

### Fases

**G0 — Auditoria documental/estática: COMPLETE.** Estado do código, fontes, limitações, dados ausentes e riscos identificados.

**G1 — Recuperação dos históricos existentes: AGUARDANDO ARQUIVOS.** Inventariar CSVs/exportações antigas, validar hash, país, consulta, datas, granularidade, escala e procedência; importar apenas séries verificadas.

**G2 — Descoberta global sem scraping: PROPOSTA.** Testar o dataset público BigQuery em Sandbox ou exportação manual, sem cartão, e comparar cobertura com o RSS existente. Consultas só devem escanear partições/intervalos necessários.

**G3 — Sinais de acontecimentos: PROPOSTA.** Reaproveitar Alert Intelligence; cadastrar feeds por perfil/idioma/mercado. Incluir Google Alerts quando o owner fornecer o feed privado; acrescentar fontes RSS oficiais e independentes.

**G4 — Adaptadores locais: CONDICIONAL.** Yandex após acesso autorizado; Baidu apenas por exportação ou fonte oficialmente permitida; Naver se Coreia entrar na prioridade. Nenhum scraper de endpoint privado/não documentado.

**G5 — Ranking global e localização: POSTERIOR.** Criar identidade multilíngue de tópicos, comparabilidade por mercado, ranking com confiança/cobertura, dossiê factual central e pacotes localizados com revisão nativa e editorial.

## 6. Recomendação final

Adotar uma arquitetura híbrida e incremental:

1. **BigQuery Google Trends público** para descoberta internacional ampla (Top/Rising, ~50 países, 5 anos).
2. **Google Trends RSS** para sinais atuais por país onde o feed funcionar.
3. **CSV oficial/manual** para históricos customizados e recuperação dos arquivos que o owner já produziu.
4. **Google Alerts + RSS/Atom curados** para notícias e eventos novos.
5. **Baidu/Yandex/Naver/YouTube** como adaptadores regionais ou de audiência, condicionados a acesso, termos, quota e custo.
6. **Research Store único** para validar fatos; Topic Registry para correlacionar o mesmo assunto em diferentes línguas e países.
7. **Localization** para versões editoriais por locale, sem duplicar a pesquisa factual.

Essa combinação atende à intenção internacional sem criar um sistema monolítico, sem confundir métricas e mantendo orçamento incremental R$ 0. Nenhum provedor pago, endpoint não documentado, scraper ou automação de conta deve ser introduzido como atalho.

## 7. Dependências reais do owner

Não é necessário escolher entre CSV e RSS. A direção recomendada é usar ambos e acrescentar a descoberta BigQuery.

A participação do owner será necessária apenas para:
- disponibilizar os CSVs históricos que estejam no computador/arquivo privado e não no SQLite auditado;
- acessar o BigQuery Sandbox com a conta Google, se for escolhido o teste operacional;
- fornecer URLs privadas dos feeds de Google Alerts que devam ser monitorados;
- decidir prioridades de mercado quando houver dados reais suficientes.

Até essas dependências, o trabalho pode continuar em documentação, contratos, testes sintéticos e preparação de adaptadores, sem coleta externa nem custos.

## 8. Fontes oficiais consultadas

- Google Trends API alpha: https://developers.google.com/search/apis/trends
- Google Trends API announcement: https://developers.google.com/search/blog/2025/07/trends-api
- Google Trends public BigQuery dataset: https://support.google.com/trends/answer/12764470
- Google Trends data normalization FAQ: https://support.google.com/trends/answer/4365533
- Google Trends CSV export: https://support.google.com/trends/answer/4365538
- Google Alerts settings: https://support.google.com/websearch/answer/4815696
- Baidu Index official help: https://index.baidu.com/Helper/?tpl=help
- Yandex Wordstat API: https://yandex.com/support2/wordstat/en/content/api-wordstat
- Naver DataLab Search Trend API: https://developers.naver.com/docs/serviceapi/datalab/search/search.md
- YouTube Data API quota: https://developers.google.com/youtube/data/determine_quota_cost
- YouTube videos.list mostPopular: https://developers.google.com/youtube/data/reference/rest/v3/videos/list

**Estado da auditoria:** recomendação arquitetural documentada; nenhuma integração internacional declarada como homologada.


---

## Addendum — novas fontes, open source e restrições de plataforma (2026-12-19)

A auditoria transversal do MVP 2 identificou fontes e reuso adicionais:

- **GDELT:** fonte global de acontecimentos/notícias, com cobertura declarada em mais de 100 idiomas e arquivo histórico desde 1979. Os datasets do projeto são disponibilizados sem taxa para uso comercial, acadêmico ou governamental; redistribuição/uso exige citação e link. É sinal de cobertura noticiosa/eventos, não volume de buscas.
- **Wikimedia Pageviews/Trending:** sinal secundário de atenção a páginas/entidades. A documentação indica janela de 30 dias na Attribution API, atualização diária e possível valor nulo; não representa o público geral e não mede qualidade ou intenção de assistir a vídeos.
- **Easel (Apache-2.0):** referência de workflow integrado de descoberta, planejamento, criação, publicação e atribuição, com perfis e outputs organizados. Reusar padrões e estudar adaptadores; não importar o agente completo nem seu fluxo de publicação.
- **Open Social Listening (MIT):** referência de arquitetura para inbox, fontes e alertas. A coleta depende da SocQ API, cobrada por resultado; portanto, o software MIT não é uma solução operacional R$ 0. Não ativar.
- **YouTube API:** as Developer Policies proíbem combinar dados da API com dados de outras fontes e restringem métricas derivadas e scores de canais. Métricas YouTube devem ficar isoladas, claramente identificadas e usadas conforme os termos; não entram no score cross-platform do Biblr.

Detalhes e decisão de implementação estão em [EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md](../editorial/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md).

### Auditoria transversal de reuso

- **Biblr:** Global Topic já faz triagem determinística de Trends + Alerts + Research; não avalia temas escolhidos manualmente nem prevê audiência. PR #149 já propõe scorecards técnicos, de mercado e editoriais separados; deve ser reconciliada, não duplicada.
- **ICS:** PR #40 Research & Evidence fornece proveniência, candidatos, indicadores separados e promoção humana; PCCI-DV #198 e SIRO #189 contêm métodos de contexto/experimentos e inventário de fontes. ICS continua pausado; nenhum código foi importado nem alterado.
- **PIA:** Knowledge Model, Opportunity & Learning e Cross-Portfolio Intelligence oferecem vocabulário de Opportunity/Experiment/Learning Pattern, estados epistemológicos e reuso sanitizado. PIA continua FROZEN; nenhuma alteração foi feita.
- **AVP:** `portfolio/active-delivery.yml` é a fonte canônica e confirma BIBLR-MVP2-MOTION-001 como WIP=1 ACTIVE. O arquivo Markdown `ACTIVE-DELIVERY.md` está desatualizado e não prevalece sobre o YAML. Future Idea Register é estacionamento, não backlog automático.

Esta auditoria é específica para a fundação editorial do Biblr MVP 2; não é auditoria empresarial 360° e não altera os outros repositórios.
