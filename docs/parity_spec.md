# PFMP Deploy Python — Feature Parity Specification

This document tracks the implementation status of features from the original Java-based `dell-pfmp-deploy-v2.1.1` wizard.

## Source of truth

- Original tool: `PFMP/dell-pfmp-deploy-v2.1.1/help.pdf`
- Version targeted: v2.1.1 / help Rev 2.1.0

## Status legend

- **Done** — implemented and tested
- **Partial** — skeleton or placeholder present
- **TODO** — not yet implemented

## Workflow

| Feature | Status | Notes |
|---|---|---|
| Step 0 — Select Environment | Done | VMware, KVM, Nutanix AHV, OpenShift, Demo |
| Step 1 — EPS Project ID | Done | Global EPS/Domain/DNS/NTP settings |
| Step 2 — Installer VM | Done | VM config, image path, root password, password check |
| Step 3 — MVMs | Done | Three MVMs with management/data1/data2 IPs |
| Step 4 — PFMP | Done | Production FQDN, 5-contiguous-IP validation |
| Step 5 — Additional VMs | Done | Jump/SCG/Policy (all); CloudLink (KVM only) |
| Configure vs Deploy mode | Partial | Step locking and Unlock All Steps implemented |
| Save Configuration | Done | Unified and per-step save files |
| Load Configuration | Done | `POST /api/load` |
| QuickDeploy | Done | `POST /api/quickdeploy` with password placeholders |
| Stage EPS | Partial | Skeleton; requires SSH/file copy to installer VM |
| Clear All Jobs | Done | `POST /api/jobs/clear` |
| Remove KVM Configuration | TODO | `POST /api/remove-kvm-config` not yet added |
| Unlock All Steps | Done | `POST /api/unlock` |

## Pre-checks & validation

| Feature | Status | Notes |
|---|---|---|
| Five-contiguous-IP rule | Done | For PFMP management/data ranges |
| Duplicate IP/name detection | Done | Across installer, MVMs, additional VMs |
| Space threshold warnings | Partial | Warns for KVM; real checks require provider connectivity |
| DNS/NTP verification toggle | Done | `dns_ntp_verification_enabled` setting |
| SLES password policy | Done | Length, complexity, dictionary, username/hostname check |

## Hypervisors

| Provider | Status | Notes |
|---|---|---|
| VMware vSphere | Partial | Connection skeleton; OVA deployment not live |
| KVM / PowerFlex Management Cluster | Partial | Bond/bridge/CRM/chrony skeletons |
| Nutanix AHV | Partial | Prism Central skeleton |
| OpenShift Virtualization | Partial | KubeVirt skeleton |
| Demo provider | Done | Simulates all deploy steps for testing |

## Installer driver

| Feature | Status | Notes |
|---|---|---|
| SSH connection to installer VM | Done | `paramiko` based `PFMPInstallerDriver` |
| Command execution | Done | `run_command` method |
| Run PFMP installer | Partial | Skeleton; real commands are release-specific |
| Image transfer | Partial | `ImageTransfer` validates source; copy is a placeholder |

## Web UI

| Feature | Status | Notes |
|---|---|---|
| React + Vite frontend | Done | Built into `web/dist` and served by Flask |
| Stepper wizard | Done | Steps 0–6 |
| Job monitor | Done | Live polling on `/api/jobs` |
| Log viewer | Done | Streams `/api/logs` |
| Password show/hide | TODO | Currently only type="password" |
| SLES dictionary check | Done | Check Password button |
| Save/Load/QuickDeploy UI | Partial | Save via API; load UI not yet in React |

## Packaging & testing

| Feature | Status | Notes |
|---|---|---|
| `pyproject.toml` | Done | Dependencies, build config, test config |
| Unit tests | Done | Models, validation, pre-checks, password policy |
| Integration tests | Done | Flask test client |
| E2E tests | TODO | Playwright tests not yet written |
| Windows/Linux launchers | Done | `run-WIN.bat` and `run-LINUX.sh` |

## Out of scope

- Bundling Dell OVA/qcow2 images
- Reimplementing the PowerFlex/Kubernetes installer internals
- Post-login PFMP configuration

## Help.pdf source extract

A machine-extracted copy of `dell-pfmp-deploy-v2.1.1/help.pdf` (Rev 2.1.0) is
kept in `docs/help_extracted.txt` for reference while building parity. Field
names, step ordering, and validation rules are cross-checked against this
extract.
