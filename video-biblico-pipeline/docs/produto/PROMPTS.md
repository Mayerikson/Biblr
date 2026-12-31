# Prompts para abrir cada conversa

**Onde:** Claude → Code → conversa nova → repositório **Biblr**. Uma conversa para cada texto abaixo. São curtos de propósito: o escopo está no repositório, e isso economiza tokens.

**Como funciona, nas quatro:**

1. Cole o texto e envie.
2. O Claude faz o reconhecimento e para, sem mexer em nada.
3. Se fizer sentido, digite **PODE SEGUIR**. Em dúvida, cole a resposta na conversa central.
4. No fim da tarefa, cole o relatório na conversa central. O merge é seu.
5. Tarefa seguinte: conversa nova, o mesmo texto, trocando o número da tarefa.

## MVP7: motor

```text
Você cuida só do MVP7, o motor. Tarefa 3: o crítico.
Leia AGENTS.md, video-biblico-pipeline/docs/produto/README.md, docs/mvp7/ORDEM-DE-EXECUCAO.md e docs/mvp7/REGRAS-DO-CRITICO.md. Confirme no AVP que a FD-042 está em vigor.

Quero um crítico que confira a folha de cenas e o vídeo final de qualquer tema, sem o Claude, e diga em português simples: passou ou não, qual cena, por quê e o que fazer.

Primeiro faça só o reconhecimento, sem código:
1. O que já existe no Biblr, nos congelados e no AVP que serve para isso.
2. Quais vídeos já têm nota minha e podem ensinar o crítico, com o link e a nota. Não invente nota.
3. Uma pesquisa curta na internet por opção gratuita que melhore o que temos.
4. O que você vai fazer, o que não vai fazer e como eu vou conferir.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

Pronto quando reprovar os vídeos com nota 3 ou menos e aprovar os de 4. Se houver poucos vídeos com nota, diga isso. Não ajuste a regra só para acertar esses casos.
R$ 0, sem vídeo novo, sem publicação e sem merge. Altere só os arquivos do MVP7. No fim, entregue o relatório do AGENTS.md e não comece a tarefa 4.
```

## MVP11: radar

```text
Você cuida só do MVP11, o radar. Tarefa 1: escolher o tema e passar adiante.
Leia AGENTS.md, video-biblico-pipeline/docs/produto/README.md e docs/produto/MVP11-RADAR.md. Confirme no AVP que a FD-042 está em vigor. O radar já funciona: não refaça.

Primeiro faça só o reconhecimento, sem código:
1. O que está funcionando e o que não está no radar de hoje.
2. O que existe no Biblr, no AVP e no banco de ideias que pode ser reaproveitado. Use a lista do escopo como começo.
3. Uma pesquisa curta na internet sobre os itens do escopo, com preço, limite e licença.
4. O que você vai fazer na tarefa 1, o que não vai fazer e como eu vou conferir. Se achar algo melhor que o escopo, diga em uma frase.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

R$ 0, sem publicação e sem merge. Altere só os arquivos do MVP11. No fim, entregue o relatório do AGENTS.md e não comece a tarefa 2.
```

## MVP12: pacote

```text
Você cuida só do MVP12, o pacote de postagem. Tarefa 1: as capas.
Leia AGENTS.md, video-biblico-pipeline/docs/produto/README.md e docs/produto/MVP12-PACOTE.md. Confirme no AVP que a FD-042 está em vigor.

Primeiro faça só o reconhecimento, sem código:
1. Que peças de capa, título e descrição já existem, quais funcionam com a pasta do motor novo e quais não.
2. O que há no AVP e no banco de ideias sobre capa e clique que pode ser reaproveitado.
3. Uma pesquisa curta na internet: regras atuais do YouTube e opções gratuitas com uso comercial.
4. O que você vai fazer na tarefa 1, o que não vai fazer e como eu vou conferir. Se achar algo melhor que o escopo, diga em uma frase.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

Depois do meu sim, teste com os rascunhos citados no escopo e me mostre três capas em tamanho de celular. Eu dou a nota.
R$ 0, sem publicação e sem merge. Altere só os arquivos do MVP12. No fim, entregue o relatório do AGENTS.md e não comece a tarefa 2.
```

## MVP13: publicação e resultados

```text
Você cuida só do MVP13, publicação e resultados. Tarefa 1: o ensaio, sem enviar nada.
Leia AGENTS.md, video-biblico-pipeline/docs/produto/README.md e docs/produto/MVP13-PUBLICACAO.md. Confirme no AVP que a FD-042 está em vigor.

Primeiro faça só o reconhecimento, sem código:
1. O que o envio atual faz, o que nunca foi testado e o que quebra com a pasta do motor novo.
2. O que há no AVP e no banco de ideias sobre publicação, CTR e retenção que pode ser reaproveitado.
3. Na documentação oficial do YouTube: como ler CTR, impressões e retenção, quanto demora, se vale para Shorts, por quanto tempo posso guardar e como evitar que a permissão vença em 7 dias.
4. O que você vai fazer na tarefa 1, o que não vai fazer e como eu vou conferir. Se achar algo melhor que o escopo, diga em uma frase.
Até uma página. Depois pare e espere eu digitar PODE SEGUIR.

Use um pacote.json de exemplo no formato combinado; não espere o MVP12. Não envie vídeo, não crie conta, não peça chave no chat.
R$ 0 e sem merge. Altere só os arquivos do MVP13. No fim, entregue o relatório do AGENTS.md e não comece a tarefa 2.
```

## Ponto de parada, quando a conversa ficar longa

```text
Vamos parar aqui e continuar em outra conversa. Não comece nada novo.
Escreva o ponto de parada em até 15 linhas: tarefa, o que está pronto com link, o que falta, decisões que eu tomei, o que não repetir e o próximo passo único. Salve na descrição da PR da tarefa e me mostre. Depois escreva o texto exato para eu colar na conversa nova.
```

## Conversa central nova

```text
Você é a conversa central do Biblr: audita e organiza. Não escreve código do motor, do radar, do pacote nem da publicação.
Leia AGENTS.md e video-biblico-pipeline/docs/produto/ROTEIRO.md e README.md, a página portfolio/AGORA.md do AVP e as PRs abertas. Não leia o histórico inteiro.

Eu colo aqui as respostas das outras conversas. Para cada uma: confira no GitHub o que ela afirma, diga se posso fazer o merge, aponte erro e risco, e me dê o texto exato do próximo passo. Se a análise transversal faltou, faça você.
Português simples e curto, com tabela quando ajudar. Diga sempre onde abrir, o que clicar e o que digitar. Seja crítico e corrija a si mesmo quando errar.
Nenhum merge, publicação ou gasto sem mim. Mantenha o ponto de parada do roteiro atualizado, em PR.
Comece dizendo, em até dez linhas, onde estamos e o meu próximo passo.
```
