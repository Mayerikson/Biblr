# De onde vem a imagem, e o que fazer quando uma fonte cai

Conferido em 30/12/2026. Motivo: o Pexels parou de dar chaves novas e travou o teste do Antares.

**Regra:** nenhum vídeo depende de uma fonte só. Se uma cair, o motor passa para o degrau seguinte, sem trabalho manual. Se nenhum servir, para e avisa.

## A escada

| Degrau | Fonte | Chave | Situação |
| --- | --- | --- | --- |
| 1 | Wikimedia Commons e NASA (vídeo e foto) | Não | **Em uso** no motor |
| 2 | iNaturalist e Openverse (foto) | Não | **Em uso** no motor |
| 3 | Desenho gerado com FLUX.2 klein 4B | Não | **Em uso**, só no trecho sem cena real |
| 4 | Cena 3D feita por código | Não | Usada no teste do Antares, fora do motor |
| 5 | Pixabay | Sim, grátis | Reserva. Buscador ensaiado com respostas simuladas; busca real pendente, porque o Founder ainda não conseguiu a chave |
| 6 | Coverr | Sim, grátis | Reserva. 50 pedidos por hora. O plano grátis exige o crédito "Videos by Coverr" na descrição. [Licença](https://coverr.co/license) permite vídeo monetizado e proíbe registrar o material no Content ID |
| 7 | Vídeo gerado por IA aberta (Wan 2.2, LTX) | Não | **Já testado e não aprovado**, ver abaixo |
| 8 | Banco pago ou IA paga | Sim | Só com autorização do Founder |

Fora da automação: Mixkit (proíbe robô) e Pexels (não emite chave nova).

## Auditoria transversal de 31/12/2026

Pedido do Founder: a falta de filmagem é o maior gargalo, e o motor não pode depender de um fornecedor. Buscamos nos arquivos da `main` do Biblr e do AVP, nos outros ramos (no Biblr, só o código) e nas PRs do Biblr; depois, fora.

**Dentro de casa:** no motor, só Wikimedia e NASA entregam **vídeo**; iNaturalist e Openverse são usados só para foto. Não achamos código de Pixabay, Coverr ou Internet Archive na `main` nem nos ramos.

| Fonte de vídeo | Chave | O que foi visto | Limite e regra |
| --- | --- | --- | --- |
| Pixabay | Sim, grátis; o Founder já tem | Busca ainda não testada | [100 pedidos por minuto](https://pixabay.com/api/docs/), guardar a resposta por 24 h, proibido baixar em massa ou mandar muitas buscas automáticas. Uso comercial permitido e crédito opcional, segundo resumo de busca dos termos; a página da licença não abriu aqui |
| Internet Archive, só a coleção vinda do Flickr (`identifier:Flickr-*`) | Não | Busca real: 4.928 vídeos marcados CC BY ou domínio público; 4 com "owl" no título; também leão-marinho, urso e polvo. Qualidade não olhada | Conferir a licença item a item |
| Internet Archive, resto | Não | **Não usar.** A busca trouxe desenho da Disney marcado como domínio público | Quem envia escolhe a licença, sem conferência |
| Coverr | Sim, grátis | Poucas corujas, cerca de 2 segundo resumo de busca | [50 pedidos por hora](https://api.coverr.co/docs/start/); crédito "Videos by Coverr" no plano grátis |
| USFWS, governo dos EUA | Não | Páginas de [aves](https://www.fws.gov/NCTC-american-bird-b-rolls) e [animais](https://www.fws.gov/NCTC-wildlife-b-rolls): nenhuma coruja no texto. Sem API achada | Pede crédito |
| Pexels | Fechado | [Não emite chave nova](https://www.pexels.com/api/) | Rever de tempos em tempos |
| Storyblocks | Paga | API só no plano de empresa, segundo sites de terceiros | O plano comum não automatiza |

**Projetos abertos para reaproveitar a ideia:** [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (MIT) busca em Pexels, Pixabay e Coverr; [footage-scout](https://github.com/W-jiesen/footage-scout) (MIT) junta Pixabay e Internet Archive e guarda a licença de cada clipe. Nenhum foi instalado ou testado.

**Regra nova:** buscar em todas as fontes ligadas, avisar qual caiu e seguir com as outras. O vídeo aprovado guarda os arquivos que usou, com página e licença, fora do repositório público.

## O que já foi feito e não deve ser refeito

- **LTX 2B e Wan 2.2 5B no Colab grátis:** funcionaram tecnicamente e nenhum foi aprovado na qualidade. O Wan levou cerca de 8 minutos por execução e perdeu objetos no meio da cena. Ver [MVP2-BENCHMARK-FIRST](../../../docs/ideias/MVP2-BENCHMARK-FIRST-2026-12-23.md) e as PRs #316 e #338 (#338 fechada sem merge).
- **Opções pagas:** critérios e candidatos em [MVP2-PREMIUM-COMPLEMENTARY-PROVIDERS](../../../docs/ideias/MVP2-PREMIUM-COMPLEMENTARY-PROVIDERS.md).
- **Quantos vídeos livres um tema tem:** `scripts/acervo_livre.py` conta antes de escolher o tema.

## Quando pagar

Só se, em três vídeos seguidos, a imagem for o motivo principal de nota menor que 4 e os degraus 1 a 6 já tiverem sido tentados.

- **Primeiro candidato:** Storyblocks, download ilimitado, cerca de US$ 252 por ano no plano básico, segundo comparativos de novembro de 2026. Falta confirmar na página oficial o preço e se o plano permite busca automática por programa. Sem isso, a compra devolve trabalho manual.
- **IA paga:** cobra por minuto gerado. O teste precisa de teto de gasto aprovado.

## O que falta

1. Colocar Pixabay e Coverr como fontes opcionais em `vbp/motor/cenas.py`: com chave, usa; sem chave, segue. Só depois da prova dos três vídeos (tarefa 4 da [ordem](ORDEM-DE-EXECUCAO.md)).
2. Registrar no relatório de cada vídeo qual fonte forneceu cada cena e qual falhou, para saber quando uma cair.
