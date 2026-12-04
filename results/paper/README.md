# FL-IDS paper — how to compile

Paper source: `FL_IDS_paper.tex` (IEEEtran, venue-agnostic). Compiled paper (8 pages): `FL_IDS_paper.pdf`.

## On Overleaf

Upload the whole zip (`FL_IDS_paper.tex`, `references.bib`, `figures/`, `tables/`). Overleaf compiles it automatically — no settings to change. The bibliography is BibTeX (`IEEEtran` style), so the references build from `references.bib`.

## From GitHub / locally

```bash
git clone https://github.com/montaherul2/FL-IDS.git
cd FL-IDS
git checkout results/3seed-runs
cd results/paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
bibtex FL_IDS_paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
```

Run pdflatex, then bibtex, then pdflatex twice so the references settle. If the repo is already cloned:

```bash
cd FL-IDS
git checkout results/3seed-runs
git pull
cd results/paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
bibtex FL_IDS_paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
```

You need TeX Live installed, with IEEEtran (`texlive-publishers`) and `booktabs`.

## Files here

- `FL_IDS_paper.tex` — paper source
- `references.bib` — bibliography (12 entries, IEEEtran style)
- `FL_IDS_paper.pdf` — compiled paper (8 pages, 0 errors)
- `PAPER_NOTES.md` — TODOs: author list, venue, SARA-SHS full text, refs [2]–[4]
- `figures/` — 6 PNG figures (300 dpi)
- `tables/` — pilot + trio test tables (.tex)
