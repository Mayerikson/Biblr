# Biblr — Plano de Implementação do MVP após Baseline

**Base:** `docs/BASELINE-TECHNICO.md`
**Capacidade:** 10 horas por semana, owner + IA, sem contratação.
**Princípio:** primeiro um fluxo audiovisual completo e reproduzível; depois distribuição, analytics e agentes adicionais. O padrão de duração foi definido em 12 minutos, dentro da faixa de 8–15 minutos.

## Objetivo de aceite do MVP

A partir de uma pauta aprovada, o Biblr deve entregar:
- 1 vídeo longo em PT-BR, 16:9, alvo configurável de 8–15 minutos;
- 3–5 vídeos curtos verticais 9:16 com narrativa própria, não apenas cortes aleatórios;
- narração real e imagens/vídeos com direitos e procedência registrados;
- legendas, thumbnails, títulos, descrições e créditos;
- pacote de publicação preparado para revisão humana;
- publicação inicial manual ou privada no YouTube, sem automação cross-platform obrigatória.

## Plano em ciclos de 10 horas

| Ciclo | Esforço | Trabalho | Entregável / gate |
|---|---:|---|---|
| C0 — Baseline e correções | 10 h | Configuração, handoff, docs contraditórios, limpeza do snapshot duplicado em PR separado | Baseline reconciliado; testes PASS |
| C1 — Voz real | 10 h | Ligar Voice Lab a um adaptador de narração por cena; escolher uma voz/provedor; amostra curta; limite de custo; cache por texto/voz | Amostra 1–2 min aprovada por audição e direitos |
| C2 — Imagem real e procedência | 10 h | Escolher fluxo inicial de imagens (externo ou A1111); automatizar registro de ativos, hashes e evidências | Episódio de teste com imagens reais e direitos registrados |
| C3 — Long-form 16:9 | 10 h | Validar duração 8–15 min, sincronização, mixagem, safe margins, thumbnail e playback integral | 1 episódio longo aprovado |
| C4 — Short-form 9:16 | 10 h | Modelo de derivados: selecionar momentos, reescrever ganchos, cenas e CTA; reenquadrar; legendas e safe areas; exportação em lote | 3–5 Shorts aprovados |
| C5 — Pacote editorial | 10 h | Títulos/descrições por plataforma, hashtags com evidência, créditos, metadados, checklist e exportação de pacote | Pacote pronto para publicação manual |
| C6 — Publicação YouTube | 10 h | OAuth, upload privado de teste, thumbnail, legendas, idempotência, logs e reconciliação de status | Primeiro upload privado autorizado |
| C7 — Estabilização | 10 h | Corrigir falhas, medir tempo/custo, documentação, recuperação e repetibilidade | MVP homologado em 2 execuções consecutivas |

**Estimativa:** 8 ciclos de 10 horas = 80 horas / 8 semanas de dedicação. Reserva recomendada: 2–4 semanas para problemas de voz, imagens, duração e OAuth. Estimativa de planejamento, não garantia.

## Dependências críticas

1. **Voz:** escolher provedor, voz e licença comercial; chaves somente no `.env`; uma chamada paga pequena exige autorização.
2. **Imagem:** escolher fonte/modelo e política de licença; registrar cada ativo antes do gate de compliance.
3. **Long-form:** qualidade do roteiro e voz determina duração real; não usar áudio silencioso para homologar.
4. **Short-form:** depende de roteiro longo e áudio aprovados; cortes precisam preservar contexto e autonomia narrativa.
5. **YouTube:** depende de OAuth, conta/canal, compliance, aprovação humana e teste privado.
6. **Cross-platform:** depende do pacote exportável validado; publicar em cada plataforma somente após verificar API, elegibilidade e permissões.

## Critérios de qualidade

- O MP4 precisa passar no `ffprobe` e ser reproduzido integralmente.
- Voz inteligível, sem cortes, clipping, pronúncia inadequada ou pausas artificiais.
- Imagens coerentes com a cena, sem placeholders na entrega real.
- Legendas sincronizadas e legíveis em tela pequena.
- Shorts com gancho, contexto, conclusão e CTA próprios.
- Fontes, licenças, hashes e créditos disponíveis.
- O owner assiste/ouve o episódio completo antes de aprovar.
- Reexecução não deve duplicar upload nem repetir etapas caras sem necessidade.
- Custo real deve ser reconciliado com o painel do provedor; estimativa não é cobrança confirmada.

## Decisões que não bloqueiam o primeiro ciclo

- Google Trends e pesquisa competitiva automatizada.
- Idiomas EN/ES/RU/ZH.
- Bilibili, TikTok, Instagram e Facebook com publicação por API.
- Affiliate Commerce e rastreamento de comissões.
- Audience Intelligence e dashboard móvel/e-mail.
- Testes A/B e machine learning.
- DevOps Agent, Innovation Agent e Cybersecurity Agent.
- Migração ampla para cloud e controle remoto do computador.

## Primeiro próximo passo operacional

Após integrar o patch de configuração:
1. reconciliar os documentos de continuidade;
2. selecionar o provedor/voz do primeiro episódio;
3. produzir uma amostra de 1–2 minutos;
4. ouvir e aprovar antes de gerar o áudio completo;
5. registrar custo real e direitos da voz.

Não fazer lote de vozes nem chamadas pagas em massa. Uma amostra curta é suficiente para decidir o próximo passo.
