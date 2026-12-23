const GHOST_RATINGS_STORE = "mav-ghost-ratings";
const GHOST_TOSS_STORE = "mav-ghost-toss";
const GHOST_FORMS_STORE = "mav-ghost-forms";

export function ratingsHideKey(code: string) {
  return `mav-hide-ratings-${code.toUpperCase()}`;
}

export function readGhostPrefs() {
  return {
    ratings: localStorage.getItem(GHOST_RATINGS_STORE) !== "0",
    toss: localStorage.getItem(GHOST_TOSS_STORE) !== "0",
    forms: localStorage.getItem(GHOST_FORMS_STORE) !== "0",
  };
}

export function saveGhostPrefs(ratings: boolean, toss: boolean, forms: boolean) {
  localStorage.setItem(GHOST_RATINGS_STORE, ratings ? "1" : "0");
  localStorage.setItem(GHOST_TOSS_STORE, toss ? "1" : "0");
  localStorage.setItem(GHOST_FORMS_STORE, forms ? "1" : "0");
}

export function notifyGhostChanged() {
  window.dispatchEvent(new Event("mav-ghost"));
}
