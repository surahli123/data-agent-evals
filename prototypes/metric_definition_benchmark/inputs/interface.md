# 本地数据与输出约定

以下均为虚构。records.json 中的三个数组名即 SQLite 表名。字段均为非空 TEXT。queries_sessions(query_id 主键, session_id)，search_results(result_id 主键, query_id, permission_decision 取 grant 或 block)，interaction_events(interaction_id 主键, query_id, event_type 取 open_hit 或 preview_hit)。后两表 query_id 均引用首表，均可一对多。事件仅来自至少有一项 grant 的查询。时间固定在 2026-11-18，无跨期，输入就是完整上游。

预期文件为 JSON 对象。branches 是分支名到 query_id 数组的映射，joined 和 kept 各为二元数组 [query_id, result_id 或 null] 的列表。official、dashboard 各含 denominator 和 numerator 两个 query_id 数组。alternative_denominator 是 H 的 query_id 数组。所有成员按字典序排列，保留重复以便发现错误。
