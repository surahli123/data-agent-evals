"""Verify frozen files offline before running A1 on the original candidates."""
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


def unique_fields(pairs, name="stdin"):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"{name}: duplicate field {key!r}")
        fields[key] = value
    return fields


def load(name):
    try:
        return json.loads(read(name), object_pairs_hook=lambda pairs: unique_fields(pairs, name))
    except json.JSONDecodeError as error:
        raise ValueError(f"{name} is not valid JSON: {error}") from error


SNAPSHOT_FILE = "evidence/snapshot.sha256"


def manifest_entries(name, required):
    hashes = {}
    for line in read(name).splitlines():
        if line.startswith("#"):
            continue
        digest, path = line.split("  ", 1)
        if path in hashes:
            raise ValueError(f"{name}: remove duplicate entry {path}")
        hashes[path] = digest
    if set(hashes) != required:
        raise ValueError(f"Unexpected file set in {name}")
    return hashes


def file_digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def case_id_changes():
    """Give context for a stale file without treating either copy as verified."""
    try:
        saved = {case["case_id"] for case in load("results.json")["cases"]}
        current = {spec["id"] for spec in load("inputs/candidates.json")}
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        # A missing or malformed copy cannot identify which cases changed.
        return ""
    added = sorted(current - saved, key=str)
    removed = sorted(saved - current, key=str)
    return f" Added case IDs {added}, removed case IDs {removed}." if added or removed else ""


def verify_manifest(name, required):
    hashes = manifest_entries(name, required)
    for path, digest in hashes.items():
        if file_digest(path) != digest:
            if name == SNAPSHOT_FILE:
                raise ValueError(f"Snapshot mismatch for {path} in {name}.{case_id_changes()} "
                                 "Review the changes and run python3 -B -S demo.py --rehash")
            raise ValueError(f"Prediction mismatch for {path}. Restore the frozen file listed in {name}")
    return hashes


def rehash_snapshot(required):
    hashes = manifest_entries(SNAPSHOT_FILE, required)
    changed = {}
    for path, old in hashes.items():
        digest = file_digest(path)
        if old != digest:
            changed[path] = digest
    if changed:
        lines = read(SNAPSHOT_FILE).splitlines(keepends=True)
        for i, line in enumerate(lines):
            if not line.startswith("#"):
                _, path = line.rstrip("\r\n").split("  ", 1)
                if path in changed:
                    lines[i] = changed[path] + line[len(hashes[path]):]
        (ROOT / SNAPSHOT_FILE).write_text("".join(lines), encoding="utf-8")
    return list(changed)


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
            raise ValueError("An interaction requires at least one granted candidate")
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
            differences.append(f"{key} expected {expected[key]}, observed {observed[key]}")
    if differences:
        raise ValueError("Membership mismatch " + " / ".join(differences))


def validate_sql():
    hashes = verify_manifest("evidence/prediction.sha256", PREDICTIONS)
    expected = load("evidence/expected.json")
    records = load("inputs/records.json")
    # Check the written O1 definition independently of all A1 views.
    official = {
        "denominator": sorted(q["query_id"] for q in records["queries_sessions"]),
        "numerator": sorted({e["query_id"] for e in records["interaction_events"]
                             if e["event_type"] == "open_hit"}),
    }
    if official != expected["official"]:
        raise ValueError("The official prediction disagrees with O1")
    sql = read("sql/dashboard.sql")
    observed = execute(sql, records)
    compare_members(expected, observed)
    return hashes, expected, observed


# Name, unique target, replacement, metric, affected query and expected count.
MUTATIONS = [
    ("H filters before padding", "ON r.query_id = q.query_id",
     "ON r.query_id = q.query_id AND r.permission_decision = 'grant'", "denominator", "q20", 1),
    ("Drop placeholders", "result_id IS NULL OR ", "", "denominator", "q10", 0),
    ("Count previews as clicks", "e.event_type = 'open_hit'",
     "e.event_type IN ('open_hit','preview_hit')", "numerator", "q50", 1),
    ("Keep duplicate queries", "SELECT DISTINCT query_id", "SELECT query_id", "denominator", "q40", 2),
]


def sql_controls(expected):
    sql = read("sql/dashboard.sql")
    records = load("inputs/records.json")
    outcomes = []
    for index, (name, old, new, field, query, count) in enumerate(MUTATIONS):
        if sql.count(old) != 1:
            raise ValueError(f"Expected one mutation site for {name}")
        observed = execute(sql.replace(old, new), records)
        members = observed["dashboard"][field]
        if index == 0 and members != expected["alternative_denominator"]:
            raise ValueError("H disagrees with the frozen alternative prediction")
        before = expected["dashboard"][field].count(query)
        if before == count or members.count(query) != count:
            raise ValueError(f"Missing expected counterexample for {name}")
        try:
            compare_members(expected, observed)
        except ValueError as error:
            if not str(error).startswith("Membership mismatch"):
                raise
            outcomes.append((name, f"{query} occurrences in {field} changed from {before} to {count}",
                             "Membership mismatch"))
        else:
            raise AssertionError(f"Undetected SQL mutation in {name}")
    return outcomes
