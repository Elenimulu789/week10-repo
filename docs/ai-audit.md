# AI prompt appendix and migration audit

ChatGPT (Codex) generated the prototype and the draft modernization roadmap from the attached Week 10 assignment. The initial user input was the complete assignment handout. The embedded sample prompt is reproduced verbatim below. There was no separate AI tool invocation.

````text
Act as an Enterprise Cloud Architect and Application Modernization specialist. I need to modernize a legacy on-premise monolithic web application using the Strangler Fig Pattern and containerized microservices.



The Legacy Context:

\- Monolithic backend running user management, product catalog, and order processing in a single codebase with a shared database.

\- High deployment risk: deploying a small fix to the catalog risks breaking order checkout.



The Assignment Deliverables:

1. &#x20;Modernization & Migration Assessment:

   - A phased modernization roadmap (Phase 1: Ingress proxy setup, Phase 2: Domain extraction, Phase 3: Monolith decommissioning).

   - Evaluation of at least two migration tools (e.g., AWS DMS / Debezium for database sync, AWS Application Migration Service / Docker for containerization).

2. &#x20;Working Strangler Fig Prototype (Node.js, Python, or Go via Docker Compose):

   - Service A (Legacy Monolith): Serves /api/users and /api/orders (legacy implementation with simulated legacy response format).

   - Service B (Modern Microservice): Serves modernized, optimized endpoints (e.g., /api/orders v2 or /api/inventory with faster response times and updated JSON schema).

   - Service C (API Gateway / Reverse Proxy): An Nginx, Traefik, or lightweight gateway listening on a single public port (e.g., :8080) that transparently routes legacy traffic to Service A and migrated domain paths to Service B.

3. &#x20;Minimal Frontend or Dashboard:

   - A web dashboard or client page that issues requests to the single gateway and displays whether each response was served by the 'Legacy Monolith' or the 'Modernized Microservice', including response latency.



Provide the Docker Compose file, API gateway configuration, application source code for both services, and step-by-step setup commands.
````

## Draft review

The initial design used a Python gateway in front of a monolith and an inventory service, with a runtime route switch. Review focused on what the demo could establish and what a real migration would still need.

| Review finding | Correction or guardrail |
|---|---|
| Two local fixtures prove independent reads, but cannot keep live stock in sync. | Document full load plus CDC, reconciliation and a single writer. Keep the initial cutover read-only. |
| Switching upstreams can silently break existing consumers. | Keep the public inventory URI and the SKU/availability field contract stable. Use a version marker and header to identify the serving service. |
| A blind fallback could serve stale stock. | Use an explicit rollback when legacy is healthy and current. After write ownership changes, rollback requires reconciliation or a forward fix. |
| Production-grade availability cannot be inferred from one successful run. | Exercise requests during route changes, then stop the legacy process and check repeated modern requests. Record test scope and keep the Docker Desktop check separate. |
| Rehosting and extracting a domain are different jobs. | Use MGN only for a potential host move. Use CDC for changes to data and application code for domain extraction. |

No claim is made that a separate failed AI draft proposed a big-bang migration.
