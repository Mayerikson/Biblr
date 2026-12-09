# Research Query Expansion V1

Expansão lexical determinística, opcional e sem LLM. A busca original é executada primeiro; variantes controladas são consultadas depois; resultados são deduplicados por `evidence_id`. O schema SQLite e o índice FTS5 não são alterados.

Vocabulário inicial: `conservation`/`preservation`, `scroll`/`scrolls`, `bedouin`/`bedouins`. Novas equivalências exigem revisão contra o corpus.

Comandos:

```bat
python scripts\vbp.py research search conservation --match any --expand
python scripts\vbp.py research benchmark --expand
```

O relatório expandido usa `workspace/reports/retrieval-v1-expanded.json`.
