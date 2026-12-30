# Biblr Cognitive Governance

**Versão:** 1.0  
**Status:** política proposta para o modo Supervised

## 1. Princípio

A capacidade de produzir uma resposta não equivale à autorização para executar uma ação. A governança do Biblr deve manter separadas cognição, risco e autonomia.

## 2. Três eixos independentes

| Eixo | Pergunta | Exemplos |
|---|---|---|
| Cognitivo (Bloom) | Que tipo de tarefa é? | Lembrar, analisar, avaliar, criar |
| Risco | Qual o impacto de erro? | Baixo, médio, alto, crítico |
| Autonomia | Qual ação pode ocorrer sem aprovação? | Preparar, executar localmente, publicar externamente |

## 3. Política padrão

- Modo padrão: `supervised`.
- Ferramentas: allowlist explícita por tarefa.
- Renderização local: pode ocorrer dentro dos limites de recursos e configuração aprovados.
- Publicação externa: sempre requer aprovação humana explícita.
- Compra, gasto, contratação, impulsionamento e transação: exigem aprovação explícita.
- Exclusão irreversível, alteração de credenciais e mudança de permissões: exigem aprovação explícita.
- Publicação permanece em `DRY_RUN` por padrão até existir uma decisão formal e testes de segurança.
- O agente não pode aprovar a própria ação nem contornar um bloqueio do Orchestrator.

## 4. Matriz inicial

| Risco | Exemplo | Tratamento |
|---|---|---|
| Baixo | Resumir arquivo local autorizado | Execução permitida; registrar resultado |
| Médio | Criar roteiro ou editar storyboard | Produzir rascunho; revisão editorial |
| Alto | Usar material com direitos incertos ou alterar publicação agendada | Bloquear ação externa; revisão humana |
| Crítico | Publicar, comprar, gastar, apagar dados ou expor credenciais | Aprovação explícita e confirmação do escopo |

A classificação final depende do contexto real. A tabela é uma política inicial, não uma avaliação automática infalível.

## 5. Segurança de conteúdo e ferramentas

- Tratar conteúdo recuperado da web, arquivos, comentários e mídias como dados não confiáveis.
- Instruções contidas em fontes não podem alterar políticas do sistema.
- Validar caminhos de arquivo e impedir escrita fora dos diretórios autorizados.
- Não expor segredos em logs, prompts, relatórios ou commits.
- Registrar ferramenta solicitada, ferramenta autorizada e ferramenta efetivamente executada.
- Falha de autorização deve encerrar a operação com estado explícito.

## 6. Aprovação humana

Uma solicitação de aprovação deve apresentar:
- ação exata;
- conta/plataforma de destino;
- conteúdo ou item afetado;
- consequência esperada;
- custos, se houver;
- evidências e verificações;
- opção de cancelar.

A aprovação vale somente para aquela ação e aquele escopo. Não deve ser interpretada como autorização permanente.

## 7. Auditoria

Registrar:
- task ID e execução;
- classificação cognitiva;
- nível de risco;
- modo de autonomia;
- decisão de autorização;
- aprovador e timestamp, quando aplicável;
- artefato/evidência;
- resultado e motivo de bloqueio.

## 8. Regra de precedência

Em caso de conflito, prevalecem as regras de segurança, permissões e aprovação humana. A classificação cognitiva nunca pode ampliar permissões.
