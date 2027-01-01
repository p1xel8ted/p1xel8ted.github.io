"""Build project entry pages from the same public records as the game hubs."""
from html import escape
import json
from pathlib import Path
import re
import unicodedata

SITE = "https://www.p1xel8ted.dev"


def slug(text):
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", folded.lower()).strip("-") or "project"


def paths(pages, pinned):
    links = {}
    for key, page in pages.items():
        if key.startswith("mod:"):
            domain, number = key[4:].split("/")
            default = f"/mods/{domain}/{slug(page['name'])}-{number}/"
        else:
            default = f"/fixes/{slug(page['name'])}/"
        url = pinned.get(key, default)
        if not re.fullmatch(r"/(?:mods/[a-z0-9-]+|fixes)/[a-z0-9-]+/", url):
            raise ValueError(f"Invalid path for {key}")
        if url in links.values():
            raise ValueError(f"Duplicate path for {key}. Add a unique path to paths.json.")
        links[key] = url
    return links


def preview(template, key, url, title, description, image, original):
    def replace(pattern, value, source):
        result, n = re.subn(pattern, lambda _:value, source, count=1)
        if not n:
            raise ValueError(f"Missing {pattern} in page template")
        return result
    title, description, canonical = map(escape, (title, description, SITE + url))
    page = replace('<html lang="en">', f'<html lang="en" data-project="{escape(key)}">', template)
    page = replace(r"<title>.*?</title>", f"<title>{title} · p1xel8ted</title>", page)
    page = re.sub(r' *<link rel="canonical" [^>]*>\n', '', page)
    tags = [f'<link rel="canonical" href="{canonical}" />',
            f'<meta name="description" content="{description}" />',
            '<meta property="og:type" content="website" />',
            '<meta property="og:site_name" content="p1xel8ted" />',
            f'<meta property="og:url" content="{canonical}" />',
            f'<meta property="og:title" content="{title}" />',
            f'<meta property="og:description" content="{description}" />']
    if image and image.startswith("https://"):
        tags.extend([f'<meta property="og:image" content="{escape(image)}" />',
                     f'<meta property="og:image:alt" content="{title}" />',
                     '<meta name="twitter:card" content="summary_large_image" />'])
    else:
        tags.append('<meta name="twitter:card" content="summary" />')
    page = replace(r'<meta name="description" [^>]*>', "\n    ".join(tags), page)
    return replace(r"(?s)<main .*?</main>", f'<main class="wrap"><h1>{title}</h1><p>{description}</p>'
                   f'<p><a href="{escape(original)}" target="_self">Open project</a></p></main>', page)


def render(pages, mods, games):
    links = paths(pages, json.loads(Path("paths.json").read_text("utf8")))
    retired = {g["page"] for g in games if g.get("retired")}
    covers = {g["page"]: g.get("cover") for g in games}
    listings = {"mod:{domain}/{id}".format(**m): m for m in mods}
    templates = {kind: Path(path).read_text("utf8") for kind,path in
                 [("fix","index.html"), ("mod","mods/index.html")]}
    output = {"project-links.js": "window.projectLinks=" + json.dumps(links, separators=(",",":")) + ";\n"}
    for key, url in links.items():
        page = pages[key]
        if key.startswith("mod:"):
            mod = listings[key]
            title = mod["name"]
            if mod["game"].casefold() not in title.casefold() and mod["domain"] != "site":
                title = mod["game"] + " · " + title
            desc = mod["summary"] or title
            image = mod.get("picture") or mod.get("thumbnail")
            kind = "mod"
        else:
            title = page["name"] + " · Ultrawide fix"
            desc = f"Downloads, installation instructions and release notes for {page['name']} on PC."
            if key in retired:
                desc = f"Archived release notes for {page['name']}. Development of this fix has ended."
            image = covers.get(key)
            kind = "fix"
        output[url[1:]+"index.html"] = preview(templates[kind], key, url, title, desc, image, page["url"])
    return output, links
