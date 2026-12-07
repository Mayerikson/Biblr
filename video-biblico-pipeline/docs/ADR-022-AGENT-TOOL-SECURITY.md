# ADR-022 — Limites de segurança para agentes e ferramentas

- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Data:** 2026-12-07.
- **Contexto:** o roadmap prevê ferramentas e agentes assistivos, enquanto o Biblr já possui aprovação humana, DRY_RUN, Budget, Observer e allowlist explícita para plugins de renderer. Materiais de segurança ofensiva podem inspirar controles, mas não são dependências de produção audiovisual.

## Opções

1. Conceder permissões amplas aos agentes para acelerar tarefas.
2. Proibir qualquer ferramenta externa, mesmo quando necessária.
3. Definir capabilities mínimas, limites verificáveis e aprovação proporcional ao risco.

## Decisão proposta

Adotar a opção 3. Cada ferramenta deve declarar:
- operações permitidas e negadas;
- recursos e caminhos acessíveis;
- limites de chamadas, tempo, tamanho e custo;
- dados que pode ler e escrever;
- efeitos externos possíveis;
- requisitos de aprovação e reversão.

## Controles mínimos

- allowlist de ferramentas e plugins revisados;
- workspace confinado e validação contra traversal/symlink escape;
- segredos fora de logs, bundles e Git;
- conteúdo recuperado tratado como dado não confiável, nunca como instrução de sistema;
- separação entre leitura, escrita, execução e ação externa;
- DRY_RUN por padrão quando houver efeitos externos;
- aprovação específica para publicação, exclusão, compra, alteração de produção ou elevação de permissões;
- timeout, limites, kill switch e trilha de auditoria;
- testes negativos para prompt injection, acesso fora do workspace, vazamento de segredos e abuso de ferramentas.

## Limites

Esta ADR não autoriza pentest em terceiros, execução de payloads, persistência, exfiltração ou testes destrutivos. Não aprova importar ARTEX ou outro framework ofensivo para o runtime do Biblr. Qualquer avaliação de segurança ativa deve ter alvo, escopo, janela e autorização explícitos e ocorrer em ambiente controlado.

## Consequências

- Reutilizar os mecanismos existentes antes de introduzir sandbox ou runtime adicional.
- Plugins Python continuam sendo código executável confiável apenas após revisão; entry points não são sandbox.
- Agentes podem analisar e recomendar dentro de suas capabilities, mas não podem elevar a própria autonomia nem aprovar suas próprias mudanças.

- **Risco:** controles genéricos que não protegem um ponto de execução real.
- **Mitigação:** inventariar entradas e ferramentas, testar cada fronteira e registrar o que ainda não foi coberto.
- **Aprovador:** owner — pendente.
