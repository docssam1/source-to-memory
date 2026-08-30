import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCAL_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


class DocumentationTests(unittest.TestCase):
    def test_skill_frontmatter_and_names(self):
        for skill_dir in (ROOT / "skill").iterdir():
            if not skill_dir.is_dir():
                continue
            skill_file = skill_dir / "SKILL.md"
            text = skill_file.read_text(encoding="utf-8")
            parts = text.split("---", 2)
            with self.subTest(skill=skill_dir.name):
                self.assertGreaterEqual(len(parts), 3)
                frontmatter = parts[1]
                name = re.search(r"(?m)^name:\s*([^\n]+)$", frontmatter)
                description = re.search(r"(?m)^description:\s*([^\n]+)$", frontmatter)
                self.assertIsNotNone(name)
                self.assertIsNotNone(description)
                self.assertEqual(skill_dir.name, name.group(1).strip())
                self.assertTrue(description.group(1).strip())
                self.assertNotRegex(text, r"(?i)\[TODO|TODO\s*:")

    def test_local_markdown_links_exist(self):
        markdown_files = [ROOT / "README.md", ROOT / "README.ko.md"]
        markdown_files.extend((ROOT / "skill").rglob("*.md"))
        for markdown in markdown_files:
            text = markdown.read_text(encoding="utf-8")
            for target in LOCAL_LINK.findall(text):
                clean = target.strip().split("#", 1)[0]
                if not clean or re.match(r"^[a-z]+://", clean):
                    continue
                with self.subTest(markdown=markdown, target=target):
                    self.assertTrue((markdown.parent / clean).resolve().exists())

    def test_visual_assets_are_well_formed(self):
        hero = ROOT / "assets" / "evidence-gated-learning-pipeline-hero.png"
        roadmap = ROOT / "assets" / "evidence-circuit-roadmap.svg"
        self.assertTrue(hero.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        root = ET.parse(roadmap).getroot()
        self.assertEqual("0 0 1600 900", root.attrib.get("viewBox"))
        self.assertEqual("img", root.attrib.get("role"))

    def test_documented_pipeline_init_commands_include_required_contract(self):
        documents = [
            ROOT / "README.md",
            ROOT / "README.ko.md",
            ROOT / "skill" / "evidence-gated-learning-pipeline" / "references" / "pipeline-ledger.md",
        ]
        for document in documents:
            lines = document.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                if "pipeline_gate.py init" not in line:
                    continue
                command = " ".join(lines[index:index + 8])
                with self.subTest(document=document, line=index + 1):
                    self.assertIn("--learner-stage", command)
                    self.assertIn("--release-authority", command)


if __name__ == "__main__":
    unittest.main()
