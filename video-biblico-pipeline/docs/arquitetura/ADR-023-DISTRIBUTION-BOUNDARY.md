# ADR-023 — Separação entre produção audiovisual e distribuição

- **Status:** Proposto para aprovação do owner
- **Data:** 2026-12-07
- **Decisores:** owner do Biblr
- **Relacionados:** `AGENTIC-ARCHITECTURE.md`, `ROADMAP.md`, `DISTRIBUTION-ARCHITECTURE.md`

## Contexto

O Biblr tem como responsabilidade central produzir um pacote audiovisual verificável: pesquisa, evidências, roteiro, storyboard, mídia, narração, renderização, controle de qualidade e metadados de publicação.

O fluxo operacional de distribuição apresentado pelo owner acrescenta acervo por lotes, calendário de 30 dias, padrões de texto, fila, conectores por plataforma, agendamento, retry e acompanhamento de visualizações.

Misturar essas responsabilidades no mesmo núcleo criaria acoplamento entre produção audiovisual e APIs/interfaces de redes sociais, com ciclos de mudança, credenciais, falhas e homologação distintos.

## Decisão proposta

Manter a distribuição como sistema/camada adjacente ao Biblr, integrada por um contrato versionado de pacote de publicação.

O Biblr:
- produz e valida os artefatos;
- registra origem, hashes, direitos e aprovações editoriais;
- exporta pacote de publicação;
- não assume que exportar significa publicar.

A camada de Distribuição:
- importa o pacote;
- adapta metadados para cada destino;
- agenda e controla jobs;
- exige aprovação humana vinculada ao conteúdo;
- executa adaptadores autorizados;
- registra confirmação, falhas, métricas e auditoria.

Os sistemas não compartilham diretamente seus bancos internos. A integração é explícita, versionada e testável.

## Consequências positivas

- produção audiovisual permanece independente das mudanças das plataformas;
- conectores podem evoluir e falhar sem comprometer o pipeline de produção;
- outros produtores podem alimentar a distribuição no futuro;
- publicação, credenciais e permissões ficam isoladas;
- cada sistema pode ser testado e homologado separadamente.

## Consequências e custos

- será necessário manter um contrato de exportação/importação;
- haverá validação de compatibilidade entre versões do pacote;
- o estado de publicação ficará no sistema de Distribuição, enquanto o estado do episódio permanece no Biblr;
- será necessário definir como os resultados de distribuição retornam ao Biblr (relatório/importação), sem acoplamento de banco.

## Invariantes

1. Nenhuma publicação externa sem aprovação humana explícita.
2. LLM não controla transições de estado nem aprova publicação.
3. `DRY_RUN` é padrão durante desenvolvimento.
4. Jobs devem ser idempotentes e possuir histórico de tentativas.
5. Resultado externo ambíguo exige reconciliação antes de retry.
6. Métricas mantêm origem, definição e timestamp.
7. APIs oficiais, termos, direitos autorais e permissões prevalecem.
8. Nenhuma integração é considerada homologada apenas por constar no diagrama.

## Alternativas consideradas

### A. Incorporar toda a distribuição ao núcleo do Biblr
**Rejeitada:** aumenta acoplamento e mistura estado editorial com estado de execução externo.

### B. Criar sistema totalmente independente sem contrato com o Biblr
**Adiada:** perde a oportunidade de reutilizar pacotes validados e exige integração manual.

### C. Sistema adjacente com contrato versionado
**Preferida:** preserva separação, permite integração controlada e mantém opção de uso por outras origens.

## Plano de adoção

1. Aprovar este ADR.
2. Inventariar o workspace e os conectores existentes sem alterar o acervo.
3. Definir o contrato de pacote de publicação.
4. Implementar fila SQLite e máquina de estados local em repositório/camada própria.
5. Homologar um conector por vez, inicialmente Instagram ou YouTube.
6. Retornar métricas ao Biblr por relatório/artefato importável, se houver necessidade comprovada.

## Não objetivos

Este ADR não aprova a implementação imediata de todos os conectores, não confirma que os conectores atuais funcionam e não autoriza contornar bloqueios de plataforma. Também não altera o versionamento do pacote nem declara release.
