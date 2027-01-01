const form = document.querySelector("form");
const input = form.elements.q;
const kind = form.elements.kind;
const reset = form.querySelector("button");
const tiles = document.querySelector("#tiles");
const results = document.querySelector("#results");
const globalLink = document.querySelector("#global");
const statusLine = document.querySelector('.feedback [role="status"]');
const params = new URLSearchParams(location.search);
input.value = params.get("q") || "";
if (document.body.classList.contains("tools")) kind.hidden = true;
if (tiles) kind.add(new Option("Requests","request"));
if (!tiles) {
  input.placeholder = "Filter this page";
  input.setAttribute("aria-label", input.placeholder);
}

const normalize = value => value.normalize("NFKD").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const rows = [...document.querySelectorAll("[data-search]")].map(element => ({
  element, text: normalize(element.dataset.search)
}));
const cards = [...document.querySelectorAll(".tile")];
const picker = document.getElementById("libraryFiles");
const localResult = document.getElementById("localResult");
let owned = null, selection = 0;
if (tiles && picker) {
  document.getElementById("owned").hidden = false;
  picker.addEventListener("change", async () => {
    const revision = ++selection;
    const files = [...picker.files];
    picker.value = "";
    if (!files.length) return;
    const ids = new Set();
    try {
      if (files.length === 1 && /\.json$/i.test(files[0].name) && files[0].size <= 10_000_000) {
        const data = JSON.parse(await files[0].text());
        const games = data?.response?.games ?? data?.games ?? data;
        if (Array.isArray(games)) for (const game of games) {
          const id = game?.appid ?? game;
          if (["number","string"].includes(typeof id) && /^[1-9]\d{0,9}$/.test(id)) ids.add(String(id));
        }
      } else for (const file of files) {
        const match = /^appmanifest_([1-9]\d{0,9})\.acf$/i.exec(file.name);
        if (match) ids.add(match[1]);
      }
    } catch { ids.clear(); }
    if (revision !== selection) return;
    if (!ids.size) {
      localResult.textContent = "No Steam IDs found. Check the selected files.";
      return;
    }
    owned = ids;
    input.value = "";
    for (const control of filters) control.value = "";
    localResult.replaceChildren();
    filter();
  });
}

const filters = [...form.querySelectorAll("select")];
const statuses = {listed:"Listed", deprecated:"Deprecated", retired:"Retired", external:"External download"};
for (const control of filters) {
  if (control !== kind) {
    const values = new Set(rows.map(row => row.element.dataset[control.name]).filter(Boolean));
    for (const value of [...values].sort()) {
      control.add(new Option(control.name === "status" ? statuses[value] : value,value));
    }
    control.hidden = !tiles && values.size < 2 && !params.has(control.name);
  }
  control.value = control.hidden ? "" : params.get(control.name) || "";
  if (control.selectedIndex < 0) control.selectedIndex = 0;
}

let requested = false;
async function includeRequests() {
  requested = true;
  const sources = await Promise.allSettled([
    "/UltrawideFixes/requests.json",
    "https://ultrawide-requests.ultrawide-requests.workers.dev/requests"
  ].map(async url => {
    const response = await fetch(url,{signal:AbortSignal.timeout(8000)});
    if (!response.ok) throw new Error();
    const data = await response.json();
    return Array.isArray(data) ? data : data.requests;
  }));
  const seen = new Set();
  for (const source of sources.reverse()) {
    if (!Array.isArray(source.value)) continue;
    for (const item of source.value) {
      if (!item?.name || seen.has(normalize(item.name))) continue;
      seen.add(normalize(item.name));
      const element = document.createElement("li");
      element.dataset.kind = "request";
      const link = document.createElement("a");
      link.className = "project";
      link.href = "/#requests/" + encodeURIComponent(item.name);
      link.textContent = item.name;
      link.translate = false;
      const meta = document.createElement("small");
      meta.textContent = item.status || "Requests";
      element.append(link,meta);
      results.append(element);
      rows.push({element,text:normalize(item.name)});
    }
  }
  if (sources.some(s => s.status === "rejected")) {
    const warning = document.createElement("p");
    warning.id = "requestWarning";
    warning.textContent = "The request list is unavailable.";
    statusLine.after(warning);
  }
  filter();
}

function filter() {
  const query = input.value.trim();
  const terms = query.split(/\s+/).map(normalize).filter(Boolean);
  if (tiles) for (const c of filters) {
    if (c === kind) continue;
    c.hidden = kind.value === "request";
    if (c.hidden) c.value = "";
  }
  const selected = filters.filter(c => c.value);
  const active = Boolean(owned || query || selected.length);
  if (tiles) {
    kind.querySelector('[value="request"]').disabled = Boolean(owned);
    for (const option of form.elements.status.options) {
      option.disabled = Boolean(owned && ["deprecated","retired"].includes(option.value));
    }
  }
  const showRequests = tiles && !owned && active && selected.every(c => c === kind && c.value === "request");
  if (showRequests && !requested) includeRequests();
  const warning = document.getElementById("requestWarning");
  if (warning) warning.hidden = !showRequests;
  const search = new URLSearchParams();
  if (query) search.set("q", query);
  for (const control of selected) search.set(control.name,control.value);
  const suffix = search.size ? "?" + search : "";
  if (location.search !== suffix) history.replaceState(null, "", location.pathname + suffix);
  reset.hidden = !active;
  globalLink.hidden = Boolean(tiles) || !active;
  globalLink.href = "/games/" + suffix;
  let count = 0;
  for (const {element, text} of rows) {
    const matches = (!owned || (owned.has(element.dataset.steam) && ["listed","external"].includes(element.dataset.status))) &&
      selected.every(c => element.dataset[c.name] === c.value) &&
      (!query || (terms.length && terms.every(term => text.includes(term) || normalize(element.textContent).includes(term))));
    element.hidden = !matches;
    if (matches) count++;
  }
  if (tiles) {
    results.hidden = !active;
    let shown = 0;
    for (const card of cards) {
      const title = normalize(card.querySelector("strong").textContent) + card.dataset.app.toLowerCase();
      card.hidden = Boolean(owned) || active && (selected.length || !terms.length || !terms.every(t => title.includes(t)));
      if (!card.hidden) shown++;
    }
    tiles.hidden = !shown;
  }
  for (const section of document.querySelectorAll("main section")) {
    const size = section.querySelectorAll("li[data-id]:not([hidden])").length;
    section.hidden = !size;
    section.querySelector("h2 span").textContent = size;
  }
  statusLine.replaceChildren();
  if (active && count) {
    const label = document.createElement("span");
    label.textContent = owned ? "For my Steam games" : kind.value === "request" ? "Requests" : "Search results";
    statusLine.append(label, " · " + count);
  } else if (active) {
    statusLine.textContent = owned ? "No matching projects for these Steam games." : kind.value === "request" ? "No matching requests." :
      "No matching projects. Try another name or clear the filters.";
  }
}
form.addEventListener("input", filter);
form.addEventListener("submit", event => { event.preventDefault(); filter(); });
form.addEventListener("reset", event => {
  event.preventDefault();
  selection++;
  owned = null;
  if (localResult) localResult.replaceChildren();
  input.value = "";
  for (const control of filters) control.value = "";
  filter();
  input.focus();
});
document.addEventListener("keydown", event => {
  if (!form.hidden && event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && event.target !== input) {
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
