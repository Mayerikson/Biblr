# Protocolo contínuo de desenvolvimento e auditoria transversal

Owner reconfirmou em 19/12/2026. Aplica-se a cada ciclo do Biblr, sob as regras
canônicas de AVP, WIP=1, orçamento incremental R$0 e gates de segurança/direitos.
Não constitui autorização para outra entrega, publicação ou provedor LIVE.

1. **O que estamos fazendo:** declare entrega ativa, objetivo, dor, escopo e
   referência de baseline (SHA/CI), fatos versus hipóteses, dependências.
2. **Como vamos chegar lá:** leia checkpoints, HANDOFF e ADRs; faça auditoria
   transversal proporcional ao risco em Biblr, ICS, PIA e AVP e pesquisa externa
   relevante. Compare soluções existentes antes de adicionar arquitetura.
   Registre fonte/commit/linha, licenças, manutenção, compatibilidade, segurança,
   custo, valor, esforço, risco e decisão (reuse/adotar/adiar/rejeitar).
   Se acesso falhar ou pesquisa não for aplicável, documente sem inventar
   evidência. Não reabra auditorias encerradas sem mudança relevante.
   Implemente apenas dentro do escopo; PRs isoladas para melhorias distintas;
   aceite mensurável, teste, rollback, limites e CI do SHA exato.
3. **Próximos passos:** atualize BIBLR_AI_HANDOFF, HANDOFF, CHANGELOG/ADR e
   CURRENT no mesmo marco; registre PR, branch, SHA de baseline/testado,
   CI, custo/direitos, resultados, bloqueios, próxima ação única e responsável.
   Não confunda CI com homologação real. Confirme o merge e reconcilie no
   próximo checkpoint; preserve o histórico. Em falha de sessão/token, siga
   o modelo GitHub-first, sem recomeçar ou pedir contexto completo.

Política autoriza análise e reutilização sanitizada, não transferência de dados
privados, cópia de código incompatível, ativação do ICS/PIA ou expansão
automática. Não inventar avaliação externa. Registrar achados mesmo quando
rejeitados; só pedir decisão ao owner quando material ou fora da autorização.
A aplicação é requisito de revisão documental em cada PR; não se declara
enforcement automático por CI nesta etapa.
