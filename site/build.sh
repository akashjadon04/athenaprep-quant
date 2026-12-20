#!/bin/sh
# Vercel uses site/ as the project root. Build both UIs from this same commit.
set -eu
cd "$(dirname "$0")/.."
npm ci --prefix web --include=dev --no-audit --no-fund
npm run build --prefix web
(cd web && node preview.mjs)
python3 -m scripts.prepare_site --hosted

# Fail before publishing if the reader evidence or live writer is missing.
for file in public/index.html public/review.html public/challenges.json \
    public/studio-data/items.json public/AthenaPrep-Submission.pdf \
    public/AthenaPrep-Submission.mp4 app/portal.py app/compact.py api/challenge.py
do
    test -s "site/$file" || { echo "Missing site/$file" >&2; exit 1; }
done
