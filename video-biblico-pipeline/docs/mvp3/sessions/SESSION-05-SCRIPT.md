# Sessão 05 — SCRIPT

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PASS proposto, com uma pendência.** O Founder aprovou o roteiro de Abraão em 25/12/2026, com três ajustes já aplicados. Vale quando ele integrar a PR. A pendência é a regra de palavras que recusou a garrafa com o modelo real; por decisão dele, fica para depois.

| Item | Valor |
|---|---|
| SHA inicial | `d1cc304` (`main`, com a PR #361 integrada) |
| Primeira parte | PR #362, integrada pelo Founder às 11:04 (`48b22d4`), com o texto do Gemma sem ajustes |
| Ajustes | Na PR seguinte, com esta versão do relatório |
| SHA final | O do merge da PR dos ajustes, se o Founder integrar |
| Gasto | R$ 0 |
| Chamadas ao modelo | Abraão: 1 de 2. Garrafa: 2 de 2 |
| Execução | [51794685726](https://github.com/Mayerikson/Biblr/actions/runs/51794685726), Gemma 4 12B (`6114515d63c1`), 9 min no total |
| Independência | `independent: false`: o Claude escreveu o código, as listas de fatos, os testes e este relatório |

## 1. Roteiro final

Arquivo: [`roteiro-final.json`](../evidence/s05-roteiro/roteiro-final.json).

**Título:** A viagem de Abraão começou com o pai dele. **Capa:** PAROU EM HARÃ.

| Fato | Narração |
|---|---|
| F1 | Terá sai de Ur dos caldeus rumo a Canaã, com Abrão, Sarai e Ló. |
| F2 | Chegam a Harã e moram ali. |
| F3 | Terá morre em Harã. |
| F4 | Deus manda Abrão deixar terra, parentes e a casa do pai. Deve ir à terra que Deus mostrará. |
| F5 | Deus promete fazer dele uma grande nação e abençoar nele todas as famílias da terra. |
| F6 | Aos setenta e cinco anos, Abrão parte de Harã com Sarai e Ló. |
| F7 | Atravessa Canaã até Siquém, junto ao carvalho de Moré. |
| F8 | O Senhor aparece a Abrão e promete aquela terra à sua descendência. |
| F9 | Abrão constrói ali um altar ao Senhor. |

**Avisos na tela:** "Em Gênesis 11 e 12, Abraão ainda se chama Abrão." e "Local de Ur e caminho aproximados."

| Versão | Palavras | 140 por minuto | 120 por minuto | 110 por minuto |
|---|---:|---:|---:|---:|
| Gemma, sem edição | 105 | 45 s | 52 s | 57 s |
| **Final** | **98** | **42 s** | **49 s** | **53 s** |

A duração real da Charon só sai na sessão 09.

**De onde veio o texto.** O Gemma 4 12B escreveu a base na primeira tentativa. O Claude aplicou à mão os ajustes pedidos pelo Founder:

1. F5 em uma frase, com o texto que o Founder aprovou.
2. "Terá" com acento, na narração e nos fatos. A conferência agora recusa "Tera".
3. Sete palavras a menos, em F1, F2, F4, F7 e F8. Nenhum fato saiu.

A resposta original está guardada em `evidence/s05-roteiro/gemma4-12b/`.

**Título:** passa em cinco dos seis critérios. "Promessa no roteiro" virou aviso, porque a palavra "viagem" saiu no corte. O critério só compara palavras; a promessa continua sustentada por F1.

Nenhuma sequência de seis palavras é igual às duas traduções consultadas. Outras traduções não foram comparadas.

## 2. Verificação dos fatos na Bíblia

Consulta em 25/12/2026, pela API `api.midvash.com`, sem chave. Comparação feita por código, sem rede, sobre a cópia em [`versiculos.json`](../evidence/s05-roteiro/versiculos.json).

| Tradução | Licença informada pela API |
|---|---|
| **BLIVRE**, Bíblia Livre, atualizada a partir de Almeida 1819 | Creative Commons Atribuição 4.0, com crédito. © 2018 Diego Santos, Mario Sérgio e Marco Teles |
| **BPM**, Bíblia Portuguesa Mundial | Domínio público |

| Fato | Versículo | Traduções | Data | Resultado |
|---|---|---|---|---|
| F1 Saída de Ur, com Abrão, Sarai e Ló, rumo a Canaã | Gn 11:31 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F2 Chegam a Harã e moram ali | Gn 11:31 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F3 Terá morre em Harã | Gn 11:32 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F4 A ordem de Deus | Gn 12:1 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F5 A promessa | Gn 12:1-3 | BLIVRE e BPM | 25/12/2026 | CONFERE; ver divergência de redação na seção 3 |
| F6 Parte de Harã aos 75 anos, com Sarai e Ló | Gn 12:4-5 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F7 Atravessa Canaã até Siquém, carvalho de Moré | Gn 12:5-6 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F8 O Senhor aparece e promete a terra | Gn 12:7 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| F9 O altar | Gn 12:7 | BLIVRE e BPM | 25/12/2026 | CONFERE |
| Ordem dos fatos | 11:31 a 12:7 | — | 25/12/2026 | CONFERE |

"CONFERE" quer dizer que nomes, números, lugares e ações do fato aparecem nos versículos das duas traduções. Os termos procurados foram escolhidos por mim. Não é parecer teológico.

**Como a consulta foi feita**

- A rede da sessão bloqueia a API no terminal. Li as respostas pelo navegador e copiei para o repositório.
- A API devolve cada intervalo em um bloco só. Dividi por versículo à mão.
- **Desvio:** abri uma vez a lista de versões por `/v1/`, rota que o `robots.txt` do site fecha para robôs, antes de ler essa regra. Os versículos e as licenças da tabela vieram de rotas permitidas.
- **Regra nova, a pedido do Founder:** ler o `robots.txt` antes de qualquer consulta e usar só rotas abertas. O verificador guarda o que foi lido e reprova fonte sem esse registro ou em rota fechada. Nesta rodada não houve nova consulta à API.
- **Almeida Revista e Corrigida não foi usada.** A Midvash não a mostrou na parte da lista que li. A bolls.life tem a edição de 2009, sem informar licença.

## 3. Pontos de interpretação, sem decidir

São os pontos para o Founder rever à mão.

| Ponto | Um texto | Outro texto |
|---|---|---|
| Quando Deus chamou Abraão | Gn 12:1 traz a ordem depois de Harã. BLIVRE: "disse"; BPM: "disse" | At 7:2-3 fala de uma aparição na Mesopotâmia, antes de ele morar em Harã |
| Partida e morte do pai | Gn 11:32 conta a morte antes da ordem, sem ligar as duas coisas | At 7:4 põe a mudança depois da morte do pai |
| Idade de Terá | Gn 11:26: 70 anos quando gerou os filhos. Gn 11:32: 205 anos | Gn 12:4: Abrão sai com 75. Se nasceu quando Terá tinha 70, Terá teria 145 na partida |
| Descendência e terra, 12:7 | BLIVRE e BPM: a terra é prometida à descendência de Abrão | As leituras sobre quem é essa descendência estão no brief, seção 2.6 |
| "Todas as famílias da terra", 12:3 | BLIVRE: benditas "em ti" | BPM: abençoadas "por meio de você" |

- **F5, decidido:** o Founder aprovou "abençoar nele", como no brief.
- **Nome do pai, decidido:** "Terá", com acento, como nas duas traduções. O brief da sessão 04 traz "Tera" e não foi alterado.

## 4. Defeitos tratados

Todos reproduzidos no código da `main` antes da correção. Os testes guardam a prova.

| Defeito | Prova | Correção |
|---|---|---|
| Frase de "ligação" passava sem exame | A resposta real do Gemma na sessão 01, com "A jornada de fé continua...", teve zero erro. Troquei por "Uma tempestade cai e os ladrões atacam a caravana": zero erro | Toda frase pertence a um fato. Palavra que não vem da lista é recusada |
| Fato contado pela metade passava | Sem Siquém: zero erro. Sem Abrão, Sarai e Ló: zero erro | Cada nome, lugar, número e ação tem conferência própria |
| Voltar a um fato já contado passava | F1 repetido depois de F4: zero erro | A sequência precisa ser exata, sem retorno |
| O motor não conferia os fatos da história | Garrafa sem a pergunta e sem a devolução, com tempestade e falta de combustível: aprovada | Com `fatos.json` no episódio, o motor recusa e devolve os motivos na segunda tentativa |
| O motor mandava inventar mesmo com história pronta | `prompts/ficcao_ideia.md` pede três obstáculos e um sacrifício | Com `fatos.json`, essa etapa não é chamada |
| Segredo contado no meio | Execução 51512673016, registrada no encerramento do MVP 2 | O que pertence a um fato não pode aparecer antes dele |

**Limite da prova da garrafa.** O teste usa uma reconstrução das falhas descritas no encerramento do MVP 2. O texto original está nos artefatos do GitHub, que não consegui baixar.

**Garrafa com o modelo real: recusada, 2 de 2.** Nas duas respostas, o Gemma contou os seis fatos na ordem, sem omitir nem inventar. Os erros foram só estes:

| Tentativa | Erro do motor | Frase |
|---|---|---|
| 1 | G4 traz palavra que não vem dos fatos: coloca; fica | "Ele coloca a única lanterna do barco como sinal. A lanterna fica no fim do cais." |
| 2 | G4 traz palavra que não vem dos fatos: serve | "A única lanterna do barco serve como sinal no fim do cais." |

É recusa indevida: "coloca", "fica" e "serve" são verbos neutros. **Não mudei a regra depois do resultado nem rodei de novo.** **PENDENTE por decisão do Founder:** lista fixa de verbos neutros, com nova execução.

**Não corrigido, por não estar provado:** o caminho antigo, sem `fatos.json`, continua igual.

## 5. Como ficou

1. O episódio recebe um `fatos.json` com fatos, regras proibidas e limite de palavras.
2. O motor faz uma chamada por tentativa, no máximo duas, e confere por código.
3. Se falhar, para e guarda as respostas e os erros em `roteiro.rejeitado.json`.
4. Título, capa e avisos na tela vêm do brief, não do modelo.

As proibições do pedido estão na lista: destino ignorado, morte do pai ligada à ordem, "pela primeira vez", "em Harã" na ordem, idade de Terá, tempo de viagem, motivo da parada, pergunta e a frase final da sessão 01.

**Avisos na tela:** "Em Gênesis 11 e 12, Abraão ainda se chama Abrão." e "Local de Ur e caminho aproximados."

## 6. Reuso e lacuna

| Reaproveitado | Uso |
|---|---|
| `casos.json` e `texto.py` da sessão 01 | Regra de radicais, contagem, teto de 16 palavras por frase e respostas reais como prova |
| Etapa de roteiro do motor, `LLMClient`, `Budget`, `State`, `Observer` | Chamada, duas tentativas, registro e bloqueio |
| `script.save_script` | Mesmo formato de `roteiro.json` |

**Por que um arquivo novo:** `texto.py` é evidência, fora do motor, e tem os três primeiros defeitos acima. Nenhum módulo de `vbp/` conferia fatos obrigatórios de uma história. `claim_review` e `research_script` tratam de fontes de documentário.

## 7. Mudanças

- `vbp/story_facts.py`: pedido, conferência do roteiro e dos versículos.
- `vbp/pipeline.py`: usa a lista quando ela existe.
- `prompts/roteiro_fatos.md` e `scripts/story_facts.py`.
- `tests/test_story_facts.py`: 35 testes, sem rede.
- `docs/mvp3/evidence/s05-roteiro/`: fatos de Abraão, fatos da garrafa, versículos e respostas do modelo.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Rollback: reverter a PR.

## 8. Verificação

- Suíte completa antes da mudança: PASS, 2.133 testes e 183 subtestes.
- Suíte completa depois: PASS, 2.168 testes e 183 subtestes, Linux, Python 3.13.
- Comandos da seção 9 ensaiados com um servidor falso no lugar do Ollama: PASS. Prova o encaixe, não a qualidade do texto.
- CI: ver os checks da PR.

- Roteiro final: sem divergência com F1 a F9, ordem mantida, 98 palavras.
- Título: cinco critérios em PASS e um aviso (seção 1).

**NOT_RUN:** comparação com outras traduções, Charon, Windows, revisão teológica independente.

**Contraevidências e limites**

- O código não entende contradição. "Abrão não parte" passaria. A leitura do Founder continua obrigatória.
- A comparação de palavras é por semelhança: "terror" passaria por parecer "terra".
- A regra é rígida: recusou a garrafa por três verbos neutros.
- Um caso aprovado é pouco para dizer que o motor é confiável.
- O motor não aprova esse formato bíblico curto na aprovação técnica automática, que ainda exige seções e convite. Não afeta a revisão humana.

## 9. Custos, repetição e riscos

R$ 0. O modelo rodou em máquina gratuita do GitHub, com autorização do Founder, na branch `lab/mvp3-s05-script`, que não deve ser integrada. O tempo do Founder não foi medido.

Para repetir: os comandos abaixo servem em um PC com Ollama e `gemma4:12b`, a partir da pasta `video-biblico-pipeline`:

```
cp config/pipeline.studio.example.toml config/pipeline.toml
cp config/autonomia.example.toml config/autonomia.toml
python scripts/vbp.py add ABRAAO001 --titulo "A viagem de Abraão começou com o pai dele" --tema "Abraão, de Ur a Siquém"
mkdir -p workspace/episodios/ABRAAO001
cp docs/mvp3/evidence/s05-roteiro/abraao.json workspace/episodios/ABRAAO001/fatos.json
python scripts/vbp.py run --episode ABRAAO001 --until ROTEIRO
python scripts/story_facts.py workspace/episodios/ABRAAO001/fatos.json --versiculos docs/mvp3/evidence/s05-roteiro/versiculos.json --roteiro workspace/episodios/ABRAAO001/roteiro.json
```

Se já houver um `config/pipeline.toml` no PC, guarde uma cópia antes.

| Risco | Tratamento |
|---|---|
| Regra de palavras recusar texto correto | PENDENTE: lista fixa de verbos neutros, com autorização e nova prova |
| Narração passar de 60 s | Reduzido para 98 palavras; medir na sessão 09 |
| Licença informada pela API estar errada | O texto só serve à conferência; conferir na origem antes de qualquer outro uso |

## 10. Aprovação

**Roteiro aprovado pelo Founder em 25/12/2026, com os três ajustes da seção 1.** A redação final dos cortes é minha; ele a confirma ao integrar a PR. A sessão 06 não foi iniciada.

**Próxima ação única:** o Founder lê a versão final da seção 1 e, se concordar, integra a PR dos ajustes. Até lá, a `main` tem o texto antigo.
