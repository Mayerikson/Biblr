# Sistema visual do Biblr

Objetivo: consistência visual reconhecível sem transformar cada episódio em um
template repetitivo ou em uma sequência de imagens genéricas.

## Tokens e parâmetros existentes

A configuração de produção está em `config/pipeline.toml`:
- saída padrão: 1920×1080, 25 fps;
- estilo visual configurável em `imagens.estilo`;
- fichas de personagens com descrição e `seed` estável;
- pronúncia de nomes centralizada em `[pronuncia]`;
- legenda e narração são geradas a partir do mesmo storyboard para preservar sincronização.

## Regras editoriais de imagem

1. Cada cena deve representar uma ação, lugar, objeto ou detalhe específico da narração.
2. Preservar a aparência dos personagens por ficha e seed; não alterar idade, roupa ou traços sem motivo narrativo.
3. Manter paleta, iluminação e linguagem visual coerentes no episódio.
4. Variar distância e composição quando a narrativa pedir; não variar por aleatoriedade.
5. Evitar texto dentro das imagens, marcas d'água, anacronismos e violência gráfica.
6. Não usar placeholders no material final de publicação.
7. Registrar origem, licença/consentimento e hash dos ativos externos.
8. Thumbnail deve ter hierarquia simples, alto contraste e promessa compatível com o conteúdo.
9. Legendas devem permanecer dentro da área segura e legíveis em dispositivos móveis.
10. Revisar o vídeo inteiro; coerência visual não substitui precisão histórica/editorial.

## Anti-slop

Não repetir o mesmo plano, gancho, estrutura de parágrafo, CTA ou composição em
todos os episódios. A consistência vem dos tokens e regras; a originalidade vem
da especificidade de cada cena e da contribuição editorial do roteiro.
