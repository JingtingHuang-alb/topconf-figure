# 三个会的尺寸和硬规定

核对日期：2026-12-23。带“官方”的条目来自会议模板或官网原文，带“实测”的来自抽样论文的 PDF。投稿年份变了要重新核一遍官方页面，链接在文末。

## 画多宽

| 会议 | 单栏图 | 通栏图 | 栏间距 | 依据 |
|---|---|---|---|---|
| ICML | 3.25 in（234 pt） | 6.75 in（486 pt） | 0.25 in | 官方，实测一致 |
| NeurIPS | 正文就是一栏，满幅 5.50 in（396 pt）；半幅并排约 2.65 in | 同左 | 无 | 官方，实测一致 |
| ICRA | 3.40 in（244.8 pt） | 7.00 in（504 pt） | 0.20 in | 实测，ieeeconf 信纸模板 |

ICRA 要当心：IEEE 通用作图指南写的是 3.5 in 和 7.16 in，那是 IEEEtran 期刊版式。ICRA 用的 ieeeconf 模板更窄，抽样的 ICRA 论文几乎全是 3.40 in。按 3.5 in 画，插进去会被缩小 3%，字号跟着变。

`Fig("icml", "col")`、`Fig("neurips", "full")`、`Fig("icra", "full")` 已经把这些宽度写死了。LaTeX 里用 `\includegraphics{fig.pdf}` 原样插入，不写 width；非写不可就写 `\linewidth` 并确认缩放比是 1。

## 硬规定

ICML（2027 模板，官方）：图注放图下，9 pt，单行居中，多行左对齐。图里不许放整张图的标题，标题的活由图注干；分格的小标题可以有。坐标轴要有名字，图例要说清每条线。线要深，不细于 0.5 pt。文字不要压在灰底上。通栏图只能放页顶或页底。字体只收 Type 1，禁 Type 3；matplotlib 导出 TrueType（fonttype 42）在实践中能过，最稳妥的是最后用 `pdffonts` 看一眼没有 Type 3。曲线图用矢量，照片用 jpeg，截图类用 png。投稿 50 MB，终稿 20 MB。正文 8 页，终稿 9 页。

NeurIPS（2026 模板，官方）：图号和图注放图下，除句首和专有名词外小写。图注要解释图里是什么，并加上一句结论，这是模板示例原话的意思。彩色可以，但黑白打印也要读得出来。只收 Type 1 或嵌入的 TrueType，查出 Type 3 会要求改。检查表第 7 题要求写清误差棒抓的是哪种波动、怎么算的、是标准差还是标准误，分布不对称时不许把误差棒画出取值范围。正文 9 页，图算在内。

ICRA（2026 征稿，官方）：总共 8 页，参考文献和补充材料都算在内，所以图要省高度。双盲，照片里的校徽、实验室铭牌、人脸要处理掉。可附视频，不超过 180 秒、20 MB。

ICRA 用的 ieeeconf 模板，示例正文里还有几条作图建议：图内文字用 8 pt Times New Roman，轴名写成词而不是只写符号，单位放在圆括号里，不要只写单位。图注以 Fig. 1. 开头。字体这一条实际照做的不多（抽样的图中位字号 6.5 pt，无衬线和衬线各占四成上下），轴名和单位这两条都要照做。用户想完全照模板走，就用 `Fig("icra", "col", family="serif", base=8)`。

## AI 画的图要披露

这一条会影响录用，交图时必须提醒用户，由用户决定怎么写：

ICML 2027 起，每篇投稿都要附 AI Disclosure Statement，写明对生成式 AI 工具的实质性使用；拼写语法排版这类例行编辑不用写。官方同时说明，披露本身不会对投稿不利。

ICRA 2026 要求，AI 生成的内容，包括文字、图、图像和代码，必须在致谢里披露，写出系统名称、涉及的部分和使用方式，违反可能被取消资格或撤稿。

NeurIPS 2026 的模板没有专门提 AI 作图，作者对内容负全责，具体看当年的 LLM 政策页。

可以给用户的英文草稿，按实情删改：

> Figures X and Y were drawn with code written by Claude (Anthropic) from the authors' specification and data; the authors checked every label, connection and value against the paper.

## 官方来源

ICML 2027 模板：https://media.icml.cc/Conferences/ICML2027/styles/example_paper.pdf
ICML 2027 征稿：https://icml.cc/Conferences/2027/CallForPapers
NeurIPS 2026 模板：https://www.overleaf.com/latex/templates/formatting-instructions-for-neurips-2026/bjdwqfdkyftc.pdf
ICRA 2026 征稿：https://2026.ieee-icra.org/contribute/call-for-icra-2026-papers-now-accepting-submissions/
ICRA 2026 终稿与视频：https://2026.ieee-icra.org/contribute/final-paper-submission-instructions/
IEEE 会议模板示例正文：https://www.overleaf.com/latex/templates/preparation-of-papers-for-ieee-sponsored-conferences-and-symposia/zfnqfzzzxghk.pdf
