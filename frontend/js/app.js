/* ============================================================
   COURIER TRACKING SYSTEM — Frontend logic
   Talks to the FastAPI backend running at API_BASE.
   ============================================================ */

const API_BASE = "http://127.0.0.1:8000";

const state = {
  token: localStorage.getItem("cts_token") || null,
  role: localStorage.getItem("cts_role") || null,
  name: localStorage.getItem("cts_name") || null,
  email: localStorage.getItem("cts_email") || null,
  shipments: [],
  couriers: [],
};

/* ---------------- API helper ---------------- */
async function api(path, { method = "GET", body, isForm = false, auth = true } = {}) {
  const headers = {};
  if (!isForm) headers["Content-Type"] = "application/json";
  if (auth && state.token) headers["Authorization"] = `Bearer ${state.token}`;

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: isForm ? body : body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try { data = await res.json(); } catch (_) { /* no body */ }

  if (!res.ok) {
    const message = (data && data.detail) ? data.detail : `Request failed (${res.status})`;
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }
  return data;
}

/* ---------------- Toast ---------------- */
function toast(message, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.toggle("error", isError);
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

/* ---------------- Auth screen wiring ---------------- */
const authTabs = document.querySelectorAll(".auth-tab");
authTabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    authTabs.forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    const isLogin = tab.dataset.tab === "login";
    document.getElementById("login-form").classList.toggle("hidden", !isLogin);
    document.getElementById("register-form").classList.toggle("hidden", isLogin);
  });
});

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const errEl = document.getElementById("login-error");
  errEl.textContent = "";

  try {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);

    const res = await fetch(`${API_BASE}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString(),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Login failed");

    state.token = data.access_token;
    localStorage.setItem("cts_token", state.token);

    const payload = JSON.parse(atob(data.access_token.split(".")[1]));
    state.role = payload.role || "customer";
    state.email = payload.sub || email;
    state.name = state.email.split("@")[0];
    localStorage.setItem("cts_role", state.role);
    localStorage.setItem("cts_email", state.email);
    localStorage.setItem("cts_name", state.name);

    enterApp();
  } catch (err) {
    errEl.textContent = err.message;
  }
});

document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("register-error");
  const okEl = document.getElementById("register-success");
  errEl.textContent = "";
  okEl.textContent = "";

  try {
    await api("/register", {
      method: "POST",
      auth: false,
      body: {
        name: document.getElementById("register-name").value.trim(),
        email: document.getElementById("register-email").value.trim(),
        password: document.getElementById("register-password").value,
        role: document.getElementById("register-role").value,
      },
    });
    okEl.textContent = "Account created — you can sign in now.";
    document.getElementById("register-form").reset();
    setTimeout(() => document.querySelector('.auth-tab[data-tab="login"]').click(), 900);
  } catch (err) {
    errEl.textContent = err.message;
  }
});

document.getElementById("logout-btn").addEventListener("click", () => {
  localStorage.clear();
  state.token = null;
  state.role = null;
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("auth-screen").classList.remove("hidden");
});

/* ---------------- Enter app / role-based nav ---------------- */
function enterApp() {
  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");

  document.getElementById("user-name").textContent = state.name;
  document.getElementById("user-role-label").textContent = state.role;
  document.getElementById("user-avatar").textContent = state.name.charAt(0).toUpperCase();

  document.querySelectorAll("[data-roles]").forEach((el) => {
    const allowed = el.dataset.roles.split(",");
    el.style.display = allowed.includes(state.role) ? "" : "none";
  });

  const firstVisible = [...document.querySelectorAll(".nav-item")].find(
    (el) => el.style.display !== "none"
  );
  switchView(firstVisible ? firstVisible.dataset.view : "shipments");
}

/* ---------------- View switching ---------------- */
const viewTitles = {
  dashboard: ["Manifest", "Dashboard"],
  shipments: ["Cargo Ledger", "Shipments"],
  tracking: ["Route Trace", "Tracking"],
  couriers: ["Roster", "Couriers"],
  proof: ["Confirmation", "Proof of Delivery"],
  predict: ["Forecast", "ETA Predictor"],
};

function switchView(view) {
  document.querySelectorAll(".nav-item").forEach((el) =>
    el.classList.toggle("active", el.dataset.view === view)
  );
  document.querySelectorAll(".view").forEach((el) =>
    el.classList.toggle("hidden", el.id !== `view-${view}`)
  );
  const [eyebrow, title] = viewTitles[view] || ["", view];
  document.getElementById("topbar-eyebrow").textContent = eyebrow;
  document.getElementById("topbar-title").textContent = title;

  if (view === "dashboard") loadDashboard();
  if (view === "shipments") loadShipments();
  if (view === "couriers") loadCouriers();
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

/* ---------------- Route line helper (signature element) ---------------- */
const STAGES = ["booked", "assigned", "in_transit", "delivered"];
function routeLineHTML(status) {
  const idx = STAGES.indexOf(status);
  let html = '<div class="route-line">';
  STAGES.forEach((s, i) => {
    html += `<span class="rl-dot ${i <= idx ? "filled" : ""} ${i === idx ? "current" : ""}"></span>`;
    if (i < STAGES.length - 1) {
      html += `<span class="rl-seg ${i < idx ? "filled" : ""}"></span>`;
    }
  });
  html += "</div>";
  return html;
}

function statusBadge(status) {
  const label = (status || "booked").replace("_", " ");
  return `<span class="badge badge-${status}">${label}</span>`;
}

/* ---------------- DASHBOARD ---------------- */
async function loadDashboard() {
  try {
    const data = await api("/dashboard");
    document.getElementById("stat-total-shipments").textContent = data.total_shipments;
    document.getElementById("stat-total-couriers").textContent = data.total_couriers;
    document.getElementById("stat-total-users").textContent = data.total_users;

    const wrap = document.getElementById("status-breakdown");
    wrap.innerHTML = "";
    const entries = Object.entries(data.shipments_by_status || {});
    if (entries.length === 0) {
      wrap.innerHTML = '<p style="color:var(--text-muted); font-size:14px;">No shipments booked yet.</p>';
    } else {
      entries.forEach(([status, count]) => {
        const chip = document.createElement("span");
        chip.className = "status-chip";
        chip.textContent = `${status.replace("_", " ")} — ${count}`;
        wrap.appendChild(chip);
      });
    }
  } catch (err) {
    toast(err.message, true);
  }
}

/* ---------------- SHIPMENTS ---------------- */
async function loadShipments() {
  const tbody = document.getElementById("shipments-tbody");
  try {
    const data = await api("/shipment");
    state.shipments = data.results;
    renderShipments();
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-row">${err.message}</td></tr>`;
  }
}

function renderShipments() {
  const tbody = document.getElementById("shipments-tbody");
  const search = document.getElementById("shipment-search").value.toLowerCase();
  const statusFilter = document.getElementById("shipment-filter-status").value;

  let rows = state.shipments.filter((s) => {
    const matchesSearch =
      !search ||
      s.tracking_id.toLowerCase().includes(search) ||
      s.sender_name.toLowerCase().includes(search) ||
      s.receiver_name.toLowerCase().includes(search);
    const matchesStatus = !statusFilter || s.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-row">No shipments match your search.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows
    .map(
      (s) => `
    <tr>
      <td class="mono">${s.tracking_id}</td>
      <td>${s.sender_name} → ${s.receiver_name}</td>
      <td style="text-transform:capitalize">${s.service_type}</td>
      <td class="mono">${s.weight} kg</td>
      <td>${statusBadge(s.status)}</td>
      <td>${routeLineHTML(s.status)}</td>
      <td>
        <button class="btn btn-outline" data-edit="${s.shipment_id}">Edit</button>
        ${state.role === "admin" ? `<button class="btn btn-danger" data-delete="${s.shipment_id}">Delete</button>` : ""}
      </td>
    </tr>`
    )
    .join("");

  tbody.querySelectorAll("[data-edit]").forEach((btn) =>
    btn.addEventListener("click", () => openShipmentModal(Number(btn.dataset.edit)))
  );
  tbody.querySelectorAll("[data-delete]").forEach((btn) =>
    btn.addEventListener("click", () => deleteShipment(Number(btn.dataset.delete)))
  );
}

document.getElementById("shipment-search").addEventListener("input", renderShipments);
document.getElementById("shipment-filter-status").addEventListener("change", renderShipments);

async function deleteShipment(id) {
  if (!confirm("Delete this shipment permanently?")) return;
  try {
    await api(`/shipment/${id}`, { method: "DELETE" });
    toast("Shipment deleted");
    loadShipments();
  } catch (err) {
    toast(err.message, true);
  }
}

/* ---- Shipment modal (create / edit) ---- */
const shipmentModal = document.getElementById("shipment-modal");

document.getElementById("new-shipment-btn").addEventListener("click", () => openShipmentModal(null));

document.querySelectorAll("[data-close-modal]").forEach((btn) =>
  btn.addEventListener("click", () => document.getElementById(btn.dataset.closeModal).classList.add("hidden"))
);

function openShipmentModal(id) {
  const form = document.getElementById("shipment-form");
  form.reset();
  document.getElementById("shipment-form-msg").textContent = "";
  document.getElementById("sf-status-wrap").classList.toggle("hidden", id === null);

  if (id === null) {
    document.getElementById("shipment-modal-title").textContent = "New Shipment";
    document.getElementById("shipment-form-submit").textContent = "Book Shipment";
    document.getElementById("shipment-id").value = "";
  } else {
    const s = state.shipments.find((x) => x.shipment_id === id);
    document.getElementById("shipment-modal-title").textContent = `Edit ${s.tracking_id}`;
    document.getElementById("shipment-form-submit").textContent = "Save Changes";
    document.getElementById("shipment-id").value = id;
    document.getElementById("sf-sender").value = s.sender_name;
    document.getElementById("sf-receiver").value = s.receiver_name;
    document.getElementById("sf-pickup").value = s.pickup_address;
    document.getElementById("sf-delivery").value = s.delivery_address;
    document.getElementById("sf-weight").value = s.weight;
    document.getElementById("sf-service").value = s.service_type;
    document.getElementById("sf-status").value = s.status;
    ["sf-sender", "sf-receiver", "sf-pickup", "sf-delivery", "sf-weight", "sf-service"].forEach(
      (fid) => (document.getElementById(fid).disabled = true)
    );
  }
  if (id === null) {
    ["sf-sender", "sf-receiver", "sf-pickup", "sf-delivery", "sf-weight", "sf-service"].forEach(
      (fid) => (document.getElementById(fid).disabled = false)
    );
  }

  shipmentModal.classList.remove("hidden");
}

document.getElementById("shipment-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("shipment-form-msg");
  const id = document.getElementById("shipment-id").value;

  try {
    if (!id) {
      await api("/shipment", {
        method: "POST",
        body: {
          sender_name: document.getElementById("sf-sender").value,
          receiver_name: document.getElementById("sf-receiver").value,
          pickup_address: document.getElementById("sf-pickup").value,
          delivery_address: document.getElementById("sf-delivery").value,
          weight: parseFloat(document.getElementById("sf-weight").value),
          service_type: document.getElementById("sf-service").value,
        },
      });
      toast("Shipment booked");
    } else {
      await api(`/shipment/${id}`, {
        method: "PUT",
        body: { status: document.getElementById("sf-status").value },
      });
      toast("Shipment updated");
    }
    shipmentModal.classList.add("hidden");
    loadShipments();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

/* ---------------- TRACKING ---------------- */
document.getElementById("track-btn").addEventListener("click", trackShipment);
document.getElementById("track-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") trackShipment();
});

async function trackShipment() {
  const id = document.getElementById("track-input").value.trim();
  const resultEl = document.getElementById("track-result");
  if (!id) return;
  resultEl.innerHTML = '<p style="color:var(--text-muted)">Looking up…</p>';
  try {
    const updates = await api(`/track/${encodeURIComponent(id)}`, { auth: false });
    if (!updates.length) {
      resultEl.innerHTML = '<p style="color:var(--text-muted)">No tracking history yet for this shipment.</p>';
      return;
    }
    resultEl.innerHTML =
      `<div class="timeline">` +
      updates
        .map(
          (u) => `
        <div class="timeline-item">
          <p class="timeline-loc">${u.current_location} ${statusBadge(u.status)}</p>
          <p class="timeline-meta">${new Date(u.updated_time).toLocaleString()}</p>
        </div>`
        )
        .join("") +
      `</div>`;
  } catch (err) {
    resultEl.innerHTML = `<p style="color:var(--rust)">${err.message}</p>`;
  }
}

document.getElementById("update-tracking-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("update-tracking-msg");
  try {
    await api("/tracking", {
      method: "PUT",
      body: {
        tracking_id: document.getElementById("ut-tracking-id").value.trim(),
        current_location: document.getElementById("ut-location").value.trim(),
        status: document.getElementById("ut-status").value,
      },
    });
    msg.textContent = "Tracking update added.";
    msg.className = "form-msg success";
    e.target.reset();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

/* ---------------- COURIERS ---------------- */
async function loadCouriers() {
  const tbody = document.getElementById("couriers-tbody");
  try {
    state.couriers = await api("/courier");
    if (!state.couriers.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty-row">No couriers added yet.</td></tr>`;
    } else {
      tbody.innerHTML = state.couriers
        .map(
          (c) => `<tr>
          <td class="mono">${c.courier_id}</td>
          <td>${c.name}</td>
          <td class="mono">${c.phone}</td>
          <td>${c.vehicle || "—"}</td>
        </tr>`
        )
        .join("");
    }
    const select = document.getElementById("assign-courier-select");
    select.innerHTML =
      '<option value="">Select courier…</option>' +
      state.couriers.map((c) => `<option value="${c.courier_id}">${c.name} — ${c.vehicle || "N/A"}</option>`).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="4" class="empty-row">${err.message}</td></tr>`;
  }
}

document.getElementById("new-courier-btn").addEventListener("click", () => {
  document.getElementById("courier-form").reset();
  document.getElementById("courier-form-msg").textContent = "";
  document.getElementById("courier-modal").classList.remove("hidden");
});

document.getElementById("courier-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("courier-form-msg");
  try {
    await api("/courier", {
      method: "POST",
      body: {
        name: document.getElementById("cf-name").value.trim(),
        phone: document.getElementById("cf-phone").value.trim(),
        vehicle: document.getElementById("cf-vehicle").value.trim(),
      },
    });
    toast("Courier added");
    document.getElementById("courier-modal").classList.add("hidden");
    loadCouriers();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

document.getElementById("assign-courier-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("assign-msg");
  try {
    await api("/assign-courier", {
      method: "POST",
      body: {
        tracking_id: document.getElementById("assign-tracking-id").value.trim(),
        courier_id: parseInt(document.getElementById("assign-courier-select").value, 10),
      },
    });
    msg.textContent = "Courier assigned successfully.";
    msg.className = "form-msg success";
    e.target.reset();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

/* ---------------- PROOF OF DELIVERY ---------------- */
document.getElementById("proof-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("proof-msg");
  const formData = new FormData();
  formData.append("tracking_id", document.getElementById("proof-tracking-id").value.trim());
  formData.append("otp", document.getElementById("proof-otp").value.trim());
  formData.append("remarks", document.getElementById("proof-remarks").value.trim());
  const photo = document.getElementById("proof-photo").files[0];
  if (photo) formData.append("photo", photo);

  try {
    await api("/proof", { method: "POST", isForm: true, body: formData });
    msg.textContent = "Proof of delivery submitted. Shipment marked delivered.";
    msg.className = "form-msg success";
    e.target.reset();
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

document.getElementById("proof-lookup-btn").addEventListener("click", async () => {
  const id = document.getElementById("proof-lookup-id").value.trim();
  const resultEl = document.getElementById("proof-result");
  if (!id) return;
  try {
    const proof = await api(`/proof/${encodeURIComponent(id)}`);
    resultEl.innerHTML = `
      <div class="panel" style="margin-top:14px; background:var(--paper)">
        <p><strong>OTP:</strong> ${proof.otp || "—"}</p>
        <p><strong>Remarks:</strong> ${proof.remarks || "—"}</p>
        <p><strong>Photo:</strong> ${proof.photo ? proof.photo : "Not uploaded"}</p>
      </div>`;
  } catch (err) {
    resultEl.innerHTML = `<p style="color:var(--rust)">${err.message}</p>`;
  }
});

/* ---------------- AI PREDICT ---------------- */
document.getElementById("predict-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("predict-msg");
  const resultEl = document.getElementById("predict-result");
  resultEl.innerHTML = "";
  try {
    const body = { tracking_id: document.getElementById("predict-tracking-id").value.trim() };
    const distance = document.getElementById("predict-distance").value;
    const weight = document.getElementById("predict-weight").value;
    const service = document.getElementById("predict-service").value;
    if (distance) body.distance_km = parseFloat(distance);
    if (weight) body.weight = parseFloat(weight);
    if (service) body.service_type = service;

    const pred = await api("/predict", { method: "POST", body });
    msg.textContent = "";
    resultEl.innerHTML = `
      <div class="stat-grid" style="grid-template-columns: repeat(2,1fr); margin-top:14px;">
        <div class="stat-card"><p class="stat-label">Estimated ETA</p><p class="stat-value" style="font-size:22px">${pred.eta}</p></div>
        <div class="stat-card"><p class="stat-label">Delay Probability</p><p class="stat-value" style="font-size:22px">${Math.round(pred.delay_probability * 100)}%</p></div>
      </div>`;
  } catch (err) {
    msg.textContent = err.message;
    msg.className = "form-msg error";
  }
});

/* ---------------- CHATBOT WIDGET ---------------- */
const chatToggleBtn = document.getElementById("chat-toggle-btn");
const chatWindow = document.getElementById("chat-window");
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");

chatToggleBtn.addEventListener("click", () => {
  chatWindow.classList.toggle("hidden");
});
document.getElementById("chat-close-btn").addEventListener("click", () => {
  chatWindow.classList.add("hidden");
});

function addChatBubble(text, sender) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble chat-bubble-${sender}`;
  bubble.textContent = text;
  chatMessages.appendChild(bubble);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;

  addChatBubble(message, "user");
  chatInput.value = "";

  try {
    const res = await fetch(`${API_BASE}/chatbot`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    addChatBubble(data.reply, "bot");
  } catch (err) {
    addChatBubble("Sorry, I couldn't reach the server. Please try again.", "bot");
  }
});

/* ---------------- Boot ---------------- */
if (state.token && state.role) {
  enterApp();
}