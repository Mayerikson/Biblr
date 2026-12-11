# DSS001 — Auditoria técnica por segunda IA em sessão isolada

Avalie o candidato congelado `74024e47937d50356c08aac97bcd25dce65e0905` na ref `docs/dss001-cenas-12-16`. Pai imediato `573d5a41187cfd9547c1f2340aa898cb37d66e46`. Base do diff acumulado `6f1f99bafe4360a72c1539a51220241554c8e1f7`.

Identifique modelo, sessão, data, ferramentas, acesso a fontes e participação anterior. A separação operacional depende de uma sessão sem histórico de implementação. Classifique o trabalho como revisão técnica assistida por IA. Não a declare uma revisão humana.

## Evidências e execução

1. Confira SHA-256 externo do ZIP e manifesto interno. Em diretório descartável, execute:
   ```sh
   sha256sum -c SHA256SUMS.txt
   git clone -b docs/dss001-cenas-12-16 candidato.bundle candidato
   git -C candidato rev-parse HEAD HEAD^
   git -C candidato fsck --full
   git -C candidato diff --binary HEAD^ HEAD | cmp - evidencias/DSS001-CENAS12-16.diff
   git -C candidato diff --binary 6f1f99b HEAD | cmp - evidencias/DSS001-PR-CONTRA-BASE.diff
   git -C candidato diff --check 6f1f99b HEAD
   ```
2. Inspecione os dois diffs e o código existente que consome os campos alterados. Julgue compatibilidade, escopo, riscos de cache/aprovação, sincronização entre roteiro JSON, Markdown e storyboard e eventual mudança indevida de runtime. Distinga a alteração do último commit da sequência completa desde a base.
3. Confira as duas redações com o texto aprovado abaixo, os testemunhos e o alcance das fontes. Avalie se as variantes foram tratadas sem determinar qual leitura é original ou inferir intenção de copistas. Confira a identificação de 1QS, 1QpHab e 1QM na rastreabilidade. Os extratos incluídos são entradas para verificação, sem substituir cotejo próprio. Os hashes das fontes identificam os arquivos consultados na preparação; os corpora completos não estão incluídos. Separe o que verificou diretamente do que ficou inacessível, incluindo fichas do Israel Museum, edições impressas e direitos visuais.
4. Compare estruturas entre candidato e pai. Verifique IDs 1–27, os 25 registros fora de 12/16, campos não narrativos das duas cenas, referências, prompts, DEC-002 e CVI-19. Confirme hashes dos arquivos alterados a partir dos objetos correspondentes do Git.
5. Inspecione o JUnit fornecido como registro anterior. Em ambiente offline com Python, dependências do projeto e FFmpeg disponíveis, rode a partir de candidato/video-biblico-pipeline:
   ```sh
   python -m pytest -q tests/test_documentary*.py tests/test_storyboard*.py tests/test_cvi*.py tests/test_art_review.py --junitxml=/tmp/dss001-auditor.xml
   ```
   Registre o mecanismo de bloqueio de rede, versões, IDs coletados e resultado por caso. Compare o JUnit novo por classe, nome e estado com o fornecido. Não atribua à auditoria testes que apenas constam no JUnit de entrada.

## Entradas de controle: redações autorizadas

**Cena 12**

> Ao comparar o Grande Rolo de Isaías com o texto massorético, os pesquisadores encontram diferenças. Em Isaías 53, o rolo traz a palavra 'luz' numa passagem em que o texto massorético não a traz. No capítulo 2, parte de uma passagem do texto massorético não aparece no rolo. Cada diferença precisa ser analisada em seu contexto.

**Cena 16**

> A Regra da Comunidade descreve como um grupo organizava a vida coletiva. O Comentário de Habacuque interpreta passagens do profeta. Já o Rolo da Guerra descreve um confronto entre os Filhos da Luz e os Filhos das Trevas. Esses documentos dão uma ideia da diversidade de escritos preservados.

## Formato do parecer

Inclua SHA e pai auditados, identidade e participação anterior, comandos, localização dos achados, evidências próprias, limitações e PASS/FAIL/NOT_RUN por requisito. Anexe o JUnit da reexecução, se produzida. Responda com um veredito e seu escopo:

- **APPROVE** — toda verificação obrigatória no escopo declarado está sustentada por evidência, sem falha aberta nesse escopo.
- **CHANGES REQUIRED** — falha comprovada, com impacto e reprodução.
- **INCONCLUSIVE** — falta evidência necessária para concluir. Liste o que ficou NOT_RUN e por quê.

Trabalhe somente sobre cópia descartável. Não corrija o candidato, não modifique Charon, CVI-19 ou DSS001 e não faça push, merge, publicação, geração de mídia ou chamadas pagas. Parecer técnico não autoriza publicação nem produção.
