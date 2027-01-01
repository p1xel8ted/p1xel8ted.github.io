import unittest
import previews


class PreviewTests(unittest.TestCase):
    def test_stable_paths(self):
        pages = {"A":{"name":"Amélie & Co"}, "mod:game/7":{"name":"Pack"}}
        links = previews.paths(pages, {})
        self.assertEqual(links, {"A":"/fixes/amelie-co/", "mod:game/7":"/mods/game/pack-7/"})
        pages["A"]["name"] = "New Name"
        self.assertEqual(previews.paths(pages, links),links)
        with self.assertRaises(ValueError):
            previews.paths(pages, {"A":"/fixes/../"})
        with self.assertRaises(ValueError):
            previews.paths({"A":{"name":"Same"}, "B":{"name":"Same!"}},{})

    def test_html_is_escaped(self):
        page = previews.preview('<html lang="en"><title>Test</title><meta name="description" content=""><main class="wrap"></main>',
                                "A", "/fixes/a/", "A & B", '"><script>bad</script>', "https://example.org/i.png", "/#game/A")
        self.assertNotIn("<script>",page)
        self.assertIn('property="og:title" content="A &amp; B"',page)
        self.assertIn('property="og:image"',page)
        self.assertIn('data-project="A"',page)
