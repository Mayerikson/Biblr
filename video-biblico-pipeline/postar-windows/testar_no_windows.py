"""Usado por .github/workflows/pacote.yml: abre o ABRIR.bat de verdade, no Windows, com um vídeo inventado criado na hora.

python testar_no_windows.py PASTA_DO_ZIP PYTHON_INSTALADO PASTA_DO_FFMPEG
Nada daqui é salvo no repositório nem anexado à execução.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
app, python, ffmpeg = map(Path, sys.argv[1:])
work = app.parent
home, place, video = work / "usuário", work / "Saída do Drive", work / "Vídeo do gelo & água (2)"
SISTEMA = os.environ["SystemRoot"] + r"\System32"


def abrir(*lines, local=None, pasta=video):
    """Como dois cliques, ou como soltar a pasta em cima do arquivo. Sem nada do Python ou do FFmpeg no PATH."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "PY_", "PIP"))}
    env |= {"PATH": SISTEMA, "USERPROFILE": str(home), "LOCALAPPDATA": str(local or work / "vazio"), "ProgramFiles": str(work / "vazio"),
            "BIBLR_SEM_JANELA": "1", "BROWSER": "cmd /c rem %s"}
    command = f'"{SISTEMA}\\cmd.exe" /d /s /c ""{app / "ABRIR.bat"}"' + (f' "{pasta}"' if pasta else "") + '"'
    done = subprocess.run(command, env=env, cwd=work, input=("\n".join(lines) + "\n").encode("utf-8"), capture_output=True, timeout=300)
    text = (done.stdout + done.stderr).decode("utf-8", "replace")
    print("-" * 70, text, sep="\n")
    for path in home.glob("biblr-postar-erro-*.txt"):      # o defeito, por inteiro: aqui só há dados inventados
        print(path.read_text(encoding="utf-8"))
    return text


def marca(folder):
    return {p.relative_to(folder).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in folder.rglob("*") if p.is_file()}


def conferir(name, ok):
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        raise SystemExit(1)


for folder in (home, place, video, work / "vazio"):
    folder.mkdir()

said = abrir()
conferir("sem Python: diz o que instalar, com acento", "FALTA O PYTHON" in said and "https://www.python.org/downloads/" in said and "É grátis" in said)

base = python.parents[3]      # ...\Programs\Python\Python3xx\python.exe
said = abrir(local=base)
conferir("Python achado sem PATH; sem FFmpeg: diz o que baixar", "FALTA O FFMPEG" in said and "gyan.dev" in said)

shutil.copytree(ffmpeg, app / "ffmpeg" / ffmpeg.name)
os.environ["PATH"] = str(next(ffmpeg.rglob("ffmpeg.exe")).parent) + os.pathsep + os.environ["PATH"]
from test_postagem import CERTO, DADOS, SRT, personagem  # noqa: E402

personagem().save(work / "q.png")
subprocess.run(["ffmpeg", "-v", "error", "-loop", "1", "-i", str(work / "q.png"), "-t", "4", "-r", "6", "-vf", "scale=640:360",
                "-pix_fmt", "yuv420p", str(video / DADOS["arquivos"]["video"])], check=True)
for n in (1, 2, 3):
    personagem().rotate(n * 2).save(video / f"arte-{n}.png")
(video / "final.srt").write_text(SRT, encoding="utf-8")
(video / "video.json").write_text(json.dumps(DADOS, ensure_ascii=False), encoding="utf-8")
before = marca(video)

said = abrir(str(place), "3,9", local=base)
conferir("nota 3,9 trava", "Nota abaixo de 4" in said and not list(place.iterdir()))
said = abrir(*CERTO, "aprovo", local=base)
conferir("sem APROVO não sai pasta", "Sem o APROVO" in said and not list(place.iterdir()))
said = abrir(*CERTO, "APROVO", local=base)
made = place / "POSTAR-por-que-o-gelo-boia"
conferir("pasta POSTAR pronta", "PRONTO. Nada foi publicado." in said and [p.name for p in place.iterdir()] == [made.name])
conferir("arquivos certos", sorted(p.name for p in made.iterdir()) == ["1-video.mp4", "2-textos.txt", "3-capa.jpg", "4-legendas.srt", "COMO-POSTAR.txt", "nao-mexer"])
first = marca(made)
said = abrir("", local=base)
conferir("repetido: avisa e para", "ATENÇÃO" in said and "já" in said.lower() and len(list(place.iterdir())) == 1)
said = abrir("", f'"{video}"', "PREPARAR DE NOVO", *CERTO, "APROVO", local=base, pasta=None)
conferir("sem soltar a pasta, pelo caminho escrito, e com nome novo", "PRONTO" in said and (place / (made.name + "-2")).is_dir())
conferir("pasta antiga intacta", marca(made) == first)
conferir("vídeo original intacto", marca(video) == before)
left = [p.name for p in Path(os.environ["TEMP"]).glob("biblr-postar-*")]
conferir("nenhuma cópia temporária esquecida", not left)
alone = work / "sozinho"
alone.mkdir()
shutil.copy(app / "ABRIR.bat", alone)
app = alone
conferir("aberto sem extrair: explica", "Extrair Tudo" in abrir(local=base))
done = subprocess.run([str(python), "-I", "-c", "import tkinter.filedialog, tkinter; tkinter.Tk().destroy()"], capture_output=True, text=True)
conferir("este Python tem a janela de escolher pasta", done.returncode == 0)
