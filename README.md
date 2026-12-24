# topconf-figure

A Claude plugin that draws paper figures for ICML, NeurIPS and ICRA at their final printed size: overview diagrams, teasers, result panels and robotics figures. Its skill also installs in Codex, and its drawing library runs on its own.

[中文说明](README.zh-CN.md)

![Two-lane pipeline figure at NeurIPS width](skills/topconf-figure/examples/neurips_pipeline/fig.png)

![Three data panels at ICML two-column width](skills/topconf-figure/examples/icml_survey/fig.png)

![Contact sketch with force curves at ICRA two-column width](skills/topconf-figure/examples/icra_contact/fig.png)

The three figures above are the ones in [`examples`](skills/topconf-figure/examples), each with its script, data and caption. The ICRA one plots a one-axis simulation, not a robot experiment.

## What it does

The plugin adds a sub-agent, `figure-artist`, and the skill it works from. You say what the figure should show. Claude settles a short contract with you (the claim, the venue, the width, the parts, where each number comes from), the artist draws it with matplotlib, runs the checks, looks at the picture and revises. You get a vector PDF, a preview, an English caption and the script that made them.

It does not make up data, generate fake experiment photos, or copy a particular paper's figure.

## Install

**Claude Code**

```
/plugin marketplace add JingtingHuang-alb/topconf-figure
/plugin install topconf-figure@topconf-figure
```

**Codex**

```
codex plugin marketplace add JingtingHuang-alb/topconf-figure
codex plugin add topconf-figure@topconf-figure
```

Codex loads the skill but not the sub-agent, so the model you talk to draws the figure itself from the same rules. Installing it and finding the skill were checked with Codex CLI 0.180.0. Drawing with it has not been tested.

**ChatGPT**

Upload the `skills/topconf-figure` folder as a skill. [OpenAI's help page](https://help.openai.com/en/articles/20001066), read in December 2026, lists skills for Business, Enterprise, Healthcare and Edu accounts. This route has not been tested.

Every route needs Python 3.9 or later with matplotlib 3.6 or later and numpy. Two of the examples also use pandas.

## Use

Ask for a figure in your own words, for example:

- Use the figure artist to draw a method overview for ICML, both columns. The claim is that ...
- Turn results.csv into a four-panel NeurIPS figure. Our method is called ...
- Make this figure look like an ICRA first-page figure (attach the figure and the photos).

The instructions inside the plugin are written in Chinese. The model follows them whatever language you write in, and figure labels and captions are in English unless you ask otherwise.

## Use the drawing library alone

`topconf.py` works without any AI model. Every coordinate, size and line width is in points on the printed page, with the origin at the top left.

```python
import sys; sys.path.insert(0, "skills/topconf-figure/scripts")
from topconf import *

f = Fig("neurips", "full", height=128)
cam, txt = f.box(8, 26, 66, 26, "RGB views", "blue", icon="camera"), f.box(8, 76, 66, 26, "Instruction", "gray", icon="message-square")
enc = f.box(116, 46, 70, 36, "Fusion", "purple", sub="cross-attention")
f.merge([cam, txt], enc)
pol = f.stack(228, 46, 62, 36, "Policy", tone="orange", sub=r"$\pi_\theta(a \mid z)$")
f.link(enc, pol, label="$z_t$")
f.save("overview.pdf", preview="overview.png")
```

`save` prints what it found: overlapping text, text below 6 pt, lines through labels, connectors that miss their box, a wrong width, Type 3 fonts.

## Where the rules come from

The rules rest on a stratified sample, not on every paper. The accepted lists of the three venues for 2025 and 2026 hold 29,427 papers. 673 of them were sampled and 3,244 figures from their main text were measured for text size, fonts and line width. 499 figures from top-scored, well-presented and award papers were read closely, and 417 from the random part were coded by three AI readers.

Two limits matter. The sample covers only papers that name their venue on arXiv, which is about 36% of the ICML and NeurIPS lists and 17% of the ICRA lists. And several rules are deliberately stricter than what accepted papers do, such as the 6 pt floor, right-angle connectors, explained error bars and no Type 3 fonts. The numbers, intervals and model papers are in [`evidence.md`](skills/topconf-figure/references/evidence.md) (Chinese).

Venue rules change every year. [`venues.md`](skills/topconf-figure/references/venues.md) says when each was checked and links to the official pages, including what each venue asks you to disclose about AI-made figures.

## Credits and licence

MIT, see [LICENSE](LICENSE). The icons come from [Lucide](https://lucide.dev) under the ISC licence, some of them from Feather under MIT; the full text is in [`LICENSE-lucide.txt`](skills/topconf-figure/assets/LICENSE-lucide.txt). The accepted-paper lists come from [papercopilot/paperlists](https://github.com/papercopilot/paperlists), [DoongLi/ICRA2025-Paper-List](https://github.com/DoongLi/ICRA2025-Paper-List) and [DoongLi/ICRA2026-Paper-List](https://github.com/DoongLi/ICRA2026-Paper-List).

This project is not affiliated with ICML, NeurIPS, ICRA, IEEE or Anthropic.
