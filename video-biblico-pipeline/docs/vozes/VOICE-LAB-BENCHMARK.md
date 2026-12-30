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

O hash do texto no benchmark é SHA-256 dos bytes UTF-8 do texto exato, sem separadores. Os sidecars de episódio têm contrato próprio e não devem ser simplesmente renomeados. Para obter procedência revisada, forneça também `<nome>.receipt.json` e `<nome>.origin.json`, e o registro externo aprovado na biblioteca, de acordo com o [contrato de captura](../historico/PR-79-SECOND-ROUND-FIXES.md). O registro de captura deve conter também o `text_sha256` do plano. Ambos ausentes permitem inspecionar a cópia com origem UNKNOWN. Uma evidência parcial ou divergente retorna FAIL. Com `--captures`, a CLI retorna código diferente de zero se alguma captura faltar ou não tiver procedência revisada. Um arquivo ausente é NOT_RUN, configuração ou preço indisponíveis são BLOCKED e divergência de captura é FAIL.

A normalização roda localmente e grava cópias PCM24 mono a 48 kHz, com alvo de -23 LUFS e true peak de -2 dBTP. São aceitas até quatro capturas, uma por provedor, com limites de 30 MB e 45 s por captura e 60 MB e 120 s no conjunto aceito. Capturas com SHA original, SHA normalizado ou ID de captura repetidos são rejeitadas. Os sidecars de saída registram SHA-256 dos originais e das cópias. `benchmark.json` é o relatório comparativo com latência, estimativa, custo efetivo disponível e falhas por provedor. Naturalidade PT-BR, emoção, aderência, limpeza e consistência iniciam sem notas para revisão humana. Use o mesmo volume de escuta e faça revisão cega quando possível. Nenhum vencedor é calculado automaticamente.

## A2.4 — Contextos narrativos

Use `python scripts/vbp.py voice benchmark --case suspense` para planejar o caso. Valores: documentary (padrão legado), suspense, warmth, instruction. Para capturas, use o mesmo caso no planejamento e na comparação, com sidecars e recibos vinculados ao hash exato do texto. Dialogue permanece bloqueado até o contrato por interlocutor. O perfil de voz existente continua fixo; a direção narrativa ainda não é enviada ao provedor. Nenhuma síntese é acionada.
