---
name: topconf-figure
description: 按 ICML、NeurIPS、ICRA 的印刷尺寸画论文图，并派专职画图 sub-agent 去画。凡是用户要顶会味的图、论文首图、teaser、Figure 1、方法总览图、流水线图、架构图、系统框图、机器人实验图、多联结果图，或者说“用画图 agent”“把这张图改得像顶会”“这图太丑了帮我重画”，都用这个技能，即使没有点名会议也用。它自带尺寸表、图型配方、配色、图标、直角连线和自动检查。只想判断一批数据该用什么图型时，先用数据可视化类技能选型，再回到这里排版。
---

# 顶会论文图

这套规则来自对 ICML、NeurIPS、ICRA 2025 和 2026 接收论文的抽样测量和逐张看图，样本、数字和看过的范例在 `references/evidence.md`。它解决三件事：尺寸一次画对，部件画得齐，图讲得清一个主张。

## 流程

**一、定契约。** 动手前把下面这张表填满，写给用户看。缺的先从论文、代码、对话里找，找不到才问，一次问完，最多三个问题。

```
主张：读者看完应该相信的一句话，要有动词
会议与宽度：icml | neurips | icra，单栏还是通栏，大概能占多高
图型：references/archetypes.md 里的哪一种
部件：每个框、每条线叫什么，和正文公式用词一致
强调：唯一用强调色的那个东西
数据：每个数字从哪个文件来，n 是多少，误差是什么
不画什么：想放但这张图不讲的
```

**二、派画手。** 会话里有 `figure-artist` 这种 agent（可能写作 `topconf-figure:figure-artist`）就用它；没有就用通用 agent，让它先读本技能的 `references/artist.md`。派不了 agent 的环境（比如 Codex 和 ChatGPT），自己照 `references/artist.md` 画，画完换成审稿人的眼光做第三步。任务里写全：契约、数据文件的绝对路径、技能目录的绝对路径、输出目录，以及三轮定稿、看图不超过八次的上限。用户没说要用 agent，或者只是改一处小地方，就自己画，流程一样。几张互不相关的图可以同时派几个画手，但配色表要先定好发给每一个。

**三、审稿。** 画手交回来后，自己打开校样图，按 `references/review.md` 审。不看图不许说合格。有问题就写成具体修改单退回去，指明位置和改法，最多两轮；第三轮自己动手改。

**四、交付。** 给用户矢量 PDF 和图注，另附预览。说清三件事：哪些是你替他定的，哪里需要他核对，这张图按会议规定要不要披露用了 AI（见 `references/venues.md`）。

## 按图型读参考

| 要画的 | 读 |
|---|---|
| 任何图，先读 | `references/venues.md` 的尺寸表，`references/style.md` |
| 首图、方法总览、概念图 | `references/archetypes.md` |
| 曲线、柱、散点、热图、消融 | `references/plots.md` |
| 真机照片、系统框图、胶片条、时间序列 | `references/robotics.md` |
| 左边示意、右边数据的混合图 | `references/archetypes.md` 的 B，再读 `references/plots.md`；机器人的读 `references/robotics.md` |
| 动手画之前，画手读 | `references/artist.md` |
| 交图前 | `references/review.md` |
| 想看证据或找范例论文 | `references/evidence.md` |

## 不能让步的几条

**按最终尺寸画。** 画布宽度就是栏宽，字号就是印出来的字号，存盘后不再缩放。绝大多数字太小的图，都是在大画布上画完再缩进去的。

**连线横平竖直。** 只走水平和竖直，端点贴住框边，箭头用细线小头。多条线汇入一个框，先并成一条干线，再从那条边的正中进去；一条线分给上下两个框，从源框正中出来，在中点分叉。`link`、`merge`、`fan` 已经按这个写好。物理向量（力、速度、位移）不受此限。

**颜色有含义。** 一种颜色一个概念，全文一致。强调色只给自己的贡献。灰度和色觉缺陷下仍能区分，靠的是同时换标记、线型或位置。

**字不小于 6 pt，字号不超过三级。** 标签不压线、不出框、不重叠。

**数字都有来源。** 图里每个数能指到文件。没有数据就画示意，并写明是示意。不编误差棒。

**一张图一个主张。** 删掉任何一个部件都不影响理解，那个部件就该删。

中文图遵守同样规矩，标签用中文论文里的说法，不要直译英文。正文里避免用破折号连接句子，小标题不用冒号。

## 代码

```python
import sys; sys.path.insert(0, "<本技能目录>/scripts")
from topconf import *

f = Fig("neurips", "full", height=128)            # 396 pt 宽，原点在左上角，单位 pt
cam, txt = f.box(8, 26, 66, 26, "RGB views", "blue", icon="camera"), f.box(8, 76, 66, 26, "Instruction", "gray", icon="message-square")
enc = f.box(116, 46, 70, 36, "Fusion", "purple", sub="cross-attention")
f.merge([cam, txt], enc)                           # 两路并成一条，进入正中
pol = f.stack(228, 46, 62, 36, "Policy", tone="orange", sub=r"$\pi_\theta(a \mid z)$")
f.link(enc, pol, label="$z_t$")
f.save("overview.pdf", preview="overview.png", proof="proof.png")   # 存盘，打印检查结果，另存一张校样
```

常用部件：`box` 模块，`stack` 叠层，`sheet` 折角文档，`cells` 把一个容器分成几格并给出每格的连线端点，`group` 自动包一圈，`band` 手工阶段底色，`card` 白底细边卡片，`chip` 状态标签，`rate` 运行频率，`caps` 列标题，`block` 主次两级文字，`rect` 小示意用的素矩形，`tokens`、`matrix`、`cuboid`、`cylinder`、`bubble`、`rich` 数据与文本，`op` 运算符，`badge` 编号，`icon` 线图标（`sorted(icons())` 看名字），`image` 照片，`filmstrip` 胶片条，`leader`、`dim`、`vec`、`frame_axes`、`arm`、`arm_to`、`spring`、`damper`、`ground` 机器人与力学，`plot` 在示意图里嵌一格真坐标轴（`fit` 把刻度和轴名一起收进给定的矩形），`tag` 分格标号，`key` 图例。`split(a, b, [1, 2, 1], gap)` 分格。

结果图：

```python
fig, ax = panels("icml", "full", height=112, ncols=4)
st = styles(["Ours", "PPO", "DPO"], ours="Ours")
words = errband(ax[0], steps, runs, label="Ours", stat="ci95", **st["Ours"])   # words 直接进图注
tag(ax[0], "a", "Learning curves"); shared_legend(fig, ax[0])
finish(fig, "results.pdf", "icml", "full", preview="results.png", proof="proof.png")
```

还有 `shades` 有顺序的量用的同色深浅，`note` 图内短注，`phase` 阶段浅带，`end_labels` 线尾名字，`bars` 分组柱，`logticks` 对数刻度。

检查输出里 `FIX` 要清零，`look` 要逐条看过。检查只懂几何，图对不对、好不好看得自己看。校样图把放大图、印刷尺寸和灰度拼在一张里，每轮看它一次。

完整的例子在 `examples/`，每个文件夹里有能直接跑的 `fig.py`、成图和 `caption.txt`。先挑最像的那个，复制到输出目录改，不要从空白开始。例子按相对位置找代码库，复制出去以后把 `sys.path` 那一行换成本技能 `scripts` 目录的绝对路径。

| 例子 | 图型 |
|---|---|
| `examples/neurips_pipeline/` | NeurIPS 满幅，双泳道流程图，有分支、汇入和退回的回路 |
| `examples/icml_survey/` | ICML 通栏，三联数据图：带区间的类别比较、累计分布，全图一套颜色和标记 |
| `examples/icra_contact/` | ICRA 通栏，左边力学示意，右边时间曲线和扫描曲线，数据由同目录的仿真脚本生成 |
