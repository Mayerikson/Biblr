# Ficha do vídeo

**Regra do Founder, 30/12/2026:** todo vídeo tem ficha, de qualquer projeto, canal ou ferramenta. Sem ela, não dá para saber depois por que um vídeo foi bem ou mal.

## Como obriga

| Momento | O que acontece sem a ficha |
|---|---|
| Fluxo do GitHub que mexe com vídeo | O teste automático reprova a mudança |
| Entrega do rascunho (MVP7, salmos e Estúdio) | O fluxo para e o rascunho não é criado |
| Envio pelo Biblr ao YouTube | Bloqueado, também se faltar canal, tipo de gancho, capa, horário ou nota |
| Vídeo feito fora desses fluxos (Antares, Kaggle, à mão) | O agente precisa criar a ficha antes de mostrar o vídeo. É regra no `AGENTS.md`, não trava de código |

## O que ela guarda

- **Na produção:** projeto, método, tema, título, idioma, formato, duração, voz, estilo visual e gancho.
- **Antes de publicar:** canal, tipo de gancho, capa, horário e nota do Founder.
- **Se houver:** o que incomodou, onde travou, tempo de produção, mudança testada e endereço.
- **Depois, em 24 horas, 7 e 28 dias:** views, retenção, CTR, quem ficou no Short, curtidas, comentários, compartilhamentos e inscritos.

O que não se sabe fica nulo. Ninguém preenche por palpite.

## Como usar

```
python scripts/ficha_video.py criar PASTA/video.mp4 projeto=MVP4 metodo=Kaggle tema="..." titulo="..." gancho="..." idioma=pt-BR estilo_visual="pessoas" voz="..."
python scripts/ficha_video.py anotar PASTA/video.mp4 canal=animais nota_do_founder=4 7d.views=1200
python scripts/ficha_video.py conferir PASTA/video.mp4 --para-publicar
```

`criar` lê duração e formato do próprio arquivo e aproveita o `dossie.json` ou o `roteiro.json`. A ficha vale para aquele arquivo exato: se o vídeo mudar, crie outra.

Um fluxo que só gera recortes de teste pode ser dispensado com o motivo escrito nele: `# ficha-video: dispensada, só recortes de teste`.

## O que ainda não faz

Os números do YouTube são anotados à mão. O coletor automático vem depois dos primeiros vídeos publicados.
