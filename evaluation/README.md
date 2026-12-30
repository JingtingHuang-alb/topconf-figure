# Blind comparison, 30 December 2026

Six papers, up to four figures each, three judges, no names. Every score is in [`scores.csv`](scores.csv), the judges' remarks are in [`entries.jsonl`](entries.jsonl), and the figures that this plugin drew are in [`figures`](figures).

## What was compared

FigArchitect ([arXiv 2612.16979](https://arxiv.org/abs/2612.16979), a preprint) shows twenty of its figures on its [project page](https://sgysy.github.io/figarchitect/). Eight of them are method figures of machine-learning papers whose text we could get. Six were used; the other two (arXiv 2310.09619 and 2604.13479) are kept for later and have not been drawn. For each paper the judges saw FigArchitect's figure from that page, the figure that topconf-figure 0.3.0 drew from the paper's text, and the authors' own figure.

| Paper | arXiv | Use |
|---|---|---|
| DiffSF, scene flow | 2403.05327 | held out |
| sVORF, slot radiance fields | 2401.02241 | held out |
| DIFFormer | 2301.09474 | held out |
| TIP, graph pooling | 2402.16346 | held out |
| Course Correcting Koopman Representations | 2310.15386 | development |
| RaTA-Tool | 2604.14951 | development |

The four held-out papers were drawn once, after the instructions had been frozen, reviewed by the critic and revised once. The two development papers were used while the instructions were being written; their 0.3.0 figures were not revised after a review, and there is a 0.2.0 figure for each as well.

## How they were judged

Three judges, two running Claude Sonnet and one Claude Opus. They had not seen the work and did not see each other. Every picture was trimmed, fitted into 1,280 pixels and given a random code; each judge got its own random order. A judge read the paper's text, then scored one picture at a time without comparing. The scoring rules are the public judging prompt of CraftBench. The whole sheet is [`judge.md`](judge.md). Overall is (3 × faithfulness + 1.5 × readability + academic form) / 5.5.

## Scores

Held-out papers, mean of four papers and three judges:

| | Faithfulness | Readability | Academic form | Overall |
|---|---|---|---|---|
| topconf-figure 0.3.0 | 8.79 | 8.17 | 8.92 | **8.64** |
| Authors' own figure | 7.21 | 7.50 | 7.33 | 7.31 |
| FigArchitect | 7.21 | 4.04 | 4.17 | 5.79 |

Development papers, mean of two papers and three judges:

| | Faithfulness | Readability | Academic form | Overall |
|---|---|---|---|---|
| topconf-figure 0.3.0 | 8.92 | 8.33 | 8.83 | 8.74 |
| topconf-figure 0.2.0 | 8.67 | 8.33 | 8.75 | 8.59 |
| Authors' own figure | 5.25 | 7.67 | 6.58 | 6.15 |
| FigArchitect | 5.92 | 4.67 | 5.00 | 5.41 |

Every judge scored ours above FigArchitect's on every paper, 18 of 18.

## Two things that need no judge

**Size of the type.** FigArchitect publishes 18 of its figures as SVG. Scaled to the 5.5 inch text width of NeurIPS, their median type is 2.7 to 3.3 pt, and they carry 616 to 3,050 characters. Ours carry 399 to 566 characters with a median of 6.5 to 7 pt.

**Errors.** The judges named 30 contradictions with the papers in FigArchitect's figures, in 15 of 18 entries. They named none in ours, one in the two 0.2.0 figures and two in the authors' figures. We checked these six against the papers ourselves:

| Paper | FigArchitect's figure | The paper |
|---|---|---|
| Graph pooling | the updated graph has the edge C2-C3, which the step before had cut | only edges that survive resampling get a new weight |
| Slot radiance fields | the densities and colours of the fields enter the block $D^c$ | $D^c$ takes the location and the slots |
| Scene flow | "Local-Global-Cross Transformer x 14" | the global and cross layers are repeated 14 times, the local one is not |
| DIFFormer | the energy falls "for τ ∈ (0,1)" | there is some τ between 0 and 1 for which it falls |
| Koopman | "~50x lower" over three systems | 51, 19 and 4 times lower |
| RaTA-Tool | video is one of the inputs | text, image and audio |

## What this does not show

- The judges come from the same model family as our artist and may share its taste. No person has judged the figures yet.
- It compares systems together with the models they run on. Ours ran on Claude Opus 5.6. FigArchitect's paper mainly uses Qwen3.8 Flash; its page does not say which model drew the showcase. Part of the gap belongs to the model.
- The brief was ours: a method overview at full text width that a new reader can follow. FigArchitect's figures were not made for that width or that brief.
- The judges prefer our figures to the authors' own. We do not take that at face value: they saw no captions and reward a figure that says everything by itself, while authors often leave much to the caption and the text.
- They do not separate 0.3.0 from 0.2.0 on two papers: three higher, two equal, one lower. What 0.3.0 adds for certain is what `tests/defects.py` measures.
- Six papers are few. The scores cannot be set beside those in other papers, which use other judges.
- PaperBanana, AutoFigure, Crafter and FigTree were not run on these papers. They need paid model keys that we did not have.
- Ours is slow. The first version took 19 to 27 minutes per figure and the review and revision about 10 more, at roughly 0.7 million tokens in all. FigArchitect reports $0.12 per figure.

After the test we added four rules that the judges' remarks point to: draw every input of a part that is drawn, give each contribution named in the abstract a place, aim for about 300 characters, and make sure that every mark is explained. They have not been tested.

## Credits

The scoring text in `judge.md` is from [CraftBench](https://github.com/HaozheZhao/Crafter), MIT licence, © 2026 FigCraft Authors. FigArchitect's figures and the authors' figures are not copied here; see the project page and arXiv.
