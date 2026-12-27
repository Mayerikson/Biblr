# M4-03 · Lote 5 — integridade técnica de Wan004

26/12/2026 · FD-017 · BIBLR-MVP4-GENERATIVE-001 · base 96dfc10a após #381. AVP 17bb7f327abdb05295e582b5c9c54fdf0f5bca88 (#104). IN-SCOPE, WIP 1, R$0. Continuidade e adaptação pública autorizadas pelo Founder, saldo confirmado anteriormente na janela original; consumo exato UNKNOWN. Preservar prazo e teto cumulativo.

## Recuperação de conhecimento

Consultados [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) e [Biblr #382](https://github.com/Mayerikson/Biblr/pull/382) (documental em revisão nesta sessão). D08 — ADAPT: validade técnica não garante ação do sujeito. Contraprova Wan004 histórica, 3/3 técnicos e 0/3 de aceite integral do movimento. E21 — HOLD: hipóteses de composição, câmera e prompts serão examinadas nos marcos experimentais autorizados. Nenhum novo serviço ou promoção automática de ideias. O registro central permanece fonte de verdade.

Wan004 tem clipes silenciosos independentes por seed. O comparador de mídia do lote 3 exige áudio e pares confiáveis de origem/saída; não o usar para aceitar Wan004. O lote 4 não mede movimento semântico do sujeito. Preservar também vbp/multimodal/benchmark_evidence.py, que trata de comparação de evidências revisadas entre métodos.

## Origem e decisão

[Inventário](M4-01-INVENTORY.json) · OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4. Adaptação isolada, novos caminhos sem colisão.

| Fonte | Blob | Decisão |
|---|---|---|
| labs/quality/audiovisual_quality/validar004_v2.py | 25b194e709e5f38df0e5d70fdcde78c891924a0e | ADAPT parcial — [validador](../../labs/mvp4/quality/wan004_evidence.py) |
| labs/quality/audiovisual_quality/teste004.py | eb784a8268bdc43b27c9ada22f751118956e286e | ADAPT parcial — [testes](../../tests/test_mvp4_wan004_evidence.py) |
| labs/quality/verificar.py | dd347aca24dbb4077ac3fc2a6b00b2882a928abf | REFERENCE — aproveitar descoberta de testes existente; outros três scripts permanecem para revisão individual |

## Contrato

Recebe relatório JSON já interpretado e diretório local estável e confiável, com três nomes fixos wan-benchmark-004-{seed}.mp4 (22, 23, 24). Verifica declaração de baseline 003, execução, tempos positivos e coerentes, seeds, IDs, cache, tamanho, SHA-256 do arquivo, formato exato (H.264, 832×480, 65 quadros, 24 fps, uma única stream de vídeo e duração a menos de 1 ms do alvo), decodificação integral e hashes decodificados distintos, vinculados ao relatório. Reconfere bytes após inspeção. Recusa links simbólicos, caminhos externos por nome e entradas inconsistentes. FFmpeg/FFprobe local com timeout de 120 s, entrada MOV/MP4 e protocolos file/pipe. Somente arquivos locais confiáveis, sem garantia de defesa contra mídia maliciosa ou alterações concorrentes. Sem subprocesso de renderização no validador, sem ativação, rede ou geração. Não importa pesos nem notebook.

A saída é técnica e específica deste benchmark. Não prova origem legítima da declaração, tempo efetivamente medido, residência de pesos, continuidade, direção do barco, estabilidade da câmera, direitos ou qualidade artística. motion_status NOT_ASSESSED e publication_eligible falso. Não calcular ganho de velocidade versus histórico sem equivalência de condições. Não promover G0/G1.

## Evidência

- PASS local Python 3.12.16 e FFmpeg 7.1.6 — python3 -m unittest discover -s tests -v na área isolada: 29 testes dos cinco lotes, sete novos. Inclui três clipes estáticos de cores sintéticas em CPU, somente temporários, sem áudio ou modelo. Tempos de inferência do fixture são fictícios. Testes cobrem formato incorreto, manifesto, cache, hashes incorretos e conteúdo decodificado duplicado.
- PASS comparação direta com main e media do validador OI original nos três clipes sintéticos, igualdade dos hashes decodificados e aceite técnico em ambos. Sem inferência sobre outras mídias.
- BLOCKED local — python3 -m pytest -q sem pytest instalado. Conferir CI do head. NOT_RUN revalidação dos três MP4 reais, pois não localizados nos arquivos salvos desta sessão, ainda que #382 registre recuperação histórica em outra sessão. NOT_RUN revisão artística, novo Benchmark005, GPU, geração ou integração de runtime. independent: false.

Neste lote dois candidatos parcialmente adaptados e um reclassificado como referência de processo. 25 dos 35 candidatos ADAPT originais ainda não abordados; adaptações parciais anteriores e exclusões permanecem por revisar antes de G0. Preservar inventário histórico. Sem arquivar OI. Reversão por descarte ou revert do PR.

Próxima ação única — Founder revisar o lote após CI e decidir sobre integração. Revalidar FD-017, saldo, prazo, main, CI e PR #382 na retomada; reconciliar a próxima revisão de candidatos e evidências sem iniciar M4-05.
