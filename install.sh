#!/bin/sh
# Plumbline installer for macOS and Linux. Run `sh install.sh --help`.
# Keep in step with install.ps1: same flags, same --dry-run output, same .env
# (scripts/test_install_parity.py compares them in CI).
set -eu

# The release job sets this to the tag the script was published with.
PLUMBLINE_VERSION=latest
REPO=AaronProbha18/Plumbline
CONF="$HOME/.plumbline"

usage() {
  cat <<'EOF'
Usage: sh install.sh [options]

Installs and starts Plumbline from the published image. Needs Docker with
Compose. Writes ~/.plumbline/.env on the first run only; a re-run upgrades
the image and keeps your settings and documents.

Options:
  --model ID          chat model, e.g. ollama:llama3.1:8b (default: chosen by GPU and RAM)
  --gpu KIND          none, nvidia or apple (default: detected)
  --ram-gb N          RAM in GB (default: detected)
  --ollama WHERE      host or bundled (default: host Ollama if a container can reach it)
  --os NAME           macos, linux or windows (default: detected)
  --no-open           do not open the browser
  --dry-run           print the plan and change nothing
  -h, --help          show this help

Environment:
  PLUMBLINE_BASE_URL  where to fetch compose.install.yml and install-defaults.json
                      (default: this script's release on GitHub)
EOF
}

die() { echo "$*" >&2; exit 1; }
say() { printf '%s\n' "$*"; }

DRY=0 OPEN=1 MODEL='' GPU='' RAM='' OLLAMA='' OS=''
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --no-open) OPEN=0 ;;
    -h | --help) usage; exit 0 ;;
    --model | --gpu | --ram-gb | --ollama | --os)
      [ $# -ge 2 ] || { echo "Missing value for $1 (see --help)" >&2; exit 2; }
      case "$1" in
        --model) MODEL=$2 ;;
        --gpu) GPU=$2 ;;
        --ram-gb) RAM=$2 ;;
        --ollama) OLLAMA=$2 ;;
        --os) OS=$2 ;;
      esac
      shift
      ;;
    *) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done
case "$GPU" in '' | none | nvidia | apple) ;; *) echo "--gpu must be none, nvidia or apple" >&2; exit 2 ;; esac
case "$OLLAMA" in '' | host | bundled) ;; *) echo "--ollama must be host or bundled" >&2; exit 2 ;; esac
case "$OS" in '' | macos | linux | windows) ;; *) echo "--os must be macos, linux or windows" >&2; exit 2 ;; esac
case "$RAM" in *[!0-9]*) echo "--ram-gb must be a whole number" >&2; exit 2 ;; esac

# https for any host; http only for localhost, 127.0.0.1 or [::1]. Parsed, not prefix-matched,
# so http://localhost.evil.com and http://localhost@evil.com fail. Keep in step with install.ps1.
valid_base_url() {
  case $1 in
    http://*) scheme=http rest=${1#http://} ;;
    https://*) scheme=https rest=${1#https://} ;;
    *) return 1 ;;
  esac
  auth=${rest%%[/?#]*}
  case $auth in '' | *@* | *\\* | *[[:space:]]*) return 1 ;; esac
  case $auth in
    \[*\]*) host=${auth%%]*}] ;;
    *) host=${auth%%:*} ;;
  esac
  port=${auth#"$host"}
  case $port in '') ;; :*) case ${port#:} in '' | *[!0-9]*) return 1 ;; esac ;; *) return 1 ;; esac
  [ -n "$host" ] || return 1
  [ "$scheme" = https ] && return 0
  case $host in localhost | 127.0.0.1 | '[::1]') return 0 ;; esac
  return 1
}
if [ -n "${PLUMBLINE_BASE_URL:-}" ] && ! valid_base_url "$PLUMBLINE_BASE_URL"; then
  echo "PLUMBLINE_BASE_URL must be https://, or http:// only for localhost, 127.0.0.1 or [::1]." >&2
  exit 2
fi

# --- Docker -----------------------------------------------------------------
need_docker() {
  docker version >/dev/null 2>&1 ||
    die "Docker is not installed or not running. Install and start it: https://docs.docker.com/get-docker/"
  docker compose version >/dev/null 2>&1 ||
    die "Docker Compose v2 is required. See https://docs.docker.com/compose/install/"
}
[ "$DRY" = 1 ] || need_docker

# --- Defaults file (JSON, one key per line; read with sed, so no jq needed) ---
SELF_DIR=$(cd "$(dirname "$0")" 2>/dev/null && pwd || echo .)
if [ -n "${PLUMBLINE_BASE_URL:-}" ]; then
  BASE=$PLUMBLINE_BASE_URL
elif [ "$PLUMBLINE_VERSION" = latest ]; then
  BASE="https://github.com/$REPO/releases/latest/download"
else
  BASE="https://github.com/$REPO/releases/download/$PLUMBLINE_VERSION"
fi
if [ -f "$SELF_DIR/install-defaults.json" ] && [ -f "$SELF_DIR/compose.install.yml" ]; then
  SRC=$SELF_DIR # run from a checkout or a download folder
else
  SRC=$(mktemp -d)
  trap 'rm -rf "$SRC"' EXIT
  for f in install-defaults.json compose.install.yml; do
    curl -fsSL "$BASE/$f" -o "$SRC/$f" || die "Could not download $BASE/$f"
  done
fi
DEFAULTS=$SRC/install-defaults.json
jstr() { sed -n "s/^ *\"$1\": *\"\(.*\)\",\{0,1\}\$/\1/p" "$DEFAULTS" | head -n 1; }
jnum() { sed -n "s/^ *\"$1\": *\([0-9][0-9]*\),\{0,1\}\$/\1/p" "$DEFAULTS" | head -n 1; }
GPU_MODEL=$(jstr gpu_model) CPU_MODEL=$(jstr cpu_model) EMB_MODEL=$(jstr embedding_model)
EMB_DIM=$(jnum embedding_dim) MIN_RAM=$(jnum min_ram_gb_for_gpu_model)
TEMPLATE=$(sed -n '/"env_template": \[/,/\]/{/\[/d;/\]/d;s/^ *"//;s/",\{0,1\}$//;p;}' "$DEFAULTS")

# --- Detection ----------------------------------------------------------------
if [ -z "$OS" ]; then
  case "$(uname -s)" in
    Darwin) OS=macos ;;
    Linux) OS=linux ;;
    *) die "This script is for macOS and Linux. On Windows, use install.ps1." ;;
  esac
fi
if [ -z "$RAM" ]; then
  # Rounded to the nearest GB: a "16 GB" laptop reports a little under 16.
  if [ "$OS" = macos ]; then
    RAM=$(($(sysctl -n hw.memsize) / 1073741824))
  else
    RAM=$(($(sed -n 's/^MemTotal: *\([0-9]*\) kB$/\1/p' /proc/meminfo) + 524288))
    RAM=$((RAM / 1048576))
  fi
fi
if [ -z "$GPU" ]; then
  GPU=none
  if [ "$OS" = macos ]; then
    [ "$(uname -m)" = arm64 ] && GPU=apple
  elif nvidia-smi -L >/dev/null 2>&1; then
    GPU=nvidia
  fi
fi

HOST_URL=http://host.docker.internal:11434
BUNDLED_URL=http://ollama:11434
KEEP=0
if [ -f "$CONF/.env" ]; then
  # Re-run: provider and models come from the existing config.
  KEEP=1
  # Every key the compose file needs is a key of the .env template. Never edit the file.
  for key in $(echo "$TEMPLATE" | sed 's/=.*//'); do
    grep -q "^$key=" "$CONF/.env" ||
      die "Existing ~/.plumbline/.env is missing $key. Add it, or delete the file to start over. Nothing was changed."
  done
  LLM=$(sed -n 's/^PLUMBLINE_LLM=//p' "$CONF/.env")
  EMB=$(sed -n 's/^PLUMBLINE_EMBEDDINGS=//p' "$CONF/.env")
  URL=$(sed -n 's/^PLUMBLINE_MODEL_BASE_URL=//p' "$CONF/.env")
  [ "$URL" = "$BUNDLED_URL" ] && OLLAMA=bundled || OLLAMA=host
  OLLAMA_WHY="from the existing config"
else
  if [ -z "$OLLAMA" ]; then
    [ "$DRY" = 1 ] && need_docker
    CURL_IMAGE=$(sed -n 's/^ *image: \(curlimages\/curl[^ ]*\).*/\1/p' "$SRC/compose.install.yml")
    if docker run --rm --add-host host.docker.internal:host-gateway "$CURL_IMAGE" \
      -fsS -m 5 "$HOST_URL/api/tags" >/dev/null 2>&1; then
      OLLAMA=host OLLAMA_WHY="reachable from a container"
    elif curl -fsS -m 5 http://localhost:11434/api/tags >/dev/null 2>&1; then
      [ "$OS" = macos ] &&
        die "Ollama is running but containers cannot reach it. Set OLLAMA_HOST=0.0.0.0, restart Ollama, then run this again."
      OLLAMA=bundled OLLAMA_WHY="host Ollama is not reachable from a container (it listens on 127.0.0.1 only)"
    else
      [ "$OS" = macos ] &&
        die "Plumbline needs Ollama running natively on a Mac so it can use the GPU: install it from https://ollama.com/download, start it, then run this again."
      OLLAMA=bundled OLLAMA_WHY="no Ollama found on this machine"
    fi
  else
    OLLAMA_WHY="set by --ollama"
  fi
  if [ "$OLLAMA" = host ]; then URL=$HOST_URL; else URL=$BUNDLED_URL; fi
fi

# A GPU Ollama can use: Apple Silicon only natively, NVIDIA anywhere.
USABLE=0
case "$GPU" in nvidia) USABLE=1 ;; apple) [ "$OLLAMA" = host ] && USABLE=1 ;; esac

if [ "$KEEP" = 0 ]; then
  if [ -n "$MODEL" ]; then
    LLM=$MODEL WHY="set by --model"
  elif [ "$USABLE" = 1 ] && [ "$RAM" -ge "$MIN_RAM" ]; then
    LLM=$GPU_MODEL WHY="usable GPU ($GPU) and $RAM GB RAM, at least $MIN_RAM GB"
  elif [ "$USABLE" = 1 ]; then
    LLM=$CPU_MODEL WHY="$RAM GB RAM is below $MIN_RAM GB"
  else
    LLM=$CPU_MODEL WHY="no usable GPU found"
  fi
  EMB=$EMB_MODEL
fi

PROFILE=''
if [ "$OLLAMA" = bundled ]; then
  if [ "$GPU" = nvidia ]; then PROFILE=bundled-nvidia; else PROFILE=bundled; fi
fi

say "Detected: os=$OS, ram=$RAM GB, gpu=$GPU"
say "Ollama: $OLLAMA ($OLLAMA_WHY)"
if [ "$KEEP" = 1 ]; then
  say "Config: keeping existing ~/.plumbline/.env"
  say "Chat model: $LLM"
else
  say "Chat model: $LLM ($WHY)"
fi
say "Embedding model: $EMB (dimension $EMB_DIM)"

if [ "$DRY" = 1 ]; then
  say "Dry run: nothing will be changed. A real run would:"
  say "  1. write compose.install.yml to ~/.plumbline/compose.yml"
  if [ "$KEEP" = 1 ]; then
    say "  2. keep ~/.plumbline/.env as it is"
  else
    say "  2. create ~/.plumbline/.env (readable only by you) with:"
    echo "$TEMPLATE" | sed -e "s|{llm}|$LLM|" -e "s|{embeddings}|$EMB|" \
      -e "s|{embedding_dim}|$EMB_DIM|" -e "s|{model_base_url}|$URL|" \
      -e 's|{db_password}|<generated>|' -e 's|^|       |'
  fi
  say "  3. pull the images and models (compose profile: ${PROFILE:-none})"
  say "  4. start Plumbline and wait for http://localhost:8000/health"
  exit 0
fi

# --- Install ------------------------------------------------------------------
mkdir -p "$CONF"
chmod 700 "$CONF"
cp "$SRC/compose.install.yml" "$CONF/compose.yml"
if [ "$KEEP" = 0 ]; then
  PASSWORD=$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)
  (
    umask 077
    echo "$TEMPLATE" | sed -e "s|{llm}|$LLM|" -e "s|{embeddings}|$EMB|" \
      -e "s|{embedding_dim}|$EMB_DIM|" -e "s|{model_base_url}|$URL|" \
      -e "s|{db_password}|$PASSWORD|" >"$CONF/.env"
  ) || { rm -f "$CONF/.env"; die "Could not write $CONF/.env"; }
  chmod 600 "$CONF/.env"
fi

if [ "$PLUMBLINE_VERSION" != latest ] && [ -z "${PLUMBLINE_TAG:-}" ]; then
  PLUMBLINE_TAG=${PLUMBLINE_VERSION#v}
  export PLUMBLINE_TAG
fi
dc() {
  if [ -n "$PROFILE" ]; then
    docker compose -f "$CONF/compose.yml" --profile "$PROFILE" "$@"
  else
    docker compose -f "$CONF/compose.yml" "$@"
  fi
}

say "Pulling images (this can take a while the first time)..."
dc pull
say "Pulling models..."
dc run --rm models
dc up -d

say "Waiting for Plumbline to start..."
i=0
until curl -fsS http://localhost:8000/health >/dev/null 2>&1; do
  i=$((i + 1))
  [ "$i" -lt 60 ] || die "Plumbline did not become healthy in 2 minutes. See: docker compose -f ~/.plumbline/compose.yml logs app"
  sleep 2
done
say "Plumbline is running at http://localhost:8000"
if [ "$OPEN" = 1 ]; then
  if [ "$OS" = macos ]; then open http://localhost:8000
  else xdg-open http://localhost:8000
  fi >/dev/null 2>&1 || true
fi
