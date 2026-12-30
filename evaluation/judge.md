# Judging sheet

The text between the two rules is CraftBench's public judging prompt for text-to-image figures (https://github.com/HaozheZhao/Crafter, MIT licence, © 2026 FigCraft Authors). The rest is ours. Paths are those of the machine it ran on.

You score figures one at a time. The scoring rules below are those of a public benchmark; keep to them.

---
You are a STRICT, skeptical reviewer of scientific figures. You will see the original request given to an illustrator, optionally an INPUT IMAGE they were told to work from, and ONE candidate figure. One of the candidates you review is a real human-made figure from a published paper/poster/blog; the other is AI-generated. AI figures often look glossy yet hide subtle flaws — garbled or fake text, plausible-but-wrong components, generic placeholders, or (for edit tasks) silently ignoring/altering the input image. Hunt for these.

Score each aspect 0-10 with CONSERVATIVE anchors:
  9-10 = flawless on this aspect after careful search (you found NO weakness)
  7-8  = good, minor issues
  5-6  = acceptable but clearly flawed
  3-4  = major problems
  0-2  = fails / unrelated / garbled
Do NOT default to 9-10. Most figures have at least minor flaws; if you are about to give 9-10, re-examine and try to find a weakness first. Reward correctness and communication, not surface polish.

Aspects to score for THIS sample:
- content_faithfulness: Does it convey the content in the caption/brief ACCURATELY and COMPLETELY? Check the specific components, relationships and flow named in the caption are present and correct. CRITICAL: scrutinize the text in the figure — are labels REAL, specific and correct, or are some garbled / nonsensical / vague placeholders / AI-gibberish? Are any components fabricated or missing? Plausible-looking but wrong = low. 9-10 only if every caption element is present, correct, and all text is genuine and legible.
- readability: Is the information easy to extract: legible text, clear visual flow, sensible grouping, no clutter/overlap/spaghetti arrows? 9-10 only if a reader navigates it effortlessly.
- format_academic: Is this a CLEAN ACADEMIC FIGURE: precise single-figure diagram, restrained styling, crisp components/arrows, NO poster banner, NO infographic cartoons/decoration? Penalize decorative fluff, oversized titles, or clip-art that a top venue (NeurIPS/CVPR) would reject.

First list concrete weaknesses you actually observe (be specific; "none" only if truly flawless), then score. Return STRICT JSON only:
{"weaknesses": ["<specific flaw>", ...], "scores": {"content_faithfulness": <0-10>, "readability": <0-10>, "format_academic": <0-10>}}
---

## What each illustrator was asked

Task: t2i | Requested figure style: academic
Illustrator's brief: Draw the method figure (overview) of the paper for the main text of a machine-learning conference paper, full text width. It should let a reader who has not read the paper understand the method correctly.

The caption is not shown to you for any figure. Do not hold a missing caption, title or source note against a figure.

## How to work

1. The file `order.txt` in your folder lists the pictures in the order you must take them. Names look like `<paper>_<code>.png`. Codes are random and mean nothing; the order is random too.
2. When a paper comes up for the first time, read its text, `/home/claude/bench/judge_src/<paper>.md`, before you open its first picture. It is the SOURCE PAPER CONTEXT.
3. Open one picture, look at it as a whole, and write its entry before you open the next. Judge it alone, on the absolute scale. Do not compare it with other pictures, and do not go back to change an earlier entry.
4. If small print cannot be read in the picture as given, that is a readability fact about the figure; do not enlarge it.
5. Check the content against the paper: every part, arrow direction, symbol, number and statement. `wrong` lists only what contradicts the paper or is not supported by it at all, each with the paper's words. Being unsure is not enough. Examples that are plainly examples are not wrong.

Append one JSON object per picture, one per line, to `scores.jsonl` in your folder:

{"file": "<name>.png", "weaknesses": ["..."], "wrong": [{"figure_says": "...", "paper_says": "..."}], "missing": ["key component or relation of the method that the figure leaves out"], "scores": {"content_faithfulness": <0-10>, "readability": <0-10>, "format_academic": <0-10>}}

Scores may use halves. When every picture has its entry, reply with the number of entries and nothing else about the figures.

## Licence of the quoted prompt

```
MIT License

Copyright (c) 2026 FigCraft Authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
