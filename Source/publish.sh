#!/bin/bash
# Publishes the commit at HEAD, and only if everything checks out. Run from the repository root.
stop() { echo "NOT PUBLISHED: $1"; exit 1; }
[ -z "$(git status --porcelain)" ] || stop "there are changes that aren't committed"
n="0.9.$(git rev-list --count HEAD)"
grep -q "<modVersion>$n</modVersion>" About/About.xml || stop "About.xml isn't stamped $n"
grep -q "Build $n" About/About.xml || stop "the description isn't stamped $n"
[ -f "Changelog/$n.bbcode" ] || stop "no change notes for $n"
python3 Source/Art/verify_art.py || stop "the art check found the problems above"
git push origin "HEAD:main" "HEAD:refs/heads/build/$n" || stop "the upload failed"
echo "published $n"
