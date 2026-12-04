# Checklist de qualidade e liberação

Aplicar de forma proporcional ao risco. Marcar N/A com justificativa quando um item não se aplicar.

## Escopo e revisão
- [ ] Objetivo e critérios de aceite estão claros.
- [ ] Mudanças e produtos afetados foram identificados.
- [ ] Revisão de código/documentação foi realizada.
- [ ] Dependências, fornecedores e configurações foram avaliados.
- [ ] Compatibilidade e impacto nos consumidores foram considerados.

## Testes
- [ ] Testes unitários relevantes passaram.
- [ ] Testes de integração/contrato relevantes passaram.
- [ ] Regressões críticas foram verificadas.
- [ ] Cenários negativos e falhas de dependências foram avaliados.
- [ ] Migrações e compatibilidade foram verificadas.

## Segurança e dados
- [ ] Nenhum segredo foi incluído no commit.
- [ ] Permissões e dados acessados são necessários.
- [ ] Riscos de segurança e privacidade foram avaliados.
- [ ] Logs e evidências não expõem dados sensíveis.

## Operação
- [ ] Logs, métricas e alertas necessários estão disponíveis.
- [ ] Impacto em desempenho e custo foi avaliado.
- [ ] Backup, recuperação ou reversão foram considerados quando aplicável.
- [ ] Documentação operacional foi atualizada.
- [ ] Dependências críticas e alternativas de continuidade foram avaliadas quando pertinente.

## Critérios de bloqueio
Bloquear a liberação enquanto houver vulnerabilidade crítica sem mitigação efetiva; exposição de segredo ou dado sensível; risco não controlado de perda ou corrupção de dados; falha em fluxo crítico; regressão incompatível com os critérios de aceite; ou ausência de reversão quando necessária para controlar risco relevante. Uma liberação excepcional exige mitigação efetiva, avaliação do risco residual e aprovação formal da autoridade competente, com justificativa e evidências registradas. Essa aprovação não pode dispensar obrigações legais, contratuais ou controles obrigatórios de segurança.

## Liberação
- [ ] CI e verificações obrigatórias passaram.
- [ ] Limitações e riscos residuais foram registrados.
- [ ] Responsável pela liberação foi identificado.
- [ ] Plano de implantação e reversão está definido quando necessário.
- [ ] Evidência da validação foi anexada ao PR ou registro.

**Decisão:** Aprovar / Aprovar com condições / Bloquear.
**Responsável:**
**Data:**
**Justificativa e links de evidência:**
