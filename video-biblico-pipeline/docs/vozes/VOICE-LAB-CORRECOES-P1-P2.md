# PR #78 — Correções dos achados P1/P2

A correção parte de `986a58c` na branch `codex/charon-config-homologacao`. O PR permanece aberto. Os originais e os arquivos DSS001 ficaram fora das operações.

| Achado | Causa raiz | Correção | Evidência esperada e observada no Linux |
| --- | --- | --- | --- |
| P1 — sobrescrita por link | `voice bind` validava o JSON, mas abria o destino YAML diretamente. Um link podia redirecionar a gravação. | Caminhos ancorados no diretório. As gravações usam temporário exclusivo, verificam os destinos e substituem a entrada sem abrir o destino para escrita. Links simbólicos, hard links e redirecionamentos existentes são rejeitados. | Testes com sentinelas, symlink, hard link e troca do destino depois da validação preservam o conteúdo externo. |
| P1 — atualização perdida e fichas divergentes | Leitura, alteração e publicação das duas fichas eram independentes de qualquer exclusão mútua. Um snapshot antigo podia voltar ao disco após invalidação. | Lock por perfil durante leitura, mutação e recuperação. Antes da primeira substituição, um registro persistente guarda os digests anteriores e as fichas a publicar. Leitores bloqueiam durante uma transação pendente. | Dois binds concorrentes preservam ambas as mudanças e mantêm direitos e selo invalidados. Uma interrupção entre os espelhos deixa a leitura bloqueada. Após nova edição, os espelhos convergem. Uma edição externa inesperada impede recuperação automática. |
| P1 — render usava extensão diferente do cache | A narração validava o MP3, mas o renderer escolhia o WAV pela ordem das extensões. | O renderer FFmpeg lê nome e hash do manifesto, bloqueia arquivo incompatível ou inválido e consome uma cópia temporária cujo SHA-256 foi conferido. O resultado identifica o arquivo e digest usados por cena. | Cenário ElevenLabs com `m-documentario-45`, WAV antigo e MP3 em cache usa os bytes do MP3. Alteração após a cópia não altera a entrada do FFmpeg. MP3 ausente ou modificado bloqueia sem fallback. |
| P2 — cache integral avançava durante reserva ativa | A transação SQLite checava reserva somente para lotes com jobs, e o pipeline não protegia todo o intervalo cache–render. | A checagem de reserva ativa em `BEGIN IMMEDIATE` inclui PASS com zero jobs. Um lock de execução por episódio dura até o fim do fluxo no pipeline, inclusive entre narração e render. | Com reserva ativa, execução concorrente com cache integral recebe BLOCKED e não cria jobs. O lock do pipeline barra a segunda execução e é liberado ao sair. |

## Recuperação

O arquivo `.fichas-pending.json` identifica uma atualização ainda não concluída. Leitores não usam fichas desse estado. Uma nova operação de Voice Lab que edita o perfil recupera a transação sob lock somente se cada ficha ainda estiver na versão anterior conhecida ou na versão pretendida. Se houver alterações externas, preserve as duas fichas e o registro de recuperação para revisão humana. As transações usam substituição atômica por arquivo, não uma renomeação dupla. O estado pendente cobre interrupções entre as duas substituições.

O lock do pipeline é liberado pelo sistema operacional após saída abrupta. Uma reserva de TTS que já chegou ao SQLite continua valendo conforme as regras cumulativas existentes. O término de um processo não autoriza reenvio de uma tentativa de status incerto.

## Validação

- No commit anterior, seis regressões de sentinela, extensão/cache e reserva ativa falharam com a rede bloqueada. Os testes correntes também cobrem concorrência e interrupção durante gravação das fichas.
- 60 testes focados e 419 testes da suíte completa passaram no Linux, com sockets bloqueados. Os testes preexistentes usaram arquivos descartáveis e stubs. Nenhuma síntese real, chamada externa ou ação sobre o perfil original foi executada.
- `git diff --check` passou. Os templates de `m-documentario-45` e Charon, os arquivos editoriais DSS001 e o fixture CVI preservaram o conteúdo.
- Windows nativo: NOT_RUN. A implementação usa handles de diretório que impedem renomeação e verifica reparse points no Windows, e usa operações relativas ao descritor com `O_NOFOLLOW` no Linux. Os testes de link podem exigir privilégios do host Windows. Uma execução nativa permanece necessária antes de concluir equivalência entre plataformas.

`independent: false`
