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

<!-- BIBLR-QUALITY-EXTENSION-2026-12 -->
## Extensão — Design System operacional e prevenção de AI Slop

O sistema visual deve produzir reconhecimento de marca sem transformar episódios diferentes em variações do mesmo template.

### Camadas do sistema
1. **Identidade da marca:** paleta institucional, tipografia, hierarquia, tratamento de títulos, thumbnails e elementos recorrentes. Valores concretos devem ser aprovados pelo responsável editorial; não inventar tokens de marca.
2. **Bíblia visual do episódio:** época, geografia, arquitetura, clima, paleta contextual, iluminação, personagens, figurinos, objetos e referências visuais autorizadas.
3. **Gramática cinematográfica:** escala de plano, ângulo, composição, profundidade, movimento de câmera e motivação dramática.
4. **Regras de plataforma:** proporção, safe areas, legibilidade móvel, duração e requisitos técnicos versionados.

### Regras anti-slop
- Não repetir automaticamente ganchos, metáforas, estrutura de parágrafos, CTAs, enquadramentos ou composições entre episódios.
- Não variar elementos apenas para criar aparência de variedade; cada escolha deve ter função narrativa ou editorial.
- Evitar adjetivos cinematográficos vagos sem parâmetros visuais concretos.
- Usar referências aprovadas e específicas; não tratar um prompt longo como substituto de direção de arte.
- Separar consistência (preservar identidade e continuidade) de repetição (reutilizar a mesma solução sem justificativa).
- Registrar exceções deliberadas e decisões editoriais relevantes.

### Avaliação visual
Avaliar separadamente: aderência à referência, continuidade, composição, legibilidade, plausibilidade histórica, artefatos visuais e adequação à intenção narrativa. Cada dimensão deve aceitar `PASS`, `WARN`, `FAIL` ou `NOT_ASSESSED`, com justificativa curta e evidência observável. Não converter avaliação subjetiva de modelo em fato objetivo.

### Tokens e implementação
Antes de definir novos tokens, inventariar `config/pipeline.toml`, `imagens.estilo`, fichas de personagens, seeds, presets e componentes existentes. Mudanças de tokens devem ser versionadas e compatíveis com episódios anteriores. Não alterar configuração de produção automaticamente.
