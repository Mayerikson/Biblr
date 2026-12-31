# MVP12: pacote de postagem

**Pergunta que responde:** o vídeo ficou pronto; com que capa, título, texto e horário ele sai?

**Já existe em peças soltas:** o motor antigo mede títulos e monta capas. O motor novo não usa nada disso. O pacote liga as peças à pasta do motor novo.

## O que o Founder espera ver

Uma página com três capas em tamanho de celular, cinco títulos, o texto pronto e o horário. Ele escolhe uma capa e um título, ou pede outros. No fim, copia e cola ou manda para o MVP13.

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Capas.** Três ideias diferentes, não o mesmo quadro com outra cor. Horizontal 1280 × 720 e capa vertical para Shorts | O Founder daria nota 4 a pelo menos uma |
| 2 | **Título e textos.** Cinco títulos, descrição, palavras-chave, hashtags e créditos tirados do dossiê | Nenhum título promete o que o vídeo não mostra; todos os créditos aparecem |
| 3 | **Horário.** Hipótese inicial da [tabela do escopo](../mvp7/MVP7-PRODUCT-SCOPE.md#melhor-dia-e-horário), convertida para Brasília | Mostra o horário nos dois fusos e diz que é hipótese |
| 4 | **Conferência e escolha.** Direitos, público infantil, uso de IA e campos vazios. O Founder escolhe e sai o `pacote.json` | Falta de licença ou de crédito bloqueia, com o motivo |
| 5 | **Botão.** Um formulário no GitHub: número do rascunho, e o pacote sai sozinho | Um vídeo passa do começo ao fim sem o Claude |

**Vídeos para testar já, sem esperar o motor:** os rascunhos `motor-52753286676` e `estudio-FAROL002-51475702738`, nos Releases. O primeiro não tem ficha; criar com `scripts/ficha_video.py`. Polvo e ovelhinha estão só no computador do Founder: usar depois, se ele enviar.

## Cuidados

- **A nota da capa não prevê clique.** Serve para barrar letra pequena, promessa falsa e capa igual à outra. Quem decide é o Founder; quem prova é o CTR do MVP13.
- Capa com quadro do vídeo ou imagem livre. Sem logotipo, personagem de terceiro, rosto real gerado ou cópia de concorrente.
- "Minecraft" pode aparecer no título como assunto; não pode parecer produto oficial.
- Vídeo feito para crianças precisa ser marcado assim, e a marcação desliga comentários e anúncio personalizado. O Founder decide; o sistema avisa.
- Texto escrito por modelo gratuito ou local. Se nenhum servir, mostrar o porquê antes de sugerir pago.

## Fora daqui

Mudar o vídeo, enviar para plataforma, ler resultado e fazer outro idioma. O campo `idioma` já existe para o MVP8.

## Procurar antes de criar

- Biblr: `vbp/thumbnail.py`, `vbp/packaging.py`, `prompts/titulos.md`, `vbp/compliance.py`, `build_description` em `vbp/publish.py`, seções "Título, thumbnail e palavras-chave" até "Melhor dia e horário" do escopo do MVP7, regra 3 do [crítico](../mvp7/REGRAS-DO-CRITICO.md).
- AVP: `docs/ideias/PORTFOLIO-STRATEGIC-COMPATIBILITY-VISUAL-THUMBNAIL-2026-12-21.md` e as ideias que citam capa ou thumbnail.
- Internet: regras atuais do YouTube para capa, título, capa de Shorts, aviso de IA e conteúdo infantil; modelo gratuito para português que possa ser usado comercialmente.

**Parar se:** duas rodadas de capas ficarem abaixo de 4.

## Tarefa 1: capas, esperando a nota do Founder

**Como fazer as três capas de uma pasta**, com o recorte instalado (`pip install "rembg[cpu]"`):

```bash
python scripts/pacote.py quadros PASTA
python scripts/pacote.py capas PASTA ideias.json --saida SAIDA
```

O primeiro comando lista os instantes sem legenda gravada. O segundo grava `capa-1` a `capa-3`, deitadas e em pé, `folha-celular.png` e `capas.json`. Exemplo de ideia, usada no gato:

```json
{"capas": [
  {"tipo": "acao", "texto": "Nunca cai de cara?", "prova": "Gatos quase nunca caem de cara no chão", "quadro": 2.867, "trecho": 1},
  {"tipo": "foco", "texto": "Tem um sensor aqui", "prova": "Eles usam a visão e o ouvido interno para se guiar", "quadro": 7.033, "trecho": 2, "alvo": [0.26, 0.17]},
  {"tipo": "explicacao", "texto": "Gira no ar", "prova": "um reflexo instintivo para girar o corpo no ar", "quadro": 2.867, "trecho": 1}
]}
```

**Bloqueia:** prova que não está na narração, cena sem licença, quadro com legenda, texto repetido e palavra que não cabe. **Avisa:** contraste baixo, letra pequena no celular, capa parecida e texto sob o selo de duração.

**Limites**

- Ideias, frases, quadro e alvo foram escolhidos pelo Claude. Falta o modelo gratuito que faça isso sozinho, antes do botão da tarefa 5.
- A trava confere se a prova existe na narração, não se o texto da capa diz a mesma coisa. Isso é do Founder.
- A ideia 3 só serve quando há movimento para explicar. No farol ela ficou fraca.
- O recorte usa vários GB de memória: um vídeo por vez. O modelo é o BiRefNet (MIT); o padrão do `rembg` não permite uso comercial.
- O vídeo testado é deitado. A capa em pé é teste de formato, porque Shorts pede vídeo em pé ou quadrado.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| MVP2, `docs/checkpoints/MVP2-THUMBNAIL-FIRST-2026-12-22.md` | Prévia pequena e área livre para o selo de duração | Reaproveitado |
| MVP3, `docs/mvp3/sessions/SESSION-04-EDITORIAL.md` | Três ideias diferentes e capa que não repete o título | Regras reaproveitadas; os desenhos são do mapa de Abraão |
| MVP4, `labs/mvp4/kaggle_flux_kernel.py`, só na branch `lab/animar-farol-001` | Cria imagem nova no Kaggle | Não usado: o quadro do vídeo bastou |
| MVP2, `vbp/asset_preparation.py` | Aplica máscara pronta, não recorta | Não usado |
| 48 PRs do Biblr fechadas sem merge | #206 pede registrar a hipótese da capa e o CTR | Fica para o MVP13 |
| 6 PRs do AVP fechadas sem merge | Nada sobre capa | Nada |
| ICS | Só orientação para criativos e definição de CTR | Nada a reaproveitar |
| PIA | Nada sobre capa | Nada |
