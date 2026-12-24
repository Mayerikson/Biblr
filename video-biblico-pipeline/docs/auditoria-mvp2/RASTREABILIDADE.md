# Rastreabilidade, plano e roadmap

Colunas: **D**ocumentado, **I**mplementado, **T**estado, li**G**ado ao motor, e**X**ecutado com dados reais,
homologado **HT** técnica, **HA** artística e **HC** comercialmente. `·` = não.

| ID | Entrega | Fase | PRs | Evidência | D | I | T | G | X | HT | HA | HC | O que falta | Quem | Prior. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 | Pesquisa e evidências | M2-01 | #93, #196 | `research_*` | ✓ | ✓ | ✓ | ✓ | · | · | · | · | rodar com fontes reais do tema escolhido | motor + owner | P2 |
| R2 | Tendências, alertas, tópicos | M2-01 | #94–#97, #208–#212 | uma resposta Wikimedia real | ✓ | ✓ | ✓ | · | parcial | · | · | · | coletor publicado (#202) e uma janela de dados | owner | P1 |
| R3 | Escolha de pauta por oportunidade | M2-01 | #203–#205, #206 | — | ✓ | ✓ | ✓ | · | · | · | · | · | dados de R2 | depende de R2 | P2 |
| R4 | Roteiro bíblico e documental | M2-02 | várias | MVP 1 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | — | — | — |
| R5 | História original | M2-02 | esta | `test_autonomy.py`, Estúdio | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | leitura do owner | owner | P0 |
| R6 | Direção e quadros | M2-02 | #198, #218, #342, esta | storyboard do piloto | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | olhar do owner | owner | P0 |
| R7 | Continuidade visual | M2-02 | #200, #217, esta | ficha visual | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | · | referência de imagem entre cenas | motor | P1 |
| R8 | Imagens reais sem custo | M2-03 | #342, esta | Estúdio | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | — | — | — |
| R9 | Movimento 2D e paralaxe | M2-03 | #219–#222 | piloto sintético | ✓ | ✓ | ✓ | manual | · | ✓ | · | · | só se a história pedir | motor | P3 |
| R10 | Vídeo por IA | M2-03 | #337–#340, #344 | fila testada sem GPU | ✓ | ✓ | ✓ | na #338 | · | · | · | · | um lote no Colab com Wan | owner | P0 |
| R11 | Voz local | M2-04 | #342, esta | ASR 96–98% | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | escuta comparada | owner | P0 |
| R12 | Laboratório de áudio AP-01–10 | M2-04 | #199 e série | testes locais | ✓ | ✓ | ✓ | manual | · | · | · | · | AP-10, homologação perceptiva | owner | P2 |
| R13 | Som ambiente | M2-04 | esta | teste de rebaixamento | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | escuta | owner | P1 |
| R14 | Montagem, legendas, relatório | M2-05 | #327–#330, #343 | relatório por episódio | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | — | — | — |
| R15 | Thumbnail e títulos | M2-05 | #319, #343 | candidatas por episódio | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | escolha e, depois, CTR real | owner | P1 |
| R16 | Autonomia com limites | M2-05 | #342, esta | eventos `autonomy_decision` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/a | n/a | renovar a política | owner | P0 |
| R17 | Repetibilidade | M2-06 | #343, esta | três episódios, `episode-report` PASS | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | · | · | repetir depois do vídeo por IA | motor | P1 |
| R19 | Inspeção visual dos quadros | M2-05 | esta | 32 quadros conferidos, 1 redesenhado | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/a | n/a | hora do dia e tamanho dos objetos | motor | P1 |
| R18 | Publicação e aprendizado | M2-06 | MVP 1 | dry-run | ✓ | ✓ | ✓ | ✓ | · | · | · | · | canal, compliance e autorização | owner | P2 |

## Progresso medido

Contagem das entregas marcadas ✓ acima, sem peso. Substitui os ~70% antigos.

| Estado | Entregas |
|---|---:|
| Documentado | 19 de 19 |
| Implementado | 19 de 19 |
| Testado | 19 de 19 |
| Ligado ao motor | 14 de 19 |
| Executado com dados reais | 12 de 19 |
| Homologado tecnicamente | 12 de 19 |
| Homologado artisticamente | 0 de 17 |
| Homologado comercialmente | 0 de 17 |


## Backlog consolidado

| Prior. | Item | Aceite | Custo | Depende de |
|---|---|---|---|---|
| P0 | Assistir aos rascunhos e dar nota | nota e defeitos por cena | R$ 0 | owner |
| P0 | Rodar um lote de vídeo com Wan no Colab | 1 clipe aprovado montado pelo motor | R$ 0 | owner; depois integrar #338 |
| P1 | Identidade por imagem de referência | mesma pessoa reconhecida em 90% dos quadros | R$ 0 | — |
| P1 | Inspetor conferir hora do dia e tamanho dos objetos | noite e escala corretas em 90% dos quadros | R$ 0 | — |
| P1 | Decidir #147 e #148: rebase ou fechamento | PR pronta ou encerrada | R$ 0 | owner |
| P1 | Escuta comparada das vozes | tabela de tons confirmada ou trocada | R$ 0 | owner |
| P2 | Publicar o coletor (#202) e observar 7 dias | dados reais de BR e US | R$ 0 na cota | owner |
| P2 | Avaliar os formatos virais da #346 em lotes pequenos | CTR e retenção reais contra uma linha de base | R$ 0 | canal e autorização do owner |
| P2 | Ligar ou remover os módulos sem uso que a #338 não usa | grafo sem órfãos | R$ 0 | #338 |
| P3 | Fechar PRs substituídas e limpar branches já integradas (#27) | lista aprovada pelo owner | R$ 0 | owner |
| P3 | Remover a cópia `biblr/Biblr-main` | nenhum uso encontrado | R$ 0 | owner |

## Roadmap atualizado

1. **Agora:** você avalia os três rascunhos; o motor corrige o que você apontar.
2. **Depois:** movimento real com Wan e integração da #338.
3. **Em seguida:** identidade por referência e nova comparação.
4. **Só então:** dados de mercado, nicho, canal e a primeira publicação autorizada.
