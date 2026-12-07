# 哪些代码来自老师，哪些由项目补写

**结论。** 工程从教师模板建仓。看板、入库、编排和样本测试有可指到源码的课堂起点。野生动物的数据结构、统计口径和专用核验代码由本项目在 Codex 协助下实现。在核查的两个课程仓库里没有找到它们的完整对应实现，不能将它们归为教师原作。

核对的版本为[教师项目模板][template]和[本学期 Congress 示例][congress]。项目初始提交 93a7e3b 与教师模板 2295a23 的 Git 根目录树哈希相同，均为 `09f9018151bb60868b18ebbfa2d877e9f8559032`。这个证据只说明起点完全相同。下表另外核对了当前文件。

## 运行看板、生成数据、部署和测试的文件

| 本项目的文件 | 归属 | 能查到的教师原例及具体差异 |
|---|---|---|
| `Dockerfile`、`.github/workflows/tests.yml`、`.gitignore`、`src/__init__.py` | 与教师模板逐字相同 | 可对照[模板文件树][template]。最后一个是空的 Python 包文件。 |
| `compose.yaml`、`.env.example` | 改自模板 | 保留 [Compose 启动数据库与应用][compose]、用环境变量放凭证的方式。项目增加数据库就绪检查、样本导入、单独的读写配置。 |
| `requirements.txt`、`requirements-pipeline.txt`、`requirements-report.txt` | 模板、课堂清单与项目配置并存 | 主清单保留[模板固定版本][req]，加入 DuckDB，并为[教师用到的表格组件][table]固定与 Dash 2 兼容的版本。Prefect 见[教师编排依赖][preq]；项目单独固定兼容版本，报告图的 Matplotlib 清单是项目配置。 |
| `.dockerignore`、`pytest.ini`、`render.yaml` | 项目配置 | 前两份配置容器打包排除项和 pytest 查找路径。Render 蓝图把课程的 Gunicorn 入口、环境变量变成部署设置。两个教师仓库都未找到对应的现成文件。 |
| `src/app.py` | 课堂代码改写，包含项目专用逻辑 | [标签页与下拉框][layout]、[回调查库和画图][callback]、[DataFrame 转表格][table]、[课堂条形图][bar]。数据来源提示、每页 12 段、只预览 8 条逐帧记录、空结果及健康检查是项目实现。 |
| `src/assets/atlas.css` | 项目样式 | 教师示例使用 Bootstrap 主题。此文件针对现有浅色页面的排版、字体和手机宽度单独编写，没有声称 CSS 来自教师。 |
| `src/queries.py` | 借用课堂读库方法，统计 SQL 由项目编写 | 教师[连接并调用 pandas.read_sql_query][conn]，[用 JOIN 和聚合答题][agg]。具体筛选、两组分母、复合键和分页 SQL 都针对本数据，用户选项作为绑定参数传入。 |
| `src/extract.py` | 借用课堂采集方法，来源适配由项目编写 | [API/JSON notebook][api]及[可恢复的来源采集][cache]。MammAlps ZIP、PanAf 文件清单、GBIF 请求、指定科与属级匹配、缓存指纹均有本项目逻辑。 |
| `src/transform.py` | 借用课堂清洗、关联方法，野生动物转换由项目编写 | [课堂 pandas 取列、改名和关联][merge]与[跨表整理][cross]。这里要处理两种 JSON、多只动物、18 列标签向量和混合 no_behaviour，教师国会数据没有这些字段。 |
| `src/model.py` | 项目数据库设计 | [教师文档要求][dict]说明要有字段含义、键与关系。六张业务表、字段类型、复合键、SQL CHECK 和 DDL 都是本项目设计；课程要求本身不构成教师源码。 |
| `src/load.py` | 教师写表循环改写，加项目保护 | 对照[按序每批 1,000 行 to_sql][load]。为保留复合外键，本项目在事务里更新已经建好的表；输入指纹、读写分权和防误写保护单列为项目代码。 |
| `flow.py`、`.github/workflows/pipeline.yml` | 课堂编排与 Actions 改写 | [教师任务包装与重试][flow]、[教师工作流][actions]。本项目按固定发布版顺序采集、转换、加载，在临时 Postgres 实例里重建和检查，不携带生产写库密钥。 |
| `tests/test_validation.py`、`tests/test_transforms.py` | 从教师测试骨架改写 | [教师 schema、外键和重跑检查][validation]与[已知输入、输出测试][transforms]。本项目的坏标签、重复动物帧、错误外键、过度细分到种的反例和具体断言另写。 |
| `tools/build_docs.py` | DBML 表块改自教师，其他生成逻辑属项目 | [教师 DBML 方法][dbml]逐列生成表结构。这里从建库模型取实际 PostgreSQL 类型并附组合键、空值约束和字段含义。Graphviz 图和 HTML 字典页面的生成由项目实现。 |
| `tools/check_original.py` | 项目独立核验 | 延续本项目之前的 `panaf_feasibility.py`。用 Python 和 DuckDB 独立重算原始 CSV。[数据库选型课][engines]是知识依据，未找到这个检查器的教师实现。 |
| `tools/check_reload.py` | 课堂检查思路，项目独立实现 | [教师样本测试][idem]验证重复加载。这里在隔离的 PostgreSQL 实例上实测，另查修改一个标签后是否移除旧值、失败写入是否回滚。 |
| `tools/check_selections.py` | 项目独立核验 | 将原 JSON/CSV 与全体可选筛选、分页逐项比较。没有找到教师提供的同类穷举脚本。 |
| `tools/check_browser.py` | 项目独立核验 | Playwright 操作已部署网页，检查空结果、恢复和手机宽度。它模拟课堂讲过的交互，脚本本身由项目编写。 |
| `tools/release_evidence.py` | 项目独立核验与制图 | 实际比较数据库所有记录与转换结果、检查权限、计时、生成 Matplotlib 图。未找到可直接复用的整套教师验收程序。 |

## 其余文件的来源

- `tools/mammalps-members.json`、`tools/panaf500-members.json` 是本项目固定的取数清单。`data/sample/` 中的 CSV、标注及 GBIF 响应来自[所列数据提供者][sources]，与教师署名无关。原始及处理目录的 `.gitkeep` 为模板占位文件。
- `docs/index.html`、`docs/sources.html`、`docs/wildlife.dbml`、`docs/schema.dot` 和 `docs/schema.svg` 由 build_docs 生成。`docs/release.html` 和 `docs/feeding-coverage.png` 由 release_evidence 生成。`docs/.nojekyll` 是 Pages 的空标记。`audit/*.json` 记录结果或输入校验码。
- README、逐课对照、审核说明、技术署名以及子目录的 Markdown 是工程文档，含对模板说明的改写和项目新内容。具体 AI 协助列在 [AI_USE.md](AI_USE.md)。没有将这些说明记为老师的文字。
- 另外交给作者的**本机审核包**不在公开仓库中。`一键自查.py` 和 `一键自查.command` 是项目的只读检查与启动器。`课堂离线演示/compose.yaml` 改自本项目的课程 Compose；其中 `local-reader.sql`、`启动.command` 是本地配置，`浏览器断外网测试.py` 改自本项目浏览器测试。`复核逐帧选样.py` 按本项目的选样规则独立复算。以上均未标为教师原码。报告 Word 空白模板的来源是 Elsevier。

课堂模板本身明确要求学生更换示例 Dashboard 并保留部署入口，见[模板应用的开头][stub]。复核时可以直接打开某行的原例与本项目同名功能对照。链接到一节课只表明方法相关，不能证明一段实现是老师写的。

[template]: https://github.com/jkropko/ds6600-project-template/tree/2295a23f9cc9678bf44339a0642bfc5ab8733117
[congress]: https://github.com/jkropko/contrans2026/tree/f7ea986687ff74ea111fc288c9c79176e2c1c2c3
[layout]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/app_render_example.py#L47-L72
[callback]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/app_render_example.py#L88-L112
[table]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/app_render_example.py#L117-L128
[bar]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/skeleton/app.py#L14-L20
[conn]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/app_render_example.py#L16-L32
[agg]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/app_render_example.py#L130-L145
[dbml]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/contrans.py#L422-L449
[load]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/contrans.py#L470-L476
[api]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/notebooks/demo_09_17_2026.ipynb
[cache]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/contrans.py#L166-L190
[merge]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/contrans.py#L32-L51
[cross]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/contrans.py#L364-L402
[flow]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/flow.py#L8-L36
[actions]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/.github/workflows/pipeline.yml
[preq]: https://github.com/jkropko/contrans2026/blob/f7ea986687ff74ea111fc288c9c79176e2c1c2c3/requirements-pipeline.txt
[req]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/requirements.txt
[stub]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/src/app.py#L1-L14
[dict]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/docs/README.md#L3-L12
[validation]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/tests/test_validation.py
[idem]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/tests/test_validation.py#L83-L95
[transforms]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/tests/test_transforms.py
[compose]: https://github.com/jkropko/ds6600-project-template/blob/2295a23f9cc9678bf44339a0642bfc5ab8733117/compose.yaml
[sources]: https://y-yiqing.github.io/ds6600-wildlife-atlas/sources.html
[engines]: https://canvas.its.virginia.edu/courses/181203/modules/items/2258540
