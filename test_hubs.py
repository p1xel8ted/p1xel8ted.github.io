import unittest

from hubs import render, reverse_requirements


class HubTests(unittest.TestCase):
    def test_shared_project_and_tool(self):
        registry = {
            "projects": {
                "fix:Game": dict(kind="fix", name="A & B", steam=123, game="A & B",
                                 status="listed", pages=["Game", "mod:game/1"]),
                "mod:game/2": dict(kind="mod", name="More", steam=123, game="A & B",
                                   status="listed", pages=["mod:game/2"]),
                "tool:Pack": dict(kind="tool", name="Pack", repository="owner/Pack",
                                  status="listed", pages=[]),
            },
            "pages": {
                "Game": dict(name="A & B", url="https://www.p1xel8ted.dev/#game/Game"),
                "mod:game/1": dict(name="Fix", nexus="url", url="/mods/?mod=game%2F1",
                                   requirements=[dict(name="Loader", notes="Only for F1")]),
                "mod:game/2": dict(name="More", nexus="url", url="/mods/?mod=game%2F2"),
            }
        }
        files = render(registry, [dict(domain="game", id=2, summary='<img src="bad">')])
        index = files["games/index.html"]
        self.assertIn('data-status="listed"', index)
        self.assertIn('name="loader"', index)
        self.assertEqual(index.count("data-id="), 3)
        self.assertIn('href="/games/123/"', index)
        self.assertIn("https://github.com/owner/Pack/issues/new?title=", files["games/tools/index.html"])
        hub = files["games/123/index.html"]
        tools = files["tools/index.html"]
        self.assertIn('href="https://github.com/owner/Pack"', tools)
        self.assertNotIn("mod:game/2", tools)
        self.assertEqual(hub.count("data-id="), 2)
        self.assertIn("A &amp; B", hub)
        self.assertIn('href="/#game/Game"', hub)
        self.assertIn('href="/mods/?mod=game%2F1"', hub)
        self.assertEqual(hub.count("data-requirements="), 1)
        self.assertIn('data-title="Nexus requirements"', hub)
        self.assertIn("Only for F1", hub)
        self.assertNotIn("data-requirements=", index)
        self.assertNotIn('<img src="bad">', hub)
        self.assertIn("&lt;img", hub)

    def test_reverse_dependencies(self):
        pages = {k:dict(name=k, requirements=[dict(page=i) for i in ids])
                 for k, ids in {"A":["C"], "B":["A"], "C":["B"], "D":["A","B"]}.items()}
        self.assertEqual([(p["name"], via) for p, via in reverse_requirements(pages)["A"]],
                         [("B", []), ("D", []), ("C", ["B"])])

    def test_non_steam_fix(self):
        project = dict(kind="fix", name="Game", game="Game", status="listed", pages=["Game"])
        files = render({"projects": {"fix:Game": project},
                        "pages": {"Game": dict(name="Game", url="/#game/Game")}}, [])
        self.assertIn("games/Game/index.html", files)
