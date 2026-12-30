# 找范例

动手前看两三张真发表的好图，比记住十条规矩管用。索引在 `assets/refs.json`，是我们逐张看过、登记过的 1,559 张图，出自 759 篇 ICML、NeurIPS、ICRA 2025 和 2026 的论文。里面只有图型、画风、色相数、完成度和题目，没有图；要看图，脚本现去 arXiv 取。

```bash
python scripts/topconf_refs.py find  --type pipeline,lanes --about "graph pooling topology" --look tex --venue neurips
python scripts/topconf_refs.py sheet 2510.27607:1 2602.11534:1 papers/x.pdf:2 -o refs.png      # 拼成一张，看一次就够
```

图型的名字：pipeline 流水线，lanes 泳道，loop 回路，contrast 对比，concept 概念，example 任务样例，mixed 示意加数据，stack 架构，graph 图模型，geometry 几何，flow 流，tree 树，film 胶片，samples 样本，scene 场景，hardware 硬件，map 地图，mech 力学，signals 信号，landscape 地形，heat 热图，curves 曲线，bars 柱，scatter 散点，dist 分布，dots 点图，stats 统计。

挑两三张就够，图型对得上比题目对得上要紧。看的时候只问三件事：它把什么画得最大，主线怎么走，哪些话它没写在图里。取图要装 `pymupdf`，还要能上 arxiv.org；取不到就跳过，看 `examples/` 里的成图。

## 照着某一篇的画风画

用户说照这篇画，或者给了一张图、一个 PDF，先把它的画风量出来，不要凭印象：

```bash
python scripts/topconf_refs.py crop  2510.27607 1 -o ref.png
python scripts/topconf_refs.py style 2510.27607 1        # 字体、字号、线宽、底色、描边、圆角还是直角，都是印刷尺寸下的数
```

然后挑最近的 `look`，用量到的数去改：底色和描边传成自定义的 `tone`，比如 `dict(fill="#D9EAD3", mid="#B6D7A8", line="#6AA84F", ink="#274E13")`；字号给 `base`，线宽给 `lw`，圆角给 `r`。小于 6 pt 的字号不照抄。

学的是讲法、版式和手感。它画的内容、它的插画和图标不搬过来，画出来的是自己这篇论文的东西。它是位图的话量不出数，只能看图估，要说明是估的。
