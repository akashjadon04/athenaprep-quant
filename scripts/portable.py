"""Create an offline reviewer page from the built site and recorded evidence."""

import base64
from pathlib import Path
import re
import json
import sys
import zipfile


def build(folder, target):
    assets = folder / "interactive"
    (js,) = assets.glob("index-*.js")
    (css,) = assets.glob("index-*.css")
    source = js.read_text()
    assert "</script" not in source.lower()

    def font(m):
        raw = (assets / m[1]).read_bytes()
        return "url(data:font/woff2;base64," + base64.b64encode(raw).decode() + ")"

    style = re.sub(r"url\(\./([\w.-]+\.woff2)\)", font, css.read_text())
    html = (folder / "index.html").read_text()
    html = re.sub(r'<script type="module".*?</script>', "", html)
    html = re.sub(
        r'<link rel="stylesheet".*?>', lambda _: f"<style>{style}</style>", html
    )
    data = []
    for name in ("examples", "hard", "qualification", "challenges", "confirm"):
        obj = json.loads((folder / (name + ".json")).read_text())
        literal = json.dumps(obj, separators=(",", ":")).replace("<", "\\u003c")
        data.append(
            f'<script id="./{name}.json" type="application/json">{literal}</script>'
        )
    html = html.replace(
        "</body>", "".join(data) + f'<script type="module">{source}</script></body>'
    )
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("AthenaPrep/Open.html", html)
        for filename in (
            "AthenaPrep-Submission.pdf",
            "AthenaPrep-24-Verified.pdf",
            "AthenaPrep-Submission.mp4",
            "Overview.png",
            "Third-party-notices.txt",
        ):
            z.write(folder / filename, "AthenaPrep/" + filename)
    print(target, target.stat().st_size)


if __name__ == "__main__":
    build(Path("docs"), Path(sys.argv[1]))
