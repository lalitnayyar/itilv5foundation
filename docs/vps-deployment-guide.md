# Deploy Trainer — ITIL 5 Study Atlas on your VPS with Docker and existing Traefik

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**.

**Owner-supplied test URL:** http://76.13.187.193:32773/

**Current release:** 2.0.6. The learner-facing site name is Trainer; documentation contacts and source attribution remain Lalit Nayyar.

This is a direct HTTP test endpoint, not production HTTPS. Its live health and release have not been independently verified for v2.0.6. Manus has not deployed to your VPS or altered your VPS or existing proxy.

This guide uses the checkout shown in your error, `/root/itilv5foundation`, and your already running Docker Traefik HTTPS proxy. Replace example domains, container names, network names, and SSH addresses with your own values. Run the commands on your VPS.

## 1. Connect to your VPS

From your Mac Terminal or your usual SSH client:

```bash
ssh root@YOUR_VPS_IP
```

Use your existing SSH account if root SSH login is disabled. Do not change SSH policy for this application. If the checkout belongs to another account, use its actual path instead of `/root/itilv5foundation` throughout this guide.

## 2. Update safely and recover a historical blocked checkout if needed

The historical version 2.0.1 output showed identical local and remote commits, but the updater still attempted a pull and refused because files were dirty. Version **2.0.2** introduced the already-current skip and blocking-file diagnostics. The recovery instructions below are retained for older checkouts. The old log does not identify which file was dirty; an ignored `.env` alone does not make the checkout dirty.

First inspect the checkout without changing it:

```bash
cd /root/itilv5foundation
git status --short
git diff --summary
```

`git diff --summary` identifies permission-only changes, such as making a tracked Python file executable. Do not use `chmod +x scripts/*`: the Python files need not be executable when invoked with `python3`.

If the checkout is clean and the required tools are installed, update the existing deployment while keeping its saved mode and port:

```bash
cd /root/itilv5foundation
bash scripts/manage.sh update --no-cache
bash scripts/manage.sh status
bash scripts/manage.sh health
```

Do not add `--port auto` for an upgrade. A new host port changes the browser origin and makes saved progress appear absent. The existing `bash scripts/patch.sh --no-cache` wrapper is an optional pull-and-rebuild alternative.

If it is dirty and the old installer blocks the update, download the recovery helper **outside the repository**:

```bash
curl --fail --location --show-error \
  https://raw.githubusercontent.com/lalitnayyar/itilv5foundation/main/scripts/fix-install.sh \
  --output /tmp/itil-fix-install.sh

bash /tmp/itil-fix-install.sh --repo /root/itilv5foundation --check
```

Read the reported branch, commit difference, and file paths. Then explicitly apply the preservation-first repair:

```bash
bash /tmp/itil-fix-install.sh --repo /root/itilv5foundation --apply
```

For an actual update, `--apply` temporarily stashes tracked and untracked changes, fast-forwards the checkout, and reapplies the exact saved changes with their staging state. It retains the recovery stash and prints its private evidence location. Ignored `.env`, logs, and backups stay in place. It does not force-reset, clean the repository, or deploy Docker. If reapplication conflicts, stop and follow its recovery message; the saved stash is retained. Resolve conflicts before deploying.

Verify the source release:

```bash
cd /root/itilv5foundation
cat VERSION
bash scripts/manage.sh --help
```

`VERSION` should show `2.0.6` for this release. Do not run `git reset --hard`, `git clean -fd`, or delete the repository to solve this error.

**Fresh VPS checkout only:** if the directory does not already exist, clone instead of running the recovery procedure:

```bash
cd /root
git clone https://github.com/lalitnayyar/itilv5foundation.git
cd /root/itilv5foundation
```

## 3. Check the tools already on your VPS

```bash
bash --version
git --version
python3 --version
docker --version
docker compose version
docker info
docker compose up --help | grep -- --wait
```

The manager needs Bash and Python **3.9 or newer**. Docker needs Engine/Desktop access and a current Compose **v2** plugin with `--wait`, `--wait-timeout`, and support for the overlay's `!reset` tag. The Docker image builds the site itself. IndexedDB is in the learner's browser; deployment needs no SQLite server, Node.js runtime, npm, separate Docker database, persistent application volume, or new infrastructure. Node.js is a developer-test requirement for the mock engine unit tests, not a hosting dependency.

Your earlier log already reached Docker and Git successfully. Do not reinstall Docker or Traefik merely to fix the Git error. If a tool is missing or too old, follow its official instructions for your VPS distribution. Preserve the existing proxy configuration while upgrading.

## 4. Identify your existing Traefik container and shared network

List the running containers:

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Ports}}'
```

Set the actual name of your existing proxy container:

```bash
TRAEFIK_CONTAINER="YOUR_EXISTING_TRAEFIK_CONTAINER"
docker inspect --format '{{range $name, $settings := .NetworkSettings.Networks}}{{println $name}}{{end}}' "$TRAEFIK_CONTAINER"
docker network ls
```

Choose an **existing network attached to Traefik**, intended for connecting application backends. Use its actual Docker network name, including any Compose prefix. The atlas helper checks that the network exists; it does not attach or reconfigure your proxy.

Find the HTTPS/HTTP entrypoint and certificate-resolver names in your current Traefik configuration. If they were passed as container command arguments, this narrow read-only command may help:

```bash
docker inspect --format '{{range .Config.Cmd}}{{println .}}{{end}}' "$TRAEFIK_CONTAINER" |
  grep -Ei '^--(entrypoints\.[^.]+\.address=|certificatesresolvers\.[^.]+\.acme\.(httpchallenge\.entrypoint|tlschallenge|dnschallenge\.provider)=)'
```

If nothing appears, Traefik may use YAML/TOML configuration files or a different configuration mechanism. Read your existing configuration to find the names; do not invent new names or paste credentials into a support message. Common examples are `websecure`, `web`, and `letsencrypt`, but your proxy may use different names.

The existing Docker provider must be allowed to discover the atlas. Provider constraints can filter containers even when `traefik.enable=true` is set.

## 5. Prepare your domain and existing HTTPS access

Choose a hostname you control, for example `study.your-domain.com`. Add its DNS `A` record pointing to your VPS's public IPv4 address. Add an `AAAA` record only if that IPv6 address also reaches this VPS correctly.

Confirm DNS on the VPS:

```bash
STUDY_DOMAIN="study.your-domain.com"
getent ahosts "$STUDY_DOMAIN"
```

Your existing Traefik HTTPS entrypoint must be reachable from the internet. Check your existing cloud firewall and host routing for HTTPS, normally TCP **443**. HTTP redirection or an HTTP certificate challenge normally also needs the existing HTTP entrypoint, commonly TCP **80**. DNS challenges use your already configured provider and credentials.

Do not open a separate application port for Traefik mode. Do not launch a second Traefik, Caddy, or nginx proxy on ports already owned by your current proxy. The application will use its private container port **8080** on the shared network.

## 6. Configure HTTPS through the interactive manager

```bash
cd /root/itilv5foundation
bash scripts/manage.sh
```

Choose **24 — Traefik HTTPS setup/diagnostics**, then **1 — configure HTTPS**.

Answer the helper's prompts using your existing setup:

| Prompt | Your answer |
| --- | --- |
| Site domain | Your real study hostname, without `https://` or a path |
| Existing Docker network | The actual shared network from step 4 |
| HTTPS entrypoint | The existing HTTPS entrypoint name |
| Certificate resolver | An existing named resolver, or blank/`-` only when an existing matching default/wildcard certificate is available |
| Add HTTP-to-HTTPS redirect? | `yes` if you want the atlas HTTP route redirected |
| HTTP entrypoint, when asked | The existing HTTP entrypoint name |
| Final configuration review | Type **`save`** to confirm |

Every prompt supports cancellation/back navigation. A blank resolver does not create a certificate; your proxy must already have a matching certificate or applicable existing TLS policy.

The helper saves only the atlas's settings. It does not restart, replace, or remove your Traefik container, edit DNS, or change its certificate storage. An explicitly confirmed helper save remains if you later cancel deployment.

## 7. Build and deploy the atlas container

Back in the manager, select **5 — Install/deploy**.

1. At deployment mode, choose **4 — keep existing**. This retains the Traefik configuration you just saved. Alternatively, choosing **3 — Traefik HTTPS** runs the helper again.
2. For a fully fresh build, answer **`y`** to building without Docker cache; otherwise use `n` for a faster rebuild.
3. Answer **`y`** to fetching/pulling GitHub main. If your commit is already current, version 2.0.2 skips the pull and preserves local changes. An actual update still requires a clean checkout; use step 2 if necessary.
4. Review that the mode is **`traefik`**. There should be no request for an application host port.
5. Press **Enter** to deploy.

The script builds the image, recreates only the atlas application, and waits for its container health check. A healthy deployment prints the HTTPS site address. Keep the existing Traefik running.

For Traefik HTTPS, do **not** select **2 — public direct**. That is the separate unauthenticated HTTP host-port mode, not your existing HTTPS proxy integration.

## 8. Verify the running site and HTTPS

From another VPS shell, or after leaving the menu with `0`:

```bash
cd /root/itilv5foundation
bash scripts/manage.sh status
bash scripts/manage.sh traefik status
bash scripts/manage.sh health

STUDY_DOMAIN="study.your-domain.com"
curl --fail --show-error "https://$STUDY_DOMAIN/healthz"
curl --fail --show-error "https://$STUDY_DOMAIN/version.json"
```

`/healthz` should return `ok`; `/version.json` should identify the source release you installed. These HTTPS requests use normal hostname and certificate validation. Do not add `-k` to make a certificate error disappear.

If you enabled HTTP redirection:

```bash
curl --head --show-error "http://$STUDY_DOMAIN/"
```

Look for a redirect to the HTTPS hostname. Also open the HTTPS address in your desktop and phone browsers, test a topic and a practice question, and check the downloads.

Check that the app has no published host bindings:

```bash
atlas_id="$(docker ps --quiet \
  --filter label=com.docker.compose.project=itilv5foundation \
  --filter label=com.docker.compose.service=atlas)"
docker inspect --format '{{json .HostConfig.PortBindings}}' "$atlas_id"
```

Traefik mode should show no host-port bindings (`{}` or `null`). The app may still list exposed private port `8080/tcp`; that is not a published VPS port.

## 9. Export logs or diagnose a failed deployment

Use **menu 23 — Export all logs**, accept its timestamped default, then confirm. Or:

```bash
bash scripts/manage.sh logs-export
bash scripts/manage.sh traefik status
bash scripts/manage.sh status
```

The export contains retained atlas logs and safe status information in one private file. It excludes `.env` and unrelated application logs. Review it before sharing because request logs may contain client addresses and URLs.

| Failure | Check |
| --- | --- |
| Dirty checkout blocks an actual update | Run the recovery helper's check/apply procedure in step 2 |
| Unknown `!reset` tag or missing `--wait` | Update the Docker Compose v2 plugin without replacing Traefik |
| HTTP 404 from Traefik | Hostname, HTTPS entrypoint, Docker-provider discovery/constraints, and atlas labels |
| HTTP 502 from Traefik | Correct shared network and private backend port 8080 |
| Certificate or DNS error | Real DNS addresses, existing resolver/certificate policy, challenge routing, and firewall |
| Atlas is unhealthy | Application status and retained logs; correct the reported build/runtime error before retrying |

If there is no atlas container, do not run the inspect command with an empty ID. Read deployment output and status first. Do not use global Docker pruning or stop other applications to troubleshoot this atlas.

## 10. Future updates and browser progress

Before updating, use the application's global **Export progress** control to keep a private backup. Same-origin updates preserve progress, but this backup protects against accidental browser storage clearing.

Prefer these commands on the VPS from your existing checkout:

```bash
cd /root/itilv5foundation
bash scripts/manage.sh update --no-cache
bash scripts/manage.sh status
bash scripts/manage.sh health
SITE_URL="http://76.13.187.193:32773"
curl --fail --show-error "$SITE_URL/version.json"
```

This retains the saved deployment mode, binding, and port. The URL is the unchanged owner-supplied HTTP test origin; for Traefik, set `SITE_URL` to your actual saved HTTPS origin instead. Verify `/version.json` identifies 2.0.6. Do not request `--port auto` or use Git reset/clean during an upgrade. The existing `bash scripts/patch.sh --no-cache` wrapper is an optional pull-and-rebuild alternative. An actual pull uses fast-forward-only safety.

For the interactive route, run `bash scripts/manage.sh`, choose **6 — Update GitHub latest**, then **4 — keep existing** deployment mode/settings. Type **`keep`** at the port prompt, answer **`y`** to building without Docker cache, review the saved settings, and press **Enter** to confirm. Version 2.0.3 and later accept Enter at the port prompt to keep existing; older menus treated a blank port response as auto. Run status, health, and the version URL check afterward.

On a first upgrade from an older script, if the saved port is automatic/missing but status shows the atlas actually serving your supplied port **32773**, use `bash scripts/manage.sh update --no-cache --port 32773` for that first direct-mode update. Substitute the actual live atlas port if different. Traefik mode must not receive a port flag. Newly launched 2.0.3 and later scripts recover a valid existing atlas port when the saved port is automatic/missing.

### Port ownership and redeployment

Version 2.0.3 and later build the image before recreating only the atlas application. Compose releases the old atlas container's binding and reuses the selected existing port. Normal redeployment does not run a separate `down` or stop unrelated services. Explicit `auto` still requests a new allocation; no container or no published host port also permits automatic allocation. Invalid/ambiguous atlas mappings stop recovery. If another service owns the selected port, deployment fails instead of choosing a different port or killing that service.

Use `bash scripts/manage.sh status` to compare saved and live mappings. Inspect Docker port owners without changing them with `docker ps --format 'table {{.Names}}\t{{.Ports}}'`. Keep the saved binding and mode; if settings were lost, choose the correct binding explicitly. Configuration and remembered URLs are persisted only after healthy startup and a matching port. Confirmed clean-redeploy also builds first, then removes only this application's containers and eligible old images while retaining the replacement image.

Progress and notes autosave to localStorage with an IndexedDB browser-database mirror/fallback, not Docker. The visible save status warns and offers export if both stores are unavailable. Global Export progress and Import progress work from every view. Existing `lalit-itil-*` keys and download filenames are retained; a stable browser origin preserves existing progress. Export before changing the domain, protocol, port, browser, or device. There is no account or automatic cross-device sync. HTTPS does not provide authentication; use existing access restrictions if the site should be private.

Version 2.0.6 adds only `lalit-itil-mock-tests` in the unchanged browser storage/database path. Global progress backups gain optional `mockTests`; older backups without it remain compatible and leave mock history intact. Practice answers and topic completion are unaffected. Manager application snapshots include `src/mock-test.js`, `src/mock-test.css`, and `data/mock-exam.json`, but cannot capture browser-local mock attempts. Deployment and port behavior remain unchanged.

In 2.0.3, submitting every question directly attached to a topic records reviewed completion, including wrong attempts; it does not indicate mastery. Opening, scrolling, or revealing content never completes a topic. Complete topic in the header/bottom provides a manual reading-only finish, followed by Continue to next unreviewed topic. Reviewed totals update on home, sidebar, and chapter views while the topic stays open, with 0.1% course precision. The completed topic’s header undo control removes current completion without erasing historical daily activity. See the README's student guide for the full steps.

Historical version 2.0.3 passed 200 tests and all five Bash syntax checks. Chromium, Firefox, and WebKit passed nine progress scenarios each and responsive smoke suites; Chromium also passed offline reload. Port/deployment regressions use mocks and PTYs, not a new real-Docker or VPS test. The README records matching release evidence and separates older runtime tests.

### Optional direct-port testing instead of Traefik

For a localhost-only test:

```bash
bash scripts/manage.sh install --mode direct --bind 127.0.0.1 --port auto
bash scripts/manage.sh status
```

These commands are for a new test deployment, not an upgrade of the supplied test URL. For a deliberately public direct HTTP test, select **public direct** in the install wizard and choose automatic or manual port. Use the actual saved port with your VPS IP, not the printed loopback address on another device. Review the firewall and access controls. Return to Traefik by configuring it through menu 24 and reinstalling in that mode.

## References and disclaimer

Repository: https://github.com/lalitnayyar/itilv5foundation. The operator README and `scripts/manage.sh --help` describe the application-specific commands. Official Traefik Docker routing documentation: https://doc.traefik.io/traefik/reference/routing-configuration/other-providers/docker/.

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**. The atlas is a personal, independent study resource, not an official PeopleCert publication or examination product. This guide prepares your deployment; it is not evidence of a deployment or public certificate issuance on your VPS.

## Historical version 2.0.4 map verification

After the safe manager update, open **Mind map → Open large mind map**. Check that the dialog fills the window, select **Readable size**, and inspect a long node label. Close the topic reader for more canvas space. Close the pop-up or press Escape to return to the existing study page. Check progress without clearing site data.

This is a static UI enhancement; Docker services, volumes, port defaults, and proxy settings are unchanged. The current release verification is recorded in [the README](../readme.md#development-and-tests). No owner VPS deployment is claimed.

Historical version 2.0.4 passed 201 core tests and all five Bash syntax checks. Chromium, Firefox, and WebKit each passed 10 map scenarios, nine progress scenarios, and responsive smoke checks. Chromium offline reload passed. All twelve screenshots were refreshed from the matching build. The tests used Linux browser engines and mocked deployment commands, not a new owner-VPS or real-Docker deployment.

## Historical version 2.0.5 Guided study verification

Use the normal `bash scripts/manage.sh update --no-cache` upgrade; retain the saved port and deployment settings. Check `/version.json` for **2.0.5**, then open **Topic reader** between Mind map and Outline. Select a topic, inspect the full text, original questions, and notes, and check shared completion. Confirm the existing Mind map and large pop-up still work unchanged.

The application remains static in the same Docker service. There is no new database, volume, port, or proxy change. Current results and sixteen actual screenshots are in [the README](../readme.md#development-and-tests). No owner-VPS deployment is claimed.

The finished version 2.0.5 passed **202 core tests** and all five Bash syntax checks. Each Linux browser engine passed **12 reader scenarios**, 10 map scenarios, nine progress scenarios, and responsive smoke checks. Chromium offline reload passed. Sixteen actual screenshots were refreshed; the map engine remains byte-identical to 2.0.4. No new owner-VPS or real-Docker deployment is claimed.

## Version 2.0.6 Mock test verification

Use the normal upgrade commands in section 10 and check `/version.json` for **2.0.6**. The eight tabs are Study home, Mind map, Topic reader, Outline, Practice, Mock test, Acronyms, Coverage (`home, map, reader, outline, practice, mock, glossary, coverage`). Check that existing Practice answers and topic completion are retained.

Open Mock test after Practice. Start the supplied 40-question paper and check its four-option navigation, flags, Previous/Next, and Clear answer controls. No correctness or rationale should appear during the attempt. Its 60-minute training deadline continues away from the tab and across reload; an expired attempt submits on return. Submission requires confirmation unless the timer expires.

After submission, inspect score, correct/wrong/skipped counts, time, and pass/fail against the personal 80% target (32/40). There are no negative marks; unanswered questions earn zero. Open read-only review, compare selected and supplied correct answers, inspect option rationales, and try the review filters. A new attempt starts clean; the latest ten completed attempts remain in history.

The bank is the user-supplied paper and answer sheet, not an official, predictive, or syllabus-weighted exam. The timer is a training setting, not an official exam guarantee. The 80% target is separate from the course's existing 65% official-reference note. Question 18 preserves paired statements; Question 28's duplicate distractors and rationale inconsistency are flagged in review.

Mock JavaScript, CSS, and the bank are embedded in both website and standalone builds. The existing mind-map engine, FreeMind content, and course counts are unchanged. No backend, new database, service, or proxy change is required. The final build passed 257 core tests and all five browser suites in Chromium, Firefox, and WebKit. All 21 actual screenshots were refreshed; matching evidence is in [the README](../readme.md#development-and-tests). No owner-VPS deployment is claimed.
