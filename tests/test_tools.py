"""python3 -m unittest discover -s tests"""
import json
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_catalogue  # noqa: E402
import check_pull_request  # noqa: E402
import shared_check  # noqa: E402

SCAN = b"\xff\xd8\xff\xda\x00\x02a\xff\x00b"  # the start of a JPEG and its first scan
ID = "11111111-1111-4111-8111-111111111111"


def png(*extra):
    def part(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    head = part(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    return b"\x89PNG\r\n\x1a\n" + head + b"".join(part(*e) for e in extra) + part(b"IDAT", zlib.compress(b"\0\0\0\0")) + part(b"IEND", b"")


def webp(*parts):
    body = b"WEBP" + b"".join(n + struct.pack("<I", len(d)) + d + b"\0" * (len(d) % 2) for n, d in parts)
    return b"RIFF" + struct.pack("<I", len(body)) + body


class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.main = self.tmp / "main"
        (self.main / "one-shots").mkdir(parents=True)

    def game(self, root, slug="reed-king", files=None, dungeon=None, layout=None, **about):
        folder = root / "one-shots" / slug
        (folder / "art").mkdir(parents=True, exist_ok=True)
        about = {"format": 1, "slug": slug, "oneshot": ID, "version": ID, "title": "The Reed King", "summary": "A drowned shrine.", "level": 5,
                 "players": 4, "hours": 3, "credit": "A GM", "license": "GPL-3.0-or-later", "own_work": True, "pictures": "ai", "maker": "1.2.0",
                 "shared": "2027-01-31", "based_on": [], **about}
        brief = {"party_level": 5, "party_size": 4, "session_hours": 3, "premise": "A shrine.", "boss": "The Reed King", "dndbeyond_urls": []}
        for name, data in (("about", about), ("brief", brief), ("layout", {"page": {"squares_w": 40, "squares_h": 30}, **(layout or {})}),
                           ("dungeon", {"title": about["title"], "intro": "Rain falls.", **(dungeon or {})})):
            (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
        (folder / "art" / "map-floor.png").write_bytes(png())
        for name, data in (files or {}).items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
        (folder / "README.md").write_text(shared_check.readme(about, (folder / "art" / "map.webp").is_file()), encoding="utf-8")
        return folder

    def errors(self, **kw):
        return "\n".join(shared_check.check(self.game(self.main, **kw))[0])

    def test_a_good_one_passes(self):
        self.assertEqual(shared_check.check(self.game(self.main)), ([], []))

    def test_keys_private_details_and_live_text_are_stopped(self):
        for text, what in (("sk-proj-abcdefghijklmnop1234", "an API key"), ("ghp_" + "a" * 36, "a GitHub token"), ("write to me@example.com", "an email"),
                           ("C:\\Users\\Someone\\Documents", "a folder"), ("dndbeyond.com/characters/123", "character link"),
                           ("<img src=x>", "an HTML tag"), ("[[/r 1d20]]", "a Foundry command"), ("@UUID[Actor.x]", "a Foundry command"),
                           ("see https://example.com", "a web link")):
            self.assertIn(what, self.errors(dungeon={"truth": text}), text)
            self.assertIn(what, self.errors(dungeon={"rooms": {text: {}}}), text)

    def test_ordinary_table_text_is_fine(self):
        for text in ("Below 10 HP < half, it flees.", "The data: three bells.", "Roll 2d6+3 @ the door", "DC 15 Strength save; 1/2 damage"):
            self.assertEqual(self.errors(dungeon={"truth": text}), "")

    def test_only_data_and_pictures_get_in(self):
        for name in ("foundry/game.zip", "characters.json", "art/run.mjs", ".env", "session-guide.md", "art/furniture/deep/x.png"):
            shutil.rmtree(self.main / "one-shots" / "reed-king", ignore_errors=True)
            self.assertIn("may not be shared", self.errors(files={name: b"x"}), name)

    def test_a_link_out_of_the_folder_is_stopped(self):
        folder = self.game(self.main)
        (folder / "art" / "a.png").symlink_to("/etc/passwd")
        self.assertIn("is a link", "\n".join(shared_check.check(folder)[0]))

    def test_pictures_are_what_they_say_and_hide_nothing(self):
        for name, data, what in (("art/a.png", b"MZ", "not really"), ("art/a.png", png((b"tEXt", b"prompt\0x")), "hidden details"),
                                 ("art/a.png", png() + b"PK", "damaged"), ("art/a.webp", webp((b"VP8 ", b"xx"), (b"EXIF", b"gps")), "hidden details"),
                                 ("art/a.png", png((b"prVt", b"x")), "hidden details"), ("art/a.webp", webp((b"VP8 ", b"xx"), (b"ABCD", b"x")), "hidden details"),
                                 ("art/a.jpg", SCAN + b"\xff\xd9me@example.com\xff\xd9", "damaged"),
                                 ("art/a.jpg", SCAN + b"\xff\xfe\x00\x04ab\xff\xda\x00\x02ab\xff\xd9", "hidden details"),
                                 ("art/a.jpg", b"\xff\xd8\xff\xe1\x00\x04ab\xff\xda\x00\x02\xff\xd9", "hidden details")):
            shutil.rmtree(self.main / "one-shots" / "reed-king", ignore_errors=True)
            self.assertIn(what, self.errors(files={name: data}))

    def test_a_jpeg_with_several_scans_passes(self):
        self.assertEqual(self.errors(files={"art/a.jpg": SCAN + b"\xff\xda\x00\x02c\xff\xd0d\xff\xd9"}), "")

    def test_names_from_other_books_are_a_warning(self):
        errors, warnings = shared_check.check(self.game(self.main, dungeon={"truth": "Two Mind Flayers wait."}))
        self.assertEqual(errors, [])
        self.assertIn("mind flayer", warnings[0])

    def test_the_facts_must_be_right(self):
        self.assertIn("confirmed", self.errors(own_work=False))
        self.assertIn("disagree on level", self.errors(level=6))
        self.assertIn("license must be", self.errors(license="MIT"))
        folder = self.game(self.main)
        (folder / "README.md").write_text("Buy gold here", encoding="utf-8")
        self.assertIn("README.md is not the page", "\n".join(shared_check.check(folder)[0]))

    def test_the_page_can_not_be_used_to_inject_markdown(self):
        folder = self.game(self.main, title="[x](y) ![z](q) @someone `a`")
        text = (folder / "README.md").read_text(encoding="utf-8")
        self.assertIn(r"\[x\]\(y\) \!\[z\]\(q\)", text)
        self.assertNotIn("@someone", text)

    def test_nothing_can_freeze_the_build_or_name_a_file_elsewhere(self):
        self.assertIn("page of 1 to", self.errors(layout={"page": {"squares_w": 90000, "squares_h": 9}}))
        self.assertIn("number over", self.errors(layout={"rooms": [{"rect": {"x0": 0, "y0": 0, "x1": 100000, "y1": 100000}}]}))
        self.assertIn("number over", self.errors(dungeon={"rooms": {"1": {"water": [{"x1": 1e300}]}}}))
        self.assertIn("more than 30 rooms", self.errors(layout={"rooms": [{}] * 31}))
        self.assertIn("more than 400", self.errors(dungeon={"rooms": {"1": {"fight": [{"monster": "m1", "count": 40}] * 11}}}))
        self.assertIn("a count", self.errors(dungeon={"rooms": {"1": {"fight": [{"monster": "m1", "count": 9999}]}}}))
        self.assertIn("token_key", self.errors(dungeon={"monsters": {"m1": {"token_key": "../../secret"}}}))
        self.assertIn("token_key", self.errors(dungeon={"monsters": {"m1": {"name": "../../secret"}}}))

    def pull(self):
        pull = self.tmp / "pull"
        shutil.copytree(self.main, pull)
        return pull

    def test_a_pull_request_adds_one_one_shot(self):
        pull = self.pull()
        self.game(pull)
        self.assertEqual(check_pull_request.review(self.main, pull), ([], []))
        self.game(pull, slug="second")
        self.assertIn("Send one at a time", check_pull_request.review(self.main, pull)[0][0])

    def test_nobody_can_take_over_a_name(self):
        self.game(self.main)
        pull = self.pull()
        self.game(pull, oneshot="22222222-2222-4222-8222-222222222222")
        self.assertIn("already called", "\n".join(check_pull_request.review(self.main, pull)[0]))
        self.game(pull, summary="Better.")
        errors, warnings = check_pull_request.review(self.main, pull)
        self.assertEqual(errors, [])
        self.assertIn("comes from its author", warnings[-1])

    def test_changes_to_the_library_itself_are_pointed_out(self):
        pull = self.pull()
        (pull / "tools").mkdir()
        (pull / "tools" / "x.py").write_text("", encoding="utf-8")
        self.assertIn("Only the owner", check_pull_request.review(self.main, pull)[1][0])

    def test_the_catalogue_lists_files_and_leaves_out_bad_ones(self):
        self.game(self.main)
        self.game(self.main, slug="bad", own_work=False)
        data, left_out = build_catalogue.catalogue(self.main, "abc")
        self.assertEqual([g["slug"] for g in data["one_shots"]], ["reed-king"])
        self.assertIn("art/map-floor.png", [f["path"] for f in data["one_shots"][0]["files"]])
        self.assertEqual(len(left_out), 1)
        self.assertIn("| [The Reed King](", build_catalogue.page(data, "https://x"))

    def test_everything_in_the_library_passes(self):
        for folder in (p for p in (ROOT / "one-shots").iterdir() if p.is_dir()):
            self.assertEqual(shared_check.check(folder)[0], [], folder.name)


if __name__ == "__main__":
    unittest.main()
