# CVI híbrido V1.2

## Procedência

A linha Windows foi documentada no PR #71 como regras v7 com resolver
`cvi-v1.1`. O pacote recuperado fornece o sucessor, regras de storyboard
`8` e resolver `cvi-v1.2`. O patch teve aplicação limpa sobre a main
`dea9f0e`, que já inclui os PRs #71 e #72. Os arquivos rastreados em
comum com o payload coincidiram byte a byte após normalização de CRLF.
A cópia Cloud v5 permanece uma linha local separada.

O manifesto enviado contém hashes dos arquivos-base do Windows e a
lista de payloads. O ZIP-base citado pelo manifesto não foi fornecido;
esses hashes não atestam os arquivos finais. O CRC do ZIP recebido foi
verificado, e o roteiro recuperado corresponde ao SHA-256 anotado no
PR #71. Workspace, logs, backups, configs locais, instaladores, manifestos
de staging, cópias duplicadas e arquivos ZIP ficam fora da integração.

## Contrato

O storyboard documental pontua evidências contextuais e registra
categoria, termos, pesos e margem por cena. O resolver aceita apenas
categorias conhecidas e números finitos no intervalo de confiança
[0, 1]. Uma alteração de categoria exige confiança de pelo menos 0,90,
margem de até 5 e descrição coerente. Propostas de conservação exigem
evidência de procedimento no texto. O CVI semântico é documental; o
storyboard bíblico preserva sua categoria ilustrativa e o enquadramento.

O LLM pode propor descrição e categoria. Roteiro, texto, fontes,
personagens, plano, movimento e seed permanecem sob controle local.
Descrições genéricas, copiadas, incompatíveis, repetidas em cenas
consecutivas ou associadas a IDs inválidos ou duplicados mantêm o
fallback determinístico. O sidecar informa evidências, decisões,
origem da descrição e razões de fallback. Respostas brutas do
storyboard ficam fora do cache do LLM. O storyboard persistido é
reutilizado pela chave de geração.

## Reconstrução e estabilidade

```bash
python scripts/vbp.py run --episode DSS001 --until STORYBOARD --rebuild-storyboard
```

O comando exige um episódio cadastrado com roteiro existente. Ele passa
somente pela etapa STORYBOARD e rejeita opções de mídia ou publicação.
Uma aprovação anterior registrada como APROVADO, vigente ou divergente,
bloqueia a reconstrução até o responsável solicitar revisão. A
reconstrução deixa o episódio aguardando aprovação. A configuração
do storyboard continua decidindo se o LLM é consultado; desative
`storyboard.usar_llm` para uma execução estritamente local.

Ctrl+C durante uma etapa registra CANCELLED no resumo, emite evento
append-only, interrompe o lote e devolve código 130 pela CLI. Ao
reinicializar o checklist após alteração dos artefatos, os estados,
evidências e aprovação do checklist antigo são invalidados.

## DSS001

O fixture de 19 cenas corresponde ao roteiro recuperado. A reconstrução
offline conferiu textos, categorias, campos estruturais, evidências e
prompts, preservou o SHA-256 do roteiro
`a96637d4afb7582b9ac5fe81848e0fc5a346e719cd86d665bf3721711af3a608`
e produziu fallbacks distintos para as cenas 1, 8, 10, 11 e 19. As
14 descrições anteriormente aceitas e as cinco rejeitadas são dados
históricos do relatório recuperado. A reconstrução nova usou apenas
as regras locais. O storyboard editorial versionado de 27 cenas tem
identidade própria. A revisão humana de composição e o estado de
direitos de Charon seguem pendentes.
