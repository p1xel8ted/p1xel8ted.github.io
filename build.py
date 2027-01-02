"""Publish only the public site files and a verified collection snapshot."""
import hashlib
import json
import hubs
import previews
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

from jsonschema import Draft202012Validator

HOST = "https://www.p1xel8ted.dev"
OUT = Path("_site")


def fetch(path):
    with urlopen(HOST + path, timeout=45) as response:
        return response.read()


def validate(data):
    schema = json.loads(Path("project-registry.schema.json").read_bytes())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(data)
    projects, pages = data["projects"], data["pages"]
    for key, project in projects.items():
        for page in project["pages"]:
            if pages[page]["project"] != key:
                raise ValueError(f"Incorrect owner of {page}")
    for key, page in pages.items():
        if key not in projects[page["project"]]["pages"]:
            raise ValueError(f"Missing page {key}")
        if "downloadPage" in page and page["downloadPage"] not in pages:
            raise ValueError(f"Unknown download for {key}")
        for req in page.get("requirements", []):
            if "page" in req or "project" in req:
                if pages[req["page"]]["project"] != req["project"]:
                    raise ValueError(f"Invalid requirement for {key}")


def main():
    registry = fetch("/UltrawideFixes/project-registry.json")
    data = json.loads(registry)
    validate(data)
    mods = json.loads(fetch("/UltrawideFixes/mods.json"))
    catalog = json.loads(fetch("/UltrawideFixes/games.js").decode().split("=", 1)[1].strip().rstrip(";"))
    projects, links = previews.render(data["pages"], mods, catalog)
    pages = hubs.render(data, mods, links) | projects
    # Artwork and listing metadata can change independently of the registry.
    hashes = {path: hashlib.sha256(content.encode()).hexdigest() for path, content in pages.items()}
    hashes["project-registry.json"] = hashlib.sha256(registry).hexdigest()
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest().encode()
    if "--if-changed" in sys.argv:
        from urllib.error import HTTPError
        try:
            if digest == fetch("/generated.sha256"):
                print("Registry and generated pages unchanged")
                return
        except HTTPError as error:
            if error.code != 404:
                raise
            error.close()
    OUT.mkdir(exist_ok=True)
    for name in ("CNAME", ".nojekyll", "index.html", "mods/index.html", "api/index.html",
                 "games/search.js", "games/games.css", "llms.txt", "project-registry.schema.json", "openapi.json"):
        (OUT / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(name, OUT / name)
    for path, content in pages.items():
        (OUT / path).parent.mkdir(parents=True, exist_ok=True)
        (OUT / path).write_bytes(content.encode())
    (OUT / "project-registry.json").write_bytes(registry)
    (OUT / "generated.sha256").write_bytes(digest)


if __name__ == "__main__":
    main()
