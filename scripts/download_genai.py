"""One-time public model download; inference afterward is local and offline."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
from backend.config import ROOT, GENAI_PATH, LEGACY_MODEL_ID as GENAI_MODEL_ID


def download():
    from huggingface_hub import HfApi, snapshot_download
    info = HfApi().model_info(GENAI_MODEL_ID, files_metadata=True)
    revision = info.sha
    print(f"Downloading {GENAI_MODEL_ID}, revision {revision}, to {GENAI_PATH}", flush=True)
    snapshot_download(GENAI_MODEL_ID, revision=revision, local_dir=GENAI_PATH,
        cache_dir=ROOT / ".hf_cache", max_workers=2,
        allow_patterns=["config.json", "generation_config.json", "tokenizer*.json",
                        "special_tokens_map.json", "vocab.json", "merges.txt", "LICENSE*", "README.md"])
    weights = next(file for file in info.siblings if file.rfilename == "model.safetensors")
    download_weights(revision, weights.size, weights.lfs.sha256)
    (GENAI_PATH / "feedbackops_model.json").write_text(json.dumps(
        {"model_id": GENAI_MODEL_ID, "revision": revision}, indent=2), encoding="utf-8")
    print("Download complete. Complaint processing now uses only local model files.")


def download_weights(revision, size, expected_sha):
    """Resumable bounded transfers avoid an unreliable single large HTTP response."""
    import hashlib
    import requests
    target = GENAI_PATH / "model.safetensors"
    if target.exists() and target.stat().st_size == size:
        with target.open("rb") as existing:
            existing_sha = hashlib.file_digest(existing, "sha256").hexdigest()
        if existing_sha == expected_sha:
            return
    chunk_size = 8 * 1024 * 1024
    chunks = (size + chunk_size - 1) // chunk_size
    parts = GENAI_PATH / "download_parts"
    parts.mkdir(exist_ok=True)
    url = f"https://huggingface.co/{GENAI_MODEL_ID}/resolve/{revision}/model.safetensors"

    def fetch(index):
        start = index * chunk_size
        end = min(size, start + chunk_size) - 1
        path = parts / f"{index:04d}.part"
        if path.exists() and path.stat().st_size == end-start+1:
            return path
        for attempt in range(3):
            try:
                # Range-specific URL avoids intermediary caches mixing ranges.
                with requests.get(url + f"?download=true&part={index}", headers={"Range": f"bytes={start}-{end}"},
                                  stream=True, timeout=(20, 45)) as response:
                    response.raise_for_status()
                    if response.status_code != 206 or not response.headers.get("Content-Range", "").startswith(f"bytes {start}-{end}/"):
                        raise ValueError("Server did not return the requested model range.")
                    with path.open("wb") as output:
                        for chunk in response.iter_content(256*1024):
                            output.write(chunk)
                if path.stat().st_size != end-start+1:
                    raise ValueError("Incomplete weight transfer.")
                return path
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(2)

    with ThreadPoolExecutor(max_workers=12) as pool:
        for done, _ in enumerate(pool.map(fetch, range(chunks)), 1):
            print(f"Model transfer: {done}/{chunks} chunks", flush=True)
    # Move verified parts to the final file without keeping another full copy.
    digest = hashlib.sha256()
    with target.open("wb") as output:
        for index in range(chunks):
            part = parts / f"{index:04d}.part"
            with part.open("rb") as source:
                for chunk in iter(lambda: source.read(1024*1024), b""):
                    output.write(chunk)
                    digest.update(chunk)
            part.unlink()
    if digest.hexdigest() != expected_sha:
        target.unlink()
        raise ValueError("Model checksum mismatch. Download again before use.")
    parts.rmdir()


if __name__ == "__main__":
    download()
