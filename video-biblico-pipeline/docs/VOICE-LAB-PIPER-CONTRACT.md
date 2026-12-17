# Voice Lab — contrato local Piper (Issue #150)

## Objetivo desta fatia

Disponibilizar primitivas locais reutilizáveis para inspecionar um par ONNX/JSON, sintetizar uma amostra curta e preservar a identidade exata dos arquivos usados. Esta entrega não adiciona Piper ao registro de provedores remotos, não realiza download de modelos e não seleciona automaticamente uma voz.

## Contrato implementado

- Modelo `.onnx` e arquivo adjacente `.onnx.json` obrigatórios, regulares e não vazios.
- Metadados limitados a 1 MB; `audio.sample_rate` inteiro entre 8 kHz e 192 kHz.
- Identidade SHA-256 separada para modelo e metadados.
- Texto de amostra limitado a 3.000 caracteres.
- Execução local limitada a 300 segundos; sem HTTP, API key ou faturamento remoto.
- WAV PCM validado quanto a canais, largura, taxa, frames completos e limite de 30 MB.
- Revalidação dos hashes após a síntese; alteração invalida e descarta o resultado.
- Escrita temporária no diretório de destino e publicação atômica sem sobrescrita, inclusive se outro processo criar o destino durante a síntese.
- Resultado declara `rights_status=NOT_VERIFIED` e `human_review_status=NOT_REVIEWED`.

## Limites e próximo passo

Este módulo é a camada de execução local, não a integração completa da CLI Voice Lab. A próxima etapa deve conectar o resultado a um perfil versionado, persistir o hash do modelo/configuração no registro de auditoria, invalidar score e seleção quando qualquer identidade ou configuração mudar, e exigir evidência humana de licença antes de seleção para produção. Não incluir modelos ONNX, WAVs ou evidências privadas no Git.

## Testes

A suíte adicionada cobre identidade do modelo, metadados inválidos, síntese válida, mutação do modelo durante execução, timeout, limpeza de saída parcial e proteção contra sobrescrita.
