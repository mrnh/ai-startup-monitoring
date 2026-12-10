from startup_monitoring import db
from startup_monitoring.config import Band, CategoryRule, Rubric
from startup_monitoring.models import CATEGORIES, Fact

N = len(CATEGORIES)
from startup_monitoring.scoring import (
    CategoryScore, rank_companies, score_category, score_company,
)

RULE = CategoryRule(metric="headcount", bands=[Band(min=0, score=1), Band(min=50, score=7), Band(min=200, score=10)])


def _fact(value, state="reported"):
    kw = {"source_urls": ["https://x.com"]} if state == "reported" else {"rationale": "r", "confidence": "low"}
    return Fact(category="headcount_growth", key="headcount", value=value, state=state, **kw)


def test_score_uses_highest_band_at_or_below_value():
    assert score_category(RULE, _fact(30)).score == 1
    assert score_category(RULE, _fact(50)).score == 7
    assert score_category(RULE, _fact(5000)).score == 10
    assert score_category(RULE, _fact(-5)).score == 1


def test_estimated_state_is_kept():
    cs = score_category(RULE, _fact(80, "estimated"))
    assert (cs.score, cs.state) == (7, "estimated")


def test_missing_or_absent_fact_gives_missing_score():
    cs = score_category(RULE, Fact(category="headcount_growth", key="headcount", value=None, state="missing"))
    assert cs.score is None and cs.state == "missing"
    assert score_category(RULE, None).score is None


def test_non_numeric_value_is_missing():
    f = Fact(category="headcount_growth", key="headcount", value="many", state="reported",
             source_urls=["https://x.com"])
    assert score_category(RULE, f).score is None


def test_score_company_returns_one_entry_per_category():
    rubric = Rubric(version="t", categories={c: RULE for c in CATEGORIES})
    scores = score_company(rubric, [_fact(60)])
    assert [s.category for s in scores] == list(CATEGORIES)
    assert all(s.score == 7 for s in scores)


def _scores(known: int, value: int = 5):
    return [CategoryScore(c, value if i < known else None, "reported" if i < known else "missing")
            for i, c in enumerate(CATEGORIES)]


def test_rescaled_total_full_and_half_coverage():
    rows = rank_companies({"a": _scores(N), "b": _scores(N // 2)}, {"a": "A", "b": "B"}, 3)
    by = {r.slug: r for r in rows}
    assert by["a"].rescaled_total == 5.0 * N and by["a"].coverage == 1.0
    assert by["b"].rescaled_total == 5.0 * N and by["b"].coverage == 0.5 and by["b"].total == 5 * (N // 2)


def test_below_min_categories_is_unranked():
    rows = rank_companies({"a": _scores(3)}, {"a": "A"}, 4)
    assert rows[0].ranked is False and rows[0].rank is None


def test_zero_known_categories_does_not_crash():
    rows = rank_companies({"a": _scores(0)}, {"a": "A"}, 4)
    assert rows[0].ranked is False and rows[0].rescaled_total is None and rows[0].coverage == 0.0


def test_ties_share_a_rank_are_listed_by_name_and_unranked_last():
    rows = rank_companies(
        {"z": _scores(N), "m": _scores(N), "u": _scores(2), "h": _scores(N, 9)},
        {"z": "Zed", "m": "Mu", "u": "Un", "h": "Hi"}, 4)
    assert [r.slug for r in rows] == ["h", "m", "z", "u"]
    assert [r.rank for r in rows] == [1, 2, 2, None]  # competition ranking: 1, 2, 2, (4)


def test_save_scores_and_ranking_roundtrip(tmp_path):
    conn = db.connect(tmp_path / "t.db")
    db.init_schema(conn)
    rid = db.start_run(conn, "v")
    db.save_scores(conn, rid, "a", _scores(N))
    rows = rank_companies({"a": _scores(N)}, {"a": "A"}, 4)
    db.save_ranking(conn, rid, rows)
    assert conn.execute("SELECT COUNT(*) FROM score").fetchone()[0] == N
    r = conn.execute("SELECT rank, ranked, rescaled_total FROM ranking").fetchone()
    assert (r["rank"], r["ranked"], r["rescaled_total"]) == (1, 1, 5.0 * N)
