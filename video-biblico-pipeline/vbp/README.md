# Guia do código

| Parte | Arquivos | Situação |
|---|---|---|
| **Motor atual** | `motor/`: `texto`, `voz`, `cenas`, `elenco`, `firme`, `revisor`, `montagem` | É aqui que o MVP 7 trabalha. Comando: `scripts/mvp7_motor.py` |
| **Salmos desenhados** | `motor/salmos.py` | Congelado; funciona |
| **Ficha do vídeo** | `ficha.py` | Obrigatória em todo vídeo |
| **Estúdio, motor anterior** | `pipeline`, `script`, `storyboard`, `media`, `episode_report`, `approval`, `autopilot` | Funciona, mas a saída não se encaixa no motor atual |
| **Capa, títulos e publicação** | `thumbnail`, `packaging`, `compliance`, `publish` | Prontos para o Estúdio; falta ligar ao motor atual |
| **Temas e tendências** | `trend_intelligence`, `market_opportunities`, `*_observations`, `*_opportunities` | Sem coleta ligada; tarefa 8 |
| **Pesquisa com fontes** | `research_*`, `knowledge_*`, `ingestion`, `chunking` | Criada para o MVP 1 |
| **Vozes e autorizações** | `voice_*`, `cloudflare_authority`, `multimodal/` | Voz Charon e serviços externos; o motor atual não usa |
| **Áudio** | `audio_*`, `pcm_analysis` | Medições; úteis para o crítico |

Antes de criar um módulo, procure aqui. Regra completa: [ordem de execução](../docs/mvp7/ORDEM-DE-EXECUCAO.md).
