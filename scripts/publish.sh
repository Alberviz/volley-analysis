#!/usr/bin/env bash
set -euo pipefail
deny="$1"
out="$2"
root="$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel)"
rm -rf "$out"
mkdir -p "$out"
git -C "$root" archive HEAD | tar -x -C "$out"
rm -rf "$out"/mockup "$out"/docs/relevo-*.md "$out"/docs/encargo-*.md
found=0
while IFS= read -r word; do
  [ -z "$word" ] && continue
  if grep -rniI --exclude-dir=.git -e "$word" "$out" >/dev/null; then
    grep -rniI --exclude-dir=.git -e "$word" "$out" | sed "s|^$out/||" | head -20
    found=1
  fi
  if find "$out" -iname "*$word*" | grep -q .; then
    find "$out" -iname "*$word*"
    found=1
  fi
done < "$deny"
bad=$(find "$out" -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.pt' -o -iname '*.jsonl' \))
if [ -n "$bad" ]; then
  echo "$bad"
  found=1
fi
if [ "$found" = 1 ]; then
  echo "publish: hay contenido prohibido; no se publica" >&2
  exit 1
fi
echo "publish: $out limpio"
