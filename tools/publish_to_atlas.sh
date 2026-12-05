#!/bin/bash
# Publish site/ as a page of Katrina's Atlas:
#   https://alexhogarth.github.io/katrina-atlas/pint-point/
# Copies site/ into the Atlas repo's wwwroot/pint-point/ (served as static files by the
# Blazor app's GitHub Pages deploy) and commits. Pass --push to push (Actions then deploys).
set -euo pipefail
cd "$(dirname "$0")/.."
atlas=${ATLAS_REPO:-$HOME/repos/katrina-atlas}
rel=KatrinaApp.Client/wwwroot/pint-point
src=$(git rev-parse --short HEAD 2>/dev/null || echo local)
git -C "$atlas" pull -q --ff-only
mkdir -p "$atlas/$rel"
# Replace the previously published files (only ones tracked under pint-point/).
(cd "$atlas" && git ls-files -z -- "$rel" | xargs -0 -r rm -f)
cp -r site/. "$atlas/$rel/"
git -C "$atlas" add -A -- "$rel"
if git -C "$atlas" diff --cached --quiet; then echo "Nothing changed."; exit 0; fi
git -C "$atlas" commit -q -m "${MSG:-Pint Point: update game (pint-point $src)}"
git -C "$atlas" log --oneline -1
if [ "${1:-}" = "--push" ]; then
  git -C "$atlas" push origin main
  echo "Pushed. Live in a few minutes: https://alexhogarth.github.io/katrina-atlas/pint-point/"
fi
