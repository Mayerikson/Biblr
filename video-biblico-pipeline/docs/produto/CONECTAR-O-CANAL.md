# Conectar o canal Turma do Polvo

**Nada disto foi feito ainda, e não há pressa.** Só comece quando as três condições estiverem prontas:

1. Você leu o resultado da tarefa 1 do MVP15, contas e chaves. **A FD-046 do AVP proíbe ligar o canal antes disso.**
2. A conversa do MVP13 disse que o botão que baixa os números está pronto.
3. Você quer ligar.

 **SEM IA:** são cliques no Google e no GitHub. Não mexe no vídeo de 03/01.

## Antes do primeiro clique

| Pergunta | Resposta |
| --- | --- |
| Quanto custa? | R$ 0. A API do YouTube funciona por [cota diária](https://developers.google.com/youtube/data/getting-started): 100 envios por dia. **Se alguma tela pedir cartão ou faturamento, pare.** Não achei página oficial que garanta por escrito que não vai pedir |
| Que cadastros exige? | Um projeto no Google Cloud, com a conta Google dona do canal. O Google exige [verificação em duas etapas](https://docs.cloud.google.com/docs/authentication/mfa-requirement) |
| Vence em 7 dias? | Não, no [modo pessoal](https://support.google.com/cloud/answer/15549945?hl=en). Pode vencer se ficar [6 meses sem uso](https://developers.google.com/identity/protocols/oauth2) |
| O vídeo fica preso como privado? | Não mais, desde [02/11/2026](https://developers.google.com/youtube/v3/revision_history). O nosso programa envia como privado de propósito |
| Como desligo? | Em [Conexões da conta Google](https://myaccount.google.com/connections), abra o aplicativo e remova o acesso. Desliga as duas partes |

**Permissões, em duas partes separadas:**

| Parte | Permissão | Pode | Não pode |
| --- | --- | --- | --- |
| 1. Leitura | `yt-analytics.readonly` e `youtube.readonly` | Ver números e o nome do canal; ligar o relatório de capa | Enviar, mudar, apagar ou ver receita |
| 2. Envio | `youtube.upload` | Enviar vídeo e capa | Editar ou apagar vídeo e enviar legenda |

A legenda continua à mão: a única permissão comum que a envia também [apaga vídeos para sempre](https://developers.google.com/youtube/v3/docs/captions/insert).

**Regra das chaves:** copie da tela do Google direto para o cofre do GitHub. Nunca no chat, em arquivo, em print ou por e-mail. Se uma escapar, remova o acesso no endereço da tabela e recomece.

## Parte 1: leitura

**A. Criar o aplicativo**

1. Abra a [página do modo pessoal](https://console.cloud.google.com/auth/overview/personal) com a conta dona da Turma do Polvo.
2. Escolha **criar um projeto novo**. Não use um que já exista. Nome sugerido: `turma-do-polvo`.
3. Tipo de aplicativo: **Aplicativo da Web**.
4. Em **URIs de redirecionamento autorizados**, cole `https://developers.google.com/oauthplayground`
5. Aceite os termos e clique em **Continuar**. Aparecem o **ID do cliente** e a **chave secreta**. **Deixe essa janela aberta:** a chave secreta não aparece de novo.

**B. Guardar no cofre**

6. Em outra aba, abra [os ambientes do Biblr no GitHub](https://github.com/Mayerikson/Biblr/settings/environments) e clique em **New environment**. Nome: `youtube-leitura`.
7. Em **Deployment branches and tags**, escolha **Selected branches and tags** e adicione `main`.
8. Em **Environment secrets**, clique em **Add environment secret** e crie dois: `YT_CLIENT_ID` e `YT_CLIENT_SECRET`.

**C. Ligar as duas APIs**

9. Na [biblioteca do Google](https://console.cloud.google.com/apis/library), confira no topo o projeto `turma-do-polvo`.
10. Procure **YouTube Data API v3** e clique em **Ativar**. Faça o mesmo com **YouTube Reporting API**.

**D. Autorizar**

11. Abra o [OAuth Playground](https://developers.google.com/oauthplayground), ferramenta do próprio Google.
12. Clique na engrenagem, marque **Use your own OAuth credentials** e cole o ID e a chave secreta.
13. No passo 1 da tela, em **Input your own scopes**, cole a linha abaixo e clique em **Authorize APIs**:

```text
https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly
```

14. Entre com a mesma conta. Se aparecer uma lista de canais, escolha **Turma do Polvo**. Autorize.
15. No passo 2, clique em **Exchange authorization code for tokens**.
16. Copie o **Refresh token** para o ambiente `youtube-leitura`, com o nome `YT_REFRESH_TOKEN`.

**E. Conferir o canal**

17. No passo 3, deixe **GET**, cole o endereço abaixo e clique em **Send the request**:

```text
https://youtube.googleapis.com/youtube/v3/channels?part=snippet&mine=true
```

18. Procure `"title"` na resposta. **Tem que ser Turma do Polvo.** Se for outro nome ou vier vazio, pare e escreva na conversa: `CANAL ERRADO`.

**F. Ligar o relatório de capa**

19. Troque para **POST**, clique em **Enter request body**, cole o texto abaixo e feche:

```json
{"name": "capa", "reportTypeId": "channel_reach_basic_a1"}
```

20. Cole o endereço abaixo e clique em **Send the request** uma vez só:

```text
https://youtubereporting.googleapis.com/v1/jobs
```

**Terminou quando** a resposta mostrar `200 OK` e um `"id"`. Escreva na conversa: `LEITURA LIGADA`. Não cole a resposta. Os primeiros números saem em [até 48 horas](https://developers.google.com/youtube/reporting/v1/reports).

## Parte 2: envio

**Só depois** da parte 1 funcionando e da sua decisão de parar de postar à mão.

1. No GitHub, crie o ambiente `youtube-envio`, também só para a `main`. Marque **Required reviewers** e escolha você: cada envio para e espera o seu clique em **Approve**.
2. Guarde nele `YT_CLIENT_ID` e `YT_CLIENT_SECRET`, os mesmos da parte 1. Se não tiver mais a chave secreta, crie outra no Google Cloud, em **Clientes**, e troque nos dois ambientes.
3. No Playground, repita os passos 11 a 15 com esta permissão:

```text
https://www.googleapis.com/auth/youtube.upload
```

4. Guarde o **Refresh token** novo no `youtube-envio`, com o nome `YT_REFRESH_TOKEN`.
5. No Google Cloud, em **Clientes**, apague o endereço do Playground do aplicativo. Ele só servia para autorizar.

**Terminou quando** os três segredos aparecerem no `youtube-envio`. Escreva na conversa: `ENVIO LIGADO`. O primeiro teste será um vídeo **privado**, enviado só com a sua autorização e apagado por você no Studio.

## O que ainda não sabemos

- **Conta de marca:** não achei se o modo pessoal aceita canal que fica em uma conta de marca. O passo 18 responde. Se não aceitar, a saída é o modo externo "em produção", que mostra um aviso de aplicativo não verificado.
- **Nomes dos botões:** vieram das páginas de ajuda em inglês, lidas em 31/12/2026. Não vimos as telas, porque pedem login; por isso, não há imagens aqui.
- **Vídeo infantil no relatório de capa:** não achei se os números vêm completos.
