# DS 6600 每节课在项目里的对应

按 Fall 2026 大纲第 9–11 页的课次整理，每行附老师实际发布的 Canvas 周模块。大纲是开课时计划，部分课堂内容有调整，尤其是 10/8 和 11/5。表中同时保留两者。老师实际给分看[期末作业 rubric](https://canvas.its.virginia.edu/courses/181203/assignments/946957)，没有按工具个数给分。

| 课次和材料 | 学到了什么 | 在项目里怎样查看或演示 |
|---|---|---|
| [8/25，第 1 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2250369) | Git、GitHub、第一次取数 | 仓库由教师模板直接生成，首个实现提交附 AI trailer。打开 [extract.py](src/extract.py) 找三类来源。 |
| [8/27，第 1 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2290492) | 先跑通端到端原型，再找缺点 | 从原始 CSV 某一行追到规范化标签、Postgres 和 Dash 表格，回看原文件。 |
| [9/1，第 2 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2255965) | Python 环境与 Conda、可复现依赖 | 工程固定 Python 3.12 和包版本；本机虚拟环境与 CI/容器分别验证。没有要求访客安装 Conda。 |
| [9/3，第 2 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2255965) | Docker 和环境隔离 | 用原版 [Dockerfile](Dockerfile) 构建相同运行环境。 |
| [9/8，第 3 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2256161) | Dockerfile、基础镜像、启动命令 | 对照老师 Python 3.12 镜像、依赖层和 Gunicorn 入口。 |
| [9/10，第 3 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2256161) | Docker Compose 运行应用与数据库 | [Compose](compose.yaml) 启动 Postgres 16，等数据库就绪，导入样本，再启动网页。 |
| [9/15，第 4 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2256334) | 网络、卷、环境变量和凭证 | 本地应用用服务名连接 db，卷保存样本。Render 只持有 Neon 只读连接；凭证不进 Git。 |
| [9/17，第 4 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2256334) | 平面文件与格式差异；课堂 notebook 亦涉及 API、JSON | 实际解析 CSV 与两种嵌套 JSON。保留原始文件，以 SHA-256 固定版本。没有凭空制造 Excel 或 Parquet 来源。 |
| [9/22，第 5 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258437) | API、认证条件、JSON 与错误处理 | GBIF 分类请求带科名限制、超时和状态检查。公开接口不用申请 key。 |
| [9/24，第 5 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258437) | 分页、限流、重试和缓存 | 429/临时服务错误采用退避和有界重试，分类响应按动物名缓存。这里的单名称匹配接口只返回一个匹配结果，不需要 API 翻页。 |
| [9/29，第 6 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258444) | BeautifulSoup 与批量下载选型 | Bristol 提供原始 test CSV、Zenodo 提供标注压缩包，直接按发布清单下载。可解释为何不抓网页。 |
| [10/1，第 6 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258444) | 实体对齐和来源标识 | 在 taxon_map 找到原始动物标签、匹配请求、GBIF 标识和分类层级。视频 ID 连同来源使用。 |
| [10/8，第 7 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258450) | Canvas 为 Python 类；大纲列出了模糊匹配与溯源 | [Table](src/model.py) 用 namedtuple 定义可复用表对象，每个对象携带字段、主键、关系，驱动 SQL 和文档。分类只接受已核名、核层级的精确结果；不确定或模糊时停止。10/6 秋假。 |
| [10/13，第 8 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258535) | 过滤、派生列、重编码、聚合与行粒度 | 明确解析 True/False，从原指示列导出混合标签标志，按来源与视频分组。 |
| [10/15，第 8 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258535) | 连接与宽长表转换 | pandas.melt 将 18 列重塑为标签关系。分类连接验证 many_to_one，重复键或无匹配会失败。 |
| [10/20，第 9 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258537) | 关系规范化、主外键、ER 图 | [数据库文档](https://y-yiqing.github.io/ds6600-wildlife-atlas/) 中分别找词表、视频、关联表、逐帧事实，再检查一对多关系。 |
| [10/22，第 9 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258537) | Python 写入 PostgreSQL | 教师的有序 to_sql、分块写入被保留，适配为一次事务、保留所有约束。 |
| [10/27，第 10 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258540) | SQL 回答有具体分母的问题 | [queries.py](src/queries.py) 用 JOIN、EXISTS、分组和过滤聚合，得到 220/232 和 1,048/2,911。 |
| [10/29，第 10 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258540) | DuckDB、Postgres、文档库的取舍 | 同一原始 CSV 在 DuckDB 和 Python 两种实现里复算。Postgres 给网页提供一致的关联查询，不另建云端文档库。 |
| [11/5，第 11 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258544) | Canvas 是部署数据库；大纲列频数、交叉表、相关与检验 | 独立 Neon 数据库和只读访问已部署。网页对比有/无工具使用标签两个组的进食标注比例。逐帧重复、选样偏向使独立抽样推断不合适。11/3 停课。 |
| [11/10，第 12 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258548) | 幂等、数据更新、工作流编排 | [Prefect flow](flow.py) 采集、验证、写库。清单未变跳过；输入改变时整批事务替换。这是版本级更新，没有声称逐行增量。 |
| [11/12，第 12 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258548) | 测试、审看 AI 代码、GitHub Actions | 对真实样本构造错误，验证会拒绝；用两种实现复核标签统计，再对比在线查询。每次 push 自动跑测试。 |
| [11/17，第 13 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258626) | 用静态图向他人解释数据 | [Matplotlib 图](https://y-yiqing.github.io/ds6600-wildlife-atlas/release.html) 给出比例和文本分母，可用于作者报告。 |
| [11/19，第 13 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2258626) | Plotly、Dash、回调 | 两个标签或动作筛选触发图、计数、结果页、来源记录更新。入口和回调结构对照教师 Render 示例。 |
| [11/24，第 14 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2259627) | 答疑与设计诊所，没有新课 | 审核重点放在第一次访问能否分清“视频”和“动物帧”，检查空结果能否恢复。没有假定已经得到课堂反馈。11/26 感恩节停课。 |
| [12/1，第 15 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2259654) | 合并 dashboard、测性能 | 数据库索引、池化只读连接、结果分页；[实测数据](audit/release.json)记录五次热查询。冷启动要单独看。 |
| [12/3，第 15 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2259654) | 上线、界面易用、公开数据的伦理 | 免费 Render 从模板仓库部署。公开字段、出处和许可，发布标注，不提供视频或精确相机坐标。 |
| [12/8，第 16 周](https://canvas.its.virginia.edu/courses/181203/modules/items/2259751) | 展示、解释和回应问题 | 用两分钟实际操作默认查询与原帧追溯，其余时间讲混合标签、分类到属、抽样偏向和想收集的反馈。这是你接下来要进行的展示。 |

如被问到“哪里直接用了老师的代码”，打开[逐文件的固定版本对照和三个行号示例](TEACHING_CODE.md)。如果被问到“你怎么知道是对的”，打开[逐项审核和可复现命令](REVIEW.md)。
