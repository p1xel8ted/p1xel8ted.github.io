import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import build


class ScheduledBuildTests(unittest.TestCase):
    def test_cover_only_change_and_identical_rerun(self):
        registry = {
            "projects": {"fix:Game": dict(kind="fix", name="Game", game="Game",
                                          status="listed", pages=["Game"])},
            "pages": {"Game": dict(name="Game", url="/#game/Game")},
        }
        source = {"project-registry.json": json.dumps(registry).encode(), "mods.json": b"[]"}
        published = {}

        def fetch(path):
            if path.startswith("/UltrawideFixes/"):
                return source[Path(path).name]
            key = path.lstrip("/") + ("index.html" if path.endswith("/") else "")
            if key not in published:
                raise HTTPError(path, 404, "Missing", {}, None)
            return published[key]

        with TemporaryDirectory() as tmp, patch.object(build, "fetch", fetch), \
                patch.object(build, "validate"), patch("sys.argv", ["build.py", "--if-changed"]):
            for run, cover in enumerate(["old", "new", "new"]):
                catalog = [{"page": "Game", "cover": f"https://example.org/{cover}.jpg"}]
                source["games.js"] = f"games={json.dumps(catalog)};".encode()
                out = Path(tmp) / str(run)
                with patch.object(build, "OUT", out):
                    build.main()
                if run == 2:
                    self.assertFalse(out.exists())
                else:
                    self.assertTrue(out.is_dir())
                    published = {p.relative_to(out).as_posix(): p.read_bytes()
                                 for p in out.rglob("*") if p.is_file()}
                    self.assertIn(catalog[0]["cover"].encode(), published["fixes/game/index.html"])
