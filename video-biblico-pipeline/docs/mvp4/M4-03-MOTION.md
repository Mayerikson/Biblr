# M4-03 · Lote 4 — diagnóstico temporal e movimento global

26/12/2026 · FD-017 · BIBLR-MVP4-GENERATIVE-001 · base 62b6dfa7 após #380. Founder confirmou direitos de adaptação pública do código e saldo da janela original. WIP 1, R$0.

[Inventário M4-01](M4-01-INVENTORY.json) · OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4. Adaptação parcial sem colisão para [laboratório](../../labs/mvp4/quality/motion_summary.py) e [testes](../../tests/test_mvp4_motion_summary.py).

- labs/quality/audiovisual_quality/motion.py · blob d9a754744da5a4f2af981b19193c3db1a72f0f92
- labs/quality/audiovisual_quality/temporal.py · blob 4b0e3a055cbaa2e1efbf4707d959df4733169b01

## Contrato

summarize(temporal, motion) recebe os dois relatórios completos já interpretados, incluindo data. Exige SHA-256 declarado igual, contagem de quadros compatível e cobertura coerente. Não recalcula o hash da mídia. Entradas confiáveis em escala de 8 bits. Limites defensivos de 10⁶ fps, 10¹² para variância e ±10⁹ px por componente.

Pares numerados a partir de 1. MAD é a média das diferenças absolutas entre quadros consecutivos. Repetição corresponde a zero, quase estático a MAD abaixo de 0,5 e salto a MAD acima do maior entre 12 e cinco vezes a mediana. São sinais para inspeção, inclusive em cortes intencionais. O deslocamento mediano usa a norma dos vetores globais disponíveis. Sem vetores retorna None. Registrar as lacunas em missing_pairs.

Sem leitura de vídeo, extração OpenCV, máscara vermelha ou novos pacotes. Não atribuir movimento ao sujeito nem inferir continuidade narrativa. Preservar vbp/continuity_audit.py e revisão audiovisual humana. Wan004 permanece com 0/3 em movimento integral. Nenhuma alteração do runtime.

## Evidência e retomada

- PASS local em área isolada — python3 -m unittest discover -s tests, 22 testes dos quatro lotes, seis novos. O contrato de mídia anterior usa a função extraída da base e probe simulado.
- PASS comparação dos seis campos de resumo temporal original em 500 sequências sintéticas. Python random.Random(42), choices em [0, 0.49, 0.5, 1, 4, 12, 20, 21, 255], tamanho 1 + i % 64 para i de 0 a 499. math.isclose na média, igualdade nos demais. Sem equivalência alegada para extração de vetores.
- BLOCKED local — python3 -m pytest -q sem pytest instalado. Conferir CI do PR. NOT_RUN mídia real, GPU, geração e revisão artística. independent: false.

28 candidatos ADAPT ainda não abordados e partes excluídas dos lotes anteriores. G0 pendente. Não arquivar OI. Reversão por descarte ou revert do PR.

Próxima ação única — Founder revisar o lote após CI e decidir sobre integração. Revalidar FD-017, saldo, prazo, main e CI ao retomar.
