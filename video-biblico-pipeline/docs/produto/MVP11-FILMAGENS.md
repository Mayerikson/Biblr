# MVP11 • Conferência de filmagens

## Coruja em 31/12/2026

**PODE.** Das 36 sequências vistas, 17 mostram uma coruja real em destaque que se mexe e 14 mostram giro de cabeça. Para passar, bastavam 9 e 1, respectivamente. Duas fontes entregaram cenas úteis. Comece por C01, em que a ave vira da nuca para a câmera, e A13, que mostra o sentido contrário.

| Fonte | Candidatas | Vistas | Boas | Com giro |
| --- | ---: | ---: | ---: | ---: |
| Wikimedia Commons | 26 (parcial) | 23 | 10 | 7 |
| Internet Archive, Flickr | 4 | 3 | 0 | 0 |
| NASA | 0 | — | — | — |
| Pixabay | 40 | 10 | 7 | 7 |
| Coverr | desligado | — | — | — |

A primeira [folha A](https://github.com/Mayerikson/Biblr/actions/runs/53048401218) usou `owl; coruja; Strix aluco; Bubo bubo`. A consulta à Wikimedia ficou incompleta e o índice do Archive veio truncado. A [folha B](https://github.com/Mayerikson/Biblr/actions/runs/53048926138) usou `owl; barn owl; snowy owl; burrowing owl`, ampliou a paginação até 100 por termo e restringiu a consulta no Archive antes de abrir cada ficha. As 14 vistas em A estão entre as 30 candidatas de B. Conferi apenas as novas. B05 não rendeu quadros. B08, B14 e B16 ultrapassaram 120 MB. B13 repete o plano de A03. Nenhuma dessas entrou na lista.

O segredo de Actions ficou disponível depois das folhas A e B. A [folha C](https://github.com/Mayerikson/Biblr/actions/runs/53049912972) consultou só o Pixabay, uma vez, com `owl`. Examinei as dez primeiras prévias selecionadas. C09 repete C02 e ambas ficaram fora. As contagens vêm das buscas e incluem resultados irrelevantes. Os vídeos úteis foram separados pela leitura visual dos quadros, sem classificador automático.

### As 17 filmagens aprovadas

Cada linha conta um arquivo distinto. Para o Pixabay, a resolução é a da versão HD indicada pela API e a inspeção visual usa a prévia menor. Nos outros acervos, as dimensões foram medidas com ffprobe e consideram rotação. Procurei um trecho na horizontal de pelo menos 1280 × 720, com a ave ocupando cerca de metade da altura ou mais e movimento próprio. Não bastam câmera, piscar, ilustração ou mudança de plano. Giro significa que o rosto muda de direção com o corpo de referência visível. Os tempos indicam quadros para conferir, sem medir o ângulo. A02 tem o movimento mais discreto. Mesmo sem ela o corte se mantém.

| Folha | Fonte e página original | Autor | Licença | Pixels | Giro | O que observar |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Eurasian_eagle-owl_on_a_snowy_log_at_Asahiyama_Zoo,_Asahikawa,_Japan.webm>) | Syced | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | 1440x1080 | — | Levanta a cabeça e muda a postura no tronco, de 1,8 a 3,8 s. Giro final incerto. |
| A02 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Great_Horned_Owl_(23718927144).webm>) | BLM Oregon & Washington | Domínio público | 1280x720 | — | No close, baixa a cabeça em relação ao peito e ajeita a plumagem, de 10,9 a 13,6 s. Movimento discreto. |
| A04 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Great_Horned_Owl_(24051554760).webm>) | BLM Oregon & Washington | Domínio público | 1280x720 | Sim | De frente para o perfil, de 4,1 a 5,0 s. Volta a olhar à frente no fim. |
| A09 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Eagle_owl_landing_on_a_falconry_glove.webm>) | Conor | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 1280x720 | Sim | Pousa na luva e olha de um lado ao outro, de 12,6 a 14,6 s. Há uma pessoa em cena. |
| A10 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Eurasian_pygmy_owl_(Glaucidium_passerinum)_calling.webm>) | Lubo Ondrasko | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 1920x1080 | Sim | A ave viva no alto do chamariz vira a cabeça, de 35,3 a 39,4 s, e sai do quadro. |
| A11 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Eurasian_pygmy_owl_(Glaucidium_passerinum)_in_Slovakia.webm>) | Lubo Ondrasko | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 1280x720 | Sim | A corujinha no galho muda a direção do rosto, de 32,2 a 47,0 s. |
| A13 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Great_horned_owl_(Bubo_virginianus)_fledgling.webm>) | Bobby Ketchum | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | 1920x1080 | Sim | Filhote vira a cabeça até mostrar a nuca, de 29,3 a 37,6 s. |
| B10 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Eagle_Owl-_chicks_and_adult_bird_-_Uhu-_Jungv%C3%B6gel_und_Elterntier.webm>) | Robert Meier | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 1920x1080 | — | A coruja limpa as penas e ergue a cabeça no galho, de 34,6 a 55,9 s. Não contei a limpeza como giro. |
| B11 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Great_Horned_Owl_(juvenile)_San_Pablo_Bay_National_Wildlife_Refuge.webm>) | U.S. Fish & Wildlife Service | Domínio público | 1920x1080 | Sim | O filhote passa de frente a perfil, de 39,4 a 42,3 s. Evitar a vinheta inicial. |
| B15 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:2025-09-20-vdk-skt-owls-135358.webm>) | I13Robin | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | 1920x1080 | Sim | A da direita vira o rosto para a companheira, de 7,7 a 9,5 s. |
| C01 | [Pixabay](<https://pixabay.com/videos/id-18244/>) | Lirofilm | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | Da nuca ao perfil e de frente para a câmera, de 1,3 a 3,8 s. Novo giro entre 15,6 e 16,4 s. |
| C03 | [Pixabay](<https://pixabay.com/videos/id-161402/>) | NickyPe | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | A coruja começa de lado e vira o rosto para a câmera, de 0,3 a 1,6 s. |
| C04 | [Pixabay](<https://pixabay.com/videos/id-81032/>) | NickyPe | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | De costas, vira o rosto por cima do ombro de 0,5 a 6,8 s. Repete o gesto perto do fim. |
| C05 | [Pixabay](<https://pixabay.com/videos/id-102626/>) | NickyPe | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | Ao ajeitar as penas, a cabeça passa de perfil à nuca e volta para a frente, de 4,8 a 14,3 s. |
| C06 | [Pixabay](<https://pixabay.com/videos/id-134476/>) | NickyPe | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | Atrás do galho, olha de frente, vira para a direita aos 16,3 s e retorna aos 19,9 s. |
| C07 | [Pixabay](<https://pixabay.com/videos/id-146699/>) | NickyPe | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | Giro no final. Entre 20,3 e 21,2 s, passa de um perfil para o outro, com o corpo parado. |
| C10 | [Pixabay](<https://pixabay.com/videos/id-80954/>) | mda621326 | [Pixabay Content License](https://pixabay.com/service/terms/) | 1280x720 | Sim | Muda de perfil para frente no início e olha à direita entre 9,3 e 10,0 s. |

Antes de editar, confirmar os créditos na página, indicar alterações e verificar direitos de terceiros. A09 mostra uma pessoa. A10 tem um chamariz. A11 e A10 têm o mesmo autor e cenas distintas. As folhas de quadros foram entregues ao Founder em separado. Nenhuma mídia foi adicionada ao Git.

## Cinco pautas da Turma do Polvo

A [execução dos cinco temas](https://github.com/Mayerikson/Biblr/actions/runs/53049619857) limitou cada folha a 10 tentativas, alternando acervos. O histórico registra os resultados por fonte. As buscas têm falsos positivos e o limite de cada acervo é diferente. Os números medem esta pesquisa, sem extrapolação.

| Tema | Boas / vistas | Caminho | Motivo |
| --- | ---: | --- | --- |
| Arco-íris | 3/7 | Filmagem | Cachoeira, vale e arco duplo. A panorâmica do Archive é a mais clara. |
| Trovão e raio | 3/9 | Filmagem | Descarga na encosta e clarões sobre o mar e a cidade. Apenas a imagem foi avaliada. O som do trovão ficou sem medição. |
| Flamingo | 6/8 | Filmagem | O bando se alimenta, marcha e levanta voo. Há planos abertos e em detalhe. |
| Vaga-lume | 0/9 | 3D | Firefly trouxe satélites e foguetes. Na floresta só aparecem pontos de luz. Não dá para ver o inseto piscando. |
| Gato que cai em pé | 0/10 | 3D | Nenhuma sequência mostra o gato virando o corpo no ar e pousando nas patas. Landing trouxe até aviões. |

A recomendação **filmagem** indica que duas fontes entregaram cenas úteis da ação. A regra das nove é específica da coruja. **3D** indica que a ação pedida não ficou demonstrada na amostra. Não houve aprovação de calendário, produção ou publicação.

### Cenas úteis nas amostras

| Folha | Fonte e página | Autor | Licença | Pixels | O que observar |
| --- | --- | --- | --- | --- | --- |
| Arco-íris 01 | [Pixabay](<https://pixabay.com/videos/id-246856/>) | McPix22 | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Faixa de cores bem definida nas gotas de água dos dois lados da cachoeira. |
| Arco-íris 07 | [Pixabay](<https://pixabay.com/videos/id-28690/>) | adege | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | A faixa de cor surge acima das árvores e desaparece com a neblina, entre 7 e 13 s. |
| Arco-íris 08 | [Internet Archive](<https://archive.org/details/Flickr-9568856660>) | Jim Swanson | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | 1280x720 | Arco duplo bem visível. Entre 6 e 10 s a panorâmica mostra a curva quase inteira. |
| Trovão e raio 01 | [Pixabay](<https://pixabay.com/videos/id-16160/>) | Macb3t | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Clarões sobre o mar e uma descarga perto do horizonte, aos 37,4 s. |
| Trovão e raio 05 | [Pixabay](<https://pixabay.com/videos/id-222308/>) | AlexPhoto83 | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Descarga nítida ligando nuvem e encosta, de 1,3 a 2,3 s. |
| Trovão e raio 10 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Heat_lightning_-_tokyo_area_-_Aug_30_2021.webm>) | Nesnad | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1920x1080 | O céu sobre a cidade se acende atrás das nuvens, por volta de 2,9 e 27,8 s. |
| Flamingo 01 | [Pixabay](<https://pixabay.com/videos/id-15922/>) | needvid | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Aves se cruzam em primeiro plano, com o pescoço e as pernas visíveis. |
| Flamingo 03 | [Pixabay](<https://pixabay.com/videos/id-120394/>) | NickyPe | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | O grupo se alimenta. A ave da frente mergulha o bico na água. |
| Flamingo 05 | [Pixabay](<https://pixabay.com/videos/id-80024/>) | md579 | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Plumagem rosa em detalhe e movimento do pescoço até a água. |
| Flamingo 06 | [Wikimedia](<https://commons.wikimedia.org/wiki/File:Lesser_flamingos_courtship_display_dance.webm>) | Shiv's fotografia | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1920x1080 | O bando marcha em conjunto e parte das aves levanta voo. |
| Flamingo 07 | [Pixabay](<https://pixabay.com/videos/id-109017/>) | Eaktas06 | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Várias aves caminham pela margem e movimentam o pescoço. |
| Flamingo 09 | [Pixabay](<https://pixabay.com/videos/id-79749/>) | NickyPe | [Pixabay](https://pixabay.com/service/terms/) | 1280x720 | Plano aberto com reflexos. As aves caminham para a direita. |

### Termos enviados

- Arco-íris — `rainbow; arco-íris`
- Trovão e raio — `lightning; thunderstorm; raio tempestade`
- Flamingo — `flamingo; flamingos`
- Vaga-lume — `fireflies; firefly; vaga-lume`
- Gato que cai em pé — `cat landing; cat righting reflex; cat lands on feet; gato cai em pé`

A Wikimedia devolveu `cirrussearch-too-busy-error` mesmo após a repetição permitida. Preservamos os dados que já tinham chegado. A falta de resposta dessa fonte não virou um zero. A NASA trouxe resultados ambíguos para Firefly e Lightning. Não se deve inferir o conteúdo pelo título.

## Como conferir uma pauta no radar

SEM IA — o botão só consulta acervos, verifica metadados e extrai quadros. A escolha depende de olhar as sequências.

1. Abra [Actions → Radar de temas](https://github.com/Mayerikson/Biblr/actions/workflows/radar.yml) e clique em **Run workflow** quando o formulário incluir o campo **buscas**. Deixe vazios número, execução e tema.
2. Em **buscas**, escreva qualquer assunto em português ou inglês. Use o termo principal primeiro e até três alternativas separadas por ponto e vírgula. Exemplo `arco-íris;rainbow`. Selecione **pt** ou **en** conforme o primeiro termo. Não há tradução automática. O Pixabay e o Coverr recebem só o primeiro termo, a NASA até dois e as demais fontes até quatro.
3. Deixe o Coverr desligado e o limite em 10 para uma amostra. Clique em **Run workflow**. Abra **Artifacts → folha** em até um dia. O arquivo `folha.md` relaciona as fontes, avisos e créditos. Em `detalhe`, cada linha se lê da esquerda para a direita, com tempos em segundos. A lista de candidatas em `filmagens.json` não alimenta o motor.
4. Confira o assunto, a ação, a duração útil, os direitos de terceiros e as possíveis repetições entre acervos. Registre as boas com página, autor, licença e trecho. Falha ou ausência de chave fica sem medição. Uma resposta parcial só dá um limite inferior.

**R$ 0.** A folha usa CPU, Python 3.12, Pillow e FFmpeg. Não cria conta nem ativa plano pago. Fora do Actions, na pasta `video-biblico-pipeline`, o mesmo comando é `python scripts/folha_filmagens.py --buscas "owl;coruja" --idioma en --saida ../../folha-nova --confirm-network`. Use uma pasta nova fora do Git. Para consultar apenas um acervo, acrescente `--fonte Pixabay`, por exemplo. Com `--anterior` e o caminho do JSON anterior, a folha pula os IDs que já abriram. Não arquive mídia ou cache no repositório.

### Limites das fontes para a Turma do Polvo

- **Wikimedia Commons** — até 100 resultados por termo. Domínio público, CC0 ou CC BY, com autoria. **NASA** — até 12 por termo, com o filtro de créditos de terceiros já usado no Biblr. Conferir créditos e marcas novamente antes de uso comercial.
- **Internet Archive** — até 30 fichas de filmes `identifier:Flickr-*` por busca. O filtro do índice só reduz a fila. A licença na ficha de cada identificador precisa ser CC BY, CC0 ou marca de domínio público, com autor e sem restrições incompatíveis. A declaração do depositante exige revisão de proveniência.
- **Pixabay** — requer conta e o segredo de Actions `PIXABAY_API_KEY`. Remover o segredo desliga a integração. [API gratuita](https://pixabay.com/api/docs/) com limite padrão de 100 pedidos/minuto. Um pedido humano por pauta, primeira página de até 40, filtro de conteúdo para todas as idades, cache de respostas por 24 horas e até 10 prévias pequenas, sem varrer o acervo. A resolução vem da versão HD oferecida pela API. [Termos, seções 4 a 6](https://pixabay.com/service/terms/), lidos em 31/12/2026. Uso comercial em obra criativa, sem redistribuir o arquivo isolado. Conteúdo publicado antes de 09/01/2019 pode estar em CC0. Não presumir autorização de imagem, marca ou terceiros. Mostrar a origem na folha. Não reaproveitar uma prévia como arquivo de produção.
- **Coverr** — opcional, só com `COVERR_API_KEY` e opção explícita. [Demo gratuita](https://api.coverr.co/docs/start/), 50 pedidos/hora. Somente clipes gratuitos, horizontais, sem IA declarada. [Licença](https://coverr.co/license) exige [Videos by Coverr](https://coverr.co) na descrição de cada postagem feita pela API Demo. Nunca ativar Premium.

Em qualquer fonte, os resultados podem incluir animação, cena irrelevante, sujeito pequeno ou imagem parada. A busca não libera publicação. Nenhum vídeo foi produzido nesta conferência.
