# Biblr MVP 2 — checkpoint de encerramento e retomada

**20/12/2026, BRT. Sessão pausada por solicitação do owner.** Não iniciar nova etapa até a retomada. O piloto offline terminou e passou no GitHub; o MVP 2 cinematográfico não está concluído. Nenhuma coleta, provisionamento ou deploy está rodando.

## Decisões que ficam

- O MVP 1 permanece congelado como prova de conceito ilustrada (DSS001); não reabrir as 27 cenas. O plano aprovado do [MVP 2 cinematográfico](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md) continua sendo uma prova de movimento de 10–20 segundos antes de um curta original de 60–120 segundos, com revisão editorial e de direitos.
- A primeira frente do MVP 2 é **pesquisa automatizada de múltiplas fontes, por APIs na nuvem**, sem exportação CSV manual como requisito. O Sandbox do BigQuery é uma prova separada, não o ponto obrigatório de retomada.
- **R$ 0 incremental:** sem cartão, contratação, provedor pago, tentativa automática de fallback ou cota presumida. Verificar termos, acesso e cota antes de qualquer chamada. Não ativar conta, serviço recorrente ou deploy como parte deste checkpoint.
- Registrar o que se pretende fazer, o feito, evidências, limitações e a próxima ação no GitHub. Reaproveitar o que existe antes de criar outro motor: benchmark e reserva antecipada do Biblr MVP 1, desenho [SIRO-001 do ICS](https://github.com/Mayerikson/intelligence-commerce-studio/pull/194), aprendizado sanitizado do PIA e governança AVP. SIRO é referência documental, não serviço implantado.
- Entrega de portfólio **BIBLR-MVP2-MOTION-001** continua ativa sob WIP=1; a pausa é da sessão, não mudança de prioridade. ICS continua pausado; PIA congelado. Nenhum outro repositório foi alterado.

## O que já foi construído e verificado

| Marco | Estado e evidência |
|---|---|
| MVP 1 | Prova ilustrada preservada; 27 cenas aprovadas editorialmente e amostra renderizada de ~87 s registrada. Isso não é episódio completo ou publicação. Ver [fechamento do MVP 1](https://github.com/Mayerikson/Biblr/pull/165) e [checkpoint histórico](CURRENT.md). |
| Base de inteligência | Pesquisa, perfis, Trends, Alerts, registro canônico de fontes/tópicos/observações e conversores offline já existiam. A captura histórica da Wikimedia tem 7 de 7 dias e replay verificado; mede atenção à página, não procura no Brasil. |
| Ingestão de fontes | [PR #181](https://github.com/Mayerikson/Biblr/pull/181): orquestra Trends e Alerts (feeds), GDELT e Wikimedia (APIs), com persistência local. Corrigidos a ordem das validações de limite/localidade e o bloqueio de whitespace da PR; ambos os controles foram preservados. [CI #2377 PASS](https://github.com/Mayerikson/Biblr/actions/runs/50628687426) em `ab8e2ee29065674c04d331e3b1eb325f0e3ef480`. |
| Benchmark de fontes | [Matriz e recorte Brasil](../planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md): Rute e Noemi e Pirâmides de Gizé; Wikimedia para atenção, GDELT para cobertura. Analisadas alternativas e limites; **não foi confirmada a cota operacional do GDELT**. 60 testes offline e 26 subtestes PASS na base. [CI #2379 PASS](https://github.com/Mayerikson/Biblr/actions/runs/50630348270) na [PR #182](https://github.com/Mayerikson/Biblr/pull/182), `620c8fa9f9d78efbe905e91b3ff212eadac2c2b1`. |
| Piloto offline implementado | [PR #183](https://github.com/Mayerikson/Biblr/pull/183): `sources pilot-plan` gera quatro pedidos fixos em janela de 14 dias UTC e hashes determinísticos; replay usa amostras locais e reserva cada leitura, sem duplicar, sem rede e sem SQLite. Smoke pelo comando real: 4 amostras, 0 chamadas externas. Suite local: **1.045 testes e 26 subtestes PASS**; [CI #2381 PASS](https://github.com/Mayerikson/Biblr/actions/runs/50630723908) no commit de código `9573425963e692277d50101ba1f26b6d2569e8e8`. O teto é de replay; não é reserva durável da cota do provedor. |

**Estado do GitHub conferido no fechamento:** `main` em `250d846719ce7e2a4428448b7326a64a920273cc` (PR #180). As PRs #181 → #182 → #183 estão abertas e empilhadas, sem merge; #182 e #183 em rascunho. Este checkpoint é documental sobre a #183. Os resultados de CI acima são dos commits identificados, não de commits posteriores. Não houve gasto, nova ativação, coleta de dados de provedores, deploy nem publicação nesta sessão.

## O que falta, em ordem de retomada

1. **Validar a segunda API gratuita:** confirmar documentação de termos e cota operacional do GDELT DOC e registrá-la. Se continuar sem comprovação, avaliar uma alternativa oficial gratuita sem ativar serviço ou gastar cota por tentativa. Não é ação pendente do owner.
2. **Rodar a primeira coleta autorizada na nuvem:** antes, ligar a proteção de cota ao transporte real (reserva durável, reaproveitamento e parada em erro), confirmar o ambiente R$ 0 e só então executar uma rodada limitada sem CSV. Preservar consulta, período, hashes, datas, cobertura, custo e falhas. Manter atenção, imprensa e interesse de busca separados.
3. **Concluir M2-01B e M2-01C:** homologar fontes com evidência real e revisão humana antes de fazer shortlist. Não declarar vencedores por presença de feed, atenção a página ou volume de imprensa. Rute e Noemi pode ser candidata técnica independentemente de demanda.
4. **Escolher e testar o caminho de motion:** verificar licença, hardware e custo; produzir prova de 10–20 s com duas personagens, continuidade e diálogo fundamentado.
5. **Produzir e validar o curta de 60–120 s:** revisão técnica, editorial e de direitos, crítica externa e correções. Publicação e métricas só com autorização específica.

**Próxima ação única, somente após retomada:** Etapa 1, verificar e registrar a cota da segunda API. Não há nada que o owner precise fazer agora. Não iniciar coleta, alteração de código, merge, deploy ou novo acompanhamento nesta pausa.

## Retomada em 20/12/2026 — verificação documental da segunda API

**Sessão retomada por autorização do owner.** O piloto offline continua sendo a base; não houve coleta, ativação de conta, deploy, mudança de modelo ou gasto.

| Candidata | Evidência confirmada | Decisão |
|---|---|---|
| GDELT DOC | [API oficial](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) e [termos de uso dos dados](https://gdeltproject.org/about.html) conferidos. Não localizamos limite operacional aplicável nas fontes primárias consultadas. Gratuidade dos dados não define cota do endpoint. | Manter bloqueada para coleta; não enviar pedidos para provocar 429. |
| Media Cloud | [FAQ oficial](https://www.mediacloud.org/documentation/faqs) publica 4.000 requisições/semana por padrão e 2/min em alguns endpoints. O [cliente oficial](https://github.com/mediacloud/api-client) exige chave. Sem comprovação de chave, acesso ou cota efetiva da conta do Biblr. | Alternativa mais próxima para notícias; não cadastrar conta nem pedir chave por chat. |
| Crossref REST | [API pública sem cadastro](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) e [limite publicado para listagens públicas](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits/): 1 requisição/s e uma simultânea. | Candidata para **metadados bibliográficos**, não substitui notícias, procura no Brasil nem acesso ao texto integral. Não coletar abstracts por padrão. Apenas validação documental, sem chamada de dados ou homologação. |

**Decisão de engenharia:** manter dois sinais distintos. O teste técnico pode preparar Wikimedia + Crossref como atenção a páginas e bibliografia, sem promover GDELT, trocar o piloto de imprensa em silêncio ou inferir demanda. Decisão sobre cobertura jornalística permanece aberta. Para Crossref, usar limite interno inferior ao publicado, resultados mínimos e registro só de campos bibliográficos; confirmação de custo e ambiente em R$ 0 continua obrigatória.

**Próxima ação única:** preparar a reserva durável e a parada segura antes do transporte, com testes offline, de modo que a futura rodada tenha no máximo quatro chamadas no total, sem repetição automática. A coleta real continua desligada.

## Desenvolvimento — trava persistente antes do transporte

Base 9de19efc551f032cdcffa952d989f2648cffbb8e; CI #2385 PASS. Entrega BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, custo incremental R$ 0. Reaproveitada a reserva antecipada do Biblr MVP 1, a separação de fonte/cota do SIRO e o State existente; nenhuma mudança em ICS, PIA ou AVP.

- O módulo vbp/source_pilot_quota.py fixa uma rodada de duas fontes e quatro requisições no máximo no mesmo State SQLite. Aceita só pedidos do plano, mediante evidência válida, autorização explícita e custo zero. Reserva e confirma a tentativa em transação antes de entregar um identificador ao chamador. O schema da trava só é criado quando ela é chamada; nenhuma migração no piloto offline existente.
- Impede repetição e corrida entre workers com conexões independentes no mesmo banco. Tentativa não encerrada sobrevive ao reinício e bloqueia nova execução até reconciliação explícita. Sem reembolso automático, sem reset do plano, sem aumentar teto sob uma nova autorização mais permissiva. Proteções de autorização e de disponibilidade real continuam externas ao módulo.
- Outcomes são registros separados: recusa, limite, contrato inválido ou resultado incerto interrompem a fonte; sinal de cobrança para toda a rodada. Uma falha não vira observação zero. Só são persistidos hashes e metadados técnicos; nenhum payload ou segredo.
- Verificado offline: concorrência, reinício, cadência, duplicação, interrupção por fonte e por cobrança, cota menor, ausência/expiração da autorização e alteração do plano. Suite completa e resultados da etapa estão no handoff e no changelog. Independent: false.
- A trava ainda não está conectada ao HTTP. O GDELT continua bloqueado, Crossref segue candidato bibliográfico, não notícia nem demanda. Não houve coleta, deploy, migração no banco de produção, ranking ou gasto. Rollback: reverter o código e a documentação; o caminho de produção não foi alterado.

**Próxima ação única:** conectar a trava ao transporte com simulação local, provar que o cliente não escapa do teto por redirecionamento/repetição e só depois revisar as condições do teste na nuvem.
