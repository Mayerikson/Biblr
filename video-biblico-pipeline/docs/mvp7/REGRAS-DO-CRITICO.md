# Regras para o crítico (tarefa 3)

Vieram do teste do Raio-X (ideia I15, FD-041) em 30/12/2026, conferidas depois nos dossiês dos rascunhos. São ponto de partida: calibrar com os vídeos que já têm nota do Founder.

| Nº | Regra | Efeito | Prova |
| --- | --- | --- | --- |
| 1 | A imagem mostra o que a fala diz, desde o primeiro quadro | Reprova | Gato deitado enquanto a fala é sobre queda; guepardo aos 25 s; caixa "trancada" já aberta no farol |
| 2 | A resposta não aparece antes da pergunta | Reprova | No vídeo do gato, "girar o corpo no ar" sai aos 3 s e a pergunta só vem aos 25 s. A conferência atual do roteiro deixou passar |
| 3 | Título, capa e abertura prometem só o que o vídeo mostra | Reprova | A capa do farol diz "Chama do dever" e não há chama |
| 4 | Mais de 6 s sem mudar plano, ação ou luz | Só avisa | O estilo calmo dos salmos usa planos longos. No motor, o limite de 6 s sem filmagem já reprova e continua valendo |
| 5 | Título ou abertura no mesmo molde dos últimos cinco vídeos | Só avisa | Os cinco rascunhos do motor começam com "O segredo". Quatro são do mesmo tema, então a amostra real é de dois temas |

**Onde corrigir a causa:** a regra 2 nasce em `vbp/motor/texto.py`, no passo `tamanho`. A regra 5 também: o pedido do título diz apenas "título curto".

**Limites:** o som não foi avaliado. Do canal de referência, foram vistos por amostra 5 dos 56 Shorts listados. Os limites de 6 s e de cinco vídeos ainda não foram testados.
