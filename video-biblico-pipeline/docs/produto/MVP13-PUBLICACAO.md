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
