# MVP4: relatório final da linha "pessoas em movimento"

**Congelado em 30/12/2026 pelo Founder (FD-040).** Este relatório cobre o trabalho de 29 e 30/12 na branch `lab/animar-farol-001`. Não é aceite do MVP4: nenhum vídeo completo foi aprovado.

## Resultado em uma frase

O Biblr transforma um rascunho aprovado (roteiro, fotos e voz) em cenas com pessoas em movimento, voz e legenda, a R$ 0, mas gasta cerca de uma hora de GPU grátis para cada 5 segundos de vídeo.

## Notas do Founder

| Peça | Nota | Observação dele |
| --- | --- | --- |
| Clipe de 5 s, LTX no Hugging Face | 4 | Mão estranha no vidro |
| Prévia de 25 s, LTX | 3,8 | Imagem fosca |
| Clipe de 5 s, Wan 2.2 no Kaggle | 4 | Vela estranha |
| Segunda versão, vela corrigida | 4 | Ela quase não olha para o farol |
| Cenas 7 e 11, 19 s, feitas inteiras pelo Biblr | 4 | Só a voz |
| As mesmas com a voz Thiago | Vídeo "muito bom" | Não gostou da voz nesta história |
| As mesmas com a voz do ElevenLabs | 3,9 | Olho parece cego; o nome Elora é difícil |

## O que funcionou

- **Movimento com pessoas de graça.** Wan 2.2 TI2V-5B em 1280x704, dividido entre as duas GPUs T4 do Kaggle. Cerca de 52 min por clipe de 5 s.
- **Uma etapa por vez, com parada.** `renderizador.yml` lê um pedido, roda uma etapa e para em um rascunho para o Founder ver.
- **Refazer só o que falhou.** Uma foto, a voz ou uma cena foram trocadas sem refazer o resto. O clipe mais novo substitui o antigo na montagem.
- **Correção de foto sem mudar a pessoa.** FLUX.2 klein 4B (Apache 2.0) no Kaggle: cerca de 80 s por opção. Trocou só os olhos; rosto, pose, roupa e luz foram mantidos.
- **Conferência automática de clipe.** Mede nitidez contra a foto de origem, movimento e duração. Aprovou os 9 clipes do Wan e barrou os 3 do LTX que foram testados. Não percebe olho, mão ou rosto errado.
- **Legenda no tempo da fala.** O ElevenLabs devolve o tempo de cada palavra; o roteiro é conferido palavra por palavra.
- **Emendas.** Clipes que começam no último quadro do anterior juntaram sem salto visível nos três pontos conferidos.

## O que travou

| Problema | Efeito | Situação |
| --- | --- | --- |
| Velocidade | 87 s de vídeo pedem cerca de 15 h de GPU; a cota é de 30 h por semana | Limite real desta linha |
| Fila do Kaggle | 37 e 31 min de espera em 30/12 | Sem solução; não gasta cota |
| Hugging Face | 5 clipes por dia; imagem fosca com o decodificador `conv` | Modo `diffusion` nunca foi testado |
| NVIDIA | A chave vale, mas a rota do Cosmos responde 404 | Bloqueio do fornecedor em 29/12 |
| Editar foto em CPU | Não terminou em 1h45 | Abandonado; usar GPU |
| Objetos de papel nas mãos | Os retratos mudam de forma | Regra nova no plano; não testada |
| Cor dos olhos | Na cena 11 refeita, passa de castanho a azul quando ela vira | Aberto |
| Personagem | Rosto e casaco mudam entre as cenas | A edição de foto indica um caminho; não testado |
| Fila de fornecedores | Pedida pelo Founder | Não construída |

O defeito do olho nasceu na foto do Estúdio, não na animação. **Conferir a foto antes de animar teria economizado uma rodada inteira.**

## O que o MVP7 pode aproveitar

Sempre por PR separada, como manda a FD-040. Os números são os da `ORDEM-DE-EXECUCAO.md`.

| Tarefa do MVP7 | Peça pronta aqui | Cuidado |
| --- | --- | --- |
| 1. Prévia e storyboard | Padrão "uma etapa, um rascunho, parar" de `renderizador.yml` | Hoje o pedido é um arquivo, não um formulário |
| 2. Refazer só o que falhou | `adjust`, `pick` e a montagem de `renderer.py`; conferência por SHA-256 | **É a peça mais útil.** O formato das cenas é o do Estúdio |
| 2 e 5. Trocar foto e fazer capa | `kaggle_flux_kernel.py` | Usa GPU do Kaggle e depende da fila |
| 3. Crítico | `inspect` de `renderer.py`: fosco, parado, incompleto | Os limites vieram de poucos clipes. A nitidez só vale com a foto de origem ao lado |
| Cena sem acervo | `animate_kaggle.py` e `kaggle_wan_kernel.py` | Uma hora por 5 s: usar em uma ou duas cenas por vídeo, não no vídeo todo |
| Legenda | `tidy`, `phrases` e o respiro de 1 s no fim | Evita palavra sozinha na tela e corte na última palavra |
| Voz para histórias | `voice_eleven.py` | Plano grátis é só para uso não comercial e com crédito. Não usar em vídeo monetizado |

**Lições para o motor**

1. Conferir a imagem parada antes da parte cara.
2. Pedir um movimento por clipe, dizer o que fica parado e para onde a pessoa olha.
3. A Thiago funciona em curiosidades; o Founder não gostou dela em história emotiva.
4. Medir a causa antes de refazer: nitidez, memória e fila tinham causas diferentes da primeira suspeita.

**Não aproveitar:** `animate_nvidia.py`, enquanto a rota estiver fora, e `animar-cena.yml` com o decodificador `conv`.

## O que ficou guardado

- **Código, testes e fotos:** branch `lab/animar-farol-001`. Não foi mesclada na `main`.
- **Vídeos, vozes e planos:** releases em rascunho com os prefixos `animar-`, `render-`, `voz-`, `imagem-`, `plano-` e `final-`. Não apagar.
- **Melhor prévia vista pelo Founder:** `final-estudio-FAROL002-51475702738-52770660709`.
- **História completa:** narração de 87 s com o nome Laura em `voz-…-52772039058`; plano de movimento em `plano-…-52801493919`.
- **Cena 11 corrigida:** `render-estudio-FAROL002-51475702738-52809165669`, enviada antes do congelamento e salva depois dele: 2 clipes e prévia de 10,5 s com a voz da Laura. Ela olha para o horizonte até o fim e nenhum olho parece cego. **Defeito novo: o olho começa castanho e fica azul quando ela vira.** Sem nota do Founder.

## Estado e retomada

- Gerações novas: paradas. Tarefas agendadas desta linha: desligadas. Gasto: R$ 0.
- **NOT RUN:** montagem com a voz da Laura, cenas 1 a 6 e 8 a 10, vídeo completo, personagem fixa, revisão independente.
- **Para retomar**, só por decisão do Founder e depois da etapa 2 do MVP7: pedido com `etapa = "montar"` e `cenas = [7, 11]`, nota do Founder, teste de personagem fixa e só então as cenas 1 a 5.
