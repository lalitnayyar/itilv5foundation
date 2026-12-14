# Deploy ITIL 5 Study Atlas on your VPS with Docker and existing Traefik

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**.

**Owner-supplied test URL:** http://76.13.187.193:32773/

This is a direct HTTP test endpoint, not production HTTPS. Manus has not verified this endpoint, deployed to your VPS, or altered your VPS or existing proxy.

This guide uses the checkout shown in your error, `/root/itilv5foundation`, and your already running Docker Traefik HTTPS proxy. Replace example domains, container names, network names, and SSH addresses with your own values. Run the commands on your VPS.

## 1. Connect to your VPS

From your Mac Terminal or your usual SSH client:

```bash
ssh root@YOUR_VPS_IP
```

Use your existing SSH account if root SSH login is disabled. Do not change SSH policy for this application. If the checkout belongs to another account, use its actual path instead of `/root/itilv5foundation` throughout this guide.

## 2. Update the existing blocked checkout safely

Your original output showed identical local and remote commits, but version 2.0.1 still attempted a pull and refused because files were dirty. Version **2.0.2** skips a needless pull when the commits match. It also prints the paths blocking an actual update. The old log does not identify which file was dirty; an ignored `.env` alone does not make the checkout dirty.

First inspect the checkout without changing it:

```bash
cd /root/itilv5foundation
git status --short
git diff --summary
```

`git diff --summary` identifies permission-only changes, such as making a tracked Python file executable. Do not use `chmod +x scripts/*`: the Python files need not be executable when invoked with `python3`.

If the checkout is clean, update normally:

```bash
git pull --ff-only origin main
```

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

`VERSION` should show `2.0.2` or a later release. Do not run `git reset --hard`, `git clean -fd`, or delete the repository to solve this error.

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

The manager needs Bash and Python **3.9 or newer**. Docker needs Engine/Desktop access and a current Compose **v2** plugin with `--wait`, `--wait-timeout`, and support for the overlay's `!reset` tag. The Docker image builds the site itself; Node.js, npm, a database, and host Python packages are not required.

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

Run `bash scripts/manage.sh`, choose **6 — Update GitHub latest**, keep the existing Traefik mode, choose the cache option, review, and confirm. An actual pull uses fast-forward-only safety. Inspect `/version.json` after the update.

Progress and notes are stored in each browser, not in Docker. Export progress from the app before changing the domain, protocol, port, or browser, and import it at the new address. HTTPS does not provide authentication; use your existing access restrictions if the study site should be private.

### Optional direct-port testing instead of Traefik

For a localhost-only test:

```bash
bash scripts/manage.sh install --mode direct --bind 127.0.0.1 --port auto
bash scripts/manage.sh status
```

For a deliberately public direct HTTP test, select **public direct** in the install wizard and choose automatic or manual port. Use the actual saved port with your VPS IP, not the printed loopback address on another device. Review the firewall and access controls. Return to Traefik by configuring it through menu 24 and reinstalling in that mode.

## References and disclaimer

Repository: https://github.com/lalitnayyar/itilv5foundation. The operator README and `scripts/manage.sh --help` describe the application-specific commands. Official Traefik Docker routing documentation: https://doc.traefik.io/traefik/reference/routing-configuration/other-providers/docker/.

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**. The atlas is a personal, independent study resource, not an official PeopleCert publication or examination product. This guide prepares your deployment; it is not evidence of a deployment or public certificate issuance on your VPS.
