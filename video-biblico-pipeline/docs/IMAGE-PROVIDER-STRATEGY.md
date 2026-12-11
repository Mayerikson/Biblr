# Image Provider Strategy — Biblr

**Registro:** 2026-12-09  
**Estado:** oportunidade documentada; não implementada nem aprovada para entrar no caminho crítico do MVP.  
**Escopo:** geração/edição de imagens para produção audiovisual do Biblr.

## 1. Contexto e objetivo

Avaliar provedores de geração de imagens por API, incluindo Prodia, para apoiar storyboard, assets de cenas, thumbnails e peças derivadas. A integração deve ser substituível, mensurável e compatível com a exigência de procedência, direitos e revisão humana do Biblr.

A prioridade operacional vigente continua sendo homologar o primeiro episódio seguindo os gates C0–C7. Este documento registra uma opção para a etapa de imagem real e para evolução posterior; não autoriza ampliar o MVP nem interromper o ciclo atual.

## 2. Direção arquitetural

Adotar, quando houver autorização de implementação, uma interface interna independente de fornecedor:

- `ImageProvider`: contrato para geração/edição, consulta de capacidade, status e metadados.
- Adaptadores específicos: Prodia e provedores alternativos com APIs e termos compatíveis.
- `GenerationRequest`: prompt, modelo, parâmetros, dimensão, referência autorizada e identificador de execução.
- `GenerationResult`: status, artefato, provedor/modelo, parâmetros efetivos, custo conhecido, duração e identificadores remotos.
- `AssetProvenance`: origem, data, licença/termos aplicáveis, prompt versionado, hash, créditos e revisão humana.
- Fila, timeout, retry limitado, idempotência e cache por hash da solicitação normalizada.

O domínio audiovisual não deve depender diretamente do SDK de um fornecedor. Falha, indisponibilidade ou mudança de preço deve permitir trocar o adaptador sem reescrever storyboard, cenas ou renderização.

## 3. Prodia: avaliação necessária

Antes de qualquer integração, verificar na documentação oficial e na conta autorizada:

1. Versão de API disponível e processo atual de autenticação.
2. Modelos/endpoints efetivamente suportados.
3. Preço por modelo, unidade de cobrança e eventuais mínimos.
4. Limites de taxa, concorrência, tamanho, formatos e políticas de retenção.
5. Direitos de uso comercial, conteúdo permitido e tratamento de imagens de referência.
6. Disponibilidade, SLA, erros, política de retry e cancelamento.

Não assumir que créditos, planos ou cotas divulgados em artigos antigos continuam válidos. Registrar URL, data da verificação e evidência da conta utilizada.

## 4. Limites, custo e continuidade

A solução deve administrar o consumo legitimamente, sem depender de criação repetida de contas:

- Orçamento por episódio, cena, usuário e workflow.
- Limites máximos de chamadas, tentativas, concorrência e custo.
- Prévia/estimativa antes de chamadas pagas.
- Cache e reaproveitamento de assets aprovados.
- Fallback somente para provedores previamente avaliados e autorizados.
- Registro de consumo real reconciliado com o painel/fatura do fornecedor.
- Abstenção ou fila de aprovação quando o orçamento for insuficiente.

### E-mail temporário

A referência Internxt Temporary Email pode ser usada apenas em testes manuais e legítimos de fluxos de cadastro/recebimento, quando permitidos pelos termos do serviço testado. Não automatizar criação de contas, rotação de identidades ou recebimento de verificações para contornar cotas, limites, cobrança ou controles antifraude da Prodia ou de qualquer outro provedor.

Referência fornecida: https://internxt.com/pt-br/temporary-email

## 5. Qualidade e avaliação

Comparar provedores com um conjunto pequeno e versionado de prompts representativos das cenas do Biblr. Avaliar:

- Fidelidade ao briefing e coerência histórica/visual.
- Consistência entre imagens de uma mesma sequência.
- Resolução, artefatos, anatomia e legibilidade.
- Tempo de geração, taxa de falha e necessidade de regeneração.
- Custo por asset aprovado, não apenas custo por chamada.
- Direitos, procedência e possibilidade de auditoria.

Toda imagem candidata permanece sujeita à revisão humana antes de integrar o episódio.

## 6. Plano de validação proposto

**Gate A — pesquisa:** documentação, termos, preços e limites verificados.  
**Gate B — prova técnica:** um adaptador isolado, sem alterar o pipeline principal.  
**Gate C — comparação:** conjunto fixo de prompts, avaliação de qualidade/custo/latência e registro de falhas.  
**Gate D — decisão:** manter Prodia, escolher alternativa ou adiar; decisão registrada em ADR.  
**Gate E — integração:** somente após aprovação explícita e sem comprometer C0–C7.

## 7. Fora de escopo

- Contornar cotas, paywalls, autenticação, limites de taxa ou cobrança.
- Criar contas em massa ou automatizar cadastros com e-mails descartáveis.
- Enviar imagens pessoais, sensíveis ou de terceiros sem base legal e autorização.
- Substituir revisão humana por score automático.
- Introduzir novos provedores no MVP sem necessidade demonstrada.

## 8. Critério de promoção para READY

A oportunidade só poderá avançar quando houver documentação oficial atual, orçamento aprovado, direitos verificados, teste reproduzível, comparação com baseline, contrato do adaptador, política de cache/retry e gate de qualidade/proveniência definido.

**Decisão atual:** registrar como oportunidade pós-MVP / candidata para C2 se for necessária para cumprir a entrega de imagens reais; não iniciar implementação por este documento.
