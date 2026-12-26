# M4-03 · Lote 1 — planejamento temporal offline

26/12/2026 · BIBLR-MVP4-GENERATIVE-001 · FD-017 · base Biblr 92c52503 após #377. Founder confirmou titularidade, adaptação pública e saldo na sessão. Teto original mantido, WIP 1, R$0. [Roadmap](M4-02-ROADMAP-v1.2.md) e [inventário histórico](M4-01-INVENTORY.json).

OI e833ecc36ae0ed3384c4a8ba6b4d36f42569c1b4 · caminhos sob modeljutsu-lab. Exceção de adaptação limitada neste lote a dois candidatos ADAPT. Sem sobrescrita de destinos.

| Fonte | Blob de origem | Destino relativo ao pipeline |
|---|---|---|
| scenes.py (somente plan) | eb11d7b8d601156a4c2203af4129d1c28f2e8dc7 | [laboratório](../../labs/mvp4/oi/scenes.py) |
| test_scenes.py | fcc7a4e38166ee9d0eba3edd05ee34e48fe45179 | [testes](../../tests/test_mvp4_oi_scenes.py) |

Testes em tests/ para descoberta na suíte existente. Sem detector, subprocesso, mídia, rede, dependência externa ou integração ao runtime. Entrada local de cortes finitos em segundos com precisão até microssegundos. Limites defensivos propostos de 100 mil cenas e 1 bilhão de segundos. Usar listas pequenas e confiáveis, pois a ordenação mantém os cortes em memória.

Para um intervalo, o menor número de cenas é o teto da duração dividida pelo máximo. Se esse número vezes o mínimo exceder a duração, nenhuma divisão serve. Preservar o primeiro corte que permita dividir ambos os lados. Não otimiza o número de cortes preservados. Distribuir o resto em microssegundos inteiros, com possível mudança de 1 µs frente ao arredondamento anterior. Rejeitar entradas inválidas e durações impossíveis.

## Evidência

- PASS local Python 3.12.16 — python3 -m unittest discover -s tests -v em diretório isolado, 5 testes. Oráculo de alcançabilidade em 5.500 combinações discretas sem cortes.
- PASS comparação direta da função original isolada com a adaptação para 25 s [4,12], 10 s [], 20 s [], 12 s [6] e 5 s [0,2,2,5] com limites padrão.
- Correção medida para 18 s, corte 7, limites 6–10 s. Antes 7 + 5,5 + 5,5. Agora 9 + 9. Sem equivalência alegada fora dos casos comparados.
- BLOCKED local — python3 -m pytest -q sem pytest instalado. Conferir CI no head do PR. NOT_RUN GPU, geração e integração audiovisual. independent: false.

G0 pendente. Restam 33 candidatos ADAPT fora deste lote e o detector da fonte foi excluído. Sem alteração em MVP1–3. Rollback por descarte ou revert do PR. Não arquivar OI.

Próxima ação única — Founder revisar este lote após CI e decidir sobre integração. Para retomar, revalidar FD-017, saldo, prazo, main e decisão deste PR antes de selecionar outro lote.
