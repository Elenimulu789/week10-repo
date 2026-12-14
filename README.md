# Fieldstock · Week 10 Strangler Fig Modernization

Fieldstock is a retail inventory modernization prototype. Customers use a single gateway on port 8080. Users and orders stay in the simulated monolith. The inventory read route moves to a separate service while its public URL and core response fields stay stable.

```mermaid
flowchart TD
  C["Browser or API client"] --> G["Gateway on port 8080"]
  G -->|"Users and orders, plus inventory before cutover"| L["Legacy monolith"]
  G -->|"Inventory after cutover"| M["Modern inventory service"]
  L --> LS["Legacy stock fixture"]
  M --> MS["Independent inventory snapshot"]
```

## Modernization roadmap

| Phase | Work | Evidence needed to proceed |
|---|---|---|
| Assess | Map users, orders, inventory, database writes and session dependencies. Capture baseline errors and latency. | Known consumers, traffic profile and recovery objectives. |
| Introduce the proxy | Move the existing hostname and TLS termination to the gateway. Send all three routes to legacy. | Contract tests and telemetry show existing requests behave as expected. |
| Extract inventory reads | Create a service-owned store. Take an initial snapshot and apply CDC from the legacy writer. Start with shadow reads. | Compare keys, stock counts and updates across both stores. Monitor replication lag, drift and read latency. |
| Cut over | Gradually increase modern read traffic. The prototype uses an atomic local route switch. Keep the legacy writer authoritative during the read cutover. | Approve a threshold for replication lag and errors. Revert the read route if it exceeds that threshold. |
| Transfer ownership | Fence legacy inventory writes, drain CDC through a recorded offset, reconcile stock, then enable modern writes. Rollback after this point requires re-syncing new writes or a forward fix. | One authorized writer, reconciliation evidence, and a tested recovery plan. |
| Retire legacy code | Remove legacy inventory routes and tables only after consumers have migrated and a retention window has passed. Users and orders stay until their own migrations. | No remaining dependency, successful backups and signed-off recovery steps. |

Session handling is outside the read-only demo. In production, validate tokens at ingress or use a temporary common session store with stable cookie scopes. Keep authorization and tenant isolation identical during cutover.

## Tool evaluation

| Tool | Use in this plan | Limits |
|---|---|---|
| AWS DMS | Full load plus CDC to a supported staging target. Check lag and validate rows before redirecting reads. | Log prerequisites vary by source. CDC is asynchronous. An adapter or transformation may be required to project legacy records into the new schema. |
| AWS Application Migration Service (MGN) | Optional server rehost if an on-premises shutdown requires moving the monolith first. | Copies supported block storage. Domain boundaries and business logic extraction still require engineering. |
| Docker Compose | Reproduce the three-service topology locally. The gateway is the only published host port. | A local topology does not demonstrate production availability or deployment redundancy. |

Primary sources: [AWS DMS CDC](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html), [AWS MGN](https://docs.aws.amazon.com/prescriptive-guidance/latest/migration-database-rehost-tools/mgn.html), [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/).

## Start and demonstrate on Windows

Start Docker Desktop. Extract the project and open PowerShell in the folder containing `compose.yaml`. Launch:

```powershell
docker compose up --build -d
docker compose ps
```

Open [http://localhost:8080](http://localhost:8080). Click **Run all probes**. Fresh gateway containers start in legacy mode.

```powershell
curl.exe -i http://localhost:8080/api/users
curl.exe -i http://localhost:8080/api/inventory
docker compose exec gateway python cutover.py modern
curl.exe -i http://localhost:8080/api/inventory
curl.exe -i http://localhost:8080/api/orders
```

Before cutover, all three return `X-Served-By: legacy`. After cutover, the same inventory URL returns `X-Served-By: modern`, `schema: inventory-v2`, and a snapshot version. Users and orders remain on legacy. Inventory `items[].sku` and `items[].available` remain stable. The gateway stays running throughout the switch.

```powershell
docker compose stop legacy
curl.exe -i http://localhost:8080/api/users
curl.exe -i http://localhost:8080/api/inventory
docker compose start legacy
docker compose exec gateway python cutover.py legacy
docker compose down
```

Expected while legacy is stopped: users and orders return 502 with a JSON error. Inventory remains 200. The active inventory policy stays in the gateway container across a normal restart and resets to legacy after container recreation. The gateway uses a one-second upstream socket timeout. The prototype has read-only, separately seeded JSON fixtures and no automatic fallback to potentially stale inventory. Production adds live data sync, observability, shared state management and resilient ingress.

## QA and disclosure

- [QA evidence and recording checklist](docs/qa.md)
- [AI prompt appendix and audit](docs/ai-audit.md)
- [LMS submission template](docs/submission.md)

For independent QA, run `python tests/qa.py` with Python 3.12. For the browser checks, install Playwright and Chromium and run `python tests/qa.py --browser`. These tests launch three Python processes using separate local ports and exercise the same application code used in the containers.
