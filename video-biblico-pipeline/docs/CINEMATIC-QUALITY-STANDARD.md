# Biblr — Cinematic Quality Standard

**Versão:** 1.0-draft
**Status:** padrão proposto para planejamento; implementação não presumida
**Escopo:** storyboard, geração/curadoria de imagens, animação, edição e revisão audiovisual.

## 1. Objetivo

Definir critérios verificáveis para que cada decisão visual e cinematográfica sirva à narrativa, preserve a plausibilidade histórica e mantenha continuidade, sem impor um estilo único ou produzir variedade aleatória.

## 2. Bíblia Visual do episódio

Antes da produção de imagens, registrar quando aplicável:
- período histórico e localização;
- arquitetura, objetos, materiais, vestuário e condições ambientais pertinentes;
- fichas de personagens, idade aparente narrativa, traços, figurino e referências aprovadas;
- paleta contextual, iluminação e atmosfera;
- fontes/referências usadas para decisões históricas;
- elementos deliberadamente ficcionais ou incertos.

A Bíblia Visual é versionada por episódio. Alterações devem indicar motivo e cenas afetadas.

## 3. Contrato cinematográfico da cena

Cada cena deve poder declarar:
- `scene_id` e versão do storyboard;
- função narrativa e informação que comunica;
- ação, personagem, local, época e objetos relevantes;
- escala e ângulo do plano;
- composição e ponto de atenção;
- movimento de câmera e sua motivação;
- movimento do sujeito;
- iluminação, atmosfera e profundidade;
- duração estimada e transição;
- referências visuais e evidências históricas relacionadas;
- dependências de continuidade com cenas anteriores/posteriores.

Campos podem ser opcionais quando não aplicáveis; não preencher com escolhas arbitrárias.

## 4. Gramática de câmera

Movimentos como pan, tilt, dolly, truck, tracking, orbit, crane, push-in e pull-back são recursos, não efeitos obrigatórios. O storyboard deve explicar a intenção (revelar espaço, acompanhar ação, enfatizar reação, criar distância, estabelecer escala etc.). Evitar movimento incompatível com a ação, geografia ou ponto de vista.

## 5. Continuidade

Verificar consistência de personagem, figurino, objetos, posição relativa, geografia, clima, iluminação, direção de movimento e eixo de ação. Uma quebra intencional deve ser registrada como decisão narrativa.

## 6. Quality Gate de imagem e vídeo

Avaliar cada dimensão como `PASS`, `WARN`, `FAIL` ou `NOT_ASSESSED`:
1. aderência ao briefing e à função narrativa;
2. plausibilidade histórica e ausência de anacronismos relevantes;
3. continuidade com a Bíblia Visual;
4. composição, legibilidade e hierarquia;
5. anatomia/objetos e artefatos visuais;
6. adequação do movimento à ação e à câmera;
7. continuidade temporal entre frames/cenas;
8. áudio, sincronização e inteligibilidade, quando aplicável;
9. requisitos técnicos de saída e plataforma.

Falhas factuais, de direitos, segurança ou integridade do artefato devem bloquear o avanço conforme as políticas existentes. Uma pontuação média não pode compensar falha crítica.

## 7. Eficiência

Aprovar imagem-base antes de animação sempre que o fluxo e o provedor permitirem. Regerar apenas dimensões/localizações necessárias quando houver suporte. Toda tentativa deve respeitar `Budget`, timeouts, limites e checkpoints existentes. Não aumentar automaticamente resolução, duração, quantidade de variantes ou chamadas sem justificativa.

## 8. Observabilidade e explicabilidade

Registrar artefato/hash, cena, prompt/template versionado quando permitido, provedor/modelo, parâmetros relevantes, referências, custo, duração, tentativas, avaliador, resultado por dimensão e motivo de revisão. Não registrar segredos. A explicação deve descrever critérios e evidências observáveis; não solicitar nem armazenar raciocínio privado interno do modelo.

## 9. Aprovação humana

A aprovação humana permanece necessária nos gates editoriais, factuais, de direitos e pacote final já definidos. Avaliação automatizada pode recomendar e bloquear por regra objetiva, mas não substitui autoridade editorial humana.

## 10. Critérios de aceite do padrão

- O storyboard representa a função narrativa de cada cena.
- Movimentos de câmera possuem motivação explícita quando usados.
- A continuidade é comparada com referências versionadas.
- As avaliações apresentam status por dimensão e justificativas observáveis.
- Limitações e incertezas são declaradas.
- Custos e tentativas são rastreados pelo Observer/Budget existentes.
- Nenhuma etapa é declarada implementada sem código, testes e homologação em episódio real.
