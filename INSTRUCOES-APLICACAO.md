# Instruções para aplicar o pacote Biblr

Este pacote contém somente documentação. Não altera código,
dependências, banco, configuração ou credenciais.

## Arquivos

-   `video-biblico-pipeline/docs/AGENTIC-ARCHITECTURE-STRATEGIC-EXTENSION.md`
-   `video-biblico-pipeline/docs/ROADMAP-MVP-STRATEGIC-REVISION.md`
-   `video-biblico-pipeline/docs/AGENTIC-STRATEGIC-CONTRACTS.md`
-   `video-biblico-pipeline/docs/OPERATING-DECISIONS-2026-12-02.md`
-   `BIBLR_AI_HANDOFF-ADDENDUM.md`

O addendum deve ser incorporado ao handoff existente ou mantido ao lado
dele e referenciado. Não substitua o `BIBLR_AI_HANDOFF.md` original.

## Aplicação no Windows CMD

Confirme primeiro que não há alterações locais a preservar:

``` cmd
cd /d "%USERPROFILE%\Desktop\Biblr"
git status --short
```

Se a working tree estiver limpa:

``` cmd
git switch main
git pull --ff-only origin main
git switch -c docs/biblr-strategic-evolution
```

Extraia o ZIP na raiz:

``` cmd
powershell -NoProfile -Command "Expand-Archive -LiteralPath '%USERPROFILE%\Downloads\Biblr-Evolucao-Estrategica-v1.0.zip' -DestinationPath '%USERPROFILE%\Desktop\Biblr' -Force"
```

Confira os arquivos:

``` cmd
git status --short
git diff --check
```

Adicione:

``` cmd
git add BIBLR_AI_HANDOFF-ADDENDUM.md video-biblico-pipeline\docs\AGENTIC-ARCHITECTURE-STRATEGIC-EXTENSION.md video-biblico-pipeline\docs\ROADMAP-MVP-STRATEGIC-REVISION.md video-biblico-pipeline\docs\AGENTIC-STRATEGIC-CONTRACTS.md video-biblico-pipeline\docs\OPERATING-DECISIONS-2026-12-02.md
```

Valide:

``` cmd
git diff --cached --check
git diff --cached --stat
git status --short
```

Após revisar o diff:

``` cmd
git commit -m "Document Biblr strategic agentic evolution"
git push -u origin docs/biblr-strategic-evolution
```

Depois abra um Pull Request para `main`. Não faça merge sem revisar o
diff e o CI.

**Nota:** este pacote não altera o GitHub. O usuário precisa aplicar e
enviar os documentos, ou conectar a integração GitHub para uma
atualização direta posterior.
