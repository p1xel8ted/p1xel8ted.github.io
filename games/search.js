const form = document.querySelector("form");
const input = form.elements.q;
const kind = form.elements.kind;
const reset = form.querySelector("button");
const tiles = document.querySelector("#tiles");
const results = document.querySelector("#results");
const globalLink = document.querySelector("#global");
const statusLine = document.querySelector('[role="status"]');
const params = new URLSearchParams(location.search);
input.value = params.get("q") || "";
kind.value = params.get("kind") || "";
if (kind.selectedIndex < 0) kind.selectedIndex = 0;
if (!tiles) {
  input.placeholder = "Filter this page";
  input.setAttribute("aria-label", input.placeholder);
}

const normalize = value => value.normalize("NFKD").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const rows = [...document.querySelectorAll("[data-search]")].map(element => ({
  element, text: normalize(element.dataset.search)
}));
const cards = [...document.querySelectorAll(".tile")];

function filter() {
  const query = input.value.trim();
  const terms = query.split(/\s+/).map(normalize).filter(Boolean);
  const active = Boolean(query || kind.value);
  const search = new URLSearchParams();
  if (query) search.set("q", query);
  if (kind.value) search.set("kind", kind.value);
  const suffix = active ? "?" + search : "";
  if (location.search !== suffix) history.replaceState(null, "", location.pathname + suffix);
  reset.hidden = !active;
  globalLink.hidden = Boolean(tiles) || !active;
  globalLink.href = "/games/" + suffix;
  let count = 0;
  for (const {element, text} of rows) {
    const matches = (!kind.value || element.dataset.kind === kind.value) &&
      (!query || (terms.length && terms.every(term => text.includes(term) || normalize(element.textContent).includes(term))));
    element.hidden = !matches;
    if (matches) count++;
  }
  if (tiles) {
    results.hidden = !active;
    let shown = 0;
    for (const card of cards) {
      const title = normalize(card.querySelector("strong").textContent) + card.dataset.app.toLowerCase();
      card.hidden = active && (kind.value || !terms.length || !terms.every(t => title.includes(t)));
      if (!card.hidden) shown++;
    }
    tiles.hidden = !shown;
  }
  for (const section of document.querySelectorAll("main section")) {
    const size = section.querySelectorAll("li[data-id]:not([hidden])").length;
    section.hidden = !size;
    section.querySelector("h2 span").textContent = size;
  }
  statusLine.textContent = !active ? "" : count ? count + (count === 1 ? " project" : " projects") :
    "No matching projects. Try another name or clear the filters.";
}
form.addEventListener("input", filter);
form.addEventListener("submit", event => { event.preventDefault(); filter(); });
form.addEventListener("reset", event => {
  event.preventDefault();
  input.value = kind.value = "";
  filter();
  input.focus();
});
document.addEventListener("keydown", event => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && event.target !== input) {
    event.preventDefault();
    input.focus();
  }
});
document.addEventListener("site-language", filter);
window.addEventListener("pageshow", filter);
filter();

// Use the same reviewed artwork as the collection, including custom covers and opt-outs.
const art = new Map(typeof games === "undefined" ? [] : games.map(game => [game.page, game]));
for (const el of document.querySelectorAll("[data-app]")) {
  const hero = el.classList.contains("mast");
  const {app, cover} = el.dataset;
  const game = art.get(cover);
  const src = game ? (hero ? game.hero || game.cover : game.cover) :
    /^\d+$/.test(app) ? "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/" + app +
      (hero ? "/library_hero.jpg" : "/header.jpg") : "";
  if (!src) continue;
  const img = new Image();
  img.alt = "";
  if (!hero) img.loading = "lazy";
  img.onerror = () => img.remove();
  img.src = src;
  (hero ? el : el.querySelector(".art")).prepend(img);
}
