#!/usr/bin/env bash
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Personal learning/revision resource, not an official PeopleCert publication.
# Standalone Bash 3.2+ helper: copy/download anywhere, including /tmp.
# Requires Git and standard OS utilities only; never invokes Docker or Python.
set -Eeuo pipefail
export GIT_OPTIONAL_LOCKS=0
export MSYS_NO_PATHCONV=1
export LC_ALL=C

MODE=check
MODE_SET=0
REPO_ARG=''
REPO=''
RECOVERY=''
STASH_NAME=''
STASH_OID=''
OLD_STASH=''
HEAD_OID=''
TARGET_OID=''

usage() {
    cat <<'HELP'
Usage: bash /tmp/itil-fix-install.sh --repo DIRECTORY [--check | --apply]
       bash /tmp/itil-fix-install.sh --help

--repo DIRECTORY  Required checkout root; spaces and symlink paths are supported.
--check           Default: validate origin/main, fetch main, report paths and plan.
                  No working-tree edits, stash, pull, or recovery directory.
--apply           Explicit consent to temporarily stash tracked/staged changes and
                  untracked files ONLY when a fast-forward update is necessary.
                  Ignored .env, logs and backups stay in place. Their contents are
                  never displayed. Do not edit files/run other Git commands during
                  this operation. Private recovery evidence is saved under HOME,
                  outside the repository, and the exact stash is NEVER dropped.

Requires main and declared origin https://github.com/lalitnayyar/itilv5foundation.git
(or its GitHub SSH equivalent). Divergence, active Git operations, unexpected
origins, and updates colliding with ignored files are refused before stashing.
An already-current checkout is left untouched, even when dirty.
Conflicts stop nonzero for manual resolution; no reset, clean, force, or rollback.
Success prints the next management command, but DOES NOT deploy, invoke Docker,
start/stop services, or change proxy/configuration settings.

Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
HELP
}

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# Locate our unique label, not a movable stash@{0}. This also runs on interrupted
# or failed stash creation, where Git may already have created a recovery object.
find_our_stash() {
    local oid subject
    [ -n "$STASH_NAME" ] && [ -z "$STASH_OID" ] || return 0
    while IFS=$'\t' read -r oid subject; do
        if [ "$subject" = "On main: $STASH_NAME" ] && [ "$oid" != "$OLD_STASH" ]; then
            STASH_OID="$oid"
            if [ -n "$RECOVERY" ]; then
                printf '%s\n' "$STASH_OID" > "$RECOVERY/stash-oid.txt"
                chmod 600 "$RECOVERY/stash-oid.txt"
            fi
            break
        fi
    done < <(git stash list --format='%H%x09%gs' 2>/dev/null)
}

on_exit() {
    local code="$1"
    trap - EXIT ERR INT TERM
    set +e
    set +u
    find_our_stash
    if [ -n "$RECOVERY" ]; then
        printf '\nPrivate recovery directory (retained): %s\n' "$RECOVERY" >&2
        if [ -n "$STASH_OID" ]; then
            printf 'Exact recovery stash OID (retained; never dropped): %s\n' "$STASH_OID" >&2
        else
            printf 'No helper stash OID found; inspect the private evidence and Git status.\n' >&2
        fi
    fi
    if [ "$code" -ne 0 ]; then
        printf 'Stopped. No automatic rollback, reset, clean, force, or deletion was attempted.\n' >&2
        if [ -n "$STASH_OID" ]; then
            printf 'Inspect the working tree and saved diffs before manual recovery:\n' >&2
            printf '  git -C %q status --short\n' "$REPO" >&2
            printf '  git -C %q stash show --stat %q\n' "$REPO" "$STASH_OID" >&2
            printf 'If conflicts exist, resolve them manually and review staging with git diff --cached.\n' >&2
            printf 'Do not blindly reapply the stash over a partial/conflicted application.\n' >&2
            printf 'When the working tree is safe for recovery, the exact command is:\n' >&2
            printf '  git -C %q stash apply --index %q\n' "$REPO" "$STASH_OID" >&2
        fi
    fi
    exit "$code"
}
trap 'on_exit $?' EXIT
trap 'printf "ERROR: Unexpected command failure at line %s.\n" "$LINENO" >&2' ERR
trap 'printf "ERROR: Interrupted.\n" >&2; exit 130' INT
trap 'printf "ERROR: Terminated.\n" >&2; exit 143' TERM

while [ "$#" -gt 0 ]; do
    case "$1" in
        --help|-h) usage; exit 0 ;;
        --repo)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail '--repo requires a directory.'
            case "$2" in --*) fail '--repo requires a directory, not an option.' ;; esac
            [ -z "$REPO_ARG" ] || fail '--repo may only be specified once.'
            REPO_ARG="$2"
            shift ;;
        --check|--apply)
            [ "$MODE_SET" -eq 0 ] || fail 'Choose --check or --apply once, not both.'
            MODE="${1#--}"
            MODE_SET=1 ;;
        *) fail "Unknown argument: $1. Use --help." ;;
    esac
    shift
done
[ -n "$REPO_ARG" ] || fail '--repo DIRECTORY is required. Use --help.'
command -v git >/dev/null 2>&1 || fail 'Git is required; install it using your OS tools.'
[ -d "$REPO_ARG" ] || fail '--repo is not an existing directory.'
REPO="$(cd -- "$REPO_ARG" && pwd -P)" || fail 'Cannot resolve repository directory.'
cd -- "$REPO" || fail 'Cannot enter repository.'
[ "$(git rev-parse --is-inside-work-tree 2>/dev/null || :)" = true ] || fail 'Not a Git working-tree checkout.'
TOP="$(git rev-parse --show-toplevel)"
TOP="$(cd -- "$TOP" && pwd -P)"
[ "$TOP" = "$REPO" ] || fail '--repo must identify the checkout root, not a subdirectory.'

# Check the declared URL, before Git applies normal url.*.insteadOf transport
# rewrites. There is no testing bypass or alternative-origin command-line flag.
ORIGIN="$(git config --get-all remote.origin.url || :)"
case "$ORIGIN" in
    https://github.com/lalitnayyar/itilv5foundation|https://github.com/lalitnayyar/itilv5foundation.git|\
    git@github.com:lalitnayyar/itilv5foundation|git@github.com:lalitnayyar/itilv5foundation.git|\
    ssh://git@github.com/lalitnayyar/itilv5foundation|ssh://git@github.com/lalitnayyar/itilv5foundation.git) ;;
    *) fail 'Unexpected origin. Expected the official GitHub lalitnayyar/itilv5foundation HTTPS or SSH URL.' ;;
esac
BRANCH="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || :)"
[ "$BRANCH" = main ] || fail 'Refusing: checkout must be on branch main (not detached or another branch).'
HEAD_OID="$(git rev-parse --verify 'HEAD^{commit}')" || fail 'A committed HEAD is required.'
for marker in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer; do
    [ ! -e "$(git rev-parse --git-path "$marker")" ] || fail "Active Git operation ($marker); finish it manually first."
done
[ -z "$(git ls-files --unmerged)" ] || fail 'Unresolved index conflicts; resolve them manually first.'

printf 'Repository: %s\nBranch: main\nMode: --%s\n' "$REPO" "$MODE"
printf 'Fetching official origin main (Git metadata/network only)...\n'
git fetch --no-recurse-submodules origin main || fail 'Fetch failed; no working-tree changes were made.'
TARGET_OID="$(git rev-parse --verify 'FETCH_HEAD^{commit}')"
printf 'Local HEAD: %s\nFetched main: %s\n' "$HEAD_OID" "$TARGET_OID"
git merge-base --is-ancestor "$HEAD_OID" "$TARGET_OID" || fail 'Local main is ahead or divergent; fast-forward ancestry is required. No stash was created.'

DIRTY="$(git status --porcelain=v1 --untracked-files=all --ignore-submodules=none)"
printf '\nDirty paths (status only; no file contents):\n'
if [ -n "$DIRTY" ]; then printf '%s\n' "$DIRTY"; else printf '  none\n'; fi
MODE_ONLY_COUNT=0
show_mode_only() {
    local scope="$1" record path before after oldblob newblob kind numbers
    # Empty array expansion with nounset is unsafe on Bash 3.2; use one optional
    # scalar argument instead of Bash 4+'s relaxed empty-array behavior.
    local flag=''
    [ "$scope" != staged ] || flag=--cached
    while IFS= read -r -d '' record; do
        IFS=' ' read -r before after oldblob newblob kind <<< "${record#:}"
        IFS= read -r -d '' path || fail 'Incomplete Git raw path record.'
        if [ "$kind" = M ] && [ "$before" != "$after" ]; then
            numbers="$(git diff ${flag:+"$flag"} --no-ext-diff --no-textconv --numstat -- "$path")"
            case "$numbers" in
                $'0\t0\t'*)
                    printf '  %s filemode-only: %q (%s -> %s)\n' "$scope" "$path" "$before" "$after"
                    MODE_ONLY_COUNT=$((MODE_ONLY_COUNT + 1)) ;;
            esac
        fi
        # Stash cannot safely preserve changes *inside* a submodule checkout.
        if [ "$before" = 160000 ] || [ "$after" = 160000 ]; then
            fail 'Changed submodule/gitlink detected; preserve its changes manually first.'
        fi
    done < <(git diff ${flag:+"$flag"} --no-ext-diff --no-textconv --no-renames --ignore-submodules=none --raw -z)
}
printf 'Filemode-only summary (no content delta):\n'
show_mode_only staged
show_mode_only unstaged
[ "$MODE_ONLY_COUNT" -ne 0 ] || printf '  none\n'

print_next_command() {
    printf '\nSource ready. No deployment or proxy changes were made.\n'
    printf 'Next management command (run separately when ready):\n'
    printf '  cd %q && bash scripts/manage.sh\n' "$REPO"
}

if [ "$HEAD_OID" = "$TARGET_OID" ]; then
    printf '\nAlready at latest main. No stash or pull is necessary; local files/staging are untouched.\n'
    if [ "$MODE" = apply ]; then print_next_command; fi
    exit 0
fi

# Git fast-forwards may silently overwrite ignored files. Refuse exact path or
# ancestor-file collisions BEFORE stashing; ignored files never leave the tree.
while IFS= read -r -d '' ignored; do
    candidate="${ignored%/}"
    while [ -n "$candidate" ]; do
        kind="$(git cat-file -t "$TARGET_OID:$candidate" 2>/dev/null || :)"
        if [ "$candidate" = "${ignored%/}" ] && [ -n "$kind" ] &&
            { [ "$ignored" = "$candidate" ] || [ "$kind" != tree ]; }; then
            printf 'ERROR: Fetched main would collide with ignored local path: %q\n' "$ignored" >&2
            fail 'Ignored-file preservation requires manual review; no stash or pull was attempted.'
        fi
        if [ -n "$kind" ] && [ "$kind" != tree ]; then
            printf 'ERROR: Fetched main would replace an ancestor of ignored path: %q\n' "$ignored" >&2
            fail 'Ignored-file preservation requires manual review; no stash or pull was attempted.'
        fi
        case "$candidate" in */*) candidate="${candidate%/*}" ;; *) break ;; esac
    done
done < <(
    git ls-files --others --ignored --exclude-standard -z
    # Include empty ignored directories too; a new tracked blob must not replace
    # them. Existing target trees can coexist with noncolliding ignored files.
    git ls-files --others --ignored --exclude-standard --directory -z
)

printf '\nPlan: fast-forward to the verified fetched main commit.\n'
if [ "$MODE" = check ]; then
    if [ -n "$DIRTY" ]; then
        printf 'Would save private recovery evidence under HOME and temporarily stash tracked/staged and untracked changes.\n'
        printf 'Would reapply that exact retained stash with --index; ignored .env/logs/backups stay in place.\n'
    else printf 'Clean checkout: no stash would be needed.\n'; fi
    printf 'Check complete; no working-tree edits. Rerun with --apply only if you consent to this scope.\n'
    exit 0
fi
printf 'APPLY SCOPE: explicit consent to temporarily stash tracked/staged and untracked changes when needed.\n'
printf 'Ignored .env/logs/backups stay in place. Do not edit files or run other Git operations now.\n'
printf 'No Docker, service, proxy, or user configuration operations will be performed.\n'

if [ -n "$DIRTY" ]; then
    [ -n "${HOME:-}" ] && [ -d "$HOME" ] || fail 'HOME must be an existing directory for private recovery evidence.'
    HOME_REAL="$(cd -- "$HOME" && pwd -P)"
    case "$HOME_REAL/" in "$REPO/"*) fail 'Recovery destination HOME is inside the repository; choose a HOME outside it.' ;; esac
    [ "$REPO" != / ] || fail 'Cannot create recovery evidence outside a repository rooted at /.'
    umask 077
    RECOVERY="$(mktemp -d "$HOME_REAL/itil-fix-install-recovery.XXXXXXXX")" || fail 'Cannot create private recovery directory under HOME.'
    case "$RECOVERY/" in "$REPO/"*) fail 'Recovery directory resolved inside repository; refusing changes.' ;; esac
    chmod 700 "$RECOVERY"
    OLD_STASH="$(git rev-parse --quiet --verify refs/stash 2>/dev/null || :)"
    STASH_NAME="itil-fix-install-${RECOVERY##*/}-$(date -u +%Y%m%dT%H%M%SZ)-$$"
    {
        printf 'repository=%s\nbranch=main\norigin=%s\nhead_before=%s\nfetched_main=%s\n' "$REPO" "$ORIGIN" "$HEAD_OID" "$TARGET_OID"
        printf 'previous_stash=%s\nstash_label=%s\n' "$OLD_STASH" "$STASH_NAME"
        printf 'scope=tracked/staged and untracked; ignored files left in place\n'
    } > "$RECOVERY/metadata.txt"
    printf '%s\n' "$DIRTY" > "$RECOVERY/status-before.txt"
    git diff --binary --no-ext-diff --no-textconv > "$RECOVERY/worktree.patch"
    git diff --cached --binary --no-ext-diff --no-textconv > "$RECOVERY/index.patch"
    chmod 600 "$RECOVERY/metadata.txt" "$RECOVERY/status-before.txt" "$RECOVERY/worktree.patch" "$RECOVERY/index.patch"
    printf 'Private recovery evidence: %s\n' "$RECOVERY"
    if ! git stash push --include-untracked --message "$STASH_NAME" > "$RECOVERY/stash-push.log" 2>&1; then
        find_our_stash
        fail 'Stash creation failed. Inspect retained evidence/Git status; no pull was attempted.'
    fi
    find_our_stash
    [ -n "$STASH_OID" ] || fail 'Cannot identify the exact new named stash; no pull was attempted.'
    [ "$(git rev-parse "$STASH_OID^1")" = "$HEAD_OID" ] || fail 'Stash base changed unexpectedly; no pull was attempted.'
    printf 'Exact retained stash: %s\n' "$STASH_OID"
    [ -z "$(git status --porcelain=v1 --untracked-files=all --ignore-submodules=none)" ] || fail 'Working tree is not clean after stashing; no pull was attempted.'
fi

[ "$(git symbolic-ref --quiet --short HEAD)" = main ] && [ "$(git rev-parse HEAD)" = "$HEAD_OID" ] || fail 'Checkout changed during repair; stop concurrent Git operations.'
# Pull the immutable object fetched from origin/main, using local transport. This
# avoids a second network fetch racing ahead of ancestry/ignored-file validation.
# Explicit options prevent user pull.rebase/merge.autostash settings changing scope.
printf 'Pulling --ff-only to verified fetched main (no second network fetch)...\n'
if [ -n "$RECOVERY" ]; then
    git pull --ff-only --no-rebase --no-autostash --no-recurse-submodules --no-stat . "$TARGET_OID" > "$RECOVERY/pull.log" 2>&1 || fail 'Fast-forward pull failed. The exact stash and private evidence remain; recover manually.'
else
    git pull --ff-only --no-rebase --no-autostash --no-recurse-submodules --no-stat . "$TARGET_OID" || fail 'Fast-forward pull failed; inspect Git status manually.'
fi
[ "$(git rev-parse HEAD)" = "$TARGET_OID" ] || fail 'Unexpected HEAD after pull; inspect manually.'
if [ -n "$STASH_OID" ]; then
    printf 'Reapplying exact retained stash with --index to preserve staging...\n'
    if ! git stash apply --index "$STASH_OID" > "$RECOVERY/stash-apply.log" 2>&1; then
        fail 'Stash application stopped with conflicts or another error. Resolve manually; stash/evidence are retained. Do not deploy yet.'
    fi
    printf 'Local tracked/staged and untracked changes restored; recovery stash is still retained.\n'
fi
print_next_command
