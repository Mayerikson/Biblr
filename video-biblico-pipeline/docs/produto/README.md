# O produto em quatro partes

**Decisão do Founder, 30/12/2026 (FD-042 do AVP).** É um produto só: escolher o tema, fazer o vídeo, embalar, publicar e aprender. Foi dividido para cada parte ter começo, fim e conversa própria. As quatro podem andar ao mesmo tempo. Começou a valer quando o Founder fez o merge da FD-042.

| MVP | Parte | Recebe | Entrega | Escopo |
| --- | --- | --- | --- | --- |
| **11** | Radar: o que fazer | Países, assuntos e resultados | Tema escolhido | [MVP11](MVP11-RADAR.md) |
| **7** | Motor: fazer o vídeo | Tema | Vídeo com nota | [Ordem de execução](../mvp7/ORDEM-DE-EXECUCAO.md) |
| **12** | Pacote: deixar pronto para postar | Vídeo | Capas, título, descrição, hashtags e horário | [MVP12](MVP12-PACOTE.md) |
| **13** | Publicação e resultados | Pacote aprovado | Vídeo no ar, CTR e retenção | [MVP13](MVP13-PUBLICACAO.md) |

**Não sabe o próximo passo?** [Roteiro](ROTEIRO.md). **Para começar uma conversa:** [textos prontos para colar](PROMPTS.md).

Números já ocupados: MVP8 é idiomas e mercados; MVP9, música; MVP10, Maria Faz a Conta. Os três seguem na fila, sem começar. Reservados: [MVP14](MVP14-CUSTO.md), custo e eficiência; MVP15, segurança de todos os projetos, com o plano no AVP.

## O que uma parte entrega para a outra

**Uma parte só conversa com a outra por estes arquivos.** Mudar nome ou campo pede PR separada, aprovada na conversa central antes de qualquer uma usar.

| De → para | Arquivos | Situação |
| --- | --- | --- |
| 11 → 7 | `tema.json` | Novo. O Founder escolhe, e o tema vai para o formulário do motor |
| 7 → 12 | `video.mp4`, `legendas.srt`, `dossie.json`, `relatorio.md` e `ficha.json` | Já existe |
| 12 → 13 | A pasta do vídeo mais `pacote.json` e `capa-1`, `capa-2` e `capa-3` | Novo |
| 13 → 11 | `ficha.json` com `resultados` em 24 horas, 7 e 28 dias, e `resultados.json` com engajadas, impressões, período e origem | O leitor do arquivo do Studio preenche; falta testar com arquivo real |

**`tema.json`** (`biblr.tema.v1`): `tema`, `idioma`, `pais`, `publico`, `infantil`, `motivo`, `provas` (endereços), `filmagens_livres`, `risco`, `origem` e `escolhido_em`.

**`pacote.json`** (`biblr.pacote.v1`): `video_sha256`, `idioma`, `plataforma`, `titulos` (cinco), `titulo_escolhido`, `capas` (três), `capa_escolhida`, `descricao`, `palavras_chave`, `hashtags`, `creditos`, `aviso_ia`, `infantil`, `horario_sugerido` com fuso, `pendencias` e `aprovado_em`.

O que não se sabe fica nulo. `escolhido_em` e `aprovado_em` só são preenchidos por escolha do Founder.

## Quem mexe em quê

| MVP | Só ele altera |
| --- | --- |
| 7 | `vbp/motor/`, `scripts/mvp7_motor.py`, `motor-mvp7.yml`, `docs/mvp7/` |
| 11 | `scripts/radar.py`, `config/radar.toml`, `config/mercados/`, `radar.yml`, `docs/temas-e-fontes/RADAR.md` |
| 12 | `vbp/pacote.py`, `scripts/pacote.py`, `pacote.yml` (a criar), `vbp/packaging.py`, `vbp/thumbnail.py` |
| 13 | `vbp/publish.py`, `vbp/resultados.py`, `scripts/publicar.py`, `publicar.yml` (a criar) |

Cada um altera também os próprios testes e o próprio escopo. `vbp/ficha.py`, `ci.yml`, `AGENTS.md` e esta página são de todos: só por PR separada e pequena, avisada na conversa central.

## Regras das quatro conversas

1. **Reconhecimento primeiro, sem código.** Ver o que já existe no Biblr, no AVP e no banco de ideias. Depois, procurar na internet uma opção gratuita. Mostrar em até uma página: o que existe, o que falta, o que será reaproveitado e a primeira tarefa. **Esperar o Founder responder "pode seguir".**
2. **Uma tarefa por vez**, na ordem do escopo. Cada uma termina com algo que o Founder veja ou use. Teste verde sozinho não basta.
3. **Duas tentativas sem melhora: parar** e dar duas opções.
4. R$ 0. Sem merge, publicação, conta nova ou chave no chat. Chave vai em Settings → Secrets do GitHub.
5. Reaproveitar, adaptar, usar algo aberto e só então criar. IA paga só como sugestão, com o preço.
6. O produto roda sem o Claude. Ele constrói; o botão do GitHub opera.
7. O repositório é público. Resultado do canal, nota privada, chave e material pago não entram em arquivo, registro de execução nem anexo público.
8. Ideia nova vai para o banco do AVP.
9. Conversa nova para cada tarefa. O que vale está nestes arquivos, não na memória do chat.
10. Fechar com o relatório do `AGENTS.md`, que o Founder cola na conversa central.

## Quando junta tudo

Um ensaio com um vídeo real passa pelas quatro partes, sem ninguém corrigir arquivo à mão: tema do radar, vídeo do motor, pacote, envio **privado** e leitura do resultado. Só depois vêm uma tela única e o piloto automático com veto do Founder.

## Sandeco ou motor

**O contrato permite trocar o motor.** O MVP12 e o MVP13 recebem uma pasta com vídeo e ficha; tanto faz quem produziu.

| | Sandeco (Antares) | Motor do MVP7 |
| --- | --- | --- |
| Melhor resultado | Polvo 4,5 e ovelhinha 4,2, com a nossa voz | Lua 4, dirigida pelo Claude; nenhum 4 feito só pelo motor ainda |
| Trabalho | O Claude escreve cada roteiro e cada cena 3D | Tema digitado, sem Claude |
| Uso medido | 15,7 milhões de tokens nos três vídeos | R$ 0 e nenhum token do Claude para rodar |
| Estilo | Personagem 3D | Filmagem real |
| Escala | Depende do computador e da janela aberta | Roda no GitHub |

**Decisão depois da prova (tarefa 4 do MVP7), com relatório comparativo obrigatório.** Quem faz é a conversa central, sem o Founder precisar pedir. Pedido dele em 30/12/2026.

| O que comparar | Como |
| --- | --- |
| Nota geral, imagem, som e roteiro | Notas do Founder, uma para cada item |
| Tokens do Claude | Medidos; os de construir o motor ficam separados dos de fazer cada vídeo |
| Tempo | Horas de máquina e minutos do Founder |
| Trabalho à mão | O que foi preciso corrigir, trocar ou refazer |
| Custo | R$ e serviços usados |
| O que melhorar | Uma mudança por lado, com a prova |

Céu vermelho serve para os dois lados, porque já tem versão do Sandeco. Usar também gato e polvo, sem fazer vídeo novo do Sandeco. Tema diferente, voz trocada e público diferente aparecem como limite da comparação.

**Dois modos de uso, a confirmar pelo relatório:**

| | Sem pressa | Urgente |
| --- | --- | --- |
| Exemplo | Documentário para daqui a um mês | Vídeo para hoje |
| Quem faz | Motor, em máquina gratuita, por horas ou dias | Sandeco com o Claude |
| Gasta | Tempo | Tokens do Claude |
| Falta | Duração longa, dividir em partes e retomar de onde parou; hoje o motor só faz cerca de 1 minuto | Conferir a licença e a escala de vídeos longos |


- Dois dos três do motor com 4 ou mais: o motor é o principal, e o Sandeco fica para vídeo especial.
- Menos que isso: o motor para. O Founder escolhe entre o Sandeco como principal ou a junção dos dois.
- **Junção:** personagens e cenários 3D prontos, com código próprio e biblioteca aberta. A IA gratuita escreve o roteiro e escolhe entre as peças; não desenha do zero. É hipótese, não foi testada e não começa antes da prova.

O Founder informou em 31/12/2026 que a licença do curso permite uso comercial dos vídeos. Guardar esse termo junto do primeiro vídeo publicado. O código dele não entra aqui.
