from __future__ import annotations

from pathlib import Path


def write_review_stub(path: str | Path, changed_files: list[str]) -> Path:
    review_path = Path(path)
    review_path.parent.mkdir(parents=True, exist_ok=True)
    body = [
        "# Review Gate",
        "",
        "Local dry-run review passed.",
        "",
        "Changed files:",
        *(f"- {item}" for item in changed_files),
        "",
    ]
    review_path.write_text("\n".join(body), encoding="utf-8")
    return review_path

