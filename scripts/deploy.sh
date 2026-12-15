#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Bash, git, Docker Engine/Desktop and Compose v2; no host Python or remote SSH.
set -Eeuo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCKER_ROOT="$ROOT"
if command -v cygpath >/dev/null 2>&1; then DOCKER_ROOT="$(cygpath -m "$ROOT")"; fi
cd "$ROOT"
PROJECT=itilv5foundation
COMMAND=install COMMAND_SET=0 PULL=0 NO_CACHE=0 YES=0
PORT_OPTION='' BIND_OPTION='' MODE_OPTION='' OUTPUT=''
WAIT_TIMEOUT="${DEPLOY_WAIT_TIMEOUT:-120}"
usage() {
    cat <<'HELP'
Usage: bash scripts/deploy.sh [COMMAND] [options]
install          Build and recreate this app, waiting for healthy startup.
update           Fetch/compare origin/main, pull --ff-only, rebuild and recreate.
clean-redeploy   Confirm and remove ONLY this app's containers/labeled images.
status           Show source/deployed versions, Compose status and actual site URLs.
site-status      Show saved address and accessible live mappings; no Git/Python required.
logs             Follow the last 100 atlas log lines (Ctrl+C to leave).
logs-export      Export all retained atlas Compose logs and safe app status to one file.
stop             Stop only this app, preserving its containers/images.

--port N|auto    Build actions only. Docker allocates a free port for auto (0 alias).
--bind IP        Build actions only. Literal IPv4/IPv6; default localhost 127.0.0.1.
--mode MODE      Build actions only. direct or traefik; saved after healthy startup.
--pull           Fetch/fast-forward before install/clean-redeploy too.
--no-cache       Build actions only; rebuild without cached layers.
--yes            Skip ONLY clean-redeploy's app-specific confirmation.
--output FILE    logs-export only; never overwrite an existing file or use symlinks.
--help, -h       Show help without Docker.

Default: install. Interactive builds prompt for binding and port unless supplied.
Enter keeps saved choices. New noninteractive installs use localhost and auto.
After healthy startup, the actual port and selected bind are saved privately to
.env with .envbackup, preserving unknown lines. Updates retain saved ports.
Public/wildcard binds expose this NO-AUTHENTICATION app: review firewall/HTTPS.
No reset, force-pull, global prune, automatic public-IP discovery or log upload.
Requires Compose up --wait --wait-timeout; DEPLOY_WAIT_TIMEOUT defaults to 120.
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
valid_port() { [[ "$1" =~ ^[0-9]+$ ]] && [ "${#1}" -le 5 ] && [ "$((10#$1))" -ge 1 ] && [ "$((10#$1))" -le 65535 ]; }
normalize_port() {
    case "$1" in auto|0) printf '0' ;; *) valid_port "$1" || fail 'Port must be auto, 0, or an integer from 1 to 65535.'; printf '%s' "$((10#$1))" ;; esac
}
valid_bind() {
    local ip="$1" part groups count=0 rest
    if [[ "$ip" == *:* ]]; then
        [[ "$ip" =~ ^[0-9A-Fa-f:]+$ ]] && [[ "$ip" != *:::* ]] || return 1
        rest="${ip#*::}"
        if [[ "$ip" == *::* ]]; then
            [[ "$rest" != *::* ]] || return 1
        else
            [[ "$ip" != :* && "$ip" != *: ]] || return 1
        fi
        [[ "$ip" != :* || "$ip" == ::* ]] && [[ "$ip" != *: || "$ip" == *:: ]] || return 1
        groups="${ip//:/ }"
        for part in $groups; do [ "${#part}" -le 4 ] || return 1; count=$((count+1)); done
        if [[ "$ip" == *::* ]]; then [ "$count" -lt 8 ]; else [ "$count" -eq 8 ]; fi
    else
        [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || return 1
        groups="${ip//./ }"
        for part in $groups; do [ "${#part}" -le 3 ] && [ "$((10#$part))" -le 255 ] || return 1; done
    fi
}
while [ "$#" -gt 0 ]; do
    case "$1" in
        install|update|status|site-status|logs|logs-export|stop|clean-redeploy)
            [ "$COMMAND_SET" -eq 0 ] || fail 'Specify exactly one command. Try --help.'
            COMMAND="$1"; COMMAND_SET=1 ;;
        --port|--bind|--mode|--output)
            flag="$1"; [ "$#" -ge 2 ] && [ -n "$2" ] || fail "$flag requires a value."
            case "$flag" in
                --port) PORT_OPTION="$(normalize_port "$2")" ;;
                --bind) valid_bind "$2" || fail '--bind requires a literal IPv4 or hexadecimal IPv6 address (no hostname/zone).'; BIND_OPTION="$2" ;;
                --mode) case "$2" in direct|traefik) MODE_OPTION="$2" ;; *) fail '--mode must be direct or traefik.' ;; esac ;;
                --output) OUTPUT="$2" ;;
            esac
            shift ;;
        --pull) PULL=1 ;; --no-cache) NO_CACHE=1 ;; --yes) YES=1 ;;
        --help|-h) usage; exit 0 ;;
        *) fail "Unknown argument: $1. Run: bash scripts/deploy.sh --help" ;;
    esac
    shift
done
case "$COMMAND" in
    install|update|clean-redeploy) [ -z "$OUTPUT" ] || fail '--output applies only to logs-export.' ;;
    *) [ "$PULL" -eq 0 ] && [ "$NO_CACHE" -eq 0 ] && [ "$YES" -eq 0 ] && [ -z "$PORT_OPTION" ] && [ -z "$BIND_OPTION" ] && [ -z "$MODE_OPTION" ] || fail 'Build/cleanup/port/bind/mode flags apply only to install, update or clean-redeploy.'
       [ "$COMMAND" = logs-export ] || [ -z "$OUTPUT" ] || fail '--output applies only to logs-export.' ;;
esac
# Read only supported scalar dotenv values; never source/eval the file.
env_value() {
    local key="$1" line value='' found=''
    [ ! -L .env ] || fail 'Refusing symlink .env.'
    if [ -f .env ]; then
        while IFS= read -r line || [ -n "$line" ]; do
            line="${line%$'\r'}"
            if [[ "$line" =~ ^[[:space:]]*(export[[:space:]]+)?${key}[[:space:]]*=(.*)$ ]]; then
                value="${BASH_REMATCH[2]}"
                value="${value#"${value%%[![:space:]]*}"}"
                value="${value%%[[:space:]]#*}"
                value="${value%"${value##*[![:space:]]}"}"
                case "$value" in \"*\") value="${value:1:${#value}-2}" ;; \'*\') value="${value:1:${#value}-2}" ;; esac
                found="$value"
            fi
        done < .env
    fi
    printf '%s' "$found"
}
configure_compose() {
    COMPOSE=(docker compose --project-directory "$DOCKER_ROOT" --file "$DOCKER_ROOT/compose.yaml" --project-name "$PROJECT")
    if [ -f "$ROOT/.env" ]; then COMPOSE+=(--env-file "$DOCKER_ROOT/.env"); fi
    DEPLOY_MODE="${MODE_OPTION:-$(env_value DEPLOY_MODE)}"; DEPLOY_MODE="${DEPLOY_MODE:-direct}"
    case "$DEPLOY_MODE" in direct) ;; traefik)
        COMPOSE+=(--file "$DOCKER_ROOT/compose.traefik.yaml")
        if [ "$(env_value TRAEFIK_REDIRECT_HTTP)" = true ]; then COMPOSE+=(--file "$DOCKER_ROOT/compose.traefik-http.yaml"); fi
        if [ -n "$(env_value TRAEFIK_CERT_RESOLVER)" ]; then COMPOSE+=(--file "$DOCKER_ROOT/compose.traefik-cert.yaml"); fi ;; *) fail "Unknown DEPLOY_MODE: $DEPLOY_MODE" ;; esac
}
load_saved() {
    SAVED_PORT="$(env_value PORT)"; SAVED_BIND="$(env_value BIND_ADDRESS)"; SAVED_BIND="${SAVED_BIND:-127.0.0.1}"
    # Older short-form Compose settings bracketed IPv6; host_ip now needs bare IPs.
    case "$SAVED_BIND" in \[*\]) SAVED_BIND="${SAVED_BIND#[}"; SAVED_BIND="${SAVED_BIND%]}" ;; esac
}
show_url() {
    local bind="$1" port="$2" host="$1"
    case "$bind" in
        0.0.0.0|::) host=127.0.0.1 ;;
        *:*) host="[$bind]" ;;
    esac
    printf 'Site URL (on Docker host): http://%s:%s\n' "$host" "$port"
    case "$bind" in
        0.0.0.0|::) printf 'Wildcard bind: remote access uses YOUR Docker host IP/DNS and port %s; review firewall and HTTPS. No public IP inferred.\n' "$port" ;;
        127.*|::1) printf 'Loopback only: on a remote host use an HTTPS reverse proxy or an authorized SSH tunnel.\n' ;;
    esac
}
show_optional_url() {
    local url pattern='^https?://([A-Za-z0-9][A-Za-z0-9.-]*|\[[0-9A-Fa-f:]+\])(:[0-9]{1,5})?(/[A-Za-z0-9._~/%-]*)?$'
    url="$(env_value SITE_URL)"
    if [[ "$url" =~ $pattern ]]; then printf 'Optional configured SITE_URL (not verified): %s\n' "$url"; fi
}
get_mapping() {
    # 0 = valid mapping; 1 = no container/publication; 2 = invalid/ambiguous or unknown.
    local mapping bind port ids
    MAPPINGS=''; ACTUAL_PORT=''
    ids="$("${COMPOSE[@]}" ps --all --quiet atlas 2>/dev/null)" || return 2
    [ -n "$ids" ] || return 1
    [[ "$ids" != *$'\n'* ]] || return 2
    if [ "$DEPLOY_MODE" = traefik ]; then
        MAPPINGS="Traefik network $(env_value TRAEFIK_NETWORK), internal atlas:8080 (no host publication)"
        return 0
    fi
    MAPPINGS="$("${COMPOSE[@]}" port atlas 8080 2>/dev/null)" || { [ -z "$MAPPINGS" ] && return 1; return 2; }
    [ -n "$MAPPINGS" ] || return 1
    while IFS= read -r mapping; do
        port="${mapping##*:}"; bind="${mapping%:*}"
        case "$bind" in \[*\]) bind="${bind#[}"; bind="${bind%]}" ;; \[*|*\]) return 2 ;; esac
        valid_port "$port" && valid_bind "$bind" || return 2
        [ -z "$ACTUAL_PORT" ] || [ "$ACTUAL_PORT" = "$((10#$port))" ] || return 2
        [ -n "$ACTUAL_PORT" ] || ACTUAL_PORT="$((10#$port))"
    done <<< "$MAPPINGS"
}
show_mappings() {
    local mapping bind port
    if [ "$DEPLOY_MODE" = traefik ]; then
        printf "%s\nSite URL (Traefik; external reachability not verified): https://%s\n" "$MAPPINGS" "$(env_value SITE_DOMAIN)"
        return
    fi
    printf 'Actual published mappings (not a health check):\n%s\n' "$MAPPINGS"
    while IFS= read -r mapping; do
        port="${mapping##*:}"; bind="${mapping%:*}"; bind="${bind#[}"; bind="${bind%]}"
        show_url "$bind" "$port"
        if [ "$SAVED_PORT" != "$port" ] || [ "$SAVED_BIND" != "$bind" ]; then
            printf 'Configured vs live mismatch: saved %s:%s; live %s.\n' "$SAVED_BIND" "${SAVED_PORT:-auto}" "$mapping"
        fi
    done <<< "$MAPPINGS"
}
show_site_status() {
    configure_compose
    load_saved
    if [ "$DEPLOY_MODE" = traefik ]; then printf "Saved Traefik site URL: https://%s (not verified)\n" "$(env_value SITE_DOMAIN)"; fi
    printf 'Saved configured binding: %s; port: %s\n' "$SAVED_BIND" "${SAVED_PORT:-auto (Docker allocated)}"
    if [ "$DEPLOY_MODE" = direct ] && valid_bind "$SAVED_BIND" && valid_port "${SAVED_PORT:-0}"; then show_url "$SAVED_BIND" "$SAVED_PORT"; fi
    show_optional_url
    configure_compose
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && get_mapping; then
        show_mappings
    else
        printf 'Live Docker mapping unavailable; current health is UNKNOWN.\n'
        if [ -f .runtime/site-status.txt ] && [ ! -L .runtime ] && [ ! -L .runtime/site-status.txt ]; then
            printf 'CACHED last successful deployment (historical, NOT current health):\n'
            cat .runtime/site-status.txt
        else printf 'No cached successful deployment address available.\n'; fi
    fi
}
private_dir() { [ ! -L "$1" ] || fail "Refusing symlink directory: $1"; (umask 077; mkdir -p "$1"); chmod 700 "$1"; }
safe_output_path() {
    local path="$1" cursor='' component
    [[ "$path" != *$'\n'* && "$path" != *$'\r'* ]] || fail 'Output path must not contain newlines.'
    case "$path" in /*) cursor=/ ;; esac
    local oldifs="$IFS"; IFS=/
    for component in $path; do
        [ -n "$component" ] || continue
        cursor="${cursor%/}/$component"
        [[ "$path" == /* ]] || cursor="${cursor#/}"
        [ ! -L "$cursor" ] || { IFS="$oldifs"; fail "Refusing symlink path: $cursor"; }
    done
    IFS="$oldifs"
    [ ! -e "$path" ] || fail "Refusing existing output file: $path"
}
export_logs() {
    local file="${OUTPUT:-.logs/itil-atlas-$(date -u +%Y%m%dT%H%M%SZ).log}" id ids
    safe_output_path "$file"
    if [ -z "$OUTPUT" ]; then private_dir .logs; fi
    [ -d "$(dirname "$file")" ] || fail 'Output parent directory must already exist.'
    configure_compose
    command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 || fail 'Cannot access Docker; logs-export needs the current app Compose logs.'
    # noclobber prevents a racing overwrite; umask protects the file at creation.
    (umask 077; set -o noclobber; : > "$file") || fail "Cannot create private output: $file"
    chmod 600 "$file"
    {
        printf 'ITIL Atlas retained Compose log export\nUTC: %s\nProject: %s; service: atlas\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$PROJECT"
        if [ -f VERSION ]; then printf 'Source VERSION: '; tr -cd 'A-Za-z0-9.\n-' < VERSION; printf '\n'; fi
        if command -v git >/dev/null 2>&1; then printf 'Source revision: %s\n' "$(git rev-parse --verify HEAD 2>/dev/null || printf unknown)"; fi
        show_site_status
        "${COMPOSE[@]}" ps --all atlas
        ids="$("${COMPOSE[@]}" ps --all --quiet atlas)"
        while IFS= read -r id; do
            [ -n "$id" ] || continue
            docker inspect --format '{{.Name}} | image={{.Config.Image}} | version={{index .Config.Labels "org.opencontainers.image.version"}} | revision={{index .Config.Labels "org.opencontainers.image.revision"}} | state={{.State.Status}} | {{if .State.Health}}health={{.State.Health.Status}}{{end}}' "$id"
        done <<< "$ids"
        printf '\nALL RETAINED CURRENT ATLAS COMPOSE LOGS (no tail/follow):\n'
        "${COMPOSE[@]}" logs --no-color --timestamps atlas
    } >> "$file" 2>&1
    printf 'Log export saved privately: %s\n' "$(cd "$(dirname "$file")" && pwd)/$(basename "$file")"
    printf 'Only retained current app logs are available; review for sensitive request data before sharing. Nothing uploaded.\n'
}
case "$COMMAND" in site-status) show_site_status; exit 0 ;; logs-export) export_logs; exit 0 ;; esac
[[ "$WAIT_TIMEOUT" =~ ^[1-9][0-9]*$ ]] || fail 'DEPLOY_WAIT_TIMEOUT must be a positive integer, e.g. DEPLOY_WAIT_TIMEOUT=180 bash scripts/deploy.sh install.'
for tool in bash git docker; do command -v "$tool" >/dev/null 2>&1 || fail "Missing $tool. Install Bash and git plus Docker Engine on Linux or Docker Desktop on macOS/Windows, then run: bash scripts/deploy.sh $COMMAND"; done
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
    else printf 'No existing containers installed for Compose project %s.\n' "$PROJECT"; fi
    images="$(docker image ls --filter "label=io.itilv5foundation.application=$PROJECT" --quiet | sort -u)"
    if [ -n "$images" ]; then
        printf 'Local application images (not necessarily currently deployed):\n'
        while IFS= read -r id; do
            [ -n "$id" ] || continue
            docker image inspect --format '  {{.Id}} | tags={{json .RepoTags}} | version={{index .Config.Labels "org.opencontainers.image.version"}} | revision={{index .Config.Labels "org.opencontainers.image.revision"}}' "$id"
        done <<< "$images"
    fi
}
fast_forward_main() {
    local branch counts local_head remote_head dirty
    printf '\nFetching GitHub origin/main (no local files are changed by fetch)...\n'
    git remote get-url origin >/dev/null 2>&1 || fail 'Git remote origin is missing. Configure the correct GitHub remote, then run: git fetch origin main'
    git fetch origin main
    local_head="$(git rev-parse --verify HEAD)"; remote_head="$(git rev-parse --verify origin/main)"
    counts="$(git rev-list --left-right --count HEAD...origin/main)"
    printf 'Repository HEAD: %s\nGitHub origin/main: %s\nCommit difference (local-only remote-only): %s\n' "$local_head" "$remote_head" "$counts"
    dirty="$(git status --porcelain)"
    branch="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
    [ "$branch" = main ] || fail 'Refusing pull outside branch main. Preserve changes first; use git switch main for updates. For a rollback checkout, use install WITHOUT --pull.'
    if [ "$local_head" = "$remote_head" ]; then
        printf 'Already at the latest GitHub main commit; no pull is needed.\n'
        if [ -n "$dirty" ]; then
            printf 'Local changes are preserved; rebuilding the CURRENT checkout, including local edits:\n%s\n' "$dirty"
        fi
        read_source_version
        return 0
    fi
    if [ -n "$dirty" ]; then
        printf 'Files blocking the actual Git update (status/paths only, no file contents):\n%s\n' "$dirty" >&2
        fail 'Refusing pull: working tree is dirty, including untracked files. Preserve changes before the actual update. Run git status --short and git diff --summary. Use bash scripts/fix-install.sh --repo "$PWD" --check for recovery guidance; no force/reset, clean or stash was attempted.'
    fi
    git pull --ff-only origin main
    read_source_version
    printf 'After fast-forward: source VERSION=%s; commit=%s\n' "$APP_VERSION" "$VCS_REF"
}
select_network() {
    local answer mapping_status port_selected=0
    load_saved
    if [ "$DEPLOY_MODE" = traefik ]; then
        [ -z "$PORT_OPTION" ] && [ -z "$BIND_OPTION" ] || fail '--port/--bind are not used in Traefik mode; use direct mode or the Traefik wizard.'
        local network domain
        network="$(env_value TRAEFIK_NETWORK)"; domain="$(env_value SITE_DOMAIN)"
        [ -n "$network" ] && [ -n "$domain" ] || fail 'Traefik mode requires TRAEFIK_NETWORK and SITE_DOMAIN; use the Traefik wizard.'
        docker network inspect "$network" >/dev/null 2>&1 || fail "Existing Traefik network unavailable: $network. No network is created automatically."
        printf 'Port plan: existing Traefik network only; atlas publishes no host port.\n'
        return
    fi
    BIND_ADDRESS="${BIND_OPTION:-$SAVED_BIND}"
    PORT="${PORT_OPTION:-${SAVED_PORT:-0}}"
    [ -z "$PORT_OPTION" ] || port_selected=1
    if [ -t 0 ]; then
        if [ -z "$BIND_OPTION" ]; then
            printf 'Deployment access: local / public / literal IP (Enter keeps %s): ' "$BIND_ADDRESS"
            IFS= read -r answer
            case "$answer" in '') ;; local|LOCAL) BIND_ADDRESS=127.0.0.1 ;; public|PUBLIC) BIND_ADDRESS=0.0.0.0 ;; *) BIND_ADDRESS="$answer" ;; esac
        fi
        if [ -z "$PORT_OPTION" ]; then
            printf 'Host port (Enter keeps existing, auto only if none; saved %s; auto selects a new free port; or 1-65535): ' "$PORT"
            IFS= read -r answer
            if [ -n "$answer" ]; then PORT="$answer"; port_selected=1; fi
        fi
    fi
    valid_bind "$BIND_ADDRESS" || fail 'Invalid saved/selected BIND_ADDRESS; use a literal IPv4 or hexadecimal IPv6 address.'
    PORT="$(normalize_port "$PORT")"
    if [ "$port_selected" -eq 0 ] && [ "$PORT" = 0 ]; then
        if get_mapping; then
            PORT="$ACTUAL_PORT"
            printf 'Keeping existing atlas published host port %s (saved port was auto/missing).\n' "$PORT"
        else
            mapping_status=$?
            [ "$mapping_status" -eq 1 ] || fail 'Cannot safely recover the existing atlas port: malformed/ambiguous mapping or Compose lookup failure. No recreation or new port allocation attempted; inspect docker compose port atlas 8080 or explicitly select --port.'
        fi
    fi
    case "$BIND_ADDRESS" in 127.*|::1) ;; *) printf 'WARNING: non-loopback/public binding %s exposes this NO-AUTHENTICATION app. Review firewall, HTTPS and access controls.\n' "$BIND_ADDRESS" ;; esac
    if [ "$PORT" = 0 ]; then printf 'Port plan: Docker auto allocation was selected or no existing atlas host publication exists.\n';
    else printf 'Port plan: bind %s on host port %s; no fallback to a different port if occupied.\n' "$BIND_ADDRESS" "$PORT"; fi
    export PORT BIND_ADDRESS
}
ensure_env() {
    [ ! -L .env ] || fail 'Refusing symlink .env.'
    if [ ! -f .env ]; then
        [ -f .env.example ] || fail '.env.example is missing; restore it from the repository before deploying.'
        printf 'New private .env will be created only after healthy startup.\n'
    else printf 'Preserving existing .env unchanged until healthy startup.\n'; fi
    configure_compose
    "${COMPOSE[@]}" config --quiet
}
create_env_after_success() {
    [ ! -L .env ] || fail 'Refusing symlink .env.'
    if [ ! -f .env ]; then
        (umask 077; cp .env.example .env)
        chmod 600 .env
        printf 'Created private .env from .env.example after healthy startup.\n'
    fi
    configure_compose
}
persist_network() {
    local temp saved_mode
    [ ! -L .env ] && [ ! -L .envbackup ] || fail 'Refusing symlink .env or .envbackup.'
    # No rewrite is needed on an ordinary update retaining the same settings.
    saved_mode="$(env_value DEPLOY_MODE)"; saved_mode="${saved_mode:-direct}"
    if [ "$(env_value PORT)" = "$ACTUAL_PORT" ] && [ "$(env_value BIND_ADDRESS)" = "$BIND_ADDRESS" ] && [ "$saved_mode" = direct ]; then chmod 600 .env; return; fi
    chmod 600 .env
    if [ -e .envbackup ]; then chmod 600 .envbackup; fi
    (umask 077; cp .env .envbackup); chmod 600 .envbackup
    temp="$(umask 077; mktemp "$ROOT/.env-edit-XXXXXX")"
    awk -v port="$ACTUAL_PORT" -v bind="$BIND_ADDRESS" '
      /^[[:space:]]*(export[[:space:]]+)?PORT[[:space:]]*=/ {if (!p++) print "PORT=" port; next}
      /^[[:space:]]*(export[[:space:]]+)?BIND_ADDRESS[[:space:]]*=/ {if (!b++) print "BIND_ADDRESS=" bind; next}
      /^[[:space:]]*(export[[:space:]]+)?DEPLOY_MODE[[:space:]]*=/ {if (!m++) print "DEPLOY_MODE=direct"; next}
      {print}
      END {if (!p) print "PORT=" port; if (!b) print "BIND_ADDRESS=" bind; if (!m) print "DEPLOY_MODE=direct"}
    ' .env > "$temp"
    chmod 600 "$temp"; mv "$temp" .env
    printf 'Saved actual host port %s and binding %s in .env; previous settings in .envbackup.\n' "$ACTUAL_PORT" "$BIND_ADDRESS"
}
persist_proxy_mode() {
    local temp
    [ ! -L .env ] && [ ! -L .envbackup ] || fail 'Refusing symlink .env or .envbackup.'
    if [ "$(env_value DEPLOY_MODE)" = traefik ]; then chmod 600 .env; return; fi
    chmod 600 .env
    if [ -e .envbackup ]; then chmod 600 .envbackup; fi
    (umask 077; cp .env .envbackup); chmod 600 .envbackup
    temp="$(umask 077; mktemp "$ROOT/.env-edit-XXXXXX")"
    awk '
      /^[[:space:]]*(export[[:space:]]+)?DEPLOY_MODE[[:space:]]*=/ {if (!m++) print "DEPLOY_MODE=traefik"; next}
      {print}
      END {if (!m) print "DEPLOY_MODE=traefik"}
    ' .env > "$temp"
    chmod 600 "$temp"; mv "$temp" .env
    printf 'Saved DEPLOY_MODE=traefik after healthy startup; other settings preserved.\n'
}
cache_success() {
    local temp
    private_dir .runtime
    [ ! -L .runtime/site-status.txt ] || fail 'Refusing symlink status cache.'
    temp="$(umask 077; mktemp "$ROOT/.runtime/.site-status-XXXXXX")"
    {
        printf 'Last successful healthy startup UTC: %s\nVersion: %s\nSource revision: %s\nActual mapping:\n%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$APP_VERSION" "$VCS_REF" "$MAPPINGS"
        show_mappings
        show_optional_url
    } > "$temp"
    chmod 600 "$temp"; mv "$temp" .runtime/site-status.txt
}
prepare_clean_application() {
    local answer
    printf '\nCLEAN-REDEPLOY SCOPE: ONLY Compose project %s containers and images with\n' "$PROJECT"
    printf 'label io.itilv5foundation.application=%s and itilv5foundation tags.\n' "$PROJECT"
    printf 'No global prune, no volumes, no unrelated apps, no forced image removal.\n'
    printf 'Cleanup runs only AFTER a successful build; the new image is retained. This briefly interrupts the atlas. Study progress stays in each browser, not Docker.\n'
    "${COMPOSE[@]}" ps --all
    CLEAN_REFS="$(docker image ls --filter "label=io.itilv5foundation.application=$PROJECT" --format '{{.Repository}}:{{.Tag}}|{{.ID}}')"
    printf 'Candidate app image names/IDs (versions were displayed above):\n%s\n' "${CLEAN_REFS:-  (none)}"
    if [ "$YES" -ne 1 ]; then
        [ -t 0 ] || fail 'clean-redeploy needs interactive confirmation or explicit --yes. Retry: bash scripts/deploy.sh clean-redeploy --yes --no-cache'
        printf 'Type clean-redeploy to confirm this application-only cleanup: '
        IFS= read -r answer
        [ "$answer" = clean-redeploy ] || fail 'Cleanup cancelled. No containers/images were removed.'
    fi
}
clean_application() {
    local ref id built_id candidate_id
    built_id="$(docker image inspect --format '{{.Id}}' "itilv5foundation:$APP_VERSION")"
    [ -n "$built_id" ] || fail 'Cannot identify the successfully built image; cleanup not attempted.'
    built_id="${built_id#sha256:}"
    "${COMPOSE[@]}" down --remove-orphans
    while IFS='|' read -r ref id; do
        [ -n "$ref" ] || continue
        # image ls abbreviates IDs; protect the build even when it reused cached layers.
        candidate_id="${id#sha256:}"
        if [[ "$built_id" = "$candidate_id"* ]]; then printf 'Retaining successfully built app image: %s\n' "$ref"; continue; fi
        case "$ref" in
            "itilv5foundation:$APP_VERSION") docker image rm "$id" ;; # Old ID, not the freshly rebuilt tag.
            itilv5foundation:*) docker image rm "$ref" ;;
            '<none>:<none>') docker image rm "$id" ;;
            *) printf 'Leaving non-application tag untouched: %s\n' "$ref" ;;
        esac
    done <<< "$CLEAN_REFS"
}
rebuild_and_start() {
    local args=(build --pull)
    if [ "$NO_CACHE" -eq 1 ]; then args+=(--no-cache); fi
    printf '\nBuilding itilv5foundation:%s from source VERSION (refreshing supported base images)...\n' "$APP_VERSION"
    "${COMPOSE[@]}" "${args[@]}" atlas
    if [ "$COMMAND" = clean-redeploy ]; then clean_application; fi
    if [ "$DEPLOY_MODE" = direct ]; then
        printf 'Recreating ONLY atlas after successful build; Compose releases its old binding and rebinds the selected port. No unrelated processes/apps are stopped.\n'
    else
        printf 'Recreating ONLY atlas after successful build on the existing Traefik network; no host port is published. The proxy and unrelated apps remain untouched.\n'
    fi
    printf 'Waiting up to %s seconds for healthy /healthz...\n' "$WAIT_TIMEOUT"
    "${COMPOSE[@]}" up --detach --force-recreate --wait --wait-timeout "$WAIT_TIMEOUT" atlas
    get_mapping || fail 'Healthy startup completed but no valid nonzero published port could be retrieved: docker compose port atlas 8080. Settings/cache not saved.'
    if [ "$DEPLOY_MODE" = direct ] && [ "$PORT" != 0 ] && [ "$ACTUAL_PORT" != "$PORT" ]; then
        fail "Published atlas port $ACTUAL_PORT differs from selected port $PORT. Settings/cache not saved; inspect the app mapping before retrying."
    fi
    create_env_after_success
    if [ "$DEPLOY_MODE" = direct ]; then persist_network; PORT="$ACTUAL_PORT"; export PORT;
    else persist_proxy_mode; fi
    load_saved; cache_success
    show_versions
    "${COMPOSE[@]}" ps --all
    printf '\nDeployment healthy. Actual site addresses:\n'
    show_mappings; show_optional_url
    printf 'Next steps: bash scripts/deploy.sh status; bash scripts/deploy.sh logs-export\n'
}
read_source_version
configure_compose
show_versions
if [ "$COMMAND" = update ] || [ "$PULL" -eq 1 ]; then fast_forward_main; fi
case "$COMMAND" in
    install|update|clean-redeploy)
        # Selection/configuration changes occur only AFTER the safe Git pull.
        select_network; ensure_env
        if [ "$COMMAND" = clean-redeploy ]; then prepare_clean_application; fi
        rebuild_and_start ;;
    status) "${COMPOSE[@]}" ps --all; show_site_status ;;
    logs) "${COMPOSE[@]}" logs --follow --tail 100 atlas ;;
    stop) "${COMPOSE[@]}" stop atlas; printf 'Stopped only this app. Restart: bash scripts/deploy.sh install\n' ;;
esac
