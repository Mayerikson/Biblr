# Padrão editorial documental híbrido — MVP

## Objetivo

Definir o padrão mínimo para documentários do Biblr: narrativa cinematográfica e acessível, rigor histórico, distinção entre fatos e interpretações e revisão humana.

## Duração

Alvo editorial: 10–12 minutos. A estimativa técnica considera palavras efetivamente narradas e velocidade configurada; contagem de palavras é aproximação, não garantia. A duração final só é confirmada após TTS e render.

## Roteiro

- Gancho completo, com frase inteligível e pergunta, contraste ou informação que estabeleça o tema.
- Seções com progressão narrativa e contribuição factual distinta.
- Linguagem acessível; explicar termos técnicos na primeira ocorrência.
- Distinguir evidência, interpretação acadêmica e hipótese.
- Conclusão que retome a questão inicial.
- CTA opcional; quando preenchido, deve ser convite explícito, específico e sem pressão.
- Revisão humana de gramática, consistência terminológica, repetição e afirmações factuais antes da aprovação.

## Fontes e evidências

Os nomes de referência aceitos pelo validador são uma lista de permissões do episódio; não comprovam, por si só, existência, qualidade ou pertinência da fonte. O editor deve conferir SOURCE/EVIDENCE/CLAIM/CITATION e confirmar sustentação identificável para afirmações históricas relevantes.

Não declarar uma afirmação como verificada apenas porque o nome de uma referência aparece no JSON. Gancho e conclusão sem referência explícita não devem receber fontes inventadas pelo storyboard.

## Storyboard híbrido

Cada cena recebe um `tipo_visual` determinístico:
- `representacao_de_artefato`: manuscritos, rolos, fragmentos e objetos arqueológicos;
- `reconstrucao_artistica`: comunidades e contextos históricos;
- `representacao_de_conservacao`: laboratório, preservação e técnicas científicas;
- `visualizacao_geografica`: mapas e relações espaciais;
- `paisagem_historica`: ambiente e geografia histórica;
- `ilustracao_narrativa`: fallback para conteúdo sem gatilho específico.

Esses rótulos orientam imagens geradas; não atestam autenticidade documental. Uma reconstrução artística nunca deve ser apresentada como fotografia histórica ou evidência primária. As fontes associadas à narração são preservadas e incluídas no contexto enviado ao gerador de descrições.

O enquadramento não deve impor personagens em cenas de objetos, mapas ou ambientes vazios. A descrição deve seguir o sujeito real da cena. A variedade de planos e movimentos continua sob regras determinísticas e explicáveis.

## Quality Gate implementado

Para conteúdo configurado como `documental`, o validador verifica:
- Gancho com pelo menos oito palavras e encerramento de frase.
- CTA preenchido com convite explícito quando presente no campo.

Essas salvaguardas não avaliam verdade histórica, gramática completa, licenciamento ou qualidade narrativa global. A aprovação humana continua obrigatória.
