# Voice Lab — auditoria de segurança e integridade

## Escopo

Auditoria e implementação sobre a `main` verificada no GitHub em `0f4991d`. O usuário confirmou no Windows a recuperação do Charon e o SHA-256 `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`. Esse resultado é informado pelo proprietário. O arquivo original não foi aberto, copiado, regravado ou medido neste checkout.

## Achados e correções

| Achado na base | Tratamento |
| --- | --- |
| A seleção guardava o caminho do WAV sem o hash. Uma troca no mesmo caminho passava na preparação. | Seleção valida e calcula o SHA-256 do WAV efetivamente selecionado. JSON e YAML recebem o digest. A preparação recalcula e bloqueia por arquivo ausente, digest não registrado ou divergência. A seleção de uma nova cópia inválida preserva o destino anterior. |
| O manifesto genérico aceitava mídia substituída ou sem entrada como arquivo externo. A chave de narração omitia o hash da referência e ignorava a direção no ElevenLabs. | O cache dos adaptadores TTS exige entrada gerada registrada, mesmo nome, mesmo hash do arquivo e mesma chave. A chave contém referência, provedor, perfil, voz, modelo, formato, idioma, direção, texto e preset. Áudio anterior só é arquivado depois de uma síntese e validação bem-sucedidas. A troca de extensão também remove o áudio antigo da busca do renderer, preservando-o em `_antigos/`. |
| Direitos e aceite já eram gates distintos, mas um status pendente ou revogado com `confirmed: true` era aceito. | Preparação bloqueia ambos os estados e exige evidência e revisor. Aceite Gemini e auditoria com quatro notas válidas seguem obrigatórios. As verificações de preparação precedem a consulta ao cache e a síntese. |
| Erros do provedor podiam repassar texto livre para o Observer. | Falhas de síntese registram mensagem fixa e status `FAIL`. A resposta remota e a credencial ficam fora dos logs, manifesto e sidecar. Bloqueio de autorização registra `BLOCKED`. |
| A flag de execução liberava o acesso remoto após os checks locais. | O transporte dos três provedores do Voice Lab bloqueia por falta de autorização de produção, mesmo com `--tts-live` ou `voice generate --live`. A trava é deliberadamente fechada nesta entrega. |
| Custos e chamadas são estimados para as cenas novas da execução. | O lote calcula estimativa antes da chamada e aplica teto financeiro, máximo de chamadas, opt-in explícito e presença de chave. Testes confirmam ausência de chamada em bloqueios. Não foi feita cobrança nem medida a disponibilidade do Free Tier. |

## Perfis legados e limites

Perfis sem digest permanecem legíveis nas operações de catálogo. Na preparação de produção ficam **BLOCKED** até revisão e seleção explícita do original. A revalidação do WAV no próprio caminho preserva seus bytes e volta a colocar direitos em verificação pendente. Nenhuma ficha do Charon foi migrada. O hash detecta troca do WAV em relação à ficha local confiável; autorização comercial e alterações simultâneas de ficha e áudio exigem governança própria. Os limites atuais são por lote de cenas novas da execução, sem comprovante de faturamento nem ledger cumulativo. Uma interrupção antes do registro do manifesto força novo planejamento e impede reutilização silenciosa de um arquivo órfão. A preparação ainda usa o validador WAV da versão de Python instalada para uma eventual reseleção.

## Evidências

- **PASS** — 50 testes focados com sockets bloqueados, incluindo alteração e substituição da referência, ausência, hash divergente, legado, invalidação do cache, revogação, consentimento ausente, auditoria incompleta, exceção com segredo sintético, orçamento e chave ausente.
- **PASS** — 386 testes na suíte completa e duas demos sintéticas via `scripts/ci-synthetic.sh` com rede bloqueada.
- **PASS** — comparação Git do roteiro, storyboard de 27 cenas, fixture de 19 cenas e registros editoriais contra a base e `git diff --check`.
- **NOT_RUN** — TTS real, operação com o perfil Windows original e verificação de faturamento.

`independent: false`
