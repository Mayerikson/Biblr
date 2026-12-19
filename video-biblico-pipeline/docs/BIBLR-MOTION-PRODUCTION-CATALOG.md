# Biblr Motion — catálogo de materiais e referências de produção

**Data da consolidação:** 18/12/2026  
**Status:** inventário documental; não significa instalação, integração, homologação ou autorização de uso comercial.  
**Objetivo:** recuperar e classificar o conhecimento audiovisual já reunido pelo owner antes de implementar novas ferramentas.

## 1. Regra de leitura

Este catálogo combina:
- documentação e código localizados diretamente no repositório Biblr;
- materiais e templates audiovisuais anteriormente enviados ou discutidos pelo owner;
- referências externas descritas nos documentos de avaliação.

A presença de um item neste catálogo não comprova que o arquivo-fonte original esteja versionado no Git, que o workflow ainda funcione ou que a licença permita uso comercial. Itens externos devem ser reabertos e inspecionados antes de execução. Nenhuma credencial, workflow importado, mídia de terceiros ou instalador será reutilizado sem auditoria própria.

Estados:
- **Integrado:** código/CLI identificado no Biblr.
- **Especificado:** existe documentação técnica, sem implementação concluída.
- **Avaliado:** há análise documental, sem adoção.
- **Referência recuperada:** material ou template discutido anteriormente; inspeção integral do original pendente.
- **NOT_RUN:** não executado nesta consolidação.

## 2. Base Biblr que deve ser reaproveitada

| Capacidade | Evidência no repositório | Estado / limite |
|---|---|---|
| Research Intelligence | Research Store, fontes, evidências, claims, perfis editoriais e revisão humana | Integrado; execução local do workspace atual pendente |
| Trend Intelligence | `vbp/trend_intelligence.py`, coleta RSS e importação CSV histórica | Integrado; cobertura depende de snapshots e CSVs com procedência |
| Alerts Intelligence | `vbp/alert_intelligence.py`, feeds RSS/Atom curados e importação selecionada | Integrado; coleta de rede exige confirmação explícita |
| Global Topic Intelligence | `vbp/global_topic_intelligence.py`, fusão de Trends, Alerts e Research | Integrado; triagem, não previsão nem aprovação automática |
| Editorial Profiles | `vbp/editorial_profiles.py`, perfil ativo `biblr-biblical` | Integrado; outros perfis não devem ser presumidos ativos |
| Storyboard / Visual Bible | CLI e regras determinísticas de planos, com aprovação humana | Base existente; não equivale a percepção visual automática ou animação |
| Voice Lab | Ciclo de amostras e seleção de voz com revisão de direitos | Base existente; confirmar ligação ao caminho de narração antes de assumir integração E2E |
| FFmpeg | Renderer builtin padrão e pipeline de mídia | Integrado; permanece como fallback e referência de comparação |
| Engine Registry | Contrato `vbp.renderers` API 1, validação, estimativa, render e probe | Integrado; plugin externo precisa de allowlist e testes |
| Proveniência e Compliance | Registro de assets, hashes, licenças e gates | Base existente; declaração de licença não prova sua veracidade |
| State / Observer / Budget | SQLite, eventos, cache, idempotência, métricas e limites | Integrado; reutilizar, sem criar governança paralela |
| Audio Post-Production Engine | `docs/AUDIO-POST-PRODUCTION-ENGINE.md` | Especificado; implementação não iniciada |
| HyperFrames | `docs/HYPERFRAMES-ADOPTION-REVIEW.md` | Avaliado; não instalado nem autorizado |

### Comandos locais para a primeira reconciliação (somente leitura)

Executar no workspace local do owner, sem coleta, chamadas LLM, geração de mídia ou publicação:

```cmd
python scripts\vbp.py research profiles
python scripts\vbp.py trends status
python scripts\vbp.py trends report --target-month 2027-01 --limit 10
python scripts\vbp.py alerts list
python scripts\vbp.py topics report --profile biblr-biblical --target-month 2027-01 --limit 10
```

`trends report` pode retornar `no_data`/código 4. Isso significa ausência de snapshots utilizáveis, não ausência de demanda. `topics report` é uma triagem local sem rede e sem LLM. Guardar saídas, datas, cobertura e limitações; não preencher lacunas com zero.

**Execução nesta atualização:** leitura estática de código e CLI concluída. Comandos no workspace local, leitura do SQLite do owner e relatório real de candidatos: **NOT_RUN**, pois o workspace local não está disponível nesta sessão.

## 3. Frameworks e materiais de referência

### 3.1 Framework Antares / material Sandeco

O documento avaliado descreve uma esteira editorial com estratégia, marca, pesquisa de demanda, fontes, roteiro, produção, embalagem, fila, publicação, comentários e analytics. A documentação examinada descreve a versão 0.2.5 e cerca de 20 agentes/skills.

**Decisão preservada:** aproveitar padrões e contratos; não incorporar o framework integralmente. O material disponível era documentação, não o repositório-fonte. Portanto, não há comprovação independente de implementação, licença de código ou funcionamento das integrações descritas.

### 3.2 Templates audiovisuais recuperados

| Referência | Capacidade a estudar | Estado |
|---|---|---|
| Template Bíblico | Narrativa, referências, voz, storyboard e edição | Referência recuperada |
| Template 26 — Histórias de amor / FFmpeg | Roteiro, narração, imagens, movimentos de câmera, legendas e render | Referência recuperada |
| Template Fusion | Gemini, FLUX, Kling e continuidade imagem-vídeo | Referência recuperada; provedores não aprovados |
| Template 24 — VEO3 | Geração de cenas cinematográficas | Referência recuperada; serviço não aprovado |
| Template Infantil | Consistência visual de personagens | Referência recuperada |
| Podcast Bebê | Personagens, áudio e animação | Referência recuperada |
| Template 3 POV / POV | Sequência de planos, ponto de vista e image-to-video | Referência recuperada |
| Template 01 Dark | Geração e animação de cenas | Referência recuperada |
| Template 12 Gatinho | Histórias visuais e render FFmpeg | Referência recuperada |
| Template 13 Guerreiro | Geração de imagens e cenas de ação | Referência recuperada |
| Template 23 — Lofi 2.0 | Trilha, imagem e renderização | Referência recuperada |
| Template 25 — Newsletter | Conversão de conteúdo em vídeo | Referência recuperada |
| Template Animais | Imagem para vídeo e continuidade | Referência recuperada |
| Terror, Top10, Podcast, Filosofia, Dorama e Motivacional | Estruturas narrativas e formatos editoriais diferentes | Referência recuperada |

**Limite:** esses nomes identificam referências do acervo/conversas; não significam que todos os arquivos originais tenham sido reabertos, executados ou validados nesta atualização.

### 3.3 Workflows de automação anteriormente examinados

| Padrão de workflow | Cadeia descrita | Decisão |
|---|---|---|
| Produção com agentes | roteiro → ElevenLabs → Whisper → cenas → imagens → movimentos → Shotstack | Reaproveitar a decomposição em etapas; validar cada integração separadamente |
| RSS para vídeo | RSS → seleção/resumo → imagens → animação → Creatomate | Corrigir feed, schema, IDs e licenças antes de qualquer reutilização |
| Avatar / HeyGen | seleção de formato → avatar → acompanhamento → download | Não integrar antes de validar IDs, exportação, licença e custo |
| Workflow com 43 nós | Freepik, Fal/Kling, ElevenLabs e JSON2Video | Referência de arquitetura; não importar credenciais nem assumir funcionamento |
| Workflow Gemini/FLUX/Kling | roteiro visual → imagens → image-to-video → sequência | Padrão de experimentação; provedores não aprovados |
| Whisper / Faster-Whisper | transcrição e timestamps | Candidato para alinhamento; não duplicar legendas determinísticas sem benchmark |
| Rhubarb Lip Sync | áudio → visemas / movimento de boca 2D | Candidato experimental; testar PT-BR e naturalidade |

Workflows externos podem conter IDs provisórios, URLs expiradas, schemas antigos, credenciais, nós pagos ou permissões excessivas. O arquivo-fonte deve ser inspecionado em ambiente isolado; nenhum workflow deve ser importado diretamente para produção.

## 4. Engines e ferramentas — fronteiras de adoção

| Ferramenta / candidato | Uso potencial | Decisão atual |
|---|---|---|
| FFmpeg | Montagem, mux, áudio, legendas, exportação e probe | Manter renderer padrão |
| HyperFrames | Composição programática HTML/CSS/JS, motion graphics e templates | Primeiro candidato a comparar; não instalado |
| Blender | Cenários, personagens, rigging, câmera, iluminação e animação 2D/3D | Candidato; prova mínima isolada |
| Rhubarb Lip Sync | Sincronização labial 2D | Candidato; idioma e qualidade não homologados |
| Mira / D3.js | Mapas, gráficos e motion informativo | Estudar disponibilidade, licença e encaixe |
| Remotion | Templates programáticos em React | Alternativa condicional; não manter stack duplicada |
| ComfyUI / Wan / LTX | Geração local ou aberta de movimento | Pesquisa; memória, velocidade, qualidade e licença precisam ser medidas |
| Veo / Kling / Hedra / Shotstack / Creatomate / JSON2Video | Geração ou composição por serviço | Apenas referências; sem troca de provedor, ativação ou gasto |
| Leonardo / Runway / Freepik / Replicate | Imagem e vídeo em workflows antigos | Referências históricas, não escolha de produção |

**Regra de seleção:** não escolher ferramenta pela demonstração promocional. Comparar uma única solução mínima com o baseline FFmpeg, usando o mesmo roteiro, áudio, duração e assets autorizados. Medir qualidade, continuidade, sincronismo, tempo, recursos, custo real, licença, estabilidade e manutenção. Preservar rollback.

## 5. Capacidades que o Biblr Motion precisa acrescentar

1. **Direção por plano:** intenção narrativa, tamanho de plano, ângulo, lente simulada, movimento, duração e transição motivada.
2. **Bíblia visual de personagens:** identidade, proporções, figurino, cabelo, paleta, expressões, poses e atributos imutáveis.
3. **Continuidade de cena:** personagens, objetos, ambiente, iluminação, posição, eixo de câmera e estado entre planos.
4. **Atuação:** expressão facial, gestos, postura, deslocamento e interação entre personagens.
5. **Diálogo e voz:** turnos, pausas, emoção, pronúncia, voz por personagem e sincronização.
6. **Lip sync:** alinhamento de fonemas/visemas, com avaliação perceptiva; não aceitar sincronismo apenas por duração.
7. **Composição e edição:** ritmo, continuidade, cortes, transições, movimento de câmera, títulos e elementos gráficos.
8. **Sound design:** ambiente, efeitos, trilha, mixagem, loudness e inteligibilidade.
9. **Quality Gate audiovisual:** defeitos visuais, identidade, continuidade, sincronismo, áudio, legendas, integridade e direitos.
10. **Aprendizado:** crítica externa, resposta do público, métricas por formato e registro de alterações para a próxima produção.

Não tentar implementar tudo de uma vez. A primeira prova usa dois personagens, três ou mais planos e movimento perceptível; a prova pública posterior valida um curta de 60–120 segundos.

## 6. Cenários de prazo e probabilidade

**Base de planejamento:** 7 horas semanais protegidas, owner + IA, orçamento incremental R$ 0, reaproveitamento do núcleo existente e aprovação humana. As probabilidades são estimativas técnicas subjetivas para planejamento, não previsões estatísticas nem garantias.

| Entrega | Cenário favorável | Cenário-base | Cenário adverso |
|---|---:|---:|---:|
| Prova de movimento 10–20 s | 2–3 semanas | 3–6 semanas | 6–10 semanas |
| Curta cinematográfico 60–120 s | 6–8 semanas acumuladas | 10–16 semanas acumuladas | 16–24 semanas |
| Curta com crítica externa, correções e ciclo de métricas após publicação autorizada | 8–10 semanas | 12–20 semanas | 20–28+ semanas |
| Plataforma ampliada (long-form, derivados, múltiplas editorias, áudio avançado, distribuição e analytics) | 4–6 meses | 6–9 meses | 9–12+ meses ou redução de escopo |

| Marco de sucesso | Probabilidade preliminar |
|---|---:|
| Entregar prova técnica de 10–20 s | 75–85% |
| Entregar curta de 60–120 s com qualidade aprovada | 55–70% |
| Completar o ciclo com crítica externa, publicação autorizada e métricas úteis | 40–55% |
| Completar a visão ampliada sem custo incremental e com 7 h/semana | 25–40% |

### Fatores favoráveis

- Pipeline Python, SQLite, FFmpeg e Engine Registry já existentes.
- Motores editoriais integrados e documentação de evidências.
- Materiais de referência já reunidos; não é necessário começar a pesquisa do zero.
- Possibilidade de usar Blender, FFmpeg e ferramentas locais/open-source.
- Escopo inicial pequeno, com prova de 10–20 segundos antes do curta.

### Fatores adversos

- Consistência de personagem e atuação são problemas mais difíceis do que montagem de imagens.
- Lip sync PT-BR e movimentos naturais podem exigir iterações.
- Hardware local com GPU de 6 GB limita alguns modelos e resoluções; render local pode ser lento.
- R$ 0 exclui depender de APIs pagas para resolver gargalos.
- Licenças, direitos comerciais, cotas e estabilidade dos serviços externos podem bloquear alternativas.
- Pesquisa de demanda e métricas reais dependem de dados acessíveis e amostras suficientes.
- A alocação de 7 h/semana torna o prazo sensível a interrupções e retrabalho.

**Conclusão de planejamento:** o objetivo realista é primeiro provar movimento e atuação em escala pequena, depois entregar um curta original. A plataforma completa é uma evolução por etapas, não uma única entrega. Se a prova exigir um serviço pago ou um modelo incompatível com o hardware, reduzir o escopo ou testar outra engine; não assumir custo nem substituir provedor silenciosamente.

## 7. Shortlist temática inicial — hipóteses, não ranking de demanda

Os três títulos abaixo são candidatos editoriais para pesquisa. Não foram selecionados por dados atuais de audiência; o ranking só poderá ser definido depois de M2-01, com snapshots, fontes, janela, concorrência e viabilidade.

| Prioridade de investigação | Título de trabalho | Por que vale testar | Principal risco |
|---|---|---|---|
| 1 — piloto técnico | **Rute e Noemi: a promessa que mudou o destino de duas mulheres** | Duas personagens, emoção, diálogo, continuidade e uma sequência visual controlável; referência técnica já documentada | Não inventar falas bíblicas; revisão teológica e licenças de tradução |
| 2 — evergreen | **Como as pirâmides do Egito foram construídas? O que a arqueologia realmente sabe** | Tema visual, educativo e com potencial de longa duração; adequado a mapas, reconstruções e motion informativo | Exige fontes arqueológicas fortes e separar evidência de hipótese |
| 3 — sazonal/cultural | **A origem do Carnaval: como uma festa atravessou séculos até chegar ao Brasil** | Janela sazonal em 2027 e potencial de narrativa histórica com ampla linguagem visual | Prazo de produção e checagem de demanda; não sacrificar rigor histórico |

Alternativa sazonal local a avaliar: **São Sebastião: por que se tornou padroeiro do Rio?**. Não presumir procura nem priorizar só pela proximidade do calendário.

Separar o piloto técnico do tema comercial. Se o teste de lip sync exigir diálogos inventados, usar personagens fictícios neutros, identificados como demonstração; não atribuir falas inventadas a personagens históricos ou bíblicos.

## 8. Próximos passos operacionais

| Ordem | ID | Trabalho | Gate |
|---|---|---|---|
| 1 | M2-01A | Inventário estático de código, CLI, documentos e templates | Concluído nesta atualização; evidências e limites registrados |
| 2 | M2-01B | Executar comandos locais de perfis, Trends, Alerts e Topics; guardar relatórios e cobertura | Pendente do workspace local; sem coleta de rede |
| 3 | M2-01C | Montar shortlist temática com dados observados e alternativa evergreen | Nenhum tema escolhido sem evidência |
| 4 | M2-02 | Comparar HyperFrames, Blender, Rhubarb e FFmpeg; escolher apenas um caminho mínimo de motion | Licença, R$ 0, hardware, qualidade e rollback |
| 5 | M2-03 | Prova isolada de 10–20 s, dois personagens, três ou mais planos | Movimento real, continuidade, voz/diálogo autorizado e render reproduzível |
| 6 | M2-04 | Curta original de 60–120 s escolhido por evidência | Produção pelo Biblr, não montagem manual disfarçada |
| 7 | M2-05 | Revisão integral, crítica externa e correções | Qualidade técnica, editorial, direitos e aprovação |
| 8 | M2-06 | Pacote editorial, publicação somente autorizada e coleta de métricas disponíveis | Primeiro ciclo de aprendizado documentado |

### Limites que permanecem

- Não reabrir DSS001 nem repetir auditorias já concluídas.
- Não ativar APIs, TTS, geração externa, publicação ou serviços pagos nesta etapa.
- Não trocar os provedores atuais nem declarar direitos comerciais sem evidência.
- Não instalar HyperFrames, Blender, Rhubarb ou outros componentes sem prova isolada.
- Não criar uma segunda pipeline, sistema de estado, observabilidade ou orçamento.
- Não considerar feedback familiar/owner/IA como crítica externa independente.
- Não confundir ausência de dados com zero, nem views insuficientes com fracasso comprovado.

**Próxima ação imediata:** concluir M2-01B com os relatórios do workspace local e, em seguida, executar M2-01C. A comparação de engines só começa depois de preservar essa linha de base.
