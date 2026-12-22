// Shared application state & formatting helpers.

export const state = {
  meta: null,
  user: null,
  route: "dashboard",
  badges: {
    pending_incoming: 0,
    unread_messages: 0,
    active_issues: 0,
  },
  scheduleFilters: {
    date: "",
    sport: "",
    venue_group: "",
    court_id: "",
    skill_level: "",
    quick: "all", // all | open | active | mine | issues
  },
  activeChatChannelId: null,
  pendingComplaintCourtId: null,
};

export function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function skillBadgeClass(level) {
  switch (level) {
    case "Varsity/Competitive":
      return "badge-indigo";
    case "Advanced":
      return "badge-teal";
    case "Intermediate":
      return "badge-sky";
    case "Beginner":
      return "badge-emerald";
    default:
      return "badge-slate";
  }
}

export function severityBadgeClass(sev) {
  switch (sev) {
    case "Critical":
      return "badge-rose";
    case "High":
      return "badge-amber";
    case "Medium":
      return "badge-amber";
    default:
      return "badge-sky";
  }
}

export function statusBadgeClass(status) {
  switch (status) {
    case "Open":
      return "badge-rose";
    case "In Review":
      return "badge-amber";
    case "Resolved":
      return "badge-emerald";
    default:
      return "badge-slate";
  }
}

export function addDays(baseIsoDate, days) {
  const [y, m, d] = baseIsoDate.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  dt.setDate(dt.getDate() + days);
  const yy = dt.getFullYear();
  const mm = String(dt.getMonth() + 1).padStart(2, "0");
  const dd = String(dt.getDate()).padStart(2, "0");
  return `${yy}-${mm}-${dd}`;
}

export function formatShortDate(isoDate) {
  if (!isoDate) return "";
  const [y, m, d] = isoDate.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  return dt.toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

export function formatTimeAgo(isoStr) {
  if (!isoStr) return "";
  const ms = Date.now() - new Date(isoStr).getTime();
  if (Number.isNaN(ms)) return "";
  const mins = Math.floor(ms / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export function formatClock(isoStr) {
  if (!isoStr) return "";
  const dt = new Date(isoStr);
  if (Number.isNaN(dt.getTime())) return "";
  return dt.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
}

export function renderAvatar(user, sizeClass = "") {
  const bg = esc(user.avatar_color || user.sender_color || "#0d9488");
  const initials = esc(user.initials || user.sender_initials || "ST");
  return `<span class="avatar ${sizeClass}" style="background:${bg}">${initials}</span>`;
}
