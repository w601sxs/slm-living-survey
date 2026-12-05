# Quarterly release checklist

| Edition | Paper cutoff | Post to arXiv by |
|---|---|---|
| Winter (YYYY.1) | ~17 Mar | 31 Mar |
| Spring (YYYY.2) | ~16 Jun | 30 Jun |
| Summer (YYYY.3) | ~16 Sep | 30 Sep |
| Fall (YYYY.4) | ~5 Dec | ~20 Dec (arXiv is slower over the holidays) |

## All quarter
- [ ] Add new papers to `papers/papers.csv` as they appear, and triage `paper-suggestion` issues.

## Cutoff week (two weeks before posting)
- [ ] Freeze the list: only papers dated before the cutoff go into this edition.
- [ ] Assign sections and tables to co-authors.

## Writing (about 10 days)
- [ ] Fold new papers into the text and tables; update the paper count in the abstract.
- [ ] Add new references to `latex/bib.tex` as `\bibitem` entries (there is no .bib file or BibTeX step).
- [ ] `scripts/bump_edition.sh YYYY.Q`
- [ ] Add a row to `latex/changelog.tex` and to the Editions table in `README.md`; update the README badge.
- [ ] Rebuild the reference list before the figures, with the techniques sweep first so its keys win duplicate matches: `S=papers/sweeps/<edition>; python3 scripts/build_refs.py latex/refs_<edition>.tex $S/sweep_techniques.json $S/sweep_general.json $S/sweep_task_domain.json $S/sweep_agents_eval.json $S/sweep_system1.json $S/sweep_late2026.json` (`sweep_effective_size.json` is not a reference file).
- [ ] Regenerate the data figures after the text is final: `python3 scripts/punch_index.py`, `python3 scripts/atlas.py`, `python3 scripts/lineage_recipes.py`, `python3 scripts/leaderboard_fig.py`, `python3 scripts/eval_matrix.py` (Atlas, Punch Index, recipe matrix, family tree, leaderboard, benchmark matrix). Then check the website locally with `python3 scripts/build_site.py && python3 -m http.server -d _site`; the release workflow rebuilds and publishes it on the tag. Review open `paper-suggestion` issues during the sweep and close each with the edition that adds it or the reason it was not added. Add new effective-size claims to `punch_index.py`, give each one an entry in `scripts/punch_sources.json` (paper, Hugging Face model and reference cards, benchmark datasets, scores, source check), and run `python3 scripts/check_punch_sources.py`, which fails on a missing entry or a broken link. Add new lineage/recipe facts, with sources, to `papers/sweeps/<edition>/lineage_recipes.json`.
- [ ] Build locally (`cd latex && tectonic main_paper.tex`, or pdflatex) and check page 1 shows the new edition in the date line and footnote.

## Release day
- [ ] `git tag vYYYY.Q && git push --tags`. CI builds the PDF and `arxiv-vYYYY.Q.tar.gz` and creates a GitHub release.
- [ ] On arXiv: **Replace** 2501.05465 (don't submit a new paper). Upload the tarball and keep the title unchanged:
  `Small Language Models (SLMs) Can Still Pack a Punch: A Living Survey`
- [ ] Update the first sentence of the abstract:
  `This is the <Season YYYY> edition (YYYY.Q, arXiv vN) of a survey updated quarterly; the latest edition and changelog are at https://github.com/w601sxs/slm-living-survey.`
- [ ] Comments field:
  `vN: <Season YYYY> edition (YYYY.Q). Adds [N] papers published <months>; [main change]. Supersedes vN-1. Updated quarterly; cite arXiv:2501.05465 for the latest edition or arXiv:2501.05465vN for a specific one. [P] pages, [F] figures.`
- [ ] If authors were added, update `CITATION.cff` and the README BibTeX.

## Afterwards
- [ ] Once arXiv announces it (the next business day), post the link to the release.
- [ ] Two to six weeks later, check that Google Scholar shows the current title, and merge any duplicate rows on your profile.
