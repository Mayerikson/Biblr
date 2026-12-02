# Renderers externos

O Biblr usa FFmpeg como renderer padrão. Outros motores são integrados por plugins Python, sem alterar o núcleo.

## Contrato API 1

Implemente uma classe com:

- `plugin_id`: mesmo ID do entry point;
- `api_version = "1"`;
- `version`: versão semântica do adaptador;
- `validate(request) -> list[str]`;
- `estimate(request) -> dict`;
- `render(request) -> dict` com `video` apontando para um arquivo final;
- `probe(output_path) -> dict` com `valid: true` somente após validar o artefato.

`request` é `RenderRequest`, com `board`, `episode_dir`, `config` e `run_id`. O arquivo final deve estar dentro de `episode_dir`. O pipeline rejeita caminhos externos à pasta do episódio.

## Registrar o plugin

No `pyproject.toml` da distribuição do plugin:

```toml
[project.entry-points."vbp.renderers"]
threejs = "biblr_threejs:ThreeJSRenderer"
```

Instale o pacote no mesmo ambiente Python do Biblr. Depois, adicione ao `config/pipeline.toml` local:

```toml
[render]
engine = "threejs"
allowed_plugins = ["threejs"]
```

Verifique com `python scripts/vbp.py renderers` e `python scripts/vbp.py doctor`. A primeira execução deve ser feita em cópia de workspace, em DRY_RUN e sem publicação.

## Segurança

Entry points Python executam código no mesmo processo e com as permissões do usuário. A allowlist evita carregamento acidental, mas não é sandbox. Instale apenas plugins revisados. Para plugins de terceiros não confiáveis, use processo/contêiner separado, permissões mínimas, diretório de saída isolado e timeout externo.

## Alvos de integração

| Engine | Estado | Próximo trabalho específico |
|---|---|---|
| FFmpeg | Incluído e padrão | Mantido como caminho de referência |
| Three.js | Não instalado | Adaptador que consome storyboard e assets e renderiza cenas via Chromium/WebGL; exige validação de fontes, codec e memória |
| HyperFrames | Não instalado | Adaptador dedicado após verificar API/versão do framework e exportação determinística |
| Blender | Não instalado | Adaptador via `blender -b` com cena-template, assets empacotados e render por CLI |

Não selecione engines acima até que o pacote de plugin esteja implementado, instalado e aprovado nos testes de compatibilidade.
