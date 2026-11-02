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
keys** without enabling write access. After GitHub access is verified, clone the
reviewed deployment branch:

```bash
sudo -u teamsheet -H ssh -T git@github.com
sudo -u teamsheet -H git clone --branch feat/gcp-deployment --single-branch \
  git@github.com:ArceusOmkar7/Teamsheet.git /opt/teamsheet
```

Verify GitHub's host-key fingerprint against its official documentation before
accepting the first SSH connection. The repository ignores `data/`, so copy the
required data directory separately for the first deployment. Do not copy the
local `.venv`, `frontend/node_modules`, caches, logs, or Git worktrees.

The current local checkout is about 5.3 GB, of which about 4.0 GB is the CUDA
development virtual environment and about 1.1 GB is data. A fresh CPU-only
environment is intentionally created on the VM.

## 2. Install the Python runtime

Create the virtual environment as the service user. Install the CPU-only
PyTorch wheel before the project so pip does not pull CUDA runtime packages:

```bash
sudo -u teamsheet python3 -m venv /opt/teamsheet/.venv
sudo -u teamsheet /opt/teamsheet/.venv/bin/pip install --upgrade pip
sudo -u teamsheet /opt/teamsheet/.venv/bin/pip install \
  --index-url https://download.pytorch.org/whl/cpu "torch>=2.13.0"
sudo -u teamsheet /opt/teamsheet/.venv/bin/pip install -e /opt/teamsheet
```

PyTorch remains required: the production match outcome uses the score-matrix
model, but player projections and the legacy match-model fallback still load
PyTorch artifacts.

## 3. Build the frontend

The VM needs Node only while building. Install a Node release supported by
Vite, then run:

```bash
cd /opt/teamsheet/frontend
sudo -u teamsheet npm ci
sudo -u teamsheet npm run build
sudo -u teamsheet rm -rf node_modules
```

The frontend already calls `/api` on the same origin, so it requires no
production URL substitution.

## 4. Install the services

```bash
sudo install -d -m 0755 /etc/teamsheet
sudo install -m 0644 deploy/gcp/teamsheet.env.example /etc/teamsheet/teamsheet.env
sudo install -m 0644 deploy/gcp/teamsheet-api.service /etc/systemd/system/
sudo install -m 0644 deploy/gcp/teamsheet-refresh.service /etc/systemd/system/
sudo install -m 0644 deploy/gcp/teamsheet-refresh.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now teamsheet-api.service
sudo systemctl enable --now teamsheet-refresh.timer
```

The API binds only to `127.0.0.1:8000`. It loads the existing data immediately
and does not run ingestion during startup. At 09:05 IST the timer runs
`python run.py --ingest-only`; after a successful refresh (including source-gap
warnings that `run.py` accepts), systemd restarts the API so it reloads the new
data and model state. A failed refresh leaves the already-running API on its
previously loaded state for investigation.

Inspect operations with:

```bash
systemctl status teamsheet-api.service teamsheet-refresh.timer
journalctl -u teamsheet-api.service -u teamsheet-refresh.service --since today
curl --fail http://127.0.0.1:8000/api/health
```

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
sudo ln -s /etc/nginx/sites-available/teamsheet /etc/nginx/sites-enabled/teamsheet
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
