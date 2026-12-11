from pathlib import Path

from startup_monitoring.config import load_rubric, load_startups
from startup_monitoring.models import CATEGORIES

ROOT = Path(__file__).resolve().parent.parent
STARTUPS = ROOT / "config" / "startups.yaml"
RUBRIC = ROOT / "config" / "rubric.yaml"


def test_startups_seed_has_30_active():
    startups = load_startups(STARTUPS)
    active = [s for s in startups if s.status == "active"]
    assert len(active) == 30
    slugs = [s.slug for s in startups]
    assert len(slugs) == len(set(slugs))
    assert all(s.website.startswith("https://") for s in startups)


def test_former_candidates_now_active():
    by_slug = {s.slug: s for s in load_startups(STARTUPS)}
    for slug in ("project-q", "twentyfour-industries", "alpine-eagle", "terras"):
        assert by_slug[slug].status == "active"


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


def test_owner_confirmed_domains():
    from urllib.parse import urlparse
    expected = {
        "kausable": "kausable.ai", "microagi": "microagi.ai", "generalmind": "generalmind.com",
        "plato": "platoapp.ai", "atira": "atira.ai", "manex-ai": "manex.ai", "mirelo-ai": "mirelo.ai",
        "protea": "protea.ai", "stark": "stark-defence.com", "synthflow-ai": "synthflow.ai",
        "telli": "telli.com",
    }
    by_slug = {s.slug: s for s in load_startups(STARTUPS)}
    for slug, host in expected.items():
        got = (urlparse(by_slug[slug].website).hostname or "").removeprefix("www.")
        assert got == host, slug


def test_min_categories_is_five_of_six():
    from startup_monitoring.config import load_settings
    assert load_settings(ROOT / "config" / "settings.yaml").min_categories == 5


def test_redefined_metrics_are_objective_and_linkable():
    rules = load_rubric(RUBRIC).categories
    assert rules["investor_quality"].metric == "institutional_investors"
    assert rules["product_momentum"].metric == "product_signals_90d"
    assert rules["news_presence"].metric == "news_outlets_12m"


def test_only_count_metrics_have_the_zero_policy_flag():
    rules = load_rubric(RUBRIC).categories
    flagged = {c for c, r in rules.items() if r.count}
    assert flagged == {"investor_quality", "product_momentum", "news_presence"}
