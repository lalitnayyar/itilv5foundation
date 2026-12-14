#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Configure only atlas labels/settings for an existing Traefik. Never source .env.
set -euo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd -- "$ROOT"
TMP=''
cleanup() { if [ -n "$TMP" ]; then rm -f -- "$TMP"; fi; }
trap cleanup EXIT
trap 'printf "\nConfiguration cancelled; no settings saved.\n"; exit 2' INT TERM
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
cancel() { printf 'Configuration cancelled; no settings saved.\n'; exit 2; }
usage() {
    cat <<'HELP'
Usage: bash scripts/traefik.sh configure | disable [--yes] | status | diagnostics
       bash scripts/traefik.sh --help
Configure: terminal wizard; cancel/back at every prompt; save only after review.
Disable: change only DEPLOY_MODE=direct; confirmation required (or --yes).
Status/diagnostics: read-only, atlas-only Docker checks; no TLS trust claim.
This helper NEVER installs, restarts, reconfigures or replaces existing Traefik,
changes DNS, creates networks, deploys atlas, or buys/manages certificates.
Deploy the saved app configuration through the main manager afterward.
Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
HELP
}
COMMAND="${1:---help}"; [ "$#" -eq 0 ] || shift
YES=0
case "$COMMAND" in
    --help|-h|help) usage; exit 0 ;;
    configure|status|diagnostics) [ "$#" -eq 0 ] || fail 'Unexpected argument. Try --help.' ;;
    disable) if [ "${1:-}" = --yes ]; then YES=1; shift; fi; [ "$#" -eq 0 ] || fail 'Unexpected argument. Try --help.' ;;
    *) fail 'Unknown command. Try --help.' ;;
esac
[ ! -L .env ] || fail 'Refusing symlink .env.'
[ ! -e .env ] || [ -f .env ] || fail '.env must be a regular file.'
env_value() {
    local key="$1" line value='' found=''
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
valid_name() { [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] && [ "${#1}" -le 128 ]; }
valid_domain() {
    local domain="$1" label last
    [ "${#domain}" -le 253 ] && [[ "$domain" == *.* ]] && [[ "$domain" =~ ^[A-Za-z0-9.-]+$ ]] || return 1
    [[ "$domain" != .* && "$domain" != *. && "$domain" != *..* ]] || return 1
    last="${domain##*.}"; [[ "$last" =~ [A-Za-z] ]] || return 1
    local -a labels
    IFS=. read -r -a labels <<< "$domain"
    for label in "${labels[@]}"; do
        [ "${#label}" -le 63 ] && [[ "$label" =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$ ]] || return 1
    done
}
# The update is confined to explicitly supplied keys; unrelated lines are retained.
save_settings() {
    local line key value skip
    local -a updates=("$@")
    umask 077
    TMP="$(mktemp "$ROOT/.env-edit-traefik-XXXXXX")"
    chmod 600 "$TMP"
    if [ -f .env ]; then
        while IFS= read -r line || [ -n "$line" ]; do
            skip=0
            for key in "${updates[@]}"; do
                key="${key%%=*}"
                if [[ "${line%$'\r'}" =~ ^[[:space:]]*(export[[:space:]]+)?${key}[[:space:]]*= ]]; then skip=1; break; fi
            done
            if [ "$skip" -eq 0 ]; then printf '%s\n' "$line" >> "$TMP"; fi
        done < .env
    fi
    for value in "${updates[@]}"; do printf '%s\n' "$value" >> "$TMP"; done
    [ ! -L .env ] || fail 'Refusing symlink .env.'
    mv -f -- "$TMP" .env
    TMP=''
}
ask() {
    local message="$1" default="${2:-}"
    printf '%s' "$message"
    [ -z "$default" ] || printf ' [%s]' "$default"
    printf ' (back/cancel): '
    IFS= read -r ANSWER || cancel
    ANSWER="${ANSWER%$'\r'}"; NAV=''
    case "${ANSWER,,}" in cancel|quit|q) cancel ;; back|b) NAV=back; return ;; esac
    [ -n "$ANSWER" ] || ANSWER="$default"
}
require_docker() {
    command -v docker >/dev/null 2>&1 || fail 'Docker is unavailable. Use the existing VPS Docker installation.'
    docker info >/dev/null 2>&1 || fail 'Cannot access existing Docker. Check docker info and permissions.'
}
configure() {
    [ -t 0 ] || fail 'Configure requires an interactive terminal; no settings changed.'
    require_docker
    printf 'Existing Traefik only. This wizard changes app settings, not the proxy.\n'
    printf 'Existing Docker networks:\n'
    docker network ls --format '{{.Name}}' || fail 'Cannot list Docker networks.'
    DOMAIN="$(env_value SITE_DOMAIN)"; valid_domain "$DOMAIN" || DOMAIN=''
    NETWORK="$(env_value TRAEFIK_NETWORK)"; valid_name "$NETWORK" || NETWORK=''
    HTTPS_EP="$(env_value TRAEFIK_HTTPS_ENTRYPOINT)"; valid_name "$HTTPS_EP" || HTTPS_EP=websecure
    HTTP_EP="$(env_value TRAEFIK_HTTP_ENTRYPOINT)"; valid_name "$HTTP_EP" || HTTP_EP=web
    RESOLVER="$(env_value TRAEFIK_CERT_RESOLVER)"; valid_name "$RESOLVER" || RESOLVER=''
    REDIRECT="$(env_value TRAEFIK_REDIRECT_HTTP)"; [ "$REDIRECT" = true ] || REDIRECT=false
    local step=0 default
    while :; do
        case "$step" in
            0) ask 'Site hostname (FQDN, no scheme/path/port)' "$DOMAIN"
               if [ "$NAV" = back ]; then cancel; fi
               if valid_domain "$ANSWER"; then DOMAIN="${ANSWER,,}"; step=1; else printf 'Invalid FQDN; use study.example.com (ASCII/punycode).\n'; fi ;;
            1) ask 'Existing Docker network shared with Traefik' "$NETWORK"
               if [ "$NAV" = back ]; then step=0; continue; fi
               if valid_name "$ANSWER" && docker network inspect "$ANSWER" >/dev/null 2>&1; then NETWORK="$ANSWER"; step=2; else printf 'Choose a valid, existing Docker network; none will be created.\n'; fi ;;
            2) ask 'Existing HTTPS entrypoint name' "$HTTPS_EP"
               if [ "$NAV" = back ]; then step=1; continue; fi
               if valid_name "$ANSWER"; then HTTPS_EP="$ANSWER"; step=3; else printf 'Invalid entrypoint name.\n'; fi ;;
            3) printf 'Certificate: blank or - uses existing default/wildcard; named resolver must already exist.\n'
               ask 'Existing certificate resolver (blank=default/wildcard; type a name to choose it)'
               if [ "$NAV" = back ]; then step=2; continue; fi
               if [ "$ANSWER" = - ]; then ANSWER=''; fi
               if [ -z "$ANSWER" ] || valid_name "$ANSWER"; then RESOLVER="$ANSWER"; step=4; else printf 'Invalid resolver name.\n'; fi ;;
            4) default=no; [ "$REDIRECT" != true ] || default=yes
               ask 'Add an app-only HTTP to HTTPS redirect? yes/no' "$default"
               if [ "$NAV" = back ]; then step=3; continue; fi
               case "${ANSWER,,}" in y|yes|true) REDIRECT=true; step=5 ;; n|no|false) REDIRECT=false; step=6 ;; *) printf 'Enter yes or no.\n' ;; esac ;;
            5) ask 'Existing HTTP entrypoint name' "$HTTP_EP"
               if [ "$NAV" = back ]; then step=4; continue; fi
               if valid_name "$ANSWER"; then HTTP_EP="$ANSWER"; step=6; else printf 'Invalid entrypoint name.\n'; fi ;;
            6) printf '\nReview — app settings ONLY\n'
               printf 'Mode: traefik\nExpected URL: https://%s/ (not verified)\nExisting network: %s\nHTTPS entrypoint: %s\n' "$DOMAIN" "$NETWORK" "$HTTPS_EP"
               printf 'Certificate resolver: %s\nHTTP redirect: %s; HTTP entrypoint: %s\n' "${RESOLVER:-<existing default/wildcard certificate>}" "$REDIRECT" "$HTTP_EP"
               printf 'Atlas backend: HTTP 8080; no host-published ports. Existing Traefik unchanged.\n'
               printf 'WARNING: No app authentication; the hostname may expose this app publicly.\n'
               printf 'TLS labels do not prove trusted TLS; missing matching certificates may use a self-signed fallback.\n'
               printf 'DNS, shared proxy network, provider constraints and entrypoint/resolver names are your existing VPS prerequisites.\n'
               ask 'Type save to confirm, back to revise, or cancel'
               if [ "$NAV" = back ]; then if [ "$REDIRECT" = true ]; then step=5; else step=4; fi; continue; fi
               case "${ANSWER,,}" in
                   save) save_settings 'DEPLOY_MODE=traefik' "SITE_DOMAIN=$DOMAIN" "TRAEFIK_NETWORK=$NETWORK" "TRAEFIK_HTTPS_ENTRYPOINT=$HTTPS_EP" "TRAEFIK_HTTP_ENTRYPOINT=$HTTP_EP" "TRAEFIK_CERT_RESOLVER=$RESOLVER" "TRAEFIK_REDIRECT_HTTP=$REDIRECT"
                         printf 'Saved app settings to .env (0600). Use the main manager to deploy atlas. Existing Traefik unchanged.\n'; return ;;
                   *) printf 'No change yet; explicitly type save, back or cancel.\n' ;;
               esac ;;
        esac
    done
}
disable() {
    if [ "$YES" -ne 1 ]; then
        [ -t 0 ] || fail 'Disable requires interactive confirmation or --yes; configuration only.'
        ask 'Switch app configuration ONLY to direct? Type disable to confirm'
        [ "$NAV" != back ] && [ "$ANSWER" = disable ] || cancel
    fi
    save_settings 'DEPLOY_MODE=direct'
    printf 'Saved DEPLOY_MODE=direct only. Redeploy atlas through the main manager. No container, including Traefik, was stopped or changed.\n'
}
status() {
    local key value network domain ids id format
    printf 'App-only configuration (other .env values omitted):\n'
    for key in DEPLOY_MODE SITE_DOMAIN TRAEFIK_NETWORK TRAEFIK_HTTPS_ENTRYPOINT TRAEFIK_HTTP_ENTRYPOINT TRAEFIK_CERT_RESOLVER TRAEFIK_REDIRECT_HTTP; do
        value="$(env_value "$key")"
        case "$key" in
            DEPLOY_MODE) case "$value" in ''|direct|traefik) ;; *) value='<invalid/redacted>' ;; esac ;;
            SITE_DOMAIN) [ -z "$value" ] || valid_domain "$value" || value='<invalid/redacted>' ;;
            TRAEFIK_REDIRECT_HTTP) case "$value" in ''|true|false) ;; *) value='<invalid/redacted>' ;; esac ;;
            *) [ -z "$value" ] || valid_name "$value" || value='<invalid/redacted>' ;;
        esac
        printf '%s=%s\n' "$key" "$value"
    done
    domain="$(env_value SITE_DOMAIN)"
    if valid_domain "$domain"; then printf 'Expected HTTPS URL: https://%s/ (DNS/certificate/public reachability NOT verified)\n' "$domain"; fi
    if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then printf 'Docker unavailable; running app/network state not verified.\n'; return 0; fi
    network="$(env_value TRAEFIK_NETWORK)"
    if valid_name "$network"; then
        if docker network inspect "$network" >/dev/null 2>&1; then printf 'Existing configured network found: %s (proxy attachment not verified)\n' "$network"; else printf 'Configured network NOT found: %s\n' "$network"; fi
    fi
    ids="$(docker ps --all --quiet --filter label=com.docker.compose.project=itilv5foundation --filter label=com.docker.compose.service=atlas)" || fail 'Cannot inspect atlas deployment state.'
    if [ -z "$ids" ]; then printf 'Deployment status: no atlas containers found for this project.\n'; return; fi
    format='{{.Name}} | state={{.State.Status}}{{if .State.Health}} | health={{.State.Health.Status}}{{end}} | host_port_bindings={{json .HostConfig.PortBindings}} | connected_networks={{range $name, $config := .NetworkSettings.Networks}}{{$name}} {{end}}'
    for id in $ids; do
        [[ "$id" =~ ^[A-Za-z0-9]+$ ]] || fail 'Unexpected Docker container ID.'
        docker inspect --format "$format" "$id"
        for key in traefik.enable traefik.docker.network traefik.http.routers.itil-atlas-https.rule traefik.http.routers.itil-atlas-https.entrypoints traefik.http.routers.itil-atlas-https.tls traefik.http.routers.itil-atlas-https.tls.certresolver traefik.http.routers.itil-atlas-https.service traefik.http.services.itil-atlas.loadbalancer.server.port traefik.http.routers.itil-atlas-http.entrypoints traefik.http.routers.itil-atlas-http.middlewares; do
            value="$(docker inspect --format "{{index .Config.Labels \"$key\"}}" "$id")"
            # Suppress terminal controls in container metadata; never print arbitrary labels.
            value="$(printf '%s' "$value" | LC_ALL=C tr -cd '[:print:]')"
            printf '  %s=%s\n' "$key" "$value"
        done
    done
    printf 'Published bindings above should be empty in Traefik mode. No trusted-public-TLS claim is made.\n'
}
case "$COMMAND" in configure) configure ;; disable) disable ;; status|diagnostics) status ;; esac
