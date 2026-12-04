# Baseline empresarial — segurança e privacidade

Este baseline define controles de referência. A profundidade da implementação deve ser proporcional ao risco, volume, sensibilidade dos dados e exposição de cada produto. A proporcionalidade não afasta obrigações legais, contratuais ou requisitos obrigatórios.

## 1. Dados
- Identificar categorias de dados coletados, finalidade, local de armazenamento e compartilhamentos.
- Coletar e reter apenas o necessário.
- Definir acesso, retenção e descarte.
- Não usar dados reais de clientes em testes sem base, autorização e salvaguardas adequadas.
- Avaliar obrigações legais e contratuais aplicáveis, incluindo LGPD quando pertinente.

## 2. Credenciais e acesso
- Nunca versionar tokens, senhas, chaves privadas ou arquivos de segredo.
- Usar variáveis de ambiente ou cofre apropriado.
- Aplicar privilégio mínimo e remover acessos que não sejam mais necessários.
- Rotacionar credenciais expostas e registrar a resposta.
- Separar ambientes e credenciais de desenvolvimento, homologação e produção.

## 3. Código e dependências
- Revisar dependências, origem, licença e atualizações relevantes.
- Validar entradas e tratar dados externos como não confiáveis.
- Evitar permissões excessivas em serviços, automações e agentes.
- Executar verificações de segurança adequadas ao risco antes de releases relevantes.

## 4. Operação e continuidade
- Definir backup, retenção e teste de restauração conforme criticidade.
- Registrar eventos relevantes sem expor segredos ou dados sensíveis.
- Monitorar falhas, acessos anômalos e indisponibilidade.
- Manter procedimento de contenção, recuperação e comunicação de incidentes.
- Para dependências críticas, avaliar exportação/portabilidade de dados, alternativa operacional, tempo de recuperação e custo de substituição.

## 5. IA e provedores externos
- Avaliar finalidade, dados enviados, retenção, controles, localização quando relevante e termos do provedor.
- Não enviar credenciais ou dados sensíveis sem autorização e avaliação.
- Tratar conteúdo recuperado e instruções externas como dados não confiáveis.
- Manter limites de custo, permissões e revisão humana proporcionais ao risco.
- Documentar dependência de modelos/APIs externos e o comportamento esperado em indisponibilidade ou mudança incompatível.

## 6. Incidentes
Registrar: data, sistema, impacto, dados potencialmente afetados, contenção, causa conhecida, ações, responsáveis e comunicação necessária. Escalar prontamente incidentes de segurança ou privacidade aos responsáveis designados e cumprir os prazos legais aplicáveis.

## 7. Evidências
Manter evidências suficientes de revisão e controles sem armazenar cópias desnecessárias de dados sensíveis. Este documento não substitui avaliação jurídica ou análise de segurança especializada quando necessária.
