#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Personal learning/revision resource, not an official PeopleCert publication.
# Bash 3.2+ on Linux, macOS, WSL or Git Bash. No dependency installation or remote SSH.
set -o pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)" || exit 1
cd "$ROOT" || exit 1
TOOL_ROOT="$ROOT"
# Git Bash native Python/Docker need C:/... paths when automatic conversion is off.
if command -v cygpath >/dev/null 2>&1; then TOOL_ROOT="$(cygpath -m "$ROOT")" || exit 1; fi
PROJECT=itilv5foundation
YES=0; PULL=0; NO_CACHE=0; NO_MENU=0
DEV_PORT=0; DEV_BIND=127.0.0.1
PORT_OPTION=0; BIND_OPTION=0; OUTPUT_OPTION=0; OUTPUT_FILE=''
MODE_OPTION=''
COMMAND=''; ARGS=()
trap 'printf "\nInterrupted; returning from the current action.\n" >&2' INT
trap 'exit 143' TERM

usage() {
    cat <<'HELP'
Usage: bash scripts/manage.sh [command] [options] [arguments]
No command: interactive numbered menu. --no-menu alone: info.

help, info                  Usage / source and deployed version (Docker optional)
develop [--port N|auto --bind IP] Build, serve dist temporarily; default free port
build, validate, test        Build outputs / validate source / Python unittest suite
install, deploy [--port N|auto] Install/rebuild this app using deploy.sh
update                      Fetch/pull --ff-only origin/main and rebuild via deploy.sh
status, start, stop          Inspect / start existing containers / stop ONLY atlas
restart, logs, health       Restart ONLY atlas / follow logs / check health and HTTP
logs-export [--output FILE] Export all available retained app logs to one private file
traefik [configure|status|disable] Existing-proxy HTTPS setup / diagnostics (menu 24)
config [N|auto BIND_IP]      Safely edit only PORT and BIND_ADDRESS in local .env
edit [template|CHAPTER]      Open src/atlas.html or data/chapters/chNN.json with EDITOR
backup, backups             Private timestamped app snapshot / list snapshots
restore [BACKUP_NAME]       Choose a snapshot; confirm exact app restore scope
clean-redeploy              Strong app-only cleanup confirmation via deploy.sh
 diagnostics                 Tool/file/Docker checks, no configuration secrets
 git-status                  Local Git status and cached origin/main comparison
rollback [COMMITTED_REF]    Guidance, or confirmed clean detached checkout (no reset)

Options: --help, -h; --no-menu; --yes (restore/rollback/clean-redeploy only);
         --pull, --no-cache (install/deploy/update/clean-redeploy only).
         --port N|auto (develop/install/deploy/update/clean-redeploy; 0 = auto).
         --bind IP (develop/deployment; default development 127.0.0.1).
         --mode direct|traefik (deployment only; persisted after healthy startup).
         --output FILE (logs-export only).
info shows deployed site addresses and the cached development URL without a daemon.
Noninteractive destructive operations require an exact command/target and --yes.
No shell input evaluation, system pruning, dependency installs or global Git changes.
Browser progress must be exported/imported in the UI; it is not stored on the server.
Normal update retains saved mode/bind/port. Browser progress is specific to the site
origin (scheme/host/port); changing the origin affects access to saved progress.
Examples:
  bash scripts/manage.sh
  bash scripts/manage.sh update --no-cache
  bash scripts/manage.sh config 8080 127.0.0.1
  bash scripts/manage.sh logs-export --output .logs/support.log
  bash scripts/manage.sh restore 20261214T103000Z-abc123 --yes
HELP
}
error() { printf 'ERROR: %s\n' "$*" >&2; return 1; }
need() { command -v "$1" >/dev/null 2>&1 || { error "Missing $1. Install it yourself using your operating system's supported package tools."; return 1; }; }
source_version() {
    local v=unknown
    if [ -f VERSION ]; then IFS= read -r v < VERSION || :; v="${v%$'\r'}"; fi
    printf '%s' "$v"
}
prepare_compose() {
    local v
    v="$(source_version)"
    [[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]] || { error 'Invalid VERSION; expected a version such as 2.0.0.'; return 1; }
    export APP_VERSION="$v"
    COMPOSE=(docker compose --project-directory "$TOOL_ROOT" --file "$TOOL_ROOT/compose.yaml" --project-name "$PROJECT")
    if [ -f "$ROOT/.env" ]; then COMPOSE+=(--env-file "$TOOL_ROOT/.env"); fi
}
docker_ready() {
    need docker || return 1
    docker compose version >/dev/null 2>&1 || { error 'Docker Compose v2 unavailable. Install/update the Compose plugin or Docker Desktop.'; return 1; }
    docker info >/dev/null 2>&1 || { error 'Docker daemon inaccessible. Start Docker Engine/Desktop; check authorized Linux socket access or Docker Desktop WSL integration. No sudo or permission changes were attempted.'; return 1; }
    prepare_compose
}
info() {
    printf '\nITIL 5 Foundation atlas | source VERSION: %s\nRepository: %s\n' "$(source_version)" "$ROOT"
    if command -v git >/dev/null 2>&1; then
        printf 'Source commit: '; git rev-parse --short HEAD 2>/dev/null || printf 'unavailable (no committed HEAD or not a Git checkout)\n'
    fi
    printf 'Deployed version: '
    local ids id
    if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && prepare_compose; then
        ids="$("${COMPOSE[@]}" ps --all --quiet atlas 2>/dev/null)" || ids=''
        if [ -n "$ids" ]; then
            printf '\n'
            while IFS= read -r id; do
                [ -n "$id" ] || continue
                docker inspect --format '  version={{index .Config.Labels "org.opencontainers.image.version"}} revision={{index .Config.Labels "org.opencontainers.image.revision"}} state={{.State.Status}}' "$id" || return 1
            done <<< "$ids"
        else printf 'not installed (or Compose status unavailable)\n'; fi
    else printf 'unknown (Docker unavailable; source operations remain usable)\n'; fi
    if [ -f "$ROOT/scripts/deploy.sh" ]; then
        deploy_action site-status || printf 'Site address lookup unavailable; source operations remain usable.\n'
    else printf 'Site address lookup unavailable (scripts/deploy.sh missing).\n'; fi
    if [ -d "$ROOT/.runtime" ] && [ ! -L "$ROOT/.runtime" ] && [ -f "$ROOT/.runtime/development-status.txt" ] && [ ! -L "$ROOT/.runtime/development-status.txt" ]; then
        printf 'Development URL record (cached; not a current health check):\n'
        cat "$ROOT/.runtime/development-status.txt"
    fi
    printf 'Personal learning resource; browser progress lives on each device.\n'
}
# File work uses Python's stdlib, never sources .env, and refuses symbolic links.
files() {
    need python3 || return 1
    python3 - "$TOOL_ROOT" "$@" <<'PY'
import datetime, ipaddress, json, os, re, shutil, stat, subprocess, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
op, *args = sys.argv[2:]
allowed = ('.env', 'VERSION', 'data/chapters', 'data/mock-exam.json', 'src/atlas.html', 'src/progress-storage.js', 'src/mock-test.js', 'src/mock-test.css', 'dist', 'artifacts', 'downloads')

def safe(path):
    if not path.is_relative_to(root):
        raise ValueError('Path outside application refused')
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        if current.is_symlink():
            raise ValueError('Symbolic links refused: ' + str(current.relative_to(root)))
    if path.is_dir():
        for child in path.rglob('*'):
            if child.is_symlink() or not (child.is_file() or child.is_dir()):
                raise ValueError('Non-regular backup/app entry refused')
    elif path.exists() and not path.is_file():
        raise ValueError('Non-regular application file refused')
    return path

def values(port, bind):
    if port == 'auto':
        port = '0'
    if not re.fullmatch(r'[0-9]{1,5}', port) or not 0 <= int(port) <= 65535:
        raise ValueError('PORT must be auto or an integer from 0 to 65535 (0 = auto)')
    if '%' in bind:
        raise ValueError('BIND_ADDRESS must be an IPv4/IPv6 literal without a zone')
    try:
        ipaddress.ip_address(bind)
    except ValueError:
        raise ValueError('BIND_ADDRESS must be a valid IPv4/IPv6 literal') from None
    return str(int(port)), bind

def config_values():
    result = {'PORT': '0', 'BIND_ADDRESS': '127.0.0.1'}
    path = safe(root / '.env')
    if path.exists():
        for line in path.read_text().splitlines():
            match = re.match(r'^\s*(?:export\s+)?(PORT|BIND_ADDRESS)\s*=\s*(.*?)\s*$', line)
            if match:
                result[match[1]] = match[2].strip('"\'')
    if result['BIND_ADDRESS'].startswith('[') and result['BIND_ADDRESS'].endswith(']'):
        result['BIND_ADDRESS'] = result['BIND_ADDRESS'][1:-1]
    return values(result['PORT'], result['BIND_ADDRESS'])

def backups_dir():
    path = safe(root / 'backups')
    path.mkdir(mode=0o700, exist_ok=True)
    path.chmod(0o700)
    return path

def private_tree(path):
    path.chmod(0o700 if path.is_dir() else 0o600)
    if path.is_dir():
        for child in path.rglob('*'):
            child.chmod(0o700 if child.is_dir() else 0o600)

def snapshot(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', name):
        raise ValueError('Choose a backup NAME from backups, not a path')
    path = safe(backups_dir() / name)
    if not path.is_dir():
        raise ValueError('Backup does not exist')
    meta = json.loads((safe(path / 'manifest.json')).read_text())
    if meta.get('application') != 'itilv5foundation' or meta.get('format') != 1:
        raise ValueError('Not an application backup')
    entries = meta.get('entries')
    if not isinstance(entries, list) or not entries or len(set(entries)) != len(entries):
        raise ValueError('Invalid backup scope')
    for entry in entries:
        if entry not in allowed:
            raise ValueError('Backup contains a path outside the allowed application scope')
        src = safe(path / entry)
        if not src.exists():
            raise ValueError('Backup is incomplete: ' + entry)
        if (entry in ('.env', 'VERSION', 'data/mock-exam.json', 'src/atlas.html', 'src/progress-storage.js', 'src/mock-test.js', 'src/mock-test.css')) != src.is_file():
            raise ValueError('Invalid backup entry type')
        safe(root / entry)
    return path, entries

try:
    if op == 'validate':
        paths = sorted(safe(root / 'data/chapters').glob('ch[0-9][0-9].json'))
        if not paths:
            raise ValueError('No chapter JSON files found')
        for path in paths:
            safe(path)
            data = json.loads(path.read_text())
            if not isinstance(data, dict) or data.get('id') != path.stem or not isinstance(data.get('sections'), list):
                raise ValueError('Invalid chapter structure: ' + path.name)
        template = safe(root / 'src/atlas.html').read_text()
        if template.count('__ATLAS_DATA__') != 1:
            raise ValueError('Template must contain exactly one __ATLAS_DATA__ placeholder')
        if '__ATLAS_MOCK__' in template or '__ATLAS_MOCK_CSS__' in template:
            if template.count('__ATLAS_MOCK__') != 1 or template.count('__ATLAS_MOCK_CSS__') != 1:
                raise ValueError('Mock-test template placeholders must each appear exactly once')
            for entry in ('src/mock-test.js', 'src/mock-test.css', 'data/mock-exam.json'):
                if not safe(root / entry).is_file():
                    raise ValueError('Missing mock-test source: ' + entry)
            paper = json.loads(safe(root / 'data/mock-exam.json').read_text())
            if (not isinstance(paper, dict) or len(paper.get('questions', [])) != 40
                    or paper.get('passPercent') != 80 or paper.get('durationMinutes') != 60):
                raise ValueError('Invalid mock-test paper: expected 40 questions, 60 minutes and 80% benchmark')
        print('Source JSON and template valid. Full content-contract validation also runs during build.')
    elif op == 'check-bind':
        port, bind = values(*args)
        print(port, bind)
    elif op == 'current-config':
        print(*config_values())
    elif op == 'current-mode':
        path = safe(root / '.env')
        mode = 'direct'
        if path.exists():
            for line in path.read_text().splitlines():
                match = re.match(r'^\s*(?:export\s+)?DEPLOY_MODE\s*=\s*(.*?)\s*$', line)
                if match:
                    mode = match[1].strip('"\'')
        if mode not in ('direct', 'traefik'):
            raise ValueError('Invalid DEPLOY_MODE; expected direct or traefik')
        print(mode)
    elif op == 'direct-mode':
        path = safe(root / '.env')
        text = path.read_text() if path.exists() else ''
        lines, seen = [], False
        for line in text.splitlines(keepends=True):
            if re.match(r'^\s*(?:export\s+)?DEPLOY_MODE\s*=', line):
                lines.append('DEPLOY_MODE=direct\n')
                seen = True
            else:
                lines.append(line)
        text = ''.join(lines)
        if text and not text.endswith('\n'):
            text += '\n'
        if not seen:
            text += 'DEPLOY_MODE=direct\n'
        fd, temporary = tempfile.mkstemp(prefix='.env-edit-', dir=root)
        try:
            with os.fdopen(fd, 'w') as stream:
                stream.write(text)
            os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        print('Saved DEPLOY_MODE=direct only; existing proxy and other settings untouched.')
    elif op == 'config':
        port, bind = values(*args)
        path = safe(root / '.env')
        fallback = safe(root / '.env.example')
        text = path.read_text() if path.exists() else (fallback.read_text() if fallback.exists() else '')
        if path.exists():
            saved = safe(root / '.envbackup')
            if saved.exists():
                saved.chmod(0o600)
            else:
                saved.touch(mode=0o600)
            shutil.copyfile(path, saved)
            saved.chmod(0o600)
        stored_bind = bind  # Compose long-form host_ip requires a bare IP literal.
        replacements = {'PORT': port, 'BIND_ADDRESS': stored_bind}
        seen, lines = set(), []
        for line in text.splitlines(keepends=True):
            match = re.match(r'^\s*(?:export\s+)?(PORT|BIND_ADDRESS)\s*=', line)
            if match:
                key = match[1]
                lines.append(key + '=' + replacements[key] + '\n')
                seen.add(key)
            else:
                lines.append(line)
        result = ''.join(lines)
        if result and not result.endswith('\n'):
            result += '\n'
        result += ''.join(key + '=' + value + '\n' for key, value in replacements.items() if key not in seen)
        fd, temporary = tempfile.mkstemp(prefix='.env-edit-', dir=root)
        try:
            with os.fdopen(fd, 'w') as stream:
                stream.write(result)
            os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        print('Saved only PORT/BIND_ADDRESS; unknown .env lines preserved. No secrets displayed.')
        print('PORT=' + port + '; BIND_ADDRESS=' + stored_bind)
        if not ipaddress.ip_address(bind).is_loopback:
            print('WARNING: non-loopback bind may expose this unauthenticated app. Use firewall, HTTPS and access controls.')
        print('Run install/deploy to recreate the container with changed port/bind settings.')
    elif op == 'backup':
        entries = [entry for entry in allowed if safe(root / entry).exists()]
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        target = Path(tempfile.mkdtemp(prefix=stamp + '-', dir=backups_dir()))
        try:
            for entry in entries:
                src, dest = root / entry, target / entry
                dest.parent.mkdir(parents=True, exist_ok=True)
                if src.is_dir():
                    shutil.copytree(src, dest)
                else:
                    shutil.copyfile(src, dest)
            commit = 'unknown'
            if shutil.which('git'):
                proc = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True)
                if proc.returncode == 0 and re.fullmatch(r'[0-9a-f]{40,64}\s*', proc.stdout):
                    commit = proc.stdout.strip()
            version = (root / 'VERSION').read_text().strip() if 'VERSION' in entries else 'unknown'
            meta = {'application': 'itilv5foundation', 'format': 1, 'created_utc': stamp,
                    'version': version, 'commit': commit, 'entries': entries}
            (target / 'manifest.json').write_text(json.dumps(meta, indent=2) + '\n')
            private_tree(target)
        except Exception:
            shutil.rmtree(target)  # Only this freshly created application snapshot.
            raise
        print('Private app backup: ' + str(target))
        print('Contains .env if present; NEVER commit or publish backups/. Browser progress is excluded.')
    elif op == 'backups':
        for path in sorted(backups_dir().iterdir()):
            if path.is_dir() and not path.is_symlink() and (path / 'manifest.json').is_file():
                print(path.name)
    elif op in ('restore-scope', 'restore'):
        path, entries = snapshot(args[0])
        if op == 'restore-scope':
            print('RESTORE ' + path.name + ': overwrite only these app paths: ' + ', '.join(entries))
            print('Directories are merged; newer files are not deleted. No Docker, Git history or system files are restored.')
            print('Browser local progress is NOT in this backup. Containers must be rebuilt afterwards.')
        else:
            for entry in entries:
                src, dest = path / entry, root / entry
                dest.parent.mkdir(parents=True, exist_ok=True)
                if src.is_dir():
                    shutil.copytree(src, dest, dirs_exist_ok=True)
                else:
                    if entry == '.env':
                        if dest.exists():
                            dest.chmod(0o600)
                        else:
                            dest.touch(mode=0o600)
                    shutil.copyfile(src, dest)
                    if entry == '.env':
                        dest.chmod(0o600)
            print('App files/settings restored. Review source, validate/build, then install WITHOUT --pull.')
    elif op == 'health-http':
        import urllib.request
        settings = {'DEPLOY_MODE': 'direct', 'SITE_DOMAIN': ''}
        path = safe(root / '.env')
        if path.exists():
            for line in path.read_text().splitlines():
                match = re.match(r'^\s*(?:export\s+)?(DEPLOY_MODE|SITE_DOMAIN)\s*=\s*(.*?)\s*$', line)
                if match:
                    settings[match[1]] = match[2].strip('"\'')
        if settings['DEPLOY_MODE'] == 'traefik':
            domain = settings['SITE_DOMAIN']
            if not re.fullmatch(r'(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', domain):
                raise ValueError('Traefik health requires a valid configured SITE_DOMAIN')
            url = 'https://' + domain + '/healthz'
        elif settings['DEPLOY_MODE'] == 'direct':
            port, bind = config_values()
            address = ipaddress.ip_address(bind)
            host = ('::1' if address.version == 6 else '127.0.0.1') if address.is_unspecified else bind
            if ':' in host:
                host = '[' + host + ']'
            url = 'http://' + host + ':' + port + '/healthz'
        else:
            raise ValueError('Invalid DEPLOY_MODE; expected direct or traefik')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=5) as response:
            print('HTTP health: ' + str(response.status) + ' ' + url)
    else:
        raise ValueError('Unknown file operation')
except (ValueError, OSError, KeyError, TypeError) as exc:
    print('ERROR: ' + str(exc), file=sys.stderr)
    sys.exit(1)
PY
}
build() { need python3 && python3 "$TOOL_ROOT/scripts/build.py"; }
deploy_action() {
    local action="$1"; shift
    [ -f "$ROOT/scripts/deploy.sh" ] || { error 'scripts/deploy.sh missing; restore a complete checkout.'; return 1; }
    bash "$ROOT/scripts/deploy.sh" "$action" "$@"
}
traefik_action() {
    [ -f "$ROOT/scripts/traefik.sh" ] || { error 'scripts/traefik.sh missing; restore a complete checkout.'; return 1; }
    bash "$ROOT/scripts/traefik.sh" "$@"
}
confirm() {
    local token="$1" answer
    if [ "$YES" -eq 1 ]; then return 0; fi
    [ -t 0 ] || { error "Unattended action refused. Specify this exact command/target with --yes, or confirm in a terminal."; return 1; }
    printf 'Type %s to confirm, anything else cancels: ' "$token"
    IFS= read -r answer || return 1
    [ "$answer" = "$token" ] || { error 'Cancelled; no changes made.'; return 1; }
}
config() {
    local port bind
    if [ "${#ARGS[@]}" -eq 2 ]; then port="${ARGS[0]}"; bind="${ARGS[1]}";
    elif [ "${#ARGS[@]}" -eq 0 ] && [ -t 0 ]; then
        printf 'App port (1-65535 or auto; 0 also means auto): '; IFS= read -r port || return 1
        printf 'Bind IP (127.0.0.1 recommended; 0.0.0.0 exposes app): '; IFS= read -r bind || return 1
    else error 'Usage: config PORT BIND_IP (or interactive config).'; return 1; fi
    files config "$port" "$bind"
}
edit() {
    local target="${ARGS[0]:-}" number path editor="${EDITOR:-vi}"
    if [ -z "$target" ] && [ -t 0 ]; then
        printf 'Edit template or chapter number (1-16): '; IFS= read -r target || return 1
    fi
    case "$target" in
        template) path="$ROOT/src/atlas.html" ;;
        *) [[ "$target" =~ ^[0-9]{1,2}$ ]] || { error 'Choose template or a chapter number 1-16.'; return 1; }
           number=$((10#$target))
           [ "$number" -ge 1 ] && [ "$number" -le 16 ] || { error 'Chapter must be 1-16.'; return 1; }
           printf -v path '%s/data/chapters/ch%02d.json' "$ROOT" "$number" ;;
    esac
    [ -f "$path" ] && [ ! -L "$path" ] && [ ! -L "$(dirname "$path")" ] && [ ! -L "$ROOT/data" ] && [ ! -L "$ROOT/src" ] || { error 'Editable app file missing or symlink refused.'; return 1; }
    local editor_args=()
    if command -v "$editor" >/dev/null 2>&1; then editor_args=("$editor");
    else read -r -a editor_args <<< "$editor"; fi
    [ "${#editor_args[@]}" -gt 0 ] && need "${editor_args[0]}" || return 1
    if command -v cygpath >/dev/null 2>&1; then path="$(cygpath -m "$path")" || return 1; fi
    "${editor_args[@]}" "$path"
    printf 'Edit finished. Run validate, build and deploy when ready.\n'
}
restore() {
    local name="${ARGS[0]:-}"
    if [ -z "$name" ] && [ -t 0 ]; then
        files backups || return 1
        printf 'Choose an existing backup NAME: '; IFS= read -r name || return 1
    fi
    [ -n "$name" ] || { error 'Usage: restore BACKUP_NAME [--yes].'; return 1; }
    files restore-scope "$name" || return 1
    confirm "restore $name" || return 1
    files backup || return 1  # A safety snapshot is made AFTER the new confirmation.
    files restore "$name"
}
git_status() {
    need git || return 1
    git status --short || return 1
    printf 'Source VERSION: %s\nHEAD: ' "$(source_version)"
    git rev-parse --short HEAD || return 1
    if git rev-parse --verify origin/main >/dev/null 2>&1; then
        printf 'Cached origin/main: '; git rev-parse --short origin/main
        printf 'Commit difference (local-only remote-only): '; git rev-list --left-right --count HEAD...origin/main
        printf 'Cached remote VERSION: '; git show origin/main:VERSION 2>/dev/null || printf 'unavailable\n'
    else printf 'No cached origin/main. update fetches GitHub then performs only a fast-forward pull.\n'; fi
    printf 'No fetch or working-tree changes were made by git-status.\n'
}
rollback() {
    local target="${ARGS[0]:-}" commit dirty
    if [ -z "$target" ]; then
        printf 'Rollback: preserve your changes and run backup; inspect git log --oneline.\n'
        printf 'Then run manage.sh rollback COMMITTED_REF for a confirmed clean detached checkout.\n'
        printf 'Deploy it with manage.sh install WITHOUT --pull. Return using git switch main.\n'
        printf 'No force/reset, no automatic deployment, no browser progress recovery.\n'
        return 0
    fi
    [[ "$target" != -* ]] || { error 'Rollback ref cannot begin with a dash.'; return 1; }
    need git || return 1
    commit="$(git rev-parse --verify "${target}^{commit}" 2>/dev/null)" || { error 'Target must resolve to an existing committed Git ref.'; return 1; }
    [[ "$commit" =~ ^[0-9a-f]{40,64}$ ]] || { error 'Invalid commit returned by Git.'; return 1; }
    dirty="$(git status --porcelain)" || return 1
    [ -z "$dirty" ] || { error 'Working tree is dirty. Commit/preserve changes yourself; no reset or stash was attempted.'; return 1; }
    printf 'Checkout committed app target %s in detached HEAD. This does not restore browser progress or deploy.\n' "$commit"
    confirm "rollback $commit" || return 1
    git switch --detach "$commit" || return 1
    printf 'Checked out target. Run install WITHOUT --pull; return with git switch main.\n'
}
health() {
    docker_ready || return 1
    local ids id details result=0
    ids="$("${COMPOSE[@]}" ps --all --quiet atlas)" || return 1
    [ -n "$ids" ] || { error 'No atlas container installed. Run install first.'; return 1; }
    while IFS= read -r id; do
        details="$(docker inspect --format '{{.State.Running}} {{if .State.Health}}{{.State.Health.Status}}{{else}}unconfigured{{end}}' "$id")" || result=1
        printf 'Container %s: running/health=%s\n' "$id" "$details"
        case "$details" in 'true healthy') : ;; *) result=1 ;; esac
    done <<< "$ids"
    files health-http || result=1
    return "$result"
}
diagnostics() {
    printf 'App diagnostics (no environment contents or credentials):\n'
    printf 'Bash: %s\n' "$BASH_VERSION"
    local tool path
    for tool in python3 git docker; do
        if command -v "$tool" >/dev/null 2>&1; then "$tool" --version; else printf '%s: missing\n' "$tool"; fi
    done
    for path in VERSION compose.yaml Dockerfile scripts/build.py scripts/deploy.sh src/atlas.html src/progress-storage.js src/mock-test.js src/mock-test.css data/mock-exam.json data/chapters dist; do
        if [ -e "$ROOT/$path" ] && [ ! -L "$ROOT/$path" ]; then printf 'present: %s\n' "$path"; else printf 'missing or symlink: %s\n' "$path"; fi
    done
    if command -v git >/dev/null 2>&1; then
        for path in .env .envbackup backups; do
            if git ls-files --error-unmatch "$path" >/dev/null 2>&1; then printf 'WARNING: private %s is tracked; remove from public Git carefully.\n' "$path";
            elif git check-ignore -q "$path" 2>/dev/null; then printf 'ignored: %s\n' "$path";
            else printf 'WARNING: ensure %s is ignored before any Git commit.\n' "$path"; fi
        done
    fi
    if docker_ready; then
        docker compose version
        "${COMPOSE[@]}" config --quiet && printf 'Compose configuration valid (not displayed).\n'
        "${COMPOSE[@]}" ps --all atlas
    else printf 'Docker checks unavailable; nothing was installed or changed.\n'; fi
}
run_action() {
    local action="$1" deploy_args=()
    case "$action" in
        help) usage ;; info) info ;; build) build ;; validate) files validate ;;
        test) need python3 && python3 -m unittest discover -s "$TOOL_ROOT/tests" -p 'test_*.py' ;;
        develop)
            files check-bind "$DEV_PORT" "$DEV_BIND" >/dev/null || return 1
            build || return 1
            python3 "$TOOL_ROOT/scripts/preview.py" --port "$DEV_PORT" --bind "$DEV_BIND" --directory "$TOOL_ROOT/dist" --status-file "$TOOL_ROOT/.runtime/development-status.txt"
            local code=$?
            printf 'Development server stopped.\n'
            return "$code" ;;
        install|deploy|update|clean-redeploy)
            if [ "$PULL" -eq 1 ] || [ "$action" = update ]; then deploy_args+=(--pull); fi
            if [ "$NO_CACHE" -eq 1 ]; then deploy_args+=(--no-cache); fi
            if [ "$YES" -eq 1 ]; then deploy_args+=(--yes); fi
            if [ -n "$MODE_OPTION" ]; then deploy_args+=(--mode "$MODE_OPTION"); fi
            if [ "$PORT_OPTION" -eq 1 ]; then deploy_args+=(--port "$DEV_PORT"); fi
            if [ "$BIND_OPTION" -eq 1 ]; then deploy_args+=(--bind "$DEV_BIND"); fi
            if [ "$action" = deploy ]; then action=install; fi
            deploy_action "$action" "${deploy_args[@]}" ;;
        status|logs|stop) deploy_action "$action" ;;
        traefik) traefik_action "${ARGS[0]:-status}" ;;
        traefik-config) traefik_action configure ;;
        traefik-status) traefik_action status ;;
        logs-export)
            if [ "$OUTPUT_OPTION" -eq 1 ]; then deploy_action logs-export --output "$OUTPUT_FILE";
            else deploy_action logs-export; fi ;;
        start|restart) docker_ready && "${COMPOSE[@]}" "$action" atlas ;;
        health) health ;; config) config ;; edit) edit ;;
        backup) files backup ;; backups|list-backups) files backups ;;
        restore) restore ;; diagnostics) diagnostics ;; git-status) git_status ;; rollback) rollback ;;
        *) error "Unknown command: $action. Use --help." ;;
    esac
}
menu_read() {
    printf '%s' "$1"
    IFS= read -r REPLY || return 1
    case "$REPLY" in c|cancel|back) printf 'Cancelled; returning to menu.\n'; return 1 ;; esac
}
menu_yes_no() {
    while :; do
        menu_read "$1 (y/n; c cancels): " || return 1
        case "$REPLY" in y|yes) REPLY=1; return 0 ;; n|no|'') REPLY=0; return 0 ;;
            *) printf 'Enter y, n, or c.\n' ;; esac
    done
}
guided_action() {
    local action="$1" saved saved_port saved_bind mode=direct set_direct=0 target
    printf '\nAction: %s. Enter c/back at any prompt to return to the menu.\n' "$action"
    case "$action" in
        develop|install|update|clean-redeploy)
            saved_port=0; saved_bind=127.0.0.1
            if [ "$action" != develop ]; then
                saved="$(files current-config)" || return 1
                read -r saved_port saved_bind <<< "$saved"
                mode="$(files current-mode)" || return 1
            fi
            while :; do
                if [ "$action" = develop ]; then
                    menu_read 'Preview access: 1 local, 2 public, 4 keep, 0 cancel: ' || return 1
                else
                    menu_read 'Deployment: 1 local direct, 2 public direct, 3 Traefik HTTPS, 4 keep existing, 0 cancel: ' || return 1
                fi
                case "$REPLY" in
                    local|1|'') DEV_BIND=127.0.0.1; mode=direct; set_direct=1; break ;;
                    public|2) DEV_BIND=0.0.0.0; mode=direct; set_direct=1; break ;;
                    traefik|3)
                        if [ "$action" = develop ]; then printf 'Temporary preview supports local/public only.\n'; continue; fi
                        traefik_action configure || return 1; mode=traefik; break ;;
                    keep|4) DEV_BIND="$saved_bind"; break ;;
                    0) printf 'Cancelled; returning to menu.\n'; return 1 ;;
                    *) printf 'Choose local, public, Traefik, keep, or cancel.\n' ;;
                esac
            done
            if [ "$mode" = direct ]; then
            BIND_OPTION=1
            case "$DEV_BIND" in 127.*|::1) : ;;
                *) printf 'WARNING: public/non-loopback deployment has NO AUTHENTICATION. Arrange firewall, HTTPS/reverse proxy and access controls; binding alone does not configure public routing or DNS.\n' ;; esac
            while :; do
                if [ "$action" = develop ]; then
                    menu_read 'Port: auto (default), manual, keep, numeric port, or c: ' || return 1
                else
                    menu_read 'Port: Enter keeps existing (auto only if none), auto, manual, keep, numeric port, or c: ' || return 1
                fi
                PORT_OPTION=1
                case "$REPLY" in
                    auto) DEV_PORT=auto; break ;;
                    ''|keep)
                        if [ "$action" = develop ]; then DEV_PORT=auto;
                        elif [ "$saved_port" -ne 0 ]; then DEV_PORT="$saved_port";
                        else DEV_PORT=keep; PORT_OPTION=0; fi
                        break ;;
                    manual) menu_read 'Manual port (1-65535; c cancels): ' || return 1 ;;
                esac
                if [[ "$REPLY" =~ ^[0-9]{1,5}$ ]] && [ "$((10#$REPLY))" -le 65535 ]; then DEV_PORT="$REPLY"; break; fi
                printf 'Choose auto, keep, or a port from 0 to 65535 (0 = auto).\n'
            done
            else
                printf 'Traefik HTTPS uses the existing proxy network and internal port 8080; no host --port/--bind flags are sent.\n'
            fi
            if [ "$action" != develop ]; then
                menu_yes_no 'Build without Docker cache?' || return 1; NO_CACHE="$REPLY"
                if [ "$action" = install ]; then
                    menu_yes_no 'Fetch/pull GitHub origin/main with fast-forward-only safety?' || return 1; PULL="$REPLY"
                elif [ "$action" = update ]; then
                    printf 'Update fetches GitHub main; already-current commits skip pull. Actual pulls require a clean main checkout and fast-forward-only safety.\n'
                fi
            fi
            printf 'Review: %s; mode=%s; bind=%s; port=%s; no-cache=%s; pull=%s.\n' "$action" "$mode" "$DEV_BIND" "$DEV_PORT" "$NO_CACHE" "$PULL"
            if [ "$action" = clean-redeploy ]; then printf 'Core deployment still requires its fresh exact app-only cleanup confirmation.\n'; fi ;;
        traefik)
            while :; do
                menu_read 'Traefik: 1 configure HTTPS, 2 status/diagnostics, 3 disable app proxy mode, 0 back: ' || return 1
                case "$REPLY" in
                    1|configure) traefik_action configure; return $? ;;
                    2|status) traefik_action status; return $? ;;
                    3|disable) traefik_action disable; return $? ;;
                    0) printf 'Returning to menu.\n'; return 0 ;;
                    *) printf 'Choose 1, 2, 3, or 0. Existing Traefik is never stopped or replaced.\n' ;;
                esac
            done ;;
        logs-export)
            printf 'Scope: all retained atlas application logs, one private file; no .env or unrelated system logs.\n'
            menu_read 'Output file (Enter for .logs/timestamp.log; c cancels): ' || return 1
            if [ -n "$REPLY" ]; then OUTPUT_OPTION=1; OUTPUT_FILE="$REPLY"; fi ;;
        config)
            menu_read 'App port (number/auto; c cancels): ' || return 1; ARGS=("$REPLY")
            menu_read 'Bind IP (127.0.0.1 local / 0.0.0.0 public; c cancels): ' || return 1; ARGS+=("$REPLY") ;;
        edit)
            menu_read 'Edit template or chapter number 1-16 (c cancels): ' || return 1; ARGS=("$REPLY") ;;
        restore)
            files backups || return 1
            menu_read 'Existing backup NAME (c cancels): ' || return 1; ARGS=("$REPLY") ;;
        rollback)
            menu_read 'Committed ref (Enter for guidance; c cancels): ' || return 1
            if [ -n "$REPLY" ]; then ARGS=("$REPLY"); fi ;;
        help) run_action help; return $? ;;
        *) printf 'Review: run %s only for this application. No dependencies will be installed.\n' "$action" ;;
    esac
    menu_read 'Press Enter to continue, or c to cancel: ' || return 1
    if [ -n "$REPLY" ]; then printf 'Cancelled; press Enter to confirm an action.\n'; return 1; fi
    if [ "$set_direct" -eq 1 ] && [ "$action" != develop ]; then MODE_OPTION=direct; fi
    run_action "$action"
}
menu() {
    local choice action code
    while :; do
        info
        cat <<'MENU'

 1 Develop             2 Build               3 Validate
 4 Test                5 Install/deploy      6 Update GitHub latest
 7 Status              8 Start               9 Stop
10 Restart            11 Logs               12 Health
13 Config             14 Edit source        15 Backup
16 List backups       17 Restore            18 Clean-redeploy
19 Diagnostics        20 Git status         21 Rollback guidance
22 Help               23 Export all logs     0 Quit
24 Traefik HTTPS setup/diagnostics
MENU
        printf 'Choose an action: '
        if ! IFS= read -r choice; then printf '\nGoodbye.\n'; return 0; fi
        case "$choice" in
            0|q|quit) printf 'Goodbye.\n'; return 0 ;;
            1) action=develop ;; 2) action=build ;; 3) action=validate ;; 4) action=test ;;
            5) action=install ;; 6) action=update ;; 7) action=status ;; 8) action=start ;;
            9) action=stop ;; 10) action=restart ;; 11) action=logs ;; 12) action=health ;;
            13) action=config ;; 14) action=edit ;; 15) action=backup ;; 16) action=backups ;;
            17) action=restore ;; 18) action=clean-redeploy ;; 19) action=diagnostics ;;
            20) action=git-status ;; 21) action=rollback ;; 22) action=help ;; 23) action=logs-export ;; 24) action=traefik ;;
            *) printf 'Invalid selection; enter one menu number or q.\n'; continue ;;
        esac
        # Destructive menu actions ALWAYS require fresh confirmation, regardless of flags.
        YES=0; PULL=0; NO_CACHE=0; ARGS=()
        PORT_OPTION=0; BIND_OPTION=0; OUTPUT_OPTION=0; OUTPUT_FILE=''; DEV_PORT=0; DEV_BIND=127.0.0.1
        MODE_OPTION=''
        guided_action "$action"; code=$?
        if [ "$code" -ne 0 ]; then printf 'Action ended with exit %s; review the message and retry.\n' "$code" >&2; fi
    done
}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --help|-h) usage; exit 0 ;;
        --no-menu) NO_MENU=1 ;;
        --yes) YES=1 ;; --pull) PULL=1 ;; --no-cache) NO_CACHE=1 ;;
        --port|--bind)
            [ "$#" -ge 2 ] || { error "$1 needs a value."; exit 2; }
            if [ "$1" = --port ]; then PORT_OPTION=1; DEV_PORT="$2"; else BIND_OPTION=1; DEV_BIND="$2"; fi
            shift ;;
        --mode)
            [ "$#" -ge 2 ] || { error '--mode needs direct or traefik.'; exit 2; }
            case "$2" in direct|traefik) MODE_OPTION="$2" ;; *) error '--mode needs direct or traefik.'; exit 2 ;; esac
            shift ;;
        --output)
            [ "$#" -ge 2 ] && [ -n "$2" ] && [[ "$2" != --* ]] || { error '--output needs a file path.'; exit 2; }
            OUTPUT_OPTION=1; OUTPUT_FILE="$2"
            shift ;;
        --*) error "Unknown option: $1"; exit 2 ;;
        *) if [ -z "$COMMAND" ]; then COMMAND="$1"; else ARGS+=("$1"); fi ;;
    esac
    shift
done
if [ -z "$COMMAND" ]; then
    if [ "$YES" -ne 0 ] || [ "$PULL" -ne 0 ] || [ "$NO_CACHE" -ne 0 ] || [ "$PORT_OPTION" -ne 0 ] || [ "$BIND_OPTION" -ne 0 ] || [ "$OUTPUT_OPTION" -ne 0 ] || [ -n "$MODE_OPTION" ]; then error 'Options require an explicit command.'; exit 2; fi
    if [ "$NO_MENU" -eq 1 ]; then info; exit $?; fi
    menu; exit $?
fi
case "$COMMAND" in
    install|deploy|update|clean-redeploy) ;;
    *) if [ "$PULL" -ne 0 ] || [ "$NO_CACHE" -ne 0 ] || [ -n "$MODE_OPTION" ]; then error 'Build/mode flags apply only to deployment actions.'; exit 2; fi ;;
esac
case "$COMMAND" in
    restore|rollback|clean-redeploy) ;;
    *) if [ "$YES" -ne 0 ]; then error '--yes applies only to restore, rollback or clean-redeploy.'; exit 2; fi ;;
esac
if [ "$BIND_OPTION" -ne 0 ]; then
    case "$COMMAND" in
        develop|install|deploy|update|clean-redeploy) files check-bind "$DEV_PORT" "$DEV_BIND" >/dev/null || exit 2 ;;
        *) error '--bind applies only to develop or deployment actions.'; exit 2 ;;
    esac
fi
if [ "$OUTPUT_OPTION" -ne 0 ] && [ "$COMMAND" != logs-export ]; then error '--output applies only to logs-export.'; exit 2; fi
if [ "$PORT_OPTION" -ne 0 ]; then
    case "$COMMAND" in
        develop|install|deploy|update|clean-redeploy) ;;
        *) error '--port applies only to develop or deployment actions.'; exit 2 ;;
    esac
    if [ "$DEV_PORT" != auto ]; then
        [[ "$DEV_PORT" =~ ^[0-9]{1,5}$ ]] && [ "$((10#$DEV_PORT))" -le 65535 ] || { error '--port must be auto or 0-65535.'; exit 2; }
    fi
fi
case "$COMMAND" in
    config) [ "${#ARGS[@]}" -eq 0 ] || [ "${#ARGS[@]}" -eq 2 ] || { error 'config needs PORT BIND_IP.'; exit 2; } ;;
    edit|restore|rollback|traefik) [ "${#ARGS[@]}" -le 1 ] || { error 'This command takes at most one target.'; exit 2; } ;;
    *) [ "${#ARGS[@]}" -eq 0 ] || { error 'Unexpected command arguments.'; exit 2; } ;;
esac
run_action "$COMMAND"
exit $?
