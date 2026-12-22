import { api, setToken } from "../api.js";
import { esc, renderAvatar, state } from "../state.js";
import { icons } from "../icons.js";
import { toast } from "./toast.js";

export async function renderAuthScreen(container, { onAuthenticated }) {
  let mode = "login";
  let devMode = false;
  let demoData = { password_hint: "demo1234", accounts: [] };

  try {
    demoData = await api("/api/demo-accounts");
  } catch {
    // ignore demo load error
  }

  function render() {
    container.innerHTML = `
      <div class="auth-page">
        <section class="auth-hero">
          <div>
            <div class="flex items-center gap-3">
              <div class="brand-mark" style="width:44px;height:44px;font-size:16px;">SC</div>
              <div>
                <strong style="font-size:18px;display:block;letter-spacing:-0.02em;">LNMIIT SportsConnect</strong>
                <span style="font-size:12px;color:#94a3b8;">The LNM Institute of Information Technology, Jaipur</span>
              </div>
            </div>
            <h1>Find your squad. Book the court. Play on campus.</h1>
            <p class="lead">
              LNMIIT's student-first sports matchmaking hub for Main Campus courts, SAC arenas, and Hostel B Wing — live from 6:00 AM right through the 10:45 PM closing slot.
            </p>
            <div class="hero-stats">
              <div class="hero-stat">
                <strong>17</strong>
                <span>Courts, Fields &amp; Tables</span>
              </div>
              <div class="hero-stat">
                <strong>17</strong>
                <span>Daily Slots (06:00–22:45)</span>
              </div>
              <div class="hero-stat">
                <strong>Live</strong>
                <span>Chat &amp; Issue Alerts</span>
              </div>
            </div>
            <div class="hero-features">
              <div class="hero-feat">${icons.shield}<span>@lnmiit.ac.in student verification with dev-mode toggle</span></div>
              <div class="hero-feat">${icons.calendar}<span>Willing-to-play lobbies, waitlists &amp; zero double-booking</span></div>
              <div class="hero-feat">${icons.chat}<span>Public Lounge, per-sport rooms, private groups &amp; DMs</span></div>
              <div class="hero-feat">${icons.alert}<span>Broken equipment board with automatic court warnings</span></div>
            </div>
          </div>
          <div style="font-size:12px;color:#64748b;margin-top:32px;">
            Pre-configured with Badminton (3 Main + 1 B-Wing), Basketball (2), Volleyball (2), Tennis (1), Squash (1), Football (1), Cricket (1), and Table Tennis (3 Main + 2 B-Wing).
          </div>
        </section>

        <section class="auth-panel">
          <div class="auth-box">
            <h2 style="margin:0 0 4px;font-size:22px;color:var(--navy-900);letter-spacing:-0.02em;">
              ${mode === "login" ? "Sign in to SportsConnect" : "Create your Student ID"}
            </h2>
            <p class="text-muted text-sm" style="margin:0 0 18px;">
              ${mode === "login" ? "Use your LNMIIT email or click a demo student below." : "Register with your @lnmiit.ac.in email to join matches."}
            </p>

            <div class="auth-tabs" role="tablist">
              <button class="auth-tab ${mode === "login" ? "active" : ""}" data-auth-mode="login" type="button">Sign In</button>
              <button class="auth-tab ${mode === "register" ? "active" : ""}" data-auth-mode="register" type="button">Register</button>
            </div>

            <div id="auth-error" class="form-error hidden"></div>

            <form id="auth-form">
              ${mode === "register" ? `
                <div class="field">
                  <label for="auth-name">Full Name</label>
                  <input id="auth-name" class="input" type="text" placeholder="e.g. Rohan Sharma" required />
                </div>
                <div class="field">
                  <label for="auth-roll">Roll Number / Student ID <span class="text-muted" style="font-weight:400;">(optional)</span></label>
                  <input id="auth-roll" class="input" type="text" placeholder="e.g. 24UCS102" />
                </div>
                <label class="switch-row" for="auth-dev-toggle">
                  <span><strong>Dev Mode:</strong> Allow non-@lnmiit.ac.in emails for testing</span>
                  <input id="auth-dev-toggle" type="checkbox" ${devMode ? "checked" : ""} />
                </label>
              ` : ""}

              <div class="field">
                <label for="auth-email">College Email</label>
                <input id="auth-email" class="input" type="email" placeholder="${devMode ? "student@example.com" : "24ucs102@lnmiit.ac.in"}" required autocomplete="email" />
              </div>
              <div class="field">
                <label for="auth-password">Password</label>
                <input id="auth-password" class="input" type="password" placeholder="At least 6 characters" required autocomplete="${mode === "login" ? "current-password" : "new-password"}" />
              </div>

              <button type="submit" class="btn btn-primary" style="width:100%;padding:11px;margin-top:4px;" id="auth-submit-btn">
                ${mode === "login" ? "Sign In" : "Create Account & Continue"}
              </button>
            </form>

            ${demoData.accounts.length ? `
              <div style="margin-top:24px;padding-top:18px;border-top:1px solid var(--border);">
                <div class="flex items-center justify-between">
                  <span class="text-xs" style="font-weight:700;color:var(--text-secondary);text-transform:uppercase;letter-spacing:0.05em;">Quick Demo Sign-In</span>
                  <span class="badge badge-slate">pass: ${esc(demoData.password_hint)}</span>
                </div>
                <div class="demo-grid">
                  ${demoData.accounts.map((acc) => `
                    <button type="button" class="demo-card" data-demo-email="${esc(acc.email)}">
                      ${renderAvatar(acc, "avatar-sm")}
                      <div style="min-width:0;">
                        <strong>${esc(acc.full_name.split(" ")[0])}</strong>
                        <span>${esc(acc.batch)} · ${esc(acc.hostel === "Hostel B Wing" ? "B Wing" : acc.hostel)}</span>
                      </div>
                    </button>
                  `).join("")}
                </div>
              </div>
            ` : ""}
          </div>
        </section>
      </div>
    `;

    container.querySelectorAll("[data-auth-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        mode = btn.dataset.authMode;
        render();
      });
    });

    const devToggle = container.querySelector("#auth-dev-toggle");
    if (devToggle) {
      devToggle.addEventListener("change", () => {
        devMode = devToggle.checked;
        const emailInput = container.querySelector("#auth-email");
        if (emailInput) {
          emailInput.placeholder = devMode ? "student@example.com" : "24ucs102@lnmiit.ac.in";
        }
      });
    }

    const showErr = (msg) => {
      const box = container.querySelector("#auth-error");
      if (!box) return;
      box.textContent = msg;
      box.classList.remove("hidden");
    };

    const form = container.querySelector("#auth-form");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = container.querySelector("#auth-error");
      errBox.classList.add("hidden");
      const btn = container.querySelector("#auth-submit-btn");
      btn.disabled = true;

      const email = container.querySelector("#auth-email").value.trim();
      const password = container.querySelector("#auth-password").value;

      try {
        let res;
        if (mode === "login") {
          res = await api("/api/auth/login", {
            method: "POST",
            body: { email, password },
          });
        } else {
          const full_name = container.querySelector("#auth-name").value.trim();
          const roll_number = container.querySelector("#auth-roll").value.trim();
          res = await api("/api/auth/register", {
            method: "POST",
            body: { email, password, full_name, roll_number, dev_mode: devMode },
          });
        }
        setToken(res.token);
        state.user = res.user;
        toast(mode === "login" ? `Welcome back, ${res.user.full_name.split(" ")[0]}!` : "Account created! Complete your sports profile.");
        onAuthenticated(res.user);
      } catch (err) {
        showErr(err.message);
      } finally {
        btn.disabled = false;
      }
    });

    container.querySelectorAll("[data-demo-email]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const email = btn.dataset.demoEmail;
        try {
          const res = await api("/api/auth/login", {
            method: "POST",
            body: { email, password: demoData.password_hint || "demo1234" },
          });
          setToken(res.token);
          state.user = res.user;
          toast(`Signed in as ${res.user.full_name} (Demo)`);
          onAuthenticated(res.user);
        } catch (err) {
          showErr(err.message);
        }
      });
    });
  }

  render();
}
