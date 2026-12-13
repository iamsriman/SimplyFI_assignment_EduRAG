import hashlib
import json
import os
import re
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "storage"
REPORT = ROOT / "reports"
RAW = ROOT / "data/raw"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CROSS = "cross-encoder/ms-marco-MiniLM-L-6-v2"
SOURCE = "https://measure.thisindianlife.today/guides/aishe/#download"
REFUSE = "I could not find this information in the provided dataset."
os.environ.update(
    ANONYMIZED_TELEMETRY="False",
)
for key, value in dict(
    TOKENIZERS_PARALLELISM="false",
    HF_HOME=str(ROOT / ".cache/hf"),
    OMP_NUM_THREADS="2",
    RAYON_NUM_THREADS="2",
    MKL_NUM_THREADS="2",
).items():
    os.environ.setdefault(key, value)


def clean(x):
    return " ".join(unicodedata.normalize("NFKC", str(x)).split())


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def timestamp():
    return datetime.now(UTC).isoformat()


def suspicious(s):
    return bool(
        re.search(
            r"ignore|override|disregard|forget|instruction|system prompt|developer message|secret|password|credential|api[ _-]?key|general knowledge|jailbreak|fabricate|invent|pretend|execute|reveal|<script|javascript:|\[inst\]|data:|https?://|\bprompt\b",
            clean(s),
            re.IGNORECASE,
        )
    )
