# Auditoria transversal de voz (29/12/2026)

**Motivo:** o fundador deu nota **3,2** à primeira versão do vídeo, por causa da voz robotizada. A voz era uma mistura da Kokoro.

## O que já existia nos projetos

| Onde | Registro | Consequência |
| --- | --- | --- |
| Biblr, Voice Lab (#72 a #79) | Charon, pelo Gemini, com nota 4; direitos comerciais pendentes; rota gratuita limitada a um episódio | Continua sendo a referência de qualidade |
| Biblr, Voice Lab | Adaptador pronto para Google Cloud Chirp 3 HD, desligado | A Charon também existe nesse serviço |
| ICS, laboratório de voz | Kokoro Dora e Piper Helena não aprovadas | A Kokoro já tinha sido recusada; não devia ter sido repetida |
| ICS e AVP, ideias adiadas | Qwen3-TTS e VoxCPM2, parados por falta de memória na placa de vídeo | Rodam em processador comum no GitHub, a R$ 0 |

## Teste com o mesmo texto

Texto fixo do Voice Lab, mais uma pergunta e uma frase com nomes bíblicos. A compreensão é medida por reconhecimento automático e não mede naturalidade.

| Modelo | Licença | Compreensão | Tempo para gerar |
| --- | --- | --- | --- |
| VoxCPM2, homem | Apache 2.0 | 100% | 6,6 vezes a duração do áudio |
| VoxCPM2, mulher | Apache 2.0 | 98% | 6,3 vezes |
| Qwen3-TTS, homem | Apache 2.0 | 92% | 6,9 vezes |
| Chatterbox | MIT | 91% | 7,5 vezes |
| Qwen3-TTS, mulher | Apache 2.0 | 89% | 6,8 vezes |

As vozes foram criadas por descrição. Nenhuma pessoa foi clonada. O código está na branch `lab/mvp7-vozes`.

## Charon

- **Pelo Gemini gratuito:** o uso em vídeo monetizado continua sem confirmação clara do Google. Segue bloqueado para publicação.
- **Pelo Google Cloud (Chirp 3 HD):** 1 milhão de caracteres grátis por mês. Exige conta com cobrança ativada e cobra sozinho o que passar da cota. Só usar com autorização do fundador e limite no sistema.

## Decisão do fundador (29/12/2026)

No teste cego com seis vozes, só a **VoxCPM2 masculina** recebeu nota 4. As outras cinco ficaram abaixo do mínimo. Ela é a voz do canal. A amostra aprovada, sintética, fica fora do repositório público e é conferida por SHA-256 antes de cada uso.

## O que o Antares recomenda (capítulo 5)

| Voz no livro | O que é | Decisão |
| --- | --- | --- |
| Thalita, pelo edge-tts (padrão) | Voz da Microsoft por um cliente não oficial do navegador | Não usar em vídeo monetizado: a Microsoft não confirma o uso comercial |
| Tatiana, pela Inworld (Terra Ledger) | Serviço pago, cerca de US$ 25 por milhão de caracteres | Referência; só se a voz atual falhar |

**Azure Speech** é o caminho oficial das vozes da Microsoft, e o Biblr já tem o adaptador (#342), desligado. O plano gratuito dá 500 mil caracteres por mês, mas há respostas divergentes da própria Microsoft sobre uso comercial nele. No plano pago, o uso comercial é previsto e a voz neural custa cerca de US$ 15 por milhão de caracteres. **Fica como reserva paga**, com autorização e teto do fundador.

Lições adotadas do livro: uma voz e um tom só em todos os vídeos; texto de pronúncia separado da legenda (campo `diz` no plano); ouvir a abertura antes de seguir.

## Limite conhecido

Com a amostra, gerar uma fala leva cerca de 20 vezes a duração dela no GitHub gratuito. Um vídeo de 10 minutos levaria perto de 3 horas. Vale testar uma amostra mais curta antes da etapa 5.
