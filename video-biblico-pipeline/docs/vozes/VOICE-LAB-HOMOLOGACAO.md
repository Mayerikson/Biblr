# Homologação do Charon no Voice Lab

Base: `main` em `6d37130`, que contém as proteções do PR #77. Esta entrega verifica a referência em leitura e permite a seleção explícita de Charon. A auditoria final integra o orçamento cumulativo de `b86c54a` no SQLite do workspace, sem alterar o checkout original desse trabalho.

## Situação da evidência original

O proprietário informou que o original Windows e a cópia do checkout limpo compartilham o SHA-256 `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`. Esse é o digest esperado no verificador. A busca nesta instância incluiu `/workspace`, checkouts anteriores, anexos, compartilhamentos, `/tmp`, `/mnt`, `/media`, `/home`, `/opt` e `/srv`. Nenhum dos 221 WAVs verificados correspondeu ao digest. As fichas Charon localizadas nas áreas temporárias pertenciam a testes. Nenhum WAV, ficha ou arquivo de configuração local foi regravado.

| Verificação | Resultado |
| --- | --- |
| Abrir fichas JSON/YAML e `referencia.txt` originais | NOT_RUN — originais indisponíveis no Cloud |
| Confirmar SHA-256 e PCM24, mono, 48 kHz, cerca de 18,74 s do original | NOT_RUN — nenhum WAV correspondente acessível |
| Conferir procedência e comparar amostras e arquivos de mastering | NOT_RUN — originais indisponíveis |
| Executar em Windows nativo | NOT_RUN — Cloud Linux, sem montagem do workspace original |
| Validar identidade, hash, WAV ausente ou corrompido, codificação, compatibilidade entre fichas e caminho | PASS em fixtures descartáveis no Linux |
| Validar opt-in, gates de direitos e aceite, e bloqueio de transporte | PASS em fixtures, com rede bloqueada |
| Direitos, consentimento e autorização da referência original | PENDENTES — exigem evidência e decisão humana independentes |

## Execução somente leitura no Windows

Use Python 3.12 ou superior para leitura de WAV PCM extensível. Em PowerShell, a partir de `video-biblico-pipeline`, execute o comando abaixo com a biblioteca original. O comando não inicializa o catálogo, não carrega `.env`, não usa provedor, não toca nos arquivos e imprime somente resultados e hashes.

```powershell
python -B scripts/vbp.py voice inspect-charon --library 'C:\Biblr\workspace\voices'
```

A biblioteca deve conter o diretório `m-documentario-charon` com `ficha.json`, `ficha.yaml`, `referencia.wav` e `referencia.txt`. O verificador aceita UTF-8 com ou sem BOM. No Voice Lab, a ficha com extensão YAML é gravada no subconjunto JSON do YAML. Um arquivo fora desse formato deve ser examinado separadamente no local, com o original preservado. Para uma ficha legada sem selo, o resultado `selection_seal: NOT_RUN` permite registrar a integridade do WAV; a preparação para produção continua bloqueada.

Registre versão do Windows e Python, hashes de entrada e saída, formato e duração. Compare em leitura amostras e master original, se disponíveis. A inspeção técnica não concede autorização de produção, nem confirma tratamento de dados, direitos, consentimento ou auditoria.

## Seleção explícita

Use `config/pipeline.charon.example.toml` para uma configuração isolada. Em instalações existentes, mescle apenas as duas chaves de `[narracao]` nele indicadas ao TOML local, preservando a configuração do workspace e os limites atuais. A configuração efetiva requer provedor Gemini, modelo registrado `gemini-3.8-flash-tts` e voz `Charon`. Confira o vínculo da ficha recuperada antes de qualquer alteração. O template geral mantém Kore e o perfil independente `m-documentario-45`. Um vínculo efetivo incorreto no perfil Charon bloqueia a preparação.

O aceite de tratamento de dados, os direitos e o consentimento, a auditoria auditiva, a integridade da referência e a liberação de síntese continuam controles separados. O transporte remoto permanece bloqueado. Nenhum consumo externo foi realizado. A disponibilidade do modelo e do Free Tier não foi medida.

`independent: false`

## Testes executados

- 48 testes focados de Charon, integridade, direitos e integração passaram.
- 398 testes da suíte completa passaram. As duas execuções usaram o bloqueio de sockets no kernel e nenhuma credencial real.
- `git diff --check` e comparação dos caminhos editoriais DSS001 com a base passaram.

## Evidência Windows recebida na auditoria final

O proprietário confirmou o PASS do inspetor para a referência original. O selo legado continua NOT_RUN. A seleção Charon exige agora fonte explícita no próprio `referencia.wav` e auditoria auditiva vinculada ao SHA-256 desse WAV. O fluxo preserva o WAV e a transcrição, e deixa os direitos pendentes. Consulte a [matriz de auditoria e o inventário](VOICE-LAB-AUDITORIA-FINAL.md).
