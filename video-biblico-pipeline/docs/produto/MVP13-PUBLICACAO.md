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
