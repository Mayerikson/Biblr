# Biblr --- Contratos Estratégicos de Agentes

**Versão:** 1.0\
**Status:** proposta de contrato; implementação não presumida.

## 1. Envelope comum de execução

Toda tarefa agêntica deve ser persistível e validável, com: - `task_id`,
`trace_id`, `agent_id`, `agent_version`; - `goal`, `scope`, `inputs`; -
`cognitive_level` (Bloom); - `risk_class`; - `allowed_tools`; - `budget`
(custo, tokens/chamadas, duração, retries e paralelismo); -
`approval_state`, `status`; - `evidence`, `decision_summary`,
`confidence`, `uncertainties`; - `usage`, `artifacts`, `audit_events`.

## 2. Saída padrão

O agente devolve: - `status`: `COMPLETED`, `NEEDS_APPROVAL`, `BLOCKED`,
`FAILED` ou `CANCELLED`; - resumo, achados, recomendação e justificativa
operacional; - fontes/evidências com data; - confiança e limitações; -
classe de risco e necessidade de aprovação; - custo, chamadas, duração,
retries; - artefatos e eventos de auditoria.

Dados ausentes são indisponíveis/null, nunca convertidos em zero ou em
afirmações.

## 3. Classes de risco

  -----------------------------------------------------------------------
  Classe                  Exemplo                 Regra
  ----------------------- ----------------------- -----------------------
  R0                      Leitura de documentação Dentro do escopo
                          pública e métricas      
                          locais                  

  R1                      Criar                   Permitido com limites
                          rascunho/relatório em   
                          workspace               

  R2                      Alterar arquivos ou     Branch/workspace
                          banco de teste          isolado e revisão

  R3                      Publicar, enviar,       Aprovação específica
                          conectar conta, gastar  
                          ou alterar serviço      

  R4                      Teste ativo em produção Aprovação específica,
                          ou ação de alto impacto escopo, janela,
                                                  salvaguardas e kill
                                                  switch
  -----------------------------------------------------------------------

Bloom não concede permissões. Complexidade cognitiva, autonomia e risco
são eixos diferentes.

## 4. Aprovação

Fluxo: `PROPOSED → NEEDS_APPROVAL → APPROVED → RUNNING → COMPLETED`.

Alternativos: `REJECTED`, `EXPIRED`, `BLOCKED`, `FAILED`, `CANCELLED`.

A aprovação registra quem aprovou, alvo, ação, janela, limites e
expiração. Não pode ser reutilizada para outra tarefa ou alvo.

## 5. Bounded Efficiency

O runtime impõe: - teto financeiro; - tokens/chamadas por provedor; -
duração; - retries; - paralelismo; - tamanho de resposta/arquivo; -
operações externas.

Estimar antes, monitorar durante, alertar em limiares e interromper ao
atingir o teto. Registrar estimado versus realizado. Cache deve evitar
trabalho repetido.

## 6. Explainability e observability

Não armazenar cadeia de pensamento privada. Armazenar objetivo, plano
resumido, fontes, evidências, critérios, incertezas, justificativa,
resultado e aprovação.

Registrar `trace_id`, `task_id`, agente/versão, ferramentas, duração,
custo, status, erros, aprovações e artefatos. Separar logs de dados
sensíveis.

## 7. Contratos por domínio

-   **Trend/Competitive:** tema, perfil, idioma, país, janela e fontes
    permitidas → oportunidades, baseline comparável, evidências,
    limitações e experimento sugerido.
-   **Product/Commerce:** conteúdo e fontes comerciais permitidas →
    produtos relacionados e demanda observada em listas separadas,
    fonte/data, preço/moeda, comissão, disponibilidade, disclosure e
    aprovação.
-   **Localization:** roteiro aprovado e idioma/mercado → roteiro
    adaptado, mudanças culturais, voz, legendas, título/descrição e QA.
-   **Audience/Experimentation:** métricas com origem/definição/período
    → comparações agregadas, hipótese, variável, métrica, guardrails,
    regra de parada.
-   **Development:** issue e escopo de arquivos → plano, diff, testes,
    riscos e PR em branch. Sem merge ou publicação sem aprovação; nunca
    escrever diretamente em `main`.
-   **Innovation:** fontes permitidas → relatório datado, impacto,
    oportunidade/risco, custo/esforço e experimento; não executa
    mudanças.
-   **Cybersecurity:** autorização, inventário, escopo, ambiente,
    janela, técnicas, limites e kill switch → achados reproduzíveis,
    severidade, correção e reteste.

## 8. Segurança supervisionada

Staging é o padrão para testes ativos. Produção exige aprovação
específica por alvo, método, janela e intensidade. Usar contas de teste
e dados sintéticos; aplicar rate limits, timeout, kill switch e logs.

Não executar DoS, destruição, persistência, exfiltração ou ações fora do
escopo. Não testar terceiros sem autorização formal verificável.
Interromper diante de impacto inesperado ou perda de controle.

## 9. A/B e ML

Experimentos declaram hipótese, variável, população agregada, métrica
primária, guardrails, duração, amostra e regra de parada.

Modelos são comparados a baselines em validação temporal fora da
amostra. Registrar dataset, versão, métricas, limitações e drift. Não
adotar modelo sem ganho mensurável.

## 10. Privacidade

Não inferir religião de espectadores individuais nem criar perfis
pessoais de crença. Preferir métricas agregadas por canal, perfil,
série, conteúdo e período. Minimizar dados, proteger credenciais e
respeitar termos das plataformas.
