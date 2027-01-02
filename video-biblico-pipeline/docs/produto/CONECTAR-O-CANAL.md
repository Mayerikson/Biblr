# Ligar o envio automático da Turma do Polvo

**O envio está ligado desde 01/01/2027.** O primeiro vídeo enviado foi o dos dedos, com a autorização de teste, que vence em 7 dias. A parte 2 abaixo troca por uma que não vence em 7 dias e acrescenta a legenda e a leitura dos números. **Nada da parte 2 foi ligado ainda.**

**SEM IA:** são cliques no GitHub e no Google. Custa R$ 0. **Se alguma tela pedir cartão ou faturamento, pare.**

## Como funciona depois de ligado

1. A pasta do vídeo entra na `main` do AVP com `video.json` e `nota.txt`. A primeira linha de `nota.txt` é a sua nota; a segunda, se houver, é o que incomodou.
2. O AVP monta o pacote sem IA e cria a página de conferência. Nota abaixo de 4, vídeo repetido ou data vencida param aqui.
3. O botão do Biblr espera. Na tela da execução aparece **Abra a página de conferência antes do Approve**.
4. Abra, confira o código e as seis perguntas. Tudo certo: **Review deployments**, marque `youtube-envio` e clique em **Approve and deploy**. Algo errado: **Reject**.
5. O Biblr refaz o pacote, compara com a página que você viu e envia **privado e agendado**, com a capa e, se a chave permitir, a legenda.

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

**Não use o modo pessoal:** ele só aceita a conta que criou o projeto, e o canal é uma conta separada. O projeto certo é `turma-do-polvo`, do tipo **Externo**.

**A. As duas páginas que o Google pede**

9. Nas [páginas do Biblr](https://github.com/Mayerikson/Biblr/settings/pages), em **Source**, deixe **Deploy from a branch**. Em **Branch**, escolha `paginas` e `/ (root)`. Salve. Em alguns minutos abrem:
   - início: `https://mayerikson.github.io/Biblr/`
   - privacidade: `https://mayerikson.github.io/Biblr/privacidade.html`

**B. Tirar o aplicativo do modo de teste**

10. Em [Branding](https://console.cloud.google.com/auth/branding?project=turma-do-polvo), cole os dois endereços. Em **Domínios autorizados**, adicione `mayerikson.github.io`. Salve.
11. Em [Público-alvo](https://console.cloud.google.com/auth/audience?project=turma-do-polvo), clique em **Publicar aplicativo** e confirme. Não envie para verificação: só você usa.
12. Ative a [YouTube Analytics API](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com?project=turma-do-polvo). A YouTube Data API v3 já está ativada.

**C. Duas autorizações no [Playground](https://developers.google.com/oauthplayground)**

13. No [cliente](https://console.cloud.google.com/auth/clients?project=turma-do-polvo), confira se `https://developers.google.com/oauthplayground` está em **URIs de redirecionamento autorizados**.
14. Na engrenagem do Playground, marque **Use your own OAuth credentials** e cole o ID e a chave secreta.
15. **Envio e legenda.** Em **Input your own scopes**, cole a linha abaixo, clique em **Authorize APIs**, escolha o canal **Turma do Polvo** e marque todas as permissões. Depois, **Exchange authorization code for tokens**. Cole o **Refresh token** em `YT_REFRESH_TOKEN`, no ambiente `youtube-envio` do Biblr, no lugar do antigo:

```text
https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl
```

16. **Números.** Repita com a linha abaixo. Nos [segredos do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/settings/secrets/actions), crie `YT_LEITURA_CLIENT_ID`, `YT_LEITURA_CLIENT_SECRET` e `YT_LEITURA_REFRESH_TOKEN`:

```text
https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly
```

17. Nas [variáveis do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/settings/variables/actions), crie `NUMEROS_DO_CANAL` com o valor `LIGADO`. A leitura passa a rodar sozinha às terças e sextas.

**Autorização feita antes do passo 11 continua vencendo em 7 dias.** Por isso a ordem importa.

## Parte 3: ligar

18. Nas [variáveis do Biblr](https://github.com/Mayerikson/Biblr/settings/variables/actions), crie `BIBLR_ENVIO_YOUTUBE` com o valor `LIGADO`.
19. Pronto. Feito em 01/01/2027.

**Regra das chaves:** da tela direto para o cofre do GitHub. Nunca no chat, em arquivo, em print ou por e-mail.

## Parte 4: Reel no Instagram, no Facebook e no TikTok, pelo Buffer

Pedido do Founder em 01/01/2027: o mesmo Approve do vídeo agenda o Reel. Em 02/01/2027, ele pediu as três redes. Custa R$ 0.

- **O que entra:** `reel.mp4`, em pé e até 100 MB, e `reel.txt`, com o texto do post, na pasta do vídeo. Sem os dois arquivos, nada vai para as redes.
- **Para onde vai:** uma conta de Instagram, uma Página do Facebook e uma conta de TikTok, as que estiverem ligadas no Buffer. Ligar ou desligar é lá. Com duas contas da mesma rede, o robô pula essa rede e avisa.
- **Se uma rede falhar:** as outras continuam. O registro diz em quais entrou e qual faltou; a que faltou se agenda à mão no Buffer.
- **Quando sai:** 15 minutos depois do vídeo no YouTube. A página de conferência mostra o texto, a hora e o link do Reel.
- **Travas:** só agenda depois que o vídeo entrou certo no YouTube. Não posta na hora, não edita e não apaga. Uma tentativa por vídeo; se falhar, o registro diz o motivo e o vídeo continua agendado.
- **Ligar, uma vez só:** em [Settings → API](https://publish.buffer.com/settings/api) do Buffer, crie uma chave com as permissões de ler a conta (`account:read`), ler e criar posts (`posts:read`, `posts:write`) e ler e enviar arquivos (`assets:read`, `assets:write`). Cole no ambiente `youtube-envio` do Biblr com o nome `BUFFER_CHAVE`. Não vi essa tela; os nomes vêm da [documentação](https://developers.buffer.com/guides/authentication.md).
- **Limite do plano grátis:** 10 posts esperando por canal. Quando um sai, abre uma vaga.
- **Status do WhatsApp:** continua à mão; não tem caminho oficial.
- **Provado:** em 02/01/2027, com a gota, o robô agendou no Instagram. **Ainda não provado:** o robô no Facebook e no TikTok, testado só com um Buffer de mentira. A primeira vez real será o próximo vídeo.

## Quando vencem e como desligar

**Você não precisa guardar as datas:** o AVP abre uma tarefa no GitHub 14 dias antes de as duas chaves de 90 dias vencerem.

| Chave | O que pode | Vence | Como desligar |
| --- | --- | --- | --- |
| `AVP_LEITURA` | Ler os arquivos do AVP, todos eles. Não grava | 90 dias depois de criada | [Suas chaves](https://github.com/settings/personal-access-tokens) → a chave → **Delete** |
| `BIBLR_BOTAO` | Iniciar, cancelar e desligar automações do Biblr. O GitHub não tem permissão só para iniciar. Não aprova, não muda código e não lê segredo | 90 dias depois de criada | O mesmo lugar |
| `YT_REFRESH_TOKEN` | Enviar vídeo e capa. Com a permissão da legenda, **também poderia editar e apagar vídeos**; o programa não tem código para isso, e a chave só existe depois do Approve | Em teste, 7 dias. Com o aplicativo publicado, só com [6 meses sem uso](https://developers.google.com/identity/protocols/oauth2) ou quando você remove | [Conexões da conta Google](https://myaccount.google.com/connections) → o aplicativo → remover acesso |
| `BUFFER_CHAVE` | Agir na sua conta do Buffer, em todas as redes ligadas lá. O programa só agenda o Reel, e a chave só existe depois do Approve | Não sei | Settings → API, no Buffer |
| `YT_LEITURA_REFRESH_TOKEN` | Só ver os números do canal. Não envia nem apaga | Igual à de cima | O mesmo lugar |

- **Parar tudo na hora:** troque a variável `BIBLR_ENVIO_YOUTUBE` para `DESLIGADO`. Execução já aprovada não lê a troca: cancele em **Actions**.
- Vídeo já agendado continua agendado: tire no YouTube Studio.
- Chave vencida não causa estrago: o envio para, e você cria outra pelos mesmos links.

## Quem aprova: a verdade

- **O Claude nunca aprova.** É regra, escrita no `AGENTS.md` desta pasta.
- **O GitHub impede?** Só em parte. Aprovar pela API exige a permissão [**Deployments**](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens). A chave do botão não tem essa permissão. O Claude usa a sua conta por um aplicativo, e eu não consigo ver daqui as permissões dele.
- **Como você confere:** em [aplicativos instalados](https://github.com/settings/installations), abra **Claude → Configure** e leia a lista de permissões. Sem "deployments" com escrita, o GitHub barra o Claude. Com ela, a única trava total é tirar o Biblr da lista de repositórios do Claude enquanto houver envio esperando.
- **O que o programa prova:** que houve um Approve da sua conta nesta execução. Ele não sabe quem clicou.
- Cada Approve fica registrado na página da execução. Se aparecer um que você não deu, desligue tudo pela tabela acima.

## Os números do canal

Ficam no rascunho `numeros-do-canal`, nas Releases do AVP. CTR e impressões da capa não saem por aqui: só no YouTube Studio. Repositório privado não tem Approve nos planos comuns, então qualquer automação do AVP alcança esta chave; por isso ela só lê. **Se desligar a leitura, apague esse rascunho:** os dados da API não podem ficar mais de 30 dias.

## O que ainda não sabemos

- **Publicar o aplicativo:** não sei se o Google aceita o endereço `github.io` sem outra prova. Se recusar, o modo de teste continua funcionando, com autorização nova a cada 7 dias.
- **Legenda:** o envio dela foi testado só com um YouTube de mentira. Se falhar, o vídeo sobe igual e o registro avisa.
- **Nomes dos botões:** vieram das páginas de ajuda em inglês. Não vi as telas, porque pedem login.
- **Canal errado:** a permissão de envio não deixa ler o nome do canal antes. O programa confere na resposta do envio; se for outro, o vídeo fica privado lá, e ele avisa.
