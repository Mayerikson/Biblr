# Estrutura do repositório Biblr

## Fonte de verdade

O único diretório de desenvolvimento ativo da aplicação é:

`video-biblico-pipeline/`

É nele que ficam o pacote Python `vbp`, CLI, testes, configuração, prompts, tarefas e documentação técnica. O diretório `biblr/Biblr-main/` é um snapshot histórico importado e mantido apenas para referência; não deve receber novas implementações nem ser usado como fonte de instalação.

## Árvore de alto nível

```text
Biblr/
├── .github/
│   └── workflows/              # CI
├── docs/
│   ├── maintenance/             # instruções antigas de patch e migração
│   ├── operations/              # handoffs complementares
│   └── README.md                # índice documental do repositório
├── scripts/
│   └── maintenance/             # utilitários de manutenção
├── video-biblico-pipeline/      # aplicação canônica e ativa
│   ├── config/
│   ├── data/
│   ├── docs/
│   ├── plugins/
│   ├── prompts/
│   ├── scripts/
│   ├── tasks/
│   ├── tests/
│   └── vbp/
├── biblr/
│   └── Biblr-main/              # snapshot legado; somente referência
├── BIBLR_AI_HANDOFF.md          # continuidade principal
├── .gitignore
└── README.md
```

## Regras para evitar duplicação

1. Código executável da aplicação só entra em `video-biblico-pipeline/`.
2. Documentação técnica do produto fica em `video-biblico-pipeline/docs/`.
3. Documentação sobre o repositório GitHub fica em `docs/`.
4. Scripts de manutenção do repositório ficam em `scripts/maintenance/`; scripts de execução do produto ficam em `video-biblico-pipeline/scripts/`.
5. O snapshot em `biblr/Biblr-main/` não é um segundo projeto ativo. Não copiar alterações para ele.
6. Não apagar o snapshot legado nesta reorganização: qualquer remoção futura exige inventário, confirmação de que nada exclusivo será perdido e PR separado.

## Limites desta reorganização

Esta mudança organiza os pontos de entrada e os arquivos auxiliares da raiz. Não altera módulos Python, contratos, configuração de runtime, dependências, workflows, caminhos internos da aplicação ou comportamento do pipeline.
