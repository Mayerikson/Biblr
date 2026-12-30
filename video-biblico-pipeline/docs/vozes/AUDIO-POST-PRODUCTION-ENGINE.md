# Biblr Audio Post-Production Engine

**Status:** Proposta arquitetural — implementação não iniciada
**Marco previsto:** Marco 2 — Narração e produção audiovisual
**Natureza:** Extensão modular do pipeline de áudio do Biblr

## 1. Visão geral

O Audio Post-Production Engine será responsável pela análise, tratamento, otimização e validação técnica das narrações produzidas pelo Biblr.

Seu objetivo é transformar áudio vocal gerado por TTS ou outras fontes autorizadas em narrações consistentes, inteligíveis e tecnicamente adequadas à produção audiovisual.

O módulo deverá priorizar naturalidade, inteligibilidade e preservação da dinâmica, evitando processamento excessivo.

## 2. Princípios arquiteturais

- Preservar integralmente o áudio original.
- Utilizar processamento modular e reproduzível.
- Aplicar efeitos conforme necessidades detectadas.
- Não tornar plugins comerciais dependências obrigatórias.
- Manter compatibilidade com o pipeline existente.
- Registrar configurações, métricas e resultados.
- Permitir comparação A/B.
- Exigir aprovação humana antes da utilização final quando houver sinalização de qualidade insuficiente.

## 3. Pipeline de processamento

### 3.1 Voice Input
Receber narrações de TTS e outras fontes autorizadas.

Registrar formato, duração, sample rate, bit depth, canais e hash do arquivo original.

### 3.2 Audio Analyzer
Analisar:

- Loudness integrado e short-term.
- True peak.
- Crest factor.
- Faixa dinâmica.
- Distribuição espectral.
- Silêncios e pausas.
- Ruído.
- Sibilância.
- Clipping.

### 3.3 Cleanup
Reduzir ruídos e artefatos quando detectados.

Evitar redução excessiva que produza voz artificial ou artefatos digitais.

### 3.4 Equalization
Oferecer equalização corretiva e tonal.

Permitir ajustes de graves, médios, presença e agudos, com parâmetros configuráveis.

### 3.5 Dynamic Processing
Oferecer:

- Compressão convencional.
- Compressão óptica simulada ou implementada por DSP.
- Controle de transientes.
- Nivelamento de dinâmica.

A compressão deverá preservar articulação e inteligibilidade.

### 3.6 De-essing
Detectar e controlar sibilância excessiva sem comprometer a pronúncia.

### 3.7 Analog Character
Oferecer saturação harmônica e simulação de características analógicas como processamento opcional.

A intensidade deverá ser configurável e permitir bypass para comparação.

### 3.8 Loudness and Limiting
Controlar loudness e picos de acordo com o destino de publicação.

Não utilizar normalização ou limitação que comprometa desnecessariamente a dinâmica.

Os alvos deverão ser configuráveis por plataforma e perfil de produção.

## 4. Perfis de processamento

O módulo deverá permitir perfis independentes:

- Documentário.
- Narração cinematográfica.
- Shorts e vídeos curtos.
- Narração informativa.
- Voz conversacional.

Os perfis serão pontos de partida configuráveis, não presets universais.

## 5. Comparação A/B

O sistema deverá permitir:

- Comparar áudio original e processado.
- Comparar diferentes cadeias de efeitos.
- Alternar entre versões sem interromper a reprodução.
- Comparar em loudness equivalente.
- Registrar a configuração de cada versão.
- Preservar o original.

A comparação deverá considerar tanto métricas técnicas quanto avaliação perceptiva.

## 6. Audio Quality Gate

O módulo deverá avaliar separadamente:

**Qualidade técnica**
- Clipping.
- True peak.
- Loudness.
- Ruído.
- Integridade do arquivo.

**Qualidade perceptiva**
- Inteligibilidade.
- Naturalidade.
- Artefatos.
- Fadiga auditiva.
- Consistência tonal.

O sistema poderá emitir PASS, REVIEW, FAIL ou NOT_RUN.

A avaliação automatizada não deverá ser tratada como verdade perceptiva absoluta. Casos ambíguos serão encaminhados para avaliação humana.

## 7. Observabilidade

Cada execução deverá registrar:

- run_id.
- Hash do áudio original.
- Hash do áudio processado.
- Perfil utilizado.
- Parâmetros dos efeitos.
- Métricas antes e depois.
- Tempo de processamento.
- Erros e tentativas.
- Resultado do Quality Gate.
- Aprovação humana, quando aplicável.

A integração deverá reutilizar a infraestrutura existente de observabilidade do Biblr, especialmente Observer e Budget, sem criar sistemas paralelos.

## 8. Bounded Efficiency

O processamento deverá respeitar limites configuráveis:

- Tempo máximo por operação.
- Memória disponível.
- Quantidade de tentativas.
- Complexidade da cadeia de efeitos.
- Tamanho dos arquivos.
- Custo computacional.

O sistema deverá evitar processamento redundante e aplicar somente operações justificadas pela análise.

Se a qualidade já estiver dentro dos critérios definidos, deverá ser possível preservar o áudio sem processamento adicional.

## 9. Segurança e integridade

- Preservar o áudio original.
- Trabalhar em arquivos derivados.
- Validar formatos de entrada.
- Limitar tamanho e duração.
- Isolar arquivos temporários no workspace.
- Registrar hashes e configurações.
- Evitar sobrescrita não autorizada.
- Permitir reprodução determinística das configurações sempre que o backend permitir

## 10. Arquitetura de integração

O módulo deverá ser integrado ao pipeline de narração existente, sem duplicar o sistema de renderização audiovisual.

A implementação deverá avaliar as ferramentas já disponíveis antes de adicionar dependências.

FFmpeg poderá continuar responsável por operações de mídia e conversão, enquanto mecanismos especializados de DSP poderão ser utilizados para processamento vocal quando necessário.

Plugins comerciais serão opcionais e nunca obrigatórios para o funcionamento básico.

## 11. Plano incremental

| Etapa | Entrega |
|---|---|
| AP-01 | Contratos de áudio e análise |
| AP-02 | Audio Analyzer |
| AP-03 | EQ e processamento dinâmico |
| AP-04 | De-essing e Cleanup |
| AP-05 | Saturação e perfis vocais |
| AP-06 | Loudness e Limiting |
| AP-07 | Comparação A/B |
| AP-08 | Audio Quality Gate |
| AP-09 | Observabilidade e integração |
| AP-10 | Homologação perceptiva e E2E |

Cada etapa deverá possuir testes, critérios de aceitação e documentação atualizada.

## 12. Critérios de aceitação

O módulo somente será considerado homologado quando:

1. Preservar o áudio original.
2. Produzir arquivos processados válidos.
3. Registrar métricas antes e depois.
4. Permitir comparação A/B.
5. Permitir reprodução das configurações utilizadas.
6. Evitar clipping e degradação técnica não autorizada.
7. Demonstrar melhoria perceptiva em testes controlados.
8. Respeitar limites de processamento.
9. Integrar-se à observabilidade existente.
10. Passar pelos testes de regressão do Biblr.

## 13. Fora do escopo inicial

- Substituir a geração de voz TTS.
- Treinar modelos próprios de voz.
- Tornar plugins comerciais obrigatórios.
- Prometer humanização automática de qualquer voz.
- Aplicar compressão agressiva como padrão.
- Alterar o áudio original.
- Implementar processamento sem validação perceptiva.

## 14. Estado da entrega

Esta é uma especificação arquitetural.

Nenhum processamento novo foi implementado ou homologado nesta etapa.

A implementação está planejada para o Marco 2, após a consolidação das entregas prioritárias do Biblr 0.4.0.