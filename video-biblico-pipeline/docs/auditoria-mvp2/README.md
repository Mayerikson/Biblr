# Auditoria do MVP 2 — 23/12/2026

Base: `main` em `c05449a`. Feita por quem também implementou as correções: `independent: false`.

**Conclusão em uma frase:** o repositório tinha bons motores, mas quase nenhum vídeo saía deles sozinho; faltavam
ligação, conteúdo original e limites permanentes, não mais módulos.

| Pedido | Documento |
|---|---|
| 1. Relatório de auditoria, 4. arquitetura real, 7. riscos | este arquivo |
| 2. Inventário de PRs | [INVENTARIO-PRS.md](INVENTARIO-PRS.md) |
| 3. Rastreabilidade, 8. backlog, 10. plano de correção, 13. roadmap | [RASTREABILIDADE.md](RASTREABILIDADE.md) |
| 5. Técnicas e modelos, 6. reutilização | [TECNICAS-E-REUSO.md](TECNICAS-E-REUSO.md) |
| 9. Política de autonomia | [../AUTONOMY.md](../AUTONOMY.md) |
| 11. Homologação, 12. evidências, 14. relatório final | [EVIDENCIAS-E-HOMOLOGACAO.md](EVIDENCIAS-E-HOMOLOGACAO.md) |

## O que foi medido

- 330 PRs lidas pela API com paginação: 284 integradas, 25 fechadas sem merge, 21 abertas.
- 144 módulos em `vbp/` na base: 61 alcançáveis pelo pipeline, 111 por algum comando e **33 (3.399 linhas) por nada**.
- Nenhum arquivo encontrado contém o roadmap de 126 tarefas com códigos como 05.13. Só há menções a códigos.
  O plano oficial é [MVP1-CLOSURE-MVP2-PLAN.md](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md), fases M2-01 a M2-06.
- Os 70% antigos eram estimativa de planejamento, como o próprio
  [checkpoint](../checkpoints/MVP2-PILOT-HANDOFF-2026-12-23.md) diz. A rastreabilidade usa contagem por fase.

## Achados

| # | Gravidade | Achado | Situação |
|---|---|---|---|
| A1 | Crítica | O motor só escrevia conteúdo bíblico ou documental. Uma história original era recusada por falta de fonte | Corrigido: tipo `ficcao` |
| A2 | Crítica | Sem chaves na nuvem, nenhum caminho produzia imagem real sem uma pessoa | Corrigido: `Estúdio` com modelos abertos |
| A3 | Alta | Não havia autorização permanente: cada vídeo parava à espera de alguém | Corrigido: política e aprovação técnica distinta |
| A4 | Alta | No modo documental, "jarro" na narração virava cerâmica dos Manuscritos do Mar Morto; no padrão, uma frase genérica | Corrigido para ficção; o modo documental não mudou |
| A5 | Alta | Imagens do servidor local não registravam modelo nem licença | Corrigido: procedência por imagem |
| A6 | Média | Trocar modelo ou tamanho do servidor local reaproveitava a imagem antiga | Corrigido na chave de cache |
| A7 | Média | Personagem mudava de aparência entre cenas | Mitigado: ficha visual repetida em todo quadro. Continuidade real só com referência de imagem |
| A8 | Média | Voz fixa, sem relação com a história; trilha inexistente | Corrigido: voz por tom e ambiente gerado. Ninguém ouviu |
| A12 | Alta | Nada olhava as imagens: um quadro com dois corpos fundidos passou como "pronto para revisão" | Corrigido: inspetor local |
| A13 | Alta | A história automática chegou a incluir um corte na própria mão | Corrigido: bloqueio no texto e nos quadros |
| A14 | Média | Legendas cortadas por contagem deixavam uma palavra por 0,4 s na tela | Corrigido para todos os modos |
| A9 | Média | 33 módulos sem uso | Parte é ligada pela #338; o resto está no backlog |
| A10 | Média | Vídeo por IA nunca rodou de ponta a ponta em GPU | Bloqueado: depende do owner (#338) |
| A11 | Baixa | `biblr/Biblr-main` é cópia antiga aninhada; 344 branches | Recomendação no backlog; nada foi apagado |

## Arquitetura real

```mermaid
flowchart LR
  T[Título e tema] --> R[ROTEIRO<br/>ideia, texto, revisão]
  R --> S[STORYBOARD<br/>plano por regra, quadro por IA]
  S --> G{APROVAÇÃO}
  G -- humana --> I[IMAGENS]
  G -- técnica, só ficção e dentro da política --> I
  I --> N[NARRAÇÃO<br/>voz por tom]
  N --> V[RENDER<br/>relógio único, ambiente, legendas]
  V --> Q[Relatório, thumbnail, títulos]
  Q --> P{Aprovação humana e compliance}
  P --> Y[PUBLICAÇÃO]
  POL[Política de autonomia] -. confere cada etapa .-> R & S & I & N & V
  subgraph Fora do caminho automático
    M[Tendências, alertas, tópicos, pesquisa]
    A[Laboratório de áudio AP-01 a AP-10]
    GPU[Fila de GPU: LTX e Wan, PR 338]
  end
  M -. comando manual .-> T
```

Estado, orçamento, eventos e cache usam um único SQLite e `events.jsonl`. Nada paralelo foi criado.

## Segurança e direitos

| Verificação | Resultado |
|---|---|
| Chaves conhecidas no código e no histórico (padrões Google, GitHub, OpenAI, Telegram, chave privada) | PASS: só valores falsos de teste |
| Banco, `.env`, vídeo ou áudio versionados | PASS: nenhum |
| Permissões dos fluxos | PASS: leitura; só o trabalho que guarda o rascunho escreve |
| Pesos baixados | PASS: revisão e SHA-256 fixos, conferidos antes do uso. O modelo do Ollama é conferido pelo próprio Ollama |
| Entradas do fluxo no shell | PASS: passam por variável de ambiente, sem interpolação |
| #147, imagens Cloudflare pelo dispatcher autorizado | BLOCKED: útil, mas muda o caminho de mídia e precisa de rebase próprio |
| #164, revisão assinada | NOT_APPLICABLE agora: há um só revisor |
| Direito comercial do FLUX na Cloudflare (issue #160) | NOT_ASSESSED; o Estúdio não usa a Cloudflare |

## Riscos

| Risco | Prob. | Impacto | Controle |
|---|---|---|---|
| Vídeo tecnicamente aprovado e artisticamente fraco | Alta | Alto | A nota artística fica `NOT_ASSESSED`; publicar exige você |
| Conteúdo de IA repetitivo perder monetização nas plataformas | Média | Alto | Histórias distintas, comparação entre episódios, revisão humana |
| Fluxo gratuito mudar de limite ou de máquina | Média | Médio | O mesmo config roda no PC |
| Modelo baixado sair do ar | Baixa | Médio | Falha clara; hashes permitem outro espelho |
| Licença LTX exigir aceite pessoal | Certa | Médio | #338 espera o owner |
| Política vencida ou esquecida | Média | Baixo | Vence sozinha e para o motor |
| Quadro `portfolio/active-delivery.yml` do AVP ainda marca o Biblr como pausado | Certa | Médio | Decisão do owner; não alterei |
