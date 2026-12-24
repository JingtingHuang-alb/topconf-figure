# topconf-figure

专门画 ICML、NeurIPS、ICRA 论文图的 Claude 插件，按最终印刷尺寸画方法总览、首图、结果图和机器人图。里面的技能也能装进 Codex，绘图库可以单独用。

[English](README.md)

![NeurIPS 满幅的双泳道流程图](skills/topconf-figure/examples/neurips_pipeline/fig.png)

![ICML 通栏的三联数据图](skills/topconf-figure/examples/icml_survey/fig.png)

![ICRA 通栏的力学示意加受力曲线](skills/topconf-figure/examples/icra_contact/fig.png)

这三张图都在 [`examples`](skills/topconf-figure/examples) 里，各带脚本、数据和英文图注。ICRA 那张画的是单轴仿真，不是真机实验。

## 它做什么

插件里有一个 sub-agent，叫 `figure-artist`，外加它用的画法规则、绘图代码和检查脚本。你说要画什么，Claude 先和你定一份图契约（主张、会议、栏宽、部件、每个数字从哪来），再派画手用 matplotlib 去画，跑检查，看图，改到合格，最后交给你矢量 PDF、预览图、英文图注和可重跑的脚本。

它不编数据，不生成假的实验照片，也不临摹某一篇论文的图。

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

三种装法都需要 Python 3.9 以上、matplotlib 3.6 以上和 numpy，其中两个例子还用到 pandas。

## 怎么用

直接说要画什么，例如：

- 用画图 agent 给我画一张 ICML 通栏的方法总览，主张是……
- 把 results.csv 排成 NeurIPS 满幅四联图，我们的方法叫……
- 把这张图改得像 ICRA 的首图（附上图和照片）

试画时一张图用了二十分钟出头，画完再提修改意见会快得多。绘图库 `topconf.py` 不用任何 AI 也能单独跑，写法见英文说明里的示例。

## 规则从哪来

规则来自分层抽样，没有通读。三个会 2025 和 2026 两年的接收名单共 29,427 篇，抽了 673 篇，从正文里量了 3,244 张图的字号、字体和线宽。高分、呈现评分高和获奖的论文里精读了 499 张图，随机部分的 417 张由三个 AI 读图助手逐张登记。

有两点要知道。样本只含在 arXiv 上注明会议的论文，约占 ICML 和 NeurIPS 名单的 36%、ICRA 的 17%。有几条规矩比已接收的论文更严，是有意的：字不小于 6 pt，连线只走直角，误差要交代清楚，不用 Type 3 字体。数字、区间和范例论文都在 [`evidence.md`](skills/topconf-figure/references/evidence.md)。

会议的规定每年会变。[`venues.md`](skills/topconf-figure/references/venues.md) 写了每一条是哪天核对的，附官方页面，也写了各会对披露 AI 作图的要求。

## 致谢和许可

代码和文档用 MIT 许可，见 [LICENSE](LICENSE)。图标取自 [Lucide](https://lucide.dev)，ISC 许可，其中一部分来自 Feather，MIT 许可，全文见 [`LICENSE-lucide.txt`](skills/topconf-figure/assets/LICENSE-lucide.txt)。接收名单取自 [papercopilot/paperlists](https://github.com/papercopilot/paperlists)、[DoongLi/ICRA2025-Paper-List](https://github.com/DoongLi/ICRA2025-Paper-List) 和 [DoongLi/ICRA2026-Paper-List](https://github.com/DoongLi/ICRA2026-Paper-List)。

本项目与 ICML、NeurIPS、ICRA、IEEE 和 Anthropic 都没有隶属关系。
