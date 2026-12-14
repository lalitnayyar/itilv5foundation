# ITIL 5 Study Atlas

**A personal study space for understanding the course, practising recall, and taking one clear step each day.**

ITIL 5 Study Atlas brings the supplied 16-chapter video into a searchable, interactive learning application. Explore a mind map, read practical examples, answer original study questions, and keep your notes and progress in your own browser. Version **2.0.0** adds a study home, daily goals, focus sessions, saved topics, and an installable hosted experience where the browser supports it.

![Study home on a desktop: progress, daily goals, focus timer, and next topic](docs/screenshots/study-home-desktop.png)

[Source course](https://www.youtube.com/watch?v=aI6ce3dwimA) · [Current downloads](downloads/) · [Marketing copy](docs/marketing.md) · [Deployment notes](docs/deployment-notes.txt)

## Content at a glance

| Content | Included |
| --- | ---: |
| Source-course chapters | 16 |
| Management practices | 34 |
| Topic nodes | 1,041 |
| Practical examples | 1,298 |
| Original multiple-choice study questions | 1,279 |
| Unique acronyms | 55 |
| Contextual acronym expansion cards | 64 |
| Complete enumeration sets | 477 |
| Source-video questions and reflections | 48 |

These counts describe coverage of the **provided video**, including all its chapters and named practices. They do not assert complete coverage of the current official PeopleCert syllabus. The Coverage view separates source material, added study aids, and corrections to course advice. Consult the official sources below for certification requirements.

## What the application does

- **Study home:** resume the last topic, choose the next unreviewed topic, edit daily topic/question goals, and see course and chapter progress. The streak uses recorded study activity; opening the page alone does not earn a study day.
- **Focused sessions:** choose 15, 25, or 45 minutes, then start, pause, or reset. Focus minutes are recorded only after a session completes while the page remains open.
- **Mind map and outline:** expand or collapse branches, focus a branch, pan, zoom, fit the map, or pinch on touch devices. The full logical tree has 15,034 nodes, including detail branches beyond the 1,041 topic nodes. Viewport-virtualized SVG painting avoids drawing every off-screen node at once. Use the outline for a linear reading route.
- **Topic details:** read definitions, key points, practical examples, source clarifications, study alerts, and common traps. Save a topic, mark it reviewed, add a note, or practise its questions.
- **Active recall:** use the whole original question bank or filter by chapter, selected topic, or incorrect answers. Read the reasoning, retry questions, shuffle, and move to the next unanswered item. Stored-answer accuracy is a study measure, not an official exam prediction.
- **Acronym recall:** search contextual expansion cards and use their meaning and memory cues. Some acronyms have several contextual cards, which explains the difference between unique acronyms and card counts.
- **Coverage and sources:** inspect chapter inventories, complete named sets, source questions/reflections, corrections, and attributed reference links.
- **Everyday use:** light/dark theme starts from the system preference; `/` focuses search and `Escape` clears search or closes topic/menu overlays. Touch navigation and responsive layouts support narrow screens.
- **Portable learning:** download the standalone HTML, the `.mm` mind map, or the ZIP. Export and import progress when moving between browsers, devices, or site addresses.

The application is static. It has **no account system, authentication, backend, cloud sync, or application telemetry**. A VPS administrator may still have ordinary web-server access logs. An “admin” option in the management shell means deployment administration, not student accounts or access control.

## Repository file guide

| Path | Purpose |
| --- | --- |
| `src/atlas.html` | Editable application HTML, CSS, and JavaScript template |
| `data/chapters/ch01.json` … `ch16.json` | Structured content for all 16 chapters |
| `scripts/build.py` | Portable Python standard-library builder and content validation |
| `VERSION` | Source release version; currently `2.0.0` |
| `dist/` | Built website, version/health metadata, PWA assets, and `dist/downloads/*` |
| `downloads/` | Exported current standalone HTML, `.mm`, and ZIP downloads |
| `artifacts/original/` | Preserved original HTML, FreeMind `.mm`, and ZIP artifacts |
| `Dockerfile`, `compose.yaml` | Build and run the static application with unprivileged nginx |
| `docker/nginx.conf` | Runtime routes, MIME types, cache policy, and security headers |
| `.env.example` | Localhost-first deployment settings; copied only when `.env` is absent |
| `scripts/deploy.sh`, `scripts/patch.sh` | Installation, update, status, logs, stop, and narrow clean redeployment |
| `scripts/manage.sh` | Interactive development, GitHub, deployment, and operator menu |
| `tests/` | Content/build and deployment checks; optional browser smoke tests |
| `requirements-dev.txt` | Pinned optional Playwright test dependency; not needed for builds or runtime |
| `docs/ci-example.yaml` | Ready-to-enable content, shell, Docker-health, and browser-matrix CI example |
| `docs/screenshots/` | Screenshots of the actual application |
| `docs/marketing.md` | Product description, launch draft, and onboarding copy |

The archived edition retains the original course content; its personal attribution was updated to the requested full name. Do not replace it with current builds. Make product changes in `src/` or `data/`, then rebuild. The current downloads and the archived originals serve different purposes.

## Quick start

### Run with Docker

Install Git, Bash, and a current Docker Compose v2 installation. Compose must support `up --wait --wait-timeout`.

```bash
git clone https://github.com/lalitnayyar/itilv5foundation.git
cd itilv5foundation
bash scripts/deploy.sh install
bash scripts/deploy.sh status
```

Open **http://127.0.0.1:8080** on the Docker host. The deployment script builds from source, recreates the application, and waits for a healthy `/healthz`. It creates `.env` only if that file does not already exist.

For an interactive workflow:

```bash
bash scripts/manage.sh
```

### Run raw Docker Compose

The deployment script reads `VERSION` automatically. When using Compose directly, export the version and revision yourself:

```bash
test -f .env || cp .env.example .env
export APP_VERSION="$(tr -d '\r\n' < VERSION)"
export VCS_REF="$(git rev-parse --verify HEAD)"
docker compose --project-name itilv5foundation --file compose.yaml build --pull
docker compose --project-name itilv5foundation --file compose.yaml up --detach --wait --wait-timeout 120
```

Keep this Compose project name dedicated to the atlas. Do not reuse `itilv5foundation` for another application.

### Build without Docker

Local builds require **Python 3 only** and use its standard library. Node.js, npm, a database, and Python package installation are not required.

```bash
python3 scripts/build.py
python3 -m http.server 8080 --directory dist --bind 127.0.0.1
```

Open http://localhost:8080. The Python server is for development and local study, not public production hosting. Stop it with `Ctrl+C`.

You can also open `downloads/Lalit-ITIL5-Interactive-Study-Atlas.html` directly. This standalone download embeds its study content and works offline. Browser storage behaviour for `file://` documents varies, so export important progress regularly.

## macOS, Windows, and mobile use

| Environment | Recommended setup |
| --- | --- |
| macOS | Start Docker Desktop; run the Bash commands in Terminal. Use a current Safari, Chrome, Edge, or Firefox browser. |
| Windows with WSL | Install Git/Bash in WSL and enable Docker Desktop's WSL integration. Keep the checkout in the WSL Linux filesystem. |
| Windows with Git Bash | Start Docker Desktop and run `bash scripts/manage.sh` or `bash scripts/deploy.sh install` from Git Bash. Keep shell files in LF format. |
| Windows with native PowerShell | Use the Compose commands below; Bash management scripts do not run natively in PowerShell. |
| Linux/VPS | Use Docker Engine with the Compose v2 plugin, Git, and Bash. Grant Docker access only to trusted administrators. |
| Phone or tablet | Open the hosted HTTPS address in a current browser. The app uses touch navigation, responsive topic details, and map pinch zoom. |

Chromium, Firefox, and WebKit smoke suites passed on Linux at desktop, tablet, and phone viewport sizes. Chromium also passed a service-worker offline reload check. These are browser-engine and responsive-layout checks, not tests on actual Mac, Windows, iPhone, or Android hardware.

PowerShell equivalent for a Docker launch:

```powershell
git clone https://github.com/lalitnayyar/itilv5foundation.git
Set-Location itilv5foundation
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:APP_VERSION = (Get-Content VERSION -Raw).Trim()
$env:VCS_REF = (git rev-parse --verify HEAD).Trim()
docker compose --project-name itilv5foundation --file compose.yaml build --pull
docker compose --project-name itilv5foundation --file compose.yaml up --detach --wait --wait-timeout 120
```

The responsive interface is intended for desktop and mobile browser use. This is not a claim of certification on every operating system, physical device, or browser release.

## Deploy on your own VPS

This repository is **prepared for deployment; it is not a live VPS deployment**. No VPS credentials were provided. Run the following steps on your own host through your usual SSH access.

1. Install Docker Engine and the Compose v2 plugin using the instructions for your Linux distribution. Install Git and Bash. Check `docker info` and `docker compose version`.
2. Clone the repository and run `bash scripts/deploy.sh install`.
3. Keep the default `.env` values for a reverse proxy running on the host:

   ```dotenv
   BIND_ADDRESS=127.0.0.1
   PORT=8080
   ```

4. Point your domain's DNS records to the VPS. Configure an HTTPS reverse proxy to `127.0.0.1:8080`.
5. Verify `/healthz`, `/version.json`, the UI, and the downloads through the HTTPS address.

**`study.example.com` below is a placeholder**, not an assigned or deployed domain. Replace it with a domain you control.

### HTTPS with Caddy

For Caddy installed on the VPS host, add this to its Caddyfile:

```caddyfile
study.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Use Caddy's normal service installation and reload procedure. DNS must resolve to the host, and ports 80/443 must be reachable for certificate issuance and HTTPS. If Caddy itself runs in a container, `127.0.0.1` refers to that container; configure a shared network and the atlas service upstream instead.

### HTTPS with nginx

Use a host-level nginx reverse proxy and obtain a valid certificate, for example with Certbot. The following example assumes those certificate files already exist:

```nginx
server {
    listen 80;
    server_name study.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name study.example.com;
    ssl_certificate /etc/letsencrypt/live/study.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/study.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Test the host configuration with `sudo nginx -t`, then reload nginx using the host's service manager. Configure certificate renewal separately. Keep the atlas at the site root unless you have deliberately tested every download, manifest, and service-worker path under a subpath.

### Public binding and access control

To publish the application directly on host interfaces, deliberately change `.env` to `BIND_ADDRESS=0.0.0.0`, then run `bash scripts/deploy.sh install` again. Anyone who can reach that port can read the study application and downloads. There is no authentication.

Prefer a localhost binding behind HTTPS. Use reverse-proxy authentication or network restrictions if the site should be private. Review both the cloud firewall and Docker-aware host rules. **Docker-published ports may bypass some UFW rules**; enabling UFW alone is not proof that a published port is blocked. Test access from outside the VPS.

Study data stays in each user's browser, not on the server. Never put credentials or private information in the chapter data, source HTML, or public downloads.

### Runtime and health

The runtime uses unprivileged nginx on container port `8080`, running as UID/GID `101`. It has a read-only root filesystem, an ephemeral `/tmp`, dropped capabilities, and `no-new-privileges`. There is no database, application volume, or host-directory mount. Logs rotate, and the container restarts unless stopped.

```bash
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/version.json
bash scripts/deploy.sh status
```

`VERSION` describes source code. Container/image labels describe the installed build and its Git revision. `/version.json` identifies the served release. Check all three when investigating an update.

## Manage development and deployment

From the checkout, run `bash scripts/manage.sh` to open the numbered menu. The script resolves its own repository path, so invoking it by a full path also works from another directory. Bash 3.2 or newer is supported; local file, build, test, and HTTP-health actions require Python 3.9 or newer. Docker is optional for source-only work.

| Manager task | Direct command |
| --- | --- |
| Show source and deployed versions | `bash scripts/manage.sh info` |
| Build and serve a temporary local preview | `bash scripts/manage.sh develop --port 8000 --bind 127.0.0.1` |
| Build current downloads and website | `bash scripts/manage.sh build` |
| Validate JSON/template structure | `bash scripts/manage.sh validate` |
| Run the Python unittest suite | `bash scripts/manage.sh test` |
| Install/rebuild or update from GitHub main | `bash scripts/manage.sh install` / `bash scripts/manage.sh update --no-cache` |
| Inspect or operate the existing application | `bash scripts/manage.sh status` / `start` / `stop` / `restart` |
| Follow logs or check container/HTTP health | `bash scripts/manage.sh logs` / `bash scripts/manage.sh health` |
| Preserve settings while changing port/bind | `bash scripts/manage.sh config 8080 127.0.0.1` |
| Open the template or a chapter in `$EDITOR` | `bash scripts/manage.sh edit template` / `bash scripts/manage.sh edit 9` |
| Create or list private app snapshots | `bash scripts/manage.sh backup` / `bash scripts/manage.sh backups` |
| Confirm restoration of a listed snapshot | `bash scripts/manage.sh restore BACKUP_NAME` |
| Confirm fresh application-only redeployment | `bash scripts/manage.sh clean-redeploy --no-cache` |
| Check tools, files, Docker, and ignored private paths | `bash scripts/manage.sh diagnostics` |
| Show local Git and cached remote differences | `bash scripts/manage.sh git-status` |
| Read rollback guidance | `bash scripts/manage.sh rollback` |
| Confirm a clean detached checkout of a committed revision | `bash scripts/manage.sh rollback COMMITTED_REF` |
| View all commands and flags | `bash scripts/manage.sh --help` |

In the shorthand lifecycle row, invoke each action as its own command, for example `bash scripts/manage.sh restart`. The development preview defaults to port `8000`; `Ctrl+C` stops it and returns to the interactive menu. Editing uses `$EDITOR`, or `vi` if unset. The manager does not install dependencies or change global Git/system settings.

`git-status` compares against the **cached** `origin/main`; it does not fetch. To inspect the latest GitHub state without pulling, run `git fetch origin main`, then `bash scripts/manage.sh git-status`. `update` fetches and fast-forwards before rebuilding. There is no implicit push.

`config` changes only `PORT` and `BIND_ADDRESS`, preserves other `.env` lines, and retains a private `.envbackup` when editing an existing file. Reinstall to apply the new mapping. Follow confirmation prompts for restore, rollback, and cleanup. The menu requires a fresh confirmation; unattended destructive operations require an explicit target/action and `--yes`.

The deployment interface is also available directly:

| Action | Command |
| --- | --- |
| Install or rebuild current checkout | `bash scripts/deploy.sh install` |
| Install after fast-forwarding main | `bash scripts/deploy.sh install --pull` |
| Update from GitHub main | `bash scripts/deploy.sh update` |
| Update without cached build layers | `bash scripts/deploy.sh update --no-cache` |
| Update wrapper | `bash scripts/patch.sh` |
| Compare source/deployed versions and view status | `bash scripts/deploy.sh status` |
| Follow application logs | `bash scripts/deploy.sh logs` |
| Stop this application | `bash scripts/deploy.sh stop` |
| Confirm application-only fresh redeployment | `bash scripts/deploy.sh clean-redeploy --no-cache` |
| View command help | `bash scripts/deploy.sh --help` |

`Ctrl+C` leaves a log stream. `stop` keeps containers and images; `install` starts the application again. For a slow first build or host, use `DEPLOY_WAIT_TIMEOUT=180 bash scripts/deploy.sh install`.

### Update safely from GitHub

```bash
git status --short
bash scripts/deploy.sh update
bash scripts/deploy.sh status
```

The updater fetches `origin/main`, prints local/remote commit differences, and uses `git pull --ff-only origin main`. It requires a clean checkout on `main`. It rereads `VERSION` after the pull, rebuilds, recreates the application, and waits for health. Existing `.env` settings are preserved. Builds refresh base images; `--no-cache` also bypasses cached build layers.

It does not force-reset, force-pull, stash, discard changes, or push. A failed build does not trigger a destructive rollback. If health fails after recreation, inspect status and logs before retrying.

### Backup and restore

There are two separate backups:

- **Study backup:** use the application's Export progress & notes action in every browser that holds important work. The export includes reviewed topics, answers, notes, saved topics, daily activity/goals, and the resume topic. Keep it private.
- **Application backup:** retain `.env`, intended source changes, and source/original artifacts outside the checkout. Git records committed source, not browser progress. An administrator's file backup cannot capture users' `localStorage`.

The manager can create a timestamped private snapshot under `backups/`:

```bash
bash scripts/manage.sh backup
bash scripts/manage.sh backups
bash scripts/manage.sh restore BACKUP_NAME
```

Replace `BACKUP_NAME` with a listed snapshot name, not a filesystem path. The snapshot includes existing `.env`, `VERSION`, chapter data, the source template, `dist/`, `artifacts/`, and `downloads/`. It excludes browser data, Docker state, and Git history. Do not commit or publish `backups/`, `.env`, or `.envbackup`.

Restore displays its allowed application-file scope and requires confirmation. It makes a safety snapshot first, then overwrites matching saved files and merges saved directories without deleting newer files. Review the restored source, validate/build, and run `install` **without `--pull`**. Restoring files alone does not redeploy containers. For a complete older source state, use the worktree rollback below rather than assuming a merged snapshot is a release rollback.

A simple application-settings/source snapshot, run from the repository root:

```bash
backup="$HOME/itilv5foundation-backup-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -czf "$backup" .env VERSION src data artifacts/original
printf 'Saved %s\n' "$backup"
```

Extract a backup into a separate review directory first. Compare changes, then restore only the intended files into the checkout and rebuild. Do not overwrite a newer working tree blindly. Import study JSON through the application in the destination browser; copying `.env` or Docker images does not restore study progress.

### Roll back without discarding work

Use a known-good release commit/tag in a separate Git worktree. Replace the placeholder with an actual tested revision containing the deployment files:

```bash
git worktree add --detach ../itilv5foundation-rollback KNOWN_GOOD_COMMIT_OR_TAG
test -f ../itilv5foundation-rollback/.env || cp .env ../itilv5foundation-rollback/.env
cd ../itilv5foundation-rollback
bash scripts/deploy.sh install --no-cache
bash scripts/deploy.sh status
```

Do **not** use `--pull` in the rollback checkout. The fixed Compose project recreates this application rather than launching a second copy. Verify the UI, `/healthz`, and `/version.json`. Keep your main checkout intact for the next update. Moving upstream image tags mean a source rollback may use newer base images unless you have pinned their digests.

Alternatively, `bash scripts/manage.sh rollback COMMITTED_REF` resolves an existing committed ref, refuses a dirty working tree, and requires confirmation before switching the current checkout to detached HEAD. It does not deploy automatically or restore browser data. Run `install` without `--pull` afterwards, and return with `git switch main`. The separate-worktree approach above is preferable when preserving the current checkout matters.

## Delete all application images and redeploy from scratch

For a genuinely fresh application rebuild, use the application-scoped cleanup:

```bash
bash scripts/deploy.sh status
bash scripts/deploy.sh clean-redeploy --no-cache
```

Review the displayed versions, container names, and image candidates. Type **`clean-redeploy`** when prompted. The command removes this Compose project's containers and its labelled `itilv5foundation` image tags, including previous application versions and labelled dangling images. It then rebuilds and deploys from the current source without cached build layers.

This interrupts service until the new build is healthy. It preserves `.env`, repository artifacts, and browser study data. It does not delete unrelated images, base images, volumes, or other applications. Docker may refuse removal of an image used elsewhere; inspect that reference instead of forcing deletion.

For a deliberately authorised non-interactive run:

```bash
bash scripts/deploy.sh clean-redeploy --yes --no-cache
```

Add `--pull` only if you also intend to fast-forward a clean `main` checkout before cleanup. `--yes` skips this application's cleanup prompt; it does not authorise global Docker cleanup. **Do not substitute `docker system prune`, broad container deletion, `--rmi all`, or forced image removal.**

## Student user guide

### 1. Start with a manageable session

Open Study home. Set today's topic and question goals to a pace you can maintain. Choose Start with chapter 1, Continue studying, or Next unreviewed topic. A small completed session is more useful than a large plan left unfinished.

Pick a focus duration and press Start focus. Pause for interruptions or reset to begin again. Keep the page open for the timer. Browser background throttling means it is a study aid, not a precise time-tracking service.

### 2. Find a chapter or topic

Choose a chapter in the sidebar; on a phone, use the menu control. Use the top search field to find topics, examples, questions, or abbreviations. Press `/` from outside a text input to focus it. Press `Escape` to clear a search or close an open topic/menu overlay.

Choose Mind map to see relationships or Outline to browse the full course in reading order. Search and collapsed branches are navigation choices; they do not remove content from the underlying course.

### 3. Navigate the map

Use branch toggles to expand/collapse. Select a node to open its details, and use Focus this branch to concentrate on one area. Drag the map background to pan; use the zoom controls, mouse wheel, or touch pinch to adjust scale. Fit brings the current map into view. Expand all exposes every branch; Collapse reduces visual clutter. Map nodes also support keyboard activation and left/right branch controls.

### 4. Read, save, and review a topic

Read the definition and key points, then work through the examples. Check the study alert, common trap, and any source correction. Explain the distinction in your own words before answering a question.

Use Mark reviewed after a deliberate review. Press it again to undo the reviewed state. Use Save topic to keep a revision bookmark on Study home. Type in the topic note field; notes save locally as you type when browser storage is available. Opening a topic updates the resume location.

### 5. Practise and learn from mistakes

Choose Practice, or select Practice topic in a topic detail. Pick the whole course, a chapter, the selected topic and its children, or Review incorrect answers. Select an answer, read the explanation, and retry when needed. Use Previous, Next, Next unanswered, or the question jump list to navigate.

Shuffle changes order. Reset this set clears stored answers for the current set; it does not remove the questions. Accuracy reflects currently stored answers. The bank is for active recall, not a weighted official mock exam or an exam-pass guarantee.

### 6. Recall acronyms and inspect coverage

Open Acronyms to search the cards. Try recalling an expansion before revealing it, then read the context and memory cue. The same acronym can appear in more than one context.

Open Coverage for chapter totals, enumeration sets, corrections, and source links. Read the source-video questions and reflections alongside their chapter material. Use current official resources when confirming syllabus scope or exam rules.

### 7. Choose a theme and mobile layout

The initial light/dark theme follows your system preference. Use the theme control to save your choice in this browser. On narrow screens, use the touch bottom navigation and menu to move between views. Topic details adapt to the available screen width.

### 8. Export, import, and move devices

Use Export progress & notes from Study home or the application tools. Save the JSON file somewhere private. In the destination browser, use Import progress and select that JSON. Import replaces the destination's saved study state with the imported state, so export that browser first if it has work to keep.

Progress belongs to a **browser and origin**: protocol, hostname, and port. Changing from HTTP to HTTPS, changing domains, or changing ports creates a different storage origin. Export **before** changing the VPS address or switching browser/device. There is no automatic cross-device synchronisation.

### 9. Download or install for offline study

Download the standalone HTML to study without a server. Download the `.mm` file for FreeMind or Freeplane; XMind can import the mind-map format where its version supports that import. The ZIP groups the downloadable study artifacts. External source videos and reference pages still need internet access.

For the hosted application, visit it online first over **HTTPS or localhost**. Supported browsers register its service worker and cache app resources for offline use. A first visit while offline cannot populate the cache.

An Install app control appears only when the browser provides an installation prompt. In Safari, use Add to Dock or Add to Home Screen where available. Installation support and menu names vary; there is no universal install button. Opening a public-IP HTTP URL does not provide a production secure context for PWA features.

## Screenshot gallery

These are views of the application, not proposed design mockups.

| View | Screenshot |
| --- | --- |
| Study home | ![Desktop study home](docs/screenshots/study-home-desktop.png) |
| Mind map | ![Desktop mind map](docs/screenshots/mind-map-desktop.png) |
| Topic detail | ![Desktop topic detail with examples and study actions](docs/screenshots/topic-detail-desktop.png) |
| Question practice | ![Desktop original study-question practice](docs/screenshots/exam-practice-desktop.png) |
| Acronym recall | ![Desktop contextual abbreviation cards](docs/screenshots/abbreviations-desktop.png) |
| Coverage and sources | ![Desktop coverage and source attribution](docs/screenshots/coverage-desktop.png) |
| Dark theme | ![Desktop study view in dark theme](docs/screenshots/dark-theme-desktop.png) |
| Mobile study home | ![Mobile study home](docs/screenshots/study-home-mobile.png) |
| Mobile topic detail | ![Mobile topic detail](docs/screenshots/topic-detail-mobile.png) |

## Development and tests

Edit `src/atlas.html` for UI behaviour or `data/chapters/` for content. Keep stable topic IDs so exported progress can still match topics. Build outputs are derived files; rebuilding them is not a substitute for editing source.

```bash
python3 scripts/build.py
python3 -m unittest discover -s tests -p 'test_*.py'
bash -n scripts/deploy.sh scripts/patch.sh scripts/manage.sh
```

The final standard-library suite passed **60 tests**, including content integrity, version-aware updates, app-scoped cleanup, private backups, restore/rollback confirmation, IPv6 configuration, and native Git Bash Docker-path handling. The real interactive manager also passed source validation, version display, help/menu redisplay, and exit checks. Shell scripts use LF line endings through `.gitattributes`.

For optional browser smoke coverage, run `tests/browser_smoke.py` with the pinned dependency in `requirements-dev.txt` (`playwright==1.65.3`) and the required browser binaries. These are test-only dependencies, not build or runtime requirements:

```bash
# In an activated Python virtual environment:
python3 -m pip install -r requirements-dev.txt
python3 -m playwright install chromium firefox webkit
# Keep the local dist/ HTTP preview running in another terminal.
python3 tests/browser_smoke.py --url http://127.0.0.1:8080 --engine chromium
python3 tests/browser_smoke.py --url http://127.0.0.1:8080 --engine firefox
python3 tests/browser_smoke.py --url http://127.0.0.1:8080 --engine webkit
```

Linux browser engines may also require Playwright's documented system libraries. Use `--screenshots` only when intentionally regenerating the product screenshots. The script defaults to `http://127.0.0.1:8765` if no `--url` or `ATLAS_URL` is supplied; it does not start a server itself.

Confirmed browser suites passed for Chromium, Firefox, and WebKit **on Linux** at `1536×1050`, `1280×720`, `768×1024`, and `390×844`. Chromium's offline service-worker reload passed. Full expansion retained all `15,034` logical nodes with viewport-limited SVG painting. All nine gallery screenshots come from the application; the dark-theme capture was taken after its colour transition settled.

Use a local HTTP preview to check home goals, notes/export/import, map expansion and touch-scale behaviour, question retry/mistakes, theme, and narrow-screen navigation. Check browser console/network errors. A Linux browser-engine test is useful evidence; it does not certify physical macOS, Windows, iPhone, or Android devices.

For Docker verification, check Compose configuration, `/healthz`, served version metadata, downloads, MIME/cache headers, and the application UI. Test a real container separately from mocked shell tests.

The Linux sandbox verification completed a real multi-stage Docker build and started the actual Compose application. The non-root, read-only container became healthy on a localhost test port. Live checks passed for downloads, MIME types, cache/security headers, gzip, and `nginx -t`. Testing used an isolated Docker daemon; the test containers and daemon were stopped afterward. This verifies the deployment package, not a deployment on Lalit's VPS.

`docs/ci-example.yaml` provides content, shell/unit, Docker-health, and Chromium/Firefox/WebKit jobs. It is deliberately stored as documentation because the uploading GitHub connector cannot create active workflows. To enable it, use your own workflow-authorised GitHub session to place the file at `.github/workflows/ci.yaml` and commit it. No GitHub Actions run is claimed; the verification above was performed in the Linux sandbox.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Update refuses a dirty checkout | Run `git status --short`. Commit intended changes or move unrelated local files outside the checkout. Keep `.env` ignored. Do not force-reset or overwrite work. |
| Branch diverged or not on main | Compare `HEAD` and `origin/main`. Preserve changes before resolving the history. Use `install` without `--pull` for an intentional rollback checkout. |
| Docker permission or daemon error | Start Docker Engine/Desktop and run `docker info`. On Linux, authorised Docker-group membership is root-equivalent; grant it only to trusted operators and reconnect after membership changes. |
| Compose lacks `--wait` | Upgrade the Compose v2 plugin or Docker Desktop. Check `docker compose up --help`. |
| Port already in use | Change `PORT` in `.env`, then reinstall. Update the proxy upstream too. A new port is a new browser origin: export progress first. |
| VPS works locally but not on phone | `127.0.0.1` means the device itself. Use the VPS's hosted HTTPS domain; check DNS, proxy, and cloud/Docker-aware firewall rules. |
| Mobile page appears blank or stale | Serve a freshly built `dist/`, verify the viewport and static asset responses, and reload after updating. Check the browser console and an old service worker before clearing data. The current responsive source addresses the earlier mobile blank-layout issue. |
| Notes/progress are missing | Check browser, domain, protocol, and port. Private mode or blocked storage can prevent persistence. Import your saved progress JSON. Clearing site data may erase local progress. |
| New release still looks old offline | Visit online and reload when the update notification appears. Check `/version.json`. If necessary, unregister the old service worker in browser tools without clearing `localStorage`. |
| App fails behind nginx/CSP | Check proxy and browser errors. A stricter proxy CSP that blocks inline scripts/styles can stop this static app. Review `docker/nginx.conf` and deliberately allow the application's required sources; do not blindly disable all security headers. |
| Install control is absent | Use HTTPS/localhost and a supported browser. Safari installation uses browser menus where available. Public HTTP, an already installed app, or an unsupported browser may have no prompt. |
| Deployment is unhealthy | Run `bash scripts/deploy.sh status` and `bash scripts/deploy.sh logs`; verify `.env`, available memory/disk, port mapping, and container `/healthz`. Correct the reported failure and retry. |
| CRLF breaks shell scripts on Windows | Keep `.sh` files in LF format; use Git Bash or WSL. Do not overwrite uncommitted changes while converting line endings. |

## Version 2.0.0 changes and limitations

Version 2.0.0 introduces the daily study home, editable goals, completed-session focus minutes, activity-based streak, resume topic, and saved-topic revision list. It adds the hosted manifest/service worker, offline cache, and browser-supported installation. Responsive navigation, light/dark theming, map viewport painting, and portable deployment tooling support desktop and phone study. The confirmed course content counts remain unchanged, and the original deliverables are preserved.

The atlas remains a personal, source-video-based learning resource. Question practice is original and unweighted, not an official mock exam. User data is local-only and can be lost if browser storage is cleared. Offline cache and installation depend on secure context and browser support. Focus timing depends on an open browser page. The VPS package requires an operator to deploy it; no live VPS endpoint or device-wide certification is claimed.

## Source attribution and official references

The primary source is **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**: https://www.youtube.com/watch?v=aI6ce3dwimA. Source-video examples and self-checks are identified separately from added examples and original multiple-choice study questions. The atlas records corrections and qualifications rather than treating every piece of course advice as official guidance.

Use these official resources for current certification information:

- [PeopleCert — ITIL Foundation (Version 5)](https://www.peoplecert.org/browse-certifications/it-governance-and-service-management/ITIL-1/itil-5-foundation-version-50-4154)
- [ITIL — Version 5 explained](https://www.itil.com/Itil-News-and-Announcements/itil-version-5-explained)
- [PeopleCert — ITIL frequently asked questions](https://www.peoplecert.org/help-and-support/faq-itil)

The application links further chapter-specific references. ITIL and PeopleCert names and marks belong to their respective owners. Source attribution is not a claim of affiliation or permission to redistribute third-party materials beyond applicable rights.

## Disclaimer

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**. This is a personal, independent study resource, not an official PeopleCert publication, course, or examination product. Added examples and original study questions are learning aids, not official exam questions. Coverage relates to the provided source video, not an assumed complete current official syllabus; no exam result is guaranteed. Source-video attribution: **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**, https://www.youtube.com/watch?v=aI6ce3dwimA. Check current official PeopleCert materials, syllabus, and exam rules before booking an examination.
