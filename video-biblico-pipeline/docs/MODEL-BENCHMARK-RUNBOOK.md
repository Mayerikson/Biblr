# Benchmark de modelos — Biblr

## Escopo
Comparação isolada com fixtures sintéticas. Não lê nem envia artefatos privados do DSS001, não altera a cadeia de provedores e não promove modelos automaticamente.

Modelo principal candidato: Gemini Developer API, gemini-3.8-flash.
Comparadores: google/gemma-4-31b-it:free e nvidia/nemotron-3-ultra-550b-a55b:free via OpenRouter. IDs e disponibilidade gratuita devem ser verificados na data de execução.

## Credenciais locais
No arquivo .env (nunca commitar):
- GEMINI_API_KEY para Gemini.
- OPENROUTER_API_KEY somente para os comparadores.

O nível gratuito do Gemini é sujeito a quotas. A documentação informa que conteúdo no nível gratuito pode ser usado para melhorar produtos Google. Use somente fixtures não confidenciais.

## CMD — raiz video-biblico-pipeline
    .venv312-clean\Scripts\python.exe -m pytest tests\test_model_benchmark.py -v
    .venv312-clean\Scripts\python.exe scripts\benchmark_models.py --dry-run
    .venv312-clean\Scripts\python.exe scripts\benchmark_models.py --models gemini
    .venv312-clean\Scripts\python.exe scripts\benchmark_models.py --models gemini,gemma,nemotron

A primeira chamada real executa apenas 3 solicitações Gemini. A comparação completa usa até 9 chamadas. Credencial ausente marca o modelo como SKIPPED. Não há fallback silencioso.

## Métricas automáticas
JSON válido, campos exigidos, IDs de evidência permitidos, quantidade/tipo de cenas, latência, falhas e usage retornado pelo provedor.

## Avaliação humana cega (notas de 1 a 5)
- Precisão e limites factuais: 30%.
- Qualidade narrativa PT-BR: 20%.
- Uso de evidências e incerteza: 20%.
- Direção visual hybrid e continuidade: 15%.
- Conformidade estrutural: 10%.
- Latência e disponibilidade: 5%.

Pontuação não aprova modelo automaticamente. Registrar exemplos e justificativa; promoção exige aprovação explícita do owner.

Relatórios ficam em workspace/benchmarks e não devem ser commitados. O arquivo contém respostas dos modelos; revise antes de compartilhar.
