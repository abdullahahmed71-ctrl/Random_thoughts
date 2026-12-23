#!/usr/bin/env python3
"""Check the committed website without needing the private Facebook export."""
import json
import re
import subprocess
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build_site import PREFIX, ROOT, load_policy, public_url

PUBLIC_FILES = {"index.html", "about.html", ".nojekyll", "assets/site.css", "assets/app.js", "assets/posts.js"}
REPO_FILES = {".gitignore", ".gitattributes", "README.md", "publication.json",
              "scripts/build_site.py", "scripts/check_site.py", "tests/test_build_site.py",
              ".github/workflows/check.yml"} | {"docs/" + p for p in PUBLIC_FILES}
POST_FIELDS = {"id", "date", "dateLabel", "text", "caption", "language", "themes", "links", "duplicateOf"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.inline_script = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script" and "src" not in attributes:
            self.inline_script = True
        for name in ("href", "src"):
            if name in attributes:
                self.links.append(attributes[name])


def main():
    docs = ROOT / "docs"
    actual = {p.relative_to(docs).as_posix() for p in docs.rglob("*") if p.is_file()}
    require(actual == PUBLIC_FILES, "Unexpected or missing files in docs/")
    require(not any(p.is_symlink() for p in docs.rglob("*")), "Website must not contain symlinks")
    for page in docs.glob("*.html"):
        parser = LocalLinks()
        parser.feed(page.read_text(encoding="utf-8"))
        require(not parser.inline_script, f"Inline script in {page.name}")
        for url in parser.links:
            parts = urlsplit(url)
            require(not parts.scheme and not parts.netloc, f"Unexpected external asset in {page.name}")
            require(not parts.path.startswith("/"), f"Root-relative URL breaks project Pages: {url}")
            if parts.path:
                target = (page.parent / unquote(parts.path)).resolve()
                require(docs.resolve() in target.parents, "Link escapes the public website")
                require(target.is_file(), f"Missing local link: {url}")
    blob = (docs / "assets/posts.js").read_text(encoding="utf-8")
    require(blob.startswith(PREFIX) and blob.endswith(";\n"), "Invalid generated data envelope")
    payload = json.loads(blob[len(PREFIX):-2])
    require(set(payload) == {"version", "themes", "posts"} and payload["version"] == 1, "Unexpected payload fields")
    for theme in payload["themes"]:
        require(set(theme) == {"id", "name", "description"}, "Private rule fields in theme data")
    theme_ids = {t["id"] for t in payload["themes"]}
    require(len(theme_ids) == len(payload["themes"]), "Repeated theme ID")
    ids = set()
    for p in payload["posts"]:
        require(set(p) == POST_FIELDS, "Unexpected post fields in public data")
        require(re.fullmatch(r"p_[a-f0-9]+", p["id"]) is not None, "Malformed post ID")
        require(p["id"] not in ids, "Repeated post ID")
        ids.add(p["id"])
        require(bool(p["text"].strip() or p["caption"].strip()), "Post without text")
        require(set(p["themes"]) <= theme_ids, "Unknown theme")
        for url in p["links"]:
            require(public_url(url) == url, "Unsafe or unsanitized outgoing URL")
        if p["date"]:
            datetime.fromisoformat(p["date"])
    require(all(not p["duplicateOf"] or p["duplicateOf"] in ids for p in payload["posts"]), "Missing repeat target")
    policy = load_policy(ROOT / "publication.json")
    require(not ids.intersection(policy.get("exclude_ids", [])), "Excluded post is still in the website; rebuild")
    if policy["mode"] == "selected":
        require(ids == set(policy.get("include_ids", [])) - set(policy.get("exclude_ids", [])), "Selection changed; rebuild")
    require("/home/ahmed/" not in blob and "../facebook-" not in blob, "Local archive path in public data")
    require(all(p.stat().st_size < 50_000_000 for p in docs.rglob("*") if p.is_file()), "Oversized website file")
    if (ROOT / ".git").exists():
        result = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                                cwd=ROOT, check=True, capture_output=True)
        git_files = set(result.stdout.decode().rstrip("\0").split("\0")) - {""}
        require(git_files <= REPO_FILES, "Unexpected file would be included in Git")
        # Check representative private files, including inside the public directory.
        probes = ["posts.sqlite", "config.json", ".env", "backups/private.txt", "docs/posts.jsonl", "docs/assets/private.csv"]
        for probe in probes:
            result = subprocess.run(["git", "check-ignore", "-q", probe], cwd=ROOT)
            require(result.returncode == 0, f"Private file not ignored: {probe}")
    print(f"PASS: {len(payload['posts']):,} text posts, {len(theme_ids)} themes, local links, public fields and repository exclusions.")


if __name__ == "__main__":
    main()
