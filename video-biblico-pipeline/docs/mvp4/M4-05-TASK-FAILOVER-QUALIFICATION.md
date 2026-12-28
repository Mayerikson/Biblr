# M4-05 — Qualificação por tarefa e failover governado (offline)

## Escopo e autorização
- FD-017 / BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0; M4-05 permanece aberto. WIP=1; R$0 incremental; stop rule original: 5 horas cumulativas ou 30/12/2026, o que ocorrer primeiro. Sem alteração de prioridade.
- AVP baseline `61a5f929066d91022693e254587793795790c16c`, #123–125 integradas, main CI 52201951738 SUCCESS; Biblr baseline `1acddfd0b1d7e35b504d0e19b85b60001c1226b3`, #401 integrada, main CI 52198910757 SUCCESS.
- Founder declarou 80% de saldo (240 minutos nominais; tempo cumulativo real UNKNOWN, declaração anterior de 60% não apagada) e aprovou a proposta de seleção por tarefa e dois perfis OpenAI como reservas de créditos existentes, sem recarga/compra. Autorização para este incremento isolado, não para merge automático nem execução real indiscriminada.
- Nada de R5, nova inferência, GPU, render, instalação, alteração de runtime, MVP1–3, ICS ou PIA. R1–R3 negativos, R4 Cloudflare geração positiva/duração negativa permanecem. R4 original não localizado na evidência recebida; 132 → 102 versus máximo 94 segue hipótese, não confirmada nesta sessão. Não usar fixture como R4.

## Reuso e política
Reutiliza o inventário #400, contratos/registry, router, GovernedLLMClient, Budget, SQLite ledger e gate short_script da #401. Não altera a cadeia de produção. Não cria um serviço central ou benchmark de mercado.
- Tarefa explícita → modalidade → famílias candidatas → evidência específica por tarefa/modelo → aprovação e teto → teste. Contagem, validação JSON e revisão determinística continuam locais; geração de roteiro SLM/LLM apenas fixture neste incremento.
- Candidatos existentes de #400: Gemini, OpenRouter, Cloudflare, Hugging Face, Groq, OmniRouters (não qualificado), JSON2Video (composição). Reserva OpenAI desdobrada em dois slots desativados (`openai_1`, `openai_2`), Anthropic inventário sem adaptador nativo. Todos sem preço verificado, desativados. Presença não significa saldo nem permissão.
- Free tiers verificados primeiro; preferir SLM quando cumprir benchmark específico; LLM quando necessário. Dentro da mesma categoria/tier: score medido, custo, latência e identificadores para desempate. OpenAI 1 e 2 só ao final e com prova de saldo existente independente, sem nova cobrança. Nunca usar segunda conta para contornar limites/termos. Uma tentativa por slot, teto agregado de estimativas BRL e chamadas, grant individual por modelo/tarefa/perfil, sem retry interno.
- Benchmarks precisam registrar identificação, score nas dimensões relevantes (validade, duração, aderência editorial, custo, latência, direitos) e vigência. O score no teste é fictício. Sem benchmark suficiente: barrado em seleção normal; qualificação explicitamente separada e somente fixture.
- Preflight exige credencial, cota, transporte, direitos, JSON, saída limitada, ausência de cobrança adicional, preço e grant vigentes; atestados externos, não verificações realizadas pelo módulo. Respostas concluídas porém reprovadas permitem próximo candidato; erro/estado econômico incerto interrompe, requer conciliação. Primeira resposta aprovada pelo gate encerra a fixture; aceite editorial ainda pendente.
- Modalidades futuras catalogadas, HOLD: classificação, extração, resumo, embeddings/rerank, geração/análise de imagem, geração/análise/composição de vídeo, voz, áudio/música. Não há integração nem avaliação real desses modelos.

## Inventário offline (somente após review/integração e preflight local)
A partir de worktree isolada no SHA autorizado, no diretório video-biblico-pipeline:

```cmd
python -B -m labs.mvp4.task_failover --task generate_script
```

Aliases convencionais: OPENAI_API_KEY_1 / OPENAI_API_KEY_2 / ANTHROPIC_API_KEY. Se a primeira OpenAI estiver configurada com o nome legado, acrescente `--credential-env openai_1=OPENAI_API_KEY`. Outros nomes já existentes podem ser associados com a mesma opção PROVIDER=ENV_NAME; `--env-file` é opcional e somente caminho privado local. Não informar os valores; não copiar suas chaves para repositório, saída ou chat. Verificação de presença local (processo, ambiente do usuário Windows, dotenv explicitamente informado); detecta nomes iguais/valores efetivos iguais nos dois slots, mas não verifica contas ou projetos independentes. Nenhuma configuração é sobrescrita. Resultado sanitizado, `PRESENCE_ONLY` ou `BLOCKED`; nunca gera roteiro.

## Evidência e limites
- Snapshot parcial offline de blobs do baseline, 21 testes existentes passaram antes do incremento, 34/34 após (21 existentes + 13 novos): `python -B -m unittest discover -s tests -p "test_mvp4*.py"`.
- Fixtures cobrem ordem free/SLM/LLM/reservas, credenciais duplicadas, preço/cota/direitos/JSON/limite de saída/benchmark ausentes ou vencidos, autorizações insuficientes, teto cumulativo; despacho governado com SQLite temporário: um roteiro sintético reprovado, próximo aprovado e fim; erro ambíguo bloqueia próximo. Sem persistir roteiro, sem dados reais. Duas chamadas fictícias no caso positivo (ledger SETTLED_ESTIMATED); UNKNOWN no caso de erro fictício ambíguo.
- Import/CLI testados offline. Sem inferência real, custo incremental R$0 nesta execução offline; custo histórico de serviços/saldo real UNKNOWN. CI completo ainda pendente no momento da preparação.
- Adaptador Anthropic nativo não existe no baseline; transporte legado OpenAICompat não comprova teto rígido de saída; nenhuma integração live habilitada. Inventário no PC, saldos, direitos, disponibilidade e benchmark real por modelo ainda não verificáveis aqui. Não interpretar configuração desativada como roteamento real nem geração/aceite operacional. A confirmação de R4 permanece bloqueada sem artefato.
- Próxima ação única: Founder revisar esta PR com diff e CI, decidir aceite/integração; somente nova autorização de execução específica e gates satisfeitos permitem sessão posterior.
