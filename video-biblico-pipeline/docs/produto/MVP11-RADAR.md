# MVP11: radar de temas

**Pergunta que responde:** qual vídeo fazer agora, em qual idioma e por quê?

**Já existe:** o [radar](../temas-e-fontes/RADAR.md) roda toda segunda, compara 12 países e sugere três temas seguros e uma aposta. Não refazer.

## O que o Founder espera ver

Uma página com poucos temas, o motivo de cada um e a prova. Ele escolhe um e o tema chega pronto ao motor.

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Escolher e passar adiante.** O Founder informa o número da sugestão, ou digita um tema dele, e sai o `tema.json` com o texto exato para o formulário do motor | O tema escolhido entra no motor sem reescrever nada. Testado com coruja |
| 2 | **Conferir tema digitado.** Dizer se há filmagem livre, procura e risco, antes de gastar horas de motor | Responde sobre "obsidiana do Minecraft na vida real" e "céu vermelho" com número de filmagens e endereço |
| 3 | **Mais assuntos.** Uma lista nova por vez, começando por natureza e ciência | A lista nova traz pelo menos três temas com filmagem suficiente |
| 4 | **Aprender.** Ler `resultados` da ficha e comparar tema sugerido com tema escolhido por gosto. Procurar antes: Biblr PR #206, fechada sem merge, seção 12, sobre CTR, retenção e experimentos | Usa os números reais do MVP13. Com menos de 12 vídeos, mostra "ainda não dá para concluir" |

**Escopo ampliado pelo Founder em 31/12/2026:** nenhum tema entra no calendário sem duas fontes ou um caminho em 3D ou desenho. O mapa, as fontes pagas e o histórico ficam em [fontes por tema](FONTES-POR-TEMA.md); a tarefa 2 atualiza esse histórico.

**Pode ir sozinho:** 1 a 3. A 4 usa fichas de exemplo no teste e só fecha com vídeo publicado.

### Fechamento da tarefa 1, 31/12/2026

Falta o aceite do Founder. No reconhecimento, ICS e PIA não foram conferidos. Como usar: [Passar um tema ao motor](../temas-e-fontes/RADAR.md#passar-um-tema-ao-motor).

- **Resultado:** a frase da coruja saiu do `tema.json` (execução 52881320524) e entrou na prévia do motor sem edição (52881512619).
- **Qualidade:** sem nota. Pior defeito: o Founder ainda copia e cola a frase.
- **Aprendemos:** o número da sugestão só vale junto com o da execução; a posição muda entre rodadas.
- **Não funcionou:** o YouTube parou por limite de pedidos em todas as rodadas; não contar com essa página.
- **Uso da IA:** NÃO MEDIDO na construção. O radar não usa IA; a prévia usou só modelo aberto no GitHub, 13,5 min.
- **Serve para:** MVP7, que recebe o tema, e MVP13, que pode ligar o resultado à origem do tema.
- **Próximo passo:** o Founder faz o merge e testa o botão na `main`.

## Fora daqui

Escrever roteiro, mexer no motor, publicar, traduzir vídeo, calcular métrica com dado público do YouTube (a política proíbe) e copiar vídeo de concorrente.

## Procurar antes de criar

- Biblr: `scripts/market_signals.py`, `scripts/theme_opportunities.py`, `scripts/acervo_livre.py`, `vbp/editorial_opportunity.py`, `vbp/market_opportunities.py`, `config/mercados/`.
- AVP: `docs/ideias/ESTUDIO-ESTILOS-E-CANAIS.md`, `docs/ideias/2026-12-30-lote-conversa-founder.md`, `docs/ideias/2026-12-22-eastern-market-intelligence.md`, `docs/ideias/I16-POS-JOGO-MERCADOS.md`.
- Internet: se a API do Google Trends já abriu; APIs de busca da Coreia, com custo e cadastro; outros acervos gratuitos com licença comercial.

**Parar se:** as sugestões não superarem a escolha do Founder depois de 12 vídeos comparáveis.
