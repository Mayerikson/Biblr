# Evidências, homologação e relatório final

## Execuções reais

O motor rodou no GitHub Actions a partir de um título e duas frases. Nenhuma imagem, voz ou texto foi feito à mão.
Custo incremental: R$ 0.

| Episódio | Execução | Vídeo | Duração | Tempo total | Legibilidade da voz* | Relatório |
|---|---|---|---:|---:|---:|---|
| JARRO001, O Peso do Barro no Deserto | [51471420335](https://github.com/Mayerikson/Biblr/actions/runs/51471420335) | `e4e44779…` | 84,4 s | 69 min | 95,3% | sem falha crítica |
| FAROL002, O Último Brilho | [51475702738](https://github.com/Mayerikson/Biblr/actions/runs/51475702738) | `0ca0ec05…` | 83,6 s | 60 min | 98,1% | sem falha crítica |
| RELOGIO003, O Segredo das Engrenagens de Prata | [51471431600](https://github.com/Mayerikson/Biblr/actions/runs/51471431600) | `79e11b66…` | 70,6 s | 46 min | 96,8% | sem falha crítica |

*Palavras do roteiro reconhecidas por um transcritor automático (Whisper small) no som final. **Ninguém ouviu.**

`episode-report` compara os três: **PASS**, três de três sem falha crítica. FAROL002 usou um commit posterior, que só
passou a aceitar o tom com acento; a primeira tentativa dele falhou por isso (execução 51471425262).

Medidas comuns aos três: 1920x1080, decodificação íntegra, diferença entre áudio e vídeo de até 0,016 s, volume de
-17,1 a -17,2 LUFS nos primeiros 46 s, legenda mais curta de 1,86 s, 32 quadros inspecionados, 1 redesenhado.

![JARRO001](evidencias/JARRO001.jpg)
![FAROL002](evidencias/FAROL002.jpg)
![RELOGIO003](evidencias/RELOGIO003.jpg)

Vídeos, roteiros, quadros e relatórios estão em *Releases*, como rascunhos visíveis só a quem administra o repositório.

## O que cada rodada ensinou

| Rodada | Resultado | Correção |
|---|---|---|
| 1 e 2 | roteiro reprovado duas vezes | reparo da versão anterior; ideia antes do texto |
| comparação de escritores | Gemma 4 12B coerente; E4B fraco; Qwen3.5 9B pôs um bebê no jarro; Qwen2.5 14B trocou o jarro por um frasco de veneno | Gemma 4 12B adotado |
| 3 (81 s) | primeiro vídeo completo | dicionário, legendas por frase, cor neutra, planos variados |
| 4 | cancelada: a história tinha autolesão | bloqueio de conteúdo |
| 5 (farol, 72 s) | pessoa inventada e imagem dividida | quadros vazios explícitos |
| 6 (59,6 s) | bom, porém abaixo de 60 s | duração mínima garantida |
| 7 (73 s) | dois corpos fundidos passaram no relatório | inspetor com visão |
| 8, 10 e 11 | as três finais acima | — |

O inspetor foi testado antes com 12 quadros conhecidos: pegou os 3 ruins e não reprovou nenhum dos 9 bons, desde que
a cena informe quantas pessoas deve ter. É amostra pequena.

## Defeitos que restam nos vídeos finais

- JARRO001: o jarro fica grande demais em três cenas; o contraste da thumbnail ficou em 4,47:1, pouco abaixo do alvo.
- RELOGIO003: a história se passa à noite, mas algumas janelas mostram dia; o final é triste e aberto.
- FAROL002: o farol aparece fora da janela da própria sala do farol.
- Todos: são imagens com movimento de câmera. Não há atuação nem movimento dos personagens.

## Critérios de homologação

| Nível | Critério | Quem decide | Situação |
|---|---|---|---|
| Técnica | 60 a 120 s; sem falha crítica; quadros inspecionados; custo dentro da política; três episódios | motor | **PASS** |
| Artística | nota 4 de 5 em história, imagem, voz e ritmo; nenhum defeito que tire a atenção | owner | NOT_ASSESSED |
| Direitos | licenças dos modelos conferidas e aviso de conteúdo por IA | owner | NOT_ASSESSED; os pesos usados são Apache-2.0 |
| Comercial | canal, público, CTR e retenção reais | mercado | NOT_RUN |

Comparação com CHARON-PILOT-002B (18,74 s, 6 cenas): **BLOCKED**. Os arquivos estão só no PC do owner e seguem intactos.

## Relatório final

**O MVP 2 está homologado tecnicamente para curtas narrados com imagens e movimento de câmera.** Ele não está
homologado como cinema com atuação, que depende do vídeo por IA (#338), nem artística ou comercialmente.

| Pedido | Resultado |
|---|---|
| Funcionar sem assistente | PASS: três episódios a partir de título e tema |
| Autonomia com limites e aprovação técnica distinta | PASS |
| Provedores gratuitos reais | PASS: quatro motores abertos |
| Piloto de 60 a 120 s | PASS técnico |
| Voz por intenção e som ambiente | implementado e executado; escuta NOT_ASSESSED |
| Repetibilidade com conteúdo independente | PASS técnico |
| Inteligência comercial com dados reais | BLOCKED: depende do coletor (#202) |
| Vídeo por IA em GPU | BLOCKED: depende do owner (#338) |
| Windows do owner | NOT_RUN |

`independent: false`: quem implementou também avaliou.
