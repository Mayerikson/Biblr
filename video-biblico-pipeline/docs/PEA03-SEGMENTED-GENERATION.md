# PEA-03 — Geração segmentada de roteiros

## Objetivo

Reduzir a carga de cada solicitação ao LLM e permitir retomada de uma produção interrompida, sem remover a validação final nem a aprovação humana.

## Fluxo

1. **Plano narrativo:** cria entre `roteiro.secoes_min` e `roteiro.secoes_max` seções com objetivos distintos.
2. **Seções:** gera uma seção por chamada, enviando somente o objetivo atual e contexto resumido das duas seções anteriores.
3. **Metadados:** gera gancho, thumbnail, POV, CTA, conclusão e descrição a partir do texto produzido.
4. **Validação integral:** executa os checks existentes sobre o roteiro completo.
5. **Persistência:** só publica `roteiro.json` e `roteiro.md` como artefatos válidos depois de todos os checks passarem.

## Retomada

O progresso intermediário é salvo atomicamente em `roteiro.progresso.json`, com hash das entradas. Se uma execução for interrompida, seções concluídas não precisam ser geradas novamente. O checkpoint é removido após a gravação do roteiro final.

Se o episódio, o prompt editorial ou as configurações relevantes mudarem, o hash muda e o checkpoint antigo é ignorado.

## Compatibilidade e rollback

- A configuração `roteiro.geracao_segmentada` controla o fluxo.
- `true` (padrão): plano + seções + metadados em chamadas menores.
- `false`: retorna ao gerador legado de chamada única.
- Provedores continuam usando a mesma interface e a mesma cadeia de fallback.
- Orçamento, cache, observabilidade e gate humano permanecem ativos.

## Tipos de conteúdo

`roteiro.tipo_conteudo` aceita:

- `biblico` (padrão): mantém validação de referências bíblicas em cada seção.
- `documental`: exige que cada seção declare uma ou mais fontes exatamente como aparecem no campo `referencias` do episódio.

**Limite importante:** o modo `documental` verifica apenas se a seção aponta para uma fonte declarada pelo operador. Ele não prova que a fonte foi consultada nem que sustenta a afirmação. A integração automática entre Research Store, evidências e citações do roteiro é uma etapa posterior e continua necessária antes de tratar o conteúdo como historicamente verificado.

## Testes

A suíte cobre geração segmentada, validação de fontes declaradas, retomada de seções e compatibilidade com o pipeline existente.
