# Alert Intelligence V1

## Objetivo

Monitorar feeds RSS/Atom fornecidos pelo operador como sinais editoriais, usando o SQLite e o Research Store existentes. Um alerta não é uma fonte verificada e não gera episódio ou roteiro automaticamente.

## Google Alerts

Quando disponível na conta, o operador configura o alerta em google.com/alerts, abre Show options, seleciona Deliver to → RSS feed e copia a URL do ícone RSS. O Biblr recebe essa URL manualmente; não usa API privada nem tenta descobrir URLs de alertas.

A URL pode conter identificadores privados. Ela fica no SQLite local, não aparece em listagens ou mensagens de erro e não deve ser publicada em issues/logs.

## Contrato

- RSS 2.0 e Atom, XML até 1 MB e até 500 entradas.
- HTTP(S) somente; SafeWebFetcher aplica validação SSRF/DNS/IP, redirects, timeout e tamanho.
- DTD e entidades XML são recusados.
- Deduplicação por feed e GUID/ID/URL.
- Execuções, entradas e importações são append-only.
- Coleta registra apenas metadados do sinal; não baixa artigos automaticamente.
- Importação de uma entrada é explícita, captura a página com Research Intelligence e mantém a fonte UNVERIFIED.
- Revisão humana de fonte/claims continua obrigatória.
- Sem LLM, serviço pago, publicação ou agendamento automático.

## CLI

```bat
python scripts/vbp.py alerts add --url "https://www.google.com/alerts/feeds/..." --label "DSS001 / Qumran"
python scripts/vbp.py alerts list
python scripts/vbp.py alerts collect --feed-id FEED_ID --confirm-network
python scripts/vbp.py alerts entries --feed-id FEED_ID
python scripts/vbp.py alerts import --entry-id ENTRY_ID --confirm-network
```

