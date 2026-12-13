"""Offline checks for the installed dependencies, raw data, index, encoders and citations."""

import sys
from importlib.metadata import version

from src.config import CROSS, REFUSE, REPORT, ROOT, read, save, timestamp
from src.generation.providers import DEFAULTS, LOCAL, configured, setting
from src.ingestion.loader import FILES
from src.rag_pipeline import ask
from src.retrieval.search import Search
from src.retrieval.store import model, raw_files


def check_packages():
    from packaging.requirements import Requirement

    versions = {}
    for requirement in (ROOT / "requirements.txt").read_text().splitlines():
        if not requirement or requirement.startswith(("#", "--")):
            continue
        spec = Requirement(requirement)
        if spec.marker and not spec.marker.evaluate():
            continue
        package = spec.name
        actual = version(package)
        if actual not in spec.specifier:
            raise RuntimeError(f"Version mismatch for {package}")
        versions[package] = actual
    return versions


def main():
    versions = check_packages()
    assert sys.version_info[:2] in ((3, 11), (3, 12))
    assert set(raw_files()) == set(FILES)
    search = Search()
    assert search.info["chunks"] == search.bm.corpus_size == search.col.count()
    assert model().get_sentence_embedding_dimension() == 384
    assert model(CROSS) is not None
    actual = ask(search, "How many colleges were in Kerala in 2021-22?", LOCAL)
    assert (
        actual["citations"][0]["id"] == "a1-6-53"
        and "1463 colleges" in actual["answer"]
    )
    assert ask(search, "Explain the weather in Goa", LOCAL)["answer"] == REFUSE
    providers = {
        name: dict(
            model=configured(name), configured=bool(setting(name.upper() + "_API_KEY"))
        )
        for name in DEFAULTS
    }
    result = dict(
        timestamp=timestamp(),
        python=sys.version.split()[0],
        packages=versions,
        models=read(ROOT / "models.json"),
        providers=providers,
        index=search.info["collection"],
        vectors=search.col.count(),
        status="PASS",
    )
    save(REPORT / "setup.json", result)
    print(result)


if __name__ == "__main__":
    main()
