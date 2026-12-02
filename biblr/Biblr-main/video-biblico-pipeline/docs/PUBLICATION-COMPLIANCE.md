# Preflight de publicação — YouTube e Instagram

O checklist `workspace/episodios/<ID>/compliance.json` é uma revisão editorial,
de direitos e de qualidade. Não prevê nem garante aprovação, monetização,
alcance ou permanência do conteúdo na plataforma.

## Uso

```cmd
python scripts/vbp.py compliance init EP001
python scripts/vbp.py compliance set EP001 --check copyright_licenses --status PASS --evidence "Manifesto de ativos revisado"
python scripts/vbp.py compliance status EP001
python scripts/vbp.py compliance approve EP001 --por "Revisor responsável"
```

Todos os checks precisam estar `PASS` ou `NOT_APPLICABLE` com evidência/justificativa.
A aprovação é vinculada ao hash dos artefatos; mudanças no roteiro, storyboard,
mídia ou render invalidam a aprovação. A publicação `LIVE` fica bloqueada até
uma nova revisão. `DRY_RUN` permanece disponível.

## O que revisar

Originalidade e valor editorial; material reutilizado; direitos e licenças;
procedência de cada ativo; autorização de voz/rosto; necessidade de rótulo de IA;
diretrizes comunitárias; público sensível; precisão de título/descrição/thumbnail;
reprodução integral do arquivo final.

## Conta e evidências

Ative telefone verificado e autenticação em dois fatores para segurança e
recuperação da conta — não como técnica para contornar auditoria. Guarde fontes,
licenças, autorizações, versões do roteiro/storyboard, hashes dos arquivos,
checklists, datas de revisão e respostas oficiais da plataforma. Nunca guarde
senha, token de sessão ou cookie nos relatórios.

Enviar primeiro como privado/não listado pode ser útil para conferir processamento,
legendas, áudio e verificações disponibilizadas pelo Studio. Isso não é garantia
de aprovação nem uma forma de evitar revisão: vídeos privados também podem passar
por revisão de adequação para anúncios.

## Fontes oficiais consultadas em 2026-12-02

- YouTube — políticas de monetização: https://support.google.com/youtube/answer/1311392
  (a política de conteúdo inautêntico abrange material repetitivo ou produzido em massa;
  conteúdo reutilizado é avaliado separadamente. Vídeos privados também podem receber
  revisão adicional, inclusive humana).
- YouTube — divulgação de conteúdo alterado/sintético: https://support.google.com/youtube/answer/14328491
  (exige divulgação quando IA gera ou altera significativamente conteúdo que parece real,
  como fazer uma pessoa real parecer dizer/fazer algo, alterar imagens de um evento/local
  real ou criar uma cena realista que não ocorreu. A página também inclui música gerada
  por IA quando ela é o foco principal. Roteiro, título, thumbnail, legendas e assistência
  de produção por IA, por si só, aparecem entre os exemplos que não exigem divulgação;
  a clonagem da própria voz para narração/dublagem também aparece como exemplo dispensado).
- YouTube — regras da comunidade: https://www.youtube.com/howyoutubeworks/policies/community-guidelines/
  (aplicam-se também a vídeos privados e não listados; conteúdo gerado por IA não fica isento).
- Meta — rotulagem de conteúdo gerado/manipulado por IA:
  https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/
  (a Meta descreve rótulos "AI info" para mídia gerada por IA detectada por sinais técnicos
  ou declarada pela pessoa; mídia fotorrealista ou áudio/vídeo realista pode exigir
  divulgação, e conteúdo de alto risco pode receber contexto mais proeminente).
- Instagram — diretrizes de recomendação: https://help.instagram.com/653964212890722/

Não confundir elegibilidade de monetização com direitos autorais ou diretrizes comunitárias.
Uma divulgação de IA não torna um conteúdo automaticamente permitido. Enviar primeiro
como privado/não listado pode ajudar na inspeção técnica, mas não evita revisão e não
assegura aprovação. Revalidar os links e as regras antes de cada publicação; registrar
URL, data, resumo, impacto no episódio e pessoa responsável.


## Pacote de evidências

Depois de renderizar e revisar o episódio:

```cmd
python scripts/vbp.py evidence bundle EP001
```

O ZIP inclui artefatos permitidos, hashes SHA-256, eventos filtrados por episódio,
resumos de execução e checklist. Exclui `.env`, tokens, credenciais e bancos SQLite.
O limite padrão é 2 GB. O pacote documenta o processo, mas não garante que a
plataforma reverta uma decisão ou restaure um canal.


## Registro de procedência dos ativos

Cada imagem, vídeo, áudio, música, fonte ou outro ativo usado no episódio deve
ser registrado com caminho relativo, hash, origem, autor, licença/termos e
evidência. Para mídia gerada, registrar provedor e modelo.

```cmd
python scripts/vbp.py assets init EP001
python scripts/vbp.py assets add EP001 --file imagens/cena-01.png --kind image --rights-status GENERATED --license "Termos do provedor revisados" --evidence "URL dos termos e data da revisão" --generated-by "Provedor" --model "Modelo"
python scripts/vbp.py assets check EP001
```

O check `asset_provenance` só pode ser marcado `PASS` se o registro existir,
todos os arquivos estiverem presentes e seus hashes corresponderem aos registros.
Alterar um ativo invalida a aprovação até a revisão e o novo hash.


