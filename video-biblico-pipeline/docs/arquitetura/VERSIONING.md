# Política de versionamento do Biblr

Status: política operacional proposta para revisão do owner.
Data: 2026-12-07.

## 1. Fonte da versão do pacote

Enquanto o projeto não adotar versionamento automatizado, estes registros devem permanecer sincronizados:
- video-biblico-pipeline/VERSION
- [project].version em video-biblico-pipeline/pyproject.toml
- versão apresentada nos READMEs, quando identificada como versão do pacote.

No estado auditado, todos apontam para 0.3.0. Esta política não altera esses valores.

## 2. Semantic Versioning

- MAJOR: mudança incompatível de API, contrato ou comportamento público.
- MINOR: capacidade nova compatível.
- PATCH: correção compatível.
- Pré-releases usam sufixos SemVer explícitos, como 0.4.0-rc.1, e não são releases estáveis.

## 3. Marcos de implementação não são releases

Identificadores como v0.15, v0.15.3, 0.4.0-architecture e nomes de branches identificam ciclos, planos ou linhas de implementação. Não atualizam automaticamente a versão distribuível do pacote.

Documentação, ADR, branch ou implementação parcial não constituem, isoladamente, uma release.

## 4. Critérios mínimos para release

1. Escopo e compatibilidade documentados.
2. Suíte de testes executada no commit candidato.
3. CI verde no commit candidato.
4. Smoke test e demo aplicáveis executados.
5. HANDOFF, CHANGELOG, VERSION, pyproject.toml e READMEs coerentes.
6. Limitações e integrações NOT_RUN declaradas.
7. Aprovação explícita do owner.
8. Tag e GitHub Release somente após os gates anteriores.

## 5. Estado atual auditado

- Versão declarada do pacote: 0.3.0.
- VERSION e pyproject.toml: 0.3.0.
- README raiz e README do pipeline: identificam 0.3.0.
- GitHub Releases: nenhuma release publicada na consulta de 2026-12-07.
- Esta atualização é documental; não cria release, tag nem altera a versão do pacote.

## 6. Regra para alterações futuras

Qualquer mudança de versão deve ocorrer em um único PR que atualize todos os registros acima e inclua justificativa SemVer. Números de roadmap não substituem a versão do pacote.
