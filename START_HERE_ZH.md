# 第一次使用 Wildlife Behavior Atlas

[打开看板](https://ds6600-wildlife-atlas.onrender.com)。这里查的是研究人员给野生动物视频加的标签。视频级数据告诉你一整段里标过什么。逐帧数据还告诉你在哪一帧、标的是哪只动物。这两类数据回答不同问题。

## 想知道两种行为有没有出现在同一段视频里

打开 **Whole-video labels**。数据来自 PanAf20K 的 test 划分，共 3,143 段。

| 页面上的东西 | 它帮你做什么 |
|---|---|
| **Start with clips tagged** | 决定你想研究哪组视频。选 tool use，就从有“使用工具”标签的 232 段开始。 |
| **Also tagged** | 决定在这一组里数什么。选 feeding，就数这 232 段里有多少也标了“进食”。交换两个选择后，交集不变，分母会变。 |
| **数字与横向条形图** | 默认第一组是 220/232（94.8%），第二组是没有工具使用标签的视频，其中 1,048/2,911 标了进食（36.0%）。每段在自己那一组只算一次。它不能告诉你是不是同一只动物在同一时刻用工具吃东西。 |
| **Exclude clips tagged both no behaviour and another label** | 有 9 段同时标了“无行为”和至少一个其他标签。勾选后暂时将它们从两组排除，看看结论是否依赖这些特殊记录；默认比例变成 219/231。原始数据保留。 |
| **Matching source records、Results page** | 表内每行是一段同时满足两个标签的视频。Source video ID 用来在原 CSV 定位这一行，Mixed no-behaviour flag 标明它是否属于上述特殊情况。每页最多 12 行，翻页只更换名单，不会更改上面的统计。 |

试一件小事。把两个标签对调。默认是“使用工具的视频里有多少标了进食”，对调后是“标了进食的视频里有多少也标了使用工具”。你会看到 **220/232** 变成 **220/1,268**。

## 想找到一条可以对着原始标注核验的记录

打开 **Frame evidence**。先决定要找什么，再挑一段具体视频。

| 页面上的东西 | 它帮你做什么 |
|---|---|
| **Collection / Animal label / Primary action** | 依次限制数据来源、原始动物标签、主要动作。默认在两份逐帧资料中找所有动物的 walking。 |
| **matching source videos / animal-frame records** | 前一个数视频，后一个数“某一帧里的一只动物”。默认 walking 命中 13 段、3,056 条。举例说，一只动物若连续出现并标了 10 帧，就贡献 10 条。 |
| **Matching video、下面的明细表** | 挑一段视频，显示前 8 条匹配记录。frame id 是原帧号，animal id 是该段内的跟踪号，animal label 是原动物名。action 是主要动作，activity 是较高层的活动，action2 是来源给的次要动作，bbox 是框住动物的四个像素坐标。 |
| **Reviewed classification、原始链接** | 查原动物标签对到了哪个科学分类，以及为什么只敢判到属。点击链接可回到原 JSON 或带有该 JSON 的压缩包。页面不提供视频播放。 |
| **MammAlps activity context** | 看同一主要动作出现在哪些更高层活动中。例如 walking 可能发生在 foraging（觅食）或 vigilance（警戒）中。图只取 MammAlps，只跟随 Primary action，切换动物、Collection 或具体视频不会改变这张图。 |

试一件小事。选 MammAlps、red deer、walking，再选 S1_C1_E4_V0016。第 0 帧、跟踪号 1 的鹿正在行走，该帧记录的活动是觅食。两列描述的是不同层次的一件事。

## 想知道数据能支持什么结论

打开 **Sources & quality**。这里是来源总表，每行一个标注集合。15 段 MammAlps 和 12 段 PanAf500 提供逐帧资料，3,143 段 PanAf20K 提供整段标签。后两个集合属于同一个研究项目，来源之间没有按视频 ID 强行合并。GBIF 提供动物学名和分类层级，不负责标注视频行为。

### 数据库文档里的表需要逐张看吗？

平常只用看板查就可以。想追查结果是怎样算出来时，再打开[数据库文档](https://y-yiqing.github.io/ds6600-wildlife-atlas/)。

| 你要找什么 | 相关表及用途 |
|---|---|
| 找到一段视频 | **videos** 是目录，按“来源 + 视频 ID”确定一段。 |
| 找到整段视频有什么标签 | **behavior_labels** 是 18 个可选标签的词表。**video_labels** 是实际分配清单，一行表示一段视频确实被标了一个标签。第一屏的计数来自这些关系。 |
| 找到某只动物在哪一帧做什么 | **observations** 是逐帧明细，一行是一段视频中、某一帧里、某只被跟踪动物的一条标注。 |
| 查原名怎样对上科学名称 | **taxon_map** 把来源里的动物名连到分类编号。**taxa** 给出该编号对应的科学名称和层级。 |
| 查目前用的是哪一版 | **release_manifest** 记输入文件的指纹和加载时间，供维护人员避免重复入库。 |

[核查代码来自哪里](CODE_ORIGINS_ZH.md) · [测试与预期读数](REVIEW.md)
