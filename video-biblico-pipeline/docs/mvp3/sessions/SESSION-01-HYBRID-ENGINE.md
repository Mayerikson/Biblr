# Sessão 01 — HYBRID-ENGINE

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PASS proposto, com ressalvas.** As tarefas do vídeo foram qualificadas ou recusadas com prova, e o roteamento foi demonstrado. Só vale como aprovado quando o Founder integrar a PR. Isto não é um vídeo pronto: nenhum episódio foi produzido.

| Item | Valor |
|---|---|
| SHA inicial | `079580b` (`main`, com o G0 integrado) |
| SHA final | O do merge, se o Founder integrar |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu os casos, as regras e a leitura das respostas |

## 1. Conclusão

1. **O motor atual já monta cenas do Atlas.** Dois clipes do protótipo passaram pelo render existente, com legenda na imagem e som ambiente. Não é preciso outro motor.
2. **Só o roteiro precisa de um modelo de linguagem.** Cenas, mapa, legenda, som e montagem ficam em código.
3. **Uma tarefa ficou sem rota: transformar o tema em lista de fatos.** No teste, os fatos foram escritos à mão.
4. **A voz Charon para e espera autorização**, como já previsto. Nenhum áudio foi gerado.
5. **O maior trabalho que falta é no Atlas.** O protótipo só conhece o Mar Vermelho, com cenas e tempos fixos.

## 2. Registros de qualificação

Fonte dos dados: [`config/rotas-mvp3.toml`](../../../config/rotas-mvp3.toml). Nota mínima: 0,8, igual a 4 de 5.

| Tarefa | Escolhida | Tipo | Prova | Situação | Se falhar |
|---|---|---|---|---|---|
| Fatos a partir do tema | nenhuma | — | Não testada | NÃO QUALIFICADA | Parar; o Founder confirma os fatos |
| Roteiro | Gemma 4 12B | LLM local | 3 de 3 casos em até 2 tentativas, regra v2 | COM LIMITE | Repetir uma vez; depois parar |
| Plano de cenas | Regras | Código | 3 de 3 na forma e na leitura | COM LIMITE | Parar e mostrar a frase |
| Cena animada | Atlas | Código | Founder, 4 de 5 | COM LIMITE | Parar; nunca virar imagem parada |
| Voz | Charon | Especializada | Founder, 4 de 5 | COM LIMITE | Esperar ou parar; nunca trocar de voz |
| Tempo da legenda | Por cena, `vbp.captions` | Código | Erro máximo de 0,48 s | QUALIFICADA | Uma frase por cena |
| Som | `vbp.sound_bed` | Código | Só técnica | COM LIMITE | Seguir só com a voz e avisar |
| Montagem | FFmpeg do motor | Código | Vídeo montado e lido por inteiro | QUALIFICADA | Parar e guardar os clipes |

Limites que importam:

- **Roteiro:** a conferência por código não percebe contradição. A leitura do Founder continua obrigatória.
- **Plano de cenas:** as regras foram escritas olhando os mesmos três casos. Falta testar com frases novas.
- **Cena animada:** a nota 4 vale para seis cenas dirigidas à mão, com outra voz.
- **Voz:** um episódio original de até 60 s, com autorização para os textos exatos. Sem direito comercial confirmado.
- **Som:** sem nota do Founder. A trilha do teste do G0 foi sincronizada à mão e ficou fora.

## 3. O que foi medido

### Texto

Três casos fixos (Êxodo 14, Jonas 1, Gênesis 12), mesmas perguntas, máquina gratuita do GitHub, até duas tentativas. [Execução 51771751485](https://github.com/Mayerikson/Biblr/actions/runs/51771751485): 30 chamadas, R$ 0.

| Opção | Roteiro, regra v1 | Roteiro, regra v2 | Roteiro, após leitura | Cenas, forma | Cenas, após leitura | Tempo por tentativa |
|---|---:|---:|---:|---:|---:|---|
| Gemma 4 E2B | 0/3 | 2/3 | 2/3 | 0/3 | 0/3 | 14 a 36 s |
| Gemma 4 E4B | 2/3 | 3/3 | 2/3 | 3/3 | 1/3 | 20 a 47 s |
| Gemma 4 12B | 1/3 | 3/3 | 3/3 | 3/3 | 1/3 | 101 a 165 s |
| Regras em código | — | — | — | 3/3 | 3/3 | instantâneo |

**A regra mudou depois do resultado.** A v1 exigia pelo menos 85 palavras e o fato inteiro numa frase só. Ela recusou textos corretos e levou os modelos a acrescentar frases vazias. A v2 tira o mínimo e aceita o fato completado na frase seguinte. Foi aplicada às mesmas respostas, sem nova execução. Pela v1, o E4B seria o primeiro. A escolha do 12B depende da v2 e da leitura.

Erros que decidiram:

- O E4B escreveu sobre Jonas: "Ele obedece, mas foge." A conferência aceitou; a leitura recusou.
- O E2B tirou Tera da saída de Ur.
- No plano de cenas, os modelos fizeram o mar "abrir" ou "fechar" na história de Jonas.

### Imagem, legenda e montagem

Linux, 2 núcleos, sem GPU. Números em [`medicoes.json`](../evidence/s01-roteamento/medicoes.json).

| Medida | Resultado |
|---|---|
| Atlas em 1920x1080 | 0,244 s por quadro; pico de 505 MB |
| Mesma cena calculada duas vezes | Pixels idênticos |
| 60 s de Atlas a 30 quadros/s | cerca de 7,3 min, **estimado** |
| Legenda dividida por cena | erro médio de 0,28 s; máximo de 0,48 s, em 5 trocas |
| Legenda dividida no episódio inteiro | máximo de 0,96 s, em 9 trocas; recusada |
| Dois clipes Atlas no render do motor | 4,4 s de vídeo em 8,6 s; decodificação completa |

O teto de 0,5 s para a legenda é proposta minha. A comparação usa os tempos marcados à mão no G0, com outra voz.

![Quadros da montagem feita pelo motor](../evidence/s01-roteamento/montagem.jpg)

### Aproveitado, sem repetir teste

| Opção | Evidência existente | Decisão |
|---|---|---|
| LTX 2B, Wan 2.2 | Sessão 00; sem nota do Founder | Fora desta entrega |
| MiniMax H3 | Licença exclui EUA, UE, Reino Unido e Coreia do Sul | Desligado |
| Pintura | Founder, 3 de 5 | Recusada |
| Kokoro | Founder, 3 de 5 | Recusada, inclusive como reserva |
| Modelos por API | Um teste antigo, com falha por cota e afirmações sem apoio | Não necessários agora; não testados de novo |

## 4. Demonstração do roteamento

O comando usa o roteador que já existia (`decide_route`), o orçamento (`Budget`) e o catálogo por TOML. Ele não chama nenhuma ferramenta.

```
python scripts/mvp3_routes.py
```

| Situação | Resultado |
|---|---|
| Normal | Seis tarefas com rota; fatos bloqueados; voz aguardando autorização |
| `--voz-autorizada` (simulada) | Charon liberada |
| `--sem atlas` | Cena bloqueada. Pintura, LTX e Wan não entram no lugar |
| `--sem gemma-12b` | Roteiro bloqueado. O E4B não entra no lugar |
| `--publicar` | Charon bloqueada por falta de direito comercial |
| Data depois de 31/12/2026 | Charon bloqueada até alguém conferir o preço de novo |
| Limite de chamadas menor | Roteiro bloqueado pelo orçamento |

**Ainda não está ligado ao pipeline.** Os registros são a decisão; cada sessão liga a sua tarefa.

## 5. Orçamento por episódio

| Recurso | Teto |
|---|---|
| Dinheiro | R$ 0 |
| Chamadas ao modelo de texto | 2 |
| Tokens estimados | 6.000 |
| Tentativas por etapa | 2 |
| Voz | Um episódio de até 60 s; uma nova tentativa por cena, só com revisor |

O [preço oficial](https://ai.google.dev/gemini-api/docs/pricing) consultado por busca em 25/12/2026 lista a voz Gemini 3.8 Flash TTS como gratuita no plano sem cobrança. O Google anuncia nova tabela paga em 01/01/2027. A cota da conta do Founder não foi verificada.

## 6. Mudanças

- `config/rotas-mvp3.toml`: registros das tarefas e opções.
- `scripts/mvp3_routes.py`: demonstração.
- `tests/test_mvp3_routes.py`: rota normal, falhas, publicação, preço vencido e orçamento.
- `docs/mvp3/evidence/s01-roteamento/`: casos, respostas dos modelos, medições e scripts.
- Quadro do MVP3, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Nada em `vbp/` mudou. O teste de texto rodou na branch `lab/mvp3-s01-text`, que não deve ser integrada. Rollback: reverter a PR.

## 7. Verificação

- Suíte completa, Linux, Python 3.13: PASS, 2.114 testes e 183 subtestes em 145 s (`python -m pytest -o addopts='' -q -rs`).
- Demonstração executada na rota normal e com `--voz-autorizada`, `--sem atlas`, `--sem gemma-12b` e `--publicar`: PASS.
- Montagem repetida duas vezes com o mesmo SHA-256: `b9fa90cc2974b8dbcee251d851180490e9bbf7e6f05018fbc8b960859d5a9853`.
- CI: ver os checks da PR.

NOT_RUN: chamada à Charon, episódio completo, Windows, GPU, avaliação do Founder sobre os textos.

## 8. Riscos

| Risco | Tratamento |
|---|---|
| Três casos são poucos | Repetir a conferência no roteiro real da sessão 05 |
| Atlas preso ao Mar Vermelho | Sessões 06 a 08: aceitar lugar, rota, figuras e tempo como dados |
| Bibliotecas do Atlas não testadas no Windows | Renderizar na nuvem gratuita ou testar no PC |
| Cota da voz desconhecida | Conferir na conta antes da sessão 09 |
| `prompts/roteiro.md` pede seções, momento pessoal e convite a compartilhar | Não cabe em 60 s; ajustar na sessão 05 |

## 9. Aprovação

**PENDENTE.** A sessão 02 não foi iniciada.

**Próxima ação única:** o Founder revisa esta PR e, se concordar, integra.
