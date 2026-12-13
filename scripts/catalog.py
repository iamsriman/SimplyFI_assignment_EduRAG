"""List relevant model IDs only. Do not persist authentication data or response bodies."""

import json
import urllib.error as err
import urllib.request as net
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import dotenv_values


def discover(name):
    values = dotenv_values(".env", interpolate=False)
    key = values.get(name.upper() + "_API_KEY")
    if not key:
        return {"status": "Missing key"}
    headers = (
        {"x-goog-api-key": key}
        if name == "Gemini"
        else {"Authorization": "Bearer " + key}
    )
    url = {
        "Groq": "https://api.groq.com/openai/v1/models",
        "OpenRouter": "https://openrouter.ai/api/v1/models",
        "Gemini": "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
    }[name]
    try:
        headers["User-Agent"] = "EduRAG/1.0 (Python httpx)"
        with net.urlopen(net.Request(url, headers=headers), timeout=15) as f:
            data = json.load(f)
        if name == "Gemini":
            ids = [
                m["name"][7:]
                for m in data["models"]
                if "generateContent" in m.get("supportedGenerationMethods", [])
                and "flash" in m["name"]
            ]
        elif name == "Groq":
            ids = [
                m["id"]
                for m in data["data"]
                if m["active"] and ("llama" in m["id"] or "gpt-oss" in m["id"])
            ]
        else:
            ids = [
                m["id"]
                for m in data["data"]
                if m["id"] == "nvidia/nemotron-3.5-lightning:free"
                and all(float(m["pricing"][p]) == 0 for p in ["prompt", "completion"])
            ]
        return {"status": "HTTP 200", "models": ids}
    except err.HTTPError as e:
        return {"status": f"HTTP {e.code}"}
    except Exception as e:
        return {"status": type(e).__name__}


if __name__ == "__main__":
    names = ["Groq", "OpenRouter", "Gemini"]
    with ThreadPoolExecutor(3) as pool:
        result = dict(zip(names, pool.map(discover, names)))
    print(result)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/catalog.json").write_text(json.dumps(result, indent=2))
