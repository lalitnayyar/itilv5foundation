# Trainer — ITIL 5 Study Atlas

**A personal study space for understanding the course, practising recall, and taking one clear step each day.**

Trainer brings the supplied 16-chapter ITIL 5 video into a searchable, interactive learning application. Version **2.0.6** adds a separate **Mock test** after Practice, using the user-supplied question paper and answer sheet. Take a timed attempt, then review the supplied answers and option rationales after submission. Topic reader, the existing mind-map engine, Practice answers, topic completion, and browser autosave are retained. The learner-facing name is Trainer; source attribution and documentation contacts remain Lalit Nayyar. Guided ports, remembered URLs, log export, and existing-Traefik HTTPS remain available.

![Guided study Topic reader with searchable topics and a spacious text-only article](docs/screenshots/topic-reader-desktop.png)

[Source course](https://www.youtube.com/watch?v=aI6ce3dwimA) · [Current downloads](downloads/) · [Step-by-step VPS guide](docs/vps-deployment-guide.md) · [Marketing copy](docs/marketing.md) · [Deployment notes](docs/deployment-notes.txt)

## Test deployment

The owner-supplied test address remains **[http://76.13.187.193:32773/](http://76.13.187.193:32773/)**.

This is the test URL supplied by Lalit Nayyar; its live health and release have not been independently verified for v2.0.6. No VPS deployment or proxy change was performed by Manus. It uses public HTTP without authentication; use an HTTPS domain through your existing Traefik proxy for regular access. Keep the saved port during upgrades; requesting a new automatic port changes the browser origin. Export browser progress before moving to a different address.

## Change management

**Current source release: 2.0.6 — Mock test.** The release version is maintained in `VERSION`. Docker build labels, Compose defaults, the application, generated downloads, and `/version.json` use the same release. A GitHub push publishes the deployment package; running the manager's update action on the VPS installs it. Matching release verification is recorded in [Development and tests](#development-and-tests).

| Version | Changes and features |
| --- | --- |
| **2.0.6** | Separate Mock test after Practice; supplied 40-question paper and answer sheet; persistent 60-minute attempt timer; personal 80% benchmark; marking only after confirmed submission or expiry; read-only answer/rationale review and filters; latest ten completed attempts; compatible browser-progress backup; unchanged Practice, completion, mind-map engine, and FreeMind content. |
| **2.0.5** | Guided study Topic reader between Mind map and Outline; searchable real-topic navigation; wide text-only cards and section jumps; complete definitions, examples, exam alerts, questions, acronyms, and notes; shared completion/bookmarks/autosave; responsive seven-tab navigation; unchanged mind-map engine; refreshed screenshots, documentation, and downloads. |
| **2.0.4** | Full-window mind-map pop-up on desktop and mobile; complete wrapped labels with variable-height nodes and matching branch geometry; Readable size control and fast structural Fit overview; close/Escape and focus restoration; same topic reader and browser progress; refreshed screenshots, map regressions, and portable downloads. |
| **2.0.3** | Trainer learner-facing branding; automatic completion after all direct topic questions are attempted; reading-only completion and undo; immediate course/chapter progress; 0.1% course precision; global export/import; browser autosave with IndexedDB mirror/fallback and visible failure status; existing-port reuse for redeployment; storage-module backup/restore coverage; refreshed product screenshots and browser regressions. |
| **2.0.2** | Safe already-current GitHub updates; clearer dirty-checkout diagnostics; preservation-first recovery helper; guided installation that defers runtime settings until successful deployment; synchronized downloads and VPS guidance. |
| **2.0.1** | Selected or Docker-allocated ports with persistence and site status; retained-log export; existing-Traefik HTTPS integration; direct-port and proxy verification. |
| **2.0.0** | Study home, daily goals, completed focus sessions, activity-based streaks, resume and saved topics; responsive navigation and themes; offline/PWA assets; Docker deployment and management tooling. |

### Upgrade impact and controls

The application still serves static files from the same nginx container. IndexedDB is a local database in the learner's browser; this release adds no server database, application volume, student account, or cloud synchronization.

Existing topic IDs, storage keys, and downloadable filenames are retained. Mock test adds one key, `lalit-itil-mock-tests`, through the existing localStorage/IndexedDB storage path and unchanged browser database. Global progress exports gain optional `mockTests`; importing an older backup without that field leaves mock history intact. Same-origin upgrades preserve Practice answers and topic completion. The archived originals and existing course content remain unchanged.

Normal installation/redeployment and update reuse the existing atlas port. Recreation releases the old atlas container's binding and binds the replacement to the same selected port. An explicit `auto` choice deliberately requests a new allocation. The manager does not kill unrelated processes or stop other applications to obtain a port.

Before an upgrade, export browser progress and review `git status --short`. Use [Update safely from GitHub](#update-safely-from-github), then check manager status, health, and the served `/version.json`. Check Mock test after Practice, reload an attempt to confirm its timer continues, and review a completed result. Confirm existing Practice answers, topic completion, Topic reader, and Mind map → Open large mind map remain available. Do not clear site data to update the application.

If a release needs to be reversed, use the [separate-worktree rollback procedure](#roll-back-without-discarding-work). Keep `.env` and browser progress backups. Rollback does not use force-reset or global Docker pruning.

## Content at a glance

| Content | Included |
| --- | ---: |
| Source-course chapters | 16 |
| Management practices | 34 |
| Topic nodes | 1,041 |
| Practical examples | 1,298 |
| Original multiple-choice study questions | 1,279 |
| Separate supplied Mock test questions | 40 |
| Unique acronyms | 55 |
| Global contextual acronym cards | 64 |
| Complete enumeration sets | 477 |
| Source-video questions and reflections | 48 |

The course counts describe coverage of the **provided video**, including its chapters and named practices. The separate Mock test row comes from the user-supplied paper and answer sheet. These counts do not assert complete coverage of the current official PeopleCert syllabus. The Coverage view separates source material, added study aids, and corrections to course advice. Consult the official sources below for certification requirements.

## What the application does

The eight tabs are **Study home → Mind map → Topic reader → Outline → Practice → Mock test → Acronyms → Coverage**. Their internal order is `home, map, reader, outline, practice, mock, glossary, coverage`.

- **Study home:** resume the last topic, choose the next unreviewed topic, edit daily topic/question goals, and see course and chapter progress. The streak uses recorded study activity; opening the page alone does not earn a study day.
- **Focused sessions:** choose 15, 25, or 45 minutes, then start, pause, or reset. Focus minutes are recorded only after a session completes while the page remains open.
- **Mind map and outline:** choose **Open large mind map** for a full-window pop-up, with the study navigation out of the way. Complete labels wrap into variable-height nodes instead of being cut to two lines. **Readable size** shows full-size text; **Fit** shows the current overview. Expand or collapse branches, focus a branch, pan, zoom, fit the map, or pinch on touch devices. The full logical tree has 15,034 nodes, including detail branches beyond the 1,041 topic nodes. Viewport-virtualized SVG painting avoids drawing every off-screen node at once. Use the outline for a linear reading route.
- **Guided study Topic reader:** a separate text-only tab between Mind map and Outline. Choose a topic from the searchable navigator and read its complete material in spacious cards instead of the narrow right-side inspector. Jump to Concept, Examples, Exam alert, Questions, or Notes. The reader uses the existing answers, notes, bookmarks, and reviewed state; opening it alone never completes a topic. On phones, the topic navigator can be dismissed for full-width reading.
- **Topic details:** read definitions, key points, practical examples, source clarifications, study alerts, and common traps. Complete topic in the header or at the bottom records a reading-only review. Automatic completion requires submitted answers to every question directly attached to that topic; wrong answers count as attempts, not mastery. Opening, scrolling, or revealing content never completes a topic. Home, sidebar, and chapter reviewed totals update without closing the topic, with 0.1% precision so the first reviewed topic is visible.
- **Active recall:** use the whole original question bank or filter by chapter, selected topic, or incorrect answers. Read the reasoning, retry questions, shuffle, and move to the next unanswered item. Stored-answer accuracy is a study measure, not an official exam prediction.
- **Mock test:** take the separate supplied paper with four options per question and a 60-minute timer. Answers stay unmarked until confirmed submission or expiry. Review the result and option rationales afterward; retain the latest ten completed attempts without changing Practice answers or topic completion. The personal benchmark is 80% (32/40), not an exam guarantee.
- **Acronym recall:** search contextual expansion cards and use their meaning and memory cues. Some acronyms have several contextual cards, which explains the difference between unique acronyms and card counts.
- **Coverage and sources:** inspect chapter inventories, complete named sets, source questions/reflections, corrections, and attributed reference links.
- **Everyday use:** light/dark theme starts from the system preference; `/` focuses search and `Escape` clears search or closes topic/menu overlays. Touch navigation and responsive layouts support narrow screens.
- **Portable learning:** download the standalone HTML, the `.mm` mind map, or the ZIP. Global Export progress and Import progress controls work from any view. Progress autosaves to localStorage with an IndexedDB browser-database mirror/fallback. A visible save status reports persistence; if both stores are unavailable, a warning and export action let you save a JSON backup.

The application is static. It has **no account system, authentication, backend, cloud sync, or application telemetry**. A VPS administrator may still have ordinary web-server access logs. An “admin” option in the management shell means deployment administration, not student accounts or access control.

## Repository file guide

| Path | Purpose |
| --- | --- |
| `src/atlas.html` | Editable application HTML, CSS, and JavaScript template |
| `src/progress-storage.js` | Browser-only autosave, IndexedDB mirror/fallback, and save-status module, embedded by the builder |
| `src/mock-test.js`, `src/mock-test.css` | Separate timed-attempt engine, result/review UI, and styles |
| `data/mock-exam.json` | Supplied 40-question Mock test bank, answer key, option rationales, and source caveats |
| `data/chapters/ch01.json` … `ch16.json` | Structured content for all 16 chapters |
| `scripts/build.py` | Portable Python standard-library builder and content validation |
| `VERSION` | Source release version; currently `2.0.6` |
| `dist/` | Built website, version/health metadata, PWA assets, and `dist/downloads/*` |
| `downloads/` | Exported current standalone HTML, `.mm`, and ZIP downloads |
| `artifacts/original/` | Preserved original HTML, FreeMind `.mm`, and ZIP artifacts |
| `Dockerfile`, `compose.yaml` | Build and run the static application with unprivileged nginx |
| `docker/nginx.conf` | Runtime routes, MIME types, cache policy, and security headers |
| `.env.example` | Localhost-first deployment settings; copied only when `.env` is absent |
| `scripts/deploy.sh`, `scripts/patch.sh` | Installation, update, status, logs, stop, and narrow clean redeployment |
| `scripts/manage.sh` | Guided local/public/Traefik development, deployment, and administration |
| `scripts/fix-install.sh` | Standalone check/apply recovery for an older dirty checkout; keeps a recovery stash |
| `scripts/traefik.sh`, `compose.traefik*.yaml` | Existing-proxy HTTPS setup, optional certificate resolver and HTTP redirect |
| `.runtime/`, `.logs/` | Private remembered endpoints and exported diagnostics; never committed |
| `tests/` | Content/build and deployment checks; optional browser smoke tests |
| `tests/test_mock_data.py`, `tests/test_mock_engine.py`, `tests/browser_mock.py` | Mock paper integrity, Node-backed engine regressions, and browser attempt/review checks |
| `requirements-dev.txt` | Pinned optional Playwright test dependency; not needed for builds or runtime |
| `docs/ci-example.yaml` | Ready-to-enable content, shell, Docker-health, and browser-matrix CI example |
| `docs/screenshots/` | Screenshots of the actual application |
| `docs/marketing.md` | Product description, launch draft, and onboarding copy |
| `docs/vps-deployment-guide.md` | Ordered VPS recovery, Docker, existing-Traefik HTTPS, verification, and maintenance steps |

The archived edition retains the original course content; its personal attribution was updated to the requested full name. Do not replace it with current builds. Make product changes in `src/` or `data/`, then rebuild. The current downloads and the archived originals serve different purposes.

### Current study artifacts

Use the [interactive standalone HTML](downloads/Lalit-ITIL5-Interactive-Study-Atlas.html), [complete FreeMind mind map](downloads/Lalit-ITIL5-Complete-Mindmap.mm), or [study ZIP containing both](downloads/Lalit-ITIL5-Study-Atlas.zip). The current release is **2.0.6**; verify the served version after upgrading your VPS. The builder embeds the Mock test JavaScript, CSS, and question bank in both the website and standalone HTML. The existing mind-map engine, FreeMind content, download filenames, and previous storage keys are retained. Mock test adds only `lalit-itil-mock-tests`; archived originals remain unchanged.

To regenerate and check the current artifacts from the checked-out source, use the management script:

```bash
bash scripts/manage.sh build
bash scripts/manage.sh validate
bash scripts/manage.sh test
```

The build refreshes `downloads/` and the local `dist/` website, including its PWA assets and copies of the downloads. Commit intended source, documentation, and `downloads/` changes together, then push to GitHub. Keep `dist/` ignored; Docker rebuilds it from source. Do not add `.env`, `.runtime/`, `.logs/`, backups, or browser-progress exports. A GitHub sync alone does not update a running VPS container; use the manager's update action on the VPS to deploy the checkout.

## Quick start

### Run with Docker

Install Git, Bash, and a current Docker Compose v2 installation. Compose must support `up --wait --wait-timeout`.

```bash
git clone https://github.com/lalitnayyar/itilv5foundation.git
cd itilv5foundation
bash scripts/manage.sh
```

Choose the interactive installation/deployment option, then select local-only access, public direct-port access, or your existing Traefik HTTPS proxy. The wizard asks for the applicable port, proxy, build, and update settings and lets you cancel before proceeding.

For a direct localhost deployment without wizard questions:

```bash
bash scripts/deploy.sh install --bind 127.0.0.1 --port auto
bash scripts/deploy.sh status
```

Open the **actual site address printed by the script**, not an assumed fixed port. Docker chooses a free host port in automatic mode; after a healthy startup, the script saves the chosen port in `.env` for later deployments. The internal nginx container port remains `8080`; that is not a rigid host-port requirement.

To select a specific host port instead:

```bash
bash scripts/manage.sh install --bind 127.0.0.1 --port 9090
bash scripts/manage.sh status
```

### Run raw Docker Compose

The deployment script reads `VERSION` automatically. When using Compose directly, export the version and revision yourself:

```bash
test -f .env || cp .env.example .env
export APP_VERSION="$(tr -d '\r\n' < VERSION)"
export VCS_REF="$(git rev-parse --verify HEAD)"
docker compose --project-name itilv5foundation --file compose.yaml build --pull
docker compose --project-name itilv5foundation --file compose.yaml up --detach --wait --wait-timeout 120
docker compose port atlas 8080
```

Keep this Compose project name dedicated to the atlas. Do not reuse `itilv5foundation` for another application.

With automatic publishing, run `docker compose port atlas 8080` to discover the host address. Raw Compose commands do not run the deployment script's port-persistence step; use the scripts when you want the chosen port remembered for later updates.

### Build without Docker

Local builds require **Python 3 only** and use its standard library. Node.js, npm, a database, and Python package installation are not required for builds or runtime. The core test suite also requires Node.js for `tests/test_mock_engine.py`; the CI example uses Node 22.

```bash
python3 scripts/build.py
bash scripts/manage.sh develop --port auto --bind 127.0.0.1
```

Open the actual development URL printed by the server. The preview is for local study, not public production hosting. Stop it with `Ctrl+C`. Its allocated port is shown and remembered as a development status summary.

You can also open `downloads/Lalit-ITIL5-Interactive-Study-Atlas.html` directly. This standalone download embeds its study content and works offline. Browser storage behaviour for `file://` documents varies, so export important progress regularly.

## Choose a port and retrieve the site address

The scripts support **a specific host port** or **automatic allocation**. There is no mandatory host port. `--port auto` asks Docker to allocate a free port; the internal application still listens on container port `8080`. After a healthy direct deployment, the script records the concrete host port in `.env`, so a normal subsequent update reuses it. Request `--port auto` again only when you deliberately want a new allocation.

```bash
# Let Docker allocate a free localhost port.
bash scripts/manage.sh install --bind 127.0.0.1 --port auto
# Or deliberately choose your own port.
bash scripts/manage.sh install --bind 127.0.0.1 --port 9090
# Retrieve the current or remembered address later.
bash scripts/manage.sh status
bash scripts/deploy.sh site-status
```

An interactive installation asks for the deployment mode and the port choice. Existing settings can be retained. The wizard also prompts for applicable rebuild/update options before deployment. Numeric ports must be valid; if Docker reports a selected port is occupied, correct it or explicitly choose automatic mode rather than assuming an unnoticed fallback.

Successful deployment prints its address and saves a timestamped summary under private `.runtime/site-status.txt`. Status distinguishes saved settings, live Docker mappings, and a cached last-successful deployment. A remembered URL is not evidence that an unavailable or stopped service is currently healthy. Development previews record their actual temporary address separately.

### System-administrator port management

For `install`, `update`, and `clean-redeploy`, a blank port response now means **keep existing**, not allocate another port. Explicit `auto` or `0` still deliberately requests a new allocation. Development previews retain their automatic-port default.

The core deployer uses a saved concrete port first. If the saved port is automatic or absent and no override was given, it checks only this Compose project's `atlas` container and recovers its valid published port before recreation. IPv4 and IPv6 bindings sharing one port are accepted. Multiple atlas containers or malformed/different-port mappings stop the update rather than guessing. No container or no host publication allows automatic allocation; Traefik mode uses no application host port.

The image is built before the running application is recreated. Compose releases the old atlas binding while replacing that container, then binds the replacement to the same selected port. Normal redeployment does not run a separate `down`, kill processes, or stop unrelated services. If another service owns the selected port, deployment fails with no fallback to another port. Settings and the remembered URL are saved only after healthy startup and a matching mapping.

Use `bash scripts/manage.sh status` to compare saved and live addresses. To inspect other Docker port owners without changing them, run:

```bash
docker ps --format 'table {{.Names}}\t{{.Ports}}'
```

If settings were lost, select the correct binding explicitly; the script does not infer a public binding. Export progress before deliberately changing any hostname, protocol, or port.

**Local-only** binds to loopback. **Public direct-port** binds to the host interfaces and requires deliberate selection; anyone who can reach it can read the app. **Traefik HTTPS** routes through your existing proxy and shared Docker network without publishing an application host port. No script invents the VPS's public IP address. For remote direct access, use your real VPS address and firewall rules; loopback addresses refer to the browser's own machine.

Changing ports, hostnames, or HTTP/HTTPS origins changes browser-local storage. Export progress before changing the public address. A stable HTTPS domain through Traefik avoids exposing the automatically selected internal host port as the student's browser origin.

## Connect to your existing Docker Traefik proxy

The interactive deployment wizard offers an existing-Traefik HTTPS mode. You can also run the dedicated configuration helper:

```bash
bash scripts/manage.sh traefik configure
bash scripts/manage.sh install
bash scripts/manage.sh status
bash scripts/manage.sh traefik status
```

The helper asks for your study domain, an existing shared Docker network, the HTTPS entrypoint, and your existing certificate resolver or default/wildcard-certificate setup. Optional HTTP-to-HTTPS redirection asks for the HTTP entrypoint. Review the proposed application settings before confirming; cancellation leaves the configuration unchanged.

Use **menu 24** for Traefik configuration, status/diagnostics, or disabling the app's proxy mode. The helper has its own save confirmation. If you confirm that save and then cancel the later deployment review, the saved settings remain, but no deployment runs. Disabling proxy mode changes the app setting only; reinstall to apply direct mode. Your existing Traefik stays running.

The atlas joins the selected external network and adds application-specific Traefik router/service labels. TLS ends at your existing proxy; the backend uses its private container port. The Traefik overlay removes all application host-port mappings. Direct deployment remains available without modifying or removing your existing Traefik container, its other routes, or its certificate storage.

Point the domain's DNS records to your VPS. Entrypoint and resolver names must match the **already running Traefik configuration**. Both containers must share the selected network, and the proxy's Docker provider must be allowed to discover the atlas. Certificate issuance and trusted public HTTPS depend on your existing resolver, DNS, challenge routing, and firewall. Selecting an existing/default certificate does not create a new public certificate.

Use a current Docker Compose v2 release that accepts the overlays' `!reset` tag. The configuration check runs before deployment. The helper does not create a second Traefik instance, expose an administrative dashboard, install packages, or change public DNS. The atlas still has no student authentication; HTTPS alone does not make it private.

## Export troubleshooting logs to one file

Use the interactive **Export all logs** action, or:

```bash
bash scripts/manage.sh logs-export
bash scripts/manage.sh logs-export --output .logs/support-case.log
```

The export combines safe application status/version information with all application logs currently retained by Docker. It does not follow logs indefinitely, include unrelated applications, dump `.env`, or recover logs from containers already deleted or rotated away. The script prints the saved path. Review the file before sharing: access logs may contain client addresses and request URLs.

Use **menu 23** for the guided export. A custom output's parent directory must already exist; existing files and symlink paths are refused rather than overwritten.

Default exports and remembered endpoint summaries are private local files under `.logs/` and `.runtime/`; both are ignored by Git and excluded from Docker build layers. The scripts never upload these diagnostics automatically.

## macOS, Windows, and mobile use

| Environment | Recommended setup |
| --- | --- |
| macOS | Start Docker Desktop; run the Bash commands in Terminal. Use a current Safari, Chrome, Edge, or Firefox browser. |
| Windows with WSL | Install Git/Bash in WSL and enable Docker Desktop's WSL integration. Keep the checkout in the WSL Linux filesystem. |
| Windows with Git Bash | Start Docker Desktop and run `bash scripts/manage.sh` or `bash scripts/deploy.sh install` from Git Bash. Keep shell files in LF format. |
| Windows with native PowerShell | Use the Compose commands below; Bash management scripts do not run natively in PowerShell. |
| Linux/VPS | Use Docker Engine with the Compose v2 plugin, Git, and Bash. Grant Docker access only to trusted administrators. |
| Phone or tablet | Open the hosted HTTPS address in a current browser. The app uses touch navigation, responsive topic details, and map pinch zoom. |

Historical version 2.0.5 Chromium, Firefox, and WebKit reader, map, smoke, and progress suites passed on Linux at desktop, tablet, and phone viewport sizes. Chromium also passed a service-worker offline reload check. These are browser-engine and responsive-layout checks, not tests on actual Mac, Windows, iPhone, or Android hardware. Version 2.0.6 passed its own three-engine checks; matching evidence is in [Development and tests](#development-and-tests).

PowerShell equivalent for a Docker launch:

```powershell
git clone https://github.com/lalitnayyar/itilv5foundation.git
Set-Location itilv5foundation
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:APP_VERSION = (Get-Content VERSION -Raw).Trim()
$env:VCS_REF = (git rev-parse --verify HEAD).Trim()
docker compose --project-name itilv5foundation --file compose.yaml build --pull
docker compose --project-name itilv5foundation --file compose.yaml up --detach --wait --wait-timeout 120
docker compose port atlas 8080
```

The responsive interface is intended for desktop and mobile browser use. This is not a claim of certification on every operating system, physical device, or browser release.

## Deploy on your own VPS

The test deployment address is listed above. No VPS credentials were provided and no VPS deployment was performed by Manus. Run the following steps on your own host through your usual SSH access when installing or redeploying.

For your existing Docker Traefik setup, follow the [step-by-step VPS deployment guide](docs/vps-deployment-guide.md). It starts with recovering the reported dirty-checkout error, then walks through the existing network, DNS/certificate settings, menu 24 configuration, installation, HTTPS checks, and logs.

1. Install Docker Engine and the Compose v2 plugin using the instructions for your Linux distribution. Install Git and Bash. Check `docker info` and `docker compose version`.
2. Clone the repository and run `bash scripts/deploy.sh install`.
3. For a host-level reverse proxy, choose a stable localhost port. The following `9090` is an example you can replace, not a requirement:

   ```dotenv
   BIND_ADDRESS=127.0.0.1
   PORT=9090
   ```

4. Point your domain's DNS records to the VPS. Configure the host-level HTTPS reverse proxy with the chosen localhost port, or use the existing Docker Traefik wizard and shared network instead.
5. Verify `/healthz`, `/version.json`, the UI, and the downloads through the HTTPS address.

**`study.example.com` below is a placeholder**, not an assigned or deployed domain. Replace it with a domain you control.

### HTTPS with Caddy

For Caddy installed on the VPS host, add this to its Caddyfile. Replace the example `9090` with the port saved by your deployment:

```caddyfile
study.example.com {
    reverse_proxy 127.0.0.1:9090
}
```

Use Caddy's normal service installation and reload procedure. DNS must resolve to the host, and ports 80/443 must be reachable for certificate issuance and HTTPS. If Caddy itself runs in a container, `127.0.0.1` refers to that container; configure a shared network and the atlas service upstream instead.

### HTTPS with nginx

Use a host-level nginx reverse proxy and obtain a valid certificate, for example with Certbot. The following example assumes those certificate files already exist; replace `9090` with your chosen port:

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
        proxy_pass http://127.0.0.1:9090;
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

The runtime uses unprivileged nginx on container port `8080`, running as UID/GID `101`. It has a read-only root filesystem, an ephemeral `/tmp`, dropped capabilities, and `no-new-privileges`. IndexedDB is a database inside the learner's browser, not a server service. There is no SQLite server, Node.js runtime, separate Docker database, application volume, host-directory mount, or new infrastructure. Logs rotate, and the container restarts unless stopped.

```bash
bash scripts/deploy.sh status
bash scripts/deploy.sh site-status
bash scripts/manage.sh health
# Direct-mode mapping only; Traefik mode intentionally publishes no host port.
docker compose port atlas 8080
```

`VERSION` describes source code. Container/image labels describe the installed build and its Git revision. `/version.json` identifies the served release. Check all three when investigating an update.

Manager health checks the container state and requests `/healthz`. Direct mode uses the configured local binding and port. Traefik mode checks `https://SITE_DOMAIN/healthz` with normal certificate validation; DNS or certificate failures are reported, not bypassed. Saved status addresses alone are not health checks.

## Manage development and deployment

From the checkout, run `bash scripts/manage.sh` to open the numbered menu. The script resolves its own repository path, so invoking it by a full path also works from another directory. Bash 3.2 or newer is supported; local file, build, test, and HTTP-health actions require Python 3.9 or newer. Docker is optional for source-only work.

| Manager task | Direct command |
| --- | --- |
| Show versions and the current/remembered site address | `bash scripts/manage.sh info` |
| Build and serve a temporary local preview | `bash scripts/manage.sh develop --port auto --bind 127.0.0.1` |
| Build current downloads and website | `bash scripts/manage.sh build` |
| Validate JSON/template structure | `bash scripts/manage.sh validate` |
| Run the Python unittest suite | `bash scripts/manage.sh test` |
| Install/rebuild or update from GitHub main | `bash scripts/manage.sh install` / `bash scripts/manage.sh update --no-cache` |
| Inspect or operate the existing application | `bash scripts/manage.sh status` / `start` / `stop` / `restart` |
| Follow logs or check container/HTTP health | `bash scripts/manage.sh logs` / `bash scripts/manage.sh health` |
| Export retained application logs into one file | `bash scripts/manage.sh logs-export` |
| Configure, inspect, or disable app Traefik mode | `bash scripts/manage.sh traefik configure` / `traefik status` / `traefik disable` |
| Preserve settings while changing port/bind | `bash scripts/manage.sh config auto 127.0.0.1` |
| Open the template or a chapter in `$EDITOR` | `bash scripts/manage.sh edit template` / `bash scripts/manage.sh edit 9` |
| Create or list private app snapshots | `bash scripts/manage.sh backup` / `bash scripts/manage.sh backups` |
| Confirm restoration of a listed snapshot | `bash scripts/manage.sh restore BACKUP_NAME` |
| Confirm fresh application-only redeployment | `bash scripts/manage.sh clean-redeploy --no-cache` |
| Check tools, files, Docker, and ignored private paths | `bash scripts/manage.sh diagnostics` |
| Show local Git and cached remote differences | `bash scripts/manage.sh git-status` |
| Read rollback guidance | `bash scripts/manage.sh rollback` |
| Confirm a clean detached checkout of a committed revision | `bash scripts/manage.sh rollback COMMITTED_REF` |
| View all commands and flags | `bash scripts/manage.sh --help` |

In the shorthand lifecycle row, invoke each action as its own command, for example `bash scripts/manage.sh restart`. The development preview defaults to automatic port allocation; `Ctrl+C` stops it and returns to the interactive menu. Editing uses `$EDITOR`, or `vi` if unset. The manager does not install dependencies or change global Git/system settings.

`git-status` compares against the **cached** `origin/main`; it does not fetch. To inspect the latest GitHub state without pulling, run `git fetch origin main`, then `bash scripts/manage.sh git-status`. `update` fetches and fast-forwards before rebuilding. There is no implicit push.

`config` changes only `PORT` and `BIND_ADDRESS`, preserves other `.env` lines, and retains a private `.envbackup` when editing an existing file. Reinstall to apply the new mapping. Follow confirmation prompts for restore, rollback, and cleanup. The menu requires a fresh confirmation; unattended destructive operations require an explicit target/action and `--yes`.

The deployment interface is also available directly:

| Action | Command |
| --- | --- |
| Install or rebuild current checkout | `bash scripts/deploy.sh install` |
| Install after fast-forwarding main | `bash scripts/deploy.sh install --pull` |
| Update from GitHub main | `bash scripts/deploy.sh update` |
| Update without cached build layers | `bash scripts/deploy.sh update --no-cache` |
| Optional pull-and-rebuild wrapper | `bash scripts/patch.sh --no-cache` |
| Compare versions and view current/remembered site URLs | `bash scripts/deploy.sh status` |
| Show site settings even without Docker | `bash scripts/deploy.sh site-status` |
| Export application diagnostics and logs | `bash scripts/deploy.sh logs-export` |
| Follow application logs | `bash scripts/deploy.sh logs` |
| Stop this application | `bash scripts/deploy.sh stop` |
| Confirm application-only fresh redeployment | `bash scripts/deploy.sh clean-redeploy --no-cache` |
| View command help | `bash scripts/deploy.sh --help` |

`Ctrl+C` leaves a log stream. `stop` keeps containers and images; `install` starts the application again. For a slow first build or host, use `DEPLOY_WAIT_TIMEOUT=180 bash scripts/deploy.sh install`.

### Update safely from GitHub

Before updating, use the application's global **Export progress** control to keep a private browser-data backup. A normal same-origin update preserves progress, but the export also protects against accidental storage clearing.

On the VPS, run the following from the existing checkout. Replace `/root/itilv5foundation` if your repository is elsewhere:

```bash
cd /root/itilv5foundation
git status --short
bash scripts/manage.sh update --no-cache
bash scripts/manage.sh status
bash scripts/manage.sh health
SITE_URL="http://76.13.187.193:32773"
curl --fail --show-error "$SITE_URL/version.json"
```

This pulls and rebuilds release 2.0.6 while retaining the saved deployment mode, binding, and port. The URL is the unchanged owner-supplied test origin; if you use Traefik HTTPS, set `SITE_URL` to your actual saved HTTPS origin instead. The version response should identify 2.0.6. Do **not** add `--port auto` during an upgrade: a new port changes the browser origin and makes existing progress appear absent. The existing `bash scripts/patch.sh --no-cache` wrapper is an optional pull-and-rebuild alternative. Check the UI afterward; a GitHub sync alone does not deploy the running container.

For the interactive route, run `bash scripts/manage.sh`, choose **6 — Update GitHub latest**, then **4 — keep existing** deployment mode/settings. At the port prompt, type **`keep`**; version 2.0.3 and later accept Enter to keep. Answer **`y`** to the no-cache build option, review the saved settings, and press **Enter** to confirm. Do not select automatic port allocation for this upgrade. Run status, health, and the version URL check afterward.

For the first upgrade from an older script, typing `keep` avoids its old blank-means-auto menu default. If status shows an automatic/missing saved port but the actual atlas mapping is your supplied **32773**, use `bash scripts/manage.sh update --no-cache --port 32773` for that first direct-mode upgrade. Use the actual live port if different; do not send port flags in Traefik mode. The new live-port recovery applies when the updated script is next launched.

The updater fetches `origin/main` and prints local/remote commit differences. On `main`, identical commits skip the unnecessary pull and rebuild the current checkout, preserving and identifying any local changes. An **actual update** requires a clean checkout and uses `git pull --ff-only origin main`; a dirty checkout prints the blocking file paths and stops before settings changes or rebuilding. The updater rereads `VERSION`, recreates the application, and waits for health. Builds refresh base images; `--no-cache` also bypasses cached build layers.

Normal deployment/update commands do not force-reset, force-pull, stash, discard changes, or push. Direct-mode selection is passed as `--mode direct` instead of editing `.env` before the Git check; mode, binding, and allocated port are saved only after healthy direct startup. A failed build does not trigger a destructive rollback. If health fails after recreation, inspect status and logs before retrying.

### Recover an older dirty checkout

Do not download a repair script into the checkout itself: that creates another untracked file. From your VPS, download the standalone helper to `/tmp`, inspect its report, then explicitly apply recovery:

```bash
curl --fail --location --show-error \
  https://raw.githubusercontent.com/lalitnayyar/itilv5foundation/main/scripts/fix-install.sh \
  --output /tmp/itil-fix-install.sh
bash /tmp/itil-fix-install.sh --repo /root/itilv5foundation --check
# Explicitly permits temporary preservation of tracked/untracked changes:
bash /tmp/itil-fix-install.sh --repo /root/itilv5foundation --apply
```

Replace the repository path if yours differs. Check mode makes no working-tree changes. Apply mode preserves dirty tracked/untracked work in a retained Git stash, fast-forwards, and reapplies that exact stash with staging state. Ignored `.env`, logs, and backups stay in place. Conflicts stop recovery with the saved stash/evidence retained; resolve them before deployment. This helper does not deploy Docker or change Traefik. See the [VPS guide](docs/vps-deployment-guide.md) for the complete sequence.

### Backup and restore

There are two separate backups:

- **Study backup:** use the application's Export progress action in every browser that holds important work. The export includes reviewed topics, answers, notes, saved topics, daily activity/goals, the resume topic, and optional `mockTests` state. Keep it private. Older backups without `mockTests` remain compatible and do not erase destination mock history.
- **Application backup:** retain `.env`, intended source changes, and source/original artifacts outside the checkout. Git records committed source, not browser progress. An administrator's file backup cannot capture users' localStorage or IndexedDB study data.

The manager can create a timestamped private snapshot under `backups/`:

```bash
bash scripts/manage.sh backup
bash scripts/manage.sh backups
bash scripts/manage.sh restore BACKUP_NAME
```

Replace `BACKUP_NAME` with a listed snapshot name, not a filesystem path. The snapshot includes existing `.env`, `VERSION`, chapter data, the source template and `src/progress-storage.js`, `dist/`, `artifacts/`, and `downloads/`. Version 2.0.6 also includes `src/mock-test.js`, `src/mock-test.css`, and `data/mock-exam.json` in the manager's backup/restore allowlist. Older snapshots restore their listed files and leave newer unlisted modules untouched. It excludes browser data, Docker state, and Git history. Do not commit or publish `backups/`, `.env`, or `.envbackup`.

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

Review the displayed versions, container names, and image candidates. Type **`clean-redeploy`** when prompted. Version 2.0.3 and later build the replacement first, without cached layers, so a build failure leaves the running application in place. After a successful build, it removes this Compose project's containers and eligible old labelled application images, then deploys the replacement on the selected existing port. The newly built image is protected; same-version old images are identified by their captured old image ID rather than deleting the new tag.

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

Choose **Mind map → Open large mind map**. The pop-up uses the browser viewport without the study sidebar, masthead, and bottom navigation. It also works from the standalone HTML and public HTTP; it does not require a browser pop-up window or Fullscreen permission. Use the visible close control or **Escape** to return to the study page. The same map and topic reader are reused, so selected topics and progress stay together. On a phone, close an existing inline topic reader first if it covers the map toolbar.

Choose **Readable size** to view full-size text around the selected node or focused branch. Every visible label wraps in full, including long text; node height and connecting branches adapt to it. **Fit** scales the current tree into view for orientation. Expanding all 15,034 logical nodes and fitting them cannot make every label readable at once: focus a chapter or branch, then return to Readable size and pan to explore. At very small overview scales, the app paints the course structure rather than thousands of unreadable detail boxes. All logical nodes stay available; zoom in or use Readable size to reveal the detailed labels.

Use branch toggles to expand/collapse. Select a node to open its details; close the reader when you want more map space. Use Focus this branch to concentrate on one area. Drag the background to pan, and use zoom controls, the mouse wheel, or touch pinch to adjust scale. Collapse reduces visual clutter. Map nodes support keyboard activation and left/right branch controls. The inline map remains available when a pop-up is not needed.

### 4. Read, save, and review a topic

Choose **Topic reader** for the Guided study layout. Its menu order is **Mind map → Topic reader → Outline**. The reader opens the selected topic where available, or offers the current chapter’s topics. Search the topic navigator, select a topic, and use Previous/Next to continue in course order. Section controls jump to the concept, practical examples, exam alert, direct questions, and notes. The article uses the main study area without a mind map or narrow right-side inspector. On a phone, open the topic chooser when needed and dismiss it to continue reading.

The following completion and saving rules apply to the guided reader as well as the existing topic details:

1. Open a topic and read its definition, key points, examples, study alert, common trap, and any source correction. Opening, scrolling, or revealing content does not mark it reviewed.
2. For question-based completion, submit an answer to **every question directly attached to that topic**. Questions attached to child topics do not complete the parent. Wrong submissions count as attempted review; revisit their explanations because reviewed status is not mastery.
3. For a deliberate reading-only finish, use **Complete topic** in the topic header or at the bottom. This also works for topics without direct questions.
4. Check the reviewed count and percentage: Study home, sidebar, and chapter progress update immediately while the topic stays open. Course progress uses 0.1% precision, showing the first reviewed topic as 0.1%.
5. Choose **Continue to next unreviewed topic** to keep studying. Use the completed topic’s **undo** control in the header to remove its reviewed state. Undo reduces current reviewed totals but preserves recorded historical daily activity.

Use Save topic to keep a revision bookmark on Study home. Type in the topic note field; notes and progress autosave to localStorage with an IndexedDB mirror/fallback. Check the visible save status. If both stores are unavailable, use the warning's export action before leaving or refreshing. Opening a topic updates the resume location, not the reviewed count.

### 5. Practise and learn from mistakes

Choose Practice, or select Practice topic in a topic detail. Pick the whole course, a chapter, the selected topic and its children, or Review incorrect answers. Select an answer, read the explanation, and retry when needed. Use Previous, Next, Next unanswered, or the question jump list to navigate.

Shuffle changes order. Reset this set clears stored answers for the current set; it does not remove the questions. Accuracy reflects currently stored answers. The bank is for active recall, not a weighted official mock exam or an exam-pass guarantee.

### 6. Take and review a Mock test

Open **Mock test**, immediately after Practice, and start a new attempt. The supplied paper has 40 questions with four options each. The app uses a 60-minute training timer, not a guarantee of official exam conditions. The personal benchmark is **80% (32/40)**. It is separate from the existing 65% official-reference note in the course material; consult that note's linked sources for certification rules.

Select one option per question. Use the question navigator, Previous/Next, flags, or Clear answer to revisit your choices. Correctness and rationales stay hidden throughout the attempt. Switching tabs, leaving the page, or reloading does not pause the timer. On return, an expired attempt is submitted automatically.

Choose **Finish test**, then **Submit and see results** when ready; **Keep working** dismisses confirmation and keeps the attempt open. Marking happens only after confirmed submission or expiry. Correct answers earn one mark, wrong and unanswered questions earn zero, and there are no negative marks. Results show correct, wrong, and skipped counts, score, time taken, and pass/fail against your personal benchmark.

Open the full read-only review to compare your answer with the supplied correct answer and read each option's rationale. Use the review filters to focus on questions to revisit. Start a new attempt for clean answers, flags, and timing; the latest ten completed attempts remain in history. Mock attempts do not overwrite Practice answers or mark course topics complete.

The bank comes from the user-supplied question paper and answer sheet, separate from the original Practice bank. It is not official, predictive, or syllabus-weighted. Question 18 retains its paired-statement format. Question 28 retains the supplied duplicate distractors; review flags their rationale inconsistency rather than silently correcting the source.

### 7. Recall acronyms and inspect coverage

Open Acronyms to search the cards. Try recalling an expansion before revealing it, then read the context and memory cue. The same acronym can appear in more than one context.

Open Coverage for chapter totals, enumeration sets, corrections, and source links. Read the source-video questions and reflections alongside their chapter material. Use current official resources when confirming syllabus scope or exam rules.

### 8. Choose a theme and mobile layout

The initial light/dark theme follows your system preference. Use the theme control to save your choice in this browser. On narrow screens, use the touch bottom navigation and menu to move between views. Topic details adapt to the available screen width.

### 9. Export, import, and move devices

Use the global **Export progress** control from any view, including an open topic or Mock test, and save the JSON file somewhere private. In the destination browser, use **Import progress** and select that JSON. Import replaces the included study state, so export that browser first if it has work to keep. The optional `mockTests` field carries mock state; an older backup without it leaves destination mock history untouched.

Progress belongs to a **browser and origin**: protocol, hostname, and port. Stable-origin updates reuse existing `lalit-itil-*` keys and preserve saved progress. Changing from HTTP to HTTPS, changing domains, or changing ports creates a different storage origin. Export **before** changing the VPS address or switching browser/device. There is no account or automatic cross-device synchronisation. Clearing browser site data can erase both localStorage and IndexedDB.

### 10. Download or install for offline study

Download the standalone HTML to study without a server. Download the `.mm` file for FreeMind or Freeplane; XMind can import the mind-map format where its version supports that import. The ZIP groups the downloadable study artifacts. External source videos and reference pages still need internet access.

For the hosted application, visit it online first over **HTTPS or localhost**. Supported browsers register its service worker and cache app resources for offline use. A first visit while offline cannot populate the cache.

An Install app control appears only when the browser provides an installation prompt. In Safari, use Add to Dock or Add to Home Screen where available. Installation support and menu names vary; there is no universal install button. Opening a public-IP HTTP URL does not provide a production secure context for PWA features.

## Screenshot gallery

The v2.0.6 gallery contains **21 actual screenshots**, all captured from the final release build: five Mock test views and sixteen refreshed study views. The matching three-engine test evidence is recorded below. These are application captures, not design proposals or physical-device certification.

| View | Screenshot |
| --- | --- |
| Mock test attempt, desktop | [Timed Mock test attempt](docs/screenshots/mock-test-desktop.png) |
| Mock test result, desktop | [Completed-attempt score and personal benchmark](docs/screenshots/mock-test-result-desktop.png) |
| Mock test review, desktop | [Read-only answers and option rationales](docs/screenshots/mock-test-review-desktop.png) |
| Mock test, phone-size viewport | [Narrow-screen Mock test layout](docs/screenshots/mock-test-mobile.png) |
| Mock test, dark theme | [Dark-theme Mock test layout](docs/screenshots/mock-test-dark-desktop.png) |
| Guided Topic reader | ![Desktop Guided study Topic reader](docs/screenshots/topic-reader-desktop.png) |
| Reader questions | ![Direct questions in the wide text-only reader](docs/screenshots/topic-reader-questions-desktop.png) |
| Mobile reader | ![Full-width Topic reader on a phone-size viewport](docs/screenshots/topic-reader-mobile.png) |
| Dark reader | ![Guided study Topic reader in dark theme](docs/screenshots/topic-reader-dark-desktop.png) |
| Study home | ![Desktop study home](docs/screenshots/study-home-desktop.png) |
| Inline mind map | ![Desktop inline mind map](docs/screenshots/mind-map-desktop.png) |
| Full-window mind map | ![Desktop full-window mind-map pop-up](docs/screenshots/mind-map-popup-desktop.png) |
| Full node text | ![Full wrapped node labels at readable size](docs/screenshots/mind-map-full-text-desktop.png) |
| Mobile mind-map pop-up | ![Full-window mind map on a phone-size viewport](docs/screenshots/mind-map-popup-mobile.png) |
| Topic detail | ![Desktop topic detail with examples and study actions](docs/screenshots/topic-detail-desktop.png) |
| Question practice | ![Desktop original study-question practice](docs/screenshots/exam-practice-desktop.png) |
| Acronym recall | ![Desktop contextual abbreviation cards](docs/screenshots/abbreviations-desktop.png) |
| Coverage and sources | ![Desktop coverage and source attribution](docs/screenshots/coverage-desktop.png) |
| Dark theme | ![Desktop study view in dark theme](docs/screenshots/dark-theme-desktop.png) |
| Mobile study home | ![Mobile study home](docs/screenshots/study-home-mobile.png) |
| Mobile topic detail | ![Mobile topic detail](docs/screenshots/topic-detail-mobile.png) |

## Development and tests

### Verified current version 2.0.6 — 16 December 2026

The final isolated run passed **257 core tests** in **87.276 seconds**. All five Bash scripts and all three embedded JavaScript programs passed syntax checks. The core suite includes 13 supplied-paper/answer-sheet checks, 37 deterministic exam-engine checks, and private backup/restore coverage for all new exam sources.

Chromium, Firefox, and WebKit each passed **15 Mock test scenarios**, **12 Guided study reader scenarios**, **10 mind-map scenarios**, **nine progress scenarios**, and the responsive smoke suite. The mock suite verifies no marking or rationale in the active DOM, confirmed or timed submission, **32/40 = 80% passing** and **31/40 = 77.5% not passing**, complete 40-question/160-option review, all review filters, fresh attempts and latest-ten history, shuffled identity and wall-clock deadline persistence, IndexedDB fallback, unavailable-storage export, transactional import validation, keyboard controls, standalone `file://` use, and desktop/tablet/360px/390px layouts. Chromium also passed service-worker offline reload. No browser runtime errors were reported.

All **21 gallery screenshots** were captured from the final version 2.0.6 build. The five new captures show the actual timed paper, submitted result, read-only answer review, phone layout, and dark theme. Original course data retains 1,041 topics, 1,279 Practice questions, 1,298 examples, and all 34 practices; the separate mock bank adds 40 supplied questions. All 40 keyed answers match the user's later answer sheet. Q18's four statements are retained; Q28's duplicate distractors and rationale inconsistency are disclosed in review.

The mind-map engine is **byte-identical to version 2.0.5** (SHA-256 `f6f73f29333908ffb1e078ca6dd97e4717ecb9b1e81d766400ee2c55b73f7ab6`). The FreeMind file remains byte-identical with 31,713 nodes; full logical map expansion still retains 15,034 nodes. The original archives, source chapters, storage adapter, and deployment/port scripts are unchanged. The manager's narrow changes cover new-source backup/restore, source validation, and diagnostics only.

The standalone HTML equals the built website. ZIP members and served download copies match their source artifacts; embedded JSON is safe, version defaults agree, relative documentation links exist, and every screenshot is newer than the final build. The existing browser database is reused with one separate mock-state key; no server database or new service was added.

These checks used Linux browser engines and temporary loopback servers, all stopped afterward. Deployment tests use mocks and PTYs. Version 2.0.6 was not deployed on a real Docker daemon or the owner's VPS, nor tested on physical Mac, Windows, iPhone, or Android hardware. Earlier real-container evidence remains historical.

The older release records below remain historical; their results are not substituted for the v2.0.6 checks above.

The Mock test checks are `tests/test_mock_data.py`, `tests/test_mock_engine.py`, and `tests/browser_mock.py`. The engine unit tests require Node.js; Node 22 is configured in the inactive CI example. Build and runtime remain Python-standard-library/static nginx respectively, without a Node service.

### Historical verified version 2.0.5 — 15 December 2026

The finished release passed **202 core tests** and all five Bash syntax checks. Content counts, original archives, safe embedded JSON, browser storage, deployment safeguards, and versioned artifacts passed their regressions.

Chromium, Firefox, and WebKit each passed **12 Guided study reader scenarios**, covering the seven-tab order, current-topic context, complete real-topic material, all-topic search/navigation, section jumps, map-state isolation, manual/automatic completion, notes/bookmark persistence and export/import, practice integration, desktop/tablet/phone layouts, dark contrast, and standalone `file://` use.

Each engine also passed **10 mind-map scenarios**, **nine progress scenarios**, and the responsive smoke suite. Chromium passed service-worker offline reload. The mind-map engine block is **byte-identical to version 2.0.4**, including the pop-up, node layout, pan/zoom/fit, wrapping, and viewport painting. Full expansion preserves all **15,034 logical nodes**. The current FreeMind file remains byte-identical with **31,713 nodes**.

All **16 gallery screenshots** were captured from the rebuilt version 2.0.5. The four new images show the actual Guided study reader, direct questions, phone layout, and dark theme, not the proposal mock-up. Existing course data, browser-storage keys, original archives, deployment scripts, and storage module remain unchanged.

The core-suite result is from the final isolated run. An earlier concurrent run reported two mocked Compose capability-check failures. Verification used Linux browser engines and temporary loopback servers, which were stopped afterward. Deployment regressions use mocks and PTYs; version 2.0.5 was not separately deployed on a real Docker daemon or the owner's VPS, or tested on physical Mac/Windows/phone hardware. Earlier runtime records below are historical.

### Historical version 2.0.4 — 15 December 2026

The finished release passed **201 core tests**, including content/build integrity, browser-storage regressions, backup/restore compatibility, safe Git updates, port recovery/recreation, and app-scoped cleanup. All five Bash scripts passed syntax checks.

Chromium, Firefox, and WebKit each passed **10 mind-map scenarios**. They check the native full-window dialog, complete long labels and long-token wrapping, variable-height geometry, focus trapping and close/Escape lifecycle, world-space camera continuity, shared reader/progress, mobile/tablet resize, absent Fullscreen APIs, and standalone `file://` operation. Full-course Fit uses a fast structural overview and retains all **15,034 logical nodes**; Readable size restores detailed viewport painting.

All three engines also passed **nine progress scenarios each** and the responsive smoke suites. Chromium passed the service-worker offline reload check. All **12 gallery screenshots** were regenerated from this rebuilt version 2.0.4, including the desktop pop-up, a complete long node label, and the mobile pop-up. The current FreeMind file retains all **31,713 nodes** and is byte-identical to version 2.0.3.

These checks used Linux browser engines and temporary loopback servers, which were stopped afterward. Port/deployment regressions use mocks and PTYs. Version 2.0.4 was not separately tested with a real Docker daemon, on the owner's VPS, or on physical Mac/Windows/phone hardware. Earlier real-container evidence below is historical.

### Historical version 2.0.3 — 15 December 2026

The matching release passed **200 tests**, including content/build integrity, browser-storage unit regressions, backup/restore compatibility, safe Git updates, port recovery and recreation, and app-scoped cleanup. All five Bash scripts passed syntax checks. Port/deployment regressions use command mocks and PTYs; this release was not separately run against a real Docker daemon or the owner's VPS.

Chromium, Firefox, and WebKit each passed **nine progress scenarios** on the rebuilt release. They verify Trainer branding, manual and automatic completion, immediate progress refresh, reload/export/import, real IndexedDB fallback, blocked-storage warnings, malformed saved data, and the all-completed state. No JavaScript runtime errors were reported.

All three engines also passed responsive smoke suites at desktop, tablet, and phone viewport sizes. Chromium passed service-worker offline reload. Full map expansion retained all 15,034 logical nodes. At that release, the nine gallery screenshots were regenerated from version 2.0.3. These are Linux browser-engine checks, not tests on physical Mac, Windows, iPhone, or Android devices.

The version 2.0.2 and earlier records below are historical. Their real-Docker evidence does not describe a new 2.0.3 runtime test.

Edit `src/atlas.html` for UI behaviour or `data/chapters/` for content. Keep stable topic IDs so exported progress can still match topics. Build outputs are derived files; rebuilding them is not a substitute for editing source.

```bash
python3 scripts/build.py
python3 -m unittest discover -s tests -p 'test_*.py'
for script in scripts/*.sh; do bash -n "$script" || exit; done
```

The version 2.0.2 suite passed **150 tests** after rebuilding the matching release artifacts. It includes 33 real-Git recovery-helper tests and three real-Git/mocked-Docker reproductions of the reported public/automatic-port/no-cache/pull installation. These check preservation of staged and untracked changes, already-current pulls, blocked actual updates, and deferred settings writes. Syntax checks passed for all five Bash scripts. Version 2.0.2 has not been separately rerun against a real Docker daemon; the runtime evidence below is from earlier releases.

The rebuilt version 2.0.2 also passed Chromium, Firefox, and WebKit smoke suites on Linux at desktop, tablet, and phone viewport sizes. Chromium's service-worker offline reload passed. All engines retained the 15,034-node logical map and reported no JavaScript runtime errors. The temporary test server was stopped afterward.

The version 2.0.1 standard-library suite passed **107 tests**. It covers content integrity, safe GitHub updates, app-scoped cleanup, private backups, restore/rollback confirmation, port persistence, log export, Traefik wizard/overlays, HTTPS-health selection, and legacy IPv6 normalization. Four preview tests use real sockets; other deployment tests use command mocks or real Compose configuration without a daemon. Bash syntax checks passed for all four shell scripts. Shell files use LF line endings through `.gitattributes`.

For optional browser smoke coverage, run `tests/browser_smoke.py` with the pinned dependency in `requirements-dev.txt` (`playwright==1.65.3`) and the required browser binaries. These are test-only dependencies, not build or runtime requirements:

```bash
# In an activated Python virtual environment:
python3 -m pip install -r requirements-dev.txt
python3 -m playwright install chromium firefox webkit
# Keep the local preview running; replace YOUR_PREVIEW_PORT with its printed port.
python3 tests/browser_smoke.py --url http://127.0.0.1:YOUR_PREVIEW_PORT --engine chromium
python3 tests/browser_smoke.py --url http://127.0.0.1:YOUR_PREVIEW_PORT --engine firefox
python3 tests/browser_smoke.py --url http://127.0.0.1:YOUR_PREVIEW_PORT --engine webkit
```

For completion, persistence, and blocked-storage regressions, run the following separately. Each command starts and stops its own temporary loopback server:

```bash
python3 tests/browser_progress.py --engine chromium
python3 tests/browser_progress.py --engine firefox
python3 tests/browser_progress.py --engine webkit
```

For the large-map pop-up, full-label geometry, focus/close lifecycle, mobile layout, and standalone HTML checks, run the separate self-hosting suite:

```bash
python3 tests/browser_mindmap.py --engine chromium
python3 tests/browser_mindmap.py --engine firefox
python3 tests/browser_mindmap.py --engine webkit
```

Use `python3 tests/browser_mindmap.py --engine chromium --screenshots` to refresh the three pop-up screenshots. The smoke suite's Chromium `--screenshots` run refreshes the other nine gallery images.

For Guided study reader navigation, complete topic content, shared progress, note persistence, responsive layout, and standalone HTML checks, run:

```bash
python3 tests/browser_reader.py --engine chromium
python3 tests/browser_reader.py --engine firefox
python3 tests/browser_reader.py --engine webkit
```

The reader suite starts and stops its own temporary loopback server. Add `--screenshots` to its Chromium run to refresh the four Guided study screenshots.

For Mock test attempt, submission/expiry, result/review, persistence, responsive layout, and standalone checks, run:

```bash
python3 tests/browser_mock.py --engine chromium
python3 tests/browser_mock.py --engine firefox
python3 tests/browser_mock.py --engine webkit
```

Use the Chromium suite's `--screenshots` option to refresh the five Mock test images. Together with the existing suites, the release gallery contains 21 images. Running these commands is separate from recording verified release evidence above.

Linux browser engines may also require Playwright's documented system libraries. Use `--screenshots` only when intentionally regenerating the product screenshots. `browser_smoke.py` defaults to `http://127.0.0.1:8765` if no `--url` or `ATLAS_URL` is supplied; unlike `browser_progress.py`, it does not start a server itself.

Historical version 2.0.2 browser suites passed for Chromium, Firefox, and WebKit **on Linux** at `1536×1050`, `1280×720`, `768×1024`, and `390×844`. Chromium's offline service-worker reload passed. Full expansion retained all `15,034` logical nodes with viewport-limited SVG painting. All nine gallery screenshots come from the application; the dark-theme capture was taken after its colour transition settled.

Use a local HTTP preview to check home goals, notes/export/import, map expansion and touch-scale behaviour, question retry/mistakes, theme, and narrow-screen navigation. Check browser console/network errors. A Linux browser-engine test is useful evidence; it does not certify physical macOS, Windows, iPhone, or Android devices.

For Docker verification, check Compose configuration, `/healthz`, served version metadata, downloads, MIME/cache headers, and the application UI. Test a real container separately from mocked shell tests.

The Linux sandbox verification completed a real multi-stage Docker build and started the actual Compose application. The non-root, read-only container became healthy on a localhost test port. Live checks passed for downloads, MIME types, cache/security headers, gzip, and `nginx -t`. Testing used an isolated Docker daemon; the test containers and daemon were stopped afterward. This verifies the deployment package, not a deployment on Lalit's VPS.

Version 2.0.1 also passed real Docker tests for automatic allocation, remembered ports after recreation, a selected manual port, served version metadata, and private log export. An isolated existing-network setup using Traefik **3.8.2** passed HTTPS routing and HTTP-to-HTTPS redirection, with no app host-port bindings and a cached HTTPS site URL. HTTPS was verified against a trusted test certificate using `curl --cacert`; public DNS, ACME issuance, and your VPS proxy were not part of this sandbox test. The rebuilt UI passed Chromium, Firefox, and WebKit regressions; Chromium's offline reload passed again.

`docs/ci-example.yaml` provides content, shell/unit, Docker-health, and Chromium/Firefox/WebKit jobs. It is deliberately stored as documentation because the uploading GitHub connector cannot create active workflows. To enable it, use your own workflow-authorised GitHub session to place the file at `.github/workflows/ci.yaml` and commit it. No GitHub Actions run is claimed; the verification above was performed in the Linux sandbox.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Update refuses a dirty checkout | Run `git status --short` and `git diff --summary`. Version 2.0.2 skips an already-current pull; an actual update still needs preserved changes. Use the recovery helper in the VPS guide for an older blocked checkout. Keep `.env` ignored; do not force-reset or clean away work. |
| Branch diverged or not on main | Compare `HEAD` and `origin/main`. Preserve changes before resolving the history. Use `install` without `--pull` for an intentional rollback checkout. |
| Docker permission or daemon error | Start Docker Engine/Desktop and run `docker info`. On Linux, authorised Docker-group membership is root-equivalent; grant it only to trusted operators and reconnect after membership changes. |
| Compose lacks `--wait` | Upgrade the Compose v2 plugin or Docker Desktop. Check `docker compose up --help`. |
| Traefik overlay rejects `!reset` | Upgrade Docker Compose v2 to a release supporting reset tags; the configuration check fails before deployment. |
| Traefik returns 404/502 or an invalid certificate | Check the saved domain, existing entrypoints/resolver, shared network, Docker-provider discovery, DNS, and certificate policy. Run `bash scripts/manage.sh traefik status` and `bash scripts/manage.sh health`. |
| Port already in use | Change `PORT` in `.env`, then reinstall. Update the proxy upstream too. A new port is a new browser origin: export progress first. |
| VPS works locally but not on phone | `127.0.0.1` means the device itself. Use the VPS's hosted HTTPS domain; check DNS, proxy, and cloud/Docker-aware firewall rules. |
| Mobile page appears blank or stale | Serve a freshly built `dist/`, verify the viewport and static asset responses, and reload after updating. Check the browser console and an old service worker before clearing data. The current responsive source addresses the earlier mobile blank-layout issue. |
| Notes/progress are missing | Check browser, domain, protocol, and port. Private mode or blocked storage can prevent persistence. Import your saved progress JSON. Clearing site data may erase local progress. |
| New release still looks old offline | Visit online and reload when the update notification appears. Check `/version.json`. If necessary, unregister the old service worker in browser tools without clearing `localStorage`. |
| App fails behind nginx/CSP | Check proxy and browser errors. A stricter proxy CSP that blocks inline scripts/styles can stop this static app. Review `docker/nginx.conf` and deliberately allow the application's required sources; do not blindly disable all security headers. |
| Install control is absent | Use HTTPS/localhost and a supported browser. Safari installation uses browser menus where available. Public HTTP, an already installed app, or an unsupported browser may have no prompt. |
| Deployment is unhealthy | Run `bash scripts/deploy.sh status` and `bash scripts/deploy.sh logs`; verify `.env`, available memory/disk, port mapping, and container `/healthz`. Correct the reported failure and retry. |
| CRLF breaks shell scripts on Windows | Keep `.sh` files in LF format; use Git Bash or WSL. Do not overwrite uncommitted changes while converting line endings. |

## Version 2.0.6 changes

Adds a separate Mock test after Practice in the eight-tab navigation. Its supplied paper uses a persistent 60-minute deadline, confirmed submission or expiry before marking, and a personal 80% benchmark. Results and filtered read-only review expose supplied correct answers and option rationales only after the attempt ends. Clean new attempts and the latest ten completed attempts are separate from Practice and topic completion.

The existing course still contains 1,041 topics and 1,279 Practice questions, with 1,298 examples and 34 practices. The 40 Mock test questions form a separate bank. Both website and standalone builds embed its JavaScript, CSS, and JSON; the existing mind-map engine and FreeMind content are unchanged.

One new browser key, `lalit-itil-mock-tests`, uses the unchanged localStorage/IndexedDB database. Optional `mockTests` in global progress backups preserves compatibility with older files; an absent field leaves mock history intact. No backend, database service, container, port, or proxy change is added. Matching test and screenshot evidence is recorded in [Development and tests](#development-and-tests).

## Historical version 2.0.5 changes

Adds the user-selected Guided study design as a separate Topic reader menu item between Mind map and Outline. A searchable real-topic navigator sits beside a wide article with section controls, complete learning material, original direct questions, and notes. The mobile layout makes the navigator collapsible so the text keeps its reading width. Light and dark themes remain available.

The reader shares the existing browser-local answers, bookmarks, notes, reviewed totals, and completion rules. Opening or reading content never invents completion. The map engine, full-window pop-up, pan/zoom/fit, node expansion, and complete node labels are retained. No course data, original archive, storage key, deployment service, port default, or proxy configuration is replaced.

Current downloads, sixteen actual screenshots, operator notes, and the verified release record are published together.

## Version 2.0.4 changes

The mind map now opens in a full-window dialog, leaving the study navigation outside the map area. Close and Escape return to the existing study layout. The same map canvas and topic reader move into the dialog instead of creating a second application or duplicate progress state.

Node labels are no longer restricted to two lines. Complete text wraps, long tokens split safely, and node height grows to fit. Branch spacing, connectors, viewport painting, and fit bounds use the new dimensions. A structural overview keeps full-course Fit responsive without discarding logical nodes; normal zoom restores full detail. Readable size returns to full-size text around the current selection; Fit remains the overview control.

All course material, topic IDs, browser-storage keys, FreeMind content, and existing-port deployment behaviour are retained. There is no new service or database. Current downloads, desktop/mobile screenshots, operator notes, and this change-management record accompany the release.

## Version 2.0.3 changes

Trainer replaces personal branding in the learner-facing header, title, avatar, footer, course disclaimer, mind-map root, and manifest. Documentation contacts and source attribution remain Lalit Nayyar. Existing download filenames, `lalit-itil-*` storage keys, saved progress, and archived originals are retained.

Topic completion now requires all direct questions to be submitted, or an explicit Complete topic reading-only finish. Wrong answers count as attempts, not mastery; opening, scrolling, or revealing content never completes a topic. Reviewed totals update immediately across home, sidebar, and chapter views. Continue to next unreviewed topic supports the next step, and course progress shows 0.1% precision.

Browser autosave uses localStorage with an IndexedDB mirror/fallback, visible save status, and a warning with export when both stores are unavailable. Global export/import works from every view. There is no server database, new infrastructure, account, or cross-device sync.

The deployment menu now defaults to keeping the existing port. The core recovers a valid existing atlas port when saved automatic/missing settings would otherwise allocate another one. App-scoped recreation releases the old binding and reuses the selected port after a successful build. Explicit auto remains available; unrelated port owners are not stopped. Confirmed clean-redeploy builds first and protects its replacement image.

The versioned change-management record, upgrade effects, first-upgrade compatibility instructions, test evidence, and refreshed gallery are published together with the source and current downloads.

## Version 2.0.2 changes

Fixes the reported public/automatic-port/no-cache installation when the local and remote Git commits are identical but the checkout contains local changes. The updater now skips that no-op pull, reports preserved local edits, and rebuilds the current source. Dirty checkouts still block actual pulls; their file paths are shown. Non-main and divergent update safeguards remain.

Guided local/public choices no longer save `DEPLOY_MODE=direct` before the Git update guard. Deployment mode is selected in memory and persisted after healthy startup. A failed actual update, build, or health wait keeps the existing settings. The standalone recovery helper and step-by-step VPS guide let an older blocked checkout obtain this fix without discarding local work.

## Version 2.0.1 changes

Host ports are configurable or Docker-allocated and remembered after healthy startup. The manager guides local, public, and existing-Traefik deployment, with review and cancellation. Traefik overlays remove app host publications and support your existing resolver and optional HTTP redirect. Status records site URLs, and menu 23 exports retained app logs to one private file.

This patch also fixes status reporting for untagged Docker images and normalizes legacy bracketed IPv6 settings for Compose's long-form `host_ip`. The study content, original archives, and version 2.0.0 learning features remain unchanged.

## Version 2.0.0 changes and limitations

Version 2.0.0 introduces the daily study home, editable goals, completed-session focus minutes, activity-based streak, resume topic, and saved-topic revision list. It adds the hosted manifest/service worker, offline cache, and browser-supported installation. Responsive navigation, light/dark theming, map viewport painting, and portable deployment tooling support desktop and phone study. The confirmed course content counts remain unchanged, and the original deliverables are preserved.

The atlas remains a personal, source-video-based learning resource. Question practice is original and unweighted, not an official mock exam. User data is local-only and can be lost if browser storage is cleared. Offline cache and installation depend on secure context and browser support. Focus timing depends on an open browser page. The VPS package requires an operator to deploy it; the owner-supplied test URL is listed above, and physical-device certification is not claimed.

## Source attribution and official references

The primary source is **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**: https://www.youtube.com/watch?v=aI6ce3dwimA. Source-video examples and self-checks are identified separately from added examples and original multiple-choice study questions. The atlas records corrections and qualifications rather than treating every piece of course advice as official guidance.

The separate Mock test is transcribed from the user-supplied question paper and answer sheet. It is not an official PeopleCert paper, a predictive score model, or a syllabus-weighted bank. Its 60-minute training setting and personal 80% benchmark describe this supplied study exercise. Question 18 preserves paired statements; Question 28's duplicate distractors and rationale inconsistency are disclosed in review.

Use these official resources for current certification information:

- [PeopleCert — ITIL Foundation (Version 5)](https://www.peoplecert.org/browse-certifications/it-governance-and-service-management/ITIL-1/itil-5-foundation-version-50-4154)
- [ITIL — Version 5 explained](https://www.itil.com/Itil-News-and-Announcements/itil-version-5-explained)
- [PeopleCert — ITIL frequently asked questions](https://www.peoplecert.org/help-and-support/faq-itil)

The application links further chapter-specific references. ITIL and PeopleCert names and marks belong to their respective owners. Source attribution is not a claim of affiliation or permission to redistribute third-party materials beyond applicable rights.

## Disclaimer

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**. This is a personal, independent study resource, not an official PeopleCert publication, course, or examination product. Added examples and original study questions are learning aids, not official exam questions. Coverage relates to the provided source video, not an assumed complete current official syllabus; no exam result is guaranteed. Source-video attribution: **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**, https://www.youtube.com/watch?v=aI6ce3dwimA. Check current official PeopleCert materials, syllabus, and exam rules before booking an examination.
