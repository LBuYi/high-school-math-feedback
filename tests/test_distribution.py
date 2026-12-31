"""Offline checks for the two self-contained skill archives."""
from hashlib import sha256
from pathlib import Path
import re
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
SKILLS = ("high-school-math-feedback", "anhui-high-school-science-feedback")


class DistributionTests(unittest.TestCase):
    def test_checksums(self):
        lines = (DOWNLOADS / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
        sums = {}
        for line in lines:
            digest, name = line.split("  ", 1)
            self.assertNotIn(name, sums)
            sums[name] = digest
        self.assertEqual(set(sums), {p.name for p in DOWNLOADS.glob("*.zip")})
        for name, digest in sums.items():
            with self.subTest(name=name):
                self.assertEqual(sha256((DOWNLOADS / name).read_bytes()).hexdigest(), digest)

    def test_current_archives_match_source(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in SKILLS:
            with self.subTest(skill=name):
                folder = ROOT / "skills" / name
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                version = re.search(r'^  version: "([0-9]+\.[0-9]+\.[0-9]+)"$', text, re.M)
                self.assertIsNotNone(version)
                archive = f"{name}-v{version[1]}.zip"
                self.assertIn("downloads/" + archive, readme)
                source = {
                    p.relative_to(folder.parent).as_posix(): p
                    for p in folder.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts
                    and p.name not in (".DS_Store", "Thumbs.db") and p.suffix != ".pyc"
                }
                with ZipFile(DOWNLOADS / archive) as z:
                    self.assertCountEqual(z.namelist(), source.keys())
                    for path, file in source.items():
                        self.assertEqual(z.read(path), file.read_bytes(), path)
