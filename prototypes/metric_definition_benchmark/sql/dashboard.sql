-- A1 先补空位，再过滤权限。只含 block 的查询有原始候选，不会补空位。
CREATE TEMP VIEW joined(query_id, result_id, permission_decision) AS
SELECT q.query_id, r.result_id, r.permission_decision
FROM queries_sessions AS q
LEFT JOIN search_results AS r ON r.query_id = q.query_id;

-- 在过滤之前记录每个查询的候选分支。
CREATE TEMP VIEW branches(query_id, branch) AS
SELECT query_id,
       CASE
           WHEN COUNT(result_id) = 0 THEN 'empty'
           WHEN SUM(permission_decision = 'grant') = 0 THEN 'blocked_only'
           WHEN SUM(permission_decision = 'block') = 0 THEN 'allowed_only'
           ELSE 'mixed'
       END
FROM joined
GROUP BY query_id;

CREATE TEMP VIEW kept(query_id, result_id) AS
SELECT query_id, result_id
FROM joined
WHERE result_id IS NULL OR permission_decision = 'grant';

CREATE TEMP VIEW denominator(query_id) AS
SELECT DISTINCT query_id
FROM kept;

CREATE TEMP VIEW numerator(query_id) AS
SELECT d.query_id
FROM denominator AS d
WHERE EXISTS (
    SELECT 1
    FROM interaction_events AS e
    WHERE e.query_id = d.query_id AND e.event_type = 'open_hit'
);
