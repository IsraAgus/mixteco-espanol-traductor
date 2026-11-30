"""Adquisición reproducible del corpus paralelo de Santiago-Benito et al."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

ARTICLE_ID = 28557182
VERSION = 1
DOI = "10.6084/m9.figshare.28557182.v1"
API_URL = f"https://api.figshare.com/v2/articles/{ARTICLE_ID}/versions/{VERSION}"
DATASET = "santiago_benito_2025_v1"


def _download_file(entry: dict, directory: Path) -> dict:
    name = entry["name"]
    if (
        not name
        or name in {".", "..", "manifest.json", "figshare_metadata.json"}
        or any(char in name for char in ("/", "\\", ":"))
    ):
        raise ValueError(f"Nombre de archivo no permitido: {name!r}")
    url = entry["download_url"]
    if urlsplit(url).scheme != "https":
        raise ValueError("La descarga debe usar HTTPS")
    expected_md5 = entry.get("computed_md5") or entry.get("supplied_md5")
    if not expected_md5:
        raise ValueError(f"Figshare no proporciona MD5 para {name}")
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    size = 0
    with urlopen(url, timeout=60) as response, (directory / name).open("xb") as out:
        while chunk := response.read(1024 * 1024):
            out.write(chunk)
            sha256.update(chunk)
            md5.update(chunk)
            size += len(chunk)
    if size != entry["size"] or md5.hexdigest() != expected_md5.lower():
        raise ValueError(f"Error de integridad: {name}")
    return {
        "name": name,
        "file_id": entry["id"],
        "download_url": url,
        "size_bytes": size,
        "md5": md5.hexdigest(),
        "sha256": sha256.hexdigest(),
    }


def acquire(raw_dir: Path) -> Path:
    """Descarga una versión fija sin reemplazar datos existentes."""
    target = raw_dir / DATASET
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"El destino ya existe: {target}")
    with urlopen(API_URL, timeout=60) as response:
        metadata = json.load(response)
    if metadata.get("version") != VERSION or metadata.get("doi") != DOI:
        raise ValueError("La versión o el DOI recibido no coincide con la fuente")
    files = metadata.get("files", [])
    if not files:
        raise ValueError("La fuente no contiene archivos")
    raw_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=raw_dir, prefix=".acquisition-") as tmp:
        staging = Path(tmp) / DATASET
        staging.mkdir()
        records = [_download_file(entry, staging) for entry in files]
        manifest = {
            "dataset": DATASET,
            "doi": DOI,
            "article_id": ARTICLE_ID,
            "version": VERSION,
            "metadata_url": API_URL,
            "license_reported": metadata.get("license"),
            "license_review_status": "pending",
            "expected_pairs_reported": 14587,
            "training_approved": False,
            "files": records,
        }
        for name, payload in (
            ("figshare_metadata.json", metadata),
            ("manifest.json", manifest),
        ):
            (staging / name).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"El destino ya existe: {target}")
        staging.rename(target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    print(acquire(args.raw_dir))


if __name__ == "__main__":
    main()
