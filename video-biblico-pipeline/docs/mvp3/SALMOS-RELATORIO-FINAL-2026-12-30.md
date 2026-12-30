# MVP 3, salmos desenhados: relatório final

Data: 30/12/2026. Situação: **congelado pela FD-040**, por decisão do fundador às 16h35. Volta só por decisão dele, depois da etapa 2 do MVP 7, como estilo visual ou canal.

**Resumo:** o motor faz vídeo de salmo sozinho, a R$ 0, e dois dos três tiveram nota 4. Não ficou pronto para publicar: falta voz, falta definir o formato de tela e o texto de um salmo novo ainda depende de alguém escrever. Nada foi publicado.

## Notas do fundador

| Salmo | Nota | Versão avaliada |
| --- | --- | --- |
| 121 | **4** | Piano, texto antigo. A versão com a Bíblia Livre não recebeu nota |
| 91 | **4** | Piano, texto antigo; confirmou 4 na versão com a Bíblia Livre, com ressalva sobre a tela |
| 23 | 3,5 | Piano, texto antigo. Motivo não informado |

São notas de uma pessoa, com comentários de três familiares. Não provam que o público vai assistir.

## Situação dos critérios

| Critério | Situação |
| --- | --- |
| Salmo feito pelo motor, sem assistente | Cumprido, a partir de um texto já escrito |
| Três salmos, dois com nota 4 | Cumprido |
| Trilha que não incomoda | Cumprido com uma espectadora. Chuva, trovão e coração do Salmo 91 não foram testados à parte com ela |
| Versículo de uso permitido | Feito na #423, que ainda não foi integrada |
| Motor escreve um salmo novo a partir de fonte conferida | **Não iniciado** |

## O que funcionou

- **Produção sem assistente.** Oito execuções no GitHub, sete com sucesso, de 10 a 17 minutos cada, contando a fila. Sem chave, sem modelo de IA e sem custo.
- **Reaproveitar antes de criar.** A pessoa andando do Atlas ficou melhor que a figura desenhada do zero.
- **Do escuro para a luz.** A passagem agradou ao fundador e à irmã dele.
- **Piano calmo e baixo.** Substituiu uma trilha que incomodou a irmã.
- **Recusa automática.** O motor barrou um vídeo que tinha perdido 0,2 segundo no fim.
- **Bíblia Livre com crédito na tela.** Tira a dependência de um texto com direitos reservados. Não é parecer jurídico.

## O que travou

| Problema | O que aconteceu | Lição |
| --- | --- | --- |
| **Voz** | Reprovadas cinco vozes do VoxCPM2 criadas por descrição e uma engravada por programa ("muito robótica") | O VoxCPM2 já constava como reprovado no MVP 7. Ler os registros antes. Tom em Hz não mede naturalidade |
| **Quem é cego ou não lê** | Sem voz, o vídeo é só piano. Apontado pela sobrinha do fundador | Não publicar só com texto |
| **Tela** | O arquivo é 1920x1080, sem borda nem corte, mas o fundador vê sobra preta ao maximizar | Definir onde o público assiste antes de desenhar. **Pergunta sem resposta:** deitado para YouTube ou vertical para WhatsApp e Reels |
| **Texto** | Os três roteiros foram escritos com o Claude | O motor desenha sozinho, mas ainda não cria sozinho |
| **Desenho** | Em "levanta os olhos", a figura para e não ergue a cabeça. Só há dois cenários | Outra imagem exige desenho novo |
| **Foco** | Começou sem auditoria, mudou do MVP 7 para o MVP 3 no mesmo dia e dividiu a atenção com outras frentes | Uma entrega por vez, como manda a FD-040 |

## O que o MVP 7 pode aproveitar

Sugestões para a [ordem de execução](https://github.com/Mayerikson/Biblr/pull/425). Entram por PR própria e só quando a tarefa chegar; nenhuma foi testada no motor do MVP 7.

| Tarefa | Peça | Onde está | Limite |
| --- | --- | --- | --- |
| 1, prévia | Desenhar um quadro de qualquer instante sem fazer o vídeo | `Palco.frame(t)` | Só para cenas desenhadas |
| 1, prévia | Recusar o roteiro antes da parte pesada | `salmos.check` | Regras são de salmo; serve o modelo |
| 3, crítico | Medir e corrigir o contraste entre letra e fundo, mínimo de 4,5 | `Palco._readable` | O texto do MVP 7 fica em outro lugar da tela |
| 3, crítico | Reprovar trilha com tremor e agudos | `test_trilha_calma` | Limites vieram de uma só trilha aprovada |
| 3, crítico | Conferir se o vídeo final perdeu quadros | `make`, em `scripts/mvp3_salmos.py` | Nenhum |
| 5, postagem | Crédito da fonte no rodapé | `Palco._credit` | Uma linha de texto |
| Trilha | Piano calmo, volume baixo e ganho único | `salmos.score` | O volume de -20 LUFS é para vídeo sem voz |
| Estilo | Cenas desenhadas, com o Atlas, dia, noite e chuva | `vbp/motor/salmos.py` | Dois cenários |

**Conferir na montagem do MVP 7:** `vbp/motor/montagem.py` usa a opção `-shortest`, a mesma que cortou o fim do vídeo aqui. Não verifiquei se corta lá também.

## Onde está tudo

- **Código:** `vbp/motor/salmos.py`, `scripts/mvp3_salmos.py`, `tests/test_mvp3_salmos.py` e o fluxo **MVP 3 - Salmos**.
- **Textos:** `docs/mvp3/salmos/`. **Como usar:** [SALMOS.md](SALMOS.md).
- **Vídeos finais, em rascunho:** `salmo-121-52790529525`, `salmo-91-52790536328` e `salmo-23-52790542272`.
- **Teste de vozes:** branch `lab/mvp7-vozes-salmo`. Reprovado; guardado só como registro.

## Para reabrir

1. Decidir onde o público assiste, e com isso o formato único.
2. Decidir a voz: alguém da família, a voz Thiago, já aprovada no MVP 7, ou uma paga. A paga depende de autorização de gasto.
3. Só depois, um vídeo com voz, avaliado antes de fazer outro.
