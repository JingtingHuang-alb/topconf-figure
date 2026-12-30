# topconf-figure

专门画 ICML、NeurIPS、ICRA 论文图的 Claude 插件，按最终印刷尺寸画方法总览、首图、理论示意、结果图和机器人图。里面的技能也能装进 Codex，绘图库可以单独用。

[English](README.md)

## 图廊

十八张图，每张都由自己文件夹里的脚本画出，这里按印刷时的相对大小显示。点开能看到脚本、数据和英文图注。数据都是算出来的，多数来自仿真和公开的小数据集，只演示画法，不是新结果。

### ICML

<p><a href="skills/topconf-figure/examples/icml_descent"><img src="skills/topconf-figure/examples/icml_descent/fig.png" width="96%" alt="相图加两刀切面，衬线字黑细线（`tex`）"></a></p>

相图加两刀切面，衬线字黑细线（`tex`）。最小范数回归的测试误差，算出来的。

<p><a href="skills/topconf-figure/examples/icml_flow"><img src="skills/topconf-figure/examples/icml_flow/fig.png" width="96%" alt="两个分布之间的粒子路径，再看弯路要多花多少采样步（`soft`）"></a></p>

两个分布之间的粒子路径，再看弯路要多花多少采样步（`soft`）。闭式解。

<p><a href="skills/topconf-figure/examples/icml_landscape"><img src="skills/topconf-figure/examples/icml_landscape/fig.png" width="96%" alt="损失地形上的六十步，加尖锐度和损失曲线（`tex`）"></a></p>

损失地形上的六十步，加尖锐度和损失曲线（`tex`）。用 200 张手写数字训练的小网络。

<p><a href="skills/topconf-figure/examples/icml_induction"><img src="skills/topconf-figure/examples/icml_induction/fig.png" width="96%" alt="训练中三个时刻的注意力图，用浅带和损失曲线对上（`soft`）"></a></p>

训练中三个时刻的注意力图，用浅带和损失曲线对上（`soft`）。五个小 transformer。

<p><a href="skills/topconf-figure/examples/icml_survey"><img src="skills/topconf-figure/examples/icml_survey/fig.png" width="96%" alt="带区间的点加累计曲线，一个会一种颜色和标记（`soft`）"></a></p>

带区间的点加累计曲线，一个会一种颜色和标记（`soft`）。数据来自我们自己的论文抽样。

### NeurIPS

<p><a href="skills/topconf-figure/examples/neurips_arch"><img src="skills/topconf-figure/examples/neurips_arch/fig.png" width="79%" alt="一个架构放大三级，只有新的部分上色（`line`）"></a></p>

一个架构放大三级，只有新的部分上色（`line`）。示意图。

<p><a href="skills/topconf-figure/examples/neurips_trace"><img src="skills/topconf-figure/examples/neurips_trace/fig.png" width="79%" alt="工具调用轨迹，错在哪一步就标在哪一步（`line`）"></a></p>

工具调用轨迹，错在哪一步就标在哪一步（`line`）。对话是手写的，Python 输出是真跑的。

<p><a href="skills/topconf-figure/examples/neurips_causal"><img src="skills/topconf-figure/examples/neurips_causal/fig.png" width="79%" alt="同一张因果图画两遍，干预前和干预后，再加它解释的估计误差（`tex`）"></a></p>

同一张因果图画两遍，干预前和干预后，再加它解释的估计误差（`tex`）。仿真数据。

<p><a href="skills/topconf-figure/examples/neurips_spec"><img src="skills/topconf-figure/examples/neurips_spec/fig.png" width="79%" alt="时间轴上的三轮，词元按去向标记，每条曲线标出最合适的草稿长度（`tex`）"></a></p>

时间轴上的三轮，词元按去向标记，每条曲线标出最合适的草稿长度（`tex`）。闭式解。

<p><a href="skills/topconf-figure/examples/neurips_iqm"><img src="skills/topconf-figure/examples/neurips_iqm/fig.png" width="79%" alt="样本效率、性能曲线和四分位均值，带自助区间（`flat`）"></a></p>

样本效率、性能曲线和四分位均值，带自助区间（`flat`）。五种表格型算法跑 24 个迷宫。

<p><a href="skills/topconf-figure/examples/neurips_dataset"><img src="skills/topconf-figure/examples/neurips_dataset/fig.png" width="79%" alt="从容易到难排好的样本画廊、排序用的间隔、错误去了哪里（`soft`）"></a></p>

从容易到难排好的样本画廊、排序用的间隔、错误去了哪里（`soft`）。scikit-learn 手写数字。

<p><a href="skills/topconf-figure/examples/neurips_pipeline"><img src="skills/topconf-figure/examples/neurips_pipeline/fig.png" width="79%" alt="双泳道加共用的中间行，有分支、汇入和两条退回线（`soft`）"></a></p>

双泳道加共用的中间行，有分支、汇入和两条退回线（`soft`）。画的是这个项目本身。

### ICRA

<p><a href="skills/topconf-figure/examples/icra_quad"><img src="skills/topconf-figure/examples/icra_quad/fig.png" width="100%" alt="一次飞行的十一个姿态叠在一个画面里，速度和误差在下面对齐"></a></p>

一次飞行的十一个姿态叠在一个画面里，速度和误差在下面对齐。MuJoCo 仿真。

<p><a href="skills/topconf-figure/examples/icra_gait"><img src="skills/topconf-figure/examples/icra_gait/fig.png" width="100%" alt="小跑步态的渲染、步态图和地面反力共用一根时间轴"></a></p>

小跑步态的渲染、步态图和地面反力共用一根时间轴。MuJoCo 仿真。

<p><a href="skills/topconf-figure/examples/icra_map"><img src="skills/topconf-figure/examples/icra_map/fig.png" width="100%" alt="同一批激光点，闭环前和闭环后，带协方差椭圆（`soft`）"></a></p>

同一批激光点，闭环前和闭环后，带协方差椭圆（`soft`）。仿真楼层。

<p><a href="skills/topconf-figure/examples/icra_contact"><img src="skills/topconf-figure/examples/icra_contact/fig.png" width="100%" alt="接触力学示意，和右边的受力曲线共用颜色（`soft`）"></a></p>

接触力学示意，和右边的受力曲线共用颜色（`soft`）。单轴仿真。

<p><a href="skills/topconf-figure/examples/icra_dob"><img src="skills/topconf-figure/examples/icra_dob/fig.png" width="48.5%" alt="Joint controller with disturbance observer, block diagram and responses"></a> <a href="skills/topconf-figure/examples/icra_actuator"><img src="skills/topconf-figure/examples/icra_actuator/fig.png" width="48.5%" alt="Exploded view of a joint module and its gear ratio trade-off"></a></p>

两张单栏图。一张是黑白控制框图加频率响应和时间响应（`mono`，线性仿真），一张是关节模组的爆炸图加决定减速比的取舍（闭式解，参数是假定的）。

## 它做什么

插件里有两个 sub-agent，`figure-artist` 负责画，`figure-critic` 负责挑错，外加它们共用的画法规则、绘图代码和检查脚本。

你说要画什么，Claude 先立一份契约：主张、会议、栏宽、图型、画风。方法图还要列出每个部件、每条箭头，各附一句原文，抄不到原文的不画。画手先看几张发表过的同类图，画两三个骨架不同的草稿，挑一个用 matplotlib 细画。每次存盘程序都会查，查的不只是对没对齐，还有画的和契约、原文对不对得上。

然后换人。评审没看过草稿，也不听画手解释，先只看图，把读到的部件和箭头写下来，再去对契约和原文。读错的、漏画的、多出来的写成修改单退回去。每一轮都存档，最后交最好的一轮，不一定是最后一轮。

你拿到的是矢量 PDF、预览图、英文图注和可重跑的脚本。想自己动手改，还能导出 PPTX、draw.io 和 SVG。

它不编数据，不生成假的实验照片，也不临摹某一篇论文的图。

## 查什么

一张小图，故意每次只错一处，共 29 处，看检查器说不说得出来：

| | 0.2.0 | 0.3.0 |
|---|---|---|
| 几何，14 处。压字、出框、斜线、断头箭头、字太小、标签骑在分区边上 | 12 | 14 |
| 内容，11 处。漏部件、改名字、箭头反向、多一条线、符号丢了帽子、数字对不上 | 0 | 11 |
| 形态，4 处。讲演稿大标题、整句的话、一墙卡片、字太多 | 0 | 4 |

自己跑：`python tests/defects.py`。程序比的是代码里画了什么，看不见画面，所以还要有评审那一步。

## 和别的系统比

2026 年 12 月 30 日，拿 [FigArchitect](https://sgysy.github.io/figarchitect/) 项目页上自己展示的图当对手，比了六篇论文的方法图。每篇三张：它的，我们照原文画的，作者自己的。三个没参与画图的 Claude 先读论文，再看打乱名字的图，用公开的 CraftBench 提示词打分。规则定稿以后才画的四篇，平均分是：

| | 忠实 | 好读 | 像论文图 | 总分 |
|---|---|---|---|---|
| topconf-figure 0.3.0 | 8.79 | 8.17 | 8.92 | **8.64** |
| 作者原图 | 7.21 | 7.50 | 7.33 | 7.31 |
| FigArchitect | 7.21 | 4.04 | 4.17 | 5.79 |

下面两张就是其中的，照 TIP（arXiv 2402.16346）和 sVORF（2401.02241）画，只给了画手正文，没有给作者的图。

<p><img src="evaluation/figures/graphpool.png" width="79%" alt="TIP 的一层：池化、重采样、把持续性写回边权，加一个拓扑损失"></p>

<p><img src="evaluation/figures/slots.png" width="79%" alt="sVORF：一张图拆成 K 个 slot，slot 生成辐射场，也决定混合的权重"></p>

这个结果要打折扣看。裁判和画手是同一家的模型，还没有人评过；两边的底层模型不同，差距里有一份是模型的；它的图也不是照 5.5 英寸画的；只有六篇。裁判给我们的分比作者原图还高，这一条不能当真，他们看不到图注，偏爱把话都说在图上的画法。0.3.0 和 0.2.0 他们分不出高下。PaperBanana、AutoFigure、Crafter、FigTree 没有比过。我们也慢，一张方法图连评审带返工要三四十分钟，约 70 万 token，FigArchitect 报的是每张 0.12 美元。全部分数、评语、挑出的错处和做法在 [`evaluation`](evaluation/README.md)。

## 能改的版本

`f.save("fig.pdf", also=["fig.pptx", "fig.drawio", "fig.svg"])`

PPTX 里是原生的框、文字和连接线，拖动框，线会跟着走。draw.io 里连线认得两头是谁，公式还是 LaTeX。SVG 按部件分好组，字是活的。嵌在示意图里的数据图，在前两种里是图片，要改得改脚本。PPTX 按格式规范和 LibreOffice 验过，没有在 PowerPoint 里逐张打开看过。

## 五套画风

改一个词，字体、描边、圆角、箭头、边框、刻度和配色一起换，示意图和结果图都管。

<p><img src="skills/topconf-figure/assets/looks.png" width="100%" alt="同一张小图的五套画风：soft、line、tex、flat、mono"></p>

这一张里的曲线是随手取的形状。

| `look` | 样子 | 什么时候用 |
|---|---|---|
| `soft` | 浅底圆角模块，无衬线字 | 部件多的系统 |
| `line` | 白底细边，只给新部件上色 | 在已有结构上改一处 |
| `tex` | 正文同款衬线字和公式，黑细线 | 理论论文 |
| `flat` | 实色块配白字 | 类别多、评测统计 |
| `mono` | 黑白加两档灰 | 控制框图、黑白印刷 |

## 安装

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

Codex 会加载技能，但不加载 sub-agent，所以是正在和你对话的模型自己照着同一套规则画。用 Codex 命令行 0.180.0 验证过能安装、能认出技能，画图效果没有测过。

**ChatGPT**

把 `skills/topconf-figure` 文件夹作为技能上传。[OpenAI 的帮助页](https://help.openai.com/en/articles/20001066)（2026 年 12 月查看）列出可以用技能的账号是 Business、Enterprise、Healthcare 和 Edu。这条路没有测过。

三种装法都需要 Python 3.9 以上、matplotlib 3.6 以上和 numpy，其中两个例子还用到 pandas。导出 PPTX 要装 `python-pptx`，从 arXiv 取范例图要装 `pymupdf`。机器上要有 Arial、Helvetica、Times 或 Liberation 字体，都没有的话会换成 DejaVu，字宽多一成半，检查器会提醒。想重算例子的数据，还要 scipy、scikit-learn、jax 或 mujoco，只看图和改图用不到。

## 怎么用

直接说要画什么，例如：

- 用画图 agent 给我画一张 ICML 通栏的方法总览，主张是……
- 把 results.csv 排成 NeurIPS 满幅四联图，我们的方法叫……
- 把定理 2 的几何直觉画出来，要像从正文里长出来的
- 把这张图改得像 ICRA 的首图（附上图和照片）
- 照 arXiv 2510.27607 图 1 的画风，画我们的架构对比
- 帮我看看这张图和论文第三节对得上吗（附上图和正文）

绘图库 `topconf.py` 不用任何 AI 也能单独跑，写法见英文说明里的示例。

## 规则从哪来

规则来自分层抽样，没有通读。三个会 2025 和 2026 两年的接收名单共 29,427 篇，抽了 1,079 篇下载裁图，其中 1,040 篇的图被逐张看过，共 2,043 张，每篇一到几张。另从 646 篇的正文里量了 3,244 张图的字号、字体和线宽。

第一轮 449 篇，读的是高分、呈现评分高、获奖和随机的论文，尺寸和画法规矩主要从这里来。第二轮 591 篇，加了 OpenAlex 里被引最多的论文、每个主题或分会或机器人类型各一篇，还有更多随机论文，逐张登记是什么图型、什么画风，五套画风和大部分新图型从这里来。

有三点要知道。样本只含在 arXiv 上注明会议的论文，约占 ICML 和 NeurIPS 名单的 36%、ICRA 的 17%。读图和打分的是 Claude，没有人类设计师参与，和高分一起出现的习惯只是相关。有几条规矩比已接收的论文更严，是有意的：字不小于 6 pt，连线只走直角，误差要交代清楚，不用 Type 3 字体。数字、区间和范例论文都在 [`evidence.md`](skills/topconf-figure/references/evidence.md)。

会议的规定每年会变。[`venues.md`](skills/topconf-figure/references/venues.md) 写了每一条是哪天核对的，附官方页面。

## 致谢和许可

代码和文档用 MIT 许可，见 [LICENSE](LICENSE)。图标取自 [Lucide](https://lucide.dev)，ISC 许可，其中一部分来自 Feather，MIT 许可，全文见 [`LICENSE-lucide.txt`](skills/topconf-figure/assets/LICENSE-lucide.txt)。

两个渲染的机器人来自 [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)，模型文件没有收在这里：Unitree Go2（© 2016-2022 HangZhou YuShu Technology Co., Ltd.，BSD-3-Clause）和 Skydio X2（Apache-2.0）。手写数字是 E. Alpaydin 和 C. Kaynak 的 UCI 数据集（[doi:10.24432/C50P49](https://doi.org/10.24432/C50P49)），用的是 [scikit-learn](https://scikit-learn.org) 自带的那份。

接收名单取自 [papercopilot/paperlists](https://github.com/papercopilot/paperlists)、[DoongLi/ICRA2025-Paper-List](https://github.com/DoongLi/ICRA2025-Paper-List) 和 [DoongLi/ICRA2026-Paper-List](https://github.com/DoongLi/ICRA2026-Paper-List)，被引数取自 [OpenAlex](https://openalex.org)。

本项目与 ICML、NeurIPS、ICRA、IEEE 和 Anthropic 都没有隶属关系。
