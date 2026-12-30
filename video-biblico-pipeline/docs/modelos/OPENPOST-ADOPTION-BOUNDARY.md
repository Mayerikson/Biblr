# OpenPost Adoption Boundary — Biblr

**Registro:** 2026-12-09  
**Estado:** candidato para avaliação pós-MVP; nenhuma integração autorizada ou implementada.  
**Decisão:** manter o Biblr como sistema de produção audiovisual e avaliar o OpenPost como sistema externo de distribuição, sem incorporá-lo ao núcleo do pipeline.

## 1. Objetivo e fronteira

O Biblr continua responsável por pesquisa e evidências, roteiro, storyboard, preparação de mídia, narração, renderização, controle de qualidade e pacote editorial.

O OpenPost é um candidato externo para calendário, preparação por canal, agendamento e publicação. Ele não substitui as etapas de produção do Biblr nem se torna dependência do MVP audiovisual.

A fronteira preferencial é um pacote exportável e versionado, com:
- ID e versão do conteúdo;
- arquivo final e hash;
- thumbnail/capa e hash;
- título, descrição e metadados por canal;
- formato, dimensões e duração;
- créditos, licenças e avisos;
- referência à revisão editorial e à aprovação humana;
- restrições e janela de publicação pretendida.

Não compartilhar diretamente o banco SQLite interno do Biblr com o OpenPost. Não criar sincronização bidirecional como premissa.

## 2. Gate de prioridade

A homologação do primeiro episódio continua seguindo C0–C7, conforme `docs/MVP-IMPLEMENTATION-PLAN.md`.

A avaliação do OpenPost só pode entrar no caminho de execução depois de:
1. episódio longo aprovado;
2. 3–5 Shorts aprovados;
3. pacote editorial completo;
4. publicação inicial manual ou privada autorizada;
5. duas execuções consecutivas reproduzíveis, conforme C7.

Antes desse gate, a referência fica em discovery e não pode deslocar a capacidade protegida do MVP.

## 3. Avaliação do OpenPost

Repositório de referência: https://github.com/getopenpost/openpost

Na leitura do README e do LICENSE do repositório em 2026-12-09:
- o projeto se apresenta como ferramenta open-source de composição, edição de mídia, calendário, filas e publicação;
- o README lista várias plataformas, mas informa que formatos, inbox e analytics variam por plataforma;
- algumas integrações podem exigir aprovação do provedor e URLs de mídia publicamente acessíveis;
- o README apresenta API, SDK, CLI, MCP e n8n como interfaces de automação;
- o arquivo LICENSE consultado contém GNU Affero General Public License v3 (AGPL-3.0).

Essas declarações são informações do repositório upstream, não uma homologação das integrações ou garantia de compatibilidade com as contas do Biblr. Verificar documentação oficial e permissões de cada plataforma antes de qualquer piloto.

A licença AGPL-3.0 exige análise de impacto antes de modificar, redistribuir ou operar uma versão modificada como serviço de rede. Não copiar código do OpenPost para o Biblr nem assumir compatibilidade de licenças sem revisão específica.

## 4. Sequência de adoção proposta

### O0 — Discovery, sem código
- identificar canais e contas realmente necessários;
- verificar suporte atual, formatos, permissões, limites e requisitos de aprovação;
- avaliar licença, segurança, atualização, backups, armazenamento de mídia e custo de operação;
- mapear o pacote editorial exportado pelo Biblr para o modelo de conteúdo do OpenPost.

### O1 — Prova isolada
Somente após aprovação explícita de orçamento e segurança:
- usar ambiente descartável ou de teste;
- não utilizar credenciais de produção;
- testar um único canal e conteúdo não sensível;
- confirmar publicação, consulta de status, idempotência, logs e recuperação;
- registrar limitações e custo real.

### O2 — Integração por contrato
Somente se O1 for aprovado:
- definir contrato versionado de exportação/importação;
- integrar por API/SDK ou interface oficialmente suportada;
- manter o OpenPost como serviço independente;
- manter aprovação humana vinculada ao arquivo e metadados aprovados;
- permitir exportação, backup e reconciliação sem dependência de acesso direto ao banco do outro sistema.

## 5. Guardrails

- Nenhuma publicação externa sem aprovação humana explícita por conteúdo, canal e janela.
- Alterações no arquivo ou metadados relevantes invalidam a aprovação anterior.
- Não armazenar tokens ou credenciais em pacotes, repositórios, jobs ou logs.
- Não contornar bloqueios, CAPTCHA, limites, políticas ou controles das plataformas.
- Não assumir que self-host elimina custos, requisitos de API ou restrições das redes.
- Falhas ou estados externos ambíguos devem pausar o job para reconciliação, não disparar publicação duplicada.

## 6. Critérios para uma decisão futura

Adoção somente se houver evidência de:
- compatibilidade com canais e contas efetivamente usados;
- licença e modelo de operação juridicamente avaliados;
- segurança de credenciais e isolamento entre projetos;
- backup/restore e recuperação testados;
- publicação idempotente e status reconciliável;
- redução mensurável de trabalho manual sem prejudicar revisão editorial;
- custo total aceitável e plano de manutenção.

**Regra:** este documento registra uma opção pós-MVP. Não altera a prioridade C0–C7, não autoriza instalação, deploy, conexão de contas ou publicação automática.
