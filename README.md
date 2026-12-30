# Biblr

**Um estúdio de vídeos: você digita um tema, aprova uma prévia e recebe o vídeo pronto.** Sem depender do Claude e a R$ 0 por padrão. O nome vem do começo bíblico; hoje o tema é livre.

## Onde estamos

| | |
|---|---|
| **Em desenvolvimento** | MVP 7: [ordem de execução](video-biblico-pipeline/docs/mvp7/ORDEM-DE-EXECUCAO.md), uma tarefa por vez |
| **Congelados** | MVP 1 e 2 (provas de conceito), MVP 3 (salmos desenhados) e MVP 4 (pessoas em movimento) |
| **Decisões e prioridade** | [AVP, página Agora](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/AGORA.md). Se houver diferença, vale o AVP |

## Fazer um vídeo

1. Abra **Actions → Motor MVP 7 → Run workflow** e escreva o tema.
2. O vídeo sai em **Releases**, como rascunho que só quem tem acesso vê. Nada é publicado.
3. Dê a sua nota no chat. O agente anota na [ficha do vídeo](video-biblico-pipeline/docs/FICHA-DO-VIDEO.md).

Detalhes e limites: [como o motor funciona](video-biblico-pipeline/docs/mvp7/MOTOR.md).

## Trabalhar com uma IA

```text
Acesse https://github.com/Mayerikson/Biblr.
Leia AGENTS.md e video-biblico-pipeline/docs/mvp7/ORDEM-DE-EXECUCAO.md.
Responda em português simples.
Meu pedido:
```

Não peça para ler `HANDOFF.md` ou `CHANGELOG.md` inteiros: juntos têm mais de 30 mil palavras de histórico. Os primeiros registros bastam.

## Onde fica cada coisa

| Pasta | O que tem |
|---|---|
| [video-biblico-pipeline/](video-biblico-pipeline/) | O produto. Todo código novo entra aqui |
| [video-biblico-pipeline/vbp/](video-biblico-pipeline/vbp/README.md) | O código, com um guia do que é motor atual e do que é antigo |
| [video-biblico-pipeline/scripts/](video-biblico-pipeline/scripts/) | Comandos: motor, salmos, ficha e sinais de tema |
| [video-biblico-pipeline/tests/](video-biblico-pipeline/tests/) | Testes automáticos |
| [video-biblico-pipeline/docs/](video-biblico-pipeline/docs/README.md) | Documentos do produto, com guia por assunto |
| [video-biblico-pipeline/labs/](video-biblico-pipeline/labs/) | Experimentos do MVP 4; não são o produto |
| [.github/workflows/](.github/workflows/) | Botões e verificações do GitHub |
| [docs/](docs/README.md) | Organização do repositório e auditorias |
| `biblr/Biblr-main/` | Cópia antiga, só consulta. Não usar nem alterar |

## Segurança

O repositório é público. Não grave senhas, chaves, dados pessoais, material pago ou arquivos do Antares. Publicar, gastar e integrar dependem do Founder.

Instalação local: [README da aplicação](video-biblico-pipeline/README.md) e [runbook](video-biblico-pipeline/docs/RUNBOOK.md).
