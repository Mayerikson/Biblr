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
| 4 | **Aprender.** Ler `resultados` da ficha e comparar tema sugerido com tema escolhido por gosto | Usa os números reais do MVP13. Com menos de 12 vídeos, mostra "ainda não dá para concluir" |

**Pode ir sozinho:** 1 a 3. A 4 usa fichas de exemplo no teste e só fecha com vídeo publicado.

## Fora daqui

Escrever roteiro, mexer no motor, publicar, traduzir vídeo, calcular métrica com dado público do YouTube (a política proíbe) e copiar vídeo de concorrente.

## Procurar antes de criar

- Biblr: `scripts/market_signals.py`, `scripts/theme_opportunities.py`, `scripts/acervo_livre.py`, `vbp/editorial_opportunity.py`, `vbp/market_opportunities.py`, `config/mercados/`.
- AVP: `docs/ideias/ESTUDIO-ESTILOS-E-CANAIS.md`, `docs/ideias/2026-12-30-lote-conversa-founder.md`, `docs/ideias/2026-12-22-eastern-market-intelligence.md`, `docs/ideias/I16-POS-JOGO-MERCADOS.md`.
- Internet: se a API do Google Trends já abriu; APIs de busca da Coreia, com custo e cadastro; outros acervos gratuitos com licença comercial.

**Parar se:** as sugestões não superarem a escolha do Founder depois de 12 vídeos comparáveis.
