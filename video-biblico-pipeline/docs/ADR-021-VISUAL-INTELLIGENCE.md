# ADR-021 — Visual Intelligence e continuidade cinematográfica

- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Data:** 2026-12-07.
- **Contexto:** o repositório já contém `VISUAL-DESIGN-SYSTEM.md` e `CINEMATIC-QUALITY-STANDARD.md`. A oportunidade é transformar seus critérios em contratos e verificações operacionais, sem criar outro sistema visual.

## Opções

1. Continuar apenas com instruções livres em prompts.
2. Criar um novo sistema visual independente.
3. Auditar e operacionalizar os padrões existentes por episódio e cena.

## Decisão proposta

Adotar a opção 3. A evolução deve começar por inventário da configuração, fichas de personagens, seeds, presets e storyboard existentes. Em seguida, especificar:

- Bíblia Visual versionada por episódio;
- referências autorizadas com origem, licença e hash quando aplicável;
- atributos separados em observados, inferidos e aprovados;
- fichas de personagens, figurino, objetos, época, geografia, materiais, iluminação e paleta contextual;
- contrato cinematográfico por cena: função narrativa, ação, escala/ângulo, composição, movimento motivado, duração e continuidade;
- avaliação por dimensão com `PASS`, `WARN`, `FAIL` ou `NOT_ASSESSED`.

## Regras

- Consistência não significa repetir o mesmo plano ou composição.
- Não inventar tokens institucionais nem fatos históricos.
- Não tratar prompt longo como substituto de direção de arte.
- Não alterar configuração de produção automaticamente.
- Não regenerar assets ou consumir APIs pagas sem Budget, checkpoint e autorização.
- Direitos e procedência dos assets permanecem requisitos independentes da qualidade estética.

## Critério de aceite

Um episódio-piloto deve demonstrar rastreabilidade das referências e relatório de continuidade por cena. Avaliação automatizada deve apontar evidências observáveis e limitações; aprovação editorial continua humana.

## Consequências

- Reutilizar os dois documentos de padrão já existentes.
- Não adicionar engine visual, banco ou dependência apenas para extração de paleta.
- A implementação deve ser incremental e compatível com episódios anteriores.

- **Risco:** transformar uma linguagem visual flexível em checklist rígido.
- **Mitigação:** permitir `NOT_ASSESSED`, exceções narrativas justificadas e campos opcionais.
- **Aprovador:** owner — pendente.
