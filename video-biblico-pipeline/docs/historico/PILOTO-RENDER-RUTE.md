# Piloto de render de Rute 1

Compare a troca de uma imagem após a aprovação do roteiro e do storyboard. O Biblr já renderiza por cena. O experimento mede se a edição local do MoneyPrinterTurbo economiza tempo de preparação e render sem perder requisitos editoriais.

## Preparação e limites

- Separe dois trechos curtos de Rute 1, com narração própria e imagens próprias ou licenciadas. Registre créditos e licenças em `licencas.csv`. Revise também a imagem reservada para a segunda execução.
- Prepare um episódio de teste no Biblr com roteiro, storyboard e aprovação humana. Use uma pasta de trabalho isolada, provedores de imagem e narração `externo` e as mesmas dimensões e FPS na comparação. Garanta que o episódio esteja pronto para renderizar antes de começar a cronometrar.
- Limite o piloto a 45 minutos, R$ 0 em APIs e dois renders por ferramenta. Use a mesma narração, ordem de cenas e duração. Registre separadamente o preparo de insumos, inclusive a conversão de imagens em clipes MP4 quando necessária.
- Use apenas a CLI de projetos locais do MoneyPrinterTurbo, com ferramentas disponíveis na máquina. Mantenha as mídias e os resultados em pastas locais fora do Git.

## Execução no Biblr

Abra o CMD na pasta `video-biblico-pipeline`. Crie a configuração local copiando `config\pipeline.example.toml` para `config\piloto-rute.toml` e ajuste `geral.workspace` para uma pasta isolada. Não versione `config\piloto-rute.toml`, pois ela é específica da máquina. No exemplo, `RUTE01` é o ID do episódio de teste.

```cmd
python scripts\vbp.py --config config\piloto-rute.toml doctor
python scripts\vbp.py --config config\piloto-rute.toml run -e RUTE01 --until RENDER --fake-llm
```

Confirme no resumo que roteiro e storyboard foram reaproveitados, que **APROVACAO** e **RENDER** passaram e que `llm_calls` foi zero. O provedor fake elimina chamadas externas se houver uma entrada inesperada. Se roteiro ou storyboard forem refeitos, encerre o ensaio e confira o episódio e a configuração antes de prosseguir. O teste para em **RENDER**.

Guarde a saída da primeira execução e troque só a imagem de uma cena. Use o mesmo nome-base e mantenha um único arquivo para a cena. Rode o mesmo comando de novo. Para um episódio com duas cenas, o resultado esperado no segundo render é **1 clipe renderizado e 1 reaproveitado**. A montagem final e as legendas são geradas novamente.

Em `run_summary.json`, anote o `run_id`, o `status` de `RENDER`, `duration_ms`, `clipes_renderizados` e `clipes_reaproveitados`. Os totais também ficam em `video.mp4.explain.json`. Copie o explain da primeira execução antes de rodar a segunda, pois ele é regravado. Preserve também os dois MP4 em pastas locais quando quiser revisar visualmente a diferença.

## Execução no MoneyPrinterTurbo

Use a referência da [CLI de projetos locais](https://github.com/harry0703/MoneyPrinterTurbo/blob/main/docs/video-projects.md). Abra o CMD na raiz de uma cópia dessa ferramenta e prepare `rute.json` com os clipes, os arquivos de áudio e IDs estáveis por cena.

```cmd
python -m app.services.video_project --project storage\projects\rute revise rute.json
python -m app.services.video_project --project storage\projects\rute plan
python -m app.services.video_project --project storage\projects\rute render
python -m app.services.video_project --project storage\projects\rute status
```

Anote o ID da revisão e o resultado de `status`. Troque a mídia da mesma cena alterada no Biblr e repita os comandos. A CLI registra revisões e artefatos que pôde reutilizar. Confira os tempos ao redor do comando `render` e registre a preparação e o acabamento manual. A CLI local tem um escopo diferente do render do Biblr, então inclua o tempo de aplicar legendas ou créditos quando necessário para obter um vídeo comparável.

## Critério de decisão

| Ferramenta e rodada | Run ou revisão | Preparo e acabamento | Render | Clipes novos / reaproveitados | Áudio, legendas, créditos e evidência |
| --- | --- | --- | --- | --- | --- |
| Biblr 1 | | | | | |
| Biblr 2 | | | | | |
| MoneyPrinterTurbo 1 | | | | | |
| MoneyPrinterTurbo 2 | | | | | |

Considere a ferramenta externa se houver ganho no tempo total da troca de cena e o MP4 preservado atender aos critérios editoriais. Se faltar mídia, houver falha ou o tempo acabar, anote o motivo e o próximo passo. Estado atual do comparativo com material real **NOT_RUN**.
