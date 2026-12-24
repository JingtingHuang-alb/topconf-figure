# topconf-figure

A Claude plugin that draws paper figures for ICML, NeurIPS and ICRA at their final printed size: overview diagrams, teasers, proof sketches, result panels and robotics figures. Its skill also installs in Codex, and its drawing library runs on its own.

[中文说明](README.zh-CN.md)

## Gallery

Eighteen figures, each drawn by the script in its folder and shown here at the relative size it prints. Click one for its script, data and caption. The data are computed, mostly from simulations and small public data sets. They show how to draw, and are not new results.

### ICML

<p><a href="skills/topconf-figure/examples/icml_descent"><img src="skills/topconf-figure/examples/icml_descent/fig.png" width="96%" alt="Phase diagram and two cuts through it, set in the paper's own type"></a></p>

Phase diagram and two cuts through it, set in the paper's own type (`tex`). Test error of least-norm regression, computed.

<p><a href="skills/topconf-figure/examples/icml_flow"><img src="skills/topconf-figure/examples/icml_flow/fig.png" width="96%" alt="Particle paths between two distributions, then what bent paths cost in sampling steps"></a></p>

Particle paths between two distributions, then what bent paths cost in sampling steps (`soft`). Closed form.

<p><a href="skills/topconf-figure/examples/icml_landscape"><img src="skills/topconf-figure/examples/icml_landscape/fig.png" width="96%" alt="Sixty steps of gradient descent on the loss surface, with sharpness and loss curves"></a></p>

Sixty steps of gradient descent on the loss surface, with sharpness and loss curves (`tex`). A small network trained on 200 digits.

<p><a href="skills/topconf-figure/examples/icml_induction"><img src="skills/topconf-figure/examples/icml_induction/fig.png" width="96%" alt="Attention maps at three moments of training, tied to the loss curve by the shaded steps"></a></p>

Attention maps at three moments of training, tied to the loss curve by the shaded steps (`soft`). Five small transformers.

<p><a href="skills/topconf-figure/examples/icml_survey"><img src="skills/topconf-figure/examples/icml_survey/fig.png" width="96%" alt="Dots with intervals and cumulative curves, one colour and marker per venue"></a></p>

Dots with intervals and cumulative curves, one colour and marker per venue (`soft`). Data from our own sample of accepted papers.

### NeurIPS

<p><a href="skills/topconf-figure/examples/neurips_arch"><img src="skills/topconf-figure/examples/neurips_arch/fig.png" width="79%" alt="One architecture at three zoom levels; the only colour is the new part"></a></p>

One architecture at three zoom levels; the only colour is the new part (`line`). Schematic.

<p><a href="skills/topconf-figure/examples/neurips_trace"><img src="skills/topconf-figure/examples/neurips_trace/fig.png" width="79%" alt="A tool-use trace with the wrong bound marked where it starts"></a></p>

A tool-use trace with the wrong bound marked where it starts (`line`). The turns are written by hand, the Python outputs are real.

<p><a href="skills/topconf-figure/examples/neurips_causal"><img src="skills/topconf-figure/examples/neurips_causal/fig.png" width="79%" alt="The same causal graph before and after an intervention, with the estimates it explains"></a></p>

The same causal graph before and after an intervention, with the estimates it explains (`tex`). Simulated.

<p><a href="skills/topconf-figure/examples/neurips_spec"><img src="skills/topconf-figure/examples/neurips_spec/fig.png" width="79%" alt="Three rounds on a time axis, tokens marked by what became of them, and the best draft length on each curve"></a></p>

Three rounds on a time axis, tokens marked by what became of them, and the best draft length on each curve (`tex`). Closed form.

<p><a href="skills/topconf-figure/examples/neurips_iqm"><img src="skills/topconf-figure/examples/neurips_iqm/fig.png" width="79%" alt="Sample efficiency, performance profiles and interquartile means with bootstrap bands"></a></p>

Sample efficiency, performance profiles and interquartile means with bootstrap bands (`flat`). Five tabular agents on 24 mazes.

<p><a href="skills/topconf-figure/examples/neurips_dataset"><img src="skills/topconf-figure/examples/neurips_dataset/fig.png" width="79%" alt="A gallery sorted from easy to hard, the margin behind the order, and where the errors go"></a></p>

A gallery sorted from easy to hard, the margin behind the order, and where the errors go (`soft`). scikit-learn digits.

<p><a href="skills/topconf-figure/examples/neurips_pipeline"><img src="skills/topconf-figure/examples/neurips_pipeline/fig.png" width="79%" alt="Two lanes with a shared middle row, a merge, a branch and two return lines"></a></p>

Two lanes with a shared middle row, a merge, a branch and two return lines (`soft`). How this project was built.

### ICRA

<p><a href="skills/topconf-figure/examples/icra_quad"><img src="skills/topconf-figure/examples/icra_quad/fig.png" width="100%" alt="Eleven poses of one flight in a single view, with speed and error lined up below"></a></p>

Eleven poses of one flight in a single view, with speed and error lined up below. MuJoCo simulation.

<p><a href="skills/topconf-figure/examples/icra_gait"><img src="skills/topconf-figure/examples/icra_gait/fig.png" width="100%" alt="A trot, its gait diagram and the ground forces on one time axis"></a></p>

A trot, its gait diagram and the ground forces on one time axis. MuJoCo simulation.

<p><a href="skills/topconf-figure/examples/icra_map"><img src="skills/topconf-figure/examples/icra_map/fig.png" width="100%" alt="The same laser scans before and after closing the loop, with covariance ellipses"></a></p>

The same laser scans before and after closing the loop, with covariance ellipses (`soft`). Simulated floor.

<p><a href="skills/topconf-figure/examples/icra_contact"><img src="skills/topconf-figure/examples/icra_contact/fig.png" width="100%" alt="Contact mechanics drawn to share colours with the force curves"></a></p>

Contact mechanics drawn to share colours with the force curves (`soft`). One-axis simulation.

<p><a href="skills/topconf-figure/examples/icra_dob"><img src="skills/topconf-figure/examples/icra_dob/fig.png" width="48.5%" alt="Joint controller with disturbance observer, block diagram and responses"></a> <a href="skills/topconf-figure/examples/icra_actuator"><img src="skills/topconf-figure/examples/icra_actuator/fig.png" width="48.5%" alt="Exploded view of a joint module and its gear ratio trade-off"></a></p>

Two single-column figures: a control block diagram with its frequency and time response in black and white (`mono`, linear simulation), and an exploded joint module with the trade-off that sets its gear ratio (closed form, assumed values).

## What it does

The plugin adds a sub-agent, `figure-artist`, and the skill it works from. You say what the figure should show. Claude settles a short contract with you (the claim, the venue, the width, the kind of figure, the look, the parts, where each number comes from), the artist draws it with matplotlib, runs the checks, looks at the picture and revises. You get a vector PDF, a preview, an English caption and the script that made them. The speculative-decoding figure above came out of such a run from a one-page contract; afterwards only its token cells, key and marked maxima were moved into the library.

It does not make up data, generate fake experiment photos, or copy a particular paper's figure.

## Five looks

One word changes type, strokes, corners, arrow heads, frames, ticks and colours together, for diagrams and plots alike.

<p><img src="skills/topconf-figure/assets/looks.png" width="100%" alt="The same small diagram and plot in five looks: soft, line, tex, flat, mono"></p>

The curves on this sheet are made-up shapes.

| `look` | What it is | Use it for |
|---|---|---|
| `soft` | pale rounded modules, sans serif | systems with many parts |
| `line` | white boxes with thin outlines, colour only on the new part | one change to a known design |
| `tex` | the paper's own serif and maths, black hairlines | theory |
| `flat` | solid blocks with white type | many categories, benchmark statistics |
| `mono` | black, white and two greys | control diagrams, black-and-white print |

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

Every route needs Python 3.9 or later with matplotlib 3.6 or later and numpy. Two of the examples also use pandas. The scripts that recompute the examples' data use scipy, scikit-learn, jax or mujoco; you need those only to run them again.

## Use

Ask for a figure in your own words, for example:

- Use the figure artist to draw a method overview for ICML, both columns. The claim is that ...
- Turn results.csv into a four-panel NeurIPS figure. Our method is called ...
- Draw the geometric idea behind Theorem 2 so that it looks like part of the paper.
- Make this figure look like an ICRA first-page figure (attach the figure and the photos).

The instructions inside the plugin are written in Chinese. The model follows them whatever language you write in, and figure labels and captions are in English unless you ask otherwise.

## Use the drawing library alone

`topconf.py` works without any AI model. Every coordinate, size and line width is in points on the printed page, with the origin at the top left.

```python
import sys; sys.path.insert(0, "skills/topconf-figure/scripts")
from topconf import *

f = Fig("neurips", "full", height=128)                  # add look="tex" for another look
cam, txt = f.box(8, 26, 66, 26, "RGB views", "blue", icon="camera"), f.box(8, 76, 66, 26, "Instruction", "gray", icon="message-square")
enc = f.box(116, 46, 70, 36, "Fusion", "purple", sub="cross-attention")
f.merge([cam, txt], enc)
pol = f.stack(228, 46, 62, 36, "Policy", tone="orange", sub=r"$\pi_\theta(a \mid z)$")
f.link(enc, pol, label="$z_t$")
f.save("overview.pdf", preview="overview.png")
```

`save` prints what it found: overlapping text, text below 6 pt, lines through labels, curves through notes, connectors that miss their box, a wrong width, Type 3 fonts.

Beyond boxes and arrows it has causal graphs, braces, dialogue cards, token cells and strips, trees, timelines, exploded views, photo callouts and small robots, and for plots it has interquartile means, performance profiles, ridges, heat maps, Pareto fronts, reliability diagrams, contours and covariance ellipses.

## Where the rules come from

The rules rest on a stratified sample, not on every paper. The accepted lists of the three venues for 2025 and 2026 hold 29,427 papers. 1,079 of them were sampled, downloaded and cropped, and figures from 1,040 were looked at one by one, 2,043 figures in all, one or a few per paper. 3,244 figures from 646 papers were measured for text size, fonts and line width.

The first round (449 papers) read top-scored, well-presented, award and random papers and set the sizes and the drawing rules. The second (591 papers) added the most cited papers according to OpenAlex, one paper per topic, session or kind of robot, and more random ones, and recorded what kind of figure each was and what it looked like. That is where the looks and most of the new figure types come from.

Three limits matter. The sample covers only papers that name their venue on arXiv, which is about 36% of the ICML and NeurIPS lists and 17% of the ICRA lists. The figures were read and scored by Claude, not by human designers, so what goes with a high score is a correlation in one reader's eyes. And several rules are deliberately stricter than what accepted papers do, such as the 6 pt floor, right-angle connectors, explained error bars and no Type 3 fonts. The numbers, intervals and model papers are in [`evidence.md`](skills/topconf-figure/references/evidence.md) (Chinese).

Venue rules change every year. [`venues.md`](skills/topconf-figure/references/venues.md) says when each was checked and links to the official pages, including what each venue asks you to disclose about AI-made figures.

## Credits and licence

MIT, see [LICENSE](LICENSE). The icons come from [Lucide](https://lucide.dev) under the ISC licence, some of them from Feather under MIT; the full text is in [`LICENSE-lucide.txt`](skills/topconf-figure/assets/LICENSE-lucide.txt).

The two rendered robots come from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) and are not included here: Unitree Go2 (© 2016-2022 HangZhou YuShu Technology Co., Ltd., BSD-3-Clause) and Skydio X2 (Apache-2.0). The digit images are the UCI handwritten digits of E. Alpaydin and C. Kaynak ([doi:10.24432/C50P49](https://doi.org/10.24432/C50P49)), as shipped with [scikit-learn](https://scikit-learn.org).

The accepted-paper lists come from [papercopilot/paperlists](https://github.com/papercopilot/paperlists), [DoongLi/ICRA2025-Paper-List](https://github.com/DoongLi/ICRA2025-Paper-List) and [DoongLi/ICRA2026-Paper-List](https://github.com/DoongLi/ICRA2026-Paper-List), the citation counts from [OpenAlex](https://openalex.org).

This project is not affiliated with ICML, NeurIPS, ICRA, IEEE or Anthropic.
