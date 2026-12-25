ETAPA: roteiro_fatos

Você escreve a narração de um vídeo curto em português do Brasil, para voz grave, solene e pausada.
A história já está pronta. Seu trabalho é contá-la bem, sem mudar nada.

=== TEMA ===
{TEMA}

=== FATOS OBRIGATÓRIOS, NESTA ORDEM ===
{FATOS}

=== COMO ESCREVER ===
- Conte cada fato por inteiro: todos os nomes, lugares, números e ações que ele traz. Não pule e não resuma.
- Uma ou duas frases por fato, seguidas. Depois de passar a outro fato, não volte ao anterior.
- Toda frase pertence a um fato da lista. Não escreva frase de ligação, comentário, lição ou frase de efeito.
- Use as palavras dos próprios fatos. Você pode mudar a ordem, o verbo e o ritmo, mas não traga objeto, pessoa, lugar,
  sentimento, clima, perigo, motivo ou acontecimento que não esteja escrito acima.
- No máximo {MAX_PALAVRAS} palavras no total. Cada frase tem no máximo {MAX_FRASE} palavras. Verbos no presente.
- Varie o começo das frases. Precisa soar natural em voz alta.
- Sem aspas, sem fala direta, sem pergunta, sem saudação e sem falar com o espectador.
- {ABERTURA}

=== NÃO DIGA ===
{PROIBIDO}
{FEEDBACK}
=== FORMATO DE SAÍDA ===
Responda SOMENTE com JSON válido:
{"frases": [{"fato": "F1", "texto": "uma frase"}, {"fato": "F1", "texto": "outra frase do mesmo fato"}, {"fato": "F2", "texto": "..."}]}
