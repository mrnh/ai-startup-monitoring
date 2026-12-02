"""Research agent: Claude + web search -> schema-validated CompanyFacts."""

import json
from typing import Any, Protocol

import anthropic
from pydantic import ValidationError

from startup_monitoring.budget import BudgetGuard
from startup_monitoring.config import Rubric, Settings, Startup
from startup_monitoring.models import CATEGORIES, CompanyFacts

MAX_CONTINUATIONS = 5


class ResearchError(Exception):
    pass


class ResearchClient(Protocol):
    def research(self, startup: Startup, guard: BudgetGuard) -> CompanyFacts: ...


def parse_company_facts(raw: str, slug: str) -> CompanyFacts:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ResearchError("no JSON object in model output")
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError as e:
        raise ResearchError(f"invalid JSON: {e.msg}") from None
    if not isinstance(data, dict):
        raise ResearchError("model output is not a JSON object")
    data["slug"] = slug
    try:
        return CompanyFacts.model_validate(data)
    except ValidationError as e:
        details = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()[:5])
        raise ResearchError(f"schema validation failed: {details}") from None


class ClaudeResearchClient:
    def __init__(self, settings: Settings, api_key: str, rubric: Rubric, sdk_client: Any | None = None):
        self._settings = settings
        self._api_key = api_key
        self._system = self._build_system_prompt(rubric)
        self._sdk = sdk_client or anthropic.Anthropic(api_key=api_key)

    @staticmethod
    def _build_system_prompt(rubric: Rubric) -> str:
        metrics = "\n".join(
            f'- category "{c}": key "{rubric.categories[c].metric}" - {rubric.categories[c].description}'
            for c in CATEGORIES
        )
        return (
            "You research one startup using web search and report facts as JSON. "
            "Reply with ONLY a JSON object: "
            '{"website_resolved": "<official website URL you identified>", "facts": [ ... ]}.\n'
            "Each fact: {category, key, value (number or null), unit, state, source_urls, confidence, rationale}.\n"
            f"Report exactly one fact per metric:\n{metrics}\n"
            'state is "reported" (found in a source: source_urls must hold >=1 URL), '
            '"estimated" (educated guess: give rationale with method and inputs, plus confidence '
            'low|medium|high), or "missing" (no reliable basis: value null). '
            "Never present a guess as reported. Make sure you research the company at the given website, "
            "not another company with a similar name."
        )

    def _redact(self, text: str) -> str:
        return text.replace(self._api_key, "***") if self._api_key else text

    def _call(self, messages: list[dict], slug: str, guard: BudgetGuard) -> str:
        msgs = list(messages)
        parts: list[str] = []
        for _ in range(MAX_CONTINUATIONS):
            try:
                r = self._sdk.messages.create(
                    model=self._settings.research_model,
                    max_tokens=8000,
                    system=self._system,
                    tools=[{"type": "web_search_20250305", "name": "web_search",
                            "max_uses": self._settings.max_searches_per_company}],
                    messages=msgs,
                )
            except Exception as e:  # never leak the key through SDK error text
                raise ResearchError(self._redact(f"{type(e).__name__}: {e}")) from None
            tool_use = getattr(r.usage, "server_tool_use", None)
            searches = getattr(tool_use, "web_search_requests", 0) or 0
            guard.record(slug, r.usage.input_tokens, r.usage.output_tokens, searches)
            if r.stop_reason == "refusal":
                raise ResearchError("model refused the request")
            parts.extend(b.text for b in r.content if getattr(b, "type", "") == "text")
            if r.stop_reason == "pause_turn":
                msgs = msgs + [{"role": "assistant", "content": r.content}]
                continue
            return "".join(parts)
        raise ResearchError("too many pause_turn continuations")

    def research(self, startup: Startup, guard: BudgetGuard) -> CompanyFacts:
        messages: list[dict] = [{
            "role": "user",
            "content": f"Research this startup: {startup.name} (website {startup.website}, "
                       f"HQ {startup.hq}, sector {startup.sector_label}).",
        }]
        last: ResearchError | None = None
        for _ in range(2):
            text = self._call(messages, startup.slug, guard)
            try:
                return parse_company_facts(text, startup.slug)
            except ResearchError as e:
                last = e
                messages = messages + [
                    {"role": "assistant", "content": text or "(empty)"},
                    {"role": "user", "content": f"Your previous answer was invalid ({e}). "
                                                "Reply with ONLY the corrected JSON object."},
                ]
        raise ResearchError(f"{startup.slug}: invalid output after retry: {last}")
