# Benchmark de modelos — Biblr

## Escopo e política de execução

Comparação isolada com fixtures sintéticas. Não lê nem envia artefatos privados do DSS001, não altera a cadeia de provedores e não promove modelos automaticamente.

O harness é **offline por padrão**. Nenhuma chamada externa acontece sem --execute, manifesto local de preços atual e reserva prévia no Budget.

Modelos fixados no experimento:
- Gemini Developer API: gemini-3.8-flash.
- OpenRouter: google/gemma-4-31b-it:free.
- OpenRouter: nvidia/nemotron-3-ultra-550b-a55b:free.

Os identificadores, disponibilidade, preços, termos comerciais e política de dados precisam ser verificados na data de cada execução. O sufixo :free não é evidência suficiente de custo zero.

## Credenciais locais

No arquivo .env (nunca commitar):
- GEMINI_API_KEY para Gemini.
- OPENROUTER_API_KEY para os comparadores.

Use somente fixtures sintéticas. Verifique a política de retenção/treinamento do provedor antes de qualquer dado que não seja público. Nenhuma chave é registrada no relatório.

## CMD — raiz video-biblico-pipeline

Testes offline e simulação sem rede:

    .venv312-clean\Scripts\python.exe -m pytest tests\test_model_benchmark.py -v
    .venv312-clean\Scripts\python.exe scripts\benchmark_models.py --dry-run

Uma execução real exige um manifesto local de preços, por exemplo workspace/benchmarks/prices.local.json, com este formato:

    {
      "schema_version": 1,
      "quotes": {
        "gemini": {
          "provider": "gemini",
          "model": "gemini-3.8-flash",
          "currency": "BRL",
          "estimated_cost_brl_per_call": 0.0,
          "source": "URL oficial ou evidência de quota da conta",
          "verified_at": "2026-12-17T00:00:00Z",
          "valid_until": "2026-12-18T00:00:00Z",
          "zero_cost_basis": "Evidência explícita e verificável da quota sem cobrança",
          "review": {
            "documentation_source": "https://URL-oficial-da-documentacao",
            "api_source": "https://URL-oficial-da-api",
            "model_license_source": "https://URL-da-licenca-do-modelo",
            "privacy_policy_source": "https://URL-da-politica-de-privacidade",
            "commercial_terms_source": "https://URL-dos-termos-comerciais",
            "data_handling": "Descrição do tratamento, retenção e uso de dados",
            "commercial_use": true,
            "verified_at": "2026-12-17T00:00:00Z",
            "valid_until": "2026-12-18T00:00:00Z"
          }
        }
      }
    }

O exemplo é ilustrativo; não é uma cotação. O arquivo deve conter uma cotação vigente para cada modelo selecionado, com modelo exato e moeda BRL. Custo zero exige justificativa documentada; preço ausente, expirado ou desconhecido bloqueia a execução.

O mesmo manifesto exige revisão vigente de documentação, API, licença do modelo, política de privacidade e termos comerciais. Cada fonte deve ser uma URL HTTPS, com data de verificação e validade. O campo commercial_use registra se o uso comercial é permitido; false não impede uma avaliação experimental apenas com fixtures sintéticas, mas torna o candidato inelegível para promoção comercial.

Para habilitar chamadas, usar explicitamente:

    .venv312-clean\Scripts\python.exe scripts\benchmark_models.py --execute --models gemini --price-file workspace\benchmarks\prices.local.json --max-calls 3 --max-cost-brl 0

O teto padrão é R$ 0. O limite absoluto do harness é 9 chamadas por execução, 3 por modelo, sem retries. O Budget reserva chamada, tokens estimados e custo antes de cada requisição. Se a reserva falhar, a execução para antes da rede. Para qualquer teto positivo, é necessário alterar explicitamente --max-cost-brl; isso não está autorizado pelo orçamento atual do projeto.

## Métricas e rastreabilidade

Cada linha registra:
- versão do dataset, ID da tarefa e SHA-256 do prompt;
- provedor, modelo, parâmetros e limite de saída;
- status, tentativas, retries, latência e erro sanitizado;
- tokens/usage informados pelo provedor;
- custo estimado em BRL e eventual campo de custo informado pelo provedor, sem tratá-lo como fatura reconciliada;
- resultado estrutural automático e saída bruta sintética.

O relatório registra commit, ambiente Python/OS, horários, orçamento consumido, dataset e rubrica. Relatórios ficam em workspace/benchmarks/ e não devem ser commitados.

## Avaliação humana cega (notas de 1 a 5)

- Precisão e limites factuais: 30%.
- Qualidade narrativa PT-BR: 20%.
- Uso de evidências e incerteza: 20%.
- Direção visual híbrida e continuidade: 15%.
- Conformidade estrutural: 10%.
- Latência e disponibilidade: 5%.

A validação automática verifica estrutura, não verdade factual, qualidade editorial, direitos ou adequação ética. Pontuação não aprova modelo automaticamente. Registrar exemplos e justificativa; promoção exige aprovação explícita do owner.
