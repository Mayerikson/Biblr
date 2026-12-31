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

- **CTR e impressões da capa saem pela API oficial**, no [relatório de alcance](https://developers.google.com/youtube/reporting/v1/reports/channel_reports#reach-reports). É um arquivo por dia, pedido com antecedência; por isso, ligar o pedido antes do primeiro vídeo. Confirmar a demora, se vale para Shorts e se a consulta direta também já traz esses números: a documentação está confusa.
- **Envio pela API** não fica mais preso como privado desde 02/11/2026, segundo o escopo do MVP7.
- **Armadilha:** com o aplicativo do Google em modo de teste, a permissão vence em 7 dias. Há relatos de dificuldade para sair desse modo em uso pessoal. Resolver antes de prometer piloto automático.
- **Views mudaram em agosto de 2026** e contam desde o primeiro quadro. Para comparar, usar também as visualizações engajadas.

## Cuidados

- Nenhum envio sem o Founder. O padrão continua sendo ensaio.
- **O repositório é público:** chave e número do canal não aparecem em registro de execução nem em anexo. A página de resultados sai em rascunho de Release, visível só para quem tem acesso.
- Conferir na política do YouTube por quanto tempo os dados do próprio canal podem ser guardados.
- O aviso de IA e a marcação infantil vêm do `pacote.json`. Hoje `publish.py` marca sempre "não é para crianças" e "tem IA": corrigir.
- Teste A/B de título e capa é feito no YouTube Studio. Confirmar se já existe pela API antes de prometer.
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
- O envio antigo (`--live`) continua só para a pasta antiga. A única mudança nele: sai sempre privado, mesmo que a configuração diga outra coisa.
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

**Antes das tarefas 2 e 3, ler na página oficial** (a rede da sessão de 31/12/2026 só permitiu a busca):

- comparar com a mediana do canal pode contar como [métrica derivada](https://developers.google.com/youtube/terms/derived-metrics-policy), que depende de aceite do Google;
- estatística guardada na ficha por mais de 30 dias depende do mesmo aceite;
- o [modo pessoal](https://support.google.com/cloud/answer/15544987?hl=en) do Google evitaria a permissão que vence em 7 dias. Falta confirmar se serve para o YouTube e para o canal escolhido.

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

## Passo 2B: ensaio com o polvo de voz final, 31/12/2026

O vídeo do Sandeco, sem passar pelo motor, atravessou o pacote e o ensaio **sem mudar código**. Única falta no ensaio: o APROVO do Founder. Vídeo, capa, dossiê e pacote não estão no GitHub.

| Item | Resultado |
| --- | --- |
| `dossie.json` | Escrito à parte, a partir da legenda: 9 falas, 9 cenas 3D (`GENERATED`), voz e Antares com as ressalvas do ROTEIRO |
| Capa | Três feitas por `pacote.py`, uma entregue: 77,9 de 100. Parte dos pontos foi julgada pelo Claude, não às cegas |
| Textos | Escritos pelo Claude, sem o Gemma. A tarefa 2 do MVP12 não foi testada aqui |
| Horário | Domingo, 03/01/2027, 10h de Brasília. Hipótese |

**Limites**

- O Sandeco não gera `dossie.json`. Sem ele, o ensaio bloqueia; no próximo vídeo será preciso escrever outro.
- O ensaio não confere licença de voz nem se o fato é verdadeiro.
- **Fala 6 trocada pelo Founder em 31/12:** "O sangue azul leva menos oxigênio que o nosso. Ele perde força, e o coração grande dá outro empurrão!". A antiga dizia que o sangue fraco era o motivo dos três corações, ligação que a [Live Science](https://www.livescience.com/how-many-hearts-does-an-octopus-have) trata como engano comum.
- **As nove falas foram conferidas, sem outro erro.** Fontes: Live Science, [Universidade Estadual de Washington](https://askdruniverse.wsu.edu/2018/10/05/dr-universe-happen-3-hearts-one-stopped/) e, para "menos oxigênio", o resumo de um [estudo de 1965](https://journals.physiology.org/doi/abs/10.1152/ajplegacy.1965.209.5.991?journalCode=ajplegacy): cerca de 3 ml por 100 ml de sangue; no nosso, cerca de 20.
- **Conferir a fonte antes de gravar a voz**, não depois: aqui o problema só apareceu ao escrever a descrição.

**Refeito com o vídeo final em 31/12/2026.** O `polvo-leticia-2.mp4` chegou, com o código `a6c288cc899d` igual ao da ficha. O ensaio acima, do vídeo antigo, não vale mais.

| Conferido | Resultado |
| --- | --- |
| Legenda e falas | O texto é igual às nove falas do dossiê, com a fala 6 nova. Os tempos da fala 6 batem com as pausas do som. A voz não foi transcrita |
| Capa | O quadro em 5,733 s é o mesmo da capa: correlação de 0,99 na região do polvo |
| Pacote | Só o `video_sha256` mudou. Capa, título, descrição e horário mantidos |
| Ficha | Aproveitada a do Founder, que já era deste vídeo; preenchidos tipo de gancho, capa e horário. `conferir --para-publicar`: FICHA OK |
| `pacote.py conferir` | PRONTO PARA O SEU APROVO |
| `publicar.py ensaio` | Única falta: o APROVO. Nenhum código mudou |

**Para refazer, se o vídeo mudar de novo**, em `workspace/`, que o Git ignora:

1. Pôr na mesma pasta o vídeo, como `video.mp4`, e a legenda nova. Do `postar-polvo.zip` do Founder, usar `dossie.json`, `pacote.json`, `ficha.json` e `capa.jpg`, renomeada para `capa-2.jpg`.
2. No dossiê, trocar a fala 6 e o `video_sha256`. No pacote, só o `video_sha256`.
3. Criar a ficha de novo com `ficha_video.py criar`, repetindo os dados da antiga; nota e pior defeito são os que o Founder der ao vídeo novo.
4. Conferir se o quadro da capa, em 5,733 s, continua igual, e rodar `pacote.py conferir` e `publicar.py ensaio`. A única falta deve ser o APROVO.

**APROVO do Founder em 31/12/2026,** registrado por `pacote.py aprovar`. O ensaio passou a PRONTO. Nada foi enviado.

**Próximo:** o Founder cria o canal Turma do Polvo e programa o vídeo à mão, com o `COMO-POSTAR.txt`.
