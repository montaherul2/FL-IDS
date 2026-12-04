# FL-IDS paper — how to compile

Paper source: `FL_IDS_paper.tex` (IEEEtran, venue-agnostic). Compiled paper (9 pages): `FL_IDS_paper.pdf`.

## From GitHub

```bash
git clone https://github.com/montaherul2/FL-IDS.git
cd FL-IDS
git checkout results/3seed-runs
cd results/paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
```

Run pdflatex 3 times so the references settle. If the repo is already cloned:

```bash
cd FL-IDS
git checkout results/3seed-runs
git pull
cd results/paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex
```

You need TeX Live installed, with IEEEtran (`texlive-publishers`) and `booktabs`.

## Files here

- `FL_IDS_paper.tex` — paper source
- `FL_IDS_paper.pdf` — compiled paper (9 pages, 0 errors)
- `PAPER_NOTES.md` — TODOs: author list, venue, SARA-SHS full text, refs [2]–[4]
- `figures/` — 6 PNG figures (300 dpi)
- `tables/` — pilot + trio test tables (.tex)
