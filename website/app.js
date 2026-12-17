(() => {
  const STORAGE_KEY = "bloodbridge_demo_state_v1";

  const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

  const COMPATIBILITY = {
    "O-": { giveTo: ["All blood groups (Universal RBC donor)"], receiveFrom: ["O-"] },
    "O+": { giveTo: ["O+", "A+", "B+", "AB+"], receiveFrom: ["O+", "O-"] },
    "A-": { giveTo: ["A-", "A+", "AB-", "AB+"], receiveFrom: ["A-", "O-"] },
    "A+": { giveTo: ["A+", "AB+"], receiveFrom: ["A+", "A-", "O+", "O-"] },
    "B-": { giveTo: ["B-", "B+", "AB-", "AB+"], receiveFrom: ["B-", "O-"] },
    "B+": { giveTo: ["B+", "AB+"], receiveFrom: ["B+", "B-", "O+", "O-"] },
    "AB-": { giveTo: ["AB-", "AB+"], receiveFrom: ["AB-", "A-", "B-", "O-"] },
    "AB+": { giveTo: ["AB+"], receiveFrom: ["All blood groups (Universal RBC recipient)"] }
  };

  const DEFAULT_STATE = {
    inventory: {
      "A+": 6,
      "A-": 2,
      "B+": 5,
      "B-": 1,
      "AB+": 3,
      "AB-": 0,
      "O+": 8,
      "O-": 2
    },
    donors: [
      { id: 1, name: "Demo Donor", bloodGroup: "O+", city: "Springfield", age: 28, available: true },
      { id: 2, name: "Maya Lin", bloodGroup: "A+", city: "Springfield", age: 31, available: true },
      { id: 3, name: "Liam Patel", bloodGroup: "B+", city: "Riverdale", age: 24, available: true },
      { id: 4, name: "Elena Brooks", bloodGroup: "O-", city: "Oakwood", age: 35, available: true },
      { id: 5, name: "Noah Kim", bloodGroup: "AB+", city: "Springfield", age: 29, available: false },
      { id: 6, name: "Sofia Alvarez", bloodGroup: "A-", city: "Riverdale", age: 27, available: true }
    ],
    requests: [
      { id: 101, requester: "Demo Recipient", bloodGroup: "O+", units: 2, city: "Springfield", urgency: "Urgent", status: "Pending", notes: "Scheduled surgery support" },
      { id: 102, requester: "City Clinic Desk", bloodGroup: "A-", units: 1, city: "Riverdale", urgency: "Routine", status: "Pending", notes: "Demonstration buffer unit" }
    ],
    messages: []
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return structuredClone(DEFAULT_STATE);
      const parsed = JSON.parse(raw);
      return {
        inventory: { ...DEFAULT_STATE.inventory, ...(parsed.inventory || {}) },
        donors: Array.isArray(parsed.donors) ? parsed.donors : structuredClone(DEFAULT_STATE.donors),
        requests: Array.isArray(parsed.requests) ? parsed.requests : structuredClone(DEFAULT_STATE.requests),
        messages: Array.isArray(parsed.messages) ? parsed.messages : []
      };
    } catch {
      return structuredClone(DEFAULT_STATE);
    }
  }

  let state = loadState();
  let selectedInventoryFilter = "all";
  let selectedCompatGroup = "O+";

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Ignore storage quota errors in restricted browsing contexts.
    }
  }

  function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `flash flash-${type}`;
    toast.innerHTML = `<span>${escapeHtml(message)}</span><button type="button" class="flash-close" aria-label="Dismiss">✕</button>`;
    toast.querySelector(".flash-close").addEventListener("click", () => toast.remove());
    container.prepend(toast);
    setTimeout(() => {
      if (toast.isConnected) toast.remove();
    }, 5000);
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function stockStatus(units) {
    if (units <= 0) return { key: "critical", label: "Out of Stock" };
    if (units <= 3) return { key: "low", label: "Low Stock" };
    return { key: "healthy", label: "Healthy" };
  }

  function populateBloodSelects() {
    ["search-blood-group", "donor-blood-group", "request-blood-group"].forEach((id) => {
      const select = document.getElementById(id);
      if (!select) return;
      const keepFirst = id === "search-blood-group";
      const first = keepFirst ? select.firstElementChild.outerHTML : "";
      select.innerHTML = first + BLOOD_GROUPS.map((g) => `<option value="${g}">${g}</option>`).join("");
    });
  }

  function renderStats() {
    const availableDonors = state.donors.filter((d) => d.available).length;
    const totalUnits = Object.values(state.inventory).reduce((sum, u) => sum + Number(u || 0), 0);
    const pendingRequests = state.requests.filter((r) => r.status === "Pending").length;

    document.getElementById("stat-donors").textContent = String(availableDonors);
    document.getElementById("stat-units").textContent = String(totalUnits);
    document.getElementById("stat-requests").textContent = String(pendingRequests);
    document.getElementById("contact-count").textContent = `${state.messages.length} message${state.messages.length === 1 ? "" : "s"} recorded locally`;
  }

  function renderCompatibility() {
    const pillsWrap = document.querySelector(".compat-pills");
    const detailsWrap = document.getElementById("compat-details");
    pillsWrap.innerHTML = BLOOD_GROUPS.map((group) => `
      <button type="button" class="blood-pill ${group === selectedCompatGroup ? "is-active" : ""}" data-group="${group}">${group}</button>
    `).join("");

    pillsWrap.querySelectorAll(".blood-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedCompatGroup = btn.dataset.group;
        renderCompatibility();
      });
    });

    const info = COMPATIBILITY[selectedCompatGroup];
    detailsWrap.innerHTML = `
      <div class="compat-card">
        <h4>${selectedCompatGroup} can donate red cells to:</h4>
        <div class="badge-row">${info.giveTo.map((g) => `<span class="type-tag">${escapeHtml(g)}</span>`).join("")}</div>
      </div>
      <div class="compat-card">
        <h4>${selectedCompatGroup} can receive red cells from:</h4>
        <div class="badge-row">${info.receiveFrom.map((g) => `<span class="type-tag">${escapeHtml(g)}</span>`).join("")}</div>
      </div>
    `;
  }

  function renderInventory() {
    const grid = document.getElementById("inventory-grid");
    const cards = BLOOD_GROUPS.map((group) => {
      const units = Number(state.inventory[group] || 0);
      const status = stockStatus(units);
      return { group, units, status };
    }).filter((item) => selectedInventoryFilter === "all" || item.status.key === selectedInventoryFilter);

    grid.innerHTML = cards.map(({ group, units, status }) => {
      const width = Math.min(100, Math.round((units / 10) * 100));
      return `
        <article class="stock-card">
          <div class="stock-card-head">
            <span class="blood-badge">${group}</span>
            <span class="status-pill status-${status.key}">${status.label}</span>
          </div>
          <div class="stock-units">${units} <small>unit${units === 1 ? "" : "s"}</small></div>
          <div class="stock-bar"><span style="width: ${width}%"></span></div>
        </article>
      `;
    }).join("");
  }

  function renderDonors() {
    const groupFilter = document.getElementById("search-blood-group").value;
    const cityFilter = document.getElementById("search-city").value.trim().toLowerCase();
    const availabilityFilter = document.getElementById("search-availability").value;

    const filtered = state.donors.filter((donor) => {
      if (groupFilter && donor.bloodGroup !== groupFilter) return false;
      if (cityFilter && !donor.city.toLowerCase().includes(cityFilter)) return false;
      if (availabilityFilter === "available" && !donor.available) return false;
      return true;
    });

    document.getElementById("donor-results-count").textContent =
      `Showing ${filtered.length} donor${filtered.length === 1 ? "" : "s"}`;

    const list = document.getElementById("donor-list");
    if (!filtered.length) {
      list.innerHTML = `<div class="panel">No donors matched your search filters. Try clearing the city or selecting another blood group.</div>`;
      return;
    }

    list.innerHTML = filtered.map((donor) => `
      <article class="donor-card">
        <div class="donor-card-top">
          <div>
            <h3>${escapeHtml(donor.name)}</h3>
            <div class="donor-meta">${escapeHtml(donor.city)} · Age ${donor.age}</div>
          </div>
          <span class="blood-badge">${donor.bloodGroup}</span>
        </div>
        <div>
          <span class="status-pill ${donor.available ? "status-healthy" : "status-low"}">
            ${donor.available ? "Available" : "Unavailable"}
          </span>
        </div>
        <div class="privacy-tag">Phone hidden for privacy · Coordinator-assisted contact</div>
      </article>
    `).join("");
  }

  function renderRequests() {
    const recentWrap = document.getElementById("recent-requests-list");
    const adminWrap = document.getElementById("admin-requests-list");

    const badgeClass = (status) => {
      if (status === "Approved") return "status-healthy";
      if (status === "Rejected") return "status-critical";
      return "status-low";
    };

    if (!state.requests.length) {
      recentWrap.innerHTML = `<p class="muted-text">No requests submitted yet.</p>`;
      adminWrap.innerHTML = `<p class="muted-text">No requests to review.</p>`;
      return;
    }

    recentWrap.innerHTML = state.requests.slice(0, 5).map((req) => `
      <div class="request-row">
        <div>
          <strong>${escapeHtml(req.requester)} · ${req.bloodGroup} (${req.units} unit${req.units === 1 ? "" : "s"})</strong>
          <small>${escapeHtml(req.city)} · ${escapeHtml(req.urgency)}</small>
        </div>
        <span class="status-pill ${badgeClass(req.status)}">${req.status}</span>
      </div>
    `).join("");

    adminWrap.innerHTML = state.requests.map((req) => `
      <div class="request-row">
        <div>
          <strong>#${req.id} ${escapeHtml(req.requester)} · ${req.bloodGroup} (${req.units} unit${req.units === 1 ? "" : "s"})</strong>
          <small>${escapeHtml(req.city)} · ${escapeHtml(req.urgency)}${req.notes ? " · " + escapeHtml(req.notes) : ""}</small>
        </div>
        <div class="row-actions">
          <span class="status-pill ${badgeClass(req.status)}">${req.status}</span>
          ${req.status === "Pending" ? `
            <button type="button" class="button button-small" data-action="approve" data-id="${req.id}">Approve</button>
            <button type="button" class="button button-small button-muted" data-action="reject" data-id="${req.id}">Reject</button>
          ` : ""}
        </div>
      </div>
    `).join("");

    adminWrap.querySelectorAll("[data-action]").forEach((btn) => {
      btn.addEventListener("click", () => handleRequestAction(Number(btn.dataset.id), btn.dataset.action));
    });
  }

  function renderAdminStockControls() {
    const wrap = document.getElementById("admin-stock-controls");
    wrap.innerHTML = BLOOD_GROUPS.map((group) => `
      <div class="stock-control-row">
        <strong>${group}</strong>
        <div class="stepper">
          <button type="button" data-group="${group}" data-delta="-1" aria-label="Decrease ${group}">−</button>
          <span>${state.inventory[group]} units</span>
          <button type="button" data-group="${group}" data-delta="1" aria-label="Increase ${group}">+</button>
        </div>
      </div>
    `).join("");

    wrap.querySelectorAll("button[data-group]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const group = btn.dataset.group;
        const delta = Number(btn.dataset.delta);
        state.inventory[group] = Math.max(0, Number(state.inventory[group] || 0) + delta);
        saveState();
        renderAll();
      });
    });
  }

  function handleRequestAction(id, action) {
    const req = state.requests.find((item) => item.id === id);
    if (!req || req.status !== "Pending") return;

    if (action === "approve") {
      const availableUnits = Number(state.inventory[req.bloodGroup] || 0);
      if (availableUnits < req.units) {
        showToast(`Insufficient ${req.bloodGroup} stock (${availableUnits} available, ${req.units} requested).`, "error");
        return;
      }
      state.inventory[req.bloodGroup] = availableUnits - req.units;
      req.status = "Approved";
      showToast(`Approved request #${req.id} and deducted ${req.units} unit(s) of ${req.bloodGroup}.`, "success");
    } else {
      req.status = "Rejected";
      showToast(`Marked request #${req.id} as Rejected.`, "success");
    }

    saveState();
    renderAll();
  }

  function switchView(viewName, portalTab) {
    const views = document.querySelectorAll(".view");
    const target = document.getElementById(`view-${viewName}`) ? viewName : "home";

    views.forEach((section) => {
      const active = section.dataset.view === target;
      section.hidden = !active;
      section.classList.toggle("is-active", active);
    });

    document.querySelectorAll(".main-nav a[data-nav]").forEach((link) => {
      link.classList.toggle("is-active", link.dataset.nav === target);
    });

    const nav = document.getElementById("main-nav");
    const toggle = document.querySelector(".nav-toggle");
    nav.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");

    if (target === "portal" && portalTab) {
      switchPortalTab(portalTab);
    }

    if (location.hash !== `#${target}`) {
      history.replaceState(null, "", `#${target}`);
    }
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function switchPortalTab(tabName) {
    document.querySelectorAll(".portal-tab").forEach((tab) => {
      const active = tab.dataset.tab === tabName;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });

    document.querySelectorAll(".portal-panel").forEach((panel) => {
      const active = panel.id === `tab-${tabName}`;
      panel.hidden = !active;
      panel.classList.toggle("is-active", active);
    });
  }

  function renderAll() {
    renderStats();
    renderCompatibility();
    renderInventory();
    renderDonors();
    renderRequests();
    renderAdminStockControls();
  }

  function bindEvents() {
    const toggle = document.querySelector(".nav-toggle");
    const nav = document.getElementById("main-nav");
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    document.querySelectorAll("[data-nav]").forEach((link) => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        switchView(link.dataset.nav, link.dataset.portalTab);
      });
    });

    document.querySelectorAll(".portal-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchPortalTab(tab.dataset.tab));
    });

    document.querySelectorAll("#inventory-filter .chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        selectedInventoryFilter = chip.dataset.status;
        document.querySelectorAll("#inventory-filter .chip").forEach((c) => c.classList.toggle("is-active", c === chip));
        renderInventory();
      });
    });

    document.getElementById("donor-search-form").addEventListener("submit", (e) => {
      e.preventDefault();
      renderDonors();
    });

    document.getElementById("reset-donor-search").addEventListener("click", () => {
      document.getElementById("search-blood-group").value = "";
      document.getElementById("search-city").value = "";
      document.getElementById("search-availability").value = "available";
      renderDonors();
    });

    document.getElementById("donor-register-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const form = e.target;
      const data = new FormData(form);
      const donor = {
        id: Date.now(),
        name: String(data.get("name") || "").trim(),
        bloodGroup: String(data.get("bloodGroup")),
        age: Number(data.get("age")),
        city: String(data.get("city") || "").trim(),
        available: form.elements.available.checked
      };
      if (!donor.name || !donor.city) return;

      state.donors.unshift(donor);
      saveState();
      renderAll();
      form.reset();
      form.elements.age.value = "26";
      form.elements.available.checked = true;
      showToast(`${donor.name} (${donor.bloodGroup}) added to the donor directory.`, "success");
    });

    document.getElementById("blood-request-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const form = e.target;
      const data = new FormData(form);
      const req = {
        id: Math.floor(100 + Math.random() * 900),
        requester: String(data.get("requester") || "").trim(),
        bloodGroup: String(data.get("bloodGroup")),
        units: Number(data.get("units")),
        city: String(data.get("city") || "").trim(),
        urgency: String(data.get("urgency")),
        notes: String(data.get("notes") || "").trim(),
        status: "Pending"
      };
      if (!req.requester || !req.city) return;

      state.requests.unshift(req);
      saveState();
      renderAll();
      form.reset();
      form.elements.units.value = "2";
      showToast(`Blood request #${req.id} submitted for review.`, "success");
    });

    document.getElementById("contact-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const form = e.target;
      const data = new FormData(form);
      state.messages.unshift({
        id: Date.now(),
        name: String(data.get("name") || "").trim(),
        email: String(data.get("email") || "").trim(),
        message: String(data.get("message") || "").trim()
      });
      saveState();
      renderStats();
      form.reset();
      showToast("Your message has been recorded locally. Thank you for reaching out!", "success");
    });

    document.getElementById("reset-demo-data").addEventListener("click", () => {
      state = structuredClone(DEFAULT_STATE);
      saveState();
      renderAll();
      showToast("Demonstration data restored to defaults.", "success");
    });

    window.addEventListener("hashchange", () => {
      const hash = location.hash.replace("#", "") || "home";
      switchView(hash);
    });
  }

  function initScrollReveal() {
    const targets = document.querySelectorAll(".feature-card, .step, .compat-box, .cta-band, .trust-strip");
    targets.forEach((el, idx) => {
      el.classList.add("reveal-item");
      el.style.transitionDelay = `${(idx % 3) * 80}ms`;
    });

    if (!("IntersectionObserver" in window)) {
      targets.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.14 }
    );

    targets.forEach((el) => observer.observe(el));
  }

  function playEntranceAnimation() {
    const overlay = document.getElementById("entrance-overlay");
    const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const finishEntrance = () => {
      document.body.classList.remove("is-entering");
      document.body.classList.add("is-entered");
      if (overlay) {
        overlay.classList.add("is-leaving");
        setTimeout(() => overlay.remove(), 600);
      }
    };

    if (reducedMotion || !overlay) {
      finishEntrance();
      return;
    }

    setTimeout(finishEntrance, 1350);
  }

  populateBloodSelects();
  bindEvents();
  renderAll();
  initScrollReveal();

  const initialView = location.hash.replace("#", "") || "home";
  switchView(initialView);
  playEntranceAnimation();
})();
