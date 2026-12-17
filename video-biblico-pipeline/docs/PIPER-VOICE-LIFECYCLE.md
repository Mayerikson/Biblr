# Piper Voice Lab — lifecycle versionado

Esta fatia conecta as primitivas de síntese local ao ciclo de perfil, amostra, avaliação e seleção humana.

## Estados e gates

1. `bind_profile`: registra o par ONNX/JSON e seus SHA-256; cada novo bind incrementa a versão e invalida amostra, avaliação e seleção anteriores.
2. `record_sample`: aceita somente amostra cujo hash e identidade do modelo correspondam ao resultado de síntese.
3. `record_human_review`: exige amostra íntegra, modelo íntegro, nota inteira de 1 a 5 e identificação do revisor.
4. `record_rights_evidence`: exige confirmação humana explícita e referência documental. O software registra a declaração; não certifica juridicamente a licença.
5. `select_profile`: exige revisão e direitos confirmados, revalida hashes e registra quem fez a seleção.

O registro é JSON local, versionado por perfil e gravado com substituição atômica. Não deve ser sincronizado com repositórios públicos quando contiver referências privadas.

## Limites

- Nenhum download, API, rede ou faturamento remoto.
- Nenhuma seleção automática.
- A confirmação de direitos é uma declaração humana vinculada a uma evidência; não substitui análise jurídica.
- A integração com os comandos existentes `vbp voice bind/score/select` ainda exige uma etapa de adaptação da CLI e migração/compatibilidade do catálogo atual.
- Testes usam ONNX fictício e WAV sintético; não comprovam qualidade de voz nem execução real do binário Piper.
