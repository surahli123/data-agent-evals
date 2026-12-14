"""离线验证。先校验封存文件，再从原始候选运行 A1。"""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREDICTIONS = {
    "inputs/records.json", "inputs/official.md", "inputs/dashboard.md",
    "inputs/interface.md", "evidence/expected.json", "evidence/prediction.md",
}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def load(name):
    return json.loads(read(name))


def verify_manifest(name, required):
    hashes = {}
    for line in read(name).splitlines():
        if line.startswith("#"):
            continue
        digest, path = line.split("  ", 1)
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"快照不匹配 {path}")
        hashes[path] = digest
    if set(hashes) != required:
        raise ValueError(f"清单范围不匹配 {name}")
    return hashes


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE queries_sessions(
    query_id TEXT NOT NULL PRIMARY KEY, session_id TEXT NOT NULL
);
CREATE TABLE search_results(
    result_id TEXT NOT NULL PRIMARY KEY,
    query_id TEXT NOT NULL REFERENCES queries_sessions,
    permission_decision TEXT NOT NULL CHECK(permission_decision IN ('block','grant'))
);
CREATE TABLE interaction_events(
    interaction_id TEXT NOT NULL PRIMARY KEY,
    query_id TEXT NOT NULL REFERENCES queries_sessions,
    event_type TEXT NOT NULL CHECK(event_type IN ('open_hit','preview_hit'))
);
"""


def execute(sql, records):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO queries_sessions VALUES (:query_id,:session_id)",
                       records["queries_sessions"])
        db.executemany("INSERT INTO search_results VALUES (:result_id,:query_id,:permission_decision)",
                       records["search_results"])
        db.executemany("INSERT INTO interaction_events VALUES (:interaction_id,:query_id,:event_type)",
                       records["interaction_events"])
        if db.execute("""
            SELECT 1 FROM interaction_events e WHERE NOT EXISTS (
                SELECT 1 FROM search_results r
                WHERE r.query_id=e.query_id AND r.permission_decision='grant'
            )
        """).fetchone():
            raise ValueError("无获准候选却存在事件")
        db.executescript(sql)
        branches = {}
        for query, branch in db.execute("SELECT * FROM branches ORDER BY query_id"):
            branches.setdefault(branch, []).append(query)
        result = {"branches": branches}
        for view in ("joined", "kept"):
            rows = db.execute(f"SELECT query_id,result_id FROM {view} ORDER BY 1,2")
            result[view] = [list(row) for row in rows]
        result["dashboard"] = {
            view: [q for q, in db.execute(f"SELECT query_id FROM {view} ORDER BY 1")]
            for view in ("denominator", "numerator")
        }
        return result


def compare_members(expected, observed):
    differences = []
    for key in ("branches", "joined", "kept", "dashboard"):
        if expected[key] != observed[key]:
            differences.append(f"{key} 预期 {expected[key]}，实得 {observed[key]}")
    if differences:
        raise ValueError("成员不符 " + " / ".join(differences))


def validate_sql():
    hashes = verify_manifest("evidence/prediction.sha256", PREDICTIONS)
    expected = load("evidence/expected.json")
    records = load("inputs/records.json")
    # O1 按书面契约核对，完全不使用 A1 的视图。
    official = {
        "denominator": sorted(q["query_id"] for q in records["queries_sessions"]),
        "numerator": sorted({e["query_id"] for e in records["interaction_events"]
                             if e["event_type"] == "open_hit"}),
    }
    if official != expected["official"]:
        raise ValueError("业务预测与 O1 不符")
    sql = read("sql/dashboard.sql")
    observed = execute(sql, records)
    compare_members(expected, observed)
    return hashes, expected, observed


# 名称、唯一替换点、替换值、须改变的最终成员及其出现次数。
MUTATIONS = [
    ("H 先过滤再补位", "ON r.query_id = q.query_id",
     "ON r.query_id = q.query_id AND r.permission_decision = 'grant'", "denominator", "q20", 1),
    ("丢弃空位", "result_id IS NULL OR ", "", "denominator", "q10", 0),
    ("预览误计点击", "e.event_type = 'open_hit'",
     "e.event_type IN ('open_hit','preview_hit')", "numerator", "q50", 1),
    ("取消查询去重", "SELECT DISTINCT query_id", "SELECT query_id", "denominator", "q40", 2),
]


def sql_controls(expected):
    sql = read("sql/dashboard.sql")
    records = load("inputs/records.json")
    outcomes = []
    for index, (name, old, new, field, query, count) in enumerate(MUTATIONS):
        if sql.count(old) != 1:
            raise ValueError(f"变异点不唯一 {name}")
        observed = execute(sql.replace(old, new), records)
        members = observed["dashboard"][field]
        if index == 0 and members != expected["alternative_denominator"]:
            raise ValueError("H 与事先写下的相反预测不符")
        before = expected["dashboard"][field].count(query)
        if before == count or members.count(query) != count:
            raise ValueError(f"未命中预定反例 {name}")
        try:
            compare_members(expected, observed)
        except ValueError as error:
            if not str(error).startswith("成员不符"):
                raise
            outcomes.append((name, f"{field} 中 {query} 出现 {before} → {count} 次", "成员不符"))
        else:
            raise AssertionError(f"漏检错误 SQL {name}")
    return outcomes
