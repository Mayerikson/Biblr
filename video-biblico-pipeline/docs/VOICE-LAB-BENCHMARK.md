# Benchmark offline do Voice Lab

O comando usa uma frase fixa em português brasileiro, o perfil independente `m-documentario-45` e uma voz explicitamente vinculada por provedor. A saída sem capturas lista texto e hash, configurações e estimativas disponíveis, com execução NOT_RUN. Nenhuma síntese ou autenticação externa é acionada.

```text
python scripts/vbp.py voice benchmark
python scripts/vbp.py voice benchmark --captures ./capturas-autorizadas --output ./comparacao-01
```

Use um destino novo fora da biblioteca e das capturas. A segunda opção aceita `gemini.wav`, `elevenlabs.mp3`, `fish.mp3` e `google_cloud.wav`, cada um acompanhado de `<nome>.json`. Para cada captura registre:

- `provider`, `model`, `voice`, `language_code` igual a `pt-BR`, `text_sha256` do plano e `audio_sha256` do original.
- `configuration` igual ao objeto informado no plano, incluindo o formato e a velocidade quando aplicável.
- `model_version` se conhecida, `latency_ms` medida na captura e `effective_cost_usd` só se confirmado. Use `null` quando não houver evidência.

O hash do texto no benchmark é SHA-256 dos bytes UTF-8 do texto exato, sem separadores. Os sidecars de episódio têm contrato próprio e não devem ser simplesmente renomeados. Guarde junto das capturas o registro humano de origem e autorização. Um arquivo ausente é NOT_RUN, configuração ou preço indisponíveis são BLOCKED e divergência de captura é FAIL.

A normalização roda localmente, sem rede, e grava apenas cópias PCM24 mono a 48 kHz. Os sidecars de saída registram SHA-256 dos originais e das cópias. `benchmark.json` é o relatório comparativo com latência, estimativa, custo efetivo disponível e falhas por provedor. Naturalidade PT-BR, emoção, aderência, limpeza e consistência iniciam sem notas para revisão humana. Use o mesmo volume de escuta e faça revisão cega quando possível. Nenhum vencedor é calculado automaticamente.
