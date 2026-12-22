import { api } from "../api.js";
import { esc, formatShortDate, formatTimeAgo, severityBadgeClass, skillBadgeClass, state } from "../state.js";
import { icons } from "../icons.js";

export async function renderDashboardView(container, { navigate }) {
  container.innerHTML = `<div class="card card-pad text-muted">Loading campus sports pulse...</div>`;
  try {
    const data = await api("/api/dashboard");
    state.badges.pending_incoming = data.stats.pending_incoming;
    state.badges.unread_messages = data.stats.unread_messages;
    state.badges.active_issues = data.stats.active_issues;

    const firstName = (state.user.full_name || "Player").split(" ")[0];
    const sportsTags = (state.user.sports || [])
      .map((s) => `<span class="badge badge-teal" style="background:rgba(255,255,255,0.14);border-color:rgba(255,255,255,0.22);color:#fff;">${esc(s.sport)} · ${esc(s.skill_level)}</span>`)
      .join("");

    container.innerHTML = `
      <div class="dash-welcome">
        <div>
          <h2>Ready to play, ${esc(firstName)}?</h2>
          <p>${esc(state.user.hostel)} · ${esc(state.user.batch)} ${esc(state.user.branch)} · Courts open <strong>6:00 AM – 10:45 PM</strong> (last 45-min closing slot at 22:00)</p>
          ${sportsTags ? `<div class="flex flex-wrap gap-2 mt-2">${sportsTags}</div>` : ""}
        </div>
        <div class="flex flex-wrap gap-2">
          <button class="btn btn-primary" id="dash-go-schedule">${icons.calendar} Browse Courts &amp; Slots</button>
          <button class="btn btn-secondary" id="dash-go-issue" style="background:rgba(255,255,255,0.12);border-color:rgba(255,255,255,0.25);color:#fff;">${icons.alert} Report Issue</button>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div>
            <span class="label">Players Interested Today</span>
            <strong class="val tabular">${data.stats.players_today}</strong>
            <small>Across ${data.stats.total_courts} campus courts &amp; tables</small>
          </div>
          <div class="kpi-icon" style="background:var(--teal-50);color:var(--teal-700);">${icons.users}</div>
        </div>
        <div class="kpi-card">
          <div>
            <span class="label">Open Match Lobbies</span>
            <strong class="val tabular">${data.stats.open_lobbies}</strong>
            <small>Tap to join or waitlist</small>
          </div>
          <div class="kpi-icon" style="background:var(--sky-50);color:var(--sky-700);">${icons.trophy}</div>
        </div>
        <div class="kpi-card">
          <div>
            <span class="label">Campus Friends</span>
            <strong class="val tabular">${data.stats.friends_count}</strong>
            <small>${data.stats.pending_incoming ? `${data.stats.pending_incoming} pending request(s)` : "No pending requests"}</small>
          </div>
          <div class="kpi-icon" style="background:var(--indigo-50);color:var(--indigo-700);">${icons.chat}</div>
        </div>
        <div class="kpi-card">
          <div>
            <span class="label">Active Facility Alerts</span>
            <strong class="val tabular">${data.stats.active_issues}</strong>
            <small>Auto-shown on court slots</small>
          </div>
          <div class="kpi-icon" style="background:var(--rose-50);color:var(--rose-700);">${icons.alert}</div>
        </div>
      </div>

      <div class="dash-grid">
        <div style="display:flex;flex-direction:column;gap:20px;">
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Upcoming Campus Lobbies</h3>
                <p>Active matches you can jump into right now</p>
              </div>
              <button class="btn btn-secondary btn-sm" id="dash-see-all-lobbies">View Grid</button>
            </div>
            <div class="card-body">
              ${data.hot_lobbies.length ? data.hot_lobbies.map((l) => `
                <div class="list-item">
                  <div style="min-width:0;">
                    <div class="flex items-center flex-wrap gap-2">
                      <strong style="color:var(--navy-900);">${esc(l.title)}</strong>
                      <span class="badge ${skillBadgeClass(l.skill_level)}">${esc(l.skill_level)}</span>
                      ${l.is_closing ? `<span class="badge badge-amber">45-min closing</span>` : ""}
                      ${l.status === "full" ? `<span class="badge badge-rose">Full</span>` : `<span class="badge badge-teal">Open</span>`}
                    </div>
                    <div class="text-xs text-muted mt-2 tabular">
                      ${esc(l.court_name)} · ${esc(formatShortDate(l.slot_date))} · ${esc(l.slot_label)} · Hosted by ${esc(l.host_name)}
                    </div>
                  </div>
                  <div class="flex items-center gap-2">
                    <span class="badge badge-navy tabular">${l.player_count}/${l.max_players}</span>
                    <button class="btn btn-secondary btn-sm" data-open-court="${l.court_id}" data-open-date="${esc(l.slot_date)}">Open</button>
                  </div>
                </div>
              `).join("") : `<div class="empty-state"><p>No lobbies created yet. Head to Courts &amp; Slots to start one!</p></div>`}
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <div>
                <h3>My Upcoming Slots</h3>
                <p>Matches you're hosting, playing, or waitlisted for</p>
              </div>
            </div>
            <div class="card-body">
              ${data.my_lobbies.length ? data.my_lobbies.map((l) => `
                <div class="list-item">
                  <div>
                    <div class="flex items-center flex-wrap gap-2">
                      <strong style="color:var(--navy-900);">${esc(l.title)}</strong>
                      <span class="badge ${l.my_role === "host" ? "badge-indigo" : l.my_role === "waitlist" ? "badge-amber" : "badge-emerald"}">${esc(l.my_role)}</span>
                    </div>
                    <div class="text-xs text-muted mt-2 tabular">
                      ${esc(l.court_name)} · ${esc(formatShortDate(l.slot_date))} · ${esc(l.slot_label)}
                    </div>
                  </div>
                  <button class="btn btn-ghost btn-sm" data-open-court="${l.court_id}" data-open-date="${esc(l.slot_date)}">Details</button>
                </div>
              `).join("") : `
                <div class="empty-state" style="padding:22px 12px;">
                  <p>You haven't joined any lobbies yet. Pick a court &amp; time slot to get started!</p>
                </div>
              `}
            </div>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:20px;">
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Active Facility Warnings</h3>
                <p>Open &amp; in-review issues surfaced on booking slots</p>
              </div>
              <button class="btn btn-secondary btn-sm" id="dash-view-issues">All Issues</button>
            </div>
            <div class="card-body">
              ${data.active_alerts.length ? data.active_alerts.map((a) => `
                <div class="list-item" style="align-items:flex-start;">
                  <div>
                    <div class="flex items-center flex-wrap gap-2">
                      <span class="badge ${severityBadgeClass(a.severity)}">${esc(a.severity)}</span>
                      <span class="badge badge-slate">${esc(a.status)}</span>
                    </div>
                    <strong style="display:block;margin-top:5px;font-size:13px;color:var(--navy-900);">${esc(a.title)}</strong>
                    <span class="text-xs text-muted">${esc(a.court_name)} · ${esc(formatTimeAgo(a.created_at))}</span>
                  </div>
                </div>
              `).join("") : `<div class="empty-state" style="padding:20px;"><p>All campus courts look healthy right now!</p></div>`}
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <div>
                <h3>Quick Venue Access</h3>
                <p>Jump straight into Main Campus or Hostel B Wing</p>
              </div>
            </div>
            <div class="card-body">
              <div class="flex flex-wrap gap-2">
                <button class="pill-btn" data-quick-venue="Hostel B Wing">Hostel B Wing (1 Badm + 2 TT)</button>
                <button class="pill-btn" data-quick-sport="Badminton">Badminton (3 Main)</button>
                <button class="pill-btn" data-quick-sport="Basketball">Basketball (2)</button>
                <button class="pill-btn" data-quick-sport="Volleyball">Volleyball (2)</button>
                <button class="pill-btn" data-quick-sport="Tennis">Tennis (1)</button>
                <button class="pill-btn" data-quick-sport="Squash">Squash (1)</button>
                <button class="pill-btn" data-quick-sport="Football">Football (1)</button>
                <button class="pill-btn" data-quick-sport="Cricket">Cricket (1)</button>
                <button class="pill-btn" data-quick-sport="Table Tennis">Table Tennis (3 Main)</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    container.querySelector("#dash-go-schedule").addEventListener("click", () => navigate("schedule"));
    container.querySelector("#dash-see-all-lobbies").addEventListener("click", () => navigate("schedule"));
    container.querySelector("#dash-go-issue").addEventListener("click", () => navigate("complaints", { openReport: true }));
    container.querySelector("#dash-view-issues").addEventListener("click", () => navigate("complaints"));

    container.querySelectorAll("[data-open-court]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scheduleFilters.date = btn.dataset.openDate || state.meta.today;
        state.scheduleFilters.court_id = btn.dataset.openCourt;
        state.scheduleFilters.sport = "";
        state.scheduleFilters.venue_group = "";
        navigate("schedule");
      });
    });

    container.querySelectorAll("[data-quick-venue]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scheduleFilters.venue_group = btn.dataset.quickVenue;
        state.scheduleFilters.sport = "";
        state.scheduleFilters.court_id = "";
        navigate("schedule");
      });
    });

    container.querySelectorAll("[data-quick-sport]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scheduleFilters.sport = btn.dataset.quickSport;
        state.scheduleFilters.venue_group = "";
        state.scheduleFilters.court_id = "";
        navigate("schedule");
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
  }
}
