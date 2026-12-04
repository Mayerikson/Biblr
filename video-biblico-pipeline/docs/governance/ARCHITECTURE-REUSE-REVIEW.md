# Avaliação arquitetural e promoção de reutilização

Use este roteiro antes de transformar uma solução de produto em
componente ou padrão empresarial.

## 1. Identificação

-   Solução e versão:
-   Produto de origem:
-   Responsável técnico:
-   Problema resolvido:
-   Evidências de resultado:

## 2. Avaliação

  -----------------------------------------------------------------------
  Dimensão                            Perguntas
  ----------------------------------- -----------------------------------
  Generalidade                        Resolve um problema comum ou apenas
                                      uma particularidade local?

  Acoplamento                         Depende de dados, caminhos,
                                      provedores ou regras exclusivas do
                                      produto de origem?

  Interfaces                          Possui contrato explícito, estável
                                      e versionado?

  Segurança                           Respeita autenticação, autorização,
                                      privacidade e gestão de segredos?

  Operação                            Há logs, métricas, documentação,
                                      suporte e recuperação?

  Custo                               O custo total de adoção e
                                      manutenção é justificável?

  Desempenho                          Há evidência sob carga
                                      representativa?

  Evolução                            Como mudanças incompatíveis e
                                      migrações serão tratadas?

  Licenças                            Dependências e direitos de uso
                                      foram verificados?
  -----------------------------------------------------------------------

## 3. Decisão

-   Não reutilizar; manter específico.
-   Reutilizar com adaptação local.
-   Extrair biblioteca ou módulo compartilhado.
-   Oferecer serviço compartilhado.
-   Promover padrão empresarial.

## 4. Condições para aprovação

Definir consumidores, mantenedor, versão, política de suporte, testes de
contrato, documentação, plano de migração e estratégia de
descontinuação.

A extração de uma abstração compartilhada só deve ocorrer quando houver
benefício demonstrado. Evitar generalização prematura e dependências
entre produtos sem necessidade.

## 5. Aprovação

**Responsável técnico:**\
**Responsável empresarial:**\
**Produtos avaliados:**\
**Riscos aceitos e condições:**\
**Data e referência da decisão:**
