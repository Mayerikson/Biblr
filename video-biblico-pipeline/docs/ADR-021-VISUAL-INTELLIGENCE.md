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

## Triagem local do Diretor de Arte

A etapa CVI continua responsável por classificação e descrição. A triagem
consome o JSON já produzido e retorna indícios para revisão humana.

```bash
python scripts/vbp.py review-art caminho/para/storyboard.json
```

O relatório JSON identifica o modo `DRY_RUN` e inclui SHA-256 dos bytes do
storyboard, critério, IDs e indício textual. A CLI lê um arquivo explícito e escreve o JSON na saída
padrão. A entrada, a configuração, o workspace e a aprovação ficam fora
da operação. O código 0 indica que a inspeção foi executada; o código 2
indica entrada inválida ou indisponível.

| Critério | Aceite determinístico |
|---|---|
| `composicao_repetida` | Descrições adjacentes iguais após normalizar acentos, caixa e pontuação. |
| `motivo_recorrente` | Uma descrição normalizada repete a última ocorrência em cena não adjacente. Revisar se a recorrência é intencional. |
| `cena_incompleta` | Descrição ausente ou vazia, plano desconhecido ou movimento desconhecido. |
| `camera_repetida` | Cenas adjacentes repetem o mesmo plano e movimento reconhecidos pelo pipeline. |
| `conflito_de_plano` | Pedido explícito de escala incompatível. Objetos em primeiro plano podem aparecer em planos abertos. |
| `risco_historico` | Indícios positivos de fotografia histórica autêntica, posição arqueológica exata ou inscrição inventada legível. |
| `referencia_visual_externa` | Pedido positivo de fac-símile ou reprodução exata. A presença de fontes textuais não comprova licença visual. |

A triagem compara cenas na ordem do arquivo. Mesma câmera com sujeitos
diferentes é um indício de câmera repetida, sem julgamento de composição.
Continuidade intencional, paráfrases visuais, negações complexas, autenticidade histórica
e direitos de imagens exigem análise humana. A ausência de indícios não
confirma fidelidade. O comando é opt-in e não interfere no gate humano.
