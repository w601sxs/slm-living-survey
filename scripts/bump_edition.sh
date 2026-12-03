#!/usr/bin/env bash
# Start a new edition: updates latex/edition.tex and CITATION.cff.
# Usage: scripts/bump_edition.sh 2027.2
# Run from the repo root. Review the diff, then add a changelog row by hand.
set -euo pipefail

new="${1:?usage: bump_edition.sh YYYY.Q   e.g. 2027.2}"
[[ "$new" =~ ^([0-9]{4})\.([1-4])$ ]] || { echo "edition must look like 2027.2" >&2; exit 1; }
year="${BASH_REMATCH[1]}"; q="${BASH_REMATCH[2]}"
seasons=(_ Winter Spring Summer Fall)
season="${seasons[$q]} $year"
release_dates=(_ 03-31 06-30 09-30 12-20)
date_released="$year-${release_dates[$q]}"

tex=latex/edition.tex
old_num=$(perl -ne 'print $1 if /\\EditionNumber\}\{([^}]*)\}/' "$tex")
old_season=$(perl -ne 'print $1 if /\\EditionSeason\}\{([^}]*)\}/' "$tex")
old_v=$(perl -ne 'print $1 if /\\ArxivVersion\}\{v([0-9]+)\}/' "$tex")
[[ -n "$old_num" && -n "$old_v" ]] || { echo "could not read current edition from $tex" >&2; exit 1; }
[[ "$new" != "$old_num" ]] || { echo "already at $new" >&2; exit 1; }
new_v=$((old_v + 1))

perl -pi -e "
  s/(\\\\EditionSeason\\}\\{)[^}]*/\${1}$season/;
  s/(\\\\EditionNumber\\}\\{)[^}]*/\${1}$new/;
  s/(\\\\ArxivVersion\\}\\{)v[0-9]+/\${1}v$new_v/;
  s/(\\\\Supersedes\\}\\{)[^}]*/\${1}v$old_v ($old_season, $old_num)/;
" "$tex"

perl -pi -e "
  s/^version: .*/version: \"$new\"/;
  s/^date-released: .*/date-released: \"$date_released\"/;
" CITATION.cff

echo "Edition $old_num (arXiv v$old_v) -> $new $season (arXiv v$new_v)"
echo "Next: add a row to latex/changelog.tex and README.md, update the README badge, then tag v$new."
