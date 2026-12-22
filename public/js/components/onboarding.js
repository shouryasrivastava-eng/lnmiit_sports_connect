import { api } from "../api.js";
import { esc, state } from "../state.js";
import { toast } from "./toast.js";

const COLOR_OPTIONS = [
  "#0d9488", "#4f46e5", "#ea580c", "#0284c7",
  "#db2777", "#059669", "#7c3aed", "#ca8a04",
];

export function renderProfileForm(container, { user, meta, isOnboarding = false, onSaved }) {
  const selectedSports = new Map(
    (user.sports || []).map((s) => [s.sport, s.skill_level])
  );
  let chosenColor = user.avatar_color || COLOR_OPTIONS[0];

  container.innerHTML = `
    <div class="card card-pad" style="max-width:860px;margin:0 auto;">
      ${isOnboarding ? `
        <div class="mb-4" style="padding-bottom:16px;border-bottom:1px solid var(--border);">
          <span class="badge badge-teal mb-2">Step 2 of 2 · Player ID Setup</span>
          <h2 style="margin:6px 0 4px;font-size:21px;color:var(--navy-900);">Complete your SportsConnect Profile</h2>
          <p class="text-muted text-sm" style="margin:0;">Tell campus players your hostel/wing, batch, and which sports you play along with your skill level.</p>
        </div>
      ` : `
        <div class="flex items-center justify-between flex-wrap gap-3 mb-4" style="padding-bottom:16px;border-bottom:1px solid var(--border);">
          <div class="flex items-center gap-3">
            <span class="avatar avatar-lg" id="prof-avatar-preview" style="background:${esc(chosenColor)}">${esc(user.initials)}</span>
            <div>
              <h2 style="margin:0;font-size:19px;color:var(--navy-900);">${esc(user.full_name)}</h2>
              <p class="text-muted text-sm" style="margin:2px 0 0;">${esc(user.email || "")} ${user.roll_number ? `· ${esc(user.roll_number)}` : ""}</p>
            </div>
          </div>
          <span class="badge badge-navy">${esc(user.hostel)} · ${esc(user.batch)} ${esc(user.branch)}</span>
        </div>
      `}

      <div id="prof-error" class="form-error hidden"></div>

      <form id="profile-form">
        <div class="form-grid-2">
          <div class="field">
            <label for="prof-name">Full Name</label>
            <input id="prof-name" class="input" type="text" value="${esc(user.full_name)}" required />
          </div>
          <div class="field">
            <label for="prof-roll">Roll Number / ID</label>
            <input id="prof-roll" class="input" type="text" value="${esc(user.roll_number || "")}" placeholder="e.g. 23UCS042" />
          </div>
        </div>

        <div class="form-grid-3">
          <div class="field">
            <label for="prof-batch">Batch / Year</label>
            <select id="prof-batch" class="select">
              ${meta.batches.map((b) => `<option value="${esc(b)}" ${user.batch === b ? "selected" : ""}>${esc(b)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label for="prof-branch">Branch</label>
            <select id="prof-branch" class="select">
              ${meta.branches.map((b) => `<option value="${esc(b)}" ${user.branch === b ? "selected" : ""}>${esc(b)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label for="prof-hostel">Hostel / Wing</label>
            <select id="prof-hostel" class="select">
              ${meta.hostels.map((h) => `<option value="${esc(h)}" ${user.hostel === h ? "selected" : ""}>${esc(h)}</option>`).join("")}
            </select>
          </div>
        </div>

        <div class="form-grid-2">
          <div class="field">
            <label for="prof-time">Preferred Playing Window</label>
            <select id="prof-time" class="select">
              ${["Morning", "Afternoon", "Evening", "Late Night"].map((t) => `<option value="${esc(t)}" ${user.preferred_time === t ? "selected" : ""}>${esc(t)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label>Avatar Accent Color</label>
            <div class="flex items-center gap-2" style="padding-top:4px;flex-wrap:wrap;">
              ${COLOR_OPTIONS.map((c) => `
                <button type="button" data-color="${c}" aria-label="Choose color ${c}"
                  style="width:28px;height:28px;border-radius:50%;background:${c};border:3px solid ${c === chosenColor ? "#0f172a" : "transparent"};"></button>
              `).join("")}
            </div>
          </div>
        </div>

        <div class="field">
          <label for="prof-bio">Short Bio / Intro</label>
          <textarea id="prof-bio" class="textarea" placeholder="Introduce yourself — playing style, favorite courts, or when you're usually free...">${esc(user.bio || "")}</textarea>
        </div>

        <div class="field">
          <label>Sports You Play &amp; Skill Levels</label>
          <p class="text-xs text-muted" style="margin:0 0 8px;">Select every sport you play and choose your self-declared level so others can match with you.</p>
          <div class="sport-picker-grid">
            ${meta.sports.map((sport) => {
              const checked = selectedSports.has(sport);
              const lvl = selectedSports.get(sport) || "Intermediate";
              return `
                <div class="sport-pick ${checked ? "selected" : ""}" data-sport-card="${esc(sport)}">
                  <label class="sport-pick-top" style="cursor:pointer;">
                    <span>${esc(sport)}</span>
                    <input type="checkbox" data-sport-check="${esc(sport)}" ${checked ? "checked" : ""} />
                  </label>
                  <select class="select" data-sport-level="${esc(sport)}" style="padding:6px 8px;font-size:12px;" ${checked ? "" : "disabled"}>
                    ${meta.skill_levels.map((sl) => `<option value="${esc(sl)}" ${sl === lvl ? "selected" : ""}>${esc(sl)}</option>`).join("")}
                  </select>
                </div>
              `;
            }).join("")}
          </div>
        </div>

        <div class="flex items-center justify-between flex-wrap gap-2 mt-4" style="padding-top:16px;border-top:1px solid var(--border);">
          <span class="text-xs text-muted">Changes appear immediately across matchmaking slots, friends, and chat.</span>
          <button type="submit" class="btn btn-primary" id="prof-save-btn">
            ${isOnboarding ? "Save Profile & Enter SportsConnect" : "Save Profile Changes"}
          </button>
        </div>
      </form>
    </div>
  `;

  container.querySelectorAll("[data-color]").forEach((btn) => {
    btn.addEventListener("click", () => {
      chosenColor = btn.dataset.color;
      container.querySelectorAll("[data-color]").forEach((b) => {
        b.style.borderColor = b.dataset.color === chosenColor ? "#0f172a" : "transparent";
      });
      const prev = container.querySelector("#prof-avatar-preview");
      if (prev) prev.style.background = chosenColor;
    });
  });

  container.querySelectorAll("[data-sport-check]").forEach((chk) => {
    chk.addEventListener("change", () => {
      const sport = chk.dataset.sportCheck;
      const card = container.querySelector(`[data-sport-card="${CSS.escape(sport)}"]`);
      const sel = container.querySelector(`[data-sport-level="${CSS.escape(sport)}"]`);
      if (card) card.classList.toggle("selected", chk.checked);
      if (sel) sel.disabled = !chk.checked;
    });
  });

  container.querySelector("#profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = container.querySelector("#prof-error");
    errBox.classList.add("hidden");
    const btn = container.querySelector("#prof-save-btn");
    btn.disabled = true;

    const sports = [];
    container.querySelectorAll("[data-sport-check]").forEach((chk) => {
      if (chk.checked) {
        const sport = chk.dataset.sportCheck;
        const level = container.querySelector(`[data-sport-level="${CSS.escape(sport)}"]`).value;
        sports.push({ sport, skill_level: level });
      }
    });

    try {
      const res = await api("/api/profile", {
        method: "PUT",
        body: {
          full_name: container.querySelector("#prof-name").value.trim(),
          roll_number: container.querySelector("#prof-roll").value.trim(),
          batch: container.querySelector("#prof-batch").value,
          branch: container.querySelector("#prof-branch").value,
          hostel: container.querySelector("#prof-hostel").value,
          preferred_time: container.querySelector("#prof-time").value,
          bio: container.querySelector("#prof-bio").value.trim(),
          avatar_color: chosenColor,
          sports,
        },
      });
      state.user = res.user;
      toast(isOnboarding ? "Profile complete! Welcome to LNMIIT SportsConnect." : "Profile updated!");
      if (typeof onSaved === "function") onSaved(res.user);
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
    }
  });
}
