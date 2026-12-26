from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import app.services_counts as sc
from app.services_counts import distinct_counts


def _db(setup):
    db = sessionmaker(bind=create_engine("sqlite://"))()
    for stmt in setup:
        db.execute(text(stmt))
    db.commit()
    sc._dcache.update(at=None, counts=None)
    return db


SPECS = {"types": ("t", "ftype", None), "latest": ("t", "sym", "day")}


def _t(rows):
    return ["CREATE TABLE t (ftype TEXT, sym TEXT, day TEXT)"] + [
        f"INSERT INTO t VALUES ('{a}', '{b}', '{c}')" for a, b, c in rows]


def test_counts_distinct_values_not_rows():
    db = _db(_t([("x", "A", "2026-12-01"), ("x", "B", "2026-12-01"), ("y", "A", "2026-12-01")]))
    assert distinct_counts(db, ttl=0, specs=SPECS)["types"] == 2


def test_latest_day_counts_only_the_newest_day():
    db = _db(_t([("x", "A", "2026-12-01"), ("x", "B", "2026-12-01"), ("x", "C", "2026-12-01"),
                 ("x", "A", "2026-12-02 15:30:00"), ("x", "B", "2026-12-02 09:00:00"), ("x", "B", "2026-12-02 10:00:00")]))
    assert distinct_counts(db, ttl=0, specs=SPECS)["latest"] == 2


def test_missing_table_or_column_counts_as_zero_not_an_error():
    db = _db(["CREATE TABLE t (ftype TEXT)", "INSERT INTO t VALUES ('x')"])
    out = distinct_counts(db, ttl=0, specs={"a": ("nope", "c", None), "b": ("t", "ftype", "nodate"), "c": ("t", "ftype", None)})
    assert out == {"a": 0, "b": 0, "c": 1}


def test_stats_have_no_typed_numbers():
    src = Path(__file__).resolve().parents[1].joinpath("app/api/main.py").read_text()
    body = src[src.index("def get_stats"):src.index("# Static UI serving")]
    assert '"flag_types":        4' not in body
    assert "distinct_counts(db)" in body
    assert 'distinct.get("companies_monitored"' in body
