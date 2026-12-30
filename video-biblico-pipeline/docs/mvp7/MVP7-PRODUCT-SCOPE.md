# Biblr MVP 7: escopo do produto

**Data:** 29/12/2026 · **Situação:** escopo proposto; o merge desta PR pelo fundador registra o aceite.

**Decisão do fundador em 29/12/2026:** MVP 4 e MVP 7 seguem em paralelo. O MVP 4 não é pausado.

**Limites desta PR:** somente documentação. Não altera código, MVP 4, orçamento (R$ 0) nem autoriza publicação. O AVP ainda registra uma única entrega ativa; o desenvolvimento do MVP 7 começa depois que a exceção for integrada lá.

Ideias e origem de cada uma: [registro de ideias](MVP7-IDEA-REGISTER.md).

## Conclusão

**O Biblr já tem a maior parte do motor. Falta fechar o ciclo: terminar um vídeo aprovado, publicar, medir e repetir.** O MVP 7 deve juntar as peças prontas em um produto com botão, não começar outro motor.

Três fatos sustentam essa conclusão:

- **O botão já existe em versão inicial.** O Estúdio, no GitHub, transforma um título e duas frases em um curta. Ele não usa o Claude nem chaves de API e custou R$ 0 nos três testes.
- **O visual que você aprovou também existe.** As 9 cenas em mapa animado (estilo Atlas) receberam nota 4. Somam 55 segundos e estão sem som desde 25/12.
- **Nada foi publicado.** Não encontrei registro de vídeo no ar, público medido ou receita do Biblr.

**Recomendação:** o Biblr continua sendo o núcleo. Do Sandeco entram o método e as funções que faltam, principalmente pesquisa de demanda, som, fila, Instagram e análise. O Antares original serve de comparação, em uma pasta separada.

## O que você já tem

A base técnica é sólida: 2.533 testes passaram nesta auditoria e a demonstração gerou um vídeo de 42 segundos, da pauta ao arquivo final.

| MVP | O que era para ser | O que ficou | Situação |
| --- | --- | --- | --- |
| 1 | Vídeo ilustrado com narração | Pesquisa, roteiro, aprovação, voz, legenda e montagem | Congelado como prova de conceito |
| 2 | Vídeo com movimento | Estúdio automático, formato vertical, trava de direitos e testes de vídeo por IA | Encerrado sem o resultado: você descreveu como apresentação de slides |
| 3 | Primeiro produto completo | Tema, roteiro, storyboard e 9 cenas Atlas com nota 4 | Encerrado em 30/12; o áudio passou para a etapa 1 |
| 4 | Pessoas em movimento | Um clipe de 5 s com nota 4; prévia de 25 s com nota 3,8, reprovada | Ativo até 10/01/2027; 5 de 12 marcos e nenhum dos 4 vídeos completos |

### Peças que devem ser reaproveitadas

| Peça | Onde está | Uso no MVP 7 |
| --- | --- | --- |
| Estúdio | `.github/workflows/studio.yml` | Base do botão |
| Atlas | `scripts/mvp3_atlas.py` | Só quando um mapa ajudar a explicar |
| Piloto automático e limites | `vbp/autopilot.py`, `vbp/autonomy.py` | Rodar sozinho dentro de teto e prazo |
| Orçamento e registro de custo | `vbp/budget.py` | Custo antes e depois de cada vídeo |
| Sinais de tema | `market_signals.py`, `youtube_signals.py` | Início do modo automático |
| Envio ao YouTube | `vbp/publish.py` | Publicação privada ou agendada; envio real ainda não comprovado |

## Por que houve retrabalho

**O problema principal não foi falta de código. Foi trocar de rumo antes de terminar um vídeo.**

1. **Prioridade instável.** Entre 15 e 25/12, a entrega principal mudou sete vezes entre ICS e as fases do Biblr.
2. **Fases abertas sobre fases incompletas.** O MVP 4 começou com as 9 cenas aprovadas do MVP 3 ainda sem som.
3. **Preparação maior que produção.** O Biblr tem 397 PRs, 350 delas integradas, e cerca de 290 mil palavras de documentação. O vídeo mais longo que encontrei registrado tem cerca de 87 segundos.
4. **Teste técnico confundido com qualidade.** Um arquivo pode passar em todos os testes e ainda parecer slide. Quem decide é a sua nota.
5. **Ideias demais no mesmo funil.** O portfólio guarda dezenas de lotes de ideias. Elas estão bem registradas, mas não devem entrar no MVP 7 sem trocar de lugar com outra coisa.

### Regras para não repetir

- Só duas frentes ao mesmo tempo, MVP 4 e MVP 7, por decisão sua de 29/12. Nenhuma terceira até uma delas ser aceita ou encerrada.
- Nenhuma função nova sem um vídeo que precise dela.
- Cada etapa termina com algo que você assiste, usa ou mede.
- Depois de duas notas abaixo de 4 no mesmo estilo, parar e decidir antes da terceira tentativa.

## Onde o Sandeco encurta o caminho

**O Antares é um atalho para operar o canal. Ele não resolve sozinho o visual.** O padrão dele usa vídeos de banco, imagens e cartelas, o que pode repetir a sensação de slides do MVP 2. Os mapas do Terra Ledger vieram de uma base de animação criada à parte (p. 79 do livro).

| Função | Biblr hoje | Antares | Decisão |
| --- | --- | --- | --- |
| Roteiro, aprovação, montagem e legenda | Tem | Tem | Manter o Biblr |
| Orçamento, direitos e histórico | Tem | Mais simples | Manter o Biblr |
| Visual | Cenas reais com movimento, nota 4 em 30/12 | Vídeos de banco e cartelas | Usar o estilo híbrido; Atlas vira recurso de apoio |
| Medir o estilo de referências | Não encontrei | Tem | Trazer o método |
| Procura no YouTube e vídeos fora da curva | Coleta parcial | Tem | Trazer o método |
| Música e efeitos sonoros | Só som ambiente | Tem | Trazer o método |
| Short e vídeo longo do mesmo roteiro | Um formato por vez | Tem | Trazer o método |
| Capa e notas de título | Parcial | Tem | Completar |
| Fila e estoque de vídeos | Não encontrei | Tem | Trazer o método |
| Reels e Stories | Não encontrei | Tem | Trazer depois do YouTube |
| Comentários e análise do canal | Só contratos | Tem | Trazer após publicar |

**Como usar sem criar outro retrabalho:** produzir o mesmo tema no Antares, no Estúdio e no Atlas. Você dá as notas sem saber qual é qual. Só entra no Biblr a função que vencer ou preencher uma lacuna.

Trazer o método significa escrever a nossa implementação. Os textos e agentes do Antares ficam fora do repositório, que é público. Usar o código original depende da autorização por escrito do Sandeco.

## Escopo do MVP 7

**Produto:** um estúdio em que você escolhe o tema, o formato e o limite de gasto, aperta Produzir, aprova e publica. O tema é livre; conteúdo bíblico é apenas uma das opções.

### MVP 4 e MVP 7 em paralelo

| Frente | Responsabilidade | Limite |
| --- | --- | --- |
| MVP 4 | Provar pessoas em movimento com qualidade | Até 10/01/2027, com as horas e regras já definidas |
| MVP 7 | Construir o produto, do tema à medição | Etapas e critérios deste escopo |

O MVP 7 não espera pelo MVP 4. Se o MVP 4 for aprovado, o movimento entra como mais um estilo visual. Cada frente usa a própria branch e não altera os arquivos da outra. Peças comuns mudam em uma PR separada, para evitar conflito.

### Dois modos

|  | Você escolhe | O sistema escolhe |
| --- | --- | --- |
| Tema | Você escreve o pedido | Ele sugere três temas, com evidência e motivo |
| Formato | Short, 10, 30 ou 60 minutos | Ele recomenda; você pode trocar |
| Custo | Mostrado antes de produzir | Mostrado antes de produzir |
| Sua decisão | Roteiro e vídeo final | Tema, roteiro e vídeo final |

### O que a tela precisa mostrar

- Tema, formato, estilo, voz e teto de gasto.
- Custo e tempo previstos e, no fim, os reais.
- Etapa atual e o motivo de qualquer parada.
- Vídeo, fontes, licenças e botão para refazer só uma cena.
- Botões separados para aprovar e publicar.

### Dentro do MVP 7

- Shorts e vídeos de 10 minutos.
- YouTube primeiro; cortes para Instagram e TikTok depois que o YouTube funcionar.
- Benchmark de voz, imagem e texto por nota, custo e tempo.
- Medição dos vídeos publicados e recomendação para o próximo.

### Fora por enquanto

- Vídeos de 30 a 120 minutos, até os de 10 minutos serem aceitos.
- Pessoas geradas por IA como base do vídeo.
- Comentários automáticos, publicação automática no Bilibili e banda virtual.
- Venda do sistema para outros clientes.

**Resultado esperado:** você consegue produzir e publicar um vídeo de qualquer tema sem abrir uma conversa com o Claude e sabe quanto ele custou.

### Regra de custo

**O produto precisa funcionar do tema ao vídeo sem assinatura nem API paga.** Ele usa modelos de IA, mas abertos e gratuitos. Pagar é uma opção para melhorar, nunca uma condição para produzir.

| Nível | Quando usar | O que muda |
| --- | --- | --- |
| Grátis (padrão) | Sempre, desde o primeiro vídeo | Modelos abertos rodando no computador; teto de R$ 0 |
| Econômico | Uma tarefa reprovou no grátis e um pago barato foi melhor no benchmark | Só essa tarefa é paga, com teto por vídeo |
| Investimento | O canal ou um cliente já paga a conta | Modelos melhores nas tarefas que mais afetam o resultado |

**Proposta para subir de nível:** três dos últimos cinco vídeos acima da mediana do canal, ou uma encomenda paga que cubra o custo. O sistema recomenda; você autoriza o valor. Sem autorização, continua no grátis.

### Benchmark por tarefa

Não existe uma IA melhor para tudo. Cada tarefa tem seu próprio teste, titular e reserva.

| Tarefa | Opção inicial gratuita | O que o teste mede |
| --- | --- | --- |
| Roteiro | Gemma 4 12B | Fatos, gancho, português e duração |
| Imagem | FLUX.2 klein 4B | Fidelidade ao pedido, defeitos e tempo |
| Cenas | Acervos livres: Wikimedia, NASA, iNaturalist e Openverse; FLUX.2 no que faltar | Combinação com a fala, beleza e licença |
| Voz | Thiago, do ZONOS3-Mini | Naturalidade, limpeza do som e sua nota |
| Legenda e montagem | Código e FFmpeg | Sincronia e erros |
| Escolha do tema | Regras sobre dados públicos | Acerto contra a sua escolha manual |

1. As opções recebem o mesmo pedido.
2. Quem não tem uso comercial permitido sai antes do teste.
3. O sistema mede qualidade, tempo e custo; você ouve ou assiste sem saber qual é qual.
4. Vence a mais barata que atingir nota 4. A segunda vira reserva.
5. O teste se repete só quando a titular falha, muda de regra ou surge uma candidata relevante.

**Lacuna fechada em 30/12:** a voz Thiago, gratuita e com licença comercial, foi escolhida como voz do canal. Kokoro (3,2) e VoxCPM2 (rouca) saíram.

### O que pode e o que não pode usar

| Pode | Só com condição | Não pode |
| --- | --- | --- |
| Código do Biblr, Atlas e FFmpeg | Código original do Antares: autorização escrita do Sandeco | Depender de Claude, ChatGPT ou outra assinatura para produzir |
| [Gemma 4](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html), [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) e [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), todos com licença Apache 2.0 | APIs com cota grátis: apenas como reserva, porque o limite pode mudar | Modelo ou material sem licença comercial, como o FLUX.2 klein 9B |
| Métodos do Antares, reescritos por nós | Llama: conferir a licença da versão escolhida | Copiar vídeo, voz, música ou texto de outro canal |
| Mídia própria, domínio público e licenças comerciais registradas | Voz Charon e LTX: resolver as pendências de direitos | Material pago ou segredo no repositório público |
| Tendências obtidas por fontes permitidas | Pexels e bancos parecidos: conferir as regras de uso | Gastar ou publicar sem a sua autorização |

### Papéis e Git

| Papel | Quem | Responsabilidade |
| --- | --- | --- |
| Fundador e PO | Você | Prioridade, orçamento, notas, aceite e merge |
| Desenvolvimento | Claude durante a construção; outra IA ou pessoa pode assumir | Código, testes e guia |
| Verificação | Testes automáticos e uma revisão separada | Procurar falhas antes do seu aceite |

1. Uma tarefa descreve o que você poderá fazer quando ela terminar.
2. Ela ganha uma branch e uma PR pequena.
3. Os testes passam e você recebe uma demonstração.
4. Você aceita ou pede ajuste. Só você integra na versão principal.

Para evitar excesso de documentação, o MVP 7 terá um escopo, um quadro de tarefas e um guia de uso. Cada PR deve apontar para uma etapa deste escopo.

### Histórias que definem o produto

- Escrevo um tema, escolho o formato e recebo um vídeo pronto para revisar.
- Aperto Automático e recebo três temas com motivo, custo e risco.
- Vejo qual IA fará cada tarefa e posso trocar.
- Defino um teto; ao atingir, o sistema para e explica.
- Corrijo uma cena sem refazer o vídeo inteiro.
- Publico depois de aprovar ou autorizo o piloto automático dentro de limites que defini.
- Fico sem a IA principal e ainda termino o vídeo com a reserva.

### Onde vai rodar

A tela será feita em Streamlit, aproveitando a base que já existe no ICS. Ela abre no navegador e a produção roda separada, no seu computador. O Atlas é a base porque usa processador comum. Seu computador não tem uma placa de vídeo adequada para gerar vídeo por IA em tempo útil; imagens e texto locais ainda precisam ter o tempo medido nele.

O Estúdio gratuito no GitHub continua útil para testes. Antes de usá-lo como fábrica diária, é preciso confirmar se as regras e os limites do GitHub permitem.

O Render gratuito pode mostrar o painel mais tarde, mas [desliga após 15 minutos sem acesso e perde os arquivos locais](https://render.com/docs/free.md). Por isso, ele não serve para produzir ou guardar vídeos. Vercel e Lovable ficam fora: seriam outra tela para manter, sem resolver a produção.

### Como o sistema mede a qualidade

**Nenhum número sozinho garante um bom vídeo.** O sistema elimina defeitos, estima a qualidade, aprende com as suas notas e confirma com o público.

| Camada | O que verifica | Quem mede | Situação |
| --- | --- | --- | --- |
| 1. Técnica | Som sincronizado, volume, duração, legenda legível e arquivo íntegro | Código | Já existe em parte |
| 2. Conteúdo | Fatos com fonte, tema cumprido, gancho, repetição e português | Código e IA gratuita | Existe em parte |
| 3. Imagem e movimento | Tempo parado, defeitos, continuidade, texto cortado e imagem fora do assunto | Código e IA que analisa quadros | A completar |
| 4. Gosto | Se você assistiria até o fim e publicaria | Sua nota de 1 a 5 | Começa com as notas já dadas |
| 5. Público | Retenção, cliques, inscritos e vendas | Dados do canal | Só depois de publicar |

**Falha crítica bloqueia o vídeo, mesmo com nota média alta.** São críticas: erro de fato, falta de direito de uso, áudio defeituoso, texto ilegível ou imagem gravemente errada.

Sem falha crítica, a nota inicial proposta é: história 30%, imagem e movimento 30%, voz e som 20%, título e capa 10%, originalidade 10%. Os pesos mudam depois, conforme as suas notas e a retenção.

### Como saber se a nota automática é confiável

1. O sistema dá a nota antes de você, e ela fica escondida.
2. Você avalia o mesmo vídeo.
3. O sistema compara as duas notas e registra onde errou.
4. Depois de 20 vídeos avaliados, verificamos se ele deixou passar algum que você reprovaria.
5. Ele só ganha autonomia se não deixar passar falha crítica e errar no máximo um dos 20.

Esses limites são uma proposta inicial. Vinte vídeos ainda são poucos, então a conferência continua por amostra.

### Piloto automático

| Nível | O que faz sozinho | O que depende de você |
| --- | --- | --- |
| 1. Assistido | Pesquisa, produz e mede | Aprovar o roteiro e publicar |
| 2. Com veto | Agenda o vídeo | Cancelar antes do horário, se quiser |
| 3. Automático | Escolhe, produz, agenda e publica | Definir as regras e conferir amostras |

Você define dias, horários, linha editorial, formatos, assuntos proibidos, teto de gasto e quantidade máxima. O ciclo é:

1. Procurar temas e comparar procura, concorrência, risco e tempo de produção.
2. Separar temas urgentes de temas atemporais. Se não houver tempo para produzir bem, descartar o urgente.
3. Produzir antes e manter um estoque de vídeos atemporais.
4. Medir a qualidade e refazer apenas a parte com defeito, no máximo duas vezes.
5. Agendar somente o que passar. Se nada passar, não publicar naquele dia.
6. Ler os resultados e ajustar a próxima escolha.

**O automático completo só é liberado se:** a nota automática estiver confiável, 12 vídeos tiverem sido publicados sem problema grave, os direitos estiverem resolvidos e o envio ao YouTube funcionar como público.

**Ele para sozinho se:** houver reclamação de direitos, erro de fato, falha de publicação, teto atingido ou queda forte de qualidade. Assuntos de saúde, finanças, política, crianças e notícias sensíveis sempre exigem a sua aprovação.

O computador precisa estar ligado para produzir. Um vídeo já agendado no YouTube pode sair com ele desligado.

### Idiomas e mercados

**É o mesmo motor e o mesmo projeto.** Idioma e mercado são duas escolhas na tela, preparadas desde a primeira versão e liberadas uma por vez.

| Escolha | Exemplo | O que muda |
| --- | --- | --- |
| Mercado da pesquisa | Brasil, Estados Unidos, México, China ou Rússia | Onde procurar temas e fontes |
| Idioma do vídeo | Português, inglês, espanhol, russo ou chinês | Roteiro, voz, legenda, textos, título e capa |

As duas são independentes: um tema encontrado na China pode virar um vídeo em inglês ou português.

**O idioma deve ser escolhido antes do roteiro.** Traduzir só no fim costuma perder ritmo, gancho e referências locais. Um vídeo aprovado também terá o botão **Criar versão em outro idioma**, que reaproveita pesquisa, mapas e imagens sem texto e refaz o restante.

| Ordem | Uso | Condição para liberar |
| --- | --- | --- |
| 1. Português | Ajustar o motor e a nota de qualidade | Etapa 2 aceita |
| 2. Inglês | Primeira expansão | Três vídeos aprovados também por alguém fluente |
| 3. Espanhol | Segunda expansão | Inglês funcionando e nova revisão por alguém fluente |
| China | Descobrir temas, sem publicar lá | Fonte permitida e fatos confirmados em outra fonte |

- **Pesquisa:** pode ler fontes em qualquer idioma desde o início, sempre com a origem registrada.
- **Canais:** começar com um canal por idioma. Assim, público, título e resultados não se misturam.
- **Áudio próprio no mesmo vídeo:** usar mais tarde, quando o canal tiver acesso ao [recurso de vários idiomas do YouTube](https://support.google.com/youtube/answer/13338784?hl=en).
- **Qualidade:** cada idioma tem seu benchmark de texto e voz. Uma nota boa em português não aprova o inglês.
- **China:** o Baidu não oferece API aberta para o índice de buscas, segundo o levantamento de 19/12. Usar apenas exportação manual ou fontes autorizadas.

**Russo:** faz parte dos cinco idiomas planejados (PRs #98 e #169), mas não é prioridade de receita. Os anúncios do YouTube estão suspensos para quem assiste na Rússia. Pode valer para falantes de russo em outros países, se os dados mostrarem público suficiente. A voz Kokoro não cobre russo.

**Taiwan:** é um candidato melhor que a China para começar em chinês, porque dá para usar o YouTube. Exige chinês tradicional, que ainda não está entre os cinco idiomas do código, e revisão de alguém fluente.

**Situação atual:** o Biblr já tem planejamento para português, inglês, espanhol, chinês e russo. A voz local e o envio ao YouTube ainda estão fixos em português, e nenhuma tradução é feita automaticamente.

### Vozes

O Biblr já tem 11 perfis: didático, documentário, emotivo, humor, infantil e jovem para Shorts, com opções masculinas e femininas, além da Charon. A voz é escolhida pelo tipo de vídeo e fica fixa em cada canal, para o público reconhecer.

| Nível | Candidatas | Situação |
| --- | --- | --- |
| Grátis no computador | **Thiago (ZONOS3-Mini), voz do canal** | Aprovada em 30/12; a empresa não informa quem é o locutor |
| Reprovadas | Kokoro, VoxCPM2, Qwen3-TTS e Chatterbox | Robotizada ou rouca, segundo as suas notas |
| Grátis com limite | Charon, pelo Gemini | Nota 4; uso comercial pendente |
| Paga | Google Cloud, Azure, ElevenLabs e Fish | Só se vencer o benchmark e houver teto aprovado |

Cada voz recebe nota de naturalidade, emoção, pronúncia e limpeza do som. A pronúncia pode ser corrigida sem mudar a legenda. Nenhuma voz de pessoa real é clonada sem autorização.

### Linha editorial do canal

Cada canal tem uma ficha curta, aprovada por você, que todo roteiro precisa seguir:

- Para quem é e o que a pessoa ganha ao assistir.
- Assuntos aceitos, assuntos proibidos e fontes permitidas.
- Tom, voz, estilo visual e estrutura preferida.
- O que torna o vídeo diferente dos concorrentes.
- Como cada vídeo leva ao próximo.

### Como contar a história

**Cada vídeo responde a uma pergunta principal.** O título faz a promessa, o gancho mostra que ela é real, o meio aumenta o interesse e o clímax entrega a resposta.

| Parte | Vídeo de 10 minutos | Short de 45 segundos | Função |
| --- | --- | --- | --- |
| Gancho | 0 a 30 s | 0 a 3 s | Mostrar o fato mais intrigante, já em movimento |
| Conflito | 30 s a 2 min | 3 a 12 s | Explicar o que está em jogo |
| Progressão | 2 a 7 min | 12 a 32 s | Cada bloco traz uma descoberta e abre a próxima pergunta |
| Clímax | 7 a 9 min | 32 a 40 s | Entregar a resposta ou virada principal |
| Fechamento | 9 a 10 min | 40 a 45 s | Dar sentido e levar ao próximo vídeo |

Os tempos são ponto de partida. A história manda, sem esticar o vídeo.

**Regras do roteiro**

1. Sem saudação, vinheta ou pedido de inscrição no começo.
2. Todo gancho precisa ser respondido. Suspense falso ou fato inventado reprova.
3. Cada cena acrescenta informação, emoção ou consequência. Repetição sai.
4. Imagem, música e silêncio mudam junto com a história, não por enfeite.
5. No longo, um pequeno resultado aparece antes dos dois minutos, para a pessoa não esperar até o fim.
6. O pedido de ação vem depois da entrega, em uma frase.

**Por que alguém mostraria para outra pessoa?** O roteiro precisa completar: “Eu mandaria este vídeo para \_\_\_ porque \_\_\_”. Vale surpresa, utilidade, identificação ou um bom assunto para conversar. Se não houver resposta, a ideia volta.

Antes de produzir, o sistema verifica se o gancho tem resposta, onde está o clímax e quais blocos se repetem. Depois de publicar, compara o roteiro com a curva de retenção:

| Na retenção | O que revisar |
| --- | --- |
| Queda até 30 s | Promessa e gancho |
| Queda em um ponto | A cena exata, o ritmo ou uma explicação longa |
| Pico | Trecho revisto ou compartilhado; candidato a corte e novo vídeo |
| Queda antes do clímax | Demora para entregar |

Isso reúne o que você já tinha registrado: atos e clímax (11º lote de ideias do AVP), classificação de ganchos (Biblr #211), formatos virais (#346) e o gancho aprovado do MVP 3.

### Título, thumbnail e palavras-chave

**A embalagem vem antes da produção.** Se não houver um título e uma imagem que prometam algo claro e verdadeiro, o tema não é produzido.

1. O sistema encontra as palavras que o público usa e define uma principal.
2. Cria cinco títulos e até três thumbnails realmente diferentes.
3. Elimina promessa falsa, imagem sem direito, texto cortado e cópia de concorrente.
4. Dá nota e mostra as opções no tamanho de celular.
5. Produz o vídeo para cumprir a promessa e confere a capa novamente no final.

| Critério da thumbnail | Peso já registrado por você |
| --- | --- |
| Leitura em tela pequena | 20 |
| Composição e foco | 20 |
| Complementa o título | 15 |
| Curiosidade | 15 |
| Diferente dos concorrentes | 10 |
| Contraste e letra | 10 |
| Combina com o público | 10 |

Essa nota ajuda a escolher, mas não prevê cliques. A regra 80/20 entre embalagem e conteúdo, citada em um dos seus materiais, fica como hipótese.

### Pacote de postagem

Cada vídeo sai com um pacote pronto, adaptado ao idioma e à plataforma:

- Título, descrição, palavras-chave, hashtags, capítulos e chamada para ação.
- Thumbnail ou capa vertical, legenda, fontes, créditos e aviso de uso de IA quando exigido.
- Data e horário no fuso do público. Não há um horário universal: o sistema começa com uma hipótese e ajusta com os dados.
- Palavras-chave no título e no começo da descrição. As tags do YouTube são secundárias.
- Fila com proteção para não publicar duas vezes.

### Melhor dia e horário

**O sistema descobre o horário por canal; você não precisa escolher todo dia.** No YouTube, o horário pode ajudar nas primeiras visualizações, mas [não há efeito conhecido no resultado de longo prazo](https://support.google.com/youtube/answer/141805?hl=en). Tema, capa e retenção vêm antes.

Não existe uma tabela confiável por país. Os estudos discordam, então servem só como ponto de partida:

| Plataforma | Primeiros horários para testar, no fuso do público | Base |
| --- | --- | --- |
| YouTube, vídeo longo | Domingo às 10h e dia útil às 15h | [Buffer](https://buffer.com/resources/best-time-to-post-on-youtube/?lang=en) e [SocialPilot](https://www.socialpilot.co/insights/best-time-to-post-on-youtube), que discordam |
| YouTube Shorts | Sexta às 12h e às 18h | SocialPilot |
| Instagram | Quinta às 9h e quarta às 18h | [Buffer](https://buffer.com/library/best-time-to-post-on-instagram) |
| TikTok | Domingo às 9h e segunda às 13h | [Buffer](https://buffer.com/resources/best-time-to-post-on-tiktok/?product=service) |

**Como o sistema aprende**

1. Começa com dois horários por canal e formato.
2. Alterna os horários entre vídeos parecidos, para o tema não enganar o teste.
3. Depois de seis vídeos em cada um, compara as primeiras 48 horas com a mediana do canal.
4. Troca o horário principal só se a vantagem passar de 20% e se repetir. Caso contrário, mantém.
5. Usa 80% das postagens no melhor horário e 20% para testar outro.
6. Quando houver público suficiente, cruza com o gráfico de quando os espectadores estão no YouTube.

Os limites são uma proposta inicial. O sistema converte o fuso e o horário de verão. Exemplo de 18h no local, em janeiro:

| Público | Horário em Brasília |
| --- | --- |
| Brasil | 18h |
| Estados Unidos, costa leste | 20h |
| México, região central | 21h |
| Espanha | 14h |
| Taiwan | 7h |

### O que dá para publicar sozinho

| Plataforma | Automático? | Decisão |
| --- | --- | --- |
| YouTube | Sim. Aceita envio e agendamento pela API oficial; a [trava para projetos sem auditoria acabou em 02/11/2026](https://developers.google.com/youtube/v3/revision_history) | Primeira integração, com teste privado |
| Instagram | Sim, com conta profissional e permissão da Meta | Etapa 7 |
| TikTok | Não com ferramenta só nossa: as [regras](https://developers.tiktok.com/doc/content-sharing-guidelines) não aceitam aplicativo feito apenas para as próprias contas | O sistema prepara tudo e você publica; serviço aprovado só se valer o custo |
| Bilibili | Não confirmado | Teste manual |

O piloto automático continua seguindo os três níveis e as travas deste escopo.

### Como provar que o vídeo é seu

A técnica que você registrou está na PR #156, ainda aberta: uma **marca invisível** no áudio ou no vídeo, ligada a um registro do original. Nenhuma técnica impede cópia ou prova autoria sozinha; por isso o escopo usa camadas.

| Camada | Para que serve | Quando |
| --- | --- | --- |
| Dossiê do vídeo | Guardar roteiro, versões, projeto, fontes, licenças, datas e a identificação única do arquivo final | Desde a etapa 1 |
| Identidade visível | Nome ou símbolo discreto do canal | Etapa 2 |
| YouTube primeiro | A ferramenta de cópias procura reenvios completos feitos depois do seu; [canais no programa de parceiros têm acesso](https://transparencyreport.google.com/youtube-copyright/everyone-has-access) | Etapa 4 |
| Assinatura digital C2PA | Registrar origem e uso de IA no arquivo; a rede social pode não mostrar | Teste depois da etapa 4 |
| Marca invisível no áudio | Reconhecer uma cópia mesmo após alterações | Protótipo depois da etapa 5; só entra se resistir a cortes e compressão sem piorar o som |

O sistema prepara as provas. A denúncia de uma cópia sempre passa por você.

### CTR, retenção e quando investir

**CTR mostra se a capa e o título convencem. Retenção mostra se o vídeo cumpre a promessa.** Os dois precisam ser lidos juntos, com o número de impressões e a origem do público.

Metade dos canais e vídeos do YouTube tem [CTR entre 2% e 10%](https://support.google.com/youtube/answer/7628154?hl=en). A comparação principal será com a mediana do próprio canal, no mesmo formato. Em Shorts, a medida equivalente é quantas pessoas escolheram assistir em vez de passar.

| Sinal | Causa provável | O que o sistema recomenda |
| --- | --- | --- |
| Poucas impressões | Tema ou distribuição | Testar outro tema ou ângulo |
| CTR baixo | Título ou thumbnail | Testar nova embalagem |
| Saída nos primeiros segundos | Gancho não cumpre a promessa | Refazer a abertura do próximo |
| Queda no meio | Ritmo, repetição ou voz | Encurtar, variar cenas ou testar outra voz |
| CTR e retenção acima da mediana | Fórmula promissora | Fazer uma continuação e avaliar investimento |

**Investir só onde está o gargalo.** Se a retenção é boa e o CTR é baixo, vale melhorar a imagem da thumbnail, não pagar uma voz. Um resultado isolado não libera gasto: continua valendo a regra de três dos últimos cinco vídeos e a sua autorização.

As leituras são feitas em 24 horas, 48 horas, 7 dias e 28 dias. Quando disponível, usar o [teste do YouTube com até três títulos e thumbnails](https://support.google.com/youtube/answer/16391400?hl=en-GB), que escolhe pelo tempo assistido.

### Nota para escolher o tema

O sistema usará os pesos que você aprovou em 18/12, ajustando-os quando houver resultados.

| Critério | Peso |
| --- | --- |
| Procura | 25% |
| Crescimento | 15% |
| Época do ano | 15% |
| Espaço frente aos concorrentes | 15% |
| Força da história para reter e compartilhar | 15% |
| Facilidade de produzir | 10% |
| Duração do interesse | 5% |

Sem dados suficientes, a nota aparece como provisória. Falta de direitos, fato sem prova ou prazo impossível eliminam o tema.

## Estilo e motor aprovados em 30/12/2026

**O fundador deu nota 4 à amostra "A Lua está indo embora" e pediu que tudo funcione de ponta a ponta.** O estilo híbrido passa a ser a base do produto:

- tela cheia, 16:9; o formato em pé só quando for pedido;
- cenas reais em movimento, uma por trecho da fala; imagem gerada só onde não houver cena boa, sempre marcada;
- voz Thiago em narração contínua, legenda no tempo da fala, trilha própria;
- tema livre, com fatos provados na fonte.

A amostra foi dirigida pelo Claude. O produto só é aceito quando um vídeo de outro tema, feito **somente pelo motor**, receber nota 4. Como funciona: [MOTOR.md](MOTOR.md).

## Etapas e critérios de parada

Cada etapa só começa quando a anterior for aceita. As metas numéricas são propostas para você aprovar.

| Etapa | Entrega | Só avança se |
| --- | --- | --- |
| 0. Proteger | Clipes salvos e MVP 7 registrado em paralelo ao MVP 4 | Os arquivos abrem e a decisão está registrada |
| 1. Fechar um vídeo | "A Lua está indo embora", com voz, música e legenda | **Aceita em 30/12, nota 4** |
| 2. Provar que funciona de ponta a ponta | Três vídeos de temas diferentes feitos só pelo motor, sem ajuste à mão, e a comparação com o Antares | Pelo menos dois tiverem nota 4 ou mais |
| 3. Botão | Tela com tema, formato, custo, progresso e aprovação | Você produzir um vídeo sozinho |
| 4. Publicar e medir | YouTube, fila e registro de resultados | 12 vídeos publicados na mesma linha editorial |
| 5. Dez minutos | Um vídeo de 10 minutos em capítulos | Nota 4 ou mais, sem repetição ou erro de fato grave |
| 6. Tema automático | Três sugestões com evidência e custo | As sugestões superarem uma escolha manual em um teste combinado |
| 7. Cortes para Instagram e TikTok | Reels e vídeos de mais de um minuto feitos dos seus próprios vídeos | Nenhuma postagem repetida e custo conhecido |

**O vídeo de Abraão não segue:** você recusou o rumo em 29/12. O motor de mapas fica guardado como recurso de apoio.

**Regra de encerramento:** se a etapa 2 não atingir a nota, o botão não deve ser construído. Automatizar um vídeo fraco só aumenta o volume de vídeos fracos.

### Registro por vídeo e relatório final

**Em cada vídeo, anotar:** a nota do Founder de 0 a 5, o que o incomodou, a etapa em que travou, o tempo gasto e se foi feito pelo motor, pelo Antares ou por outro método.

**No fim do MVP 7**, com sucesso ou não, escrever o relatório final sem esperar outro pedido. Usar o [modelo do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/PROJECT-CLOSURE-REPORT-TEMPLATE.md) e o [preparo do MVP 7](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/docs/ideias/MVP7-PREPARO-DO-RELATORIO-FINAL.md). Ele precisa dizer se vale comprar algum curso ou ferramenta e quais ideias do Founder podem voltar.

### Checklist de qualidade herdado do MVP 3

Vale para todo vídeo antes do seu aceite. Itens artísticos precisam de nota 4 ou mais; um defeito grave reprova o vídeo.

| Item | O que conferir | Quem decide |
| --- | --- | --- |
| História | Nenhum fato omitido, repetido ou inventado | Trava automática e você |
| Continuidade | Pessoas, roupas e objetos iguais entre as cenas | Você |
| Movimento | Passos, giros e gestos naturais; não só câmera | Você |
| Voz | Naturalidade e pronúncia dos nomes | Você |
| Som | Música e efeitos sem cobrir a fala | Você |
| Sincronia | Legenda, voz e imagem juntas | Teste automático e você |
| Direitos | Licença e crédito de cada peça | Dossiê do vídeo |
| Custo | Dentro do teto aprovado | Registro automático |

**Etapa 8, piloto automático:** começa depois da etapa 6 no modo com veto. O modo totalmente automático segue as condições descritas no escopo. O formato curto inclui vídeos de 30 segundos.

## Funcionar sem depender do Claude

**O Claude pode ajudar a construir, mas não pode ser necessário para operar.** O Estúdio já provou isso com modelos abertos: Gemma no texto, FLUX.2 nas imagens e Kokoro na voz.

O Antares, ao contrário, roda dentro de um programa de agentes: Claude Code, Codex, Gemini CLI ou Antigravity. Usá-lo como núcleo trocaria uma dependência por outra.

| Dependência | Como eliminar | Como provar |
| --- | --- | --- |
| Conversa para produzir | Tela própria | Você produz um vídeo sem chat |
| Um único modelo de IA | Pelo menos duas opções por função | Desligar a principal e concluir pela reserva |
| Arquivos na sessão do Claude | Cópia automática no seu Drive | Recuperar um vídeo em outro computador |
| Conhecimento em conversas | Guia curto de operação e retomada | Outra pessoa segue o guia e produz |
| Programador específico | Testes, código e decisões no repositório | Outra IA ou pessoa corrige uma falha |

**Teste final de independência:** durante sete dias, você opera o sistema sem o Claude. Toda ajuda necessária vira correção no produto ou no guia.

## Negócio: retorno, custo e nicho

**Anúncio do YouTube não deve ser a primeira aposta de receita.** A partir de 01/02/2027, canais novos precisarão de 1.000 inscritos e de 8.000 horas em 365 dias ou 20 milhões de visualizações de Shorts em 90 dias.

Para comparar, o Terra Ledger tinha 90.725 visualizações e 443 inscritos após seis semanas e ainda não recebia por anúncios (p. 107). As 8.000 horas equivalem a 120 mil visualizações com quatro minutos assistidos em média.

### Ordem sugerida para buscar receita

1. **Vídeo encomendado.** Usar os primeiros vídeos aprovados como amostra e oferecer a cinco possíveis clientes. É o caminho mais direto para testar se alguém paga.
2. **Afiliado ou produto próprio.** Escolher uma oferta ligada ao assunto do canal, sem depender da entrada no programa do YouTube.
3. **Anúncios.** Tratar como ganho posterior, quando houver audiência.

Isso segue a sua própria regra de portfólio: uma venda comprovada antes de ampliar a automação.

### O que realmente paga

**O YouTube não paga pelo CTR.** O CTR traz a visualização; o país, o assunto, a duração e os anúncios definem quanto ela vale.

**Ganho estimado = impressões × CTR × ganho por mil visualizações ÷ 1.000.** Impressão é cada vez que a capa aparece para alguém.

| Exemplo com CTR hipotético | Taiwan | Estados Unidos |
| --- | --- | --- |
| Impressões | 100 mil | 1 milhão |
| CTR | 10% | 4% |
| Visualizações | 10 mil | 40 mil |
| Ganho por mil visualizações | US$ 1,84 | US$ 4,99 |
| Ganho estimado | US$ 18 | US$ 200 |

Os valores por mil são [estimativas da Dynamoi](https://dynamoi.com/data/youtube-adsense-rpm.html), não promessa de pagamento. O exemplo mostra que CTR alto em público pequeno pode render menos. Um país pequeno ainda compensa se a versão custar pouco ou vender um produto.

**Vídeo longo é a base da receita; o corte traz público.** A partir de fevereiro, o YouTube só paga Shorts no mês em que o canal tiver [10 milhões de visualizações válidas em 90 dias](https://support.google.com/youtube/answer/12843009). Isso reforça a sua escolha antiga por vídeo longo (ADR-001), que registrou cerca de R$ 0,03 por mil visualizações em um caso de Shorts.

### Como evitar a desmonetização

**Usar IA não desmonetiza. Parecer produção em massa, sim.** A [política do YouTube](https://support.google.com/youtube/answer/1311392?hl=en) cita apresentação de imagens com pouca narrativa e modelo repetido com IA. A punição pode atingir o canal inteiro.

| Risco | Trava no MVP 7 |
| --- | --- |
| Vídeos quase iguais | Comparar roteiro, abertura, cenas e título com os últimos 20; semelhança alta bloqueia |
| Cara de slide | Limite de tempo parado e narrativa com começo, meio e fim |
| IA sem contribuição sua | Registrar em cada vídeo a tese, a pesquisa e a sua decisão editorial |
| Conteúdo dos outros | Só material próprio ou licenciado e transformado; a permissão do dono não basta |
| Apelo emocional ou capa enganosa | Bloquear choque sem história e promessa falsa |
| Personagem de IA dando conselho | Proibido em saúde, direito, finanças e política |
| Cena realista feita com IA | Avisar no envio; o [aviso não limita público nem ganho](https://support.google.com/youtube/answer/14328491?hl=en-GB) |
| Música gerada por IA | Conferir licença e declarar conforme a regra |
| Regra mudou | Consultar páginas oficiais toda semana e antes de publicar; mudança pausa o automático até revisão |

O Biblr já tem uma lista de 11 verificações antes de publicar, preenchida à mão. O MVP 7 acrescenta a comparação entre vídeos do canal e o monitor de regras. Nenhuma trava garante aprovação.

### Como aumentar o ganho

1. Escolher tema com procura e anunciantes, não só curiosidade.
2. Fazer vídeo de cerca de 10 minutos quando a história sustentar; não esticar.
3. Transformar cada vídeo longo em dois ou três cortes que levem ao canal.
4. Criar séries em que cada episódio tenha história própria.
5. Oferecer afiliado, produto ou encomenda ligada ao assunto antes de depender de anúncio.
6. Traduzir primeiro os vídeos que já funcionaram.

### Papel de cada plataforma

| Plataforma | Papel | Condição para ganhar | Decisão |
| --- | --- | --- | --- |
| YouTube | Base e receita | Entrada no programa de parceiros | Etapa 4 |
| Instagram | Alcance e venda | Não achei programa aberto que garanta pagamento por Reels no Brasil; conta que só repete conteúdo alheio [perde recomendação](https://creators.instagram.com/blog/rewarding-original-creators-on-instagram) | Etapa 7 |
| TikTok | Alcance e possível receita | Conteúdo original de pelo menos um minuto, [10 mil seguidores e 100 mil visualizações em 30 dias](https://www.lilachbullock.com/tiktok-creator-rewards-by-the-numbers/); confirmar na conta | Etapa 7 |
| Bilibili | Teste | Já chegou ao Brasil, mas o pagamento internacional [não está claro](https://ganherecompensa.com.br/blog/bilibili-paga) | Teste manual depois do YouTube |

Cada corte precisa de abertura e legenda próprias, sem marca d’água de outra rede.

### Qual país e idioma produzir

O sistema calcula uma nota de retorno por mercado e não decide só pelo CTR:

**Retorno = ganho esperado − custo da versão − custo de revisão.**

1. **Antes de publicar:** comparar procura, concorrência, ganho por mil, acesso à plataforma, possibilidade de receber e custo da tradução.
2. **Teste:** adaptar três vídeos que já funcionaram em português.
3. **Leitura em 28 dias:** comparar visualizações, retenção e ganho estimado por vídeo.
4. **Decisão:** continuar se cobrir o custo ou crescer; parar se não houver público.

| Mercado | Situação hoje | Decisão inicial |
| --- | --- | --- |
| Brasil | Você consegue avaliar o conteúdo | Começar aqui |
| Estados Unidos e outros em inglês | Ganho por mil mais alto | Primeira expansão |
| México e Espanha | Mesmo idioma, públicos diferentes | Segunda expansão |
| Taiwan | YouTube disponível e ganho estimado acima da média | Teste de três vídeos |
| China | Bilibili, com pagamento a confirmar | Pesquisa e teste manual |
| Rússia | Anúncios suspensos e YouTube bloqueado | Não produzir por receita agora |

### O nicho está certo?

**Ainda não dá para afirmar.** Foram coletados sinais da Wikipédia, do Google Trends e de 794 vídeos do YouTube, mas procura por vídeo e público não foram medidos. Nenhum tema recebeu a decisão “produzir”.

Compare três linhas antes de escolher, com quatro perguntas: há procura, há espaço para algo diferente, o Atlas combina e existe algo para vender? Uma linha de história e geografia é candidata porque aproveita os mapas; isso é hipótese, não prova.

### Conta de cada vídeo

**Custo real = serviços pagos + horas suas + tempo de máquina + tentativas recusadas.**

| Medida | O que já sabemos |
| --- | --- |
| Dinheiro no Estúdio | R$ 0 em três curtas de teste |
| Tempo do Estúdio | 46 a 69 minutos para vídeos de 71 a 84 segundos |
| Vídeo por IA gratuito | Cerca de 5 clipes de 5 segundos por dia no serviço testado |
| Suas horas por vídeo | Não medidas de forma confiável |

Nessa cota, só gerar 10 minutos de vídeo por IA levaria 24 dias, sem contar erros. Por isso a base precisa ser animação por código, com IA em poucos planos.

## Riscos e decisões do fundador

### Riscos a tratar primeiro

| Risco | Situação | Ação |
| --- | --- | --- |
| Perder vídeo aprovado | Não encontrei no Drive as cenas 1 e 5 nem o vídeo de 55 s | Subir os arquivos ou gerar de novo |
| Direitos da voz Charon | Uso gratuito limitado a um episódio de até 60 s; uso comercial pendente | Confirmar ou escolher outra voz antes de publicar |
| Direitos das imagens e vídeos por IA | FLUX pela Cloudflare e LTX têm pendências registradas; o FLUX.2 klein 4B rodado localmente é Apache 2.0 | Resolver antes do uso comercial |
| Repositório público | O material pago do Sandeco não pode ir para lá | Manter fora do Git |
| Vídeos em série muito parecidos | O YouTube pode negar monetização | Pesquisa, roteiro e contribuição própria em cada vídeo |
| Publicação automática | O YouTube retirou em 02/11/2026 a trava que deixava privado o envio de projeto sem auditoria; o nosso envio real ainda não foi testado | Testar primeiro com um vídeo privado e agendado |

### Decisões que só você pode tomar

1. **MVP 7 agora ou depois de 10/01? Decidido em 29/12: os dois em paralelo.** O MVP 4 segue até 10/01 com pessoas em movimento. O MVP 7 constrói o produto. Falta registrar essa exceção no AVP, que hoje só aceita uma entrega ativa.
2. **O áudio das 9 cenas entra no MVP 7?** Recomendo que sim, como etapa 1.
3. **Qual é o teto mensal de gasto?** Enquanto não houver resposta, vale R$ 0.
4. **Quantas horas suas por semana?** O plano antigo previa 10.
5. **Primeira receita:** encomenda, afiliado ou anúncios? Recomendo testar encomenda primeiro.
6. **PRs antigas:** há 21 abertas. Recomendo revisar e fechar as substituídas antes de criar código novo, sem apagar as branches.

## Alcance da auditoria e fontes

Li o livro do Antares e listei todas as 397 PRs do Biblr e 139 do AVP por título e situação. Rodei os testes do Biblr e consultei os documentos principais dos MVPs, das decisões e das ideias.

**Não fiz:** leitura linha a linha de todas as PRs e branches, revisão jurídica, avaliação artística dos vídeos ou instalação do Antares. ICS, PIA e os projetos antigos tiveram só uma leitura inicial. O Claude escreveu parte do material auditado, então esta não é uma auditoria independente.

- [Encerramento do MVP 2](https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/checkpoints/MVP2-CLOSURE-2026-12-24.md)
- [Testes reais do Estúdio](https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/auditoria-mvp2/EVIDENCIAS-E-HOMOLOGACAO.md)
- [Notas e clipes do MVP 3](https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/mvp3/sessions/CHECKPOINT-SESSAO-08.md)
- [Estudo de oportunidades do MVP 3](https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/mvp3/sessions/SESSION-03-OPPORTUNITIES.md)
- [Quadro atual e decisões do fundador](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/EXECUTION_BOARD.md)
- [Roadmap do portfólio para 2027](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/ROADMAP-2027.md)
- [Avaliação do Antares feita em 02/12](https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/modelos/ANTARES-INTEGRATION-ASSESSMENT.md)
- Framework Antares, Sandeco Macedo, PDF de 110 páginas, versão 0.2.5
