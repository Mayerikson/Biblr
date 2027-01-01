# Como preencher o `video.json`

Quem preenche é a conversa que escreve o roteiro e faz o vídeo, não o Founder. O programa `scripts/postar.py` lê esse arquivo e monta a pasta POSTAR sem IA. Modelo vazio: [modelo-video.json](modelo-video.json).

**Este repositório é público.** O `video.json` preenchido, o vídeo e as artes ficam na pasta do vídeo, fora daqui.

## Instrução pronta para a conversa do vídeo

Anexe este arquivo e o `modelo-video.json`, e cole:

```text
Quando eu aprovar o roteiro, preencha o video.json do vídeo seguindo o
PREENCHER-VIDEO.md e o modelo-video.json anexados. Complete os tempos e os
nomes dos arquivos quando o vídeo final ficar pronto. Não me peça para
preencher nada.

Regras:
1. Entregue uma pasta só, com: o vídeo final, a legenda .srt, as três artes
   de capa sem letra e o video.json.
2. As falas precisam ser iguais à legenda, palavra por palavra.
3. Cada fato que o vídeo ensina precisa de uma fonte aberta e lida por você.
   Não escreva fonte de memória. Anote o dia da leitura.
4. Faça três capas diferentes e ponha na ordem da sua preferência: a primeira
   é a que vai ser usada se eu não vetar. Explique a ordem em "motivo".
   A frase tem até 5 palavras e não repete o título. A "prova" é um trecho
   copiado da fala. A frase não pode prometer o que o vídeo não mostra.
5. As artes são deitadas, 16 por 9, com 1920 por 1080, sem nenhuma letra, com
   o personagem inteiro, os oito braços e os olhos certos. Deixe livre o lugar
   da letra: o lado esquerdo ou o alto à esquerda. O canto de baixo à direita
   fica sem nada importante, porque o YouTube põe a duração ali.
6. O que você não souber fica vazio, e você me avisa. Não invente licença,
   fonte, tempo nem nota.
7. Não escreva o aviso aos pais, as fontes nem os créditos dentro da
   descrição: o programa põe sozinho.
8. Confira as regras acima uma a uma antes de entregar.
```

## Campos

`[]` quer dizer que o item se repete.

| Campo | O que é | Obrigatório |
| --- | --- | --- |
| `schema` | Sempre `biblr.video.v1` | Sim |
| `canal` | O nome do canal no YouTube | Sim |
| `numero` | O número do vídeo no canal | Sim |
| `tema` | O tema do vídeo | Sim |
| `idioma` | O idioma, como pt-BR | Sim |
| `metodo` | Como o vídeo foi feito | Sim |
| `estilo_visual` | O estilo das imagens, em uma frase | Sim |
| `gancho` | A frase que abre o vídeo | Sim |
| `tipo_de_gancho` | O tipo do gancho, como pergunta | Sim |
| `mudanca_testada` | O que este vídeo testa de novo | Não |
| `horario` | Dia e hora sugeridos, como 2027-01-05T10:00:00-03:00 | Sim |
| `arquivos.video` | O nome do arquivo do vídeo final | Sim |
| `arquivos.legenda` | O nome do arquivo .srt da legenda | Sim |
| `personagem.nome` | O nome do personagem | Sim |
| `personagem.cor` | A cor do corpo do personagem, como #8A4FD0 | Sim |
| `titulos` | Três títulos: o primeiro é o escolhido, os outros são reservas | Sim |
| `cenas[].fala` | A fala da cena, igual à legenda | Sim |
| `cenas[].descricao` | O que aparece na cena | Sim |
| `cenas[].inicio` | O segundo em que a cena começa | Sim |
| `cenas[].fim` | O segundo em que a cena termina | Sim |
| `fatos[].afirmacao` | O fato que o vídeo ensina | Sim |
| `fatos[].falas` | Os números das falas que dizem esse fato | Sim |
| `fatos[].fontes[].nome` | O nome da fonte, como vai aparecer na descrição | Sim |
| `fatos[].fontes[].endereco` | O endereço da fonte, começando com https:// | Sim |
| `fontes_lidas_em` | O dia em que as fontes foram abertas e lidas, como 2027-01-05 | Sim |
| `capas[].arte` | O nome da imagem sem letra | Sim |
| `capas[].frase` | A frase da capa, com até 5 palavras | Sim |
| `capas[].prova` | O trecho da fala que sustenta a frase da capa | Sim |
| `capas[].lugar` | Onde fica a letra: esquerda ou alto | Sim |
| `capas[].motivo` | Por que esta capa está nesta posição da ordem | Sim |
| `capas[].empurrar` | Quantos pontos empurrar a imagem para a direita, para caber a letra | Não |
| `descricao.texto` | Os parágrafos da descrição | Sim |
| `descricao.pergunta` | A pergunta para conversar em família | Sim |
| `palavras_chave` | As palavras-chave | Sim |
| `hashtags` | As hashtags, começando com # | Sim |
| `creditos.voz.nome` | O nome da voz | Sim |
| `creditos.voz.credito` | A linha de crédito da voz | Sim |
| `creditos.voz.licenca` | A licença de uso da voz | Sim |
| `creditos.voz.observacao` | Ressalva ou endereço dos termos, se houver | Não |
| `creditos.desenhos.credito` | A linha de crédito dos desenhos | Sim |
| `creditos.desenhos.autor` | Quem é o autor dos desenhos | Sim |
| `creditos.desenhos.licenca` | A licença dos desenhos | Sim |
| `creditos.desenhos.ferramenta` | A ferramenta usada nos desenhos | Sim |
| `creditos.desenhos.observacao` | Ressalva ou endereço dos termos, se houver | Não |
| `creditos.som.credito` | A linha de crédito do som ou da música | Sim |
| `creditos.som.licenca` | A licença do som ou da música | Sim |
| `creditos.som.observacao` | Ressalva ou endereço dos termos, se houver | Não |

**Valores que se repetem na Turma do Polvo:** canal `Turma do Polvo`, idioma `pt-BR`, personagem `Oito`, cor `#8A4FD0`, horário terminando em `-03:00`. Copie os créditos e as licenças do vídeo anterior só se nada mudou.

- `arquivos` e `arte`: nome dentro da pasta do vídeo; pode ter subpasta, como `artes/arte-1.png`.
- `lugar`: `esquerda` usa a metade esquerda; `alto` usa o alto à esquerda.
- `empurrar`: só se o personagem ficar embaixo da letra. É um número de 0 a 600, numa imagem de 1920 de largura. O programa estica a faixa da esquerda para cobrir o espaço; serve para céu liso.
- `pergunta`: começa com letra minúscula, porque vem depois de "Para conversar em família:".

## Se algo estiver errado

O programa para e diz tudo de uma vez. Exemplo: `Falta "fatos, item 2, fontes, item 1, endereco": o endereço da fonte, começando com https://.`
