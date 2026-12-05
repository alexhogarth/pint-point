#!/bin/bash
# Publish site/ to the gh-pages branch, which GitHub Pages serves at
# https://alexhogarth.github.io/pint-point/
# Uses a persistent checkout in .deploy/ (git-ignored); only tracked files are replaced.
set -euo pipefail
cd "$(dirname "$0")/.."
remote=$(git remote get-url --push origin)
src=$(git rev-parse --short HEAD 2>/dev/null || echo local)
if [ ! -d .deploy/.git ]; then
  git init -q -b gh-pages .deploy
  git -C .deploy remote add origin "$remote"
  git -C .deploy fetch -q origin gh-pages 2>/dev/null && git -C .deploy reset -q --soft FETCH_HEAD || true
fi
(cd .deploy && git ls-files -z | xargs -0 -r rm -f)
cp -r site/. .deploy/
touch .deploy/.nojekyll
git -C .deploy config user.name "$(git config user.name)"
git -C .deploy config user.email "$(git config user.email)"
git -C .deploy add -A
if git -C .deploy diff --cached --quiet; then echo "Nothing changed."; else git -C .deploy commit -q -m "Deploy site from $src"; fi
git -C .deploy push -u origin gh-pages
echo "Published: https://alexhogarth.github.io/pint-point/"
