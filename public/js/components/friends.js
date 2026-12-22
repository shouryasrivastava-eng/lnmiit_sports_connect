import { api } from "../api.js";
import { esc, renderAvatar, skillBadgeClass, state } from "../state.js";
import { icons } from "../icons.js";
import { toast } from "./toast.js";

export async function renderFriendsView(container, { navigate, onBadgeChange }) {
  let activeTab = "discover"; // discover | friends | requests
  const filters = { q: "", sport: "", level: "", hostel: "" };

  async function refresh() {
    const [friendsData, dirData] = await Promise.all([
      api("/api/friends"),
      api(`/api/students?${new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString()}`),
    ]);
    state.badges.pending_incoming = friendsData.incoming.length;
    if (onBadgeChange) onBadgeChange();

    const renderStudentCard = (s, actionsHtml) => `
      <div class="player-card">
        <div class="player-head">
          ${renderAvatar(s)}
          <div style="min-width:0;flex:1;">
            <div class="flex items-center justify-between gap-2">
              <strong>${esc(s.full_name)}</strong>
              ${s.friend_status === "friends" ? `<span class="badge badge-indigo">Friend</span>` : ""}
            </div>
            <small>${esc(s.hostel)} · ${esc(s.batch)} ${esc(s.branch)}${s.roll_number ? ` · ${esc(s.roll_number)}` : ""}</small>
          </div>
        </div>
        ${s.bio ? `<p class="text-sm text-muted" style="margin:0;">${esc(s.bio)}</p>` : ""}
        <div class="sport-tags">
          ${(s.sports || []).length
            ? s.sports.map((sp) => `<span class="badge ${skillBadgeClass(sp.skill_level)}">${esc(sp.sport)} · ${esc(sp.skill_level.split("/")[0])}</span>`).join("")
            : `<span class="badge badge-slate">No sports listed yet</span>`}
        </div>
        <div class="player-actions">
          ${actionsHtml}
        </div>
      </div>
    `;

    let bodyHtml = "";
    if (activeTab === "discover") {
      bodyHtml = `
        <div class="filter-bar">
          <div class="filter-row">
            <input id="fr-search" class="input" style="min-width:220px;flex:1;" placeholder="Search by name, roll no, branch, or bio..." value="${esc(filters.q)}" />
            <select id="fr-sport" class="select">
              <option value="">All Sports</option>
              ${state.meta.sports.map((s) => `<option value="${esc(s)}" ${filters.sport === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
            </select>
            <select id="fr-level" class="select">
              <option value="">Any Skill Level</option>
              ${state.meta.skill_levels.map((l) => `<option value="${esc(l)}" ${filters.level === l ? "selected" : ""}>${esc(l)}</option>`).join("")}
            </select>
            <select id="fr-hostel" class="select">
              <option value="">All Hostels / Wings</option>
              ${state.meta.hostels.map((h) => `<option value="${esc(h)}" ${filters.hostel === h ? "selected" : ""}>${esc(h)}</option>`).join("")}
            </select>
            <button type="button" class="btn btn-primary btn-sm" id="fr-apply">${icons.search} Filter</button>
          </div>
        </div>
        ${dirData.students.length ? `
          <div class="player-grid">
            ${dirData.students.map((s) => {
              let actions = "";
              if (s.friend_status === "friends") {
                actions = `
                  <button class="btn btn-primary btn-sm" data-dm="${s.id}">${icons.chat} Message</button>
                  <button class="btn btn-ghost btn-sm" data-unfriend="${s.id}">Remove</button>
                `;
              } else if (s.friend_status === "pending_sent") {
                actions = `
                  <span class="badge badge-amber">Request Sent</span>
                  <button class="btn btn-ghost btn-sm" data-respond="${s.request_id}" data-action="cancel">Cancel</button>
                `;
              } else if (s.friend_status === "pending_received") {
                actions = `
                  <button class="btn btn-primary btn-sm" data-respond="${s.request_id}" data-action="accept">${icons.check} Accept</button>
                  <button class="btn btn-danger btn-sm" data-respond="${s.request_id}" data-action="reject">Reject</button>
                `;
              } else {
                actions = `<button class="btn btn-navy btn-sm" data-add="${s.id}">${icons.plus} Add Friend</button>`;
              }
              return renderStudentCard(s, actions);
            }).join("")}
          </div>
        ` : `<div class="card empty-state"><h4>No matching students found</h4><p>Try broadening your sport, skill level, or hostel filter.</p></div>`}
      `;
    } else if (activeTab === "friends") {
      bodyHtml = friendsData.friends.length
        ? `
          <div class="player-grid">
            ${friendsData.friends.map((s) => renderStudentCard(
              { ...s, friend_status: "friends" },
              `
                <button class="btn btn-primary btn-sm" data-dm="${s.id}">${icons.chat} Direct Message</button>
                <button class="btn btn-ghost btn-sm" data-unfriend="${s.id}">Remove Friend</button>
              `
            )).join("")}
          </div>
        `
        : `<div class="card empty-state"><h4>No friends yet</h4><p>Head to Discover Students to connect with teammates across hostels and sports.</p></div>`;
    } else {
      bodyHtml = `
        <div class="dash-grid">
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Incoming Requests (${friendsData.incoming.length})</h3>
                <p>Students wanting to connect with you</p>
              </div>
            </div>
            <div class="card-body">
              ${friendsData.incoming.length ? friendsData.incoming.map((r) => `
                <div class="list-item">
                  <div class="flex items-center gap-3">
                    ${renderAvatar(r)}
                    <div>
                      <strong style="color:var(--navy-900);">${esc(r.full_name)}</strong>
                      <div class="text-xs text-muted">${esc(r.hostel)} · ${esc(r.batch)} ${esc(r.branch)}</div>
                    </div>
                  </div>
                  <div class="flex items-center gap-2">
                    <button class="btn btn-primary btn-sm" data-respond="${r.request_id}" data-action="accept">Accept</button>
                    <button class="btn btn-danger btn-sm" data-respond="${r.request_id}" data-action="reject">Reject</button>
                  </div>
                </div>
              `).join("") : `<p class="text-sm text-muted">No incoming friend requests.</p>`}
            </div>
          </div>
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Sent Requests (${friendsData.outgoing.length})</h3>
                <p>Waiting for teammates to accept</p>
              </div>
            </div>
            <div class="card-body">
              ${friendsData.outgoing.length ? friendsData.outgoing.map((r) => `
                <div class="list-item">
                  <div class="flex items-center gap-3">
                    ${renderAvatar(r)}
                    <div>
                      <strong style="color:var(--navy-900);">${esc(r.full_name)}</strong>
                      <div class="text-xs text-muted">${esc(r.hostel)} · ${esc(r.batch)} ${esc(r.branch)}</div>
                    </div>
                  </div>
                  <button class="btn btn-ghost btn-sm" data-respond="${r.request_id}" data-action="cancel">Cancel</button>
                </div>
              `).join("") : `<p class="text-sm text-muted">No pending outgoing requests.</p>`}
            </div>
          </div>
        </div>
      `;
    }

    container.innerHTML = `
      <div class="tabs-bar">
        <button class="tab-btn ${activeTab === "discover" ? "active" : ""}" data-tab="discover">Discover Students</button>
        <button class="tab-btn ${activeTab === "friends" ? "active" : ""}" data-tab="friends">
          My Friends <span class="badge badge-navy">${friendsData.friends.length}</span>
        </button>
        <button class="tab-btn ${activeTab === "requests" ? "active" : ""}" data-tab="requests">
          Requests ${friendsData.incoming.length ? `<span class="badge badge-rose">${friendsData.incoming.length}</span>` : ""}
        </button>
      </div>
      ${bodyHtml}
    `;

    container.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.tab;
        refresh();
      });
    });

    const applyBtn = container.querySelector("#fr-apply");
    if (applyBtn) {
      const doFilter = () => {
        filters.q = container.querySelector("#fr-search").value.trim();
        filters.sport = container.querySelector("#fr-sport").value;
        filters.level = container.querySelector("#fr-level").value;
        filters.hostel = container.querySelector("#fr-hostel").value;
        refresh();
      };
      applyBtn.addEventListener("click", doFilter);
      container.querySelector("#fr-search").addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          doFilter();
        }
      });
      ["#fr-sport", "#fr-level", "#fr-hostel"].forEach((sel) => {
        container.querySelector(sel).addEventListener("change", doFilter);
      });
    }

    container.querySelectorAll("[data-add]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api("/api/friends/request", {
            method: "POST",
            body: { receiver_id: Number(btn.dataset.add) },
          });
          toast("Friend request sent!");
          refresh();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    container.querySelectorAll("[data-respond]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          const action = btn.dataset.action;
          await api("/api/friends/respond", {
            method: "POST",
            body: { request_id: Number(btn.dataset.respond), action },
          });
          toast(action === "accept" ? "You're now friends!" : action === "reject" ? "Request declined." : "Request cancelled.");
          refresh();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    container.querySelectorAll("[data-unfriend]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api(`/api/friends/${btn.dataset.unfriend}`, { method: "DELETE" });
          toast("Friend removed.");
          refresh();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    container.querySelectorAll("[data-dm]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          const res = await api("/api/chats/dm", {
            method: "POST",
            body: { peer_user_id: Number(btn.dataset.dm) },
          });
          state.activeChatChannelId = res.id;
          navigate("chat");
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  container.innerHTML = `<div class="card card-pad text-muted">Loading campus students...</div>`;
  try {
    await refresh();
  } catch (err) {
    container.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
  }
}
