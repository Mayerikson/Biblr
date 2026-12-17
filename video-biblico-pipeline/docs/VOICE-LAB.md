# Voice Lab — biblioteca PT-BR

A biblioteca é criada no caminho `geral.voice_library` (padrão `workspace/voices`),
fora do Git. Esse caminho pode ser configurado para uma pasta compartilhada entre
canais/projetos. Ela contém dez
perfis iniciais, textos de teste, amostras por provedor, ficha de auditoria e
referência selecionada.

## Piper local — estado de homologação

O pipeline possui um adaptador local Piper em `narracao.provedor = "piper"`.
Ele não exige chave de API e executa o modelo ONNX na máquina do operador.
A validação técnica do arquivo ONNX, do JSON associado e do WAV produzido
não equivale à homologação editorial ou jurídica da voz.

**Restrição do MVP:** Piper ainda não integra o fluxo completo de Voice Lab
(cadastro versionado do modelo, amostra vinculada ao hash do modelo, auditoria
auditiva, confirmação de licença/uso comercial e seleção explícita). Portanto,
não declarar uma voz Piper aprovada para publicação apenas porque a síntese
local funcionou. Antes de usar Piper no DSS001 ou em qualquer publicação,
concluir essa integração e registrar evidência verificável da licença do modelo
e da voz. Até lá, tratar a geração Piper como teste técnico local.

A chave de cache da síntese local inclui os SHA-256 do modelo ONNX e do JSON
associado. Substituir qualquer um dos arquivos invalida a reutilização do áudio
anterior, mesmo quando o caminho do modelo permanece igual. Essa proteção de
reprodutibilidade não substitui a auditoria de licença, a avaliação auditiva ou
a aprovação editorial.

## Provedores suportados

- Gemini TTS via Gemini API Interactions (`POST /v1beta/interactions`, saída `audio`); este adaptador usa a chave `GEMINI_API_KEY`.
- Fish Audio via `POST /v1/tts`.
- ElevenLabs via `POST /v1/text-to-speech/{voice_id}`.
- Google Cloud Text-to-Speech Chirp 3 HD via SDK opcional e ADC.

Veja [arquitetura e tarifas](VOICE-LAB-MULTIPROVIDER.md) e [benchmark offline](VOICE-LAB-BENCHMARK.md).

Os IDs de modelo, vozes, preços e termos mudam. O projeto não presume que os
modelos citados em mensagens de grupo são atuais nem que US$ 0,34 seja um custo
reproduzível. Antes de cada lote, confira as páginas oficiais, atualize o preço
estimado na unidade do provedor em `config/voices.toml` e confirme as condições
de uso comercial/retention. O limite é aplicado ao custo estimado configurado;
não é garantia de cobrança final.

## Comandos

```cmd
python scripts/vbp.py voice init
python scripts/vbp.py voice list
python scripts/vbp.py voice generate --profile m-documentario-45 --providers gemini,fish,elevenlabs --max-cost-usd 5
python scripts/vbp.py voice benchmark
python scripts/vbp.py voice select --profile m-documentario-45 --provider gemini --reviewer "Seu nome" --rights-evidence "Licença/consentimento conferido em ..."
```

`generate` é DRY_RUN por padrão. O transporte remoto permanece bloqueado,
inclusive com `--live`. Sem preço estimado positivo, o planejamento é bloqueado.
A execução é sequencial, no máximo 30 chamadas por lote, e cada amostra tem
texto curto. Não existe pesquisa automática de mercado embutida: use os links
oficiais atuais antes de escolher modelo e preço.

## Avaliação

Ouça todas as amostras e registre uma avaliação por provedor com `voice score` (naturalidade PT-BR,
emoção, aderência ao perfil e limpeza, escala 1–5, revisor e notas). Um modelo
multimodal pode auxiliar a pontuar, mas não deve declarar uma amostra vencedora
sem evidência de escuta real. Selecione manualmente a vencedora.

## Direitos e proteção

- Não clonar nem imitar voz de pessoa real sem autorização documentada.
- Para voz de menor, não usar gravação real como referência sem consentimento
  apropriado do responsável e autorização de uso; prefira personagem sintético
  fictício e não identificável.
- Guardar licença/consentimento e termos de uso junto da ficha.
- Não subir áudio, chave de API ou contratos privados ao Git.


Prompts de apoio ao agente com navegação/áudio:
- `prompts/voice-research.md`: pesquisa atual de provedores, preços, direitos e endpoints.
- `prompts/voice-auditor.md`: critérios de escuta e registro de notas.


## Documentação oficial dos adaptadores (consultada em 2026-12-02)

- Gemini TTS: https://ai.google.dev/gemini-api/docs/speech-generation
- Fish Audio TTS: https://fish.audio/pt/text-to-speech-api/ e https://docs.fish.audio/api-reference/endpoint/openapi-v1/text-to-speech
- ElevenLabs modelos/API: https://elevenlabs.io/docs/overview/models e https://elevenlabs.io/docs/overview/capabilities/text-to-speech

O modelo ElevenLabs padrão foi atualizado para `eleven_v4`; o Fish é configurável
(`s3-pro` no exemplo atual). Confirme modelo, endpoint, preço e licença no dia do lote.


### Unidade de orçamento e limites

- Fish Audio: o exemplo usa UTF-8 bytes (`pricing_unit = "utf8_bytes"`).
- ElevenLabs: o exemplo usa caracteres.
- Gemini 3.8 Flash TTS: a cobrança inclui tokens de texto e tokens de áudio.
  O exemplo estima duração pela contagem de palavras e WPM configurado, usa o
  preço por 10 segundos e acrescenta uma estimativa de tokens de texto. Isso é
  aproximação, não medição de faturamento; confirme a tarifa e a duração real.
- O teto local compara estimativas, não lê a fatura nem impede cobranças extras
  causadas por preço alterado, retries do provedor ou arredondamento. Configure
  também limites de gasto/quota no painel de cada provedor quando disponíveis.
- As chamadas reais não foram executadas neste pacote; valide primeiro um perfil
  e reconcilie o consumo exibido no painel antes do lote de 30.


### Preços oficiais consultados em 02/12/2026

- Gemini 3.8 Flash TTS: até 31/12/2026, US$ 0,50 por 1 milhão de tokens de texto
  e US$ 9 por 1 milhão de tokens de áudio (equivalente publicado de US$ 0,00225
  por 10 segundos); a página informa aumento a partir de 01/01/2027.
- Fish Audio `drama-3`: o painel de desenvolvedor informa US$ 50 por 1 milhão
  de bytes UTF-8 após o preço promocional encerrado em 30/11/2026. O modelo
  `s2.1-pro-free` é separado e não significa que `drama-3` seja gratuito.
- ElevenLabs `eleven_v4`: preço publicado de US$ 0,08 por 1.000 caracteres na
  tabela de API; cobrança real pode variar conforme plano/condições de crédito.

Fontes:
- https://ai.google.dev/gemini-api/docs/pricing
- https://ai.google.dev/gemini-api/docs/speech-generation
- https://fish.audio/app/developers/
- https://github.com/fishaudio/docs/blob/main/developer-guide/getting-started/quickstart.mdx
- https://elevenlabs.io/pricing/api

A estimativa de Gemini usa `estimated_words_per_minute` para aproximar a duração
e não prevê pausas, velocidade individual ou tokens efetivamente faturados.
O operador deve reconciliar o resultado com o painel de cada provedor antes de
autorizar um lote maior.


## Uso no pipeline de produção — ElevenLabs (MVP)

A integração de produção usa o perfil Voice Lab selecionado, não apenas uma voz configurada por nome.
O perfil precisa ter: amostra gerada, auditoria auditiva registrada, seleção explícita e evidência de
direitos/licença. Alterar o `voice_id` invalida a seleção, a auditoria e a evidência anteriores.

1. Copie `config/voices.example.toml` para `config/voices.toml` e habilite `[providers.elevenlabs]`.
2. Configure `ELEVENLABS_API_KEY` em `.env` (nunca no TOML ou Git).
3. Vincule a voz ao perfil: `python scripts/vbp.py voice bind --profile m-documentario-45 --provider elevenlabs --voice-id SEU_VOICE_ID`.
4. Gere uma amostra de baixo volume: `python scripts/vbp.py voice generate --profile m-documentario-45 --providers elevenlabs --max-cost-usd 0.25 --live`.
5. Ouça e avalie: `voice score`; selecione com `voice select` somente depois de revisar direitos/licença.
6. Em `config/pipeline.toml`, configure `narracao.provedor = "elevenlabs"`, `voice_profile = "m-documentario-45"`, o teto `max_cost_usd` e `max_calls`.
7. Execute primeiro sem `--tts-live`: o Biblr calcula chamadas/custo e bloqueia sem gastar. Após revisar a estimativa, execute com `--tts-live` para autorizar as chamadas.

`--tts-live` é independente de `--live`: autoriza apenas chamadas pagas de TTS. Não autoriza upload/publicação.
Cada cena é sintetizada em MP3 e cacheada por hash de texto, perfil, voice ID, modelo e formato.
O custo gravado é estimado, não confirmado pela fatura; confira o painel ElevenLabs após a primeira execução.
A etapa NARRACAO também integra Gemini. Fish Audio permanece no fluxo de amostras do Voice Lab.

## Uso no pipeline de produção — Gemini Charon

O DSS001 usa o perfil selecionado `m-documentario-charon`, com `narracao.provedor = "gemini"`
e `narracao.voice_profile = "m-documentario-charon"` na configuração local. Confira o
[perfil Charon](VOICE-PROFILE-CHARON.md) e os [gates de consentimento e direitos](VOICE-LAB-CONSENT-RIGHTS.md).

Restaure a ficha e o áudio de referência a partir do workspace do owner. A referência deve
estar dentro da pasta do perfil. Confira se a configuração do provedor está habilitada e
seleciona Charon. O aceite Gemini Free Tier e a evidência dos direitos de voz são conferidos
separadamente antes do planejamento das chamadas. Os direitos do perfil estão pendentes de
verificação no último registro do DSS001.

Para simular o orçamento no pipeline, use o episódio cadastrado e já aprovado com os
insumos de imagem disponíveis, defina `narracao.max_cost_usd` e `narracao.max_calls` e
execute `python scripts/vbp.py run --episode DSS001 --until NARRACAO` sem flags LIVE.
A CLI pode percorrer as etapas anteriores à narração. Se houver cenas de áudio pendentes,
a etapa informa o custo estimado ou o requisito que bloqueou a simulação. A autorização
de TTS real é separada da aprovação editorial e da publicação.

## Uso local do Piper — validação sem API paga

O adaptador Piper é uma opção de síntese local para validar o caminho de narração sem
chamadas TTS remotas. Ele não herda aprovação editorial nem direitos de outros perfis.

1. Instale o runtime Piper conforme a documentação oficial do projeto e mantenha o
   executável acessível no ambiente local.
2. Baixe manualmente um modelo cuja licença permita o uso pretendido. Guarde o arquivo
   `.onnx` e o respectivo `.onnx.json` fora do Git, dentro do workspace local.
3. Em `config/pipeline.toml`, configure:
   ```toml
   [narracao]
   provedor = "piper"
   piper_modelo = "workspace/models/pt_BR-modelo.onnx"
   ```
4. Confirme que o JSON associado declara `audio.sample_rate` válido e que a licença
   do modelo está arquivada na ficha local do perfil.
5. Execute o episódio até NARRACAO com o ambiente local preparado:
   `python scripts/vbp.py run --episode DSS001 --until NARRACAO`
6. Inspecione o WAV gerado e faça a avaliação auditiva humana. Registre o resultado
   e a evidência de licença no pacote editorial/registro de ativos do episódio.

**Limitação de integração atual:** Piper está disponível como provedor local do
pipeline de narração, mas ainda não faz parte do catálogo de provedores do comando
`vbp voice bind/score/select`. Portanto, não execute esses comandos com
`--provider piper`: a CLI rejeita esse valor. A amostra Piper pode ser testada no
pipeline e avaliada manualmente, mas ainda não recebe seleção versionada pelo Voice
Lab. A integração formal entre Piper e o ciclo de perfil/auditoria/seleção do Voice
Lab permanece uma entrega técnica separada.

O adaptador valida a presença e a identidade SHA-256 do modelo e do JSON, confere
a frequência declarada contra o WAV e descarta saídas se os arquivos de referência
mudarem ou desaparecerem durante a síntese. O cache é vinculado ao conteúdo dos
dois arquivos, não apenas ao caminho.

**Limites:** Piper local não exige chave de API nem chamada TTS paga, mas o download
do modelo pode depender de rede e a licença precisa ser verificada separadamente.
A execução local não comprova qualidade auditiva, direitos comerciais, consentimento
ou aprovação editorial. Não usar voz clonada nem referência de pessoa real sem
autorização documentada. Não adicionar modelos, WAVs, chaves ou documentos privados
ao Git.
