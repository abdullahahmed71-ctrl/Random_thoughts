import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_site import PREFIX, export_posts, public_url, serialize


def record(ident="p_abcd", collection="timeline", **overrides):
    value = {"id": ident, "collection": collection, "text": "বাংলা <script>alert(1)</script>",
             "caption_text": "", "date_iso": "2020-02-03T10:11:12", "date_raw": "Feb 3, 2020",
             "tags": [{"id": "science", "evidence": "private evidence"}], "notes": "private note",
             "source_file": "/private/archive.html", "media": ["private.jpg"],
             "external_links": [], "duplicate_of": ""}
    value.update(overrides)
    return value


class PublicationTests(unittest.TestCase):
    themes = [{"id": "science"}]
    policy = {"mode": "timeline-text", "include_ids": [], "exclude_ids": []}

    def test_only_timeline_with_text_is_exported(self):
        records = [record(), record("p_abce", text="", caption_text="Caption only"),
                   record("p_abcf", text="", caption_text="", media=["photo.jpg"])]
        records += [record("p_" + name, collection=name) for name in
                    ["archived", "trash", "edit_history", "other_profiles"]]
        result = export_posts(records, self.themes, self.policy)
        self.assertEqual({p["id"] for p in result}, {"p_abcd", "p_abce"})

    def test_public_fields_and_bengali_are_preserved(self):
        post = export_posts([record()], self.themes, self.policy)[0]
        self.assertNotIn("notes", post)
        self.assertNotIn("source_file", post)
        self.assertNotIn("media", post)
        self.assertEqual(post["themes"], ["science"])
        blob = serialize({"posts": [post]})
        self.assertNotIn("<script>", blob)
        decoded = json.loads(blob[len(PREFIX):-2])
        self.assertEqual(decoded["posts"][0]["text"], record()["text"])

    def test_explicit_selection_exclusions_and_repeat_target(self):
        policy = {"mode": "selected", "include_ids": ["p_abcd", "p_abce"], "exclude_ids": ["p_abcd"]}
        result = export_posts([record(), record("p_abce", duplicate_of="p_abcd")], self.themes, policy)
        self.assertEqual([p["id"] for p in result], ["p_abce"])
        self.assertEqual(result[0]["duplicateOf"], "")

    def test_selection_cannot_publish_a_deleted_post(self):
        with self.assertRaises(ValueError):
            export_posts([record(collection="trash")], self.themes,
                         {"mode": "selected", "include_ids": ["p_abcd"]})

    def test_reject_unknown_exclusions_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            export_posts([record()], self.themes, {**self.policy, "exclude_ids": ["p_missing"]})
        with self.assertRaises(ValueError):
            export_posts([record(), record()], self.themes, self.policy)

    def test_unsafe_links_are_removed_and_query_tokens_stripped(self):
        for value in ["javascript:alert(1)", "file:///private/picture.jpg", "../archive.html",
                      "http://localhost/x", "http://127.0.0.1", "http://192.168.1.10",
                      "https://user:password@example.com", "https://example.com:bad", "//example.com"]:
            with self.subTest(value=value):
                self.assertIsNone(public_url(value))
        self.assertEqual(public_url("https://example.com/post?id=4&access_token=secret&utm_source=fb#text"),
                         "https://example.com/post?id=4#text")


if __name__ == "__main__":
    unittest.main()
