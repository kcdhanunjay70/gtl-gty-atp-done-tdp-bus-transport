const state = {
  routes: [],
  requests: [],
  query: "",
};

const statsEl = document.getElementById("stats");
const routeListEl = document.getElementById("routeList");
const requestRowsEl = document.getElementById("requestRows");
const requestForm = document.getElementById("requestForm");
const formMessage = document.getElementById("formMessage");
const searchInput = document.getElementById("searchInput");

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || data.success === false) {
    throw new Error(data.message || "Request failed");
  }
  return data;
}

function renderStats(stats) {
  const cards = [
    ["Requests", stats.totalRequests],
    ["Approved / Scheduled", stats.approvedOrScheduled],
    ["Under Review", stats.underReview],
    ["High Priority", stats.highPriority],
    ["Routes", stats.routeCount],
  ];
  statsEl.innerHTML = cards.map(([label, value]) => `
    <div class="stat">
      <strong>${escapeHtml(value)}</strong>
      <span>${escapeHtml(label)}</span>
    </div>
  `).join("");
}

function renderRoutes() {
  routeListEl.innerHTML = state.routes.map((route) => `
    <article class="route-item">
      <strong>${escapeHtml(route.name)}</strong>
      <p>${escapeHtml(route.origin)} to ${escapeHtml(route.destination)} via ${escapeHtml((route.via || []).join(", "))}</p>
      <div class="route-meta">
        <span class="pill">${escapeHtml(route.code)}</span>
        <span class="pill">${escapeHtml(route.frequency)}</span>
        <span class="pill">${escapeHtml(route.status)}</span>
      </div>
    </article>
  `).join("");
}

function priorityClass(priority) {
  return `priority-${String(priority || "Medium").toLowerCase()}`;
}

function renderRequests() {
  const query = state.query.trim().toLowerCase();
  const rows = state.requests.filter((item) => {
    const text = [
      item.studentName,
      item.role,
      item.phone,
      item.route,
      item.busStop,
      item.direction,
      item.timing,
      item.priority,
      item.status,
      item.reason,
    ].join(" ").toLowerCase();
    return !query || text.includes(query);
  });

  requestRowsEl.innerHTML = rows.length ? rows.map((item) => `
    <tr>
      <td><strong>${escapeHtml(item.studentName)}</strong><br>${escapeHtml(item.role || "-")} | ${escapeHtml(item.phone)}</td>
      <td><strong>${escapeHtml(item.route)}</strong><br>${escapeHtml(item.busStop)}<br>${escapeHtml(item.direction)}</td>
      <td>${escapeHtml(item.timing)}</td>
      <td class="${priorityClass(item.priority)}">${escapeHtml(item.priority)}</td>
      <td><span class="status">${escapeHtml(item.status)}</span></td>
      <td>${escapeHtml(item.reason)}</td>
    </tr>
  `).join("") : `<tr><td colspan="6">No bus stop requests found.</td></tr>`;
}

async function refresh() {
  const [statsData, routesData, requestsData] = await Promise.all([
    api("/api/stats"),
    api("/api/routes"),
    api("/api/requests"),
  ]);
  state.routes = routesData.routes || [];
  state.requests = requestsData.requests || [];
  renderStats(statsData.stats || {});
  renderRoutes();
  renderRequests();
}

requestForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formMessage.textContent = "Saving request...";
  formMessage.className = "form-message";
  const payload = Object.fromEntries(new FormData(requestForm).entries());
  try {
    await api("/api/requests", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    requestForm.reset();
    requestForm.elements.busStop.value = "GATES Institute of Technology Main Gate";
    formMessage.textContent = "Bus stop request submitted successfully.";
    formMessage.className = "form-message ok";
    await refresh();
  } catch (error) {
    formMessage.textContent = error.message;
    formMessage.className = "form-message bad";
  }
});

searchInput.addEventListener("input", () => {
  state.query = searchInput.value;
  renderRequests();
});

refresh().catch((error) => {
  statsEl.innerHTML = `<div class="stat"><strong>!</strong><span>${escapeHtml(error.message)}</span></div>`;
});
