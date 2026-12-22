import { api } from "../api.js";
import {
  esc,
  formatTimeAgo,
  severityBadgeClass,
  state,
  statusBadgeClass,
} from "../state.js";
import { icons } from "../icons.js";
import { closeModal, openModal } from "./modal.js";
import { toast } from "./toast.js";

function renderPhotoBlock(c) {
  if (!c.photo_url) {
    return `<div class="complaint-photo-placeholder">${icons.camera} <span>No photo attached</span></div>`;
  }
  if (c.photo_url.startsWith("sample:")) {
    const labelMap = {
      "sample:tt-net": "Sample Preview · Detached TT net clamp",
      "sample:badminton-light": "Sample Preview · Flickering LED panel",
      "sample:basketball-rim": "Sample Preview · Bent hoop rim & torn net",
    };
    return `<div class="complaint-photo-placeholder" style="background:linear-gradient(135deg,#fff7ed 0%,#ffedd5 100%);color:#9a3412;">${icons.camera} <span>${esc(labelMap[c.photo_url] || "Attached photo placeholder")}</span></div>`;
  }
  return `<img class="complaint-photo" src="${esc(c.photo_url)}" alt="${esc(c.title)}" loading="lazy" />`;
}

export async function renderComplaintsView(container, { openReport = false, onBadgeChange }) {
  const filters = { status: "", severity: "", sport: "" };

  async function refresh() {
    const params = new URLSearchParams(Object.entries(filters).filter(([, v]) => v));
    const data = await api(`/api/complaints?${params.toString()}`);
    // Refresh meta so court warning counts stay synced across views
    state.meta = await api("/api/meta");
    const activeCount = (state.meta.courts || []).reduce((acc, c) => acc + c.active_issue_count, 0);
    state.badges.active_issues = activeCount;
    if (onBadgeChange) onBadgeChange();

    const list = data.complaints || [];
    const openN = list.filter((c) => c.status === "Open").length;
    const revN = list.filter((c) => c.status === "In Review").length;
    const resN = list.filter((c) => c.status === "Resolved").length;

    container.innerHTML = `
      <div class="filter-bar">
        <div class="flex items-center justify-between flex-wrap gap-3">
          <div class="flex items-center flex-wrap gap-2">
            <select id="cmp-status" class="select" aria-label="Filter by status">
              <option value="">All Statuses</option>
              ${state.meta.complaint_statuses.map((s) => `<option value="${esc(s)}" ${filters.status === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
            </select>
            <select id="cmp-sev" class="select" aria-label="Filter by severity">
              <option value="">All Severities</option>
              ${state.meta.complaint_severities.map((s) => `<option value="${esc(s)}" ${filters.severity === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
            </select>
            <select id="cmp-sport" class="select" aria-label="Filter by sport">
              <option value="">All Sports</option>
              ${state.meta.sports.map((s) => `<option value="${esc(s)}" ${filters.sport === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
            </select>
            <span class="badge badge-rose">${openN} Open</span>
            <span class="badge badge-amber">${revN} In Review</span>
            <span class="badge badge-emerald">${resN} Resolved</span>
          </div>
          <button type="button" class="btn btn-primary" id="cmp-open-report">${icons.alert} Report Broken Equipment</button>
        </div>
      </div>

      ${list.length ? `
        <div class="complaint-grid">
          ${list.map((c) => `
            <article class="complaint-card sev-${c.severity.toLowerCase()}">
              ${renderPhotoBlock(c)}
              <div class="card-pad" style="display:flex;flex-direction:column;gap:10px;flex:1;">
                <div class="flex items-center justify-between gap-2 flex-wrap">
                  <div class="flex items-center gap-2 flex-wrap">
                    <span class="badge ${statusBadgeClass(c.status)}">${esc(c.status)}</span>
                    <span class="badge ${severityBadgeClass(c.severity)}">${esc(c.severity)}</span>
                    <span class="badge badge-slate">${esc(c.category)}</span>
                  </div>
                  <span class="text-xs text-muted">${esc(formatTimeAgo(c.created_at))}</span>
                </div>
                <div>
                  <h3 style="margin:0 0 4px;font-size:15px;color:var(--navy-900);">${esc(c.title)}</h3>
                  <div class="text-xs" style="color:var(--teal-700);font-weight:600;">${esc(c.court_name)} · ${esc(c.sport)}</div>
                </div>
                <p class="text-sm text-muted" style="margin:0;">${esc(c.description)}</p>
                ${c.resolution_note ? `
                  <div style="background:var(--surface-muted);border:1px solid var(--border);border-radius:9px;padding:8px 10px;font-size:12px;color:var(--text-secondary);">
                    <strong>Update${c.updated_by_name ? ` (${esc(c.updated_by_name)})` : ""}:</strong> ${esc(c.resolution_note)}
                  </div>
                ` : ""}
                <div class="flex items-center justify-between flex-wrap gap-2 mt-2" style="padding-top:10px;border-top:1px solid var(--border);margin-top:auto;">
                  <div class="flex items-center gap-2">
                    <button type="button" class="btn btn-sm ${c.user_upvoted ? "btn-primary" : "btn-secondary"}" data-upvote="${c.id}">
                      ${icons.thumb} <span class="tabular">${c.upvotes}</span>
                    </button>
                    <span class="text-xs text-muted">by ${esc(c.reporter_name.split(" ")[0])}</span>
                  </div>
                  <div class="flex items-center gap-2">
                    <select class="select" data-status-select="${c.id}" style="padding:4px 8px;font-size:12px;width:auto;">
                      ${state.meta.complaint_statuses.map((st) => `<option value="${esc(st)}" ${st === c.status ? "selected" : ""}>${esc(st)}</option>`).join("")}
                    </select>
                  </div>
                </div>
              </div>
            </article>
          `).join("")}
        </div>
      ` : `<div class="card empty-state"><h4>No complaints match these filters</h4><p>Great news — or clear filters to view resolved maintenance tickets.</p></div>`}
    `;

    container.querySelector("#cmp-status").addEventListener("change", (e) => {
      filters.status = e.target.value;
      refresh();
    });
    container.querySelector("#cmp-sev").addEventListener("change", (e) => {
      filters.severity = e.target.value;
      refresh();
    });
    container.querySelector("#cmp-sport").addEventListener("change", (e) => {
      filters.sport = e.target.value;
      refresh();
    });
    container.querySelector("#cmp-open-report").addEventListener("click", () => openReportModal(null));

    container.querySelectorAll("[data-upvote]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api(`/api/complaints/${btn.dataset.upvote}/upvote`, { method: "POST" });
          refresh();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    container.querySelectorAll("[data-status-select]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        const compId = sel.dataset.statusSelect;
        const newStatus = sel.value;
        try {
          await api(`/api/complaints/${compId}`, {
            method: "PATCH",
            body: {
              status: newStatus,
              resolution_note:
                newStatus === "Resolved"
                  ? "Marked resolved via Complaints Board."
                  : newStatus === "In Review"
                    ? "Under review by Sports Committee / maintenance."
                    : "Reopened for further inspection.",
            },
          });
          toast(`Issue status updated to ${newStatus}.`);
          refresh();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  function openReportModal(prefillCourtId) {
    const courts = state.meta.courts || [];
    const selectedCourt =
      courts.find((c) => c.id === Number(prefillCourtId)) || courts[0];
    let photoData = "";

    openModal({
      title: "Report Broken Equipment or Facility Issue",
      subtitle: "Active reports automatically display a warning badge on affected court slots.",
      wide: true,
      bodyHtml: `
        <form id="report-issue-form">
          <div class="form-grid-2">
            <div class="field">
              <label for="rep-sport">Sport</label>
              <select id="rep-sport" class="select">
                ${state.meta.sports.map((s) => `<option value="${esc(s)}" ${selectedCourt?.sport === s ? "selected" : ""}>${esc(s)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label for="rep-court">Venue / Court</label>
              <select id="rep-court" class="select" required></select>
            </div>
          </div>

          <div class="form-grid-2">
            <div class="field">
              <label for="rep-cat">Category</label>
              <select id="rep-cat" class="select">
                ${state.meta.complaint_categories.map((cat) => `<option value="${esc(cat)}">${esc(cat)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label for="rep-sev">Severity</label>
              <select id="rep-sev" class="select">
                ${state.meta.complaint_severities.map((sv) => `<option value="${esc(sv)}" ${sv === "Medium" ? "selected" : ""}>${esc(sv)}</option>`).join("")}
              </select>
            </div>
          </div>

          <div class="field">
            <label for="rep-title">Issue Summary</label>
            <input id="rep-title" class="input" placeholder="e.g. Loose net clamp on Hostel B Wing TT Table 1" required />
          </div>

          <div class="field">
            <label for="rep-desc">Detailed Notes</label>
            <textarea id="rep-desc" class="textarea" placeholder="Explain what is broken, safety risk, or which side of the court is affected..." required></textarea>
          </div>

          <div class="field">
            <label>Photo Evidence (optional, PNG/JPG/WebP up to 2 MB)</label>
            <label class="photo-drop" for="rep-photo-input">
              <div>${icons.camera} <strong>Click to upload a photo</strong> or leave blank</div>
              <div class="text-xs text-muted mt-2">Preview appears immediately before submitting</div>
              <input id="rep-photo-input" type="file" accept="image/png,image/jpeg,image/webp,image/gif" class="hidden" />
              <div id="rep-photo-preview-wrap"></div>
            </label>
          </div>

          <div class="flex justify-between items-center mt-4">
            <span class="text-xs text-muted">Status starts as <strong>Open</strong> on the live board.</span>
            <button type="submit" class="btn btn-primary" id="rep-submit">Submit Report</button>
          </div>
        </form>
      `,
      onMount(root) {
        const sportSel = root.querySelector("#rep-sport");
        const courtSel = root.querySelector("#rep-court");
        const populateCourts = (targetId) => {
          const sp = sportSel.value;
          const matching = courts.filter((c) => c.sport === sp);
          courtSel.innerHTML = matching
            .map(
              (c) =>
                `<option value="${c.id}" ${Number(targetId) === c.id ? "selected" : ""}>${esc(c.name)} (${esc(c.venue_group)})</option>`
            )
            .join("");
        };
        populateCourts(selectedCourt?.id);
        sportSel.addEventListener("change", () => populateCourts(null));

        const photoInput = root.querySelector("#rep-photo-input");
        const previewWrap = root.querySelector("#rep-photo-preview-wrap");
        photoInput.addEventListener("change", () => {
          const file = photoInput.files?.[0];
          if (!file) return;
          if (file.size > 2 * 1024 * 1024) {
            toast("Image must be 2 MB or smaller.", "error");
            photoInput.value = "";
            return;
          }
          const reader = new FileReader();
          reader.onload = () => {
            photoData = String(reader.result || "");
            previewWrap.innerHTML = `<img src="${photoData}" class="photo-preview" alt="Preview" />`;
          };
          reader.readAsDataURL(file);
        });

        root.querySelector("#report-issue-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const btn = root.querySelector("#rep-submit");
          btn.disabled = true;
          try {
            await api("/api/complaints", {
              method: "POST",
              body: {
                court_id: Number(courtSel.value),
                category: root.querySelector("#rep-cat").value,
                severity: root.querySelector("#rep-sev").value,
                title: root.querySelector("#rep-title").value.trim(),
                description: root.querySelector("#rep-desc").value.trim(),
                photo_data: photoData,
              },
            });
            closeModal();
            toast("Issue reported & court warning badge activated!");
            await refresh();
          } catch (err) {
            toast(err.message, "error");
          } finally {
            btn.disabled = false;
          }
        });
      },
    });
  }

  container.innerHTML = `<div class="card card-pad text-muted">Loading live complaints board...</div>`;
  try {
    await refresh();
    if (openReport) {
      const prefill = state.pendingComplaintCourtId;
      state.pendingComplaintCourtId = null;
      openReportModal(prefill);
    }
  } catch (err) {
    container.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
  }
}
