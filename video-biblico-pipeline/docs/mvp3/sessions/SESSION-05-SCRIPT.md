# Sessão 05 — SCRIPT

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PARTIAL.** O roteiro de Abraão existe, passou na conferência por código e espera a leitura do Founder. A história da garrafa, com o modelo real, foi recusada nas duas tentativas: o Gemma contou os fatos certos, e a regra de palavras do motor foi rígida demais. Parei ali, como combinado.

| Item | Valor |
|---|---|
| SHA inicial | `d1cc304` (`main`, com a PR #361 integrada) |
| SHA final | O do merge, se o Founder integrar |
| Gasto | R$ 0 |
| Chamadas ao modelo | Abraão: 1 de 2. Garrafa: 2 de 2 |
| Execução | [51794685726](https://github.com/Mayerikson/Biblr/actions/runs/51794685726), Gemma 4 12B (`6114515d63c1`), 9 min no total |
| Independência | `independent: false`: o Claude escreveu o código, as listas de fatos, os testes e este relatório |

## 1. Roteiro

Texto do Gemma 4 12B, primeira tentativa, sem edição. **Aprovação do Founder pendente.**

**Título:** A viagem de Abraão começou com o pai dele. **Capa:** PAROU EM HARÃ.

| Fato | Narração |
|---|---|
| F1 | Tera sai de Ur dos caldeus rumo a Canaã. Abrão, Sarai e Ló acompanham a viagem. |
| F2 | Eles chegam a Harã e moram ali. |
| F3 | Tera morre em Harã. |
| F4 | Deus manda Abrão deixar sua terra, parentes e a casa do pai. Ele deve ir à terra que Deus mostrará. |
| F5 | Deus promete fazer dele uma grande nação. Ele abençoará nele todas as famílias da terra. |
| F6 | Aos setenta e cinco anos, Abrão parte de Harã com Sarai e Ló. |
| F7 | Ele atravessa Canaã até Siquém, junto ao carvalho de Moré. |
| F8 | O Senhor aparece a Abrão e promete dar aquela terra à sua descendência. |
| F9 | Abrão constrói ali um altar ao Senhor. |

**Avisos na tela:** "Em Gênesis 11 e 12, Abraão ainda se chama Abrão." e "Local de Ur e caminho aproximados."

| Palavras | 140 por minuto | 120 por minuto | 110 por minuto |
|---:|---:|---:|---:|
| 105 | 45 s | 52 s | 57 s |

A duração real da Charon só sai na sessão 09. O texto está no teto de palavras: com pausas longas, pode passar de 60 s.

**Minha leitura**

- Não achei fato errado, contradição nem item proibido.
- **Uma frase soa mal:** "Ele abençoará nele todas as famílias da terra". Proposta para F5: "Deus promete fazer dele uma grande nação e abençoar nele todas as famílias da terra." Passa na conferência e baixa para 104 palavras. Não apliquei.
- **O texto é fiel, mas seco.** 7 das 12 frases repetem a lista de fatos, escrita por mim a partir do brief. A regra que impede invenção também limita o estilo.
- Nenhuma sequência de seis palavras é igual às duas traduções consultadas. Outras traduções não foram comparadas.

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
| F3 Tera morre em Harã | Gn 11:32 | BLIVRE e BPM | 25/12/2026 | CONFERE |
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
- O `robots.txt` do site fecha `/v1/` para robôs. Abri uma vez a lista de versões por essa rota, antes de ler a regra. Os versículos vieram das rotas que ele permite.
- **Almeida Revista e Corrigida não foi usada.** A Midvash não a mostrou na parte da lista que li. A bolls.life tem a edição de 2009, sem informar licença.

## 3. Pontos de interpretação, sem decidir

São os pontos para o Founder rever à mão.

| Ponto | Um texto | Outro texto |
|---|---|---|
| Quando Deus chamou Abraão | Gn 12:1 traz a ordem depois de Harã. BLIVRE: "disse"; BPM: "disse" | At 7:2-3 fala de uma aparição na Mesopotâmia, antes de ele morar em Harã |
| Partida e morte do pai | Gn 11:32 conta a morte antes da ordem, sem ligar as duas coisas | At 7:4 põe a mudança depois da morte do pai |
| Idade de Tera | Gn 11:26: 70 anos quando gerou os filhos. Gn 11:32: 205 anos | Gn 12:4: Abrão sai com 75. Se nasceu quando Tera tinha 70, Tera teria 145 na partida |
| Descendência e terra, 12:7 | BLIVRE e BPM: a terra é prometida à descendência de Abrão | As leituras sobre quem é essa descendência estão no brief, seção 2.6 |
| "Todas as famílias da terra", 12:3 | BLIVRE: benditas "em ti" | BPM: abençoadas "por meio de você" |

- **F5 segue a primeira forma:** o brief diz "abençoar nele". Se preferir "por meio dele", mude a lista antes de gerar.
- **Nome do pai:** as duas traduções escrevem "Terá", com acento. O brief usa "Tera". Isso muda a pronúncia e precisa de decisão antes da sessão 09.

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

É recusa indevida: "coloca", "fica" e "serve" são verbos neutros. **Não mudei a regra depois do resultado nem rodei de novo.** A correção seria uma lista fixa de verbos neutros, com nova execução, se o Founder autorizar.

**Não corrigido, por não estar provado:** o caminho antigo, sem `fatos.json`, continua igual.

## 5. Como ficou

1. O episódio recebe um `fatos.json` com fatos, regras proibidas e limite de palavras.
2. O motor faz uma chamada por tentativa, no máximo duas, e confere por código.
3. Se falhar, para e guarda as respostas e os erros em `roteiro.rejeitado.json`.
4. Título, capa e avisos na tela vêm do brief, não do modelo.

As proibições do pedido estão na lista: destino ignorado, morte do pai ligada à ordem, "pela primeira vez", "em Harã" na ordem, idade de Tera, tempo de viagem, motivo da parada, pergunta e a frase final da sessão 01.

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
- `tests/test_story_facts.py`: 33 testes, sem rede.
- `docs/mvp3/evidence/s05-roteiro/`: fatos de Abraão, fatos da garrafa, versículos e respostas do modelo.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Rollback: reverter a PR.

## 8. Verificação

- Suíte completa antes da mudança: PASS, 2.133 testes e 183 subtestes.
- Suíte completa depois: PASS, 2.166 testes e 183 subtestes, Linux, Python 3.13.
- Comandos da seção 9 ensaiados com um servidor falso no lugar do Ollama: PASS. Prova o encaixe, não a qualidade do texto.
- CI: ver os checks da PR.

- Título conferido de novo com o roteiro: PASS nos seis critérios; a promessa aparece em 2 de 4 termos.

**NOT_RUN:** leitura do Founder, comparação com outras traduções, Charon, Windows, revisão teológica independente.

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
| Regra de palavras recusar texto correto | Lista fixa de verbos neutros, com autorização e nova prova |
| Narração passar de 60 s | Cortar palavras antes da Charon, ou medir na sessão 09 |
| Texto correto, mas seco | Decisão artística do Founder, na leitura |
| Licença informada pela API estar errada | O texto só serve à conferência; conferir na origem antes de qualquer outro uso |

## 10. Aprovação

**PENDENTE.** A sessão 06 não foi iniciada.

**Próxima ação única:** o Founder lê o roteiro da seção 1 e diz se aprova, com ou sem a troca da frase de F5.
