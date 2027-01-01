# MVP13: publicação e resultados

**Pergunta que responde:** o vídeo foi ao ar, e o que aprendemos com ele?

**Já existe:** `vbp/publish.py` envia ao YouTube, sempre como privado ou agendado, mas só entende a pasta do motor antigo e nunca enviou um vídeo de verdade. A ficha já tem lugar para os resultados.

## O que o Founder espera ver

Ele aprova o pacote, o vídeo fica agendado no canal e, dias depois, uma página diz em português: a capa funcionou? As pessoas ficaram? O que mudar no próximo?

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Ensaio.** Ler a pasta nova e o `pacote.json` e mostrar o que seria enviado, sem enviar | Mostra canal, título, capa, horário e o que falta. Envio repetido é recusado |
| 2 | **Leitor de resultados.** Views, engajadas, retenção, impressões, CTR e inscritos em 24 horas, 7 e 28 dias. Primeiro com respostas de exemplo | Preenche a ficha. Dado que ainda não saiu fica nulo |
| 3 | **Diagnóstico.** Comparar com a mediana do próprio canal, no mesmo formato | Diz o provável problema (tema, capa, abertura ou ritmo) e o próximo teste. Com menos de 5 vídeos, avisa que é cedo |
| 4 | **Ligação com o canal.** O Founder conecta a conta uma vez, seguindo um passo a passo com telas | Um vídeo de teste chega **privado** ao canal e é apagado por ele |
| 5 | **Agendar de verdade** e devolver os números ao MVP11 | Um vídeo aprovado sai no horário, e a ficha volta com resultado |

**Pode ir sozinho:** 1 a 3. **A 4 e a 5 esperam** o canal escolhido, um vídeo com nota 4 ou mais e uma autorização dele para cada envio.

## O que já foi conferido em 30/12/2026

- **CTR e impressões da capa saem pela API oficial**, no [relatório de alcance](https://developers.google.com/youtube/reporting/v1/reports/channel_reports#reach-reports). **Não precisa estar ligado antes do primeiro vídeo** (corrigido em 31/12/2026): ao ligar, o YouTube também [gera os 30 dias anteriores](https://developers.google.com/youtube/reporting/v1/reports#historical-data). Veja a tarefa 4.
- **Envio pela API** não fica mais preso como privado desde [02/11/2026](https://developers.google.com/youtube/v3/revision_history), confirmado na página oficial.
- **Armadilha:** com o aplicativo do Google em modo de teste, a permissão vence em 7 dias. O [modo pessoal](https://support.google.com/cloud/answer/15549945?hl=en) não tem esse vencimento.
- **Views mudaram em agosto de 2026** e contam desde o primeiro quadro. Para comparar, usar também as visualizações engajadas.

## Cuidados

- Nenhum envio sem o Founder. O padrão continua sendo ensaio.
- **O repositório é público:** chave e número do canal não aparecem em registro de execução nem em anexo. A página de resultados sai em rascunho de Release, visível só para quem tem acesso.
- Conferir na política do YouTube por quanto tempo os dados do próprio canal podem ser guardados.
- O aviso de IA e a marcação infantil vêm do `pacote.json`. O envio antigo marcava sempre "não é para crianças"; corrigido em 31/12/2026.
- **Teste A/B de título e capa não existe para o nosso canal:** o YouTube [não permite](https://support.google.com/youtube/answer/16391400?hl=en) em vídeo infantil nem em Short. Trocar a capa no vídeo seguinte.
- TikTok: postagem à mão. Instagram: depois do YouTube.

## Fora daqui

Criar canal, responder comentário, comprar anúncio, publicar sem aprovação e escolher tema.

## Procurar antes de criar

- Biblr: `vbp/publish.py`, `vbp/ficha.py`, `vbp/compliance.py`, `scripts/youtube_signals.py`, `scripts/check_retention.py`, `vbp/episode_report.py`, `plan_performance_experiment` e `review_performance_result` em `vbp/editorial_opportunity.py`, seção "CTR, retenção e quando investir" do escopo do MVP7.
- AVP: `docs/OPENPOST-ADOPTION-INSTITUTIONAL.md`, `portfolio/FUTURE-IDEA-REGISTER.md`.
- Internet: documentação oficial da YouTube Data API, Analytics API e Reporting API.

**Parar se:** a conexão com o canal exigir pagamento ou renovação toda semana. Nesse caso, manter a postagem à mão com o pacote pronto e ler os números por arquivo exportado.

## Tarefa 1: ensaio, esperando a conferência do Founder

```bash
python scripts/publicar.py ensaio PASTA
```

Lê a pasta do motor com `pacote.json` e a capa, e grava `ensaio.html` e `ensaio.json` na própria pasta. Não tem comando de envio, não usa rede e não entra em conta. Situações: **pronto**, **falta** (com a lista) e **recusado** (o mesmo arquivo já foi enviado).

**Como lê o contrato, sem mudar campo:**

| Campo | Leitura |
| --- | --- |
| `titulo_escolhido`, `capa_escolhida` | O texto ou o número da opção, a partir de 1 |
| `infantil`, `aviso_ia` | Verdadeiro ou falso. Nulo é falta |
| `horario_sugerido` | Data ISO com fuso, como `2027-01-12T19:00:00+00:00` |
| Canal | Vem da `ficha.json`; o pacote não tem esse campo |
| Capa e horário | Valem os do pacote, mesmo que a ficha ainda não tenha |
| Créditos e licenças | Vêm das cenas do `dossie.json`; crédito que faltar na descrição é acrescentado |

Exemplo: `tests/fixtures/publicar/pacote.json`.

**Limites**

- O registro de envios (`workspace/enviados.json`) ainda não é escrito por ninguém e some da máquina do GitHub a cada execução. A tarefa 4 precisa gravá-lo antes de enviar, num lugar que não se perca, e conferir também no canal.
- A trava reconhece o arquivo exato. O mesmo vídeo exportado de novo passa.
- O envio antigo (`--live`) continua só para a pasta antiga. Sai sempre privado, mesmo que a configuração diga outra coisa.
- **Travas do envio antigo, pedidas pelo MVP15:** a única permissão é `youtube.upload`, que não edita nem apaga; a legenda sobe à mão, e a saída avisa; o envio começa **desligado** e só sai com a variável `BIBLR_ENVIO_YOUTUBE=LIGADO`; no máximo um por dia, no horário de Brasília. Tentativa que falha também conta. O registro fica em `workspace/envios/` e vale só naquela máquina: no botão do GitHub, guardar em lugar que não se perca.
- Conferido com o rascunho `motor-52753286676`; canal, nota, título e capa eram de exemplo.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| MVP3, sessões 12 e 13 (publicação e aprendizado) | Nunca foram feitas | Nada a reaproveitar |
| MVP3, `docs/mvp3/sessions/SESSION-02-YOUTUBE.md` | Regras do YouTube: guardar 30 dias e não criar métrica derivada | Usar nas tarefas 2 e 3 |
| MVP4, `vbp/multimodal/ledger.py` | Registro contra repetição, com orçamento de IA | Só a ideia; é preso a gasto de IA |
| 48 PRs do Biblr fechadas sem merge | #206: CTR, retenção e aprendizado depois de publicar | Só documento; ler na tarefa 3 |
| 6 PRs do AVP fechadas sem merge | Nada sobre publicação | Nada |
| ICS, `studio/openpost_workflow.py` | Recusa repetição; resultado incerto não é reenviado sozinho | Reaproveitar a regra na tarefa 4 |
| ICS, `tests/python/test_commerce_results.py` | Importa resultado; o que não se sabe não vira zero | Mesma regra na tarefa 2 |
| PIA | Só sincronização do GitHub sem duplicar | Não serve |

## Tarefa 2: leitor de resultados, esperando a conferência do Founder

Lê o arquivo que o dono do canal exporta do YouTube Studio. Não conecta conta nem usa a API, que fica para a tarefa 4.

**No Studio:** Analytics (ou Insights) → Modo avançado → Conteúdo → escolher o período → "+ métrica" → Exportar → .csv. O período vai do dia da publicação ao 7º ou ao 28º dia, contando o da publicação. Exportar 3 dias depois do fim.

```bash
python scripts/ficha_video.py anotar PASTA/video.mp4 endereco=https://youtu.be/CODIGO
```

```bash
python scripts/publicar.py resultados PASTA ARQUIVO --janela 7d --de 2027-01-05 --ate 2027-01-11
```

Preenche a `ficha.json` e grava `resultados.json` e `resultados.html` na pasta do vídeo. Aceita o `.csv` ou o `.zip` do Studio. Exemplo inventado: `tests/fixtures/publicar/studio-inventado.csv`.

**`resultados.json`** (`biblr.resultados.v1`), aprovado pela conversa central em 31/12/2026:

| Campo | O que guarda |
| --- | --- |
| `video_id`, `video_sha256`, `formato` | De qual vídeo é; `short`, `longo` ou nulo |
| `leituras` | `24h`, `7d` e `28d`. Nulo é janela não lida |
| `views`, `engajadas`, `impressoes`, em cada leitura | Número ou nulo. Views está também na ficha |
| `periodo` | `de`, `ate` e `publicado_em` |
| `origem` | Fonte, código do arquivo, datas de exportação e leitura, nome de cada coluna usada e o que não foi informado |
| `anteriores` | Leitura trocada com `--corrigir`, com os números que a ficha tinha |

Retenção, CTR, ficaram no Short, inscritos, curtidas, comentários e compartilhamentos ficam só na `ficha.json`, que não mudou de formato.

**Regras**

- Vazio, coluna ausente ou número de duplo sentido (`1.234`) fica nulo, nunca zero.
- Coluna desconhecida aparece com o nome encontrado. O Founder diz o que ela é: `--coluna ficaram_pct="NOME"`.
- As leituras são 7 e 28 dias. A de 24 horas fica nula até confirmarmos que o Studio a exporta.
- Janela aberta ou período errado é recusado, com as datas certas. Dado recente demais recebe aviso.
- Repetir o arquivo não muda nada. Número diferente é recusado; `--corrigir` troca e guarda o anterior.
- Em Shorts, a medida principal é quantos ficaram. Impressões e CTR aparecem com o aviso de que podem cobrir só parte do público.
- **Privacidade:** recusa gravar em pasta que o Git acompanha; usar `workspace/` ou fora do repositório. Os números não saem na tela, porque registro de execução pode ser público.

**Limites**

- Nunca leu um arquivo do nosso canal. Os nomes em inglês foram vistos em exportações reais de terceiros; os em português vêm de um [leitor aberto, MIT](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills), e não foram confirmados. Só os nomes foram usados.
- O nome da coluna de comentários não foi visto: fica nulo, com pedido de ajuda.
- O arquivo não diz o período: vale o que o Founder informar em `--de` e `--ate`.
- Os dias são de calendário, no fuso do Studio; o primeiro é parcial.
- Não achei regra oficial do YouTube que permita ou proíba comparar e guardar o arquivo exportado pelo dono. As de [métrica derivada](https://developers.google.com/youtube/terms/developer-policies) falam de dados da API: na tarefa 4, não misturar os dois.

**Reaproveitado:** `ficha.anotar`; do ICS, desconhecido não vira zero, repetir não duplica e conflito não apaga; da PR #206, seção 12, janela, origem e cobertura de cada número.

## Tarefa 3: diagnóstico, esperando a conferência do Founder

```bash
python scripts/publicar.py diagnostico PASTA CANAL --janela 7d
```

`CANAL` é a pasta que guarda as pastas dos vídeos já lidos na tarefa 2. Grava `diagnostico.html` na pasta do vídeo. Só foi testado com números inventados.

**Como decide**

- Compara com a mediana dos **outros** vídeos do mesmo canal, formato e janela. **Com menos de 5 vídeos, contando este, diz que é cedo** e não mostra comparação.
- Abaixo é 20% ou mais sob a mediana. O limite é escolha nossa, sem prova; rever com os 12 primeiros vídeos.
- Aponta uma causa provável e uma única mudança para o próximo vídeo.
- Com menos de 100 views ou impressões, não julga CTR nem retenção. A Ajuda do YouTube diz que eles [variam muito](https://support.google.com/youtube/answer/7628154?hl=en) nessa faixa.
- Número que falta não vira zero nem problema.

| Medida abaixo | Vídeo longo | Short |
| --- | --- | --- |
| Impressões | Tema ou alcance | Não usa: cobre só parte do público |
| CTR | Capa ou título | Não usa |
| Views engajadas | Não usa | Tema ou alcance |
| Ficaram no Short | Não existe | Abertura |
| Retenção | Abertura ou ritmo | Ritmo |

**Duas regras contra conclusão errada:** alcance baixo só é a causa quando capa e retenção estão normais, porque pode ser consequência delas; e CTR menor com alcance bem maior não culpa a capa.

**Limites**

- O arquivo do Studio não traz a curva de retenção. No vídeo longo, a página manda abrir o gráfico para separar abertura de ritmo.
- Só aceita leitura do arquivo do Studio. Número da API tem [regra própria](https://developers.google.com/youtube/terms/derived-metrics-policy): medida nova e guarda por mais de 30 dias pedem aceite dos termos do Google.
- Um vídeo contra poucos não prova causa. É pista para o próximo teste.

## Tarefa 4: preparada, nada ligado

Passo a passo do Founder: [CONECTAR-O-CANAL.md](CONECTAR-O-CANAL.md). Conferido nas páginas oficiais em 31/12/2026:

| Pergunta | Resposta |
| --- | --- |
| O relatório de capa precisa ser ligado antes de 03/01? | Não. Ele traz os 30 dias anteriores: ligado até 02/02/2027, alcança o dia 03/01. Meta com folga: 20/01 |
| Quanto tempo o arquivo fica disponível? | O dos 30 dias anteriores, [30 dias](https://developers.google.com/youtube/reporting/v1/reports#historical-data); o diário, 60. Por isso, fazer o botão que baixa antes de ligar |
| E se não ligar? | O arquivo do Studio traz CTR e impressões sem conta e sem prazo. **É o caminho recomendado para os primeiros vídeos** |
| O que exige? | Projeto no Google e permissão só de leitura, `yt-analytics.readonly` |
| Vídeo enviado pela API fica privado? | Não mais. Uma [página de ajuda antiga](https://support.google.com/youtube/answer/7300965?hl=en) ainda diz que sim; valem a [mudança de 02/11/2026](https://developers.google.com/youtube/v3/revision_history) e a descrição atual da API |
| A permissão vence em 7 dias? | Só no modo de teste. No modo pessoal, não |

**Marcação infantil:** o envio antigo (`--live`) agora lê `infantil` e `aviso_ia` do `pacote.json` deste exato vídeo. Sem decisão, o envio é bloqueado. O ensaio já fazia certo.

**Trava:** a FD-046 do AVP não deixa ligar o canal antes de o Founder ler a tarefa 1 do MVP15 (contas e chaves).

**Falta para a tarefa 4, com autorização:** o botão que lê os números, o botão que envia e o registro contra repetição. O envio novo mantém as travas do antigo: só `youtube.upload`, desligado por padrão, um por dia e legenda à mão.

## Ensaio do vídeo 2, a Lua, 01/01/2027

Repete o ensaio feito com o polvo, **sem mudar código**. Única falta: o APROVO do Founder, que ele definiu também como a autorização de publicar pedida pela FD-046. Vídeo, capas, dossiê e pacote não estão no GitHub.

| Item | Resultado |
| --- | --- |
| Vídeo | `lua-final-2.mp4`, código `54c8eb0263e6`, igual ao da ficha. **Nota 4 do Founder**, sem defeito apontado |
| Olhos | Um brilho só, dentro da pupila, em mais de 70 quadros ampliados e nos seis da folha. Conferido a olho |
| Legenda | Texto igual às nove falas do roteiro; tempos iguais às pausas do som. A voz não foi transcrita |
| Capa | "Quem mordeu?", 79,4 de 100. As outras: "Cadê a metade?", 73,7, e "Parece uma bola?", 57,9. Oito braços e lado claro da Lua conferidos nas três |
| Fatos | As duas páginas da NASA foram reabertas em 01/01 e sustentam as falas |
| Horário | Terça, 05/01/2027, 10h de Brasília. Hipótese |
| `pacote.py conferir` | PRONTO PARA O SEU APROVO |
| `publicar.py ensaio` | Única falta: o APROVO |

**Limites**

- Os pontos julgados da capa são do Claude, não às cegas nem do Gemma: a régua automática exigiria pôr as imagens no GitHub.
- O `dossie.json` foi escrito à parte, porque o Sandeco não gera um.
- **Licença da voz:** o contrato permite uso comercial no plano pago, S0, segundo a leitura de 31/12 registrada no [ROTEIRO](ROTEIRO.md). Que este áudio saiu no S0 está escrito no [VIDEO-02-LUA](VIDEO-02-LUA.md); a fatura da Azure não foi vista aqui. O ensaio não confere isso.
- Na piscada, um fio da pupila aparece fora da pálpebra por instantes, como em 12,6 s. Não é o brilho branco.

**Próximo:** o Founder digita APROVO e programa o vídeo à mão.
