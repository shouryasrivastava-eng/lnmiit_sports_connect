import { state } from "../state.js";
import { renderProfileForm } from "./onboarding.js";

export function renderProfileView(container, { onProfileUpdated }) {
  renderProfileForm(container, {
    user: state.user,
    meta: state.meta,
    isOnboarding: false,
    onSaved: onProfileUpdated,
  });
}
