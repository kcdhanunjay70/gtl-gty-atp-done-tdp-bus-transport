const state = {
  routes: [],
  services: [],
  requests: [],
  places: [],
  query: "",
  serviceQuery: "",
  routeFilter: "",
  typeFilter: "",
};

const statsEl = document.getElementById("stats");
const routeListEl = document.getElementById("routeList");
const serviceGridEl = document.getElementById("serviceGrid");
const serviceRowsEl = document.getElementById("serviceRows");
const serviceTypeSummaryEl = document.getElementById("serviceTypeSummary");
const requestRowsEl = document.getElementById("requestRows");
const requestForm = document.getElementById("requestForm");
const plannerForm = document.getElementById("plannerForm");
const nativePlace = document.getElementById("nativePlace");
const plannerSummary = document.getElementById("plannerSummary");
const plannerResults = document.getElementById("plannerResults");
const formMessage = document.getElementById("formMessage");
const searchInput = document.getElementById("searchInput");
const serviceSearchInput = document.getElementById("serviceSearchInput");
const routeFilter = document.getElementById("routeFilter");
const typeFilter = document.getElementById("typeFilter");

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
    ["Bus Services", stats.serviceCount],
    ["Bus Types", Object.keys(stats.serviceTypes || {}).length],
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

function renderPlaces() {
  const current = nativePlace.value || "Guntakal";
  nativePlace.innerHTML = state.places
    .map((place) => `<option value="${escapeHtml(place)}">${escapeHtml(place)}</option>`)
    .join("");
  nativePlace.value = state.places.includes(current) ? current : (state.places[0] || "");
}

function serviceTypeClass(type) {
  const key = String(type || "").toLowerCase().replace(/[^a-z]+/g, "-");
  return `service-${key}`;
}

function waitLabel(minutes) {
  if (minutes === 0) {
    return "Now";
  }
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return hours ? `${hours}h ${mins}m wait` : `${mins}m wait`;
}

function renderPlanner(trip) {
  plannerSummary.innerHTML = `
    <strong>${escapeHtml(trip.from)} to ${escapeHtml(trip.to)}</strong>
    <span>Requested time: ${escapeHtml(trip.requestedTime)}</span>
  `;

  plannerResults.innerHTML = (trip.results || []).map((service) => `
    <article class="planner-card ${serviceTypeClass(service.serviceType)}">
      <div class="planner-card-head">
        <span>${escapeHtml(service.serviceType)}</span>
        <strong>${escapeHtml(service.serviceNo)}</strong>
      </div>
      <h3>${escapeHtml(service.route)}</h3>
      <div class="planner-times">
        <span><small>Board</small>${escapeHtml(service.boardTime)}</span>
        <span><small>Drop</small>${escapeHtml(service.dropTime)}</span>
        <span><small>Fare</small>Rs. ${escapeHtml(service.fare)}</span>
        <span><small>Wait</small>${escapeHtml(waitLabel(service.waitMinutes))}</span>
      </div>
      <p>${escapeHtml((service.stops || []).join(" -> "))}</p>
      <div class="route-meta">
        <span class="pill">${escapeHtml(service.platform)}</span>
        <span class="pill">${escapeHtml(service.frequency)}</span>
      </div>
    </article>
  `).join("") || `
    <article class="planner-card">
      <h3>No direct bus found for this time</h3>
      <p>Try another native place, direction, or nearby morning/evening time.</p>
    </article>
  `;
}

function filteredServices() {
  const query = state.serviceQuery.trim().toLowerCase();
  return state.services.filter((service) => {
    const text = [
      service.serviceNo,
      service.serviceType,
      service.route,
      service.origin,
      service.destination,
      service.departure,
      service.gatesTime,
      service.arrival,
      service.platform,
      service.notes,
      ...(service.stops || []),
      ...(service.facilities || []),
    ].join(" ").toLowerCase();
    return (!state.routeFilter || service.route === state.routeFilter)
      && (!state.typeFilter || service.serviceType === state.typeFilter)
      && (!query || text.includes(query));
  });
}

function populateServiceFilters() {
  const currentRoute = routeFilter.value;
  const currentType = typeFilter.value;
  const routeOptions = [...new Set(state.services.map((service) => service.route).filter(Boolean))].sort();
  const typeOptions = [...new Set(state.services.map((service) => service.serviceType).filter(Boolean))].sort();

  routeFilter.innerHTML = `<option value="">All Routes</option>${routeOptions.map((route) => `<option value="${escapeHtml(route)}">${escapeHtml(route)}</option>`).join("")}`;
  typeFilter.innerHTML = `<option value="">All Bus Types</option>${typeOptions.map((type) => `<option value="${escapeHtml(type)}">${escapeHtml(type)}</option>`).join("")}`;
  routeFilter.value = routeOptions.includes(currentRoute) ? currentRoute : "";
  typeFilter.value = typeOptions.includes(currentType) ? currentType : "";
}

function renderServiceSummary() {
  const counts = state.services.reduce((map, service) => {
    const type = service.serviceType || "Other";
    map.set(type, (map.get(type) || 0) + 1);
    return map;
  }, new Map());
  serviceTypeSummaryEl.innerHTML = [...counts.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([type, count]) => `<button type="button" class="type-chip ${serviceTypeClass(type)}" data-service-type="${escapeHtml(type)}"><strong>${escapeHtml(count)}</strong>${escapeHtml(type)}</button>`)
    .join("");
  serviceTypeSummaryEl.querySelectorAll("[data-service-type]").forEach((button) => {
    button.addEventListener("click", () => {
      state.typeFilter = button.dataset.serviceType || "";
      typeFilter.value = state.typeFilter;
      renderServices();
    });
  });
}

function renderServices() {
  const services = filteredServices();
  serviceGridEl.innerHTML = services.slice(0, 6).map((service) => `
    <article class="service-card ${serviceTypeClass(service.serviceType)}">
      <div class="service-card-head">
        <span>${escapeHtml(service.serviceType)}</span>
        <strong>${escapeHtml(service.serviceNo)}</strong>
      </div>
      <h3>${escapeHtml(service.route)}</h3>
      <div class="time-strip">
        <span><small>Start</small>${escapeHtml(service.departure)}</span>
        <span><small>GATES</small>${escapeHtml(service.gatesTime)}</span>
        <span><small>Arrive</small>${escapeHtml(service.arrival)}</span>
      </div>
      <p>${escapeHtml(service.notes)}</p>
      <div class="route-meta">
        <span class="pill">Rs. ${escapeHtml(service.fare)}</span>
        <span class="pill">${escapeHtml(service.frequency)}</span>
        <span class="pill">${escapeHtml(service.platform)}</span>
      </div>
    </article>
  `).join("") || `<article class="service-card"><h3>No services found</h3><p>Change filters to view more APSRTC timings.</p></article>`;

  serviceRowsEl.innerHTML = services.map((service) => `
    <tr>
      <td><strong>${escapeHtml(service.serviceNo)}</strong><br><span class="${serviceTypeClass(service.serviceType)}">${escapeHtml(service.serviceType)}</span></td>
      <td><strong>${escapeHtml(service.route)}</strong><br>${escapeHtml(service.origin)} to ${escapeHtml(service.destination)}</td>
      <td>${escapeHtml(service.departure)}</td>
      <td><strong>${escapeHtml(service.gatesTime)}</strong></td>
      <td>${escapeHtml(service.arrival)}</td>
      <td>Rs. ${escapeHtml(service.fare)}</td>
      <td><strong>Stops:</strong> ${escapeHtml((service.stops || []).join(" -> "))}<br><strong>Facilities:</strong> ${escapeHtml((service.facilities || []).join(", "))}</td>
    </tr>
  `).join("") || `<tr><td colspan="7">No bus services found.</td></tr>`;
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
  const [statsData, routesData, servicesData, placesData, requestsData] = await Promise.all([
    api("/api/stats"),
    api("/api/routes"),
    api("/api/services"),
    api("/api/places"),
    api("/api/requests"),
  ]);
  state.routes = routesData.routes || [];
  state.services = servicesData.services || [];
  state.places = placesData.places || [];
  state.requests = requestsData.requests || [];
  renderStats(statsData.stats || {});
  renderRoutes();
  renderPlaces();
  populateServiceFilters();
  renderServiceSummary();
  renderServices();
  renderRequests();
  await submitPlanner();
}

async function submitPlanner() {
  const params = new URLSearchParams(new FormData(plannerForm));
  plannerSummary.innerHTML = "<strong>Finding buses...</strong>";
  plannerResults.innerHTML = "";
  const data = await api(`/api/planner?${params.toString()}`);
  renderPlanner(data.trip || {});
}

plannerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await submitPlanner();
  } catch (error) {
    plannerSummary.innerHTML = `<strong>${escapeHtml(error.message)}</strong>`;
    plannerResults.innerHTML = "";
  }
});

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

serviceSearchInput.addEventListener("input", () => {
  state.serviceQuery = serviceSearchInput.value;
  renderServices();
});

routeFilter.addEventListener("change", () => {
  state.routeFilter = routeFilter.value;
  renderServices();
});

typeFilter.addEventListener("change", () => {
  state.typeFilter = typeFilter.value;
  renderServices();
});

refresh().catch((error) => {
  statsEl.innerHTML = `<div class="stat"><strong>!</strong><span>${escapeHtml(error.message)}</span></div>`;
});
