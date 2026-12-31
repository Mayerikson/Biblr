# Regras para o crítico (tarefa 3)

As cinco primeiras vieram do teste do Raio-X (ideia I15, FD-041) em 30/12/2026; a 6 e a 7, do teste do Antares no mesmo dia. As cinco primeiras foram conferidas depois nos dossiês dos rascunhos. São ponto de partida: calibrar com os vídeos que já têm nota do Founder.

**A coluna "Efeito" é a proposta original. O que vale está em "Regras fixadas para o primeiro teste", abaixo.**

| Nº | Regra | Efeito | Prova |
| --- | --- | --- | --- |
| 1 | A imagem mostra o que a fala diz, desde o primeiro quadro | Reprova | Gato deitado enquanto a fala é sobre queda; guepardo aos 25 s; caixa "trancada" já aberta no farol |
| 2 | A resposta não aparece antes da pergunta | Reprova | No vídeo do gato, "girar o corpo no ar" sai aos 3 s e a pergunta só vem aos 25 s. A conferência atual do roteiro deixou passar |
| 3 | Título, capa e abertura prometem só o que o vídeo mostra | Reprova | A capa do farol diz "Chama do dever" e não há chama |
| 4 | Mais de 6 s sem mudar plano, ação ou luz | Só avisa | O estilo calmo dos salmos usa planos longos. No motor, o limite de 6 s sem filmagem já reprova e continua valendo |
| 5 | Título ou abertura no mesmo molde dos últimos cinco vídeos | Só avisa | Os cinco rascunhos do motor começam com "O segredo". Quatro são do mesmo tema, então a amostra real é de dois temas |
| 6 | O personagem principal não muda de aparência nem de estilo. Misturar filmagem, foto e animação pode (ajuste do Founder em 30/12) | Reprova | Teste do Antares: o gato misturou 3D com gato real e teve 3,8 por isso; o polvo, com o mesmo personagem nas nove cenas, não teve essa queixa |
| 7 | A voz combina com o personagem e o público | Só avisa | O mesmo vídeo do polvo foi de 3,8 para 4,5 trocando só a voz, de narradora comum para personagem infantil animado |

**Onde corrigir a causa:** a regra 2 nasce em `vbp/motor/texto.py`, no passo `tamanho`. A regra 5 também: o pedido do título diz apenas "título curto".

**Limites:** a regra 7 vem de um vídeo só, com um avaliador. No Raio-X, o som não foi avaliado. Do canal de referência, foram vistos por amostra 5 dos 56 Shorts listados. Os limites de 6 s e de cinco vídeos ainda não foram testados.

## Regras fixadas para o primeiro teste

**Escritas em 30/12/2026, antes de rodar o crítico em qualquer vídeo, e aprovadas pelo Founder com ajustes.** Não mudam para acertar um vídeo. Código: `vbp/motor/critico.py`.

| Regra | Pode | Quando dispara | De onde veio |
| --- | --- | --- | --- |
| Assunto certo | **Reprovar** | O nome do arquivo diz outro bicho; ou dois olhares da IA veem com certeza um bicho sem parentesco; ou, em tema sem bicho, a imagem e o arquivo são de outro assunto. Dúvida só avisa | Guepardo no vídeo do gato |
| Personagem principal igual | **Reprovar** | O personagem fixo muda, ou o mesmo bicho vira desenho animado só em parte do vídeo. Misturar filmagem, foto e animação pode | Gato do Antares, um vídeo só; ajuste do Founder em 30/12 |
| Imagem faz o que a fala diz | Avisar | A fala descreve uma ação visível e a imagem mostra outra | Raio-X |
| Resposta só depois da pergunta | Avisar | Uma frase antes da pergunta já explica | Raio-X |
| Título e abertura cumprem o que prometem | Avisar | Prometem ver algo que nenhuma cena mostra | Raio-X. O motor não faz capa, então ela não é conferida |
| Sem imagem repetida | Avisar | Mesmo arquivo, ou forma e cor quase iguais | Palpite |
| Sem frase repetida | Avisar | 70% das palavras longas iguais | Limite do roteirista |
| Começo rápido | Avisar | Voz depois de 1 s, ou primeira frase com mais de 9 palavras | Palpite e limite do roteirista |
| Sem silêncio longo | Avisar | 2 s sem fala, ou 1 s sem som nenhum | Palpite |
| Pouca imagem parada | Avisar | Tela congelada por 2 s; mais de 40% do vídeo, ou de 6 s seguidos, sem filmagem | Limites do revisor, sem nota que os prove |
| Muda algo a cada 6 s | Avisar | 6 s sem corte e quase sem mudança | Raio-X, sem teste |
| Final sem corte brusco | Avisar | Acaba menos de 0,4 s depois da fala, ou a música não some | Palpite |
| Título fora do molde gasto | Avisar | Começa com "O segredo" | Cinco rascunhos do motor |

**Respostas possíveis:** `PASSOU`, `NÃO PASSOU` e `NÃO CONSEGUI CONFERIR`. Se a IA não vê uma cena, o vídeo não ganha "passou".

**Vídeo sem voz:** as regras de fala dão `NÃO SE APLICA`. A nota dele não prova essas regras.

**Quando um aviso vira reprovação:** só depois das notas do Founder, em PR própria, com os casos a favor e contra. Nenhum aviso sobe por um vídeo só.

**Não conferido:** a regra 7 (voz combina com o público), gosto, capa e movimento tremido no vídeo final. O tremido continua no revisor da montagem.

**Limite desta fixação:** os dossiês dos rascunhos já tinham sido lidos no reconhecimento, e o guepardo é o caso que criou a regra de assunto. O gato não serve como prova independente dela.
