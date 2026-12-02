# Biblr 0.3.0

Pipeline local-first para produzir vídeos educativos de narrativas bíblicas, com revisão humana, orçamento limitado, observabilidade e engines de renderização extensíveis.

[Documentação e comandos](video-biblico-pipeline/README.md)

## Estado desta versão

- FFmpeg continua sendo o renderer padrão e o caminho de referência.
- A API 1 permite plugins externos via entry points Python e allowlist explícita.
- A etapa de renderização faz preflight e valida o MP4 final por probe antes de marcar PASS.
- Three.js, HyperFrames e Blender estão documentados como destinos de adaptadores; não estão instalados nesta distribuição.
- Publicação continua em DRY_RUN por padrão, com aprovação humana e compliance para LIVE.

## Rodar no Windows CMD

```cmd
cd video-biblico-pipeline
python -m pip install -e ".[dev]"
python scripts\vbp.py doctor
python scripts\vbp.py renderers
python scripts\vbp.py demo
```

Leia `video-biblico-pipeline/AGENTS.md` e `video-biblico-pipeline/HANDOFF.md` antes de alterar o projeto. Plugins Python executam código com as permissões do usuário; instale somente adaptadores revisados.
