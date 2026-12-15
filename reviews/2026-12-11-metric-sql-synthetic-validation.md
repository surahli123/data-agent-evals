# 上游依赖复杂时，合成数据能验证哪一段指标定义？

2026-12-11 · 方法讨论。团队反馈原始 SQL 依赖内部仓库和多张上游表，要经过适配才能在 Databricks 运行。本轮只查阅公开资料，使用完全虚构的数据在本地 DuckDB 1.5.1 做对照。未接入公司的 GitHub、数据仓库或 Databricks，也没有运行任何公司 SQL。

## 修正上个示例的适用范围

上一轮的支付转化率示例假设失败记录能进入指标查询。在这个条件下，仅失败的用户会被过滤。若上游产出的表只有成功记录，失败用户到下游时就和没有尝试的人一样。只要这名用户还在结账人群表里，示例中的左连接会保留他。这两种路径对应不同的文字答案。

## 一个可以复核的反例

问题是“一个用户进入了结账页，只尝试了一次支付且失败。他在看板的支付转化率分母里吗？”固定 A、B、C 都在结账人群中，A 成功一次，B 没有尝试。下面是 C 仅失败一次的情形。示例只涉及一个统计周期，假设用户标识非空，行粒度为一次支付尝试，不存在其他过滤。

```sql
WITH checkout AS (
  SELECT * FROM VALUES ('A'), ('B'), ('C') AS t(user_id)
),
raw_payment AS (
  SELECT * FROM VALUES
    ('A', 'success'),
    ('C', 'failed')
  AS t(user_id, status)
),
payment AS (
  SELECT user_id, status FROM raw_payment
)
SELECT COUNT(DISTINCT p.user_id) AS paid,
       COUNT(DISTINCT c.user_id) AS eligible
FROM checkout c
LEFT JOIN payment p ON c.user_id = p.user_id
WHERE p.status = 'success' OR p.user_id IS NULL
```

用同一套原始事件对照两种**假设的上游实现**。第一种如上，保留全部尝试。第二种仅将 `payment` 内部替换为下列语句。末尾指标查询始终不变。

```sql
SELECT user_id, status FROM raw_payment WHERE status = 'success'
```

| C 的原始支付事件 | 保留全部尝试，分子 / 分母 | 只保留成功，分子 / 分母 |
|---|---|---|
| 无，去掉 C 的记录 | 1 / 3 | 1 / 3 |
| 只有失败，保留示例输入 | 1 / 2 | 1 / 3 |
| 失败后成功，另加一行 C 成功 | 2 / 3 | 2 / 3 |

本地六个查询与事先写下的预期数对均一致。这是说明两种解释能够被区分的反例，不说明公司采用了哪一种。若直接在只包含成功交易的生产模型输出层虚构一行失败交易，会测到真实数据不会到达的分支。

## 对公司内部核验的启发

1. 先写相反预测。只失败的人到底能否进入分母？列出哪些逻辑能改变成员资格，包括结账人群筛选、支付状态映射、归因、去重和最后的看板过滤。
2. 逐条定位有决定作用的转换。如果上游筛选失败支付，合成行放到该筛选之前，同时保留原筛选逻辑。无关维表提供满足连接要求的最少行；确认键唯一性、类型、空值、时间和粒度与真实约束一致。若替换会改变连接是否成功、行数或事件时间，就不能把该依赖视为无关。
3. 使用隔离的只读查询副本，将指定源表名显式映射到合成输入。逐项复核与原版本的差异，保留原有表达式、条件位置、宏展开及关键 UDF。运行前检查是否还有生产表、文件路径或外部调用。必要时在授权的测试环境中保留真实依赖。若判断依赖某个 UDF，而只能模拟它的输出，结论必须注明这个前提。
4. 记录 SQL 版本、替换清单、合成输入、样本是否可能出现在该层、执行环境、关键中间记录、分子和分母。加载数据不方便时，可以请数据负责人提供一条脱敏的历史边界案例或已有测试证据。只有最终汇总数无法定位具体成员。
5. 翻译成文字评分依据。若已证实某看板的上游仅传成功交易、结账人群保留该用户、后续没有再次过滤，答案应是“计入分母，失败交易没有进入支付表，因此这位结账用户没有匹配的成功支付”。不要求回答数值或 SQL 语法。若只有末段测试，保留条件式结论，暂不将对实际看板的无条件结论纳入正式评分。

| 证据 | 可支撑的判断 |
|---|---|
| 手写简化模型、改写未验证的方言或模拟关键 UDF | 区分候选解释，记录复核问题 |
| 原始局部变换和已知输入约束 | 指定输入条件下，该段 SQL 的行为 |
| 核实发布版本、有效输入和相关上下游，并有针对性执行证据 | 该版本计算路径在这些场景下的行为 |
| 适用的正式业务决策、负责人确认 | 业务应该如何定义。与实现不一致时分别保存 |

## 公开实践

- [Databricks Lakeflow 单元测试，Example 4](https://docs.databricks.com/aws/en/ldp/unit-testing) 用两张模拟表验证连接和日期约束。文档标为 Beta，需要符合条件的 triggered 管道，测试用 Python。文件路径和连接器等操作不能假设自动隔离。
- [Databricks VALUES](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-values)、[CTE](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-cte) 和[名称解析](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-name-resolution) 提供普通 SQL 的替换方式。三段式表名不会自动指向同名临时视图。
- [dbt 模型单元测试](https://docs.getdbt.com/docs/build/unit-tests) 为模型的直接依赖提供测试数据，部分场景仍需要仓库中的上游关系元数据。[dbt 的订单示例](https://docs.getdbt.com/blog/announcing-unit-testing#real-world-example)针对只有食品、没有饮料的订单预先指定饮料数为零。
- [SQLMesh 测试](https://sqlmesh.readthedocs.io/en/stable/concepts/tests/) 可以为模型输入提供样例，并核对中间 CTE 和最终输出。
- [Zhong、Yu、Klein，EMNLP 2020](https://aclanthology.org/2020.emnlp-main.29/) 使用多组输入比较 SQL 的执行结果。这里借用的是挑选能区分两种假设的输入；论文已有参考查询，不能据此把现有代码当作业务真值。
