"""Install only hash-pinned model files. Reuse complete local snapshots offline."""

import hashlib
import shutil
import time
import urllib.request
from uuid import uuid4

from src.config import ROOT, read


def matches(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def fetch(url, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + "." + uuid4().hex + ".part")
    for attempt in range(3):
        try:
            with (
                urllib.request.urlopen(url, timeout=120) as src,
                partial.open("wb") as dst,
            ):
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if not matches(partial, expected):
                raise ValueError("Model checksum mismatch")
            partial.replace(target)
            return
        except (OSError, ValueError):
            if attempt == 2:
                raise RuntimeError(
                    f"Could not download or verify {target.name} from Hugging Face"
                ) from None
            time.sleep(2**attempt)
        finally:
            partial.unlink(missing_ok=True)


def download(notify=print):
    manifest = read(ROOT / "model_files.json")
    for repo, revision in read(ROOT / "models.json").items():
        for name, expected in manifest[repo].items():
            path = ROOT / ".cache/models" / repo / name
            if not matches(path, expected):
                notify(f"Downloading {repo.split('/')[-1]} / {name}")
                fetch(
                    f"https://huggingface.co/{repo}/resolve/{revision}/{name}",
                    path,
                    expected,
                )


if __name__ == "__main__":
    download()
