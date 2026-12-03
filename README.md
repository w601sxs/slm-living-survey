# Small Language Models (SLMs) Can Still Pack a Punch: A Living Survey

[![Latest edition](https://img.shields.io/badge/latest-Winter%202027%20(2027.1)-blue)](https://arxiv.org/abs/2501.05465)
[![arXiv](https://img.shields.io/badge/arXiv-2501.05465-b31b1b)](https://arxiv.org/abs/2501.05465)

A survey of small language models (about 1–9B parameters), updated **every quarter** under a single arXiv ID. 

**Latest edition: Winter 2027 (2027.1), arXiv v3.** [Read on arXiv](https://arxiv.org/abs/2501.05465) · [PDF](https://arxiv.org/pdf/2501.05465)

## Editions

| Edition | Released | arXiv | Changes |
|---|---|---|---|
| **Winter 2027 (2027.1)** | Mar 2027 | [v3](https://arxiv.org/abs/2501.05465v3) | Renamed "A Living Survey"; +N papers (Jan–Mar 2027); [new section] |
| 2026 edition | 14 May 2026 | [v2](https://arxiv.org/abs/2501.05465v2) | Major revision; 5 new co-authors |
| Original | 3 Jan 2025 | [v1](https://arxiv.org/abs/2501.05465v1) | First release |

### Release schedule

| Edition | Paper cutoff | Posted to arXiv by |
|---|---|---|
| Winter (YYYY.1) | ~17 Mar | 31 Mar |
| Spring (YYYY.2) | ~16 Jun | 30 Jun |
| Summer (YYYY.3) | ~16 Sep | 30 Sep |
| Fall (YYYY.4) | ~5 Dec | ~20 Dec (holiday delays) |

## Suggest a paper

Open an issue using the **Paper suggestion** template, or send a PR that adds a row to [`papers/papers.csv`](papers/papers.csv). Papers are added to the list as they come in and appear in the next edition.

## How to cite

**Latest edition** (recommended):

```bibtex
@misc{slm_living_survey,
  title         = {Small Language Models ({SLMs}) Can Still Pack a Punch: A Living Survey},
  author        = {Gupta, Akanksha and Thomas, Bijo and Asnani, Harshita and Madduru, Phanindra Reddy and Feroze, Samia and Subramanian, Shreyas and Elango, Vikram and Gungor, Mecit},
  year          = {2025},
  eprint        = {2501.05465},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  doi           = {10.48550/arXiv.2501.05465},
  note          = {Living survey, updated quarterly},
  url           = {https://arxiv.org/abs/2501.05465}
}
```

**A specific edition** (for example, to say what was known as of a given date):

```bibtex
@misc{slm_living_survey_2027_1,
  title         = {Small Language Models ({SLMs}) Can Still Pack a Punch: A Living Survey},
  author        = {Gupta, Akanksha and Thomas, Bijo and Asnani, Harshita and Madduru, Phanindra Reddy and Feroze, Samia and Subramanian, Shreyas and Elango, Vikram and Gungor, Mecit},
  year          = {2027},
  eprint        = {2501.05465v3},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note          = {Winter 2027 edition (2027.1)},
  url           = {https://arxiv.org/abs/2501.05465v3}
}
```

The `year` stays 2025 in the "latest" entry so that it matches what Google Scholar and arXiv show, and so citations are counted under one entry.

## Repository layout

```
latex/          paper source (main_paper.tex); edition.tex sets the edition label; bib.tex holds the references as \bibitem entries
papers/         running paper list (papers.csv), updated continuously
scripts/        bump_edition.sh, make_arxiv_tarball.sh
.github/        release workflow: a tag like v2027.1 builds the PDF and arXiv tarball
```
