# Baseline local do Biblr — Windows e Linux

## Objetivo

Executar uma coleta local reproduzível do commit/working tree atual, sem alterar o checkout, sem ler credenciais e sem ativar provedores externos.

## CMD — Windows

Na pasta video-biblico-pipeline:

    python scripts\collect_local_baseline.py

O script cria uma cópia temporária dos arquivos rastreados pelo Git, exclui .env, config/pipeline.toml e diretórios de estado, remove variáveis de ambiente que possam conter credenciais e executa nessa cópia:

1. compileall em vbp e scripts;
2. suíte pytest completa;
3. suíte específica de Research Store, contratos, ingestão, retrieval, claims, citações, source review e workflow;
4. vbp doctor, exigindo Python, FFmpeg, FFprobe e renderer selecionado;
5. demo end-to-end, validando gate humano, LLM fake, placeholder, silêncio, MP4 com vídeo/áudio/legendas e plano de publicação privado em DRY_RUN.

Nenhuma chamada paga, geração real de imagem, TTS ou publicação é ativada.

## Relatório

O JSON é salvo por padrão em workspace/baseline/local-baseline-<timestamp>.json. Registra commit, branch, OS, arquitetura, Python, versões/caminhos de FFmpeg/FFprobe, estado Git antes/depois, arquivos copiados, comandos, códigos de saída, duração, contagens de testes e resultado do demo.

O arquivo de relatório fica no workspace ignorado pelo Git. O script não executa git checkout, reset, clean, commit ou merge. Se houver falha, o processo retorna código 1 e mantém o relatório para diagnóstico.

## Integridade dos fixtures versionados

Os arquivos Markdown do corpus de pesquisa versionado usam LF via `.gitattributes`. A verificação do manifesto também normaliza CRLF para LF antes de comparar SHA-256, pois o Git pode converter finais de linha no checkout Windows. Isso mantém a verificação do conteúdo independente da plataforma sem desativar a validação de integridade.

## Limitações

- O relatório descreve o estado local coletado, não uma implantação de nuvem.
- O snapshot usa arquivos rastreados pelo Git e inclui as alterações atuais desses arquivos; arquivos não rastreados não entram na suíte.
- Credenciais e configuração local são deliberadamente excluídas; o doctor não valida contas ou chaves de provedores.
- PASS técnico não equivale a aprovação de roteiro, direitos, voz ou publicação.
- O usuário ainda precisa executar o comando no seu Windows; CI Linux/Windows não substitui o baseline da máquina local.


## Progresso ao vivo

A versão com progresso usa uma barra ASCII compatível com CMD:
- percentual geral e etapa atual;
- contagem de testes concluídos/total durante pytest verbose;
- tempo decorrido, atualizado mesmo quando o processo está sem produzir novas linhas;
- checkpoints JSON por etapa em um arquivo .progress.json, ao lado do relatório final.

O arquivo .progress.json permanece com status=RUNNING e a última etapa registrada se o processo for interrompido. O relatório final continua sendo gravado apenas quando a coleta termina.
