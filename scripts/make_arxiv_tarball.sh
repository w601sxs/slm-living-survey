#!/usr/bin/env bash
# Package latex/ for an arXiv replacement upload.
# The bibliography is a handwritten thebibliography in bib.tex, so there is no BibTeX step and no .bbl.
# 00README.json tells arXiv to build main_paper.tex with pdflatex.
# Usage: scripts/make_arxiv_tarball.sh [out.tar.gz]
set -euo pipefail

out="${1:-arxiv-submission.tar.gz}"
cd latex
[[ -f main_paper.tex && -f 00README.json ]] || { echo "run from the repo root; latex/main_paper.tex and latex/00README.json are required" >&2; exit 1; }

files=$(find . -maxdepth 2 -type f \( -name '*.tex' -o -name '*.sty' -o -name '*.cls' \
  -o -name '*.png' -o -name '*.jpg' -o -name '*.jpeg' -o -name '*.pdf' -o -name '00README.json' -o -name '*.dat' \) \
  ! -name 'main_paper.pdf' | sed 's|^\./||' | sort)
tar -czf "../$out" $files
echo "wrote $out ($(echo "$files" | wc -l | tr -d ' ') files)"
