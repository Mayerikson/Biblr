# Voice Lab: consentimento de dados e direitos de voz

## Princípio

O Voice Lab mantém controles independentes para:

1. **Tratamento de dados do provedor:** registro de que o operador aceitou as condições aplicáveis ao serviço e à modalidade utilizada.
2. **Direitos de uso da voz:** evidência específica de licença, autorização ou outra base válida para utilizar a voz no contexto pretendido.

O aceite das condições do Gemini API Free Tier não concede, comprova nem substitui direitos de uso da voz.

## Gemini API Free Tier

Para preparar uma voz Gemini para produção, o perfil deve conter `data_processing_acknowledgment` com:

- `provider: google_gemini_api`
- `service_tier: free_tier`
- `accepted: true`
- `accepted_by` e `accepted_at` preenchidos.

Esse registro é documental. Não deve conter chaves, tokens ou dados pessoais desnecessários.

## Direitos de voz

Independentemente do aceite do provedor, a produção exige:

- `rights.confirmed: true`;
- evidência específica e verificável de direitos;
- identificação do revisor responsável.

Se qualquer requisito estiver ausente, a preparação da voz para produção permanece bloqueada.

## Comportamento esperado

- Gemini sem aceite documentado: bloqueado no gate de tratamento de dados.
- Gemini com aceite, mas sem direitos confirmados: bloqueado no gate de direitos.
- Gemini com ambos os gates válidos e auditoria/reference válidas: pode prosseguir para as demais verificações de produção.
- Outros provedores não herdam o aceite específico do Gemini; continuam sujeitos ao gate independente de direitos.

A alteração não confirma direitos do perfil Charon, não modifica sua auditoria ou referência de áudio e não executa chamadas TTS.
