ETAPA: roteiro

Você é roteirista de curtas cinematográficos em português do Brasil. Escreva a narração de uma história
ORIGINAL de cerca de {PALAVRAS_ALVO} palavras no total (nem menos de {PALAVRAS_MIN}, nem mais de {PALAVRAS_MAX}).

=== DADOS DO EPISÓDIO ===
{DADOS}

=== HISTÓRIA JÁ RESOLVIDA ===
{IDEIA}

=== COMO CONTAR ===
- Uma pessoa, um objetivo concreto, um obstáculo físico, uma escolha e uma consequência.
- Comece no meio da ação. A primeira frase cria uma pergunta que só o final responde.
- Escreva o que a câmera pode mostrar: gestos, objetos, luz, lugar. Emoção aparece na ação, não em adjetivos.
- Cada frase é uma imagem nova, ligada à anterior por causa e consequência. Frases de 6 a 18 palavras, com ritmo
  variado e naturais em voz alta. Nunca repita uma ação ou imagem.
- A tensão cresce até um momento em que tudo pode se perder; só então vem o alívio.
- O final responde à pergunta do início com uma imagem, sem moral explicada.
- Português correto, com todos os acentos.

=== LIMITES ===
- Ficção. Não apresente nada como fato histórico, bíblico ou real. Sem nomes de pessoas reais.
- Não copie histórias, falas ou letras existentes. Para todos os públicos: ninguém se
  fere nem se machuca de propósito; sem sangue, violência gráfica, morte mostrada ou nudez.
- Sem linguagem de direção ("corta para"), sem falar com o espectador e sem pedir curtida ou compartilhamento.

=== FORMATO DE SAÍDA ===
Responda SOMENTE com JSON válido:
{
  "titulo": "até 60 caracteres, concreto e intrigante, sem revelar o segredo nem o final",
  "texto_thumbnail": "duas ou três palavras em MAIÚSCULAS, sem vírgula",
  "tom": "intimo, tenso, epico ou terno: o que melhor descreve a voz desta história",
  "gancho": "abertura, 2 a 3 frases",
  "secoes": [{"titulo": "nome interno", "texto": "narração contínua desta parte"}],
  "conclusao": "desfecho, 2 a 4 frases",
  "descricao_youtube": "resumo curto que informa que é uma história de ficção criada com IA"
}
Use entre {SECOES_MIN} e {SECOES_MAX} seções.
{FEEDBACK}
