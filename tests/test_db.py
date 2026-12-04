from startup_monitoring import db
from startup_monitoring.config import Startup
from startup_monitoring.models import Fact

S = Startup(slug="x", name="X", website="https://x.com", hq="Berlin", sector_label="AI")


def _conn(tmp_path):
    conn = db.connect(tmp_path / "t.db")
    db.init_schema(conn)
    return conn


def test_init_schema_is_idempotent(tmp_path):
    conn = _conn(tmp_path)
    db.init_schema(conn)


def test_two_runs_are_both_retained(tmp_path):
    conn = _conn(tmp_path)
    for _ in range(2):
        rid = db.start_run(conn, "v1")
        db.finish_run(conn, rid, "ok", 1.0, 10, 2)
    assert conn.execute("SELECT COUNT(*) FROM run").fetchone()[0] == 2


def test_latest_run_id_none_on_empty(tmp_path):
    assert db.latest_run_id(_conn(tmp_path)) is None


def test_saved_fact_is_unverified_by_default(tmp_path):
    conn = _conn(tmp_path)
    db.save_startups(conn, [S])
    rid = db.start_run(conn, "v1")
    db.save_facts(conn, rid, "x", [Fact(category="headcount_growth", key="headcount", value=3.0,
                                        state="reported", source_urls=["https://x.com"])])
    db.save_company_status(conn, rid, "x", "ok", None)
    assert conn.execute("SELECT verification_status FROM fact").fetchone()[0] == "unverified"
    assert db.latest_run_id(conn) == rid


def test_description_saved_per_run_and_latest_one_wins(tmp_path):
    conn = _conn(tmp_path)
    db.save_description(conn, 1, "a", "Old text.")
    db.save_description(conn, 2, "a", "New text.")
    db.save_description(conn, 2, "b", None)  # nothing to store
    assert db.latest_descriptions(conn, 2) == {"a": "New text."}
    assert db.latest_descriptions(conn, 1) == {"a": "Old text."}
