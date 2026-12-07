# Migração segura do Biblr para a estrutura limpa 0.3.0

Este pacote foi preparado para ser extraído sobre um clone do repositório `Mayerikson/Biblr`.

## O que foi consolidado

- `Read.md` passa a ser `README.md`, reconhecido como página inicial pelo GitHub.
- Removido o arquivo `video-biblico-pipeline.zip` redundante.
- Removido o snapshot antigo `Biblr-Piloto-Render-Rute/` de dentro do pipeline.
- Preservado o único documento exclusivo do snapshot em `video-biblico-pipeline/docs/PILOTO-RENDER-RUTE.md`.
- Mantida a árvore de aplicação `video-biblico-pipeline/` na raiz, compatível com o workflow do GitHub Actions.
- Atualizado o README interno para a versão 0.3.0 e os 75 testes.
- Incluída regra para ignorar `config/piloto-rute.toml`, que é uma configuração local do piloto.

## Segurança: use uma branch, não sobrescreva main diretamente

Na raiz do clone:

```cmd
git status --short
```

Se houver alterações locais não commitadas, faça backup/commit antes de continuar. Depois:

```cmd
git switch -c cleanup-biblr-0.3.0
git tag backup-before-cleanup-2026-12-02
```

Extraia o conteúdo deste ZIP na raiz do clone, permitindo substituir os arquivos existentes. Em seguida, execute `APLICAR-LIMPEZA.bat` a partir da raiz do clone. O script confere a presença de `.git` e pede confirmação antes de remover somente as três duplicatas conhecidas.

## Validar antes de publicar

```cmd
cd video-biblico-pipeline
python -m pip install -e ".[dev]"
python -m pytest -q
python scripts\vbp.py renderers
python scripts\vbp.py demo
cd ..
git status --short
git diff --check
```

Resultado esperado dos testes nesta preparação: `75 passed`. A demo deve parar primeiro no gate humano e concluir na segunda execução após a aprovação de demonstração.

## Publicar

Revise `git status` e `git diff` antes de adicionar arquivos:

```cmd
git add -A
git commit -m "Clean repository structure and update Biblr to 0.3.0"
git push -u origin cleanup-biblr-0.3.0
```

Abra um Pull Request para `main`. Só faça merge depois que o GitHub Actions passar e você revisar a árvore final.

## O que não foi feito

- Nenhum commit ou push foi executado.
- Nenhum arquivo foi alterado diretamente no GitHub.
- Nenhum plugin externo foi instalado.
- O piloto Rute 1 continua marcado como `NOT_RUN`; o documento preservado é um plano de teste, não evidência de que o comparativo foi executado.
