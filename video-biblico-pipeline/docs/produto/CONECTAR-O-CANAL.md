# Ligar o envio automático da Turma do Polvo

**Nada disto foi ligado.** Só comece quando as quatro condições estiverem prontas:

1. Você leu a tarefa 1 do MVP15, contas e chaves. **A FD-046 do AVP proíbe ligar antes disso.**
2. Você decidiu se o canal terá uma conta Google só dele. Essa resposta está pendente no AVP.
3. Você juntou (merge) a PR do Biblr e, depois dela, a do AVP.
4. Você quer ligar.

**SEM IA:** são cliques no GitHub e no Google. Custa R$ 0. **Se alguma tela pedir cartão ou faturamento, pare.**

## Como funciona depois de ligado

1. A pasta do vídeo entra na `main` do AVP com `video.json` e `nota.txt`. A primeira linha de `nota.txt` é a sua nota; a segunda, se houver, é o que incomodou.
2. O AVP monta o pacote sem IA e cria a página de conferência. Nota abaixo de 4, vídeo repetido ou data vencida param aqui.
3. O botão do Biblr espera. Na tela da execução aparece **Abra a página de conferência antes do Approve**.
4. Abra, confira o código e as seis perguntas. Tudo certo: **Review deployments**, marque `youtube-envio` e clique em **Approve and deploy**. Algo errado: **Reject**.
5. O Biblr refaz o pacote, compara com a página que você viu e envia **privado e agendado**. Suba a legenda à mão no YouTube Studio.

**Deu "parou"?** O motivo está no rascunho `registro-de-envios`, em [Releases do Biblr](https://github.com/Mayerikson/Biblr/releases). Só quem grava no repositório vê.

## Parte 1: GitHub

**A. A sala trancada do envio**

1. Abra [os ambientes do Biblr](https://github.com/Mayerikson/Biblr/settings/environments), clique em **New environment** e digite `youtube-envio`.
2. Marque **Required reviewers** e escolha você. Deixe **Prevent self-review** desmarcado: o pedido sai com a sua conta, e essa opção impediria o seu clique.
3. Desmarque **Allow administrators to bypass configured protection rules**.
4. Em **Deployment branches and tags**, escolha **Selected branches and tags** e adicione só `main`. Salve.

Se faltar um destes três ajustes, o botão para antes de pedir o Approve.

**B. As duas chaves do GitHub**

5. Abra [a chave que só lê o AVP](https://github.com/settings/personal-access-tokens/new?name=avp-so-leitura&expires_in=90&contents=read). Em **Repository access**, escolha **Only select repositories** e marque só `ai-venture-powerhouse`. Gere e copie.
6. No ambiente `youtube-envio`, em **Environment secrets**, crie `AVP_LEITURA` e cole.
7. Abra [a chave que inicia o botão](https://github.com/settings/personal-access-tokens/new?name=biblr-botao&expires_in=90&actions=write). Marque só `Biblr`. Gere e copie.
8. Nos [segredos do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/settings/secrets/actions), crie `BIBLR_BOTAO` e cole.

## Parte 2: Google

9. Abra a [página do modo pessoal](https://console.cloud.google.com/auth/overview/personal) com a conta dona do canal. Crie um projeto **novo**, `turma-do-polvo`, com o tipo **Aplicativo da Web**.
10. Em **URIs de redirecionamento autorizados**, cole `https://developers.google.com/oauthplayground`. Continue e deixe aberta a janela com o ID e a chave secreta.
11. Na [biblioteca](https://console.cloud.google.com/apis/library), com esse projeto no topo, ative a **YouTube Data API v3**.
12. Abra o [OAuth Playground](https://developers.google.com/oauthplayground), clique na engrenagem, marque **Use your own OAuth credentials** e cole o ID e a chave secreta.
13. Em **Input your own scopes**, cole a linha abaixo, clique em **Authorize APIs** e escolha o canal **Turma do Polvo**:

```text
https://www.googleapis.com/auth/youtube.upload
```

14. Clique em **Exchange authorization code for tokens**.
15. No ambiente `youtube-envio` do Biblr, crie `YT_CLIENT_ID`, `YT_CLIENT_SECRET` e `YT_REFRESH_TOKEN` (o **Refresh token**).

## Parte 3: ligar

16. Nas [variáveis do Biblr](https://github.com/Mayerikson/Biblr/settings/variables/actions), crie `BIBLR_ENVIO_YOUTUBE` com o valor `LIGADO`.
17. Escreva na conversa: `ENVIO LIGADO`. O primeiro teste é um vídeo com data distante, que você aprova e depois apaga no Studio.

**Regra das chaves:** da tela direto para o cofre do GitHub. Nunca no chat, em arquivo, em print ou por e-mail.

## Quando vencem e como desligar

| Chave | O que pode | Vence | Como desligar |
| --- | --- | --- | --- |
| `AVP_LEITURA` | Ler os arquivos do AVP, todos eles. Não grava | 90 dias depois de criada | [Suas chaves](https://github.com/settings/personal-access-tokens) → a chave → **Delete** |
| `BIBLR_BOTAO` | Iniciar, cancelar e desligar automações do Biblr. O GitHub não tem permissão só para iniciar. Não aprova, não muda código e não lê segredo | 90 dias depois de criada | O mesmo lugar |
| `YT_REFRESH_TOKEN` | Só `youtube.upload`: enviar vídeo e capa. Não edita nem apaga | **Não tem data marcada.** Cai com [6 meses sem uso](https://developers.google.com/identity/protocols/oauth2) ou quando você remove | [Conexões da conta Google](https://myaccount.google.com/connections) → o aplicativo → remover acesso |

- **Parar tudo na hora:** troque a variável `BIBLR_ENVIO_YOUTUBE` para `DESLIGADO`. Execução já aprovada não lê a troca: cancele em **Actions**.
- Vídeo já agendado continua agendado: tire no YouTube Studio.
- Chave vencida não causa estrago: o envio para, e você cria outra pelos mesmos links.

## Quem aprova: a verdade

- **O Claude nunca aprova.** É regra, escrita no `AGENTS.md` desta pasta.
- **O GitHub impede?** Só em parte. Aprovar pela API exige a permissão [**Deployments**](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens). A chave do botão não tem essa permissão. O Claude usa a sua conta por um aplicativo, e eu não consigo ver daqui as permissões dele.
- **Como você confere:** em [aplicativos instalados](https://github.com/settings/installations), abra **Claude → Configure** e leia a lista de permissões. Sem "deployments" com escrita, o GitHub barra o Claude. Com ela, a única trava total é tirar o Biblr da lista de repositórios do Claude enquanto houver envio esperando.
- **O que o programa prova:** que houve um Approve da sua conta nesta execução. Ele não sabe quem clicou.
- Cada Approve fica registrado na página da execução. Se aparecer um que você não deu, desligue tudo pela tabela acima.

## Opcional: ler os números do canal

Não é preciso para enviar. O arquivo do YouTube Studio continua servindo e é o único que traz CTR e impressões da capa.

1. No mesmo projeto do Google, ative também a **YouTube Analytics API**.
2. No Playground, repita os passos 12 a 14 com estas permissões, só de leitura:

```text
https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly
```

3. Nos segredos do **AVP**, crie `YT_LEITURA_CLIENT_ID`, `YT_LEITURA_CLIENT_SECRET` e `YT_LEITURA_REFRESH_TOKEN`.
4. No AVP, em **Actions → Ler números do canal**, clique em **Run workflow**. Os números ficam no rascunho `numeros-do-canal` das Releases do AVP.

**Limite:** repositório privado não tem Approve nos planos comuns. Qualquer automação do AVP alcança esta chave. Ela só vê números; não envia nem apaga.

## O que ainda não sabemos

- **Conta de marca:** não achei se o modo pessoal aceita canal que fica em uma conta de marca.
- **Nomes dos botões:** vieram das páginas de ajuda em inglês. Não vi as telas, porque pedem login.
- **Canal errado:** a permissão de envio não deixa ler o nome do canal antes. O programa confere na resposta do envio; se for outro, o vídeo fica privado lá, e ele avisa.
