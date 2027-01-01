"""Render crawlable game pages and the shared search index from the validated registry."""
from collections import defaultdict
from html import escape
from pathlib import Path
import json
import re
from string import Template
from urllib.parse import urlencode

SITE = "https://www.p1xel8ted.dev"
TOOL_PATHS = {"tool:BepInExPackager":"tools/bepinex-packager/",
              "tool:SpecialKLocalUpdater":"tools/special-k-local-updater/"}
KINDS = {"fix": "Ultrawide fixes", "mod": "Game mods", "tool": "Tools"}


def group_id(key, project):
    if project.get("steam"):
        return str(project["steam"])
    if not project.get("game"):
        return "tools"
    if not re.fullmatch(r"fix:[A-Za-z0-9_-]+", key):
        raise ValueError(f"Missing game mapping for {key}")
    return key[4:]


def counts(items):
    labels = []
    for kind, plural in KINDS.items():
        count = sum(p["kind"] == kind for p in items)
        if count:
            single = {"fix": "ultrawide fix", "mod": "mod", "tool": "tool"}[kind]
            labels.append(f"{count} {single if count == 1 else plural.lower()}")
    return " · ".join(labels)


def reverse_requirements(pages):
    parents = defaultdict(set)
    for key, page in pages.items():
        for req in page.get("requirements", []):
            if req.get("page") in pages:
                parents[req["page"]].add(key)
    result = {}
    for key in list(parents):
        seen = {key}
        queue = [(key, [])]
        for child, via in queue:
            for parent in sorted(parents.get(child, ())):
                if parent not in seen:
                    queue.append((parent, via + [child]))
                    seen.add(parent)
        result[key] = [(pages[k], [pages[i]["name"] for i in via[:0:-1]]) for k, via in queue[1:]]
    return result


def row(key, project, pages, summaries, group, title, dependants, directory):
    kind = project["kind"]
    sources = [pages[i] for i in project["pages"]]
    name = "Ultrawide fix" if kind == "fix" else project["name"]
    destination = sources[0]["url"].removeprefix(SITE) if sources else "https://github.com/" + project["repository"]
    nexus = next((s for s in sources if "nexus" in s), None)
    meta = [project.get("engine"), project.get("loader")]
    if kind != "fix" and nexus and nexus.get("version"):
        meta.append("v" + nexus["version"].lstrip("v"))
    if project["status"] != "listed":
        meta.append({"external": "External download", "retired": "Retired",
                     "deprecated": "Deprecated"}[project["status"]])
    if not sources:
        meta.append("GitHub")
    summary = summaries.get(key, "") if kind != "fix" else ""
    keywords = [title, group, key, KINDS[kind], name, *meta, summary, *(s["name"] for s in sources)]
    search = escape(" ".join(filter(None, keywords)))
    link = f'<a class="project" href="{escape(destination)}">{escape(name)}</a>'
    if directory and key in TOOL_PATHS:
        link = f'<a class="project" href="/{TOOL_PATHS[key]}">{escape(name)}</a>'
    if directory:
        link = f'<a class="parent" href="/games/{group}/">{escape(title)}</a>' + link
    details = escape(" · ".join(filter(None, meta)))
    if not sources and not directory:
        query = urlencode({"title": f"[{name}] ", "body": (
            f"Tool: {name}\nInstalled version: \nPlatform: \n\n"
            "### What happened?\n\n### Steps to reproduce\n\n"
            "<!-- Remove personal details from logs and screenshots before posting. -->")})
        details += f'<a href="{escape(destination + "/issues/new?" + query)}">Report an issue on GitHub</a>'
    if kind == "fix" and nexus:
        details += f' <a href="{escape(nexus["url"].removeprefix(SITE))}">Nexus listing</a>'
    text = f'<p>{escape(summary)}</p>' if summary and not directory else ""
    if not directory and nexus and nexus.get("requirements"):
        payload = escape(json.dumps(nexus["requirements"], ensure_ascii=False, separators=(",", ":")))
        label = "Nexus requirements" if kind == "fix" else "Requirements"
        text += (f'<details hidden data-title="{label}" '
                 f'data-requirements="{payload}"></details>')
    if not directory:
        for page in project["pages"]:
            users = dependants.get(page)
            if not users:
                continue
            noun = "mod" if len(users) == 1 else "mods"
            text += f'<details data-used><summary>Required by {len(users)} {noun}</summary><ul>'
            for other, via in sorted(users, key=lambda pair: pair[0]["name"].casefold()):
                href = escape(other["url"].removeprefix(SITE))
                label = escape(" ← ".join([other["name"], *via]))
                text += f'<li><a href="{href}">{label}</a></li>'
            text += '</ul></details>'
    facets = " ".join(f'data-{field}="{escape(project.get(field) or "")}"'
                      for field in ("engine", "loader", "status"))
    return (f'<li {facets} data-steam="{escape(str(project.get("steam") or ""))}" data-kind="{kind}" data-search="{search}" data-id="{escape(key)}">'
            f'<div>{link}{text}</div><small>{details}</small></li>')


def render(registry, mods, links=None):
    summaries = {f'mod:{m["domain"]}/{m["id"]}': m["summary"] for m in mods}
    groups = defaultdict(list)
    pages = {key:{**page, "url":(links or {}).get(key, page["url"])} for key,page in registry["pages"].items()}
    dependants = reverse_requirements(pages)
    for key, project in registry["projects"].items():
        groups[group_id(key, project)].append((key, project))
    template = Template(Path("games/template.html").read_text(encoding="utf8"))
    cards, results, files = [], [], {}
    names = {g: items[0][1].get("game") or "Standalone tools" for g, items in groups.items()}
    for group in sorted(groups, key=lambda g: (-len(groups[g]), names[g].casefold())):
        title = names[group]
        items = sorted(groups[group], key=lambda item: item[1]["name"].casefold())
        subtitle = counts([p for _, p in items])
        cover = next((p["pages"][0] for _, p in items if p["kind"] == "fix"), "")
        art = f'data-app="{group}" data-cover="{escape(cover)}"'
        cards.append(f'<a class="tile" href="/games/{group}/" {art}>'
                     f'<div class="art" aria-hidden="true">{escape(title)}</div>'
                     f'<strong>{escape(title)}</strong><small>{subtitle}</small></a>')
        sections = []
        for kind, heading in KINDS.items():
            rows = []
            for key, p in items:
                if p["kind"] == kind:
                    args = (key, p, pages, summaries, group, title, dependants)
                    rows.append(row(*args, False))
                    results.append(row(*args, True))
            if rows:
                sections.append(f'<section><h2>{heading} <span>{len(rows)}</span></h2>'
                                f'<ul>{"".join(rows)}</ul></section>')
        path = f"games/{group}/"
        files[path + "index.html"] = template.substitute(
            title=escape(title), subtitle=subtitle, path=path, art=art,
            back='<a class="backlink" href="/games/">← All games</a>',
            content="".join(sections), mode="hub",
            checklist='<script defer src="/UltrawideFixes/checklist.js?requirements=list"></script>')
    utilities, extensions = [], []
    tool_summary = {
        "tool:BepInExPackager": "Create BepInEx packages for Steam games.",
        "tool:SpecialKLocalUpdater": "Update local installations of Special K.",
    }
    for group, items in groups.items():
        for key, project in items:
            if project["kind"] != "tool":
                continue
            section = extensions if project.get("loader") == "Vortex" else utilities
            section.append(row(key, project, pages, {**summaries, **tool_summary},
                               group, names[group], dependants, False))
            if key in TOOL_PATHS:
                path = TOOL_PATHS[key]
                name, summary = escape(project["name"]), escape(tool_summary[key])
                tags = (f'<meta property="og:title" content="{name}" />'
                        f'<meta property="og:description" content="{summary}" />'
                        f'<meta property="og:url" content="{SITE}/{path}" />'
                        '<meta property="og:type" content="website" />'
                        '<meta name="twitter:card" content="summary" />')
                files[path+"index.html"] = template.substitute(
                    title=name, subtitle=summary, path=path, art="", mode="tools", checklist=tags,
                    back='<a class="backlink" href="/tools/">← Modding Tools</a>',
                    content='<ul>'+section[-1]+'</ul>').replace(
                        '<form role="search"', '<form hidden role="search"').replace(
                        'aria-current="page" href="/games/"','href="/games/"')
    parts = []
    for heading, entries in [("Standalone tools", utilities), ("Vortex extensions", extensions)]:
        if entries:
            parts.append(f'<section><h2>{heading} <span>{len(entries)}</span></h2>'
                         f'<ul>{"".join(entries)}</ul></section>')
    files["tools/index.html"] = template.substitute(
        title="Modding Tools", subtitle=f"{len(utilities)+len(extensions)} tools", path="tools/",
        art="", back='<a class="backlink" href="/games/">← All games</a>',
        content="".join(parts), mode="tools",
        checklist='<script defer src="/UltrawideFixes/checklist.js?requirements=list"></script>'
    ).replace('aria-current="page" href="/games/"','href="/games/"').replace(
        '<a href="/tools/">Tools</a>', '<a aria-current="page" href="/tools/">Tools</a>')
    total = len(groups) - int("tools" in groups)
    files["games/index.html"] = template.substitute(
        title="All games", subtitle=f'{total} games · {len(results)} projects', path="games/",
        art='data-app="599140" data-cover="GraveyardKeeper"', back="", mode="directory", checklist="",
        content=f'<div id="tiles">{"".join(cards)}</div><ul id="results" hidden>{"".join(results)}</ul>')
    return files
