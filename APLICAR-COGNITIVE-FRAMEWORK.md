# Como adicionar o Cognitive Framework ao Biblr

Este pacote contém documentação para adicionar ao repositório, sem sobrescrever os documentos agênticos existentes.

## Conteúdo

Copiar os sete arquivos `.md` deste pacote para:

`video-biblico-pipeline/docs/`

Arquivos:
- `COGNITIVE-FRAMEWORK.md`
- `COGNITIVE-TASK-CONTRACTS.md`
- `COGNITIVE-EVALUATION.md`
- `COGNITIVE-GOVERNANCE.md`
- `COGNITIVE-DECISIONS.md`
- `ROADMAP-MVP-COGNITIVE-REVISION.md`
- `COGNITIVE-IMPLEMENTATION-HANDOFF.md`

## Comandos no Windows CMD

Na raiz do repositório:

```bat
git status
git switch main
git pull --ff-only origin main
git switch -c docs/biblr-cognitive-framework
```

Extraia o ZIP na raiz do repositório, preservando a estrutura de pastas. Depois:

```bat
git status --short
git add video-biblico-pipeline/docs/COGNITIVE-FRAMEWORK.md video-biblico-pipeline/docs/COGNITIVE-TASK-CONTRACTS.md video-biblico-pipeline/docs/COGNITIVE-EVALUATION.md video-biblico-pipeline/docs/COGNITIVE-GOVERNANCE.md video-biblico-pipeline/docs/COGNITIVE-DECISIONS.md video-biblico-pipeline/docs/ROADMAP-MVP-COGNITIVE-REVISION.md video-biblico-pipeline/docs/COGNITIVE-IMPLEMENTATION-HANDOFF.md
git diff --cached --check
git diff --cached --stat
git commit -m "Add Bloom-based cognitive framework for agents"
git push -u origin docs/biblr-cognitive-framework
```

Abra o Pull Request gerado pelo GitHub e aguarde o CI. Faça merge somente após conferir os arquivos e os checks.

## Importante

- O pacote não altera código executável.
- Não substitui os documentos `AGENTIC-*` já existentes.
- Não afirma que o framework já foi implementado.
- Não contém credenciais.
