import { api, getToken, setToken } from "./api.js";
import { esc, renderAvatar, state } from "./state.js";
import { icons } from "./icons.js";
import { renderAuthScreen } from "./components/auth.js";
import { renderProfileForm } from "./components/onboarding.js";
import { renderDashboardView } from "./components/dashboard.js";
import { renderScheduleView } from "./components/schedule.js";
import { renderFriendsView } from "./components/friends.js";
import { renderChatView, stopChatPolling } from "./components/chat.js";
import { renderComplaintsView } from "./components/complaints.js";
import { renderProfileView } from "./components/profile.js";
import { toast } from "./components/toast.js";

const ROUTE_META = {
  dashboard: { label: "Dashboard", title: "Campus Dashboard", sub: "Live LNMIIT sports activity, lobbies, and court alerts" },
  schedule: { label: "Courts & Slots", title: "Courts & Time Slots", sub: "6:00 AM – 10:45 PM · Willing-to-play matchmaking & booking" },
  friends: { label: "Players & Friends", title: "Players & Friends", sub: "Search by sport, skill level, or hostel/wing" },
  chat: { label: "Chats", title: "Campus Chats", sub: "Public Lounge, sport rooms, private groups & friend DMs" },
  complaints: { label: "Issues Board", title: "Facility & Equipment Issues", sub: "Live complaints auto-linked to court booking slots" },
  profile: { label: "Profile", title: "My Sports Profile", sub: "Student ID, hostel/wing, and declared sport skill levels" },
};

const appRoot = document.getElementById("app");

function updateBadgesDOM() {
  const map = {
    friends: state.badges.pending_incoming,
    chat: state.badges.unread_messages,
    complaints: state.badges.active_issues,
  };
  document.querySelectorAll("[data-nav-badge]").forEach((el) => {
    const key = el.dataset.navBadge;
    const count = Number(map[key] || 0);
    if (count > 0) {
      el.textContent = count;
      el.classList.remove("hidden");
    } else {
      el.classList.add("hidden");
    }
  });
}

function renderShell() {
  const rm = ROUTE_META[state.route] || ROUTE_META.dashboard;
  const navOrder = [
    ["dashboard", icons.home, "Dashboard"],
    ["schedule", icons.calendar, "Courts & Slots"],
    ["friends", icons.users, "Friends"],
    ["chat", icons.chat, "Chats"],
    ["complaints", icons.alert, "Issues"],
    ["profile", icons.user, "Profile"],
  ];

  appRoot.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar" aria-label="Primary navigation">
        <div class="brand">
          <div class="brand-mark">SC</div>
          <div class="brand-text">
            <strong>LNMIIT SportsConnect</strong>
            <span>Campus Sports Hub</span>
          </div>
        </div>
        <nav class="nav-list">
          ${navOrder.map(([key, icon, label]) => `
            <button type="button" class="nav-item ${state.route === key ? "active" : ""}" data-route="${key}">
              ${icon}
              <span>${label}</span>
              ${["friends", "chat", "complaints"].includes(key)
                ? `<span class="nav-badge ${key === "complaints" ? "warn" : ""} hidden" data-nav-badge="${key}">0</span>`
                : ""}
            </button>
          `).join("")}
        </nav>
        <div class="sidebar-footer">
          <div class="sidebar-user">
            ${renderAvatar(state.user, "avatar-sm")}
            <div class="sidebar-user-meta">
              <strong>${esc(state.user.full_name)}</strong>
              <span>${esc(state.user.hostel)} · ${esc(state.user.batch)}</span>
            </div>
          </div>
          <button type="button" class="logout-btn" id="logout-btn">${icons.logout} Sign Out</button>
        </div>
      </aside>

      <div class="main-area">
        <header class="topbar">
          <div class="topbar-title">
            <h1 id="topbar-title">${esc(rm.title)}</h1>
            <p id="topbar-sub">${esc(rm.sub)}</p>
          </div>
          <div class="topbar-actions">
            <button type="button" class="btn btn-secondary btn-sm" id="topbar-report-btn">${icons.alert} Report Issue</button>
            <button type="button" class="btn btn-primary btn-sm" id="topbar-book-btn">${icons.calendar} Find a Slot</button>
          </div>
        </header>
        <main class="content" id="view-root"></main>
      </div>

      <nav class="mobile-nav" aria-label="Mobile navigation">
        ${navOrder.slice(0, 5).map(([key, icon, label]) => `
          <button type="button" class="mobile-nav-btn ${state.route === key ? "active" : ""}" data-route="${key}">
            ${icon}
            <span>${label}</span>
          </button>
        `).join("")}
      </nav>
    </div>
  `;

  appRoot.querySelectorAll("[data-route]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.route));
  });
  appRoot.querySelector("#topbar-report-btn").addEventListener("click", () => navigate("complaints", { openReport: true }));
  appRoot.querySelector("#topbar-book-btn").addEventListener("click", () => navigate("schedule"));
  appRoot.querySelector("#logout-btn").addEventListener("click", async () => {
    stopChatPolling();
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    setToken("");
    state.user = null;
    state.route = "dashboard";
    startAuth();
    toast("Signed out cleanly.");
  });
  updateBadgesDOM();
}

async function navigate(route, options = {}) {
  stopChatPolling();
  state.route = ROUTE_META[route] ? route : "dashboard";
  const rm = ROUTE_META[state.route];

  if (!document.getElementById("view-root")) {
    renderShell();
  } else {
    document.querySelectorAll("[data-route]").forEach((el) => {
      el.classList.toggle("active", el.dataset.route === state.route);
    });
    const t = document.getElementById("topbar-title");
    const s = document.getElementById("topbar-sub");
    if (t) t.textContent = rm.title;
    if (s) s.textContent = rm.sub;
  }

  const viewRoot = document.getElementById("view-root");
  if (!viewRoot) return;

  if (state.route === "dashboard") {
    await renderDashboardView(viewRoot, { navigate });
  } else if (state.route === "schedule") {
    await renderScheduleView(viewRoot, { navigate });
  } else if (state.route === "friends") {
    await renderFriendsView(viewRoot, { navigate, onBadgeChange: updateBadgesDOM });
  } else if (state.route === "chat") {
    await renderChatView(viewRoot, { onBadgeChange: updateBadgesDOM });
  } else if (state.route === "complaints") {
    await renderComplaintsView(viewRoot, {
      openReport: Boolean(options.openReport),
      onBadgeChange: updateBadgesDOM,
    });
  } else if (state.route === "profile") {
    renderProfileView(viewRoot, {
      onProfileUpdated: () => {
        renderShell();
        navigate("profile");
      },
    });
  }
  updateBadgesDOM();
}

function showOnboarding() {
  stopChatPolling();
  appRoot.innerHTML = `
    <div style="min-height:100vh;padding:36px 20px;background:var(--bg);">
      <div class="flex items-center justify-center gap-3 mb-4">
        <div class="brand-mark">SC</div>
        <strong style="font-size:18px;color:var(--navy-900);">LNMIIT SportsConnect</strong>
      </div>
      <div id="onboarding-slot"></div>
    </div>
  `;
  renderProfileForm(document.getElementById("onboarding-slot"), {
    user: state.user,
    meta: state.meta,
    isOnboarding: true,
    onSaved: async () => {
      state.meta = await api("/api/meta");
      renderShell();
      await navigate("dashboard");
    },
  });
}

async function onAuthenticated(user) {
  state.user = user;
  state.meta = await api("/api/meta");
  if (!state.scheduleFilters.date) {
    state.scheduleFilters.date = state.meta.today;
  }
  if (!user.is_onboarded) {
    showOnboarding();
  } else {
    renderShell();
    await navigate("dashboard");
  }
}

async function startAuth() {
  await renderAuthScreen(appRoot, { onAuthenticated });
}

async function bootstrap() {
  try {
    state.meta = await api("/api/meta");
    state.scheduleFilters.date = state.meta.today;
  } catch (err) {
    appRoot.innerHTML = `<div style="padding:40px;max-width:520px;margin:60px auto;" class="card card-pad"><h2>Unable to connect to SportsConnect API</h2><p class="text-muted">${esc(err.message)}</p></div>`;
    return;
  }

  const token = getToken();
  if (token) {
    try {
      const me = await api("/api/auth/me");
      await onAuthenticated(me.user);
      return;
    } catch {
      setToken("");
    }
  }
  await startAuth();
}

bootstrap();
