"""One bounded HTTP interface. Never log headers, keys or remote error bodies."""

import asyncio
import os
import re
import time

import httpx
from dotenv import dotenv_values

from src.config import ROOT

from .guardrails import SYSTEM, Reply, payload

PIN = "nvidia/nemotron-3.5-lightning:free"
DEFAULTS = {
    "Groq": "openai/gpt-oss-20b",
    "OpenRouter": PIN,
    "Gemini": "gemini-3.1-flash-lite",
}
LOCAL = "Local extractive"


class ProviderError(Exception):
    pass


def setting(key, default=""):
    return (
        os.getenv(key)
        or dotenv_values(ROOT / ".env", interpolate=False).get(key)
        or default
    )


def configured(provider):
    if provider == LOCAL:
        return "Verified records"
    name = setting(provider.upper() + "_MODEL", DEFAULTS[provider])
    if provider == "OpenRouter" and name != PIN:
        raise ProviderError("OpenRouter requires the exact free model ID.")
    if provider == "Groq" and name not in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
        raise ProviderError("Choose a verified Groq GPT-OSS model.")
    if provider == "Gemini" and name not in (
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
    ):
        raise ProviderError("Choose a supported Gemini Flash Lite model.")
    return name


async def request(url, headers, body, timeout):
    # Provider keep-alive bytes can reset a socket read timeout indefinitely.
    async with asyncio.timeout(timeout):
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            return await client.post(url, headers=headers, json=body)


def generate(
    provider, question, rows, temperature=0.0, tokens=2500, timeout=35, retries=1
):
    key = setting(provider.upper() + "_API_KEY")
    name = configured(provider)
    if not key or not key.isascii() or any(x.isspace() for x in key):
        raise ProviderError(f"Check {provider} key in .env")
    text = payload(question, rows)
    if len(text) > 10000:
        raise ProviderError("Context too large")
    headers = {"User-Agent": "EduRAG/1.0"}
    if provider == "Gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent"
        headers["x-goog-api-key"] = key
        body = dict(
            system_instruction={"parts": [{"text": SYSTEM}]},
            contents=[{"parts": [{"text": text}]}],
            generationConfig=dict(
                temperature=temperature,
                maxOutputTokens=tokens,
                responseMimeType="application/json",
            ),
        )
    else:
        url = (
            "https://api.groq.com/openai/v1/chat/completions"
            if provider == "Groq"
            else "https://openrouter.ai/api/v1/chat/completions"
        )
        headers["Authorization"] = "Bearer " + key
        body = dict(
            model=name,
            messages=[
                dict(role="system", content=SYSTEM),
                dict(role="user", content=text),
            ],
            temperature=temperature,
            max_tokens=tokens,
            response_format={"type": "json_object"},
        )
        if provider == "OpenRouter":
            body["provider"] = {
                "allow_fallbacks": False,
                "max_price": {"prompt": 0, "completion": 0},
            }
        else:
            body.update(reasoning_effort="low", reasoning_format="hidden")
    t = time.perf_counter()
    for attempt in range(min(retries, 2) + 1):
        try:
            response = asyncio.run(request(url, headers, body, timeout))
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderError("Provider timeout") from None
        except httpx.HTTPError:
            if attempt >= min(retries, 2):
                raise ProviderError("Network error or timeout") from None
        else:
            if response.status_code == 200:
                break
            if response.status_code not in (502, 503, 504) or attempt >= min(
                retries, 2
            ):
                reason = {
                    401: "authentication",
                    403: "access denied",
                    429: "rate limit",
                    402: "credits required",
                    404: "unavailable",
                    400: "request rejected",
                }
                raise ProviderError(
                    f"HTTP {response.status_code} · {reason.get(response.status_code, 'provider error')}"
                )
        time.sleep(2**attempt)
    try:
        data = response.json()
        actual = data["modelVersion"] if provider == "Gemini" else data["model"]
        if actual != name:
            raise ProviderError(
                "Returned model ID differs from requested model. Response withheld."
            )
        if provider == "Gemini":
            raw = data["candidates"][0]["content"]["parts"][-1]["text"]
            usage = data.get("usageMetadata", {}).get("totalTokenCount")
        else:
            raw = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {}).get("total_tokens")
        if isinstance(raw, str):
            raw = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw.strip())
        if not raw:
            raise ProviderError("No completion text returned")
        result = Reply.model_validate_json(raw)
        limits = {
            k: v
            for k, v in response.headers.items()
            if k.startswith("x-ratelimit-") and len(v) < 40
        }
        return result, dict(
            model=actual,
            tokens=usage,
            llm_ms=round((time.perf_counter() - t) * 1000, 1),
            limits=limits,
        )
    except (ValueError, IndexError, KeyError, TypeError):
        raise ProviderError("Invalid structured response") from None
