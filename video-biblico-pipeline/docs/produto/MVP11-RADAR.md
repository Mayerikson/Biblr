# MVP11: radar de temas

**Pergunta que responde:** qual vídeo fazer agora, em qual idioma e por quê?

**Já existe:** o [radar](../temas-e-fontes/RADAR.md) roda toda segunda, compara 12 países e sugere três temas seguros e uma aposta. Não refazer.

## O que o Founder espera ver

Uma página com poucos temas, o motivo de cada um e a prova. Ele escolhe um e o tema chega pronto ao motor.

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Escolher e passar adiante.** O Founder informa o número da sugestão, ou digita um tema dele, e sai o `tema.json` com o texto exato para o formulário do motor | O tema escolhido entra no motor sem reescrever nada. Testado com coruja |
| 2 | **Conferir tema digitado.** Dizer se há filmagem livre, procura e risco, antes de gastar horas de motor | Responde sobre "obsidiana do Minecraft na vida real" e "céu vermelho" com número de filmagens e endereço |
| 3 | **Mais assuntos.** Uma lista nova por vez, começando por natureza e ciência | A lista nova traz pelo menos três temas com filmagem suficiente |
| 4 | **Aprender.** Ler `resultados` da ficha e comparar tema sugerido com tema escolhido por gosto. Procurar antes: Biblr PR #206, fechada sem merge, seção 12, sobre CTR, retenção e experimentos | Usa os números reais do MVP13. Com menos de 12 vídeos, mostra "ainda não dá para concluir" |

**Escopo ampliado pelo Founder em 31/12/2026:** nenhum tema entra no calendário sem duas fontes ou um caminho em 3D ou desenho. O mapa, as fontes pagas e o histórico ficam em [fontes por tema](FONTES-POR-TEMA.md); a tarefa 2 atualiza esse histórico.

**Pode ir sozinho:** 1 a 3. A 4 usa fichas de exemplo no teste e só fecha com vídeo publicado.

## Regra do Founder, 01/01/2027: o canal decide o modo

O radar atende **qualquer assunto**, não só animais. Cada canal diz do que precisa. **Nada abaixo autoriza abrir canal, gastar ou publicar.** Em nova decisão, no mesmo dia, o Founder mandou construir o modo quente como função desligada por canal.

| Modo | Para quê | Situação |
| --- | --- | --- |
| **Planejamento** | Temas que servem em qualquer época, uma página por semana | Funciona na Turma do Polvo, com o [Radar 2](../temas-e-fontes/RADAR.md#radar-2) |
| **Quente** | Ler o que está em alta ao longo do dia e avisar "faça hoje", com o motivo | [Construído](../temas-e-fontes/RADAR.md#modo-quente). Roda uma vez por dia na Turma do Polvo; desligado nos outros |
| **Os dois** | Planejamento, com aviso extra quando algo do assunto do canal estourar | Turma do Polvo, na página diária. Aviso no celular não existe |

- **Ficha de cada canal:** assunto, público, idioma, países que observa e modo. Canal novo é ficha nova, sem refazer o radar. No modo quente, a ficha fica em `config/quente/`; no Radar 2, nos blocos `[assuntos]` de `config/radar2.toml`.
- **Dia sem tema bom:** o modo quente diz "hoje não tem". Não força tema fraco nem fora do assunto do canal.
- **Descanso de 90 dias:** serve para não repetir tema. Não é a data de fazer o vídeo.

Pedidos para todos os canais, **mais adiante**:

1. Comparar países em qualquer assunto, para trazer tema de fora ao Brasil e levar o daqui. O radar de 12 países só compara 30 animais. Produzir em outro idioma depende do MVP8.
2. Avaliar um tema do Founder e responder "faça", "espere" ou "não faça", com o motivo. **Feito no modo quente**, sem conferir filmagem: a tarefa 2 tentou essa parte e não passou com IA.
3. Aprender com os números do canal (tarefa 4).
4. Criar perguntas novas sem depender só da lista já escrita, que dá umas dez semanas.
5. Alertas do Google para assuntos já escolhidos. O leitor existe ([Alert Intelligence](../temas-e-fontes/ALERT-INTELLIGENCE-V1.md)), é manual e não está ligado ao radar.

**Medido em 01/01/2027, uma leitura:** dez buscas em alta do Google em cada um de oito países. Quase tudo era futebol, política e famosos; das que foram lidas, só duas serviriam para criança. Por isso ganhou, à noite, o calendário de épocas.

**Antes de um canal de esporte:** definir formato que não dependa de lance, escudo ou foto de terceiros.

## Pedido do Founder, 01/01/2027: o que já funciona, toda semana

O MVP11 não entrega só tema. Entrega **o que está funcionando**, para o canal repetir e, aos poucos, pôr a própria marca. Cada semana deve trazer:

1. **O que já deu certo** em canais parecidos: tema, formato e duração, com a prova.
2. **Um candidato a vídeo quente**, para chamar público novo. Na Turma do Polvo, quente é o que a criança vive agora: férias, verão, volta às aulas, chuva forte, eclipse. Notícia, futebol e famosos não servem. Sem candidato bom, responde "hoje não tem".
3. **O resultado dos nossos vídeos**, quando a leitura do MVP13 estiver ligada.

**Limite:** repete-se tema, formato e duração. Nunca personagem, música, roteiro ou imagem de outro canal. Valem as regras da API do YouTube: sem ranking entre canais e sem nota própria.

**Situação:** o item 1 roda aos domingos, e o 2, todo dia, no [tema da semana](../temas-e-fontes/RADAR.md#tema-da-semana). O 3 espera a leitura do MVP13.

## Decisão do Founder, 01/01/2027, à noite: tema quente primeiro

Substitui a ordem de esperar os quatro vídeos para construir o tema quente. **Continua valendo:** o quinto vídeo só é produzido depois de lidos os quatro.

- **Ordem:** quente que serve ao canal; sem ele, as ideias. O resultado dos nossos vídeos entra quando houver números.
- **Resultado:** ensaio de verdade, execução 53212624108: 62 itens em alta, nenhum servia. O FAZER foi o eclipse do Sol de 06/02/2027, com prova nos três idiomas.
- **Qualidade:** sem nota. Pior defeito: a prova trouxe vídeo de outro assunto, como pipoca no tema da areia. Corrigido com a conferência do título; não resolve tudo.
- **Aprendemos:** tema quente infantil quase não aparece nas buscas em alta. O calendário avisa semanas antes.
- **Não funcionou:** a primeira rodada procurou a página do Radar 2 da `main`, que só nasce na segunda. Agora usa a do ensaio.
- **Uso da IA:** NÃO MEDIDO. O radar não usa IA.
- **Serve para:** canal novo, com outra ficha e outro calendário; MVP8, pelos temas de fora.
- **Próximo passo:** na segunda, ler a página e confirmar o quinto tema depois dos números.

### Fechamento da tarefa 1, 31/12/2026

Falta o aceite do Founder. No reconhecimento, ICS e PIA não foram conferidos. Como usar: [Passar um tema ao motor](../temas-e-fontes/RADAR.md#passar-um-tema-ao-motor).

- **Resultado:** a frase da coruja saiu do `tema.json` (execução 52881320524) e entrou na prévia do motor sem edição (52881512619).
- **Qualidade:** sem nota. Pior defeito: o Founder ainda copia e cola a frase.
- **Aprendemos:** o número da sugestão só vale junto com o da execução; a posição muda entre rodadas.
- **Não funcionou:** o YouTube parou por limite de pedidos em todas as rodadas; não contar com essa página.
- **Uso da IA:** NÃO MEDIDO na construção. O radar não usa IA; a prévia usou só modelo aberto no GitHub, 13,5 min.
- **Serve para:** MVP7, que recebe o tema, e MVP13, que pode ligar o resultado à origem do tema.
- **Próximo passo:** o Founder faz o merge e testa o botão na `main`.

### Tarefa 2, 31/12/2026: não fechada, sem PR

`scripts/conferir_tema.py` no ramo `lab/radar-conferir-tema`. À espera da decisão do Founder.

- **Resultado:** obsidiana deu NÃO DEU PARA CONFERIR, 4 confirmadas (execução 52957998690). Céu vermelho deu SERVE COM RISCO, 8 confirmadas (52963816489). Dodô deu NÃO SERVE, na rodada anterior (52900331245).
- **Qualidade:** sem nota. Pior defeito: a IA recusa filmagem boa. Na obsidiana, recusou o único vídeo de obsidiana olhado e três de lava. Conferido quadro a quadro.
- **Aprendemos:** cada vídeo olhado consome cerca de 0,2 GB, e soltar o modelo devolve. Mínimo medido: 4,85 GB livres, sem parada. Sem soltar, a conta dá memória cheia perto do vídeo 28; as duas paradas com registro foram depois do 26 e do 29. Reforça a suspeita, não prova.
- **Não funcionou:** olhar 36 vídeos no tempo. Foram 21 em 42 minutos de trabalho e 24 em 33. Com o título do arquivo na comparação, a IA aceita engano; sem ele, recusa filmagem boa.
- **Uso da IA:** NÃO MEDIDO na construção. As conferências usam só modelo aberto no GitHub, a R$ 0.
- **Serve para:** MVP7, que pode aproveitar a medida de memória.
- **Próximo passo:** o Founder decide se passa a julgar as miniaturas.

### Tarefa 2, retomada em 31/12/2026: não passou, sem PR

Duas mudanças: segundo olhar quando o título cita a cena, e duas máquinas com metade dos vídeos cada. Uma rodada por tema.

- **Resultado:** obsidiana deu NÃO SERVE, 0 confirmadas, 0 sem olhar (53027993715), e a recusa está errada. Céu vermelho deu SERVE COM RISCO, 9 confirmadas, 1 vídeo que não abriu (53032228657).
- **Qualidade:** sem nota. Pior defeito: recusou pelo menos 6 vídeos com lava de verdade. No céu, 2 das 9 confirmadas são céu azul ou branco. Conferido quadro a quadro.
- **Aprendemos:** duas máquinas resolvem o tempo: 31 e 36 minutos no total, com mais de 5 GB livres na obsidiana.
- **Não funcionou:** o programa exige uma palavra-chave que a IA escolhe, e a lista da cena "lava" veio sem "lava"; por isso o segundo olhar nem foi chamado. O vídeo "Obsidian rock formation" não veio na busca desta vez. Suspeita: o Commons respondeu pela metade, e `cenas.commons` só avisa quando falha tudo.
- **Uso da IA:** NÃO MEDIDO na construção. As conferências usam só modelo aberto no GitHub, a R$ 0.
- **Serve para:** qualquer parte que precise olhar muitos vídeos: dividir em duas máquinas funciona.
- **Próximo passo:** o Founder decide se passa a julgar as miniaturas.

### Coruja, 31/12/2026: interrompida pelo Founder, sem resposta

O programa da conferência com IA saiu; ficou `scripts/folha_filmagens.py`, que só busca, filtra a licença e monta os quadros. Quem olha é o Claude, na conversa.

- **Resultado:** nenhum. A execução 53039667631 foi cancelada na segunda de 59 buscas, com o Commons ocupado. Não há PODE nem NÃO PODE, e nenhum quadro foi olhado.
- **Situação:** testado só sem rede. Sem PR.
- **Próximo passo:** só com decisão do Founder, rodar a busca até o fim.

### Coruja em várias fontes, 31/12/2026: PODE

Folha com cinco fontes, no botão do [radar](../temas-e-fontes/RADAR.md#folha-de-quadros-de-um-tema).

- **Resultado:** 28 boas, e o mínimo era 9: Pixabay 18, Wikimedia 9, Internet Archive 1. 24 giram a cabeça ([lista](filmagens/coruja.json), execução 53049420361). **Sem o Pixabay são 10, e 8 giram: também passa.** Sete das 28 vieram da PR 477 (Codex), conferidas quadro a quadro. Mais [cinco temas contados](FONTES-POR-TEMA.md#contagem-de-cinco-temas-31122026) e [quatro de outros canais](FONTES-POR-TEMA.md#contagem-de-quatro-temas-de-outros-canais-01012027).
- **Qualidade:** sem nota, porque não há vídeo. Pior defeito: a busca traz muita coisa fora do tema, como cachoeira e desenho; sem alguém olhando, a contagem no papel engana.
- **Aprendemos:** a categoria do Commons responde quando a busca dele está ocupada. O Pixabay deu 18 das 28. Um quadro por segundo esconde raio e giro de cabeça; para decidir caso duvidoso, usar `pagina:`, com até 60 quadros.
- **Não funcionou:** esperar a busca do Commons; a primeira rodada passou de 25 minutos e foi cancelada. O Pixabay só respondeu na segunda, porque a chave ainda chegava vazia.
- **Limites:** 55 vídeos do Pixabay não foram abertos. Na folha comum, os quadros têm cerca de um segundo entre si. O Coverr está escrito, mas nunca foi testado com chave.
- **Uso da IA:** NÃO MEDIDO. A folha não usa IA; quem olhou os quadros foi o Claude, na conversa.
- **Serve para:** MVP7, se o Founder religar o motor.
- **Próximo passo:** o Founder decide se o motor volta com a coruja.

### Radar 2, 01/01/2027: pronto, à espera do Founder

Pedido direto do Founder. Dez perguntas infantis novas por semana, com sinal e fonte, e três recomendadas. Como usar e regras de cada fonte: [Radar 2](../temas-e-fontes/RADAR.md#radar-2).

- **Resultado:** rodou três vezes de verdade no GitHub: 53089341688, 53140621146 e 53141096868, a última com o código final. Os temas foram os mesmos nas três; da primeira para a segunda, o português foi corrigido. **Por isso ganhou memória, no mesmo dia:** rodada 53143101172 com dez temas inéditos, veto na 53143556199 e mesma página na 53143652842. Quatro semanas simuladas deram 40 temas, nenhum repetido.
- **Qualidade:** sem nota do Founder. Na leitura do Claude, na lista de antes da memória, 8 das 10 são boas, 1 média e 1 fraca. Pior defeito: o sinal é do assunto, não da pergunta.
- **Aprendemos:** nenhuma sugestão de busca grátis permite robô. A lista das mais vistas em português é quase toda de adulto, política e famosos: de cerca de 1.200 páginas, umas 10 viram pergunta infantil.
- **Limite:** o banco dá umas dez semanas. Sem reescrever ideias, os temas acabam antes dos 90 dias de descanso.
- **Não funcionou:** GDELT, 30 de 30 pedidos recusados, duas vezes. Google Trends respondeu, mas sem nenhum dos nossos assuntos. Não chegamos a três fontes concordando no mesmo tema.
- **Reaproveitado:** leitor do Google Trends (PR 94), gravador e vídeos do YouTube (PR 359), leitor do GDELT (PR 176) e lista por país da Wikimedia. O PR 97 e o PR 170 foram lidos e não usados: pedem banco de dados e nota somada, e aqui só se comparam posições.
- **Uso da IA:** NÃO MEDIDO na construção, inclusive as 109 perguntas reescritas. O radar roda sem IA.
- **Serve para:** MVP7 e Sandeco, na escolha do tema; MVP13, que pode ligar resultado à origem do tema.
- **Próximo passo:** o Founder lê os dez temas e decide o merge.

### Modo quente, 01/01/2027: construído e desligado, à espera do Founder

Pedido direto do Founder, para qualquer assunto e sem canal novo. Como usar, a nota e os limites: [Modo quente](../temas-e-fontes/RADAR.md#modo-quente).

Ensaio de verdade no GitHub, execução 53156257493. O canal de esporte e famosos é **inventado**.

| Pedido | Turma do Polvo | Canal inventado |
| --- | --- | --- |
| "eclipse do Sol" | **Faça**, 85, qualquer época | **Não faça**, 30: fora do canal |
| "final de campeonato" | **Não faça**, 30: fora do canal; 2 das 4 partes medidas | **Espere**, 69: não sei se está subindo; 2 das 4 partes medidas |
| Sugerir | **Hoje não tem**, 62 itens examinados | Cinco temas, todos de esporte, notas 87 a 90, prazo hoje; 94 examinados |

- **Resultado:** as duas funções respondem; avaliar leva cerca de 5 segundos e sugerir, até um minuto e meio.
- **Qualidade:** sem nota. Pior defeito: a nota separa pouco os temas em alta; as cinco sugestões ficaram entre 87 e 90.
- **Aprendemos:** manchete e categoria soltas enganam. O assunto só vale quando o tema ou o artigo confirma.
- **Não funcionou:** no primeiro ensaio, sugeriu ao Polvo uma foto de família de uma atriz e chamou "globo" de esporte; no segundo, "supermarket" virou tecnologia. Corrigidos, com teste. A Wikipédia recusa pedidos do computador do Claude na nuvem; testar só no GitHub.
- **Uso da IA:** 3,4 milhões de tokens em 17 chamadas, até antes do envio; uso equivalente 0,8 milhão, com releitura a 0,05. Retrabalho: dois consertos depois dos ensaios e um teste que parou o CI. O radar não usa IA.
- **Serve para:** canal novo de qualquer assunto, só com uma ficha; MVP7, que recebe o tema.
- **Próximo passo:** o Founder decide o merge.

### Canais parecidos, 01/01/2027: construído e autorizado pelo Founder

Como usar e limites: [Canais parecidos](../temas-e-fontes/RADAR.md#canais-parecidos). Primeira leitura: execução 53176255368, cinco canais.

- **Resultado:** na Turma da Mônica, oito dos dez mais vistos são a mesma série de historinhas sem aula, de 1 min 24 s a 1 min 47 s; a tirinha falada e a propaganda ficaram no fim. No Show da Luna, ganham as maratonas de 34 a 68 minutos, que juntam episódios; clipe musical e álbum ficam no fim. No Smile and Learn, canção de bicho aparece nas duas pontas: o formato sozinho não garante.
- **Para a Turma do Polvo:** reforça a historinha de cerca de 1 min 30 s. Juntar vídeos numa maratona fica para quando houver pelo menos dez.
- **Qualidade:** sem nota. Pior defeito: os dois canais pequenos têm 4 e 10 vídeos comparáveis, pouco para concluir; o Clube dos Porquês tem quase nenhuma visualização e deve ser trocado.
- **Aprendemos:** a chave `YOUTUBE_API_KEY` funciona, e uma leitura gasta cerca de 21 unidades da cota diária.
- **Não funcionou:** baixar o arquivo da execução no Claude na nuvem; por isso a página vai para um rascunho.
- **Reaproveitado:** leitor da API da PR 359.
- **Próximo passo:** na segunda, juntar esta página e os dez temas do Radar 2 e entregar três temas com prova, historinha e destino: FAZER, TESTAR ou RESERVA.

## Pedido do Founder, 01/01/2027: sugerir canal, não só tema

"Eu tenho que basear nos números, não no que eu acho." O sistema sugere canal por conta própria e se defende, e também julga a ideia que o Founder trouxer. Um tema bom pode ir para canal que já existe ou virar sugestão de canal novo. Testar de fora para cá e daqui para fora. Cruzar várias fontes e países, com peso para cada uma. [Guia](../temas-e-fontes/RADAR.md#sugerir-canal).

## Fora daqui

Escrever roteiro, mexer no motor, publicar, traduzir vídeo, calcular métrica com dado público do YouTube (a política proíbe) e copiar vídeo de concorrente.

## Procurar antes de criar

- Biblr: `scripts/market_signals.py`, `scripts/theme_opportunities.py`, `scripts/acervo_livre.py`, `vbp/editorial_opportunity.py`, `vbp/market_opportunities.py`, `config/mercados/`.
- AVP: `docs/ideias/ESTUDIO-ESTILOS-E-CANAIS.md`, `docs/ideias/2026-12-30-lote-conversa-founder.md`, `docs/ideias/2026-12-22-eastern-market-intelligence.md`, `docs/ideias/I16-POS-JOGO-MERCADOS.md`.
- Internet: se a API do Google Trends já abriu; APIs de busca da Coreia, com custo e cadastro; outros acervos gratuitos com licença comercial.

**Parar se:** as sugestões não superarem a escolha do Founder depois de 12 vídeos comparáveis.
