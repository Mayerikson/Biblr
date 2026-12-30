# Editorial Intelligence — corpus scaffold

Status: **SCAFFOLD_PENDING_OWNER_REVIEW**.

`editorial_corpus.v1.json` contains three deterministic synthetic fixtures:
positive-path, non-compensatory negative gate, and ambiguous/unassessed gate.

Important boundaries:

- These are contract fixtures, not examples of good or bad documentary writing.
- The case-type names are proposed test scenarios, not gold labels.
- No sample has been approved by the owner.
- The corpus must not be used for model training, model ranking, editorial claims, or publication decisions.
- Replace or confirm each sample with owner-reviewed DSS001 excerpts and documented rationale before promoting the corpus to a reference evaluation set.
- Factuality, ethics, and rights remain independent gates; editorial scores cannot compensate for a flagged or unassessed gate.

Run offline with:

```cmd
python -m pytest tests/test_editorial_corpus.py -q
```


## Próxima etapa de governança

A promoção do scaffold para corpus de referência continua bloqueada até que o owner revise individualmente cada amostra, confirme ou substitua o trecho, registre a justificativa e defina o rótulo de referência. O relatório técnico pode ser executado antes disso apenas como teste de contrato; não pode ser usado para comparar ou selecionar modelos.
