"""Package only reviewable project artifacts. Refuse to include configured secret bytes."""

import hashlib
import re
import zipfile
from pathlib import Path

from dotenv import dotenv_values

from src.config import ROOT, read
from src.ingestion.loader import FILES


def pack():
    names = [
        ".env.example",
        ".gitignore",
        ".streamlit/config.toml",
        "app.py",
        "requirements.txt",
        "models.json",
        "model_files.json",
        "run_windows.bat",
        "README.md",
        "PROGRESS.md",
        "TEST_REPORT.md",
        "EVALUATION_REPORT.md",
        "ASSIGNMENT_CHECKLIST.md",
        "data/evaluation/questions.json",
        "data/evaluation/browser17.json",
        "data/evaluation/holdout.json",
        "data/evaluation/holdout_final.json",
        "data/evaluation/holdout_confirm.json",
        "data/evaluation/holdout_cloud.json",
        "data/evaluation/holdout_direction.json",
        "data/evaluation/comparatives.json",
        "reports/pytest.xml",
    ]
    names += ["data/raw/" + n for n in FILES]
    names += [
        "reports/" + n + ".json"
        for n in (
            "browser17_before",
            "comparison_before",
            "comparison_before_ui",
            "comparatives",
            "cloud_startup",
            "cloud_freeze",
            "direction_freeze",
            "holdout_cloud",
            "holdout_cloud_replay",
            "holdout_direction",
            "holdout_confirm_replay",
            "assessment_ui",
            "browser17",
            "holdout",
            "holdout_final",
            "holdout_replay",
            "holdout_final_replay",
            "holdout_confirm",
            "review_freeze",
            "review_final_freeze",
            "review_confirm_freeze",
            "streamlit_groq",
            "catalog",
            "development",
            "development_initial",
            "hosted",
            "ingestion",
            "local",
            "probes",
            "quarantine",
            "setup",
            "ui",
        )
    ]
    names += [
        "screenshots/" + r["view"] + ".png" for r in read(ROOT / "reports/ui.json")
    ]
    names += [f"screenshots/review-{case}.png" for case in (0, 15, 17)]
    names += [f"screenshots/assessment-{case}.png" for case in ("home", 1, 2, 3, 4)]
    for pattern in ["src/**/*.py", "scripts/*.py", "tests/*.py", "docs/*.md"]:
        names.extend(x.relative_to(ROOT).as_posix() for x in ROOT.glob(pattern))
    assert (
        len(set(names)) == len(names)
        and len([n for n in names if n.startswith("screenshots/")]) == 21
    )
    secrets = [
        value.encode()
        for key, value in dotenv_values(ROOT / ".env", interpolate=False).items()
        if key.endswith("_API_KEY") and value
    ]
    content = {}
    for name in sorted(names):
        path = ROOT / name
        if path.is_symlink() or path.resolve() != path or ".." in Path(name).parts:
            raise ValueError("Unsafe package entry")
        body = path.read_bytes()
        if name.endswith(".xml"):
            body = re.sub(rb' hostname="[^"]+"', b"", body)
        if any(secret in body for secret in secrets):
            raise ValueError("Package rejected by credential scan")
        content[name] = body
    dest = ROOT / "EduRAG_Submission.zip"
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, body in content.items():
            z.writestr("EduRAG/" + name, body)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name, body in content.items():
            assert z.read("EduRAG/" + name) == body
    print(
        "PASS",
        len(content),
        "entries",
        dest.stat().st_size,
        "bytes",
        hashlib.sha256(dest.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    pack()
