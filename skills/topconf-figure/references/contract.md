# 契约

图画错，多半不是手歪，是动手前没把要画什么说死。契约就是把这件事写成一个文件：先写它，再画图，之后程序、评审都拿它来对。讲方法、讲机制、讲流程的图都要写；纯数据图不用，数据文件本身就是契约。

## 写法

存成 `contract.json`，和图放在一起。

```json
{
  "claim": "只有编码器在学，记忆库从头到尾是冻结的",
  "regions": [{"id": "write", "name": "Write once", "weight": 1}, {"id": "read", "name": "Read", "weight": 2}],
  "parts": [
    {"id": "enc", "name": "Encoder", "region": "read", "show": ["$E_\\theta$"], "quote": "An encoder $E_\\theta$ maps each image to a code"},
    {"id": "mem", "name": "Memory bank", "region": "write", "quote": "The memory bank is filled once and then kept frozen"}
  ],
  "links": [{"from": "enc", "to": "ret", "label": "$z$", "quote": "looks up the items ... that lie closest to $z$"}],
  "order": ["img", "enc", "ret", "dec"],
  "values": [{"show": "k = 5", "quote": "the $k=5$ items"}],
  "must": [{"id": "m1", "say": "损失只回传到编码器，不动记忆库", "quote": "back-propagated to the encoder only"}],
  "skip": ["图像增强，附录才讲"]
}
```

| 字段 | 写什么 |
|---|---|
| `claim` | 读者看完该相信的一句话，要有动词 |
| `regions` | 两到四个区，按讲述的先后排。`weight` 是占地方的比例，贡献所在的区给最大。区名要写在图上，或者用 `bind` 指给它。没有分区就不写 |
| `parts` | 每个部件一条。`name` 用原文的叫法，`show` 是必须写在它旁边的符号，`quote` 是原文里说它存在的那句话。画好几个就写 `count`，本来就不连线的写 `"alone": true`，不写名字的写 `"silent": true`。中文图把中文名写在 `name`，原文的英文名写在 `alias` |
| `links` | 每条箭头一条，`from` 和 `to` 填 id，也可以填一组。`label` 是线上要写的量。只是连着、没有方向的（比如损失拿两样东西相比），写 `"line": true`，画的时候不带箭头 |
| `order` | 主线上的部件，按读的先后 |
| `values` | 图里会出现的每个数。示意用的小柱子不标数，要标就得是真的 |
| `must` | 读者看完必须说得出的事实，三到六条，一条只说一件事 |
| `skip` | 原文讲了、这张图不画的，写明为什么 |

几条规矩。

`quote` 逐字抄原文，中间可以用 `...` 省掉几个词，不许改写。抄不到，说明原文没这么说，那就不画，或者去问。

原文方法部分每个有名字的部件，要么在 `parts`，要么在 `skip`，不能两边都没有。

`skip` 有两条底线。画上去的部件，输入要画全：原文说它吃两样东西，就画两条线，不能把其中一样写进 `skip`；要省，就省掉整个部件。摘要里点名的贡献，图上至少给一笔，实在放不下才只写进图注，并且交图时说一声。

`must` 专写容易画错的事：谁冻结谁在学，梯度回传到哪为止，哪一步只在训练时有，循环几次，两路谁先谁后，权重是不是共用。

写完先对一遍原文，有 `FIX` 就改契约，清零了再动手画：

```bash
python scripts/topconf_contract.py source contract.json paper.txt     # 也认 .md、.tex 和 .pdf
```

## 画的时候

```python
f = Fig("neurips", "full", height=140, contract="contract.json", source="paper.txt")
enc = f.box(82, 50, 58, 28, "Encoder", "blue", sub=r"$E_\theta$")       # 标签是部件名，或者以部件名开头，自动对上
mem = f.bind("mem", f.area(180, 6, 70, 34)); draw_cells(f, mem)          # 用散件画的部件，圈一块地方再认领
f.bind("img", f.image("cat.png", 6, 48, h=30))                           # 图片、图标、坐标轴也能认领
f.link(enc, ret, label="$z$")                                            # link、merge、fan、edge 自己登记走向
f.means(mem, ret)                                                        # 手画的箭头要说一声它从哪到哪
```

运算符圆圈、分叉点不用进契约，程序会沿着线走过去。

`save()` 会多打一行 `contract: 6/6 parts, 7/7 links`，下面的 `FIX` 是图和契约对不上的地方：

| 说的是 | 怎么办 |
|---|---|
| `is not in the drawing` | 漏画了，或者画了没认领 |
| `points the other way`，`no arrow in the drawing goes there` | 箭头反了，或者没有这条线 |
| `that the contract does not list` | 图里多了一条线。删掉；真有依据就把它连同引句补进契约 |
| `is in neither the contract nor the paper` | 原文里没有的部件或数字，十有八九是自己编的，删 |
| `should stand with` | 该写的符号没写，或者写远了 |
| `its quote is not in the paper` | 引句抄错了，后面附了原文里最像的一句 |

`examples/neurips_pipeline` 是一个能直接跑的例子，`contract.json` 和当原文用的 `source.md` 都在里面。

不许为了让检查通过去改契约。画草稿时发现关系写错了、写漏了，可以改，但每一处改动都得有原文撑着。

## 查得到什么，查不到什么

程序比的是代码里画了什么，所以漏件、反向、多线、错数它都抓得住。它看不见画面，不知道读者读不读得出来，也判断不了 `must` 里的句子。这两样交给评审，见 `critic.md`。
