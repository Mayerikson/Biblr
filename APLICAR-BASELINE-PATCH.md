# Aplicar o primeiro ciclo da auditoria Biblr

Este pacote contém somente os arquivos alterados/adicionados pelo baseline e pela correção de configuração. Ele não substitui o repositório inteiro e não contém `.git`, credenciais, `.env` ou workspace gerado.

## Antes de começar

Use o CMD. Não continue se `git status --short` mostrar alterações que você ainda não salvou.

```cmd
cd /d "%USERPROFILE%\Desktop\Biblr"
git status --short
git switch main
git pull --ff-only origin main
git switch -c fix/biblr-baseline-config
```

## Extrair os arquivos

Salve `Biblr-Baseline-First-Cycle.zip` em Downloads e execute:

```cmd
powershell -NoProfile -Command "Expand-Archive -LiteralPath '%USERPROFILE%\Downloads\Biblr-Baseline-First-Cycle.zip' -DestinationPath '%USERPROFILE%\Desktop\Biblr' -Force"
```

## Conferir antes do commit

```cmd
git status --short
git diff --check
```

Adicione somente os arquivos deste pacote:

```cmd
git add APLICAR-BASELINE-PATCH.md README.md BIBLR_AI_HANDOFF.md BIBLR_AI_HANDOFF-ADDENDUM.md video-biblico-pipeline/README.md video-biblico-pipeline/CHANGELOG.md video-biblico-pipeline/HANDOFF.md video-biblico-pipeline/config/pipeline.example.toml video-biblico-pipeline/vbp/config.py video-biblico-pipeline/vbp/script.py video-biblico-pipeline/tests/test_config.py video-biblico-pipeline/docs/BASELINE-TECHNICO.md video-biblico-pipeline/docs/MVP-IMPLEMENTATION-PLAN.md video-biblico-pipeline/docs/ANTARES-INTEGRATION-ASSESSMENT.md
```

```cmd
git diff --cached --check
git diff --cached --stat
```

Execute os testes no seu ambiente Windows antes do commit:

```cmd
cd /d "%USERPROFILE%\Desktop\Biblr\video-biblico-pipeline"
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\vbp.py demo
```

Volte à raiz e faça o commit/push:

```cmd
cd /d "%USERPROFILE%\Desktop\Biblr"
git commit -m "Fix video timing configuration and document MVP baseline"
git push -u origin fix/biblr-baseline-config
```

Depois abra o Pull Request gerado pelo GitHub e confira os arquivos antes de fazer merge.

## O que este ciclo muda

- Corrige a localização das configurações de duração, ritmo de fala e palavras por cena.
- Mantém compatibilidade com TOMLs antigos que ainda definem esses campos em `[render]`.
- Adiciona três testes de regressão.
- Registra o baseline técnico, os limites da demo e o plano de execução do MVP.
- Corrige estados históricos desatualizados nos documentos de continuidade e na avaliação Antares.

O pacote não instala Antares, não chama APIs pagas, não publica vídeos e não altera credenciais.
