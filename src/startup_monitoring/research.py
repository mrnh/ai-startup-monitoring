"""Research agent: Claude + web search -> schema-validated CompanyFacts."""

import json
from typing import Any, Protocol

import anthropic
from pydantic import ValidationError

from startup_monitoring.budget import BudgetGuard
from startup_monitoring.config import Rubric, Settings, Startup
from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact

MAX_CONTINUATIONS = 5


class ResearchError(Exception):
    pass


class ResearchClient(Protocol):
    def research(self, startup: Startup, guard: BudgetGuard) -> CompanyFacts: ...


def _norm(url: str) -> str:
    return url.rstrip("/")


def collect_retrieved_urls(content: list) -> set[str]:
    """URLs the web search tool actually returned (results and citations) in one response."""
    urls: set[str] = set()
    for block in content:
        results = getattr(block, "content", None)
        if getattr(block, "type", "") == "web_search_tool_result" and isinstance(results, list):
            urls.update(getattr(x, "url", "") for x in results)
        for cite in getattr(block, "citations", None) or []:
            urls.add(getattr(cite, "url", ""))
    urls.discard("")
    return {_norm(u) for u in urls}


def ground_facts(cf: CompanyFacts, retrieved: set[str]) -> CompanyFacts:
    """A `reported` fact must cite at least one URL the search tool really returned; otherwise it is
    downgraded to a low-confidence estimate (never shown as a sourced fact)."""
    facts = []
    for f in cf.facts:
        if f.state == "reported" and not any(_norm(u) in retrieved for u in f.source_urls):
            f = f.model_copy(update={
                "state": "estimated", "confidence": "low",
                "rationale": "downgraded: cited sources were not among the retrieved search results"})
        facts.append(f)
    return cf.model_copy(update={"facts": facts, "retrieved_urls": sorted(retrieved)})


def restrict_to_rubric(cf: CompanyFacts, rubric: Rubric) -> CompanyFacts:
    """Keep only facts for a metric the rubric knows (matching category and key); the first one per metric wins."""
    allowed = {(c, rubric.categories[c].metric) for c in CATEGORIES}
    seen: set[tuple[str, str]] = set()
    facts = []
    for f in cf.facts:
        k = (f.category, f.key)
        if k in allowed and k not in seen:
            seen.add(k)
            facts.append(f)
    return cf.model_copy(update={"facts": facts})


def apply_zero_policy(cf: CompanyFacts, rubric: Rubric) -> CompanyFacts:
    """Count metrics: 'searched but found nothing' is an estimated 0 (low confidence), not a gap."""
    facts = list(cf.facts)
    index = {f.key: i for i, f in enumerate(facts)}
    for category, rule in rubric.categories.items():
        if not rule.count:
            continue
        zero = Fact(category=category, key=rule.metric, value=0, state="estimated", confidence="low",
                    rationale="searched; no linkable evidence found (absence of evidence, not proof of absence)")
        i = index.get(rule.metric)
        if i is None:
            facts.append(zero)
        elif facts[i].state == "missing":
            facts[i] = zero
    return cf.model_copy(update={"facts": facts})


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
        self._rubric = rubric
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
            '{"website_resolved": "<official website URL you identified>", '
            '"description": "<1-3 sentences on what the company does and offers, only as stated by its own site '
            'or your search results; no valuation or speculation>", "facts": [ ... ]}.\n'
            "Each fact: {category, key, value (number or null), unit, state, source_urls, confidence, rationale}.\n"
            f"Report exactly one fact per metric:\n{metrics}\n"
            'state is "reported" (found in a source: source_urls must hold >=1 URL), '
            '"estimated" (educated guess: give rationale with method and inputs, plus confidence '
            'low|medium|high), or "missing" (no reliable basis: value null). '
            "Never present a guess as reported. Cite the company's own website for at least one fact. "
            "Make sure you research the company at the given website, "
            "not another company with a similar name."
        )

    def _redact(self, text: str) -> str:
        return text.replace(self._api_key, "***") if self._api_key else text

    def _call(self, messages: list[dict], slug: str, guard: BudgetGuard,
              retrieved: set[str]) -> str:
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
            retrieved |= collect_retrieved_urls(r.content)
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
                       f"HQ {startup.hq}, sector {startup.sector_label}). "
                       f"Start with a web search for the company's own website "
                       f"({startup.website}) before researching anything else, and cite pages from it.",
        }]
        last: ResearchError | None = None
        retrieved: set[str] = set()
        for _ in range(2):
            text = self._call(messages, startup.slug, guard, retrieved)
            try:
                cf = restrict_to_rubric(parse_company_facts(text, startup.slug), self._rubric)
                return apply_zero_policy(ground_facts(cf, retrieved), self._rubric)
            except ResearchError as e:
                last = e
                messages = messages + [
                    {"role": "assistant", "content": text or "(empty)"},
                    {"role": "user", "content": f"Your previous answer was invalid ({e}). "
                                                "Reply with ONLY the corrected JSON object."},
                ]
        raise ResearchError(f"{startup.slug}: invalid output after retry: {last}")
