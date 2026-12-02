from pathlib import Path

from startup_monitoring.config import load_rubric, load_startups
from startup_monitoring.models import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent
STARTUPS = ROOT / "config" / "startups.yaml"
RUBRIC = ROOT / "config" / "rubric.yaml"


def test_startups_seed_has_27_active():
    startups = load_startups(STARTUPS)
    active = [s for s in startups if s.status == "active"]
    assert len(active) == 27
    slugs = [s.slug for s in startups]
    assert len(slugs) == len(set(slugs))
    assert all(s.website.startswith("https://") for s in startups)


def test_candidates_flagged():
    by_slug = {s.slug: s for s in load_startups(STARTUPS)}
    for slug in ("project-q", "twentyfour-industries", "alpine-eagle"):
        assert by_slug[slug].status == "candidate"


def test_rubric_covers_all_categories():
    rubric = load_rubric(RUBRIC)
    assert set(rubric.categories) == set(CATEGORIES)
    for rule in rubric.categories.values():
        mins = [b.min for b in rule.bands]
        assert mins == sorted(mins)


def test_seed_has_no_dealroom_data():
    text = STARTUPS.read_text().lower()
    for word in ("dealroom", "valuation", "signal"):
        assert word not in text
