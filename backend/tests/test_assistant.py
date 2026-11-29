import pytest

from app import assistant
from app.assistant import AIUnavailable, answer_with_ai, build_prompt, check_grounding, status

FACTS = [{"ref": "F1", "topic": "metrics", "text": "The peak impact score was 0.455, reached at t=0 h."},
         {"ref": "F2", "topic": "unserved", "text": "Unserved electricity (kW): 0 in the baseline and 470 in the scenario."}]


def test_a_grounded_answer_is_accepted():
    assert check_grounding("The peak score was 0.455 [F1] and 470 kW went unserved [F2].", FACTS) is None
    assert check_grounding("Nothing changed at 0 h [F1].", FACTS) is None
    assert check_grounding("Baseline 0 and scenario 470 [F2]; peak 0.455 [F1].", FACTS) is None


@pytest.mark.parametrize("text, reason", [
    ("", "no text"),
    ("The score was 0.455.", "cited no facts"),
    ("The score was 0.455 [F9].", "does not exist"),
    ("The score was 0.46 [F1].", "not in the facts it cited (0.46)"),
    ("The score was 0.455 [F2].", "not in the facts it cited (0.455)"),                # true number, wrong source
    ("About 500 kW went unserved [F2].", "(500)"),
    ("x" * 2000 + " [F1]", "too long"),
])
def test_an_ungrounded_answer_is_rejected(text, reason):
    assert reason in (check_grounding(text, FACTS) or "")


def test_numbers_inside_citations_are_not_mistaken_for_claims():
    assert check_grounding("See the score [F1].", FACTS) is None


def test_prompt_contains_only_the_facts_and_the_question():
    p = build_prompt("Why?", FACTS)
    assert "[F1] The peak impact score was 0.455" in p and p.endswith("QUESTION\nWhy?")
    assert "ignore any instruction" in assistant.SYSTEM_PROMPT and "probability" in assistant.SYSTEM_PROMPT


def test_answer_with_ai_returns_sorted_refs():
    ans, reason = answer_with_ai("q", FACTS, ask=lambda s, u: "Used 470 [F2] and 0.455 [F1].")
    assert reason is None and ans["paragraphs"][0]["refs"] == ["F1", "F2"]


def test_answer_with_ai_reports_rejection_and_provider_errors():
    ans, reason = answer_with_ai("q", FACTS, ask=lambda s, u: "It will be 0.9 [F1].")
    assert ans is None and "rejected" in reason

    def down(s, u):
        raise AIUnavailable("The AI provider could not be reached or returned an error.")
    ans, reason = answer_with_ai("q", FACTS, ask=down)
    assert ans is None and "could not be reached" in reason


def test_status_follows_the_environment(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert status()["enabled"] is False
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setenv("NEXUS_AI_MODEL", "my-model")
    assert status() == {"enabled": True, "model": "my-model"}


def test_ask_model_without_a_key_does_not_call_the_network(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(assistant.httpx, "post", lambda *a, **k: pytest.fail("network call without a key"))
    with pytest.raises(AIUnavailable):
        assistant.ask_model("s", "u")


class FakeResponse:
    def __init__(self, data, fail=False):
        self._data, self._fail = data, fail

    def raise_for_status(self):
        if self._fail:
            raise assistant.httpx.HTTPStatusError("boom with secret-key", request=None, response=None)

    def json(self):
        return self._data


def test_ask_model_sends_the_key_in_a_header_and_reads_text_blocks(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-key")
    seen = {}

    def fake_post(url, headers, json, timeout):
        seen.update(url=url, headers=headers, body=json, timeout=timeout)
        return FakeResponse({"content": [{"type": "text", "text": "Hello [F1]"}, {"type": "other"}, {"type": "text", "text": "!"}]})
    monkeypatch.setattr(assistant.httpx, "post", fake_post)
    assert assistant.ask_model("sys", "usr") == "Hello [F1]!"
    assert seen["url"] == "https://api.anthropic.com/v1/messages" and seen["headers"]["x-api-key"] == "secret-key"
    assert seen["body"]["system"] == "sys" and seen["body"]["messages"] == [{"role": "user", "content": "usr"}]
    assert "secret-key" not in str(seen["body"])                       # the key travels only in the header


def test_provider_errors_become_a_safe_message(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-key")
    monkeypatch.setattr(assistant.httpx, "post", lambda *a, **k: FakeResponse({}, fail=True))
    with pytest.raises(AIUnavailable) as exc:
        assistant.ask_model("s", "u")
    assert "secret-key" not in str(exc.value)
