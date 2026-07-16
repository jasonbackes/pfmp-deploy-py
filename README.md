# PFMP Deploy (Python)

Python recreation of the Dell PowerFlex Management Platform (PFMP) Deployment Wizard.

## Quick start

```powershell
# Windows
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python run-WIN.bat

# Linux
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
./run-LINUX.sh
```

Open `http://127.0.0.1:5000` in a browser.

## Building the React frontend

```powershell
# Windows
cd web
npm install
npm run build
cd ..

# Linux
cd web
npm install
npm run build
cd ..
```

The Flask backend serves the contents of `web/dist`.

## Features

- Web-based wizard matching the Java PFMP Deployment Wizard (`dell-pfmp-deploy-v2.1.1`)
- Steps: Environment → EPS Project ID → Installer VM → MVMs → PFMP → Additional VMs
- Hypervisor support: VMware vSphere, Nutanix AHV, KVM/OpenShift Virtualization
- Save/Load configuration, QuickDeploy, Stage EPS, Cleanup, Unlock All Steps
- Async job monitor + log viewer
- Pre-checks, password policy check, image transfer, and PFMP installer SSH driver
- Shared framework-agnostic `core` engine powering both the web app and the `pfmp-deploy` CLI

## Command-line interface

Every major automation can be run with a single command via the `pfmp-deploy`
CLI (installed as a console script, or run with `python -m pfmp_deploy.cli`).
Each command returns a non-zero exit code on failure, so it is CI-friendly.

```powershell
# Validate / pre-check a saved configuration
pfmp-deploy validate  --config save_files/deployConfiguration.json
pfmp-deploy precheck   --config save_files/deployConfiguration.json

# Deploy a single step, or the full stack, injecting secrets at call time
pfmp-deploy deploy installer  --config cfg.json --password installer.root_password=Secret1!
pfmp-deploy deploy mvms        --config cfg.json
pfmp-deploy deploy pfmp        --config cfg.json
pfmp-deploy deploy additional  --config cfg.json --vm-type jump_server
pfmp-deploy deploy all         --config cfg.json --password installer.root_password=Secret1!

# Other automations
pfmp-deploy transfer-image     --config cfg.json
pfmp-deploy stage-eps          --config cfg.json --eps-path eps.json
pfmp-deploy run-installer      --config cfg.json --password installer.root_password=Secret1!
pfmp-deploy remove-kvm-config  --config cfg.json --env kvm
pfmp-deploy save               --config cfg.json
pfmp-deploy password-check     --password 'MyPassw0rd!' --username installer

# Launch the web wizard
pfmp-deploy serve --host 0.0.0.0 --port 5000
```

Common flags:

- **`--config/-c`** — path to a deployment configuration JSON.
- **`--env`** — override the environment (`vmware`, `kvm`, `nutanix`, `openshift`, `demo`).
- **`--password KEY=VALUE`** — inject a secret by dotted path (repeatable), e.g. `installer.root_password=...` or `mvms.0.root_password=...`. Saved configs scrub secrets, so pass them here at run time.
- **`--set KEY=VALUE`** — override any field by dotted path (repeatable), e.g. `hypervisor.host=vc.example.com`.

## API endpoints

- `POST /api/config` — set current deployment configuration
- `POST /api/validate` — validate configuration
- `POST /api/precheck` — run full pre-check suite
- `POST /api/password-check` — check password against SLES policy
- `POST /api/steps/{step}/deploy` — start a deploy job for a step
- `POST /api/transfer-installer-image` — validate installer image
- `POST /api/eps-stage` — stage EPS file on installer VM
- `POST /api/run-installer` — run PFMP installer via SSH
- `POST /api/save`, `POST /api/load`, `POST /api/quickdeploy` — save/load/QuickDeploy
- `GET /api/jobs`, `GET /api/jobs/{id}/logs`, `GET /api/logs` — job monitoring and logs

## Project layout

- `pfmp_deploy/core/` — models, orchestrator, jobs, pre-checks, save/load, password policy
- `pfmp_deploy/providers/` — hypervisor provider implementations and image transfer
- `pfmp_deploy/installer/` — PFMP installer SSH driver
- `pfmp_deploy/web/` — Flask backend and WebSocket events
- `web/` — React frontend
- `tests/` — unit, integration, and E2E tests
- `logs/` — `pfmp_deploy.log`
- `save_files/` — per-step and unified deployment configurations
