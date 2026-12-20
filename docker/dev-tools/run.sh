#!/bin/sh
set -eu

usage() {
    cat <<'USAGE'
使い方: ./docker/dev-tools/run.sh [--repo ディレクトリ] [--gh-config ディレクトリ] [--] コマンド [引数...]
  --repo       リポジトリのマウント元（既定: このスクリプトから見たリポジトリ）
  --gh-config  GitHub CLI 設定ディレクトリ（既定: ${GH_CONFIG_DIR:-$HOME/.config/gh}）
USAGE
}

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$script_dir/../.." && pwd)
gh_config=${GH_CONFIG_DIR:-"$HOME/.config/gh"}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --repo|--gh-config)
            option=$1
            if [ "$#" -lt 2 ]; then usage >&2; exit 2; fi
            if [ "$option" = --repo ]; then repo=$2; else gh_config=$2; fi
            shift 2
            ;;
        --) shift; break ;;
        --help|-h) usage; exit 0 ;;
        *) break ;;
    esac
done
if [ "$#" -eq 0 ]; then usage; exit 2; fi
if [ ! -d "$repo" ] || [ ! -d "$gh_config" ]; then
    printf '%s\n' 'リポジトリまたは GitHub CLI 設定ディレクトリが存在しません。' >&2
    exit 2
fi
repo=$(CDPATH= cd -- "$repo" && pwd)
gh_config=$(CDPATH= cd -- "$gh_config" && pwd)
exec docker run --rm \
    --user "$(id -u):$(id -g)" \
    --mount "type=bind,src=$repo,dst=/workspace" \
    --mount "type=bind,src=$gh_config,dst=/github-auth,readonly" \
    -e HOME=/tmp -e GH_CONFIG_DIR=/github-auth \
    -e GIT_CONFIG_COUNT=2 \
    -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/workspace \
    -e GIT_CONFIG_KEY_1=credential.helper -e 'GIT_CONFIG_VALUE_1=!gh auth git-credential' \
    -w /workspace miohiki-dev-tools:1 "$@"
