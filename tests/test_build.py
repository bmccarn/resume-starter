"""Guard against silent content loss or metadata leaks when tailoring a resume.

The composition tests use the inline FIXTURE, so they keep passing after you
replace content.yaml. The repository tests check your real content and profiles.
"""
import copy
import tempfile
import unittest
from pathlib import Path

import yaml

from build import ROOT, compose, discover_profiles, page_count

FIXTURE = {"cv": {"name": "Test Person", "sections": {
    "summary": ["Original summary."],
    "experience": [
        {"_id": "job-a", "_sources": ["src"], "company": "A", "position": "Engineer",
         "start_date": "2020-01", "end_date": "present",
         "highlights": [{"_id": "job-a-h1", "text": "First."},
                        {"_id": "job-a-h2", "text": "Second."},
                        {"_id": "job-a-h3", "text": "Third."}]},
        {"_id": "job-b", "_private": "never rendered", "company": "B", "position": "Intern",
         "start_date": "2019-01", "end_date": "2019-12", "highlights": ["Plain string bullet."]},
    ],
    "education": [
        {"_id": "ms", "institution": "U", "area": "CS", "degree": "M.S.", "date": "2022-05"},
        {"_id": "bs", "institution": "U", "area": "CS", "degree": "B.S.", "date": "2020-05"},
    ],
}}}


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.source = copy.deepcopy(FIXTURE)

    def test_selection_orders_entries_and_strips_metadata(self):
        original = copy.deepcopy(self.source)
        doc = compose(self.source, {"sections": ["education", "experience"],
                                    "entries": {"education": ["bs", "ms"]},
                                    "highlights": {"job-a": ["job-a-h3", "job-a-h1"]}})
        sections = doc["cv"]["sections"]
        self.assertEqual(list(sections), ["education", "experience"])
        self.assertEqual([e["degree"] for e in sections["education"]], ["B.S.", "M.S."])
        self.assertEqual(sections["experience"][0]["highlights"], ["Third.", "First."])
        self.assertEqual(sections["experience"][1]["highlights"], ["Plain string bullet."])
        self.assertNotIn("never rendered", yaml.safe_dump(doc))
        self.assertNotIn("_id", yaml.safe_dump(doc))
        self.assertEqual(self.source, original)

    def test_headline_and_summary_overrides(self):
        doc = compose(self.source, {"headline": "New", "summary": "Tailored."})
        self.assertEqual(doc["cv"]["headline"], "New")
        self.assertEqual(doc["cv"]["sections"]["summary"], ["Tailored."])

    def test_invalid_selections_fail_instead_of_silently_omitting_content(self):
        for profile in (
            {"sectons": ["education"]},
            {"sections": ["typo"]},
            {"sections": ["education", "education"]},
            {"entries": {"education": ["typo"]}},
            {"entries": {"education": ["ms", "ms"]}},
            {"entries": {"education": []}},
            {"sections": ["summary"], "entries": {"education": ["ms"]}},
            {"sections": ["education"], "summary": "Not selected"},
            {"highlights": {"job-a": ["typo"]}},
            {"highlights": {"job-a": []}},
            {"highlights": {"job-a": ["job-a-h1", "job-a-h1"]}},
            {"sections": ["education"], "highlights": {"job-a": ["job-a-h1"]}},
        ):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                compose(self.source, profile)

    def test_duplicate_and_malformed_bullets_fail_even_when_hidden(self):
        bullets = self.source["cv"]["sections"]["experience"][0]["highlights"]
        bullets[1]["_id"] = "job-a-h1"
        with self.assertRaises(ValueError):
            compose(self.source, {"sections": ["education"]})
        bullets[1] = {"_id": "bad", "text": ""}
        with self.assertRaises(ValueError):
            compose(self.source, {})
        self.source["cv"]["sections"]["education"][1]["_id"] = "ms"
        with self.assertRaisesRegex(ValueError, "Duplicate content ID"):
            compose(self.source, {})

    def test_page_count(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "x.pdf"
            pdf.write_bytes(b"<< /Type /Pages >> << /Type /Page >> << /Type/Page >>")
            self.assertEqual(page_count(pdf), 2)

    def test_discovery_separates_jobs_from_general_profiles_and_notes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "profiles").mkdir()
            (root / "profiles" / "default.yaml").write_text("{}")
            job = root / "jobs" / "company-a" / "engineer-123"
            job.mkdir(parents=True)
            (job / "profile.yaml").write_text("{}")
            (job / "application.yaml").write_text("status: draft")
            self.assertEqual(set(discover_profiles(root)), {"default", "jobs/company-a/engineer-123"})


class RepositoryTests(unittest.TestCase):
    """Structural checks on your real content.yaml, profiles and job folders."""

    def test_every_profile_composes_to_clean_rendercv_input(self):
        source = yaml.safe_load((ROOT / "content.yaml").read_text())
        original = copy.deepcopy(source)
        for name, path in discover_profiles().items():
            with self.subTest(profile=name):
                doc = compose(source, yaml.safe_load(path.read_text()) or {}, name)
                for entries in doc["cv"]["sections"].values():
                    for entry in entries:
                        if isinstance(entry, dict):
                            self.assertFalse([k for k in entry if k.startswith("_")], entry)
                            self.assertTrue(all(isinstance(b, str) for b in entry.get("highlights", [])))
        self.assertEqual(source, original)

    def test_application_records_are_consistent(self):
        for path in sorted((ROOT / "jobs").glob("*/*/application.yaml")):
            record = yaml.safe_load(path.read_text())
            self.assertIn(record.get("status"), {"draft", "applied", "closed"}, path)
            if record.get("status") == "applied":
                for field in ("submitted_on", "submitted_commit", "submitted_pdf"):
                    self.assertTrue(record.get(field), (path, field))
                self.assertTrue((ROOT / record["submitted_pdf"]).is_file(), path)


if __name__ == "__main__":
    unittest.main()
