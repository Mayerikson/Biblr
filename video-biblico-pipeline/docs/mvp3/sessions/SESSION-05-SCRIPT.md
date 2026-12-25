# Sessão 05 — SCRIPT

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: BLOCKED. O roteiro ainda não existe.** O Gemma 4 12B não rodou nesta sessão: a rede daqui não alcança o modelo, e usar o GitHub Actions espera autorização do Founder (seção 9). Não escrevi um roteiro à mão nem troquei de modelo. A correção do motor e a conferência bíblica dos fatos estão prontas.

| Item | Valor |
|---|---|
| SHA inicial | `d1cc304` (`main`, com a PR #361 integrada) |
| SHA final | O do merge, se o Founder integrar |
| Gasto | R$ 0 |
| Chamadas ao modelo | 0 de 2 |
| Independência | `independent: false`: o Claude escreveu o código, as listas de fatos, os testes e este relatório |

## 1. Roteiro

**NOT_RUN.** Contagem e duração dependem dele. O comando da seção 9 mostra as duas, em 140, 120 e 110 palavras por minuto.

Referência já calculada: no teto de 105 palavras, a estimativa é de 45 s, 52 s e 57 s. A duração real da Charon só sai na sessão 09.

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

**Limite da prova da garrafa.** O teste usa uma reconstrução das falhas descritas no encerramento do MVP 2. O texto original está nos artefatos do GitHub, que não consegui baixar. Falta também o Gemma contar a garrafa com o motor corrigido: NOT_RUN.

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
- `tests/test_story_facts.py`: 31 testes, sem rede.
- `docs/mvp3/evidence/s05-roteiro/`: fatos de Abraão, fatos da garrafa e versículos.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Rollback: reverter a PR.

## 8. Verificação

- Suíte completa antes da mudança: PASS, 2.133 testes e 183 subtestes.
- Suíte completa depois: PASS, 2.164 testes e 183 subtestes, Linux, Python 3.13.
- Comandos da seção 9 ensaiados com um servidor falso no lugar do Ollama: PASS. Prova o encaixe, não a qualidade do texto.
- CI: ver os checks da PR.

**NOT_RUN:** Gemma 4 12B, roteiro de Abraão, garrafa com modelo real, nova conferência do título com o roteiro, Charon, Windows, revisão teológica independente.

**Contraevidências e limites**

- O código não entende contradição. "Abrão não parte" passaria. A leitura do Founder continua obrigatória.
- A comparação de palavras é por semelhança: "terror" passaria por parecer "terra".
- A regra é rígida. O modelo pode falhar nas duas tentativas por usar um sinônimo correto.
- O motor não aprova esse formato bíblico curto na aprovação técnica automática, que ainda exige seções e convite. Não afeta a revisão humana.

## 9. Custos, riscos e bloqueio

R$ 0. Nenhuma chamada a modelo e nenhum serviço ativado além da API pública. O tempo do Founder não foi medido.

**Bloqueio.** A sessão 01 rodou o Gemma em máquina gratuita do GitHub, por uma branch de laboratório. Tentei criar uma parecida para recuperar os roteiros antigos da garrafa. A trava de segurança da sessão do Claude recusou, e eu não contornei. Rodar o modelo por esse caminho precisa de autorização do Founder.

Os mesmos comandos servem em um PC com Ollama e `gemma4:12b`, a partir da pasta `video-biblico-pipeline`:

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
| O Gemma falhar nas duas tentativas | Parar e mostrar os erros; sem outro modelo |
| Texto correto, mas seco | Decisão artística do Founder, na leitura |
| Licença informada pela API estar errada | O texto só serve à conferência; conferir na origem antes de qualquer outro uso |

## 10. Aprovação

**PENDENTE.** A sessão 06 não foi iniciada.

**Próxima ação única:** o Founder autoriza, ou não, rodar o Gemma 4 12B em uma branch de laboratório no GitHub Actions para gerar o roteiro.
