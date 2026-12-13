"""Fetch only safe weights, tokenizers and configs, pinned after first discovery."""

import hashlib
import json
import shutil
import urllib.request
from pathlib import Path


def download():
    lock = Path("models.json")
    revisions = json.loads(lock.read_text()) if lock.exists() else {}
    for repo in (
        "sentence-transformers/all-MiniLM-L6-v2",
        "cross-encoder/ms-marco-MiniLM-L-6-v2",
    ):
        path = Path(".cache/models") / repo
        rev = revisions.get(repo, "main")
        with urllib.request.urlopen(
            f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true",
            timeout=30,
        ) as f:
            info = json.load(f)
        rev = revisions[repo] = info["sha"]
        for entry in info["siblings"]:
            name = entry["rfilename"]
            if name not in {
                "model.safetensors",
                "modules.json",
                "tokenizer.json",
                "tokenizer_config.json",
                "config.json",
                "special_tokens_map.json",
                "sentence_bert_config.json",
                "config_sentence_transformers.json",
                "vocab.txt",
                "1_Pooling/config.json",
            }:
                continue
            dst = path / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() or dst.stat().st_size != entry["size"]:
                print(repo, name, flush=True)
                with (
                    urllib.request.urlopen(
                        f"https://huggingface.co/{repo}/resolve/{rev}/{name}",
                        timeout=120,
                    ) as src,
                    dst.open("wb") as out,
                ):
                    shutil.copyfileobj(src, out)
            if dst.stat().st_size != entry["size"] or (
                "lfs" in entry
                and hashlib.sha256(dst.read_bytes()).hexdigest()
                != entry["lfs"]["sha256"]
            ):
                raise ValueError(name)
        if not (path / "model.safetensors").exists():
            raise ValueError(repo)
    lock.write_text(json.dumps(revisions, indent=2))


if __name__ == "__main__":
    download()
