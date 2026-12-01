"""Local model history, validated activation and explicit archived-model rollback.

Only trusted local Joblib artifacts are supported. Stop Streamlit before mutation.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
import pickle
from pathlib import Path
import re
import shutil
from uuid import uuid4
import joblib
from backend.config import MODEL_PATH, REPORT_PATH, DATA_PATH


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def safe_version(version):
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,160}", version) or ".." in version:
        raise ValueError("Choose a model version listed in the local registry.")
    return version


def validate_pair(model_path, report_path, data_path=DATA_PATH, expected_indices=None):
    # Local trusted files only; a checksum is integrity checking, not a signature.
    artifact, report = joblib.load(model_path), read_json(report_path)
    if artifact["model_version"] != report["model_version"] or artifact["dataset_sha256"] != report["dataset_sha256"]:
        raise ValueError("Model and evaluation report do not match.")
    if report["dataset_sha256"] != digest(data_path):
        raise ValueError("Dataset checksum differs from the recorded benchmark.")
    indices = report["test_indices"]
    if not indices or len(indices) != len(set(indices)):
        raise ValueError("Invalid holdout indices.")
    if expected_indices is not None and indices != expected_indices:
        raise ValueError("Archived model uses a different fixed holdout.")
    safe_version(report["model_version"])
    return report


@contextmanager
def activation_lock(model_path):
    lock = Path(model_path).parent / ".model_activation.lock"
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("Another activation is running, or a previous activation was interrupted. Inspect the local activation lock before retrying.") from None
    try:
        os.write(handle, str(os.getpid()).encode())
        yield
    finally:
        os.close(handle)
        lock.unlink(missing_ok=True)


def archive_active(model_path, report_path, archive_dir, data_path):
    report = validate_pair(model_path, report_path, data_path)
    folder = Path(archive_dir) / safe_version(report["model_version"])
    hashes = {"classifier.joblib": digest(model_path), "evaluation.json": digest(report_path)}
    if folder.exists():
        verify_archive(folder)
        if read_json(folder/"manifest.json")["files"] != hashes:
            raise ValueError("An archive already has this version with different content.")
        return folder
    folder.mkdir(parents=True)
    shutil.copy2(model_path, folder/"classifier.joblib")
    shutil.copy2(report_path, folder/"evaluation.json")
    atomic_json(folder/"manifest.json", {"model_version": report["model_version"], "files": hashes})
    return folder


def verify_archive(folder):
    manifest = read_json(folder/"manifest.json")
    if manifest["model_version"] != folder.name:
        raise ValueError("Archive version mismatch.")
    for name in ("classifier.joblib", "evaluation.json"):
        if manifest["files"].get(name) != digest(folder/name):
            raise ValueError("Archive checksum failed; rollback refused.")


def replace_pair(source_model, source_report, model_path, report_path):
    for source, destination in ((source_model, Path(model_path)), (source_report, Path(report_path))):
        temporary = destination.with_name(destination.name + "." + uuid4().hex + ".tmp")
        try:
            shutil.copy2(source, temporary)
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)


def activate(source_model, source_report, action, reason, model_path=MODEL_PATH,
             report_path=REPORT_PATH, archive_dir=None, data_path=DATA_PATH):
    if len(reason.strip()) < 5:
        raise ValueError("Record a reason of at least five characters.")
    model_path, report_path = Path(model_path), Path(report_path)
    archive_dir = Path(archive_dir) if archive_dir is not None else model_path.parent/"archive"
    pending = model_path.parent/"model_activation_pending.json"
    with activation_lock(model_path):
        if pending.exists():
            raise ValueError("An interrupted activation needs manual inspection and recovery before another change.")
        current = validate_pair(model_path, report_path, data_path)
        target = validate_pair(source_model, source_report, data_path, current["test_indices"])
        if action == "promotion" and target.get("baseline_model_version") != current["model_version"]:
            raise ValueError("The active model changed. Re-evaluate a fresh candidate before promotion.")
        if current["model_version"] == target["model_version"]:
            raise ValueError("That model is already active.")
        backup = archive_active(model_path, report_path, archive_dir, data_path)
        atomic_json(pending, {"previous_archive": str(backup.resolve()), "from_version": current["model_version"], "to_version": target["model_version"]})
        try:
            replace_pair(source_model, source_report, model_path, report_path)
            validate_pair(model_path, report_path, data_path, current["test_indices"])
            events_path = model_path.parent/"model_events.json"
            events = read_json(events_path) if events_path.exists() else []
            events.append({"time_utc": datetime.now(timezone.utc).isoformat(), "action": action,
                           "from_version": current["model_version"], "to_version": target["model_version"], "reason": reason.strip()})
            atomic_json(events_path, events)
        except Exception:
            replace_pair(backup/"classifier.joblib", backup/"evaluation.json", model_path, report_path)
            pending.unlink(missing_ok=True)
            raise
        pending.unlink()
        return target


def rollback(version, reason, model_path=MODEL_PATH, report_path=REPORT_PATH, archive_dir=None, data_path=DATA_PATH):
    archive_dir = Path(archive_dir) if archive_dir is not None else Path(model_path).parent/"archive"
    folder = archive_dir/safe_version(version)
    verify_archive(folder)  # Check integrity before deserialising the archived model.
    return activate(folder/"classifier.joblib", folder/"evaluation.json", "rollback", reason,
                    model_path, report_path, archive_dir, data_path)


def recover(reason, model_path=MODEL_PATH, report_path=REPORT_PATH, archive_dir=None, data_path=DATA_PATH):
    """Restore the pre-activation snapshot after an interrupted process."""
    if len(reason.strip()) < 5:
        raise ValueError("Record a recovery reason of at least five characters.")
    model_path, report_path = Path(model_path), Path(report_path)
    archive_dir = Path(archive_dir) if archive_dir is not None else model_path.parent/"archive"
    pending = model_path.parent/"model_activation_pending.json"
    with activation_lock(model_path):
        journal = read_json(pending)
        folder = archive_dir/safe_version(journal["from_version"])
        verify_archive(folder)
        previous = validate_pair(folder/"classifier.joblib", folder/"evaluation.json", data_path)
        replace_pair(folder/"classifier.joblib", folder/"evaluation.json", model_path, report_path)
        events_path = model_path.parent/"model_events.json"
        events = read_json(events_path) if events_path.exists() else []
        events.append({"time_utc": datetime.now(timezone.utc).isoformat(), "action": "recovery",
                       "from_version": journal["to_version"], "to_version": previous["model_version"], "reason": reason.strip()})
        atomic_json(events_path, events)
        pending.unlink()
        return previous


def history(model_path=MODEL_PATH, report_path=REPORT_PATH, archive_dir=None, candidates_dir=None):
    model_path, report_path = Path(model_path), Path(report_path)
    archive_dir = Path(archive_dir) if archive_dir is not None else model_path.parent/"archive"
    candidates_dir = Path(candidates_dir) if candidates_dir is not None else model_path.parent/"candidates"
    rows = []
    for state, files in (("Active", [report_path]), ("Archived", sorted(archive_dir.glob("*/evaluation.json"))),
                         ("Candidate", sorted(candidates_dir.glob("*/evaluation.json")))):
        for file in files:
            try:
                item = read_json(file)
                integrity = "Current artifact" if state == "Active" else "Candidate artifact"
                if state == "Active" and joblib.load(model_path)["model_version"] != item["model_version"]:
                    integrity = "Artifact/report mismatch"
                if state == "Archived":
                    verify_archive(file.parent)
                    integrity = "Checksums verified"
                rows.append({"State": state, "Version": item["model_version"], "Accuracy": item["accuracy"],
                             "Macro F1": item["classification_report"]["macro avg"]["f1-score"], "Integrity": integrity})
            except (OSError, ValueError, KeyError, EOFError, pickle.UnpicklingError):
                rows.append({"State": state, "Version": file.parent.name, "Accuracy": None, "Macro F1": None, "Integrity": "Unavailable or invalid"})
    events_path = model_path.parent/"model_events.json"
    return {"versions": rows, "events": read_json(events_path) if events_path.exists() else [],
            "activation_pending": (model_path.parent/"model_activation_pending.json").exists()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rollback", metavar="ARCHIVED_VERSION")
    group.add_argument("--recover", action="store_true")
    parser.add_argument("--reason", default="")
    args = parser.parse_args()
    try:
        result = recover(args.reason) if args.recover else rollback(args.rollback, args.reason) if args.rollback else history()
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(str(error))
