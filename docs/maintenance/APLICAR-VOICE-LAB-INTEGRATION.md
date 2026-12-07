# Aplicar integração do Voice Lab ao pipeline

## Escopo

Esta entrega liga o provedor ElevenLabs ao estágio `NARRACAO` por meio de um perfil Voice Lab previamente gerado, auditado e selecionado. Não executa chamadas externas durante a instalação e não habilita publicação real.

## Arquivos incluídos

- `video-biblico-pipeline/vbp/voices.py`
- `video-biblico-pipeline/vbp/media.py`
- `video-biblico-pipeline/vbp/pipeline.py`
- `video-biblico-pipeline/vbp/cli.py`
- `video-biblico-pipeline/config/pipeline.example.toml`
- `video-biblico-pipeline/config/voices.example.toml`
- `video-biblico-pipeline/tests/test_voice_pipeline_integration.py`
- `video-biblico-pipeline/docs/VOICE-LAB.md`
- `video-biblico-pipeline/CHANGELOG.md`
- `video-biblico-pipeline/HANDOFF.md`

## Segurança e custos

- `--tts-live` autoriza TTS pago e é independente de `--live` (publicação).
- O perfil precisa ter amostra, auditoria, seleção e evidência de direitos/licença.
- Alterar o `voice_id` invalida a auditoria, a referência e a seleção anteriores.
- O sistema confere teto estimado e limite de chamadas antes da primeira requisição.
- Custo salvo no sidecar é estimado, não confirmação de cobrança.
- Nenhuma chave é armazenada em TOML, JSON, sidecar ou Git.
- Gemini e Fish Audio continuam disponíveis para amostras no Voice Lab, mas a integração do estágio de produção desta entrega é apenas ElevenLabs.

## Aplicação no Windows

1. Sincronize `main` e crie uma branch:

   ```cmd
   cd /d "%USERPROFILE%\Desktop\Biblr"
   git switch main
   git pull --ff-only origin main
   git switch -c feat/elevenlabs-voice-pipeline
   ```

2. Extraia o ZIP na raiz `Desktop\Biblr`, preservando os caminhos e permitindo sobrescrever os arquivos listados.
3. Execute:

   ```cmd
   cd /d "%USERPROFILE%\Desktop\Biblr\video-biblico-pipeline"
   .venv\Scripts\python.exe -m pytest -o addopts='' -q
   .venv\Scripts\python.exe -m compileall -q vbp scripts tests
   .venv\Scripts\python.exe scripts\vbp.py run --help
   ```

4. Confira `git diff --check` e `git status --short` na raiz. Não faça commit se houver falha.
5. Após testes aprovados, faça commit e push da branch e abra PR para `main`.

## Preparar a voz (sem publicar)

1. Copie `config/voices.example.toml` para `config/voices.toml`.
2. Em `[providers.elevenlabs]`, habilite `enabled = true` e confirme modelo, formato e preço estimado.
3. Configure `ELEVENLABS_API_KEY` em `video-biblico-pipeline/.env` (não compartilhe nem comite esse arquivo).
4. Gere a biblioteca: `python scripts/vbp.py voice init`.
5. Vincule o voice ID: `python scripts/vbp.py voice bind --profile m-documentario-45 --provider elevenlabs --voice-id SEU_VOICE_ID`.
6. Gere uma amostra pequena: `python scripts/vbp.py voice generate --profile m-documentario-45 --providers elevenlabs --max-cost-usd 0.25 --live`.
7. Escute, registre a avaliação e selecione com evidência de direitos usando os comandos `voice score` e `voice select` documentados em `docs/VOICE-LAB.md`.
8. Configure em `config/pipeline.toml`: `narracao.provedor = "elevenlabs"`, `voice_profile = "m-documentario-45"`, `max_cost_usd` e `max_calls`.

## Execução controlada

- Primeiro execute o episódio sem `--tts-live`. O pipeline calcula chamadas e custo e bloqueia antes de gastar.
- Revise a estimativa e o perfil selecionado.
- Só então execute com `--tts-live` para autorizar TTS pago. Não adicione `--live` a menos que também pretenda autorizar a etapa de publicação e tenha concluído os gates de compliance.
- Após a primeira geração, ouça o áudio e reconcilie o consumo no painel ElevenLabs. Só então aumente o teto ou o número de episódios.

## Limites desta entrega

A suíte automatizada usa respostas TTS simuladas; nenhuma chamada paga real foi feita. A primeira geração real e a homologação de qualidade continuam pendentes do owner.
