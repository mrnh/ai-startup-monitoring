from pathlib import Path

import yaml

WF = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def load(name):
    text = (WF / name).read_text()
    data = yaml.safe_load(text)
    triggers = data.get("on", data.get(True))  # YAML 1.1 parses the key `on` as True
    return text, data, triggers


def test_no_pull_request_target_anywhere():
    for f in WF.glob("*.yml"):
        assert "pull_request_target" not in f.read_text()


def test_weekly_triggers_are_only_schedule_and_manual_dispatch():
    """The schedule may be paused (commented out), but nothing else may ever start the agent."""
    _, _, triggers = load("weekly.yml")
    assert "workflow_dispatch" in triggers
    assert set(triggers) <= {"schedule", "workflow_dispatch"}


def test_ci_has_no_secrets_and_read_only_permissions():
    text, data, _ = load("ci.yml")
    assert "secrets." not in text
    assert data["permissions"] == {"contents": "read"}


def test_weekly_guardrails():
    text, data, _ = load("weekly.yml")
    assert "concurrency" in data
    research = data["jobs"]["research"]
    assert research["timeout-minutes"] <= 60
    assert research["environment"] == "production"
    assert text.count("secrets.") == 1  # only the API key, only in the research job
    assert "secrets.ANTHROPIC_API_KEY" in yaml.dump(research)


def test_database_is_persisted_by_force_push_to_data_branch():
    text, data, _ = load("weekly.yml")
    assert "--force" in text and "HEAD:data" in text
    assert "persist" in data["jobs"] and "research" in data["jobs"]["persist"]["needs"]


def test_deploy_only_on_success_and_persist_even_after_failure():
    _, data, _ = load("weekly.yml")
    assert "if" not in data["jobs"]["deploy"]
    assert "always()" in data["jobs"]["persist"]["if"]


def test_weekly_dispatch_has_optional_run_cap_input_passed_via_env():
    text, _, triggers = load("weekly.yml")
    assert "run_cap_eur" in triggers["workflow_dispatch"]["inputs"]
    assert "${{ inputs.run_cap_eur }}" in text
    assert "run: uv run python -m startup_monitoring run --db work/startups.db ${{" not in text  # no inline injection


def test_weekly_builds_web_app_and_publishes_it_with_data_json():
    text = (WF / "weekly.yml").read_text()
    assert "npm run build" in text and "--web web/dist" in text


def test_web_ci_job_has_no_secrets():
    text = (WF / "ci.yml").read_text()
    assert "npm test" in text and "secrets." not in text


def test_site_workflow_has_no_secrets_no_agent_and_safe_triggers():
    text, _, triggers = load("site.yml")
    assert set(triggers) == {"workflow_dispatch", "push"}
    assert triggers["push"]["branches"] == ["main"]
    assert "secrets." not in text and "environment: production" not in text
    assert "startup_monitoring run" not in text and "ANTHROPIC" not in text


# Minimum major versions whose action.yml declares `runs.using: node24` (checked 2026-12-09 against the
# tags in each action's repository); older majors still run on the deprecated Node 20.
MIN_NODE24 = {
    "actions/checkout": 5, "actions/setup-node": 5, "astral-sh/setup-uv": 7,
    "actions/upload-artifact": 6, "actions/download-artifact": 7,
    "actions/upload-pages-artifact": 5, "actions/deploy-pages": 5,
}


def test_actions_use_node24_versions():
    import re
    for path in WF.glob("*.yml"):
        for name, major in re.findall(r"uses:\s*([\w./-]+)@v(\d+)", path.read_text()):
            assert name in MIN_NODE24, f"{path.name}: unknown action {name}, add it to MIN_NODE24"
            assert int(major) >= MIN_NODE24[name], f"{path.name}: {name}@v{major} still runs on Node 20"
