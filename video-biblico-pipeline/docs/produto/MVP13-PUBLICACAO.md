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

## Tarefa 4: envio ligado em 01/01/2027; legenda e leitura prontas, não ligadas

Passo a passo do Founder, com chaves, vencimento e como desligar: [CONECTAR-O-CANAL.md](CONECTAR-O-CANAL.md). Desenho A, aprovado por ele em 01/01/2027.

| Peça | Onde roda | O que faz |
| --- | --- | --- |
| `preparar-envio.yml` | AVP, privado | Com a nota na `main`, roda `scripts/postar.py` sem IA, guarda a página na ramificação `conferencia/CODIGO` e chama o botão só com o código |
| `enviar-video.yml` | Biblr, público | Confere a trava, mostra o link, espera o Approve, refaz o pacote, compara e envia |
| `numeros-do-canal.yml` | AVP, privado | Lê 7 e 28 dias, só leitura, às terças e sextas, e guarda num rascunho do AVP. Lê também a curva de retenção e escreve ali o remédio do próximo vídeo (`REMEDIO: n`), que o `scripts/proximo_video.py` do AVP usa. Só testado com números inventados. Precisa da variável `NUMEROS_DO_CANAL` |
| `scripts/automatico.py`, `vbp/envio.py`, `scripts/numeros.py` | Aqui | O código das três. Só biblioteca padrão fala com a rede |

**Regras que o código garante**

- **O vídeo nunca é gravado no Biblr.** Passa pela máquina temporária, que é apagada no fim.
- **Tela pública:** só o código e "deu certo" ou "parou". O link da conferência leva o nome do AVP, já público aqui, e o código; só abre para quem tem acesso. O motivo fica no rascunho `registro-de-envios`.
- **Respostas pela função `ask`,** nunca pela entrada padrão. Pergunta nova do `postar.py` fica sem resposta, e tudo para.
- **O código cobre a página inteira e todos os arquivos da pasta do vídeo.** Qualquer mudança depois da conferência para o envio.
- **Data:** para se já passou ou se falta menos de 60 minutos, porque o YouTube [publica na hora](https://developers.google.com/youtube/v3/docs/videos) uma data vencida. O envio tem limite menor que essa folga.
- **Repetição:** três marcas antes do envio, para o arquivo, o título e o dia. O GitHub recusa marca com o mesmo nome. Vídeo postado à mão é reconhecido pelas fichas do AVP.
- **Queda no meio:** a marca fica, e ninguém reenvia. Para tentar de novo, o Founder confere o Studio e, se o vídeo não chegou, apaga as três marcas `video-`, `titulo-` e `dia-` no rascunho.
- **Desligado por padrão,** um por dia. A chave pode ter só `youtube.upload`, e a legenda sobe à mão, ou também `youtube.force-ssl`, e a legenda sobe junto. Qualquer outra permissão para o envio. Decisão do Founder em 01/01/2027; antes, a legenda era sempre à mão (MVP15, tarefa 1).

**Limites**

- O envio já funcionou de verdade uma vez, em 01/01/2027. A legenda e a leitura dos números ainda não: os testes usam respostas inventadas a partir da documentação.
- O registro é um rascunho: se alguém o apagar depois de um envio com sucesso, o programa percebe e para. Se só houve queda, não percebe.
- CTR e impressões não saem pela leitura direta da API, só por um [relatório à parte](https://developers.google.com/youtube/reporting/v1/reports/channel_reports#reach-reports). Ficam no arquivo do Studio.
- Número da API não entra em `resultados.json`. A cada leitura, o rascunho é trocado: a [regra](https://developers.google.com/youtube/terms/developer-policies) manda renovar ou apagar em 30 dias.
- O programa prova que a conta do Founder aprovou, não que foi ele. Veja "Quem aprova" no guia.

**Trava:** a FD-046 do AVP pedia a leitura da tarefa 1 do MVP15 antes de ligar. O Founder ligou em 01/01/2027.
