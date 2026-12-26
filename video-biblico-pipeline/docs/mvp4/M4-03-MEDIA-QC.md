# M4-03 · Lote 3 — comparação técnica de mídia

26/12/2026 · FD-017 · BIBLR-MVP4-GENERATIVE-001 · base ac3589eb após #379. Direitos de adaptação pública do código e saldo confirmados pelo Founder na janela original. WIP 1, R$0.

[Inventário M4-01](M4-01-INVENTORY.json) · OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4, modeljutsu-lab/media_qc.py, blob b0256ce8f6305a7381d28a9e2acd4b75c40d1200. Adaptação parcial de evaluate para [laboratório](../../labs/mvp4/oi/media_qc.py) com [testes](../../tests/test_mvp4_oi_media_qc.py). Destinos novos sem colisão.

## Uso e limites

Fornecer dois relatórios confiáveis de vbp.media.probe_video já obtidos, origem e saída. O laboratório não abre mídia, executa processos ou grava arquivos. Se o probe falhar, interromper a comparação. Entradas inválidas geram ValueError. Metadados de streams insuficientes reprovam a comparação. A presença exige codec declarado e dimensões positivas no vídeo. O limite inclusivo padrão de 150 ms vem do OI e se aplica à diferença absoluta entre durações de contêiner arredondadas ao milissegundo. Há perda de precisão perto do limite.

Mesmo com technical_pass verdadeiro, exigir revisão humana. Não mede sincronismo, identidade, continuidade, inteligibilidade, qualidade artística ou direitos. Não substitui vbp.audiovisual_quality nem aprova G1. Excluídos restauração de áudio, CLI e probe duplicado. Sem alteração de runtime ou ativação.

## Evidência e retomada

- PASS local — python3 -m unittest discover -s tests em área isolada, 16 testes dos três lotes, cinco novos. Inclui 150 e 151 ms, tolerância zero, inversão, metadados inválidos e contrato com a função probe_video extraída da base e subprocesso simulado. O módulo completo fica para CI.
- PASS nos três indicadores de checks em quatro comparações sintéticas contra evaluate original com probe simulado. Origem 1 s e saídas 1, 1,1, 1,151 e 1,3 s. Sem alegação de equivalência para mídia real.
- BLOCKED local — python3 -m pytest -q sem pytest instalado. Verificar CI no head do PR. NOT_RUN mídia real, render, GPU, avaliação humana e restauração. independent: false.

30 candidatos ADAPT ainda não abordados, além das partes excluídas dos três lotes. G0 pendente. Não arquivar OI. Reversão por descarte ou revert do PR.

Próxima ação única — Founder revisar o lote após CI e decidir sobre integração. Para retomar, confirmar FD-017, saldo e prazo, main, CI e decisão do PR.
