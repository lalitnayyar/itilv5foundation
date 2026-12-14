#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Requires Bash, git, Docker Engine/Desktop and Docker Compose v2. No remote SSH.
set -Eeuo pipefail
# Prevent Git Bash from translating container paths such as /dev/null.
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCKER_ROOT="$ROOT"
# Native Windows Docker needs C:/... paths when automatic conversion is disabled.
if command -v cygpath >/dev/null 2>&1; then DOCKER_ROOT="$(cygpath -m "$ROOT")"; fi
cd "$ROOT"
PROJECT=itilv5foundation
COMMAND=install
COMMAND_SET=0
PULL=0
NO_CACHE=0
YES=0
WAIT_TIMEOUT="${DEPLOY_WAIT_TIMEOUT:-120}"

usage() {
    cat <<'HELP'
Usage: bash scripts/deploy.sh [install|update|status|logs|stop|clean-redeploy] [options]

install          Build source and recreate this app; safe to repeat on an installed app.
update           Fetch origin/main, compare commits, pull --ff-only, rebuild and recreate.
status           Show source/deployed versions and Compose status.
logs             Follow the last 100 log lines (Ctrl+C to leave).
stop             Stop this app without removing its containers or images.
clean-redeploy   Confirm, remove ONLY this Compose app's containers/labeled images,
                 then build and deploy again. Browser progress stays on each device.

--pull           Fetch/fast-forward latest main before install/clean-redeploy too.
--no-cache       Rebuild without cached build layers (install/update/clean-redeploy).
--yes            Skip ONLY clean-redeploy's application-specific confirmation.
--help, -h       Show this help without requiring Docker.

Default: install. Existing .env is never overwritten. VERSION controls the image tag.
Updates require a clean main branch; no reset, force-pull or forced image deletion.
Requires Compose 'up --wait --wait-timeout'. Set DEPLOY_WAIT_TIMEOUT=180 if needed.
Examples:
  bash scripts/deploy.sh install
  bash scripts/deploy.sh update --no-cache
  bash scripts/deploy.sh clean-redeploy --yes --no-cache
HELP
}

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
on_error() {
    local code="$1" line="$2"
    trap - ERR
    printf '\nDeployment command failed (exit %s, line %s). Nothing is reset or pruned.\n' "$code" "$line" >&2
    printf 'Next steps from the repository directory:\n  git status --short\n  git fetch origin main\n  docker info\n  bash scripts/deploy.sh status\n  bash scripts/deploy.sh logs\nThen resolve the reported error and retry the same command.\n' >&2
    exit "$code"
}
trap 'on_error "$?" "$LINENO"' ERR

while [ "$#" -gt 0 ]; do
    case "$1" in
        install|update|status|logs|stop|clean-redeploy)
            [ "$COMMAND_SET" -eq 0 ] || fail 'Specify exactly one command. Try --help.'
            COMMAND="$1"; COMMAND_SET=1 ;;
        --pull) PULL=1 ;;
        --no-cache) NO_CACHE=1 ;;
        --yes) YES=1 ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Unknown argument: $1. Run: bash scripts/deploy.sh --help" ;;
    esac
    shift
done
case "$COMMAND" in
    status|logs|stop)
        [ "$PULL" -eq 0 ] && [ "$NO_CACHE" -eq 0 ] && [ "$YES" -eq 0 ] || fail 'Build/cleanup flags apply only to install, update or clean-redeploy.' ;;
esac
[[ "$WAIT_TIMEOUT" =~ ^[1-9][0-9]*$ ]] || fail 'DEPLOY_WAIT_TIMEOUT must be a positive integer, e.g. DEPLOY_WAIT_TIMEOUT=180 bash scripts/deploy.sh install.'
for tool in bash git docker; do
    command -v "$tool" >/dev/null 2>&1 || fail "Missing $tool. Install Bash and git plus Docker Engine on Linux or Docker Desktop on macOS/Windows, then run: bash scripts/deploy.sh $COMMAND"
done
[ -f compose.yaml ] && [ -f Dockerfile ] && [ -f VERSION ] || fail 'Run this script from a complete repository with compose.yaml, Dockerfile and VERSION.'
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail 'This directory must be a Git checkout. Clone https://github.com/lalitnayyar/itilv5foundation.git and rerun.'
docker compose version >/dev/null 2>&1 || fail 'Docker Compose v2 is missing. Install/update the Docker Compose plugin or Docker Desktop; verify: docker compose version'
docker info >/dev/null 2>&1 || fail 'Cannot access Docker. Linux: sudo systemctl start docker; then configure authorized Docker access. macOS/Windows: start Docker Desktop (WSL integration if using WSL). Verify: docker info; then retry.'
case "$COMMAND" in
    install|update|clean-redeploy)
        UP_HELP="$(docker compose up --help)"
        printf '%s\n' "$UP_HELP" | grep -q -- '--wait-timeout' || fail 'Compose is too old for up --wait --wait-timeout. Upgrade the Compose v2 plugin/Docker Desktop; verify: docker compose up --help'
        printf '%s\n' "$UP_HELP" | grep -q -- '--wait ' || fail 'Compose up --wait is required. Upgrade Docker Compose v2; verify: docker compose up --help' ;;
esac

configure_compose() {
    COMPOSE=(docker compose --project-directory "$DOCKER_ROOT" --file "$DOCKER_ROOT/compose.yaml" --project-name "$PROJECT")
    if [ -f "$ROOT/.env" ]; then COMPOSE+=(--env-file "$DOCKER_ROOT/.env"); fi
}
read_source_version() {
    APP_VERSION="$(tr -d '\r\n' < VERSION)"
    [[ "$APP_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]] && [ "${#APP_VERSION}" -le 128 ] || fail 'VERSION must contain a Docker-tag-safe version such as 2.0.0 or 2.0.1-rc.1. Correct VERSION and retry.'
    VCS_REF="$(git rev-parse --verify HEAD 2>/dev/null || printf 'unknown')"
    export APP_VERSION VCS_REF
}
show_versions() {
    printf '\nSource VERSION: %s; source commit: %s\n' "$APP_VERSION" "$VCS_REF"
    local containers images id
    containers="$("${COMPOSE[@]}" ps --all --quiet)"
    if [ -n "$containers" ]; then
        printf 'Existing installed app containers (container labels describe the deployed build):\n'
        while IFS= read -r id; do
            [ -n "$id" ] || continue
            docker inspect --format '  {{.Name}} | image={{.Config.Image}} | version={{index .Config.Labels "org.opencontainers.image.version"}} | revision={{index .Config.Labels "org.opencontainers.image.revision"}} | state={{.State.Status}} | {{if .State.Health}}health={{.State.Health.Status}}{{end}}' "$id"
        done <<< "$containers"
    else
        printf 'No existing containers installed for Compose project %s.\n' "$PROJECT"
    fi
    images="$(docker image ls --filter "label=io.itilv5foundation.application=$PROJECT" --quiet | sort -u)"
    if [ -n "$images" ]; then
        printf 'Local application images (not necessarily currently deployed):\n'
        while IFS= read -r id; do
            [ -n "$id" ] || continue
            docker image inspect --format '  {{.Id}} | tags={{join .RepoTags ","}} | version={{index .Config.Labels "org.opencontainers.image.version"}} | revision={{index .Config.Labels "org.opencontainers.image.revision"}}' "$id"
        done <<< "$images"
    fi
}

fast_forward_main() {
    local branch counts local_head remote_head dirty
    printf '\nFetching GitHub origin/main (no local files are changed by fetch)...\n'
    git remote get-url origin >/dev/null 2>&1 || fail 'Git remote origin is missing. Configure the correct GitHub remote, then run: git fetch origin main'
    git fetch origin main
    local_head="$(git rev-parse --verify HEAD)"
    remote_head="$(git rev-parse --verify origin/main)"
    counts="$(git rev-list --left-right --count HEAD...origin/main)"
    printf 'Repository HEAD: %s\nGitHub origin/main: %s\nCommit difference (local-only remote-only): %s\n' "$local_head" "$remote_head" "$counts"
    dirty="$(git status --porcelain)"
    [ -z "$dirty" ] || fail "Refusing pull: working tree is dirty, including untracked files. Run git status --short; commit your intended changes or move local files outside the checkout, then rerun. Do not force/reset. Ensure .env is ignored by Git."
    branch="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
    [ "$branch" = main ] || fail 'Refusing pull outside branch main. Preserve changes first; use git switch main for updates. For a rollback checkout, use install WITHOUT --pull.'
    git pull --ff-only origin main
    # Pull may change VERSION or .env.example: always reread from the updated checkout.
    read_source_version
    printf 'After fast-forward: source VERSION=%s; commit=%s\n' "$APP_VERSION" "$VCS_REF"
}

ensure_env() {
    if [ ! -f .env ]; then
        [ -f .env.example ] || fail '.env.example is missing; restore it from the repository before deploying.'
        cp .env.example .env
        printf 'Created .env from .env.example. Default bind is localhost; review .env before public exposure.\n'
    else
        printf 'Preserving existing .env unchanged.\n'
    fi
    configure_compose
    "${COMPOSE[@]}" config --quiet
}

clean_application() {
    local refs ref id
    printf '\nCLEAN-REDEPLOY SCOPE: ONLY Compose project %s containers and images with\n' "$PROJECT"
    printf 'label io.itilv5foundation.application=%s and itilv5foundation tags.\n' "$PROJECT"
    printf 'No global prune, no volumes, no unrelated apps, no forced image removal.\n'
    printf 'This briefly interrupts the atlas. Study progress stays in each browser, not Docker.\n'
    "${COMPOSE[@]}" ps --all
    refs="$(docker image ls --filter "label=io.itilv5foundation.application=$PROJECT" --format '{{.Repository}}:{{.Tag}}|{{.ID}}')"
    printf 'Candidate app image names/IDs (versions were displayed above):\n%s\n' "${refs:-  (none)}"
    if [ "$YES" -ne 1 ]; then
        [ -t 0 ] || fail 'clean-redeploy needs interactive confirmation or explicit --yes. Retry: bash scripts/deploy.sh clean-redeploy --yes --no-cache'
        printf 'Type clean-redeploy to confirm this application-only cleanup: '
        local answer
        IFS= read -r answer
        [ "$answer" = clean-redeploy ] || fail 'Cleanup cancelled. No containers/images were removed.'
    fi
    "${COMPOSE[@]}" down --remove-orphans
    # Never use --rmi all, system prune, rm -f, rmi -f or broad container queries.
    while IFS='|' read -r ref id; do
        [ -n "$ref" ] || continue
        case "$ref" in
            itilv5foundation:*) docker image rm "$ref" ;;
            '<none>:<none>') docker image rm "$id" ;;
            *) printf 'Leaving non-application tag untouched: %s\n' "$ref" ;;
        esac
    done <<< "$refs"
}

rebuild_and_start() {
    local args=(build --pull)
    if [ "$NO_CACHE" -eq 1 ]; then args+=(--no-cache); fi
    printf '\nBuilding itilv5foundation:%s from source VERSION (refreshing supported base images)...\n' "$APP_VERSION"
    "${COMPOSE[@]}" "${args[@]}" atlas
    printf 'Recreating app and waiting up to %s seconds for healthy /healthz...\n' "$WAIT_TIMEOUT"
    "${COMPOSE[@]}" up --detach --force-recreate --wait --wait-timeout "$WAIT_TIMEOUT" atlas
    show_versions
    "${COMPOSE[@]}" ps --all
    printf '\nDeployment healthy. View the configured BIND_ADDRESS and PORT in .env.\n'
    printf 'Default URL: http://127.0.0.1:8080 (on the Docker host).\n'
    printf 'Next steps: bash scripts/deploy.sh status; bash scripts/deploy.sh logs\n'
}

read_source_version
configure_compose
show_versions
if [ "$COMMAND" = update ] || [ "$PULL" -eq 1 ]; then fast_forward_main; fi
ensure_env
case "$COMMAND" in
    install|update) rebuild_and_start ;;
    status) "${COMPOSE[@]}" ps --all ;;
    logs) "${COMPOSE[@]}" logs --follow --tail 100 atlas ;;
    stop) "${COMPOSE[@]}" stop atlas; printf 'Stopped only this app. Restart: bash scripts/deploy.sh install\n' ;;
    clean-redeploy) clean_application; rebuild_and_start ;;
esac
