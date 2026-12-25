"""Give each script on the web pages an address that changes with its contents.

    python figures/web_versions.py

Browsers keep a file for ten minutes after a visit. Without this, a visitor can get a
new page together with old scripts, and new buttons then do nothing. Run it after
changing any script in ``docs``. A test fails if it was forgotten.
"""

import re
from hashlib import sha256
from pathlib import Path

DOCS = Path(__file__).resolve().parents[3] / "docs"
PAGES = (DOCS / "index.html", DOCS / "air-hockey" / "index.html")


def versioned(page):
    """The page's text, with the version of each of its scripts."""
    def script(match):
        # Line endings are ignored, because Git changes them on Windows
        contents = (page.parent / match[1]).read_bytes().replace(b"\r\n", b"\n")
        return f'<script src="{match[1]}?v={sha256(contents).hexdigest()[:8]}">'

    return re.sub(r'<script src="([^"?:]+)(?:\?v=\w+)?">', script, page.read_text(encoding="utf-8"))


if __name__ == "__main__":
    for path in PAGES:
        path.write_text(versioned(path), encoding="utf-8", newline="\n")
