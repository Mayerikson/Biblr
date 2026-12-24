#!/usr/bin/env bash
# Prepare a clean Linux machine for the studio config. No keys, no paid service.
#   scripts/studio-setup.sh base [llm] [images] [eyes] [voice]
set -euo pipefail
cd "$(dirname "$0")/.."

SD_TAG="master-1299-3972554"
SD_ZIP="sd-master-3972554-bin-Linux-Ubuntu-24.04-x86_64.zip"
SD_SHA="aaa22de090295545cb42ebf07f9e47b1176071e92afdd185ad9ac99d94c922d3"
WEIGHTS="https://huggingface.co/manishdashsharma/flux2-klein-4b-gguf/resolve/37899b123f28719962abcbd2a259eef6fd28c787"
LLM="${STUDIO_LLM:-gemma4:12b}"

fetch() { # url file sha256
  curl -sSfL --retry 4 --retry-delay 5 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c -
}

for part in "$@"; do case "$part" in
base)
  sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg fonts-dejavu-core hunspell hunspell-pt-br > /dev/null
  pip install -q -e ".[imagens]"
  [ -f config/pipeline.toml ] || cp config/pipeline.studio.example.toml config/pipeline.toml
  [ -f config/autonomia.toml ] || cp config/autonomia.example.toml config/autonomia.toml
  sed -i "s/^modelo = .*/modelo = \"$LLM\"/" config/pipeline.toml
  sed -i "s/^inspetor_modelo = .*/inspetor_modelo = \"$LLM\"/" config/pipeline.toml
  sed -i "s/^kokoro_voz = .*/kokoro_voz = \"${EP_VOICE:-auto}\"/" config/pipeline.toml
  if [ "${EP_FORMAT:-horizontal}" = vertical ]; then python scripts/studio.py vertical; fi ;;
llm|eyes)
  curl -fsSL https://ollama.com/install.sh | sh > /dev/null
  sudo systemctl stop ollama || true
  # Free the memory right after each answer: the image engine shares this machine.
  [ "$part" = eyes ] && export OLLAMA_KEEP_ALIVE=0
  OLLAMA_CONTEXT_LENGTH="${OLLAMA_CONTEXT_LENGTH:-8192}" nohup ollama serve > /tmp/ollama.log 2>&1 &
  for _ in $(seq 60); do curl -sf http://127.0.0.1:11434/api/version > /dev/null && break; sleep 1; done
  ollama pull "$LLM" > /dev/null ;;
images)
  mkdir -p tools/sd tools/flux
  fetch "https://github.com/leejet/stable-diffusion.cpp/releases/download/$SD_TAG/$SD_ZIP" tools/sd.zip "$SD_SHA"
  unzip -qo tools/sd.zip -d tools/sd
  fetch "$WEIGHTS/flux-2-klein-4b-q4_0.gguf" tools/flux/flux-2-klein-4b-q4_0.gguf \
    9c5939d55e3ac76e3a700029770fcc5e1b873d12c2a6d22c6c3fec217488e718
  fetch "$WEIGHTS/Qwen3-4B-Q4_K_S.gguf" tools/flux/Qwen3-4B-Q4_K_S.gguf \
    78cea0ccfd5fd7af5761f7dfdeebd2ec8f04328be0f1e6f70e2213a6f1309bc9
  fetch "$WEIGHTS/flux2-vae.safetensors" tools/flux/flux2-vae.safetensors \
    868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3
  server=$(find "$PWD/tools/sd" -name sd-server -type f | head -1); chmod +x "$server"
  LD_LIBRARY_PATH="$(dirname "$server")" nohup "$server" --listen-ip 127.0.0.1 --listen-port 7860 \
    --diffusion-model tools/flux/flux-2-klein-4b-q4_0.gguf --llm tools/flux/Qwen3-4B-Q4_K_S.gguf \
    --vae tools/flux/flux2-vae.safetensors --cfg-scale 1.0 --steps 4 --diffusion-fa --vae-tiling > /tmp/sd-server.log 2>&1 &
  for _ in $(seq 120); do curl -sf http://127.0.0.1:7860/sdapi/v1/sd-models > /dev/null && break; sleep 2; done
  curl -sf http://127.0.0.1:7860/sdapi/v1/sd-models > /dev/null || { tail -20 /tmp/sd-server.log; exit 1; } ;;
voice)
  pip install -q -e ".[imagens,voz-local]"
  python scripts/vbp.py voice setup-kokoro ;;
*) echo "parte desconhecida: $part" >&2; exit 2 ;;
esac; done
