# M4-03 · Lote 2 — referências de personagens

26/12/2026 · BIBLR-MVP4-GENERATIVE-001 · FD-017 · base 4cd76cac após #378. Founder confirmou direitos de adaptação pública do código OI e saldo na janela original. R$0, WIP 1. [Inventário preservado](M4-01-INVENTORY.json) e [roadmap](M4-02-ROADMAP-v1.2.md).

Origem OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4 em modeljutsu-lab. Destinos novos, isolados e sem colisão.

| Fonte | Blob | Adaptação |
|---|---|---|
| characters.py | f0bde68e3b8a664dc83378f11f6e8d71a11f2fb5 | [Validação local](../../labs/mvp4/oi/characters.py) |
| test_components.py | d841612ca0aad9b0f6053ee6faf06b20ebbbd6ed | [Casos de registro e consentimento](../../tests/test_mvp4_oi_characters.py), sem testes de prompts |

## Contrato e limites

check_characters recebe a pasta estável de um episódio confiável e lista já interpretada com 1–4 registros. Cada registro exige id único, image como nome simples, authorized literalmente verdadeiro, asset_id e sha256 previamente fixados. Não preencher automaticamente os campos ausentes de manifestos antigos.

A função consulta o registro existente em vbp/asset_registry.py, exige vínculo entre nome, tipo, ID, hash, direitos, licença e evidência e verifica o registro inteiro. Um defeito em outro ativo também impede a validação. A saída characters preserva id, image e sha256. O resultado mantém publication_eligible falso e artistic_status NOT_ASSESSED.

Uma declaração não comprova consentimento ou validade jurídica. Não há decodificação de imagem, verificação de identidade, versão de figurino ou aceite artístico. Manter a revisão humana e a validação de vbp/character_assets.py antes de qualquer uso futuro. Sem conexão ao runtime, rede, GPU ou imagens pessoais.

## Evidência e retomada

- PASS local Python 3.12.16 — python3 -m unittest discover -s tests -v em área isolada com os dois lotes e o registro da base. 11 testes, sendo 6 novos. Cobrem limites, duplicação, autorização, vínculo, alteração de bytes, link simbólico e direitos.
- PASS comparação direta com load_characters do OI para quatro listas sintéticas de 1 a 4 IDs com o mesmo arquivo fictício. Igualdade dos campos de saída, sem equivalência geral de entradas.
- BLOCKED local — python3 -m pytest -q sem pytest instalado. Conferir CI do PR. NOT_RUN geração, integração audiovisual e validação com pessoas reais. independent: false.

31 candidatos ADAPT ainda não abordados. Restam partes excluídas dos lotes, incluindo detector e prompts. G0 pendente. MVP1–3 preservados. Reversão por descarte ou revert do PR. Não arquivar OI.

Próxima ação única — Founder revisar este lote após CI e decidir sobre integração. Na retomada, verificar saldo e prazo FD-017, main, CI e decisão do PR.
