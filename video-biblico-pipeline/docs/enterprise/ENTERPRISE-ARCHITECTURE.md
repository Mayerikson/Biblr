# Biblr — Arquitetura Empresarial

**Versão:** 1.0 | **Status:** proposta arquitetural | **Data:** 2026-12-03

## Decisões estratégicas
- Ambição: empresa digital com departamentos.
- Autonomia: supervisionada.
- Prioridade: infraestrutura e confiabilidade.
- Infraestrutura: híbrida, local + cloud.
- Proprietário: autoridade final sobre estratégia e ações de alto impacto.

## Princípios
1. Preservar o pipeline audiovisual existente.
2. Não reescrever módulos funcionais sem justificativa, testes e plano de migração.
3. Separar arquitetura-alvo de funcionalidades implementadas.
4. Aplicar privilégio mínimo e segregação de funções.
5. Registrar identidade, versão, permissões, custo, resultado e auditoria de cada agente.
6. Falhas externas não devem corromper estado ou dados locais.
7. Evoluir para serviços distribuídos somente quando houver necessidade demonstrada.
8. Skills e dependências passam por avaliação de origem, licença, segurança e compatibilidade.
9. Toda mudança passa por branch, CI, revisão e PR.

## Camadas
1. **Command Center:** painel, tarefas, aprovações, indicadores e auditoria.
2. **Executive Orchestrator:** coordenação, delegação, políticas e escalonamento.
3. **Departamentos:** engenharia, SRE/segurança, finanças, contabilidade, jurídico, RH, marketing, vendas, atendimento, BI, inovação e produção.
4. **Agent Runtime:** ciclo de vida, ferramentas, filas, memória operacional, limites, cancelamento e auditoria.
5. **Domínios:** pipeline audiovisual existente e novos domínios empresariais por contratos versionados.
6. **Infraestrutura:** processamento local e serviços cloud seletivos.

## Reutilização obrigatória
Auditar e reutilizar antes de criar alternativas:
- `vbp/obs.py`: observabilidade.
- `vbp/budget.py`: orçamento e limites.
- `vbp/asset_registry.py` e `vbp/assets.py`: procedência de mídia.
- `vbp/compliance.py`: conformidade.
- `vbp/approval.py`: aprovação humana.
- `vbp/evidence.py`: evidências.
- `vbp/state.py`: persistência.

Não criar observabilidade, orçamento, aprovação ou registro de assets paralelos sem ADR.

## Stack
- Python: núcleo, pipeline e agentes.
- TypeScript: futura interface web e API.
- Rust: somente para gargalos demonstrados por profiling/benchmark.
- SQLite: persistência local atual enquanto atender aos requisitos.
- PostgreSQL: opção futura se concorrência multiusuário justificar migração.
- FFmpeg: processamento audiovisual.
- GitHub Actions: CI.

Não compartilhar um arquivo SQLite por sincronização de arquivos para escrita concorrente remota.

## Decisões que exigem ADR
Banco multiusuário, execução remota, broker, framework de agentes, identidade, Kubernetes/microserviços, Rust, modelos externos com dados confidenciais e publicação automatizada.

## Fora do escopo inicial
Autonomia irrestrita, auto-merge, pagamentos por agentes, instalação automática de skills em produção e migração geral para microserviços.
