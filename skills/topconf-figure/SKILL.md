---
name: topconf-figure
description: 按 ICML、NeurIPS、ICRA 的印刷尺寸画论文图，派专职画手去画，再派没参与的评审对着原文挑错。凡是用户要顶会味的图、论文首图、teaser、Figure 1、方法总览图、流水线图、架构图、系统框图、控制框图、几何示意、相图、损失地形、因果图、注意力图、智能体轨迹、机器人实验图、建图和步态图、爆炸图、多联结果图，或者说“用画图 agent”“把这张图改得像顶会”“这图太丑了帮我重画”“换个画风”“照这篇论文的图画”“看看这张图和正文对不对得上”“图要能在 PPT 里改”，都用这个技能，即使没有点名会议也用。它自带尺寸表、图型配方、五套画风、配色、图标、直角连线、十八个可跑的例子、一千五百多张已发表图的索引，还有查几何也查内容的自动检查。只想判断一批数据该用什么图型时，先用数据可视化类技能选型，再回到这里排版。
---

# 顶会论文图

这套规则来自对 ICML、NeurIPS、ICRA 2025 和 2026 接收论文的抽样测量和看图，看过图的有 1,040 篇，样本、数字和范例在 `references/evidence.md`。它解决五件事：尺寸一次画对，部件画得齐，画的和原文说的一致，图讲得清一个主张，画出来不是千篇一律的浅底圆角框。

## 流程

**一、定契约。** 动手前把要画什么写死，给用户看一眼。先定这几样，缺的先从论文、代码、对话里找，找不到才问，一次问完，最多三个问题：

```
主张：读者看完应该相信的一句话，要有动词
会议与宽度：icml | neurips | icra，单栏还是通栏，大概能占多高
图型：references/archetypes.md 里的哪一种
画风：references/looks.md 里的哪一种，全文只用一种；用户说照某篇的样子画，先按 references/refs.md 把那张图的画风量出来
强调：唯一用强调色的那个东西
数据：每个数字从哪个文件来，n 是多少，误差是什么
不画什么：想放但这张图不讲的
```

讲方法、机制、流程的图，再照 `references/contract.md` 写成 `contract.json`：分几个区，有哪些部件，哪条箭头从哪到哪，每一条都附一句原文。写完跑一遍 `python scripts/topconf_contract.py source contract.json 原文`，引句全对上了再画。纯数据图不用写这个文件。

**二、派画手。** 会话里有 `figure-artist` 这种 agent（可能写作 `topconf-figure:figure-artist`）就用它；没有就用通用 agent，让它先读本技能的 `references/artist.md`。派不了 agent 的环境（比如 Codex 和 ChatGPT），自己照 `references/artist.md` 画。任务里写全：契约、原文和数据文件的绝对路径、技能目录的绝对路径、输出目录，以及三轮定稿、看图不超过八次的上限。用户没说要用 agent，或者只是改一处小地方，就自己画，流程一样。几张互不相关的图可以同时派几个画手，但画风和配色表要先定好发给每一个。同一篇论文的几张图，画风一致，图型换着来，不要把一个版式套几遍。

**三、换人评审。** 示意图交回来后，派 `figure-critic`（可能写作 `topconf-figure:figure-critic`）；没有这种 agent 就派通用 agent 读 `references/critic.md`，派不了就自己换一副眼光照做。只给它五样：图的 PNG、图注、原文、`contract.json`、输出目录。不要转述画手的说明，也不要告诉它这张图该怎么读，它的用处就在于不知道。`major` 清零且忠实不低于 9 分就过；否则把 `review.json` 原样交回画手改，最多退两次。之后用 `topconf_rounds.py best` 取分最高的一轮。

**四、验收。** 自己打开校样图，按 `references/review.md` 过一遍。不看图不许说合格。评审和你看法不同的地方，回原文定。

**五、交付。** 给用户矢量 PDF 和图注，另附预览。用户想自己动手改，再给 PPTX、draw.io 或 SVG。说清两件事：哪些是你替他定的，哪里需要他核对。

一张方法图走完全程要三四十分钟，动手前跟用户说一声。用户要快，就只画一个草稿、不派评审，契约和程序检查不能省，交付时说明没有换人看过。

## 按图型读参考

| 要画的 | 读 |
|---|---|
| 任何图，先读 | `references/venues.md` 的尺寸表，`references/style.md` |
| 任何图，定画风 | `references/looks.md`，五套画风并排的样子见 `assets/looks.png` |
| 方法图、机制图、流程图，动手前 | `references/contract.md` |
| 想先看几张发表过的好图，或者用户说照这篇画 | `references/refs.md` |
| 首图、方法总览、概念图、几何、因果图、相图、流、注意力、对话轨迹、样本画廊 | `references/archetypes.md` |
| 曲线、柱、散点、热图、消融、评测统计、分布、校准、前沿 | `references/plots.md` |
| 真机照片、仿真渲染、系统框图、控制框图、爆炸图、步态、地图、胶片条、时间序列 | `references/robotics.md` |
| 左边示意、右边数据的混合图 | `references/archetypes.md` 的 B，再读 `references/plots.md`；机器人的读 `references/robotics.md` |
| 动手画之前，画手读 | `references/artist.md` |
| 交图前 | `references/review.md` |
| 当评审 | `references/critic.md` |
| 想看证据或找范例论文 | `references/evidence.md` |

## 不能让步的几条

**按最终尺寸画。** 画布宽度就是栏宽，字号就是印出来的字号，存盘后不再缩放。绝大多数字太小的图，都是在大画布上画完再缩进去的。

**连线横平竖直。** 只走水平和竖直，端点贴住框边，箭头用细线小头。多条线汇入一个框，先并成一条干线，再从那条边的正中进去；一条线分给上下两个框，从源框正中出来，在中点分叉。`link`、`merge`、`fan` 已经按这个写好。物理向量（力、速度、位移）不受此限，图模型和状态机里的边（`edge`）也不受。

**颜色有含义。** 一种颜色一个概念，全文一致，一张图里不超过四种。强调色只给自己的贡献。灰度和色觉缺陷下仍能区分，靠的是同时换标记、线型或位置。

**字不小于 6 pt，字号不超过三级。** 标签不压线、不出框、不重叠。

**数字都有来源。** 图里每个数能指到文件或原文。没有数据就画示意，写明是示意，示意的柱子和格子上不标数。不编误差棒。

**部件和箭头都有出处。** 图里的每个框、每条线都能指到原文的一句话。原文没说的不画，拿不准的去问。

**一张图一个主张。** 删掉任何一个部件都不影响理解，那个部件就该删。

中文图遵守同样规矩，标签用中文论文里的说法，不要直译英文。正文里避免用破折号连接句子，小标题不用冒号。

## 代码

```python
import sys; sys.path.insert(0, "<本技能目录>/scripts")
from topconf import *

f = Fig("neurips", "full", height=128)            # 396 pt 宽，原点在左上角，单位 pt；有契约就加 contract="contract.json", source="paper.txt"
cam, txt = f.box(8, 26, 66, 26, "RGB views", "blue", icon="camera"), f.box(8, 76, 66, 26, "Instruction", "gray", icon="message-square")
enc = f.box(116, 46, 70, 36, "Fusion", "purple", sub="cross-attention")
f.merge([cam, txt], enc)                           # 两路并成一条，进入正中
pol = f.stack(228, 46, 62, 36, "Policy", tone="orange", sub=r"$\pi_\theta(a \mid z)$")
f.link(enc, pol, label="$z_t$")
f.save("overview.pdf", preview="overview.png", proof="proof.png")   # 存盘，打印检查结果，另存一张校样
```

换画风只改一个词：`Fig("icml", "full", height=128, look="tex")`，可选 `soft`、`line`、`tex`、`flat`、`mono`，`panels` 和 `use` 也认同一个名字。

画布上的部件，坐标单位都是 pt：

| 用来 | 部件 |
|---|---|
| 搭框图 | `box` 模块，`stack` 叠层，`sheet` 折角文档，`cells` 把容器分成几格并给出每格的连线端点，`group` 自动包一圈，`band` 手工阶段底色，`card` 白底卡片，`chip` 状态标签，`rate` 运行频率，`caps` 列标题，`block` 主次两级文字，`rect` 素矩形，`badge` 编号，`icon` 线图标（`sorted(icons())` 看名字） |
| 连线 | `link` 一对一，`merge` 多路汇入，`fan` 一路分出，`edge` 图模型里可斜可弯的边，`op` 运算符 |
| 数据和文本 | `tokens` 词元格，给一串词就按词宽排，能按类别上色、打对勾和叉，`strip` 按数值给词铺底色，`rich` 带标记的文本，`turns` 对话和工具调用的卡片，`matrix`、`cuboid`、`cylinder`、`bubble` |
| 数学和图 | `circle` 变量，`plate` 重复框，`brace` 花括号，`tree` 分类树，`dim` 尺寸线，`vec` 向量 |
| 时间 | `timeline` 时间表和步态图，返回值的 `.bars` 是每一条，可以拿去连线，`filmstrip` 胶片条 |
| 机器人和力学 | `image` 照片，`callout` 照片上的引线标签，`leader`、`frame_axes`、`arm`、`arm_to`、`bot` 俯视的小机器人，`spring`、`damper`、`ground`，`iso` 加 `slab`、`disc` 画爆炸图 |
| 对契约 | `bind` 说明哪些形状是哪个部件，`area` 圈一块地方当部件，`means` 说明手画的箭头从哪到哪 |
| 散件 | `text` 一行或几行字，`line` 折线，`dot` 圆点，`turn` 转动的弧线，`measure` 量字宽，`wrap` 按宽度折行 |
| 混排 | `plot` 在示意图里嵌一格真坐标轴，`fit` 把刻度和轴名收进给定的矩形，数据区上沿正好落在 y，`tag` 分格标号，`key` 图例，和部件同色，也能带对勾和叉，`split(a, b, [1, 2, 1], gap)` 分格 |

结果图：

```python
fig, ax = panels("icml", "full", height=112, ncols=4)
st = styles(["Ours", "PPO", "DPO"], ours="Ours")
words = errband(ax[0], steps, runs, label="Ours", stat="ci95", **st["Ours"])   # words 直接进图注
tag(ax[0], "a", "Learning curves"); shared_legend(fig, ax[0])
finish(fig, "results.pdf", "icml", "full", preview="results.png", proof="proof.png")
```

强调色跟着画风走：画布上用 `f.accent`，结果图里 `styles(ours=…)` 会自动给，单独要用就调 `accent()`。`note` 的 `off` 向右、向上为正，画布的 y 向下为正，两边混着写时留神。

坐标轴上的帮手：

| 用来 | 函数 |
|---|---|
| 曲线 | `errband` 均值加区间，`shades` 有顺序的量用的同色深浅，`end_labels` 线尾名字，`note` 图内短注，`phase` 阶段浅带，`logticks` 对数刻度，`zoom` 局部放大，`mark` 阈值线，`peak` 标出最大或最小值并把数返回，`crossing` 算交点 |
| 比较 | `bars` 分组柱，`dots` 带区间的点，`intervals` 区间条，`iqm` 和 `profile` 评测统计，`pareto` 前沿，`wilson` 成功率区间，`boot` 重抽样区间 |
| 分布和矩阵 | `ridge` 山脊图，`ecdf` 累计分布，`heat` 写数的热图，`cbar` 细色条，`reliability` 校准图 |
| 平面和空间 | `contours` 等高线，`field` 向量场，`trail` 带方向的轨迹，`cov_ellipse` 协方差椭圆，`scalebar` 比例尺 |

检查输出里 `FIX` 要清零，`look` 要逐条看过。检查管几何、形态，带了契约还管内容；读者读不读得出来、好不好看得靠眼睛。校样图把放大图、印刷尺寸和灰度拼在一张里，每轮看它一次。

要能改的版本，存盘时加 `also=["fig.pptx", "fig.drawio", "fig.svg"]`，或者单独 `f.export("fig.pptx")`。PPTX 里是原生的框、字和连接线，拖动框线会跟着走；draw.io 里公式还是 LaTeX；SVG 按部件分好组，字是活的。嵌在画布上的坐标轴在前两种里是图片，要改数据得改 `fig.py`。放进幻灯片想大一点就给 `scale=2.4`。PPTX 要装 `python-pptx`，用 LibreOffice 打开时它会把粘住的线重新排一遍，看着会歪。

另外三个命令行工具：

| 用来 | 命令 |
|---|---|
| 找范例，拼成一张看，量画风 | `topconf_refs.py find`、`sheet`、`crop`、`style` |
| 契约对原文，盲读对契约 | `topconf_contract.py source`、`compare` |
| 比草稿，每轮存档，取回最好的一轮 | `topconf_rounds.py sheet`、`keep`、`best` |

完整的例子在 `examples/`，每个文件夹里有能直接跑的 `fig.py`、成图和 `caption.txt`，数据要算的还带生成脚本，多数叫 `make_data.py`。先挑图型最像的那个，复制到输出目录改，不要从空白开始；画风不合适就换 `look`。例子按相对位置找代码库，复制出去以后把 `sys.path` 那一行换成本技能 `scripts` 目录的绝对路径。

| 例子 | 图型 | 画风 |
|---|---|---|
| `icml_survey` | 三联数据图，带区间的类别比较加累计分布，通栏 | `soft` |
| `icml_landscape` | 损失地形上的轨迹，加两格曲线，通栏 | `tex` |
| `icml_flow` | 两个分布之间的粒子路径，加步数对误差，通栏 | `soft` |
| `icml_induction` | 注意力矩阵随训练变化，加损失和注意力曲线，通栏 | `soft` |
| `icml_descent` | 相图加两刀切面，通栏 | `tex` |
| `neurips_pipeline` | 双泳道流程图，有分支、汇入和退回，满幅 | `soft` |
| `neurips_iqm` | 评测统计三联，满幅 | `flat` |
| `neurips_causal` | 因果图画两遍，加估计误差，满幅 | `tex` |
| `neurips_spec` | 时间轴上的三轮示意，词元按类别标记，加一格曲线和各自的最优点，满幅 | `tex` |
| `neurips_trace` | 工具调用的对话卡片加边注，满幅 | `line` |
| `neurips_arch` | 模型、块、新模块三级放大，满幅 | `line` |
| `neurips_dataset` | 样本画廊、难度分布、错误矩阵，满幅 | `soft` |
| `icra_contact` | 力学示意加时间曲线和扫描曲线，通栏 | `soft` |
| `icra_gait` | 仿真渲染、步态图、地面反力共用时间轴，通栏 | 渲染领衔 |
| `icra_quad` | 多重曝光的飞行轨迹加对齐的曲线，通栏 | 渲染领衔 |
| `icra_map` | 建图前后对比加协方差，通栏 | `soft` |
| `icra_dob` | 控制框图加频率响应和时间响应，单栏 | `mono` |
| `icra_actuator` | 关节爆炸图加取舍曲线，单栏 | 等轴测 |

例子里的数据都是真算或真量出来的，多数来自仿真和小数据集。`neurips_arch` 里的小柱是示意，`neurips_trace` 的对话是手写的，代码输出是真跑的。它们只演示画法，不能当实验结论引用。
