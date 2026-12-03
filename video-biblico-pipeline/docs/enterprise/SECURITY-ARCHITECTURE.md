# Arquitetura de Segurança

Status: controles propostos; implementação deve ser auditada por marco.

## Princípios
Secure by default, least privilege, defense in depth, zero trust entre serviços, segregação de ambientes, dados externos não confiáveis e aprovação humana para ações críticas.

## Superfícies
Web/API, runtime e ferramentas de agentes, modelos externos, skills/plugins, memória/RAG, uploads/arquivos, banco/backups, CI/CD, dependências e integrações sociais.

## Ameaças agênticas
Prompt injection direto/indireto, excesso de agência, vazamento por contexto, poisoning de memória/corpus, tool abuse, skills maliciosas, saídas não validadas executadas como comandos e aprovação induzida por resumos enganosos.

## Controles
Validar autorização no executor; separar instruções confiáveis de dados recuperados; allowlist de ferramentas/destinos; sandbox; limites de tamanho/tipo/tempo/custo; scanner de segredos e vulnerabilidades; MFA administrativo quando disponível; tokens curtos e revogáveis; auditoria; rate limit; validação de entrada; criptografia em trânsito e proteção em repouso conforme risco.

## Skills
Nenhuma instalação automática em produção. Exigir origem, licença, mantenedor, dependências, permissões, análise estática, sandbox, testes, versão fixa, hash, aprovação e rollback.

## Referenciais
OWASP Top 10, OWASP para LLM/Agentic Applications, NIST Cybersecurity Framework e NIST AI Risk Management Framework.

## Incidente
Suspender agente/integração, revogar credenciais, preservar evidências, avaliar exposição, restaurar ambiente limpo, corrigir causa raiz e registrar lições. O agente investigado não pode apagar seus próprios registros.
