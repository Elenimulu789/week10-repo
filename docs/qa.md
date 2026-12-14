# QA evidence

The following checks passed with three real Python processes and Chromium. Docker is unavailable in the workspace, so run the Compose and container-stop steps on your computer before recording.

| Check | Result |
|---|---|
| Initial gateway routing | Users, orders and inventory returned 200 with the legacy backend marker. |
| Cutover and rollback | The same inventory URL returned 200 during the observed switch requests. Both stores returned the same inventory items. Inventory changed to modern and back while the gateway process stayed up. |
| Fault isolation | Stopping the legacy process made users and orders return 502. Ten subsequent inventory requests all returned 200 with the modern marker. |
| Responsive layout | Tested widths of 1,920, 390 and 320 pixels. No horizontal page overflow. |
| Browser and gateway | All three API requests came from the same gateway origin. No uncaught JavaScript exceptions. During the fault drill, the expected HTTP 502s may appear as failed-resource messages in DevTools. |

## Recording cues

- Start on the README diagram. Describe the difference between a fixture snapshot and a live CDC pipeline.
- In the dashboard, run all probes while inventory still routes to legacy. Switch inventory to modern using the command in the README, then run all probes again.
- In Chrome DevTools **Network**, filter for `/api/`. Select the inventory response and show its request URL, status, and `X-Served-By: modern` header. Check the layout in phone mode.
- Return to PowerShell and run `docker compose stop legacy` on screen. Run the probes again. Show two 502 responses alongside inventory's 200, and click **Probe inventory** to show its JSON and version marker.
- Restore legacy using `docker compose start legacy`. Mention keeping one inventory writer until data has been reconciled and the cutover is approved.
