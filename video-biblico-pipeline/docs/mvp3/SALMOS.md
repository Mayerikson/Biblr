# MVP 3: salmos desenhados

> **Congelado em 30/12/2026 pela FD-040.** Não gerar vídeo novo. Ver o [relatório final](SALMOS-RELATORIO-FINAL-2026-12-30.md).

**Reaberto em 30/12/2026** por decisão do fundador (FD-037 no AVP), só para os salmos. O MVP 7 fica reservado ao produto baseado no método do Sandeco (FD-038). As sessões 09 a 14 do MVP 3 antigo continuam no MVP 7.

**Pronto quando:** três salmos feitos pelo motor, pelo menos dois com nota 4 ou mais; trilha que não incomoda; versículos com uso permitido. **Parar se:** dois salmos seguidos ficarem abaixo de 4.

Um arquivo de dados entra, um vídeo desenhado em tela cheia (16:9) sai. Do escuro para a luz. Sem chave, sem modelo, sem custo e sem assistente.

**Usar:** GitHub → Actions → **MVP 3 - Salmos** → Run workflow → número do salmo. O vídeo fica em Releases, como rascunho. Nada é publicado.

## Auditoria transversal (30/12/2026)

| Necessidade | O que já existia | Decisão |
| --- | --- | --- |
| Pessoa andando | Atlas, `scripts/mvp3_atlas.py`, nota 4 (#365, #366, #368) | **Reaproveitado**, sem mudar o arquivo |
| Formato do roteiro | `vbp/retention.py` (#415) | **Reaproveitado** |
| Filtro de som e taxa | `vbp/motor/montagem.py` e `voz.py` (#416) | **Reaproveitados** |
| Rascunho, relatório e dossiê | Fluxo do motor (#416) | **Mesmo formato** |
| Motor de animação | #341: usar o renderizador atual; HyperFrames 8,6 vezes mais lento em um caso simples (#298 a #304) | **Nenhum motor novo** |
| Paisagem, chuva, ninho, luz e trilha calma | Não havia | **Construído** em `vbp/motor/salmos.py` |

Os vídeos de teste dos Salmos 23 e 91 foram feitos à mão antes desta auditoria. O desenho do pastor daquela versão foi descartado.

## Criar outro salmo

Copiar um arquivo de `docs/mvp3/salmos/` e trocar o texto. Cada trecho escolhe:

- **luz:** `dia`, `entardecer`, `noite`, `vale`, `tempestade`, `luz` ou `amanhecer`;
- **acao** (opcional): `para` e `anda` no cenário `caminho`; `mae_chega`, `asa_cobre`, `coracao` e `filhote_sai` no cenário `ninho`;
- **forte:** o verso que fica, maior e dourado;
- **pausa:** até 3 segundos de respiro.

`python scripts/mvp3_salmos.py conferir ARQUIVO` recusa o que o motor não sabe desenhar.

## Notas do fundador

| Salmo | Nota | Data | Versão |
| --- | --- | --- | --- |
| 121 | **4** | 30/12/2026 | Texto e piano, sem voz |
| 91 | **4** | 30/12/2026 | Texto e piano, sem voz |
| 23 | 3,5 | 30/12/2026 | Texto e piano, sem voz. Motivo não informado |

## Trilha

Piano calmo, três notas e um respiro, em volume baixo (-20 LUFS). Escolhido em 30/12 em teste com uma espectadora, que recusou a trilha anterior: tremor, agudos e uma nota por segundo. O teste automático impede a volta dela.

## O que o motor confere e conserta sozinho

- **Conserta:** quebra das linhas e contraste entre letra e fundo (mínimo de 4,5).
- **Recusa:** roteiro fora do formato, luz ou ação desconhecida, salmo que não termina no amanhecer, texto que não cabe, volume ou tamanho errado.

## Limites conhecidos

- **O texto do salmo ainda não nasce sozinho.** Os três primeiros foram escritos com o Claude. Escrever com o modelo local exige antes uma Bíblia de uso livre como fonte, para nenhum versículo ser inventado.
- **Quem é cego ou não lê fica de fora** enquanto não houver voz. Apontado pela sobrinha do fundador em 30/12. Falta resolver antes de chamar a linha de pronta.
- **Sem voz.** Reprovadas pelo fundador em 30/12: cinco vozes do VoxCPM2 criadas por descrição (agudas demais) e a voz masculina do VoxCPM2 engravada por código ("muito robótica"). Não repetir nenhuma das duas. Tom medido em Hz não garante voz humana. Os vídeos saem com texto e piano.
- **Dois cenários.** Um salmo que peça outra imagem exige desenho novo, uma vez.
- **Direitos do versículo:** desde 30/12 os textos são da Bíblia Livre (BLIVRE), já escolhida na [sessão 05](sessions/SESSION-05-SCRIPT.md), com crédito na tela. Versículos conferidos um a um em `api.midvash.com`: Salmos 23:4, 91:4, 91:15, 121:1-2 e 121:4. Se o tradutor mudar o texto, conferir de novo.
- **Gosto não é medido.** A nota é do fundador.
- Sem promessa de milagre e sem pedido de oferta.
