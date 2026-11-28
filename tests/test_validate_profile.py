from pathlib import Path
import tempfile
import unittest

from scripts.validate_profile import READMES, BADGES, resolve_local, svg_errors, validate


class ProfileQualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        for target in BADGES.values():
            self.write(target, '<svg xmlns="http://www.w3.org/2000/svg"><title>Badge</title></svg>')
        for target in READMES.values():
            prefix = "" if target == "README.md" else "../"
            content = "\n".join(
                f'<a href="{prefix}{dest}"><img src="{prefix}{BADGES[lang]}" alt="{lang}"/></a>'
                for lang, dest in READMES.items()
            )
            self.write(target, content)

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_valid_profile(self):
        self.assertEqual(validate(self.root), [])

    def test_missing_readme(self):
        (self.root / READMES["es"]).unlink()
        self.assertTrue(any("required file missing" in e for e in validate(self.root)))

    def test_language_pair(self):
        path = self.root / "README.md"
        self.write("README.md", path.read_text(encoding="utf-8").replace(BADGES["es"], BADGES["en"]))
        self.assertTrue(any("mismatched es" in e for e in validate(self.root)))

    def test_missing_local_target(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            resolve_local(self.root, self.root / "README.md", "missing.md")

    def test_escaping_path(self):
        with self.assertRaisesRegex(ValueError, "escapes"):
            resolve_local(self.root, self.root / "README.md", "../outside.md")

    def test_self_main_link(self):
        self.assertEqual(resolve_local(self.root, self.root / "README.md",
            "https://github.com/RamonRDR/RamonRDR/blob/main/docs/README.es.md"),
            "docs/README.es.md")

    def test_external_https_not_fetched(self):
        self.assertIsNone(resolve_local(self.root, self.root / "README.md", "https://example.com/"))

    def test_unsafe_scheme(self):
        with self.assertRaisesRegex(ValueError, "scheme"):
            resolve_local(self.root, self.root / "README.md", "javascript:alert(1)")

    def test_missing_alt(self):
        self.write("docs/extra.md", '<img src="../assets/badges/language-en-v2.svg"/>')
        self.assertTrue(any("alt text" in e for e in validate(self.root)))

    def test_svg_script(self):
        self.assertTrue(svg_errors('<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>'))

    def test_svg_fragment_resource(self):
        self.assertEqual(svg_errors('<svg xmlns="http://www.w3.org/2000/svg"><g fill="url(#x)"/></svg>'), [])

    def test_svg_external_resource(self):
        self.assertTrue(svg_errors('<svg xmlns="http://www.w3.org/2000/svg"><g fill="url(https://example.com/a)"/></svg>'))

    def test_svg_animation_external_reference(self):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg">'
               '<use id="target" href="#local"/>'
               '<set href="#target" attributeName="href" '
               'to="https://example.com/remote.svg#shape"/></svg>')
        self.assertTrue(svg_errors(svg))
        self.write(BADGES["en"], svg)
        self.assertTrue(any("prohibited SVG element" in e for e in validate(self.root)))

    def test_svg_other_animation_elements(self):
        for tag in ("animate", "animateColor", "animateMotion",
                    "animateTransform", "discard", "mpath"):
            with self.subTest(tag=tag):
                self.assertTrue(svg_errors(
                    f'<svg xmlns="http://www.w3.org/2000/svg"><{tag}/></svg>'))

    def test_secret_pattern_redacted(self):
        token = "ghp_" + "A" * 36
        self.write("docs/extra.md", token)
        errors = validate(self.root)
        self.assertTrue(any("suspected github-token" in e for e in errors))
        self.assertFalse(any(token in e for e in errors))


if __name__ == "__main__":
    unittest.main()
