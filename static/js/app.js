const state = {
  access: localStorage.getItem("access_token") || null,
  refresh: localStorage.getItem("refresh_token") || null,
  username: localStorage.getItem("username") || null,
  role: localStorage.getItem("role") || null,
  currentPageUrl: "/api/tickets/",
  prevPageUrl: null,
  nextPageUrl: null,
  activeTicketId: null,
};

const ticketModalEl = document.getElementById("ticketModal");
const ticketModal = new bootstrap.Modal(ticketModalEl);

function showAlert(message, type = "danger") {
  const box = document.getElementById("alert-box");
  box.className = `alert alert-${type}`;
  box.textContent = message;
  box.classList.remove("d-none");
}

function clearAlert() {
  const box = document.getElementById("alert-box");
  box.classList.add("d-none");
  box.textContent = "";
}

function applyRoleUI() {
  const canManage = state.role === "AGENT" || state.role === "ADMIN";
  document.getElementById("agent-controls-row").classList.toggle("d-none", !canManage);
  document.getElementById("internal-comment-wrapper").classList.toggle("d-none", !canManage);
  document.getElementById("current-user-label").textContent =
    `Signed in: ${state.username || "User"}${state.role ? ` (${state.role})` : ""}`;
}

function setAuthState(access, refresh, username, role = null) {
  state.access = access;
  state.refresh = refresh;
  state.username = username;
  state.role = role;

  if (access && refresh) {
    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
    if (username) localStorage.setItem("username", username);
    if (role) localStorage.setItem("role", role);
    document.getElementById("login-section").classList.add("d-none");
    document.getElementById("workspace-section").classList.remove("d-none");
    document.getElementById("auth-bar").classList.remove("d-none");
    applyRoleUI();
  } else {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("username");
    localStorage.removeItem("role");
    document.getElementById("login-section").classList.remove("d-none");
    document.getElementById("workspace-section").classList.add("d-none");
    document.getElementById("auth-bar").classList.add("d-none");
  }
}

async function refreshAccessToken() {
  if (!state.refresh) return false;
  const resp = await fetch("/api/auth/token/refresh/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: state.refresh }),
  });
  if (!resp.ok) {
    setAuthState(null, null, null, null);
    return false;
  }
  const data = await resp.json();
  state.access = data.access;
  localStorage.setItem("access_token", data.access);
  return true;
}

async function apiFetch(url, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (state.access) {
    headers["Authorization"] = `Bearer ${state.access}`;
  }

  let response = await fetch(url, { ...options, headers });

  if (response.status === 401 && state.refresh) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      headers["Authorization"] = `Bearer ${state.access}`;
      response = await fetch(url, { ...options, headers });
    }
  }

  return response;
}

async function loadCurrentUser() {
  const resp = await apiFetch("/api/auth/me/");
  if (!resp.ok) return;
  const me = await resp.json();
  setAuthState(state.access, state.refresh, me.username, me.role);
}

async function loadAnalytics() {
  const resp = await apiFetch("/api/analytics/summary/");
  if (!resp.ok) return;
  const data = await resp.json();
  document.getElementById("stat-total").textContent = data.total_tickets ?? 0;
  document.getElementById("stat-open").textContent = data.by_status?.OPEN ?? 0;
  document.getElementById("stat-progress").textContent = data.by_status?.IN_PROGRESS ?? 0;
  document.getElementById("stat-resolved").textContent = data.by_status?.RESOLVED ?? 0;
}

function buildFilteredTicketsUrl() {
  const params = new URLSearchParams();
  const search = document.getElementById("filter-search").value.trim();
  const statusVal = document.getElementById("filter-status").value;
  const priorityVal = document.getElementById("filter-priority").value;

  if (search) params.set("search", search);
  if (statusVal) params.set("status", statusVal);
  if (priorityVal) params.set("priority", priorityVal);

  const query = params.toString();
  return query ? `/api/tickets/?${query}` : "/api/tickets/";
}

async function loadTickets(url = state.currentPageUrl) {
  const resp = await apiFetch(url);
  if (!resp.ok) {
    showAlert("Failed to load tickets.");
    return;
  }
  const data = await resp.json();
  state.currentPageUrl = url;
  state.prevPageUrl = data.previous;
  state.nextPageUrl = data.next;

  const tbody = document.getElementById("tickets-tbody");
  tbody.innerHTML = "";

  const tickets = data.results || [];
  if (tickets.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-3">No tickets found.</td></tr>`;
  } else {
    for (const t of tickets) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>#${t.id}</td>
        <td>${t.title}</td>
        <td><span class="badge bg-secondary">${t.priority}</span></td>
        <td><span class="badge bg-info text-dark">${t.status}</span></td>
        <td>${t.assigned_to ? t.assigned_to.username : "Unassigned"}</td>
        <td><button class="btn btn-sm btn-outline-dark" data-open-ticket="${t.id}">Open</button></td>
      `;
      tbody.appendChild(tr);
    }
  }

  document.getElementById("pagination-info").textContent = `Total matching tickets: ${data.count ?? tickets.length}`;
  document.getElementById("prev-page-btn").disabled = !state.prevPageUrl;
  document.getElementById("next-page-btn").disabled = !state.nextPageUrl;
}

function renderListItems(containerId, items, formatter, emptyText) {
  const ul = document.getElementById(containerId);
  ul.innerHTML = "";
  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.className = "list-group-item text-muted";
    li.textContent = emptyText;
    ul.appendChild(li);
    return;
  }
  for (const item of items) {
    const li = document.createElement("li");
    li.className = "list-group-item";
    li.textContent = formatter(item);
    ul.appendChild(li);
  }
}

async function openTicketDetail(ticketId) {
  const resp = await apiFetch(`/api/tickets/${ticketId}/`);
  if (!resp.ok) {
    showAlert("Unable to open ticket details.");
    return;
  }
  const ticket = await resp.json();
  state.activeTicketId = ticket.id;

  document.getElementById("modal-ticket-title").textContent = `#${ticket.id} — ${ticket.title}`;
  document.getElementById("modal-ticket-desc").textContent = ticket.description;
  document.getElementById("modal-status-select").value = ticket.status;
  document.getElementById("modal-status-note").value = "";
  document.getElementById("modal-assignee-id").value = ticket.assigned_to ? ticket.assigned_to.id : "";
  document.getElementById("modal-assign-reason").value = "";
  document.getElementById("modal-comment-internal").checked = false;

  renderListItems(
    "modal-comments-list",
    ticket.comments,
    (c) => `${c.author.username}${c.is_internal ? " [Internal]" : ""}: ${c.body}`,
    "No comments yet."
  );

  renderListItems(
    "modal-status-history",
    ticket.status_history,
    (h) => {
      const actor = h.changed_by ? h.changed_by.username : "System";
      const note = h.note ? ` (${h.note})` : "";
      return `${h.from_status} → ${h.to_status} by ${actor}${note}`;
    },
    "No status changes recorded."
  );

  renderListItems(
    "modal-assignment-history",
    ticket.assignment_history,
    (a) => {
      const target = a.assigned_to ? a.assigned_to.username : "Unassigned";
      const actor = a.assigned_by ? a.assigned_by.username : "System";
      const reason = a.reason ? ` — ${a.reason}` : "";
      return `Assigned to ${target} by ${actor}${reason}`;
    },
    "No assignment history yet."
  );

  ticketModal.show();
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value;

  const resp = await fetch("/api/auth/token/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!resp.ok) {
    showAlert("Invalid credentials.");
    return;
  }
  const tokens = await resp.json();
  setAuthState(tokens.access, tokens.refresh, username, null);
  await loadCurrentUser();
  await Promise.all([loadAnalytics(), loadTickets("/api/tickets/")]);
});

document.getElementById("logout-btn").addEventListener("click", () => {
  setAuthState(null, null, null, null);
});

document.getElementById("create-ticket-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();
  const payload = {
    title: document.getElementById("ticket-title").value.trim(),
    priority: document.getElementById("ticket-priority").value,
    description: document.getElementById("ticket-description").value.trim(),
  };

  const resp = await apiFetch("/api/tickets/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    showAlert("Could not create ticket.");
    return;
  }
  e.target.reset();
  showAlert("Ticket created.", "success");
  await Promise.all([loadAnalytics(), loadTickets(buildFilteredTicketsUrl())]);
});

document.getElementById("apply-filters-btn").addEventListener("click", () => {
  loadTickets(buildFilteredTicketsUrl());
});

document.getElementById("export-csv-btn").addEventListener("click", async () => {
  clearAlert();
  const baseUrl = buildFilteredTicketsUrl().replace("/api/tickets/", "/api/tickets/export/");
  const resp = await apiFetch(baseUrl);
  if (!resp.ok) {
    showAlert("Failed to export CSV.");
    return;
  }
  const blob = await resp.blob();
  const downloadUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = downloadUrl;
  link.download = "servicedesk360_tickets.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(downloadUrl);
});

document.getElementById("prev-page-btn").addEventListener("click", () => {
  if (state.prevPageUrl) loadTickets(state.prevPageUrl);
});

document.getElementById("next-page-btn").addEventListener("click", () => {
  if (state.nextPageUrl) loadTickets(state.nextPageUrl);
});

document.getElementById("tickets-tbody").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-open-ticket]");
  if (btn) openTicketDetail(btn.getAttribute("data-open-ticket"));
});

document.getElementById("modal-status-btn").addEventListener("click", async () => {
  if (!state.activeTicketId) return;
  const statusVal = document.getElementById("modal-status-select").value;
  const noteVal = document.getElementById("modal-status-note").value.trim();

  const resp = await apiFetch(`/api/tickets/${state.activeTicketId}/status/`, {
    method: "POST",
    body: JSON.stringify({ status: statusVal, note: noteVal }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    showAlert(JSON.stringify(data.detail || data));
    return;
  }
  await Promise.all([
    openTicketDetail(state.activeTicketId),
    loadAnalytics(),
    loadTickets(state.currentPageUrl),
  ]);
});

document.getElementById("modal-assign-btn").addEventListener("click", async () => {
  if (!state.activeTicketId) return;
  const rawId = document.getElementById("modal-assignee-id").value;
  const assignedToId = rawId ? Number(rawId) : null;
  const reason = document.getElementById("modal-assign-reason").value.trim();

  const resp = await apiFetch(`/api/tickets/${state.activeTicketId}/assign/`, {
    method: "POST",
    body: JSON.stringify({ assigned_to_id: assignedToId, reason }),
  });
  if (!resp.ok) {
    showAlert("Could not update assignment.");
    return;
  }
  await Promise.all([
    openTicketDetail(state.activeTicketId),
    loadTickets(state.currentPageUrl),
  ]);
});

document.getElementById("modal-comment-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.activeTicketId) return;
  const bodyText = document.getElementById("modal-comment-body").value.trim();
  const isInternal = document.getElementById("modal-comment-internal").checked;
  if (!bodyText) return;

  const resp = await apiFetch(`/api/tickets/${state.activeTicketId}/comments/`, {
    method: "POST",
    body: JSON.stringify({ body: bodyText, is_internal: isInternal }),
  });
  if (!resp.ok) {
    showAlert("Could not post comment.");
    return;
  }
  document.getElementById("modal-comment-body").value = "";
  document.getElementById("modal-comment-internal").checked = false;
  await openTicketDetail(state.activeTicketId);
});

if (state.access && state.refresh) {
  setAuthState(state.access, state.refresh, state.username, state.role);
  loadCurrentUser().then(() => Promise.all([loadAnalytics(), loadTickets("/api/tickets/")]));
}