# MVP7: relatório da parada

> **CONGELADO pelo Founder em 01/01/2027. O Sandeco é o principal e este motor é o plano B.** Como usar, qualidade esperada e o que falta: [relatório final](RELATORIO-FINAL.md).

> **Autorização do Founder em 01/01/2027: religar o motor para um único vídeo de teste, o da coruja.** Motivo: o MVP11 achou 28 filmagens boas, 24 com giro de cabeça ([lista](../produto/filmagens/coruja.json)). Primeira parte: lista, roteiro e folha, sem voz nem vídeo. A segunda parte, um vídeo só, espera ele digitar **PODE SEGUIR**. Com nota menor que 4, não rodar outro: levar a causa e as opções. R$ 0, sem merge e sem publicar. Nada além disso foi liberado; os outros temas da prova continuam parados.

**O Founder mandou parar o motor em 31/12/2026.** A prova pedia dois de três vídeos com nota 4. Saíram zero. O melhor vídeo do motor ficou com 3,5 (gato e polvo).

**Atenção sobre a coruja:** a falta de filmagem **não foi comprovada**. A busca do MVP11 (53039667631) foi cancelada com a ordem de parar, na segunda de 59 buscas, com o Commons ocupado. Nenhum quadro foi olhado. O que existe é a folha do motor (53021102928): 98% de imagem parada. Parte disso é defeito de busca, não falta de acervo.

## Funciona e pode ser reaproveitado

| Peça | Prova | Onde |
| --- | --- | --- |
| Prévia, folha e parada para o Founder aprovar | Usadas nos temas da prova | `vbp/motor/previa.py` |
| Trocar só a cena ruim, sem mexer nas outras | Cinco cenas trocadas, conferidas por SHA-256 | `vbp/motor/troca.py` |
| Revisor que barra imagem parada e tremida | Barrou duas montagens ruins antes de virarem vídeo | `vbp/motor/revisor.py` |
| Folha que confere os arquivos reais | Reprovou a folha da coruja antes da voz. **A etapa `video` ainda não rodou com ela** | `vbp/motor/provas.py`, PR 466 |
| Montagem, legenda e voz Thiago | O gato e o polvo saíram inteiros | `vbp/motor/montagem.py` |
| Filtro de licença | Só domínio público, CC0 e CC BY | `licence` em `vbp/motor/cenas.py` |

O crítico (`critico.py`) serve só de ajudante: não pegou corpo torcido nem braço a mais.

## Não funcionou

1. **Filmagem.** O roteiro nasce antes das cenas e depois não acha imagem. Céu vermelho: 50% e 49% de imagem parada, contra o limite de 40%.
2. **Busca.** Na coruja, 15 de 39 buscas de vídeo terminaram em "ocupada", e 109 de 260 candidatas se perderam na miniatura, sem motivo registrado. Falha pela metade não avisa.
3. **Descarte por engano.** O motor ignora o original de 1280x720. Em 30 resultados de "owl", isso tirou 7 com coruja no título. **A PR 466 não conserta isso.**
4. **IA aberta como juiz.** No MVP11, recusou lava de verdade e aceitou céu azul como pôr do sol.
5. **Tempo.** O céu vermelho gastou cerca de 7 horas de máquina e a folha da coruja, 97 minutos, sem vídeo. R$ 0. Tokens: NÃO MEDIDO.

## Consertado em 01/01/2027, para o teste da coruja

- **Descarte por engano (3):** o original de 1280x720 entra.
- **Busca (2):** falha pela metade e miniatura perdida aparecem na folha como "BUSCA INCOMPLETA".
- **Roteiro antes da imagem (1):** a etapa `lista` parte das filmagens já olhadas. Não busca e não pergunta nada à IA aberta.

## Para voltar

Só com decisão nova do Founder, nesta ordem:

1. **Contar antes de produzir.** Terminar uma busca que espere o acervo, leia todas as páginas e avise o que faltou. O programa está no ramo `lab/radar-conferir-tema` (`scripts/folha_filmagens.py`), testado só sem rede.
2. **Ter 9 ou mais filmagens boas,** olhadas quadro a quadro pelo Claude ou pelo Founder, não pela IA aberta.
3. **Consertar a busca do motor:** aceitar o original de 1280x720 e avisar falha pela metade.
4. **Escrever o roteiro a partir das filmagens achadas,** como no vídeo da gata Lumpa, que teve nota 4.
5. **Rodar um vídeo só.** Abaixo de 4, encerrar de vez.

Se o acervo grátis não bastar, as opções estão em [fontes de imagem](FONTES-DE-IMAGEM.md): Pixabay e Coverr pedem chave grátis; banco pago só com autorização.

**Atualização:** o [relatório final](RELATORIO-FINAL.md) curto saiu em 01/01/2027. **Ainda falta** o completo que o [escopo](MVP7-PRODUCT-SCOPE.md#registro-por-vídeo-e-relatório-final) pede, com o modelo do AVP e a comparação com o Sandeco.
