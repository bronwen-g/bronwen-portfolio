import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import build


class StaticBuildTests(unittest.TestCase):
    def test_build_discovers_published_entries_and_excludes_unpublished_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "content" / "academic-papers").mkdir(parents=True)
            (root / "content" / "other-work").mkdir(parents=True)
            portrait = root / "assets" / "portrait" / "My #1 Photo.JPG"
            portrait.parent.mkdir(parents=True)
            portrait.write_bytes(b"test portrait")
            (root / "profile").mkdir()
            (root / "index.html").write_text("<title>Portfolio — Your Name</title>__SITE_BASE__", encoding="utf-8")
            (root / "detail-template.html").write_text(
                '<link rel="stylesheet" href="__SITE_BASE__styles.css"> __SITE_BASE__ '
                "__ENTRY_SLUG__ __PAGE_TITLE__ __PAGE_DESCRIPTION__ "
                "<h1>__ENTRY_TITLE__</h1> __ENTRY_DESCRIPTION__ __ENTRY_CONTENT__ __ENTRY_SIDEBAR__ "
                "__CANONICAL_URL__ __OG_IMAGE__",
                encoding="utf-8",
            )
            (root / "404.html").write_text("__SITE_BASE__", encoding="utf-8")
            (root / "assets" / "social-card.svg").write_text("<svg></svg>", encoding="utf-8")
            (root / "app.js").write_text("", encoding="utf-8")
            (root / "styles.css").write_text("", encoding="utf-8")
            (root / "profile" / "profile.json").write_text(json.dumps({"name": "Example Scholar"}), encoding="utf-8")

            paper = root / "content" / "academic-papers" / "field-notes.pdf"
            paper.write_bytes(b"sample pdf")
            (paper.parent / "field-notes.md").write_text(
                '---\ntitle: "Field notes"\ndate: "2025-03-20"\nsubject: "History"\n'
                "tags: [archives, methods]\nfeatured: true\norder: 2\npublished: true\n---\n"
                "A **short** description.\n",
                encoding="utf-8",
            )
            hidden = root / "content" / "academic-papers" / "private-draft.pdf"
            hidden.write_bytes(b"unpublished")
            (hidden.parent / "private-draft.md").write_text("---\npublished: false\n---\n", encoding="utf-8")
            (root / "content" / "other-work" / "reading-list.md").write_text(
                "---\ntitle: Reading list\npublished: true\n---\nA Markdown entry.\n",
                encoding="utf-8",
            )
            (root / "content" / "other-work" / "field-notes.md").write_text(
                "---\ntitle: Another field notes entry\npublished: true\n---\nA distinct item with a reused filename.\n",
                encoding="utf-8",
            )

            with mock.patch.object(build, "ROOT", root), mock.patch.object(build, "CONTENT", root / "content"), mock.patch.object(build, "OUTPUT", root / "dist"), mock.patch("sys.argv", ["build.py", "--repository", "owner/portfolio"]), mock.patch.dict("os.environ", {"SITE_URL": ""}):
                build.main()

            output = root / "dist"
            data = json.loads((output / "data" / "portfolio.json").read_text(encoding="utf-8"))
            self.assertEqual({entry["title"] for entry in data["entries"]}, {"Field notes", "Reading list", "Another field notes entry"})
            self.assertEqual(data["profile"]["headshot"], "assets/portrait/My%20%231%20Photo.JPG")
            self.assertEqual((output / portrait.relative_to(root)).read_bytes(), portrait.read_bytes())
            paper_entry = next(entry for entry in data["entries"] if entry["title"] == "Field notes")
            self.assertEqual(paper_entry["reader_url"], paper_entry["file_url"])
            self.assertTrue(paper_entry["featured"])
            self.assertEqual(paper_entry["tags"], ["archives", "methods"])
            self.assertTrue((output / "work" / "field-notes" / "index.html").is_file())
            self.assertTrue((output / "work" / "other-work-field-notes" / "index.html").is_file())
            self.assertTrue((output / "content" / "academic-papers" / "field-notes.pdf").is_file())
            self.assertFalse((output / "content" / "academic-papers" / "private-draft.pdf").exists())
            self.assertIn("/portfolio/", (output / "index.html").read_text(encoding="utf-8"))
            detail_page = (output / "work" / "field-notes" / "index.html").read_text(encoding="utf-8")
            self.assertIn('src="/portfolio/content/academic-papers/field-notes.pdf#view=FitH"', detail_page)
            self.assertIn("/portfolio/styles.css", detail_page)
            self.assertIn("https://owner.github.io/portfolio/work/field-notes/", detail_page)
            self.assertIn("https://owner.github.io/portfolio/assets/social-card.svg", detail_page)
            self.assertIn("<h1>Field notes</h1>", detail_page)
            self.assertTrue((output / "assets" / "social-card.svg").is_file())


if __name__ == "__main__":
    unittest.main()
