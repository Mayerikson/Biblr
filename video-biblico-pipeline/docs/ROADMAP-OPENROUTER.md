
# Biblr — Roadmap OpenRouter

**Status:** PLANEJADO — implementação bloqueada até homologação do Knowledge Engine v0.14.

## Objetivo

Adotar OpenRouter como gateway principal de modelos de linguagem, priorizando qualidade documental, confiabilidade e eficiência de custos.

## Decisões arquiteturais

- OpenRouter como provedor principal.
- Priorizar modelos hospedados com acesso gratuito, quando disponíveis.
- Selecionar modelos por qualidade documental comprovada, não apenas velocidade ou preço.
- Preservar Ollama como alternativa local.
- Manter arquitetura independente de provedor.
- Não modificar os contratos existentes do LLM sem necessidade demonstrada.
- Proteger chaves em variáveis de ambiente e nunca versionar segredos.

## Plano de implementação

1. Auditar `vbp/llm.py` e a configuração atual.
2. Implementar ou adaptar o provedor OpenAI-compatible para OpenRouter.
3. Adicionar configuração de modelos e credenciais.
4. Implementar timeout, tratamento de erros e limites de tentativas.
5. Preservar Budget, Observer e rastreabilidade.
6. Implementar fallback controlado, sem ocultar falhas.
7. Criar testes unitários e de integração.
8. Comparar modelos com o mesmo benchmark documental.
9. Homologar antes de promover para configuração principal.

## Critérios de aceite

- Nenhuma chave exposta.
- Compatibilidade com contratos existentes.
- Custos e consumo registrados.
- Falhas e retries observáveis.
- Qualidade factual validada pelo benchmark.
- Ollama continua disponível.

## Dependências

A homologação do Knowledge Engine v0.14 é pré-requisito para iniciar a implementação.

**Regra:** esta frente não deve interromper nem substituir o trabalho do PEA-03.
