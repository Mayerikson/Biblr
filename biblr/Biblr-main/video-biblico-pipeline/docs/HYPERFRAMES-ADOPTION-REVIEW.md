# Avaliação do material Meu Estilo / HyperFrames

## O que o anexo contém

O PDF descreve um pacote `Meu Estilo` para Claude Code e `hyperframes-student-kit`.
O procedimento orienta executar primeiro um diagnóstico, depois o instalador,
acompanhar `meu-estilo-instalacao.log` até `PRONTO!` e reiniciar o Claude Code
para usar `/meu-estilo`.

## Compatibilidade com Biblr

O Biblr atual renderiza o pipeline com Python/FFmpeg e mantém o storyboard,
narração, legendas e publicação sob controle determinístico. O material anexado
não contém o código-fonte do HyperFrames nem demonstra integração pronta com o
Biblr. Portanto, HyperFrames fica como alternativa experimental de renderização,
não como substituição automática.

## Gate antes de qualquer instalação

1. Obter o ZIP original e sua origem oficial.
2. Inspecionar scripts PowerShell/Shell e dependências antes de executar.
3. Conferir hashes e permissões solicitadas.
4. Rodar diagnóstico em máquina/ambiente descartável.
5. Não aceitar automaticamente "Permitir sempre"; revisar cada permissão.
6. Guardar log e resultado do diagnóstico.
7. Fazer render comparativo com o FFmpeg atual (tempo, qualidade, sincronismo,
   fontes, legendas, estabilidade e custo).
8. Só adotar se passar nos mesmos testes de regressão do render atual.

Nenhum instalador foi executado e nenhum componente HyperFrames foi adicionado
ao runtime do Biblr nesta revisão.


## Estado após Biblr 0.3.0

O Biblr agora possui um Engine Registry (`vbp.renderers`, API 1). HyperFrames poderá ser fornecido como pacote externo, mas continua não instalado e não autorizado por padrão. O plugin precisará implementar `validate`, `estimate`, `render` e `probe`, ser incluído na allowlist local e passar pelos testes comuns de MP4, duração, áudio, legendas, resolução, tempo e consumo de recursos. A implementação não altera o renderer padrão.
