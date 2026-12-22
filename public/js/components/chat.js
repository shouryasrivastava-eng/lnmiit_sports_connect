import { api } from "../api.js";
import { esc, formatClock, renderAvatar, state } from "../state.js";
import { icons } from "../icons.js";
import { closeModal, openModal } from "./modal.js";
import { toast } from "./toast.js";

let pollTimer = null;

export function stopChatPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

export async function renderChatView(container, { onBadgeChange }) {
  stopChatPolling();
  let channels = [];
  let activeChannelId = state.activeChatChannelId;
  let lastMessageId = 0;
  let loadingPoll = false;

  async function loadChannels() {
    const res = await api("/api/chats/channels");
    channels = res.channels || [];
    if (!activeChannelId || !channels.some((c) => c.id === activeChannelId)) {
      activeChannelId = channels[0]?.id || null;
      state.activeChatChannelId = activeChannelId;
    }
    const unreadSum = channels.reduce((acc, c) => acc + (c.unread_count || 0), 0);
    state.badges.unread_messages = unreadSum;
    if (onBadgeChange) onBadgeChange();
  }

  function renderSidebar() {
    const groups = [
      ["Public Lounge", channels.filter((c) => c.type === "public")],
      ["Sport Channels", channels.filter((c) => c.type === "sport")],
      ["Private Group Chats", channels.filter((c) => c.type === "group")],
      ["Direct Messages", channels.filter((c) => c.type === "dm")],
    ];
    const sideEl = container.querySelector("#chat-channels-list");
    if (!sideEl) return;
    sideEl.innerHTML = groups
      .map(([label, list]) => {
        if (!list.length && label === "Direct Messages") {
          return `<div class="chat-group-label">${label}</div><div class="text-xs text-muted" style="padding:4px 12px 8px;">Message any friend from the Friends tab.</div>`;
        }
        if (!list.length && label === "Private Group Chats") {
          return `<div class="chat-group-label">${label}</div><div class="text-xs text-muted" style="padding:4px 12px 8px;">Click "+ Group" above to create one.</div>`;
        }
        return `
          <div class="chat-group-label">${label}</div>
          ${list.map((ch) => {
            const sym = ch.type === "dm" ? (ch.peer?.initials || "DM") : ch.type === "group" ? "G" : "#";
            const bg = ch.type === "dm" && ch.peer?.avatar_color ? `background:${esc(ch.peer.avatar_color)};color:#fff;` : "";
            return `
              <button type="button" class="channel-btn ${ch.id === activeChannelId ? "active" : ""}" data-ch-id="${ch.id}">
                <span class="channel-icon" style="${bg}">${esc(sym)}</span>
                <div class="channel-meta">
                  <strong>${esc(ch.name)}</strong>
                  <small>${esc(ch.last_message || ch.description || "No messages yet")}</small>
                </div>
                ${ch.unread_count > 0 && ch.id !== activeChannelId ? `<span class="nav-badge" style="margin-left:0;">${ch.unread_count}</span>` : ""}
              </button>
            `;
          }).join("")}
        `;
      })
      .join("");

    sideEl.querySelectorAll("[data-ch-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        activeChannelId = Number(btn.dataset.chId);
        state.activeChatChannelId = activeChannelId;
        lastMessageId = 0;
        renderSidebar();
        await loadMessages(true);
      });
    });
  }

  function appendMessages(msgs, replace = false) {
    const listEl = container.querySelector("#chat-messages-box");
    if (!listEl) return;
    if (replace) listEl.innerHTML = "";
    if (replace && !msgs.length) {
      listEl.innerHTML = `<div class="empty-state"><p>No messages here yet. Say hello to start coordinating!</p></div>`;
      return;
    }
    if (!replace && msgs.length) {
      const empty = listEl.querySelector(".empty-state");
      if (empty) empty.remove();
    }
    for (const m of msgs) {
      lastMessageId = Math.max(lastMessageId, m.id);
      const row = document.createElement("div");
      row.className = `msg-row ${m.is_self ? "self" : ""}`;
      row.innerHTML = `
        ${renderAvatar(m, "avatar-sm")}
        <div class="msg-bubble">
          <div class="msg-author">
            <strong>${esc(m.is_self ? "You" : m.sender_name)}</strong>
            <span>${esc(m.sender_hostel === "Hostel B Wing" ? "B Wing" : m.sender_hostel)} · ${esc(formatClock(m.created_at))}</span>
          </div>
          <div class="msg-body">${esc(m.body)}</div>
        </div>
      `;
      listEl.appendChild(row);
    }
    if (msgs.length || replace) {
      listEl.scrollTop = listEl.scrollHeight;
    }
  }

  async function loadMessages(replace = false) {
    if (!activeChannelId) return;
    const after = replace ? 0 : lastMessageId;
    const data = await api(`/api/chats/channels/${activeChannelId}/messages?after_id=${after}`);
    const ch = channels.find((c) => c.id === activeChannelId);
    const titleEl = container.querySelector("#chat-head-title");
    const descEl = container.querySelector("#chat-head-desc");
    const membersEl = container.querySelector("#chat-head-members");
    if (titleEl) titleEl.textContent = ch ? ch.name : data.channel.name;
    if (descEl) {
      descEl.textContent =
        data.channel.type === "dm"
          ? "Direct message thread"
          : data.channel.description || "Campus chat channel";
    }
    if (membersEl) {
      if (data.channel.members && data.channel.members.length) {
        membersEl.innerHTML = data.channel.members
          .map((m) => `<span class="badge badge-slate">${esc(m.full_name.split(" ")[0])}</span>`)
          .join("");
      } else {
        membersEl.innerHTML = `<span class="badge badge-emerald"><span class="live-dot"></span>Live</span>`;
      }
    }
    if (replace) {
      appendMessages(data.messages, true);
      if (ch) ch.unread_count = 0;
      renderSidebar();
    } else if (data.messages.length) {
      appendMessages(data.messages, false);
    }
  }

  async function openNewGroupModal() {
    let friends = [];
    let students = [];
    try {
      const [frRes, stRes] = await Promise.all([api("/api/friends"), api("/api/students")]);
      friends = frRes.friends || [];
      students = stRes.students || [];
    } catch {
      // ignore
    }
    const candidateList = friends.length ? friends : students;
    openModal({
      title: "Create Private Group Chat",
      subtitle: "Coordinate matches with friends or teammates.",
      bodyHtml: `
        <form id="grp-create-form">
          <div class="field">
            <label>Group Name</label>
            <input class="input" id="grp-name" placeholder="e.g. Friday 6 PM Badminton Squad" required />
          </div>
          <div class="field">
            <label>Description (optional)</label>
            <input class="input" id="grp-desc" placeholder="What's this group coordinating?" />
          </div>
          <div class="field">
            <label>Select Members (${friends.length ? "Your Friends" : "Campus Students"})</label>
            <div style="max-height:220px;overflow-y:auto;border:1px solid var(--border);border-radius:10px;padding:8px;">
              ${candidateList.map((u) => `
                <label class="flex items-center justify-between gap-2" style="padding:7px 8px;border-radius:7px;cursor:pointer;">
                  <span class="flex items-center gap-2">
                    ${renderAvatar(u, "avatar-sm")}
                    <span><strong>${esc(u.full_name)}</strong> <small class="text-muted">· ${esc(u.hostel)}</small></span>
                  </span>
                  <input type="checkbox" class="grp-member-chk" value="${u.id}" />
                </label>
              `).join("")}
            </div>
          </div>
          <div class="flex justify-between items-center mt-4">
            <span class="text-xs text-muted">Only selected members can see this chat.</span>
            <button type="submit" class="btn btn-primary">Create Group</button>
          </div>
        </form>
      `,
      onMount(root) {
        root.querySelector("#grp-create-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const member_ids = [...root.querySelectorAll(".grp-member-chk:checked")].map((c) => Number(c.value));
          try {
            const res = await api("/api/chats/groups", {
              method: "POST",
              body: {
                name: root.querySelector("#grp-name").value.trim(),
                description: root.querySelector("#grp-desc").value.trim(),
                member_ids,
              },
            });
            closeModal();
            toast("Private group chat created!");
            activeChannelId = res.id;
            state.activeChatChannelId = res.id;
            lastMessageId = 0;
            await loadChannels();
            renderSidebar();
            await loadMessages(true);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      },
    });
  }

  container.innerHTML = `
    <div class="chat-shell">
      <aside class="chat-sidebar">
        <div class="chat-sidebar-head">
          <strong style="font-size:14px;color:var(--navy-900);">Channels &amp; DMs</strong>
          <button type="button" class="btn btn-navy btn-xs" id="chat-new-group">${icons.plus} Group</button>
        </div>
        <div class="chat-channels" id="chat-channels-list"></div>
      </aside>
      <section class="chat-main">
        <header class="chat-header">
          <div style="min-width:0;">
            <h3 id="chat-head-title">Select a channel</h3>
            <p id="chat-head-desc">Real-time campus sports chat</p>
          </div>
          <div class="flex items-center flex-wrap gap-2" id="chat-head-members"></div>
        </header>
        <div class="chat-messages" id="chat-messages-box"></div>
        <form class="chat-composer" id="chat-send-form">
          <input type="text" id="chat-input" class="input" placeholder="Message this channel..." autocomplete="off" required />
          <button type="submit" class="btn btn-primary">${icons.send} Send</button>
        </form>
      </section>
    </div>
  `;

  container.querySelector("#chat-new-group").addEventListener("click", openNewGroupModal);
  container.querySelector("#chat-send-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = container.querySelector("#chat-input");
    const text = input.value.trim();
    if (!text || !activeChannelId) return;
    input.value = "";
    try {
      const res = await api(`/api/chats/channels/${activeChannelId}/messages`, {
        method: "POST",
        body: { body: text },
      });
      appendMessages([res.message], false);
      const ch = channels.find((c) => c.id === activeChannelId);
      if (ch) {
        ch.last_message = text;
        renderSidebar();
      }
    } catch (err) {
      toast(err.message, "error");
    }
  });

  try {
    await loadChannels();
    renderSidebar();
    await loadMessages(true);
    pollTimer = setInterval(async () => {
      if (loadingPoll || !document.getElementById("chat-messages-box")) {
        if (!document.getElementById("chat-messages-box")) stopChatPolling();
        return;
      }
      loadingPoll = true;
      try {
        await loadMessages(false);
        await loadChannels();
        renderSidebar();
      } catch {
        // transient poll error ignored
      } finally {
        loadingPoll = false;
      }
    }, 2800);
  } catch (err) {
    container.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
  }
}
