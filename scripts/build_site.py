#!/usr/bin/env python3
"""Export an explicit, portable subset of the private post library. Standard library only."""
import argparse
import ipaddress
import json
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "window.POST_LIBRARY="
SENSITIVE = {"access_token", "token", "auth", "authorization", "session", "sessionid",
             "code", "password", "key", "signature", "sig", "fbclid"}


def public_url(value):
    """Keep ordinary external web links, stripping credentials and tracking parameters."""
    if not isinstance(value, str) or any(ord(c) < 32 for c in value) or "\\" in value:
        return None
    try:
        parts = urlsplit(value.strip())
        host = (parts.hostname or "").lower().rstrip(".")
        if parts.scheme.lower() not in {"http", "https"} or not host:
            return None
        if parts.username is not None or parts.password is not None:
            return None
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            if "." not in host:
                return None
        # Also forces validation of malformed port numbers.
        _ = parts.port
        query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                 if k.lower() not in SENSITIVE and not k.lower().startswith("utm_")]
        return urlunsplit((parts.scheme.lower(), parts.netloc, parts.path,
                           urlencode(query), parts.fragment))
    except (ValueError, TypeError):
        return None


def load_policy(path):
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("mode") not in {"timeline-text", "selected"}:
        raise ValueError("mode must be timeline-text or selected")
    for name in ("include_ids", "exclude_ids"):
        values = policy.get(name, [])
        if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
            raise ValueError(f"{name} must be a list of post IDs")
    return policy


def export_posts(records, themes, policy):
    theme_ids = {t["id"] for t in themes}
    include, exclude = set(policy.get("include_ids", [])), set(policy.get("exclude_ids", []))
    posts, seen, eligible = [], set(), set()
    for record in records:
        ident = record["id"]
        if ident in seen:
            raise ValueError(f"Duplicate record ID: {ident}")
        seen.add(ident)
        # Selection can never reintroduce deleted/archived records or edit history.
        if record.get("collection") != "timeline":
            continue
        text = record.get("text", "").strip()
        caption = record.get("caption_text", "").strip()
        if not (text or caption):
            continue
        eligible.add(ident)
        if ident in exclude or (policy["mode"] == "selected" and ident not in include):
            continue
        links = list(dict.fromkeys(u for raw in record.get("external_links", [])
                                   if (u := public_url(raw))))
        posts.append({
            "id": ident,
            "date": record.get("date_iso", ""),
            "dateLabel": record.get("date_raw", ""),
            "text": text,
            "caption": caption if caption != text else "",
            "language": record.get("language", "No language detected"),
            "themes": list(dict.fromkeys(tag_id for tag in record.get("tags", [])
                                         if (tag_id := tag.get("id") if isinstance(tag, dict) else tag) in theme_ids)),
            "links": links,
            "duplicateOf": record.get("duplicate_of", ""),
        })
    if include - eligible:
        raise ValueError("include_ids contains unknown or ineligible timeline IDs")
    if exclude - seen:
        raise ValueError("exclude_ids contains unknown IDs")
    ids = {p["id"] for p in posts}
    for post in posts:
        if post["duplicateOf"] not in ids:
            post["duplicateOf"] = ""
    posts.sort(key=lambda p: (p["date"], p["id"]), reverse=True)
    return posts


def serialize(payload):
    # The payload is an external JS file, but also keep it safe to embed in HTML.
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return PREFIX + data.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True,
                        help="Private library containing posts.jsonl and themes.json")
    args = parser.parse_args()
    policy = load_policy(ROOT / "publication.json")
    rules = json.loads((args.library / "themes.json").read_text(encoding="utf-8"))
    themes = [{"id": t["id"], "name": t["name"], "description": t["description"]} for t in rules]
    with (args.library / "posts.jsonl").open(encoding="utf-8") as handle:
        posts = export_posts((json.loads(line) for line in handle if line.strip()), themes, policy)
    payload = {"version": 1, "themes": themes, "posts": posts}
    target = ROOT / "docs/assets/posts.js"
    target.parent.mkdir(parents=True, exist_ok=True)
    # Replace only after validation and serialization have succeeded.
    temporary = target.with_suffix(".tmp")
    temporary.write_text(serialize(payload), encoding="utf-8")
    temporary.replace(target)
    print(f"Built {len(posts):,} timeline text posts; {target.stat().st_size / 1_000_000:.2f} MB.")


if __name__ == "__main__":
    main()
