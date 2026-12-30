# Auditoria baseline — ZIP Biblr recebido em 02/12/2026

## Escopo
Verificação não destrutiva da cópia `video-biblico-pipeline` presente na raiz do ZIP. Nenhum provedor externo foi chamado e nenhum código de produção foi alterado.

## Resultados medidos

| Verificação | Resultado | Evidência |
|---|---|---|
| Testes automatizados | PASS | `python -m pytest -q` — 85 passed |
| Python | PASS | 3.13.5 |
| FFmpeg | PASS | `/usr/bin/ffmpeg` |
| FFprobe | PASS | `/usr/bin/ffprobe` |
| Pillow | PASS | disponível no ambiente |
| Renderer | PASS | `ffmpeg@builtin-1` |
| Workspace | PASS | diretório gravável criado no workspace da cópia |
| Configuração local | NOT_RUN | usado `config/pipeline.example.toml`; não foi criado config particular |
| LLM local | NOT_RUN | endpoint local não acessível/verificado nesta execução |
| Gemini | BLOCKED | `GEMINI_API_KEY` ausente; não impede os testes offline |
| Demo | PASS | primeira passagem bloqueada no gate humano; segunda passagem da demo aprovada de forma simulada e MP4 renderizado |
| TTS real / imagens externas / OAuth / publicação LIVE | NOT_RUN | nenhuma credencial ou serviço externo utilizado |

## Observações e riscos residuais

1. Os 85 testes validam os contratos e fluxos cobertos por mocks/serviços locais; não equivalem a homologação de APIs externas.
2. A demo usa aprovação simulada apenas no fluxo de demonstração; isso não autoriza publicação real.
3. A presença de adaptadores TTS não comprova qualidade perceptiva nem direitos comerciais de uma voz específica.
4. O ZIP contém uma cópia principal na raiz e material/cópia adicional aninhada em `biblr/Biblr-main/`. A cópia aninhada não foi removida nem mesclada para evitar exclusão de conteúdo sem histórico Git.
5. O repositório foi recebido sem `.git`; não foi possível validar branches, tags, commits remotos ou estado de PR.

## Próxima ação recomendada
Iniciar o marco 0.4.0 no escopo MVP: especificar e implementar pesquisa rastreável, dossiê de fontes, roteiro revisável, storyboard e plano de assets. Manter o gate humano, DRY_RUN, orçamento, observabilidade e sem custos de API até autorização específica.

## Classificação
- Código de produção alterado: não.
- Documentação atualizada: sim (`HANDOFF.md`, `README.md`, `CHANGELOG.md`).
- Revisão independente: `independent: false`.
