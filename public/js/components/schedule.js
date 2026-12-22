import { api } from "../api.js";
import {
  addDays,
  esc,
  formatShortDate,
  renderAvatar,
  severityBadgeClass,
  skillBadgeClass,
  state,
} from "../state.js";
import { icons } from "../icons.js";
import { closeModal, openModal } from "./modal.js";
import { toast } from "./toast.js";

export async function renderScheduleView(container, { navigate }) {
  const f = state.scheduleFilters;
  if (!f.date) f.date = state.meta.today;

  async function loadAndRender() {
    const params = new URLSearchParams({ date: f.date });
    if (f.sport) params.set("sport", f.sport);
    if (f.venue_group) params.set("venue_group", f.venue_group);
    if (f.court_id) params.set("court_id", f.court_id);
    if (f.skill_level) params.set("skill_level", f.skill_level);

    const data = await api(`/api/schedule?${params.toString()}`);
    const allCourts = state.meta.courts || [];
    const availableCourtOptions = allCourts.filter(
      (c) =>
        (!f.sport || c.sport === f.sport) &&
        (!f.venue_group || c.venue_group === f.venue_group)
    );

    const today = state.meta.today;
    const tomorrow = addDays(today, 1);
    const dayAfter = addDays(today, 2);

    const venueSummaryHtml = (data.courts || [])
      .filter((c) => c.active_issue_count > 0)
      .map(
        (c) =>
          `<span class="badge ${severityBadgeClass(c.max_issue_severity)}">${icons.alert} ${esc(c.name)}: ${c.active_issue_count} active issue${c.active_issue_count > 1 ? "s" : ""}</span>`
      )
      .join("");

    container.innerHTML = `
      <div class="filter-bar">
        <div class="filter-row">
          <div class="flex items-center gap-2 flex-wrap">
            <button type="button" class="pill-btn ${f.date === today ? "active" : ""}" data-date-pill="${today}">Today</button>
            <button type="button" class="pill-btn ${f.date === tomorrow ? "active" : ""}" data-date-pill="${tomorrow}">Tomorrow</button>
            <button type="button" class="pill-btn ${f.date === dayAfter ? "active" : ""}" data-date-pill="${dayAfter}">${esc(formatShortDate(dayAfter))}</button>
            <input type="date" id="sch-date" class="input" value="${esc(f.date)}" aria-label="Select date" />
          </div>

          <select id="sch-sport" class="select" aria-label="Filter by sport">
            <option value="">All Sports</option>
            ${state.meta.sports.map((s) => `<option value="${esc(s)}" ${f.sport === s ? "selected" : ""}>${esc(state.meta.sport_display_names[s] || s)}</option>`).join("")}
          </select>

          <select id="sch-venue" class="select" aria-label="Filter by venue">
            <option value="">All Venues (Main + B Wing)</option>
            <option value="Main Campus" ${f.venue_group === "Main Campus" ? "selected" : ""}>Main Campus</option>
            <option value="Hostel B Wing" ${f.venue_group === "Hostel B Wing" ? "selected" : ""}>Hostel B Wing</option>
          </select>

          <select id="sch-court" class="select" aria-label="Filter by specific court">
            <option value="">All Courts / Tables</option>
            ${availableCourtOptions.map((c) => `<option value="${c.id}" ${String(f.court_id) === String(c.id) ? "selected" : ""}>${esc(c.name)}</option>`).join("")}
          </select>

          <select id="sch-skill" class="select" aria-label="Filter by skill level">
            <option value="">Any Skill Level</option>
            ${state.meta.skill_levels.map((sl) => `<option value="${esc(sl)}" ${f.skill_level === sl ? "selected" : ""}>${esc(sl)}</option>`).join("")}
          </select>

          <button type="button" class="btn btn-ghost btn-sm" id="sch-reset">Reset</button>
        </div>

        <div class="flex items-center justify-between flex-wrap gap-2">
          <div class="flex items-center flex-wrap gap-2">
            ${[
              ["all", "All Slots"],
              ["active", "With Players / Lobbies"],
              ["mine", "My Slots"],
              ["open", "Open Only"],
              ["issues", "Courts w/ Issues"],
            ].map(([k, lbl]) => `<button type="button" class="pill-btn ${f.quick === k ? "active" : ""}" data-quick="${k}" style="font-size:11.5px;padding:4px 10px;">${lbl}</button>`).join("")}
          </div>
          <div class="legend-row">
            <span><span class="legend-dot" style="background:#fff;border:1px solid #cbd5e1;"></span>Open</span>
            <span><span class="legend-dot" style="background:var(--teal-100);border:1px solid var(--teal-500);"></span>Willing Players</span>
            <span><span class="legend-dot" style="background:var(--sky-100);border:1px solid #38bdf8;"></span>Open Lobby</span>
            <span><span class="legend-dot" style="background:var(--rose-100);border:1px solid var(--rose-600);"></span>Full / Waitlist</span>
            <span><span class="legend-dot" style="background:var(--amber-600);"></span>Facility Warning</span>
          </div>
        </div>
      </div>

      ${venueSummaryHtml ? `
        <div class="alert-banner mb-3" style="align-items:center;flex-wrap:wrap;">
          <strong style="margin-right:4px;">Active court warnings:</strong>
          ${venueSummaryHtml}
        </div>
      ` : ""}

      ${data.courts.length === 0 ? `
        <div class="card empty-state">
          <h4>No courts match those filters</h4>
          <p>Try clearing the sport, venue, or court filter to see all 17 LNMIIT venues.</p>
          <button class="btn btn-primary btn-sm" id="sch-empty-reset">Show All Courts</button>
        </div>
      ` : `
        <div class="schedule-scroll">
          <table class="slot-table">
            <thead>
              <tr>
                <th class="time-col">
                  <div class="court-head">
                    <strong>Time Window</strong>
                    <small>6:00 AM – 10:45 PM</small>
                  </div>
                </th>
                ${data.courts.map((c) => `
                  <th>
                    <div class="court-head">
                      <div class="flex items-center justify-between gap-2">
                        <strong>${esc(c.name)}</strong>
                        ${c.active_issue_count > 0 ? `<span class="badge ${severityBadgeClass(c.max_issue_severity)}" title="${c.active_issue_count} active complaint(s)">⚠ ${c.active_issue_count}</span>` : ""}
                      </div>
                      <small>${esc(c.venue_group)} · Cap ${c.capacity}</small>
                    </div>
                  </th>
                `).join("")}
              </tr>
            </thead>
            <tbody>
              ${data.time_slots.map((ts) => `
                <tr class="${ts.is_closing ? "closing-row" : ""}">
                  <td class="time-cell tabular">
                    <div>${esc(ts.label)}</div>
                    <div class="text-xs text-muted" style="font-weight:500;">${esc(ts.display_12h)}</div>
                    ${ts.is_closing ? `<span class="closing-tag">45-min closing slot</span>` : ""}
                  </td>
                  ${data.courts.map((c) => {
                    const cell = data.slots[`${c.id}|${ts.slot_key}`];
                    let dimmed = false;
                    if (f.skill_level && !cell.matches_skill) dimmed = true;
                    if (f.quick === "active" && cell.interested_count === 0 && !cell.lobby) dimmed = true;
                    if (f.quick === "mine" && !cell.is_willing && !cell.is_in_lobby) dimmed = true;
                    if (f.quick === "open" && cell.state !== "open") dimmed = true;
                    if (f.quick === "issues" && !cell.has_issue) dimmed = true;

                    let statusText = "Open";
                    let statusClass = "text-muted";
                    if (cell.state === "full" || cell.state === "locked") {
                      statusText = cell.lobby && cell.lobby.waitlist_count ? `Full · WL ${cell.lobby.waitlist_count}` : "Full / Booked";
                      statusClass = "badge-rose";
                    } else if (cell.state === "lobby_open") {
                      statusText = `${cell.lobby.player_count}/${cell.lobby.max_players} Lobby`;
                      statusClass = "badge-sky";
                    } else if (cell.state === "interested") {
                      statusText = `${cell.interested_count} willing`;
                      statusClass = "badge-teal";
                    }

                    const subTitle = cell.lobby
                      ? esc(cell.lobby.title)
                      : cell.interested_count
                        ? cell.interested.slice(0, 2).map((p) => esc(p.full_name.split(" ")[0])).join(", ") + (cell.interested_count > 2 ? ` +${cell.interested_count - 2}` : "")
                        : "Click to join / host";

                    return `
                      <td>
                        <button
                          type="button"
                          class="slot-cell-btn state-${cell.state} ${dimmed ? "dimmed" : ""} ${cell.has_issue ? "has-issue" : ""} ${cell.is_willing || cell.is_in_lobby ? "is-mine" : ""}"
                          data-slot-court="${c.id}"
                          data-slot-key="${esc(ts.slot_key)}"
                        >
                          <div class="slot-cell-top">
                            <span class="badge ${statusClass}" style="padding:1px 6px;font-size:10px;">${esc(statusText)}</span>
                            ${cell.friend_count > 0 ? `<span class="badge badge-indigo" style="padding:1px 5px;font-size:9.5px;">${cell.friend_count} fr</span>` : ""}
                          </div>
                          <div class="slot-cell-title">${subTitle}</div>
                          <div class="slot-cell-meta">
                            <span>${cell.lobby ? esc(cell.lobby.skill_level) : cell.interested_count ? esc(cell.interested[0].skill_level.split("/")[0]) : "—"}</span>
                            ${cell.is_willing || cell.is_in_lobby ? `<span style="color:var(--teal-700);font-weight:700;">You</span>` : ""}
                          </div>
                        </button>
                      </td>
                    `;
                  }).join("")}
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `}
    `;

    // Wire filters
    container.querySelectorAll("[data-date-pill]").forEach((btn) => {
      btn.addEventListener("click", () => {
        f.date = btn.dataset.datePill;
        loadAndRender();
      });
    });
    container.querySelector("#sch-date").addEventListener("change", (e) => {
      f.date = e.target.value || today;
      loadAndRender();
    });
    container.querySelector("#sch-sport").addEventListener("change", (e) => {
      f.sport = e.target.value;
      f.court_id = "";
      loadAndRender();
    });
    container.querySelector("#sch-venue").addEventListener("change", (e) => {
      f.venue_group = e.target.value;
      f.court_id = "";
      loadAndRender();
    });
    container.querySelector("#sch-court").addEventListener("change", (e) => {
      f.court_id = e.target.value;
      loadAndRender();
    });
    container.querySelector("#sch-skill").addEventListener("change", (e) => {
      f.skill_level = e.target.value;
      loadAndRender();
    });
    container.querySelectorAll("[data-quick]").forEach((btn) => {
      btn.addEventListener("click", () => {
        f.quick = btn.dataset.quick;
        loadAndRender();
      });
    });
    const resetFilters = () => {
      f.sport = "";
      f.venue_group = "";
      f.court_id = "";
      f.skill_level = "";
      f.quick = "all";
      loadAndRender();
    };
    container.querySelector("#sch-reset").addEventListener("click", resetFilters);
    const emptyReset = container.querySelector("#sch-empty-reset");
    if (emptyReset) emptyReset.addEventListener("click", resetFilters);

    // Wire slot click modal
    container.querySelectorAll("[data-slot-court]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cid = Number(btn.dataset.slotCourt);
        const skey = btn.dataset.slotKey;
        const court = data.courts.find((c) => c.id === cid);
        const slotMeta = data.time_slots.find((t) => t.slot_key === skey);
        const cell = data.slots[`${cid}|${skey}`];
        if (!court || !slotMeta || !cell) return;
        openSlotDetailModal({
          court,
          slotMeta,
          cell,
          date: data.date,
          onMutate: loadAndRender,
          navigate,
        });
      });
    });
  }

  container.innerHTML = `<div class="card card-pad text-muted">Loading 6:00 AM – 10:45 PM schedule...</div>`;
  try {
    await loadAndRender();
  } catch (err) {
    container.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
  }
}

function openSlotDetailModal({ court, slotMeta, cell, date, onMutate, navigate }) {
  const mySportSkill =
    (state.user.sports || []).find((s) => s.sport === court.sport)?.skill_level ||
    "Intermediate";
  const myInterest = cell.interested.find((p) => p.is_self);
  const lobby = cell.lobby;

  const warningsHtml = (court.active_issues || []).length
    ? court.active_issues
        .map(
          (w) => `
          <div class="alert-banner ${w.severity === "Critical" ? "critical" : ""}">
            <span style="flex-shrink:0;margin-top:2px;">${icons.alert}</span>
            <div>
              <strong>${esc(w.severity)} · ${esc(w.status)}:</strong> ${esc(w.title)}
              <div class="text-xs" style="opacity:0.85;">Reported by ${esc(w.reporter_name)} · ${esc(w.category)}</div>
            </div>
          </div>`
        )
        .join("")
    : "";

  const lobbyHtml = lobby
    ? `
      <div class="card card-pad mb-3" style="background:var(--sky-50);border-color:#bae6fd;">
        <div class="flex items-center justify-between flex-wrap gap-2 mb-2">
          <div>
            <div class="flex items-center flex-wrap gap-2">
              <strong style="font-size:15px;color:var(--navy-900);">${esc(lobby.title)}</strong>
              <span class="badge ${skillBadgeClass(lobby.skill_level)}">${esc(lobby.skill_level)}</span>
              <span class="badge ${lobby.status === "full" ? "badge-rose" : "badge-emerald"}">${lobby.status === "full" ? "Full / Waitlist" : "Open Lobby"}</span>
            </div>
            <div class="text-xs text-muted mt-2">Hosted by ${esc(lobby.host_name)} · ${lobby.player_count}/${lobby.max_players} players${lobby.waitlist_count ? ` · ${lobby.waitlist_count} waitlisted` : ""}</div>
          </div>
          <div class="flex flex-wrap gap-2">
            ${lobby.my_role
              ? `<button class="btn btn-danger btn-sm" id="modal-leave-lobby">${lobby.my_role === "host" ? "Cancel Lobby" : "Leave"}</button>`
              : `<button class="btn btn-primary btn-sm" id="modal-join-lobby">${lobby.status === "full" ? "Join Waitlist" : "Join Lobby"}</button>`}
            <button class="btn btn-secondary btn-sm" id="modal-lobby-chat">${icons.chat} Group Chat</button>
          </div>
        </div>
        ${lobby.notes ? `<p class="text-sm" style="margin:6px 0 10px;color:var(--text-secondary);">${esc(lobby.notes)}</p>` : ""}
        <div class="flex flex-wrap gap-2">
          ${lobby.players.map((p) => `
            <span class="badge ${p.is_friend ? "badge-indigo" : "badge-navy"}" style="padding:4px 9px;">
              ${esc(p.full_name)} ${p.role === "host" ? "★" : ""} ${p.is_friend ? "· Friend" : ""}
            </span>
          `).join("")}
        </div>
        ${lobby.waitlist.length ? `
          <div class="mt-3 pt-2" style="border-top:1px dashed #93c5fd;">
            <span class="text-xs" style="font-weight:700;color:var(--amber-700);">Waitlist Queue (${lobby.waitlist.length}):</span>
            <div class="flex flex-wrap gap-2 mt-2">
              ${lobby.waitlist.map((w, i) => `<span class="badge badge-amber">#${i + 1} ${esc(w.full_name)}</span>`).join("")}
            </div>
          </div>
        ` : ""}
      </div>
    `
    : `
      <div class="card card-pad mb-3" style="background:var(--surface-muted);">
        <div class="flex items-center justify-between flex-wrap gap-2 mb-2">
          <strong style="color:var(--navy-900);">Create an Open Lobby / Book Slot</strong>
          <span class="text-xs text-muted">Prevents double-booking on this court &amp; window</span>
        </div>
        <form id="modal-create-lobby-form">
          <div class="form-grid-2">
            <div class="field">
              <label>Lobby Title</label>
              <input class="input" id="lob-title" placeholder="e.g. Evening Doubles Run" required />
            </div>
            <div class="field">
              <label>Target Skill Level</label>
              <select class="select" id="lob-skill">
                <option value="Any">Any Level</option>
                ${state.meta.skill_levels.map((sl) => `<option value="${esc(sl)}">${esc(sl)}</option>`).join("")}
              </select>
            </div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>Max Players (Court cap: ${court.capacity})</label>
              <input class="input" type="number" id="lob-max" min="2" max="${court.capacity}" value="${Math.min(court.capacity, 4)}" />
            </div>
            <div class="field">
              <label>Notes (optional)</label>
              <input class="input" id="lob-notes" placeholder="e.g. Bringing shuttles, 2 sets rotation" />
            </div>
          </div>
          <button type="submit" class="btn btn-navy btn-sm">${icons.plus} Create Open Lobby &amp; Lock Slot</button>
        </form>
      </div>
    `;

  const interestedHtml = `
    <div class="card card-pad mb-3">
      <div class="flex items-center justify-between flex-wrap gap-2 mb-3">
        <div>
          <strong style="color:var(--navy-900);">Willing to Play (${cell.interested.length})</strong>
          <div class="text-xs text-muted">Signal interest so teammates can find you</div>
        </div>
        ${myInterest ? `<button class="btn btn-danger btn-xs" id="modal-remove-interest">Remove My Interest</button>` : ""}
      </div>
      <form id="modal-interest-form" class="flex flex-wrap items-center gap-2 mb-3">
        <select id="int-skill" class="select" style="width:auto;padding:6px 9px;font-size:12px;">
          ${state.meta.skill_levels.map((sl) => `<option value="${esc(sl)}" ${(myInterest?.skill_level || mySportSkill) === sl ? "selected" : ""}>${esc(sl)}</option>`).join("")}
        </select>
        <input id="int-note" class="input" style="flex:1;min-width:160px;padding:6px 10px;font-size:12.5px;" value="${esc(myInterest?.note || "")}" placeholder="Optional note (e.g. bringing extra balls)" />
        <button type="submit" class="btn btn-primary btn-sm">${myInterest ? "Update" : "I'm Willing to Play"}</button>
      </form>
      ${cell.interested.length ? cell.interested.map((p) => `
        <div class="list-item" style="padding:9px 0;">
          <div class="flex items-center gap-3" style="min-width:0;">
            ${renderAvatar(p, "avatar-sm")}
            <div style="min-width:0;">
              <div class="flex items-center flex-wrap gap-2">
                <strong style="font-size:13px;color:var(--navy-900);">${esc(p.full_name)}${p.is_self ? " (You)" : ""}</strong>
                <span class="badge ${skillBadgeClass(p.skill_level)}">${esc(p.skill_level)}</span>
                ${p.is_friend ? `<span class="badge badge-indigo">Friend</span>` : ""}
                ${p.status === "waitlist" ? `<span class="badge badge-amber">Waitlist</span>` : ""}
              </div>
              <div class="text-xs text-muted">${esc(p.hostel)} · ${esc(p.batch)} ${esc(p.branch)}${p.note ? ` — "${esc(p.note)}"` : ""}</div>
            </div>
          </div>
          ${!p.is_self ? `
            <div class="flex items-center gap-2">
              ${p.friend_status === "friends"
                ? `<button class="btn btn-secondary btn-xs" data-dm-user="${p.user_id}">Message</button>`
                : p.friend_status === "none"
                  ? `<button class="btn btn-ghost btn-xs" data-add-friend="${p.user_id}">+ Friend</button>`
                  : `<span class="badge badge-slate">Pending</span>`}
            </div>
          ` : ""}
        </div>
      `).join("") : `<p class="text-sm text-muted" style="margin:4px 0;">Nobody marked willing yet — be the first!</p>`}
    </div>
  `;

  openModal({
    title: `${court.name} — ${slotMeta.label}`,
    subtitle: `${formatShortDate(date)} · ${slotMeta.display_12h}${slotMeta.is_closing ? " (45-min closing slot)" : ""} · ${court.venue_group} · Cap ${court.capacity}`,
    wide: true,
    bodyHtml: `
      ${warningsHtml}
      ${slotMeta.is_closing ? `<div class="alert-banner" style="background:var(--amber-50);"><span>${icons.clock}</span><div><strong>45-min Closing Slot:</strong> Courts close promptly at <strong>10:45 PM</strong> so players have time to wrap up.</div></div>` : ""}
      ${lobbyHtml}
      ${interestedHtml}
      <div class="flex items-center justify-between flex-wrap gap-2 text-xs text-muted">
        <span>${esc(court.surface_note)}</span>
        <button class="btn btn-warning btn-xs" id="modal-report-court">${icons.alert} Report Broken Equipment on This Court</button>
      </div>
    `,
    onMount(root) {
      root.querySelector("#modal-report-court").addEventListener("click", () => {
        closeModal();
        state.pendingComplaintCourtId = court.id;
        navigate("complaints", { openReport: true });
      });

      const intForm = root.querySelector("#modal-interest-form");
      intForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await api("/api/slots/interest", {
            method: "POST",
            body: {
              court_id: court.id,
              slot_date: date,
              slot_key: slotMeta.slot_key,
              skill_level: root.querySelector("#int-skill").value,
              note: root.querySelector("#int-note").value.trim(),
            },
          });
          toast(res.status === "waitlist" ? "Court is full — added to interest waitlist." : "Marked as Willing to Play!");
          closeModal();
          await onMutate();
        } catch (err) {
          toast(err.message, "error");
        }
      });

      const remBtn = root.querySelector("#modal-remove-interest");
      if (remBtn) {
        remBtn.addEventListener("click", async () => {
          try {
            await api(`/api/slots/interest?court_id=${court.id}&slot_date=${encodeURIComponent(date)}&slot_key=${encodeURIComponent(slotMeta.slot_key)}`, {
              method: "DELETE",
            });
            toast("Removed from slot interest.");
            closeModal();
            await onMutate();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      const lobForm = root.querySelector("#modal-create-lobby-form");
      if (lobForm) {
        lobForm.addEventListener("submit", async (e) => {
          e.preventDefault();
          try {
            await api("/api/lobbies", {
              method: "POST",
              body: {
                court_id: court.id,
                slot_date: date,
                slot_key: slotMeta.slot_key,
                title: root.querySelector("#lob-title").value.trim(),
                skill_level: root.querySelector("#lob-skill").value,
                max_players: Number(root.querySelector("#lob-max").value),
                notes: root.querySelector("#lob-notes").value.trim(),
              },
            });
            toast("Open lobby created!");
            closeModal();
            await onMutate();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      const joinBtn = root.querySelector("#modal-join-lobby");
      if (joinBtn) {
        joinBtn.addEventListener("click", async () => {
          try {
            const res = await api(`/api/lobbies/${lobby.id}/join`, { method: "POST" });
            toast(res.message || "Joined lobby!");
            closeModal();
            await onMutate();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      const leaveBtn = root.querySelector("#modal-leave-lobby");
      if (leaveBtn) {
        leaveBtn.addEventListener("click", async () => {
          try {
            const res = await api(`/api/lobbies/${lobby.id}/leave`, { method: "POST" });
            toast(res.lobby_cancelled ? "Lobby cancelled." : "Left lobby.");
            closeModal();
            await onMutate();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      const chatBtn = root.querySelector("#modal-lobby-chat");
      if (chatBtn) {
        chatBtn.addEventListener("click", async () => {
          try {
            const memberIds = lobby.players.map((p) => p.user_id);
            const res = await api("/api/chats/groups", {
              method: "POST",
              body: {
                name: `${court.short_name} · ${lobby.title}`.slice(0, 58),
                description: `Match coordination for ${court.name} on ${date} (${slotMeta.label}).`,
                member_ids: memberIds,
                initial_message: `Match chat started for "${lobby.title}" at ${court.name}, ${date} (${slotMeta.label}).`,
              },
            });
            state.activeChatChannelId = res.id;
            closeModal();
            toast("Group chat created for this lobby!");
            navigate("chat");
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      root.querySelectorAll("[data-add-friend]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await api("/api/friends/request", {
              method: "POST",
              body: { receiver_id: Number(btn.dataset.addFriend) },
            });
            btn.outerHTML = `<span class="badge badge-slate">Pending</span>`;
            toast("Friend request sent!");
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });

      root.querySelectorAll("[data-dm-user]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await api("/api/chats/dm", {
              method: "POST",
              body: { peer_user_id: Number(btn.dataset.dmUser) },
            });
            state.activeChatChannelId = res.id;
            closeModal();
            navigate("chat");
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    },
  });
}
