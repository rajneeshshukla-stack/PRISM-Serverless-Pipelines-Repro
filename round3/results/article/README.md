# Final article and supplement numbering (V42)

| File | Content |
|---|---|
| `final_numbering_crosswalk.csv` | One row per label of a table, figure or algorithm in the final article (11) and supplement (121 labels; some supplementary floats carry more than one label). Each row gives its final number, LaTeX label and page; the repository files it is built from; its generator and command; and its evidence class or limitation. It was built from the final builds' `.aux` files. For a generated supplementary table, the sources are the CSV files named in that table's own "generated from" header. |
| `aws_table_cells.csv` | The cells of Supplementary Tables S31 and S92 that article Table V reports, kept as LaTeX strings, unchanged. They were extracted with the parsing rules of the V42 article generator from the verified supplement source, which is not in the repository. The measurements behind them are in `round3/data/aws_sanitized` and `prism-repro/docs/reproducibility/tables/TR4_aws_measurements.md`. The repository's AWS verification script recomputes 18 of these values, not every cell. |

The generators are in `round3/analysis/article/`. From the repository root, each reproduces the final V42 file:

| Output | Command | Check |
|---|---|---|
| Article Tables IV, V and VII (`tab_contrast.tex`, `tab_aws.tex`, `tab_regimes.tex`), and the former Table VI (`tab_memory.tex`, now Supplementary Tables S19, S20, S62 and S63) | `python -I round3/analysis/article/make_article_tables.py <out> <records>` | byte-identical to the final article source |
| Article Fig. 2 (cost-compliance frontiers) | `python -I round3/analysis/article/figures_v39.py round3/results/tables <out>` (its R3-F1 output) | pixel-identical; the PDF bytes differ only by its creation date. `round3/results/figures/R3-F1_*` is the earlier rendering of the same plotted data |
| Article Fig. 3 (risk and cold stages) | `python -I round3/analysis/article/make_fig3_risk.py <pdf> <png> <csv> 2.30 0.34` | byte-identical |
| Supplementary Fig. S1(b) (protocol diagram; no data) | `python -I round3/analysis/article/make_figS1b_protocol.py <pdf> <png>` | byte-identical |

These generators format stored results; they run no experiment. The other supplementary tables were typeset from the CSV files that
the crosswalk names. That typesetting pipeline belongs to manuscript production and is not published.

**Supplementary Table S80.** Its location column (article and supplement sections) is typeset by the supplement pipeline; the V42 change
to row 3 (Section S2 instead of Section VI-D) is a cross-reference, not a result, and needs no repository change.

**Reading of the unseen-burst row.** The reading in Supplementary Table S71 and article Table VII, "also present without a new
burst", is the reading of `round3/results/tables/R3-T27b_regime_table.csv` as regenerated at baf3671; its log records the change.
