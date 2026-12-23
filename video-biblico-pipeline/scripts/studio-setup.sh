#!/usr/bin/env bash
# Prepare a clean Linux machine for the studio config. No keys, no paid service.
#   scripts/studio-setup.sh base [llm] [images] [voice]
set -euo pipefail
cd "$(dirname "$0")/.."

SD_TAG="@SDTAG@"
SD_ZIP="@SDZIP@"
SD_SHA="@SDSHA@"
WEIGHTS="https://huggingface.co/manishdashsharma/flux2-klein-4b-gguf/resolve/@REV@"
LLM="${STUDIO_LLM:-qwen2.5:14b}"

fetch() { # url file sha256
  curl -sSfL --retry 4 --retry-delay 5 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c -
}

for part in "$@"; do case "$part" in
base)
  sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg fonts-dejavu-core > /dev/null
  pip install -q -e .
  [ -f config/pipeline.toml ] || cp config/pipeline.studio.example.toml config/pipeline.toml
  [ -f config/autonomia.toml ] || cp config/autonomia.example.toml config/autonomia.toml
  sed -i "s/^kokoro_voz = .*/kokoro_voz = \"${EP_VOICE:-pm_alex}\"/" config/pipeline.toml ;;
llm)
  curl -fsSL https://ollama.com/install.sh | sh > /dev/null
  sudo systemctl stop ollama || true
  OLLAMA_CONTEXT_LENGTH="${OLLAMA_CONTEXT_LENGTH:-8192}" nohup ollama serve > /tmp/ollama.log 2>&1 &
  for _ in $(seq 60); do curl -sf http://127.0.0.1:11434/api/version > /dev/null && break; sleep 1; done
  ollama pull "$LLM" > /dev/null ;;
images)
  mkdir -p tools/sd tools/flux
  fetch "https://github.com/leejet/stable-diffusion.cpp/releases/download/$SD_TAG/$SD_ZIP" tools/sd.zip "$SD_SHA"
  unzip -qo tools/sd.zip -d tools/sd
@WEIGHTS@
  server=$(find "$PWD/tools/sd" -name sd-server -type f | head -1); chmod +x "$server"
  LD_LIBRARY_PATH="$(dirname "$server")" nohup "$server" --listen-ip 127.0.0.1 --listen-port 7860 \
    --diffusion-model tools/flux/flux-2-klein-4b-q4_0.gguf --llm tools/flux/Qwen3-4B-Q4_K_S.gguf \
    --vae tools/flux/flux2-vae.safetensors --cfg-scale 1.0 --steps 4 --diffusion-fa > /tmp/sd-server.log 2>&1 &
  for _ in $(seq 120); do curl -sf http://127.0.0.1:7860/sdapi/v1/sd-models > /dev/null && break; sleep 2; done
  curl -sf http://127.0.0.1:7860/sdapi/v1/sd-models > /dev/null || { tail -20 /tmp/sd-server.log; exit 1; } ;;
voice)
  pip install -q -e ".[voz-local]"
  python scripts/vbp.py voice setup-kokoro ;;
*) echo "parte desconhecida: $part" >&2; exit 2 ;;
esac; done
