import sys

from src.retrieval.store import build, open_index

if __name__ == "__main__":
    info = build(
        force="--force" in sys.argv, progress=lambda p: print(f"{p:.1%}", flush=True)
    )
    print(
        info["collection"],
        info["totals"],
        open_index("aishe")[2].count(),
        info["seconds"],
    )
