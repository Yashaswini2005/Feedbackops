"""Prepare a new source-only folder for a standalone FeedbackOps GitHub repo."""
import argparse
from pathlib import Path
import shutil
from backend.config import ROOT


def export(destination, root=ROOT):
    root, destination = Path(root).resolve(), Path(destination).resolve()
    if destination == root or root in destination.parents:
        raise ValueError("Choose a new folder outside the running FeedbackOps folder.")
    if destination.exists():
        raise ValueError("Destination already exists. Choose a new directory; files are never overwritten.")
    files = []
    for name in ("app.py", "README.md", "MLOPS_TEACHER_GUIDE.md", "MLOPS_Professor_Demo_Guide.docx", ".gitignore", "requirements.txt", "requirements-genai.txt", ".streamlit/config.toml"):
        if (root/name).is_file(): files.append(root/name)
    for directory in ("backend", "ui", "training", "scripts", "tests"):
        files += list((root/directory).rglob("*.py"))
    files += list((root/"docs").glob("*.md"))
    files += list((root/".github"/"workflows").glob("*.yml"))
    files += [root/"data"/"feedbackops_750_synthetic.csv", root/"data"/"prompt_regression_cases.json"]
    files += list((root/"data"/"demo").glob("*.csv"))
    files += list((root/"data"/"policies").glob("*.md"))
    files += list((root/"static"/"fonts").glob("*.woff2"))
    if (root/"static"/"fonts"/"LICENSE.txt").is_file():
        files.append(root/"static"/"fonts"/"LICENSE.txt")
    files += list((root/"prompts").glob("*.txt"))
    files += list((root/"reports").glob("phase*_verification.md"))
    for name in ("evaluation.json", "prompt_regression.json", "mlops_extension_verification.md", "model_comparison.json"):
        if (root/"reports"/name).is_file(): files.append(root/"reports"/name)
    destination.mkdir(parents=True)
    for source in files:
        if source.is_symlink() or not source.is_file() or "__pycache__" in source.parts:
            continue
        target = destination/source.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=ROOT.parent/"FeedbackOps_GitHub")
    args = parser.parse_args()
    try:
        print(f"Prepared source folder: {export(args.destination)}\nNo Git repository, account or remote was created. Review the files before publishing.")
    except ValueError as error:
        raise SystemExit(str(error))
