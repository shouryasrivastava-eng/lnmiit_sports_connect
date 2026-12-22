import { esc } from "../state.js";
import { icons } from "../icons.js";

let escListener = null;

export function closeModal() {
  const root = document.getElementById("modal-root");
  if (root) root.innerHTML = "";
  if (escListener) {
    document.removeEventListener("keydown", escListener);
    escListener = null;
  }
}

export function openModal({ title, subtitle = "", bodyHtml = "", footerHtml = "", wide = false, onMount = null }) {
  closeModal();
  const root = document.getElementById("modal-root");
  root.innerHTML = `
    <div class="modal-backdrop" id="active-modal-backdrop">
      <div class="modal-panel ${wide ? "wide" : ""}" role="dialog" aria-modal="true" aria-label="${esc(title)}">
        <div class="modal-head">
          <div>
            <h2>${esc(title)}</h2>
            ${subtitle ? `<p>${esc(subtitle)}</p>` : ""}
          </div>
          <button class="btn btn-ghost btn-sm" id="modal-close-btn" aria-label="Close modal">${icons.x}</button>
        </div>
        <div class="modal-body" id="modal-body">${bodyHtml}</div>
        ${footerHtml ? `<div class="modal-foot" id="modal-foot">${footerHtml}</div>` : ""}
      </div>
    </div>
  `;

  root.querySelector("#modal-close-btn").addEventListener("click", closeModal);
  root.querySelector("#active-modal-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "active-modal-backdrop") closeModal();
  });

  escListener = (e) => {
    if (e.key === "Escape") closeModal();
  };
  document.addEventListener("keydown", escListener);

  if (typeof onMount === "function") {
    onMount(root);
  }
  return root;
}
