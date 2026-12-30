# Motor do MVP 7

Um tema entra, um vídeo sai. Sem chave, sem custo e sem assistente. Fluxo: `.github/workflows/motor-mvp7.yml`.

**Usar:** GitHub → Actions → **Motor MVP 7** → Run workflow → escrever o tema. O vídeo fica em Releases, como rascunho visível só para quem tem acesso. Nada é publicado.

| Etapa | O que faz | Com o quê |
| --- | --- | --- |
| 1. Pesquisa | Lê a Wikipédia em português e inglês e separa fatos. Fato sem a frase exata da fonte é descartado | Gemma 4 12B e código |
| 2. Roteiro | Segue o [formato de retenção](ROTEIRO-RETENCAO.md): a resposta só aparece depois de 60%. Preenche a história em passos, compara duas versões e conserta o que o checador recusa. Número fora dos fatos é recusado | Gemma 4 12B e código |
| 3. Voz | Quatro tomadas da voz Thiago; fica a mais clara e limpa | ZONOS3-Mini, faster-whisper e Praat |
| 4. Busca | Procura vídeos e fotos; só entram domínio público, CC0 e CC BY | Wikimedia, NASA, iNaturalist, Openverse e SigLIP 2 |
| 5. Escolha | Uma IA olha as candidatas, recusa texto, rosto, assunto errado e corte no meio, e fica com a mais bonita. Vídeo vem antes de foto | Gemma 4 12B, com visão |
| 6. Desenho | Gera a imagem do trecho que ficou sem cena real | FLUX.2 klein 4B |
| 7. Revisor | Reprova o vídeo com animal errado, mais de 40% de imagem parada ou mais de 6 s seguidos sem filmagem. Não monta o que reprovou | Código e Gemma 4 12B, sem contar à IA qual animal era esperado |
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

**Refazer sem reescrever:** no campo *origem*, informe o número de uma execução anterior para reaproveitar o roteiro.

## Limites conhecidos

- **`mito`, `analogia` e o ângulo ainda não foram testados com o modelo real.** Só os testes automáticos passaram.
- **Gosto não é medido.** O motor sabe recusar defeito, não sabe se o vídeo prende. A nota continua sendo do fundador.
- **Mixkit fica fora da automação:** os termos proíbem baixar por robô em massa. **Pexels** não estava emitindo chave nova em 30/12.
- **Wikipédia é fonte secundária.** Saúde, dinheiro, política e notícia exigem revisão humana antes de publicar.
- **Imagem gerada** aparece marcada no relatório e no dossiê, para o aviso de conteúdo sintético.
- O tema digitado aparece no registro público do GitHub. Não usar assunto confidencial.

**Salmos desenhados** não são do MVP 7: ficam no MVP 3 e só usam peças deste motor. Ver [SALMOS.md](../mvp3/SALMOS.md).
