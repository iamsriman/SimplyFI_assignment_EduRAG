import httpx
import pytest

from src.config import REFUSE
from src.generation import providers
from src.generation.guardrails import SYSTEM
from src.generation.providers import PIN, ProviderError, generate
from src.query_processor import process


@pytest.mark.parametrize("problem", ["wrong_id", "bad_json", "timeout", "no_content"])
def test_openrouter_fails_closed(monkeypatch, problem):
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")

    async def fake(url, headers, body, timeout):
        assert body["provider"]["allow_fallbacks"] is False
        assert body["model"] == PIN
        assert body["provider"]["max_price"] == dict(prompt=0, completion=0)
        if problem == "timeout":
            raise TimeoutError
        return httpx.Response(
            200,
            json={
                "model": PIN[:-5] if problem == "wrong_id" else PIN,
                "choices": [
                    {"message": {"content": None if problem == "no_content" else "bad"}}
                ],
            },
        )

    monkeypatch.setattr(providers, "request", fake)
    with pytest.raises(ProviderError):
        generate("OpenRouter", "any question", [])


def test_assignment_prompt():
    assert (
        f'Answer using only the retrieved context. If the context does not contain the answer, say: "{REFUSE}" Do not invent facts.'
        in SYSTEM
    )


def test_wrong_or_extra_entities():
    for q in (
        "Compare Punjab and Paris colleges in 2019-20",
        "What did teachers earn in Punjab in 2021-22?",
        "GER Punjab in 2021-20?",
    ):
        assert process(q, {"Punjab"}).message == REFUSE
