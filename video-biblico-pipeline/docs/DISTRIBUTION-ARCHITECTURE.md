# Arquitetura de Distribuição Multiplataforma

**Status:** proposta arquitetural; não representa implementação homologada  
**Escopo:** planejamento, preparação, publicação, acompanhamento e auditoria de conteúdo em plataformas sociais  
**Relação com o Biblr:** sistema adjacente, integrado por pacote/contrato de publicação; não incorpora a distribuição ao núcleo de produção audiovisual.

## 1. Objetivo

Definir uma camada independente para organizar o acervo, planejar publicações, adaptar metadados por plataforma, controlar uma fila persistente, executar conectores e acompanhar resultados.

O fluxo de referência recebido contém:

- acervo/workspace com lotes de Shorts, repostagens, capas e materiais finais;
- planos de 30 dias por canal;
- padrões de texto para descrição, tags e hashtags;
- fila de publicação;
- conectores específicos por plataforma;
- agendamento, retry, verificação de visualizações e balanço diário.

Este documento registra a direção arquitetural. Não afirma que conectores, automações ou métricas estejam implementados ou homologados.

## 2. Limites e relação com o Biblr

O Biblr permanece responsável pela produção audiovisual: pesquisa, evidências, roteiro, storyboard, assets, voz, renderização, controle de qualidade e geração do pacote de publicação.

A camada de Distribuição recebe um pacote exportado e validado, contendo, conforme aplicável:

- identificador e versão do conteúdo;
- arquivo final e hash;
- thumbnail/capa e hash;
- título, descrição, tags e hashtags;
- plataforma e formato pretendidos;
- créditos, licenças e avisos obrigatórios;
- referência às aprovações editoriais;
- restrições e janela de publicação.

A integração deve ocorrer por contrato versionado e exportação/importação explícita. Os sistemas não devem compartilhar diretamente o banco SQLite interno nem duplicar o estado do episódio. A publicação externa continua sujeita a autorização humana e às políticas de cada plataforma.

## 3. Arquitetura lógica

```text
ACERVO / WORKSPACE
  vídeos, Shorts, repostagens, capas e versões finais
                 |
                 v
PLANEJAMENTO E PADRONIZAÇÃO
  calendários | templates | metadados por plataforma
                 |
                 v
FILA PERSISTENTE DE PUBLICAÇÃO
  jobs | agenda | prioridade | estado | tentativas
                 |
                 v
GERENCIADOR CENTRAL
  validação | aprovação humana | idempotência | políticas
                 |
                 v
ADAPTADORES DE PLATAFORMA
  Instagram | YouTube | TikTok | Facebook | Threads | X
                 |
                 v
AGENDAMENTO E OBSERVABILIDADE
  cron | retry | reconciliação | métricas | auditoria
```

O desenho é lógico. Não exige microsserviços, filas distribuídas ou infraestrutura remota no MVP.

## 4. Componentes

### 4.1 Acervo

Organiza originais, derivados, repostagens, capas e versões finais. Cada ativo deve possuir identificador estável, caminho, hash, tipo, dimensões/duração quando aplicável, origem, direitos/licença e relação com o conteúdo de origem.

Lotes e nomes de pastas são convenções operacionais; não devem ser usados como identificadores únicos.

### 4.2 Planejamento e metadados

O calendário de 30 dias é uma visão de planejamento, não uma garantia de publicação. Cada item deve especificar plataforma, formato, horário pretendido, ativo, texto, requisitos e estado de aprovação.

Templates de texto devem ser versionados e permitir overrides por publicação. Hashtags e tags precisam respeitar limites e semântica de cada plataforma; não copiar cegamente o mesmo conjunto entre redes.

### 4.3 Fila e persistência

A fila pode ser importada/exportada como JSON, mas a fonte de verdade recomendada é SQLite. O banco deve registrar jobs, tentativas, eventos, respostas dos conectores, métricas coletadas e histórico de alterações.

Requisitos:
- identificador imutável por publicação lógica;
- chave de idempotência por plataforma e destino;
- transações para mudanças de estado;
- histórico append-only de tentativas/eventos;
- recuperação após encerramento inesperado;
- exportação e backup;
- nenhuma credencial armazenada em jobs ou logs.

### 4.4 Estados do job

Estados propostos:

- `DRAFT`: rascunho ainda incompleto;
- `PENDING_APPROVAL`: aguarda revisão humana;
- `APPROVED`: conteúdo aprovado para a plataforma indicada;
- `SCHEDULED`: possui janela de publicação;
- `PUBLISHING`: tentativa em andamento;
- `PUBLISHED`: plataforma confirmou a publicação;
- `RETRY_PENDING`: falha transitória com nova tentativa programada;
- `FAILED`: falha que exige intervenção;
- `UNKNOWN`: resultado externo inconclusivo; exige reconciliação antes de reenviar;
- `CANCELLED`: cancelado pelo operador.

Transições devem ser validadas por código. Um job não pode ir diretamente de `DRAFT` para `PUBLISHING`. A aprovação é vinculada ao hash do arquivo e dos metadados; alterações relevantes invalidam a aprovação anterior.

### 4.5 Gerenciador central

Responsabilidades:
- validar arquivo, formato, tamanho e metadados;
- conferir direitos, avisos e destino;
- exigir aprovação humana;
- verificar janela, limites e pré-condições;
- selecionar o adaptador correto;
- impedir duplicidade;
- registrar resultado e evidências;
- pausar em situações ambíguas ou de risco.

O gerenciador é determinístico. Um modelo de linguagem pode sugerir texto ou classificação, mas não altera estados nem aprova/publica por conta própria.

### 4.6 Adaptadores de plataforma

Cada adaptador implementa um contrato comum, com capacidades declaradas, validação de entrada, autenticação, timeout, limites, mapeamento de erros e consulta de status quando suportada.

A matriz abaixo é apenas o retrato informado no diagrama de referência, não uma verificação atual das APIs:

| Plataforma | Caminho indicado | Situação no desenho |
|---|---|---|
| Instagram | CLI `instagram-cli` | Conector indicado como disponível |
| YouTube | navegador Studio; futura MVP API | API indicada como etapa futura |
| TikTok | navegador Studio | Operação pelo navegador |
| Facebook | navegador/Página | Operação pelo navegador |
| Threads | CLI `threads-cli` | Conector indicado como disponível |
| X | navegador | Bloqueio 403 indicado; não contornar controles |

Antes de homologar qualquer integração, verificar documentação oficial, permissões, limites, requisitos de revisão de app e termos vigentes. Automação via navegador deve ser tratada como frágil e sujeita a mudanças de interface. Não contornar CAPTCHA, controles de acesso, bloqueios ou mecanismos antiabuso.

### 4.7 Agendamento, retry e reconciliação

O scheduler apenas seleciona jobs elegíveis e solicita execução ao gerenciador. Deve haver lock para impedir dois workers de publicar o mesmo job simultaneamente.

Política de retry:
- falhas transitórias: backoff exponencial com jitter e limite de tentativas;
- rate limit: respeitar o tempo indicado pela plataforma;
- autenticação/permissão: pausar e solicitar intervenção;
- conteúdo rejeitado: marcar falha, não repetir automaticamente;
- timeout após envio: marcar `UNKNOWN`, consultar a plataforma e só reenviar quando a ausência de publicação for confirmada.

Nunca assumir que timeout significa falha. Isso evita duplicar uma publicação que pode ter sido aceita externamente.

### 4.8 Métricas e balanço

Coletar somente métricas disponíveis e autorizadas por cada plataforma. Registrar nome, definição, unidade, origem, timestamp, janela de observação e resposta bruta redigida quando permitido.

Métricas candidatas:
- visualizações/reproduções;
- alcance/impressões;
- curtidas, comentários, compartilhamentos e salvamentos;
- retenção e conclusão;
- seguidores atribuídos, cliques e conversões, quando disponíveis.

Não comparar métricas com definições diferentes como se fossem equivalentes. Dado ausente é `NOT_AVAILABLE`, não zero. A verificação de views no primeiro dia é uma janela operacional, não uma promessa de disponibilidade uniforme entre plataformas.

## 5. Segurança e governança

- Segredos em variáveis de ambiente ou cofre apropriado; nunca em JSON versionado.
- Escopo mínimo de permissões por conta e plataforma.
- Logs sem tokens, cookies, códigos OAuth ou dados pessoais desnecessários.
- Aprovação humana antes de qualquer publicação externa.
- Confirmação explícita para exclusão, alteração de publicação ou ação irreversível.
- Limites de execução, cancelamento e trilha de auditoria.
- Respeito aos termos, APIs oficiais e direitos de mídia.
- `DRY_RUN` como padrão durante desenvolvimento e testes.

## 6. MVP recomendado

### Fase 0 — Contratos e inventário
- inventariar diretórios, lotes, formatos e metadados reais;
- definir contrato de pacote de publicação;
- definir esquema SQLite e estados;
- especificar interface dos adaptadores;
- documentar credenciais e permissões necessárias sem registrar segredos.

### Fase 1 — Fila local e aprovação
- importar jobs de JSON;
- persistir em SQLite;
- painel/CLI para revisar, aprovar, agendar e cancelar;
- validar arquivos e metadados;
- executar em `DRY_RUN`;
- testes de retomada e idempotência.

### Fase 2 — Primeiro conector homologado
- selecionar Instagram ou YouTube conforme acesso oficial e viabilidade;
- publicar somente após aprovação;
- armazenar ID externo e resultado;
- testar falhas, timeout, rate limit e reconciliação;
- homologar com conta e conteúdo de teste apropriados.

### Fase 3 — Segundo conector e métricas
- homologar a segunda plataforma;
- coletar métricas disponíveis;
- produzir balanço diário com proveniência;
- avaliar estabilidade antes de ampliar.

### Fase 4 — Expansão gradual
- adicionar TikTok, Facebook e Threads após validação individual;
- tratar X como bloqueado até haver caminho oficial/autorizado e diagnóstico do 403;
- não assumir paridade de recursos entre plataformas.

## 7. Critérios de aceite do MVP

1. Um pacote exportado pelo Biblr é importado sem perder hashes, direitos e metadados.
2. Um job não é publicado sem aprovação válida vinculada ao conteúdo aprovado.
3. Execuções concorrentes não geram publicação duplicada.
4. Reiniciar o processo não perde jobs nem histórico.
5. Timeout com resultado ambíguo gera `UNKNOWN` e reconciliação, não retry cego.
6. Falhas de autenticação e rate limit são tratadas de forma distinta.
7. Toda publicação confirmada registra o identificador externo e a evidência da confirmação.
8. Métricas registram origem, definição e timestamp.
9. Testes offline cobrem estados, idempotência, retries e recuperação.
10. Integrações reais são homologadas separadamente e marcadas `NOT_RUN` até execução observável.

## 8. Fora do escopo inicial

- publicar sem aprovação humana;
- operar contas de terceiros sem autorização;
- contornar bloqueios, CAPTCHA ou limites;
- automatizar respostas/DMs;
- otimizar conteúdo por manipulação de engajamento;
- distribuir automaticamente conteúdo sem direitos verificados;
- construir microsserviços, cluster ou infraestrutura multi-tenant antes de necessidade comprovada.

## 9. Status e evidências

Status inicial de todos os componentes descritos: `PROPOSED`, salvo a existência do fluxo operacional e dos conectores que o owner confirmar por evidência atual.

A imagem de referência informa nomes e caminhos operacionais, mas não comprova código, autenticação, estabilidade, permissões ou publicação real. Cada conector deve ter relatório próprio com commit/versão, ambiente, conta de teste, data, cenários, resultados e limitações.
