# TeamSheet on Google Compute Engine

This deployment runs TeamSheet on one Spot VM behind Cloudflare. The API and
frontend are served separately; `run.py` remains the local development entry
point and is used on the VM only for its `--ingest-only` refresh mode.

## VM configuration

- GCP project: `portfolio-hosting-stuff`
- Region: Delhi (`asia-south2`)
- Machine: Spot `n2-standard-2` (2 vCPU, 8 GiB RAM)
- Termination action: Stop
- Boot disk: 30 GiB standard persistent disk
- Network: one static external IPv4 address
- Instance schedule: start 08:45 and stop 00:45, daily, `Asia/Kolkata`

The Compute Engine schedule can run up to 15 minutes late. The application is
therefore expected to be available at about 09:00 and stop by about 01:00 IST.

## 1. Prepare the VM

Use Ubuntu 24.04 LTS. Create a non-login service account and install the small
set of host packages:

```bash
sudo apt update
sudo apt install -y git nginx python3-venv python3-pip
sudo adduser --system --group --home /var/lib/teamsheet teamsheet
sudo install -d -o teamsheet -g teamsheet -m 0755 /opt/teamsheet
```

For a private GitHub repository, give the VM its own read-only deploy key. Keep
the key in the service account's separate home directory so it can never appear
as an untracked file inside the application repository:

```bash
sudo install -d -o teamsheet -g teamsheet -m 0700 /var/lib/teamsheet/.ssh
sudo -u teamsheet -H ssh-keygen -t ed25519 -C "teamsheet-gcp-deploy" \
  -f /var/lib/teamsheet/.ssh/id_ed25519 -N ""
sudo cat /var/lib/teamsheet/.ssh/id_ed25519.pub
```

Add the printed public key under the GitHub repository's **Settings > Deploy
keys** without enabling write access. After GitHub access is verified, clone
the repository:

```bash
sudo -u teamsheet -H ssh -T git@github.com
sudo -u teamsheet -H git clone \
  git@github.com:ArceusOmkar7/Teamsheet.git /opt/teamsheet
```

Verify GitHub's host-key fingerprint against its official documentation before
accepting the first SSH connection. The repository ignores `data/`, so copy the
required data directory separately for the first deployment. Do not copy the
local `.venv`, `frontend/node_modules`, caches, logs, or Git worktrees.

The current local checkout is about 5.3 GB, of which about 4.0 GB is the CUDA
development virtual environment and about 1.1 GB is data. A fresh CPU-only
environment is intentionally created on the VM.

## 2. Install the build tools

Each release builds its own CPU-only Python environment and frontend, so the VM
needs `uv` and a Node release supported by Vite (20.19+ or 22.12+), both
visible to the service account:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin sh
sudo -u teamsheet env PATH=/usr/local/bin:/usr/bin:/bin sh -c 'uv --version; node --version; npm --version'
```

If Node is missing there (for example, it was installed through nvm for another
user), install it system-wide before continuing.

PyTorch remains required: the production match outcome uses the score-matrix
model, but player projections and the legacy match-model fallback still load
PyTorch artifacts.

## 3. Install the services and the first release

The `production` branch must exist first; CI creates it on the first green
`main` build. These steps also move an older in-place install to releases: the
running API is untouched until `deploy.sh` restarts it.

```bash
cd /opt/teamsheet
sudo -u teamsheet -H git fetch origin +refs/heads/production:refs/remotes/origin/production
sudo -u teamsheet -H git checkout --detach origin/production

sudo install -d -m 0755 /etc/teamsheet
[ -e /etc/teamsheet/teamsheet.env ] || \
  sudo install -m 0644 deploy/gcp/teamsheet.env.example /etc/teamsheet/teamsheet.env
sudo install -m 0644 deploy/gcp/teamsheet-*.service deploy/gcp/teamsheet-*.timer /etc/systemd/system/
sudo install -m 0440 deploy/gcp/teamsheet-deploy.sudoers /etc/sudoers.d/teamsheet-deploy
sudo systemctl daemon-reload

sudo -u teamsheet -H env PATH=/usr/local/bin:/usr/bin:/bin deploy/gcp/deploy.sh
sudo systemctl enable teamsheet-api.service
sudo systemctl enable --now teamsheet-refresh.timer teamsheet-deploy.timer
```

On an existing install, also reinstall the Nginx file from section 5 and reload
Nginx, because the site root moved to `/opt/teamsheet/current/frontend/dist`.
After that the old `/opt/teamsheet/.venv` can be deleted.

The API binds only to `127.0.0.1:8000`. It loads the existing data immediately
and does not run ingestion during startup. At 09:05 IST the timer runs
`python run.py --ingest-only`; after a successful refresh (including source-gap
warnings that `run.py` accepts), systemd restarts the API so it reloads the new
data and model state. A failed refresh leaves the already-running API on its
previously loaded state for investigation.

Inspect operations with:

```bash
systemctl status teamsheet-api.service teamsheet-refresh.timer teamsheet-deploy.timer
journalctl -u teamsheet-api.service -u teamsheet-refresh.service -u teamsheet-deploy.service --since today
curl --fail http://127.0.0.1:8000/api/health
```

## 4. How releases work

1. `.github/workflows/ci.yml` tests every pull request and every push to `main`.
2. When `main` is green, it fast-forwards the `production` branch. GitHub holds
   no VM or Google Cloud credentials.
3. `teamsheet-deploy.timer` checks `production` every two minutes. `deploy.sh`
   builds the commit under `/opt/teamsheet/releases/<commit>`, switches the
   `/opt/teamsheet/current` symlink and restarts the API.
4. If `/api/health` does not recover within five minutes, it switches back and
   ignores that commit until a newer one arrives.

A release made while the VM is off is deployed on the next boot. The API is
briefly unavailable while it restarts. `/version.txt` shows the live commit.

- **Undo a release:** revert the commit on `main`.
- **Retry a commit that failed its health check:** delete
  `/opt/teamsheet/releases/failed`.
- **Changes to files under `/etc`** (systemd units, Nginx, sudoers) are not
  deployed automatically; reinstall them by hand.
- CI has no `data/`, so tests that read it are skipped there. Run `pytest`
  locally before merging model or data changes.

## 5. Configure Cloudflare and Nginx

1. Reserve the VM's external IPv4 address.
2. Add a proxied Cloudflare `A` record named `teamsheet` for
   `teamsheet.omkarmahindrakar.tech`.
3. Create a Cloudflare Origin Certificate for
   `teamsheet.omkarmahindrakar.tech`.
4. Save the certificate and private key as:
   - `/etc/ssl/cloudflare/teamsheet-origin.pem`
   - `/etc/ssl/cloudflare/teamsheet-origin.key`
5. Set Cloudflare SSL/TLS mode to **Full (strict)**.

Install and verify the origin configuration:

```bash
sudo install -d -m 0700 /etc/ssl/cloudflare
sudo install -m 0644 deploy/gcp/nginx-teamsheet.conf /etc/nginx/sites-available/teamsheet
sudo ln -sf /etc/nginx/sites-available/teamsheet /etc/nginx/sites-enabled/teamsheet
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Never commit the Cloudflare certificate private key. Allow inbound TCP 80 and
443 to Nginx. Keep port 8000 private. Use OS Login or SSH keys; disable password
SSH access.

## 6. Verify before relying on it

```bash
curl --fail https://teamsheet.omkarmahindrakar.tech/api/health
sudo systemctl start teamsheet-refresh.service
df -h /
```

Then test a manual VM stop/start. The persistent disk must retain the data, the
API must start automatically, the frontend must load through Cloudflare, and
the health endpoint must report an initialized predictor. Review actual billing
and disk use after the first week before adding another application.
