# Contratos de dados — Biblr

**Versão do evento:** `biblr.event.v1`.

Um contrato documenta o acordo entre produtor e consumidor: campos, tipos,
obrigatoriedade, qualidade, versão e responsabilidade. O pipeline valida o
envelope dos eventos antes de gravá-los em JSONL/SQLite.

## Envelope de evento

Obrigatórios: `schema_version`, `event_id`, `ts` (ISO-8601), `run_id`, `mode`
(`DRY_RUN` ou `LIVE`) e `event`. `status`, quando presente, usa o vocabulário
canônico `PASS`, `FAIL`, `BLOCKED`, `SKIPPED`, `NOT_RUN` ou `NOT_APPLICABLE`.
O evento completo tem limite de 64 KiB.

Não enviar para eventos: chaves, tokens, prompts integrais, roteiros, transcrições
ou payloads pessoais. Guardar conteúdo em artefatos de workspace com acesso e
retenção adequados; eventos devem apontar para evidências por caminho/hash.

## Mudanças de contrato

1. Alterar `schema_version` quando houver mudança incompatível.
2. Documentar produtor, consumidor, campos e regra de migração.
3. Validar payloads novos antes de persistir.
4. Manter testes de compatibilidade e fixtures antigas quando houver migração.
5. Eventos inválidos são rejeitados; não devem seguir silenciosamente.

## Referências

O contrato de trilha de execução do Kit está em `docs/TRACE-CONTRACT.md`.


## Procedência de ativos

O contrato `biblr.asset-provenance.v1` registra caminho, tipo, hash SHA-256,
origem, criador, licença/termos, evidência, status de direitos, provedor e modelo
quando gerado. O `asset_registry` valida o arquivo no disco e bloqueia aprovação
quando o hash mudou ou os direitos continuam não confirmados.
