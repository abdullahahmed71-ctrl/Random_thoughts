# Ahmed Abdullah · The post library

A self-contained, searchable website prepared from the organized Facebook post library. Built for GitHub Pages with plain HTML, CSS and JavaScript. No package installation, database, API key or backend is needed to serve it.

**Status:** prepared locally. No remote repository, push or deployment has been made.

## Content in this edition

The November 21, 2026 library export supplies timeline posts with text or captions. Bengali and English text and exported dates are preserved. All qualifying timeline text is included, regardless of its original Facebook audience; that audience is not known from this catalogue. Review this edition before making the website or repository public.

Deleted and archived posts, edit history, posts on other profiles/pages, personal curation notes, original HTML, media, databases, backups and source paths are excluded. Matching repeats remain in the dataset and are hidden by default in the reader. External web links remain clickable; known token and tracking query parameters are stripped. This is not an anonymization of the post text.

## Files

```text
docs/                       Complete website; future Pages publishing folder
  index.html                Searchable reader
  about.html                Collection notes
  .nojekyll                 Serve the static files directly
  assets/
    site.css                Responsive layout and typography
    app.js                  Search, filters, pagination and post links
    posts.js                Generated public text data
publication.json            Content inclusion/exclusion policy
scripts/build_site.py       Rebuild from the separate private library
scripts/check_site.py       Validate the website and repository exclusions
tests/test_build_site.py    Publication boundary and text-preservation tests
.github/workflows/check.yml Checks only; does not deploy
```

`docs/` is self-contained. All asset and page links are relative, so it works under a GitHub project repository URL as well as a custom domain. The original Facebook export and organized library stay outside this repository. The allowlist in `.gitignore` keeps accidental archive copies, databases and new unreviewed files out of ordinary `git add` operations. Git's force-add option can override this protection.

## Preview locally

From this folder:

```bash
python3 -m http.server 8000 --directory docs --bind 127.0.0.1
```

Open [the local preview](http://127.0.0.1:8000). Stop the server with Ctrl+C. The page also uses ordinary script files rather than fetching data, so `docs/index.html` can be opened directly in a modern browser.

## Update or remove posts

The builder uses Python 3.9+ and only its standard library. The website itself does not require Python.

1. Edit `publication.json`. Keep `"mode": "timeline-text"` for all timeline text. Add any IDs to `exclude_ids` to remove them. IDs are visible at the end of each post's permanent link.
2. For a smaller curated edition, change the mode to `"selected"` and list the desired post IDs in `include_ids`. Deleted, archived and other non-timeline records remain ineligible even when listed. An empty selection produces an empty collection.
3. Rebuild using the path to your private **Facebook_Post_Library** folder, not the original raw export:

```bash
python3 scripts/build_site.py --library '/path/to/Facebook_Post_Library'
python3 -m unittest discover -s tests
python3 scripts/check_site.py
```

Rebuilding changes `docs/assets/posts.js`; it does not copy or edit the private library. Unknown post IDs stop the build rather than silently applying the wrong selection. Retain the private library separately for future updates.

Theme labels and descriptions are copied from the existing organization. Many tags are automatic suggestions; they are not claims about the author's beliefs. Body text is inserted with `textContent`, not interpreted as HTML. Search and filtering run locally in the visitor's browser. No external fonts, images, scripts or analytics are loaded.

## GitHub Pages readiness

The intended publishing source is the `main` branch's `/docs` folder. GitHub supports this [branch-and-folder publishing arrangement](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). The checked-in website can be served without a build step or access to the private export. Repository creation, pushing and enabling Pages are intentionally left for the next step.

The GitHub workflow runs the same Python checks on pushes and pull requests. It does not publish a site. Rights in original writing, quotations and shared material remain with their respective authors; no blanket content license is assigned here.
