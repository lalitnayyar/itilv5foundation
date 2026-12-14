#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
OPTIONS=(update --pull)
while [ "$#" -gt 0 ]; do
    case "$1" in
        --no-cache) OPTIONS+=(--no-cache) ;;
        --yes) OPTIONS+=(--yes) ;;
        --port|--bind|--mode)
            [ "$#" -ge 2 ] && [ -n "$2" ] || { printf 'ERROR: %s requires a value.\n' "$1" >&2; exit 1; }
            OPTIONS+=("$1" "$2"); shift ;;
        --help|-h)
            printf 'Usage: bash scripts/patch.sh [--no-cache] [--yes] [--port N|auto] [--bind IP] [--mode direct|traefik]\nChecks source VERSION, then runs deploy.sh update --pull.\nAlready-current commits skip pull and preserve local edits; actual updates require a clean checkout.\nUse bash scripts/fix-install.sh --repo "$PWD" --check for a dirty older checkout; --apply explicitly preserves work with a retained recovery stash.\n--yes grants no broad cleanup: this wrapper never runs clean-redeploy.\n'
            exit 0 ;;
        *) printf 'ERROR: Unknown option %s. Run: bash scripts/patch.sh --help\n' "$1" >&2; exit 1 ;;
    esac
    shift
done
[ -f VERSION ] || { printf 'ERROR: VERSION missing. Restore the complete Git checkout.\n' >&2; exit 1; }
VERSION_NOW="$(tr -d '\r\n' < VERSION)"
[[ "$VERSION_NOW" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]] || { printf 'ERROR: VERSION is invalid; correct it before patching.\n' >&2; exit 1; }
printf 'Patch check: current source VERSION=%s\nDeployed container/image labels and the latest main commit will be checked by deploy.sh.\n' "$VERSION_NOW"
exec bash "$ROOT/scripts/deploy.sh" "${OPTIONS[@]}"
