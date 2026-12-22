## 2026-12-22 - PR 221: fechamento tecnico local

Rigging hierarquico integrado ao renderer oficial. Benchmark Full HD: 33.725s para 4.863s, ganho de 6.93x, reducao de 85.58 por cento e pixels decodificados identicos. Protecoes operacionais validadas. Regressao inicial: 1554 PASS, 2 FAIL e 183 subtestes PASS. Corrigido isolamento dos testes OpenRouter e autoridade de voz, sem alterar seguranca de producao. Regressao direcionada final: 108 PASS em 20.84s; modulos corrigidos: 23 PASS em 8.69s. CI geral e merge pendentes. Homologacao artistica NOT_ASSESSED. WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

# MVP2 - Character Rigging

- Baseline: e81bd13, PR #220 merged.
- Branch: feat/m2-character-rigging.
- Auditoria inicial: nenhuma implementacao anterior de rigging encontrada em vbp/tests.
- Reuso da interpolacao e composicao existentes.
- Hierarquia de articulacoes, transformacoes relativas e pivos personalizados implementados.
- 64 testes locais PASS em 3.88 segundos.
- Piloto corporal e integracao operacional pendentes de validacao.
- R$0, WIP=1, MVP1 preservado, tema comercial indefinido.
- Sem novas dependencias.

## Piloto tecnico de articulacao

- Dez partes corporais sinteticas, hierarquia e pivos.
- H264, 320x360, 25 FPS, 100 frames, 4 segundos.
- Render: 2.333 segundos; 49405 bytes.
- SHA256: e07e4b487a3f8a776b04f167f645ea8e159cf2bcf5515f4e4d3415f032a12bc4.
- FFprobe PASS.
- Validacao ampliada: 71 testes PASS em 4.17 segundos.
- PR #221 draft; commit inicial cab9b15.
- Homologacao artistica NOT_ASSESSED.
- Integracao ao renderer oficial pendente.

## Otimizacao Full HD

- Composicao por regiao transformada, com recorte e margem bicubica.
- Dez partes articuladas, 1920x1080, FFV1 BGRA, 100 frames, 25 FPS, 4 segundos.
- Baseline: 33.725 segundos, 2.97 FPS.
- Otimizado: 4.863 segundos, 20.56 FPS.
- Ganho: 6.93x; reducao de tempo: 85.58 por cento.
- Ambos os arquivos: 2251186 bytes.
- SHA256 baseline: f9bc248ab017df2d66a472afb2d3cd7e878aa901a1fdad91ec412cdd9604542b.
- SHA256 otimizado: daff0537a2d961a87b1c7bcc4ac87126f03ea5e29c3ebd3fd957586f396e6e1f.
- SHA256 RGBA decodificado identico: 6aa1445f9b82b0143ae30a2821990b805e2dcfb273b3f3e54228a521b70188e8.
- Equivalencia exata dos pixels no benchmark.
- 81 testes PASS em 6.09 segundos.
- Integracao oficial, oclusao, audio de teste, legendas e cache validados.
- Sem novas dependencias e sem custo externo.
- Protecoes operacionais adicionais em validacao.

## Isolamento dos testes

- Regressao geral inicial: 1554 PASS, 2 FAIL, 183 subtestes PASS em 1134.38 segundos.
- Falhas em testes preexistentes de OpenRouter e autoridade de voz, sem alteracoes nos respectivos modulos de producao nesta PR.
- OpenRouter: isolamento do carregamento dotenv e da credencial durante o teste.
- Autoridade de voz: isolamento das quatro variaveis de configuracao do adaptador Cloudflare.
- Nenhuma alteracao nas regras de autorizacao, custos ou seguranca de producao.
- Aprendizado transversal AVP: testes devem ser independentes de credenciais reais e impedir consultas externas involuntarias.
- Nova regressao geral via CI pendente.
