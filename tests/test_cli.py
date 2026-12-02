from pathlib import Path

import pytest

from startup_monitoring.cli import main
from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact

ROOT = Path(__file__).resolve().parent.parent
CONFIG = str(ROOT / "config")
KEY = "sk-test-secret"


class AllGood:
    def __init__(self, rubric):
        self.rubric = rubric

    def research(self, startup, guard):
        facts = [Fact(category=c, key=self.rubric.categories[c].metric, value=5.0, state="reported",
                      source_urls=[f"{startup.website}/s"]) for c in CATEGORIES]
        return CompanyFacts(slug=startup.slug, website_resolved=startup.website, facts=facts)


def factory(api_key, settings, rubric):
    return AllGood(rubric)


def test_run_without_api_key_exits_2_with_clear_message(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    code = main(["run", "--db", str(tmp_path / "x.db"), "--config-dir", CONFIG], client_factory=factory)
    assert code == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_run_creates_missing_db_then_build_writes_site_without_leaking_key(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    db_path = tmp_path / "new" / "startups.db"
    assert main(["run", "--db", str(db_path), "--config-dir", CONFIG], client_factory=factory) == 0
    assert db_path.exists()
    out = tmp_path / "site"
    assert main(["build", "--db", str(db_path), "--out", str(out)]) == 0
    assert (out / "index.html").exists()
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    assert KEY not in (out / "index.html").read_text()


def test_run_where_every_company_fails_exits_1(tmp_path, monkeypatch):
    from startup_monitoring.research import ResearchError

    class AllFail:
        def research(self, startup, guard):
            raise ResearchError("no")

    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    code = main(["run", "--db", str(tmp_path / "x.db"), "--config-dir", CONFIG],
                client_factory=lambda k, s, r: AllFail())
    assert code == 1


def test_run_cap_option_overrides_settings(tmp_path, monkeypatch):
    seen = {}

    def spy_factory(api_key, settings, rubric):
        seen["cap"] = settings.run_cap_eur
        return AllGood(rubric)

    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    assert main(["run", "--db", str(tmp_path / "x.db"), "--config-dir", CONFIG, "--run-cap-eur", "1.5"],
                client_factory=spy_factory) == 0
    assert seen["cap"] == 1.5
