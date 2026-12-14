const probes = [
  { name: "Users", path: "/api/users", detail: "Customer accounts" },
  { name: "Orders", path: "/api/orders", detail: "Order history" },
  { name: "Inventory", path: "/api/inventory", detail: "Stock availability" },
];

document.getElementById("origin").textContent = location.origin;
const cards = document.getElementById("cards");
const meta = document.getElementById("meta");
const payload = document.getElementById("payload");
let requestNumber = 0;

for (const probe of probes) {
  const card = document.createElement("article");
  card.className = "card";
  card.innerHTML = `<p class="detail">${probe.detail}</p><h3>${probe.name}</h3>
    <code>${probe.path}</code><div class="result" aria-live="polite"><span class="tag">Ready</span></div>
    <button type="button" class="probe">Probe ${probe.name.toLowerCase()}</button>`;
  cards.append(card);
  const button = card.querySelector("button");
  const result = card.querySelector(".result");
  probe.run = async () => {
    const id = ++requestNumber;
    button.disabled = true;
    const started = performance.now();
    try {
      const response = await fetch(probe.path, { cache: "no-store" });
      const body = await response.json();
      const elapsed = (performance.now() - started).toFixed(1);
      const service = response.headers.get("X-Served-By");
      const label = service === "modern" ? "Modern microservice" : service === "legacy" ? "Legacy monolith" : "Gateway";
      result.replaceChildren();
      const tag = document.createElement("span");
      tag.className = "tag " + (response.ok ? service : "failed");
      tag.textContent = `${response.status} · ${label}`;
      result.append(tag, document.createTextNode(` ${elapsed} ms`));
      if (id === requestNumber) {
        meta.textContent = `${probe.path} · HTTP ${response.status} · ${label} · ${elapsed} ms`;
        payload.textContent = JSON.stringify(body, null, 2);
      }
    } catch {
      result.textContent = "Gateway connection failed";
      if (id === requestNumber) {
        meta.textContent = "Could not read a response from the gateway.";
        payload.textContent = "";
      }
    } finally {
      button.disabled = false;
    }
  };
  button.addEventListener("click", probe.run);
}

const all = document.getElementById("all");
all.addEventListener("click", async () => {
  all.disabled = true;
  try {
    await Promise.all(probes.map(probe => probe.run()));
  } finally {
    all.disabled = false;
  }
});
