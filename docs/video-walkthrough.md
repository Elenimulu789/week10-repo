# Fieldstock video walkthrough

Aim for 6:15–6:30. Record your screen and webcam together. Open the README diagram, the Fieldstock dashboard at http://localhost:8080, and PowerShell in the repository folder.

## Before recording

Start Docker Desktop, then run:

```powershell
docker compose up --build -d
docker compose ps
docker compose exec gateway python cutover.py legacy
```

Open the dashboard and check that **Run all probes** shows three legacy responses. If you rehearse the outage, restore the legacy container and reset the inventory route before recording.

## 0:00–1:30 | Roadmap and AI audit

**Show:** README architecture diagram, then the draft review in the AI audit.

**Say:** “Fieldstock simulates an on-premises retail monolith with users, orders, and inventory in one application. I put a gateway in front of it first, so clients can keep calling the same host and paths. Then I extract inventory reads while users and orders stay in the monolith. I chose reads first because they let me validate the new service before changing who writes stock.

“The AI draft gave me two separate inventory fixtures. That was enough to test routing and failure isolation, but it left a gap for production. Stock can keep changing in the old database after we take a snapshot. The migration plan now calls for a full load and change data capture, or CDC, into the new read store. I’d compare stock counts and watch replication lag before moving traffic. The legacy system stays the only writer through this first cutover. Docker Compose runs the three processes for this demo. AWS DMS is the tool I evaluated for the production data replication step.”

## 1:30–3:15 | Route inventory through the same URL

**Show:** Click **Run all probes**. Point out that all three routes show HTTP 200 from legacy. Then run:

```powershell
curl.exe -i http://localhost:8080/api/inventory
docker compose exec gateway python cutover.py modern
curl.exe -i http://localhost:8080/api/inventory
```

Click **Run all probes** again. Point out the remaining legacy rows and the modern inventory row. Click **Probe inventory** to show the response body.

**Say:** “Before the switch, inventory comes back from the monolith. I’m changing the gateway’s inventory routing rule while it’s running. This is the exact same request on the same port. The response still returns HTTP 200 and the same SKU and availability fields. The `X-Served-By` header now says modern, and the body identifies the inventory v2 schema and snapshot version. Users and orders still come from the legacy service. The dashboard also shows the measured latency for each probe.”

## 3:15–5:15 | Browser QA and fault isolation

**Show:** Open DevTools Network, filter for `/api/`, and run all probes again. Select inventory and show the URL, status, and response header. Briefly toggle phone emulation and check Console before the fault drill. Then run this in PowerShell on camera:

```powershell
docker compose stop legacy
docker compose ps
curl.exe -i http://localhost:8080/api/users
curl.exe -i http://localhost:8080/api/inventory
```

Run all probes again. Show users and orders at 502, and inventory at 200. Probe inventory again if time permits.

**Say:** “In Network, all three requests go to localhost on port 8080. The dashboard still fits the phone viewport, and there are no uncaught JavaScript errors in the normal run. Now I’m stopping the legacy container. The users request fails with a JSON 502 from the gateway, and orders fails the same way. Inventory still returns 200 from the modern service. It can serve its own snapshot after the monolith stops. DevTools may log the expected failed HTTP requests during this drill.”

## 5:15–6:30 | Recovery and takeaway

**Show:** Run `docker compose start legacy` and probe again after it has started. Users and orders should recover while inventory stays modern.

**Say:** “Bringing legacy back restores users and orders without moving inventory. In production, I’d roll back inventory reads if data drift, errors, or replication lag exceeded our agreed limits. Transferring inventory writes would be a separate change. I’d fence the old writer, catch up to the last recorded change, and reconcile stock before enabling the new writer. After that point, a rollback would need to account for writes made in the new system. By moving one part of inventory at a time, the team can keep shipping customer features and use test results to decide when it’s safe to move the next domain.”

Use the actual segment start times when submitting the video. The LMS template contains the repository URL and a placeholder for the unlisted or public YouTube link.
