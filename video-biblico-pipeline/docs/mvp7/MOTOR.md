# Motor do MVP 7

> O que fazer agora e quando parar: [ordem de execução](ORDEM-DE-EXECUCAO.md).

Um tema entra, um vídeo sai. Sem chave, sem custo e sem assistente. Fluxo: `.github/workflows/motor-mvp7.yml`.

**Usar:** GitHub → Actions → **Motor MVP 7** → Run workflow. São três etapas e uma correção opcional, e cada uma termina e espera:

| Etapa do formulário | O que você informa | O que recebe |
| --- | --- | --- |
| `previa` | O tema e, se quiser, o ângulo | O que é, para quem, ângulo, gancho e três imagens |
| `storyboard` | Em *origem*, o número da prévia que você aprovou | Uma folha com miniatura, fala, duração estimada e avisos de cada cena |
| `trocar` (opcional) | Em *origem*, o número da folha; em *cenas*, os números das cenas ruins, como `3, 7` | A folha nova inteira e o antes e depois. Só as cenas pedidas podem mudar |
| `video` | Em *origem*, o número da última folha que você aprovou | O vídeo, em rascunho |

Rodar a etapa seguinte é a sua aprovação. Para recusar, basta não continuar. A folha aparece na página da execução e em Releases, como rascunho visível só para quem tem acesso. Nada é publicado. Se roteiro ou cenas mudarem depois da aprovação, voz, cenas e montagem não rodam (`vbp/motor/previa.py`). Cena aprovada não é trocada pela IA; só cai se não baixar inteira ou ficar tremida demais.

**Trocar cenas** (`vbp/motor/troca.py`): olha primeiro o que já foi baixado, em todos os quadros guardados, e recusa imagem escura, barra preta, outro astro e lugar repetido. Se nada servir, faz uma busca curta só para aquela cena. Sem opção boa, a cena antiga fica e a folha avisa. O código compara cada cena antes e depois por SHA-256 e para se outra tiver mudado. A folha antiga deixa de valer: `video` com o número dela é recusado e informa qual vale.

| Etapa | O que faz | Com o quê |
| --- | --- | --- |
| 1. Pesquisa | Lê a Wikipédia em português e inglês e separa fatos. Fato sem a frase exata da fonte é descartado | Gemma 4 12B e código |
| 2. Roteiro | Segue o [formato de retenção](ROTEIRO-RETENCAO.md): a resposta só aparece depois de 60%. Preenche a história em passos, compara duas versões e conserta o que o checador recusa. Número fora dos fatos é recusado | Gemma 4 12B e código |
| 3. Voz | Quatro tomadas da voz Thiago; fica a mais clara e limpa | ZONOS3-Mini, faster-whisper e Praat |
| 4. Busca | Procura vídeos e fotos; só entram domínio público, CC0 e CC BY | Wikimedia, NASA, iNaturalist, Openverse e SigLIP 2 |
| 5. Escolha | Uma IA olha as candidatas, recusa texto, rosto, assunto errado e corte no meio, e fica com a mais bonita. Vídeo vem antes de foto e é estabilizado; se continuar tremido, é recusado | Gemma 4 12B, com visão, e FFmpeg |
| 6. Desenho | Gera a imagem do trecho que ficou sem cena real | FLUX.2 klein 4B |
| 7. Revisor | Reprova o vídeo com animal errado, câmera tremida, troca de personagem (no modo de um animal só), mais de 40% de imagem parada ou mais de 6 s seguidos sem filmagem. Não monta o que reprovou | Código e Gemma 4 12B, sem contar à IA qual animal era esperado |
| 8. Montagem | Movimento, legenda, trilha e volume | Python e FFmpeg |
| 9. Conferência | Direitos, fala entendida no arquivo final e volume. Falha para o vídeo | Código |

## Jeito de contar e ângulo

Sem isso, todo vídeo segue os mesmos 13 passos e muda só o tema. O YouTube [não monetiza](https://support.google.com/youtube/answer/1311392?hl=pt-BR) vídeos com pouca variação ou feitos com modelo genérico, e a perda pode atingir o canal inteiro.

| Jeito | Quando usar |
| --- | --- |
| `misterio` (padrão) | Há uma resposta surpreendente |
| `mito` | Muita gente acredita em algo errado, **e a fonte cita esse erro**. Se não citar, o roteiro é recusado |
| `analogia` | O assunto é difícil de imaginar sem comparar com um objeto |

**Ângulo:** uma frase com o olhar do Founder sobre o tema. Entra no fecho como opinião, nunca como fato. É opcional, mas o relatório avisa quando falta.

**Conferir um vídeo que já existe:** `python scripts/mvp7_motor.py revisar PASTA`, com o `dossie.json` dentro. Prova: o vídeo do guepardo de 30/12/2026, em `tests/fixtures/motor-guepardo`, sai reprovado.

**Um animal só:** marque *um_so* ao rodar. O motor procura nas categorias do Wikimedia um autor com muitos vídeos do mesmo bicho, separa os animais dele pela pelagem e usa um só. Se faltar filmagem, para em vez de misturar. Por enquanto, só gato.

**Limite de tremido (3,0):** saiu de dois vídeos avaliados pelo Founder em 30/12/2026. No de nota 3, cinco das nove cenas passam do limite; no de nota 4, nenhuma.

## Limites conhecidos

- **A troca depende do que sobrou da busca.** Na prova de 30/12/2026, com o céu vermelho, trocou 2 das 5 cenas pedidas (3 e 8) em 9,6 min. Na segunda rodada, 7, 12 e 13 continuaram sem opção: as sobras não combinavam, e nenhuma candidata da busca nova chegou a ser olhada dentro do limite de 440 s.
- **Um animal só é uma pista forte, não uma prova:** mesmo autor e mesma pelagem. Dois irmãos iguais passariam.
- **A busca acerta a gata, não a ação.** Na prova de 30/12/2026 ([execução](https://github.com/Mayerikson/Biblr/actions/runs/52811673385)) o motor achou sozinho 40 vídeos da mesma gata e as nove cenas passaram no revisor, mas "miando" e "rolando" vieram com ela parada.
- **O roteiro ainda não nasce das cenas.** No vídeo da gata Lumpa (nota 4), as falas foram escritas a partir do que ela fazia na filmagem; o motor ainda escreve antes e procura depois.
- **`mito`, `analogia` e o ângulo ainda não foram testados com o modelo real.** Só os testes automáticos passaram.
- **Gosto não é medido.** O motor sabe recusar defeito, não sabe se o vídeo prende. A nota continua sendo do fundador.
- **Mixkit fica fora da automação:** os termos proíbem baixar por robô em massa. **Pexels** não estava emitindo chave nova em 30/12. O que usar quando uma fonte cai: [fontes de imagem](FONTES-DE-IMAGEM.md).
- **Wikipédia é fonte secundária.** Saúde, dinheiro, política e notícia exigem revisão humana antes de publicar.
- **Imagem gerada** aparece marcada no relatório e no dossiê, para o aviso de conteúdo sintético.
- O tema digitado aparece no registro público do GitHub. Não usar assunto confidencial.

**Salmos desenhados** não são do MVP 7: ficam no MVP 3 e só usam peças deste motor. Ver [SALMOS.md](../mvp3/SALMOS.md).
