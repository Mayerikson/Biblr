# Biblr PR #78 — Validação Windows 10 nativa

Pacote separado do repositório para o commit
`055cd3590373c2859cbe08e57a43d6dfe7ffdbb1`. Inclui
`Validar-Biblr-Windows.ps1` e o auxiliar local `runner.py`. Ambos precisam
permanecer na mesma pasta. Nenhum runner do GitHub é disparado.

## Preparação

1. Extraia o ZIP fora do checkout e da biblioteca Charon. Tenha um checkout Windows nativo do repositório com o HEAD exato. O pacote não faz checkout, fetch, commit, push ou merge.
2. Tenha Git, Python 3.12 ou superior, pytest, Pillow, tzdata, FFmpeg e FFprobe instalados. Use os requisitos de desenvolvimento do commit. Se usar um ambiente virtual, passe o caminho completo de `python.exe` em `-Python`. Instale as dependências antes de desconectar a rede.
3. Use uma pasta existente em volume local fixo NTFS para as evidências. Ela precisa ficar fora do checkout e não deve estar sob um link ou junction. Por padrão é usada a pasta temporária do Windows.
4. Desconecte a rede, inclusive VPN e interfaces virtuais ativas, e mantenha-a desconectada até terminar. O pacote verifica as interfaces e interrompe se detectar uma interface não loopback ativa. Ele não altera a configuração da rede. Use uma conta que já possa criar os links necessários aos testes. Se um caso for pulado por privilégio ou capacidade do filesystem, o resultado será NOT_RUN.

No PowerShell, a partir da pasta do pacote, ajuste os caminhos para o seu computador:

```powershell
.\Validar-Biblr-Windows.ps1 -Repository 'C:\Projetos\Biblr' -EvidenceRoot 'C:\Evidencias'
```

Exemplo com interpretador específico:

```powershell
.\Validar-Biblr-Windows.ps1 -Repository 'C:\Projetos\Biblr' -EvidenceRoot 'C:\Evidencias' -Python 'C:\venvs\biblr\Scripts\python.exe'
```

Se o PowerShell bloquear a execução por política local, utilize o método aprovado na máquina para executar scripts. O pacote não muda políticas do sistema.

## Proteção dos originais

O script usa Git em leitura para conferir o commit e exportar somente a
árvore **versionada** de `video-biblico-pipeline` a uma nova pasta.
Arquivos não rastreados ou ignorados, bibliotecas de voz, credenciais e
configurações locais ficam no checkout. A extração rejeita entradas
redirecionadas, caminhos inseguros e caminhos reservados de arquivos
locais. Os testes usam apenas a cópia e diretórios de fixtures separados.
O ambiente do processo de testes é limitado e o auxiliar instala uma
trava de sockets Python, além da exigência de rede desconectada. Os testes
podem produzir mídia sintética descartável para verificar o FFmpeg.
Nenhuma narração real, chamada a provedor ou consumo de créditos faz
parte da execução.

O pacote interrompe antes dos testes diante de caminho inseguro, commit
divergente, rede ativa ou dependência ausente. Se o grupo focado não
passar integralmente, a suíte completa fica NOT_RUN. HEAD e estado Git do
checkout original são conferidos novamente no fim.

## Evidências e códigos de saída

Cada execução em um caminho seguro cria uma pasta exclusiva
`Biblr-PR78-Windows-...`. Ela contém:

- `RELATORIO.md` com o resumo PASS, FAIL e NOT_RUN.
- `ambiente.txt` com Windows/build, Python, SQLite, ferramentas, filesystem, commit e SHA-256 do arquivo exportado.
- `focados.log`, `focados.xml` e `focados.md` para os 60 testes focados, com resultados individuais de links, sentinelas, concorrência e recuperação das fichas, cache MP3/WAV, SHA-256 e reservas SQLite.
- `completa.log`, `completa.xml` e `completa.md` para a suíte de 419 testes, quando liberada pelo foco.
- `git-diff-check.log` e evidências de extração. A cópia descartável e os diretórios temporários ficam na pasta da execução para diagnóstico.

**0** significa PASS em todos os grupos executados e previstos. **1**
significa FAIL em pelo menos uma verificação ou pré-requisito. **2**
significa que restaram verificações NOT_RUN. Um teste pulado permanece
NOT_RUN, mesmo que o pytest retorne 0. Uma falha antes de confirmar um
destino seguro é exibida somente no console.

Devolva `RELATORIO.md`, `ambiente.txt`, os relatórios `focados.md` e
`completa.md` e, para qualquer FAIL ou NOT_RUN, o log e XML
correspondentes. O teste de identidade MP3/WAV observa o arquivo e o hash
na fronteira da chamada ao FFmpeg. A suíte completa também exerce FFmpeg
real com fixtures. Não é necessário enviar áudios, credenciais ou a
cópia do código.

## Estado da preparação

O auxiliar foi exercitado em Linux para extrair a árvore do commit,
rejeitar entradas inseguras e classificar resultados JUnit. O script
PowerShell e a validação nativa Windows ainda estão NOT_RUN.

## Testes incluídos no ZIP

`tests-de-referencia/` contém os seis módulos focados, byte a byte do
commit indicado. Eles permitem conferir o conteúdo do pacote, incluindo
filesystem, links, concorrência, recuperação, cache e SQLite. A execução
usa os módulos da árvore exportada localmente do commit, junto com as
fixtures e dependências corretas. Os arquivos de referência no ZIP ficam
fora do caminho de coleta do pytest.

## Verificação do ZIP baixado

Compare o digest do pacote com `BIBLR-PR78-Windows10.zip.sha256` antes de extrair.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\BIBLR-PR78-Windows10.zip'
```

SHA-256 esperado: `3bfed7872e170ffa8c4acda3ecc135199bf72b1d59085377d02b5c74cd4da554`.
