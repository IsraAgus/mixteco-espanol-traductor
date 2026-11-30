import hashlib
import io
import json

import pytest

from mixteco_espanol_traductor import acquisition

PAYLOAD = "Tu'un Savi\n".encode()
DOWNLOAD_URL = "https://example.org/corpus.txt"


@pytest.fixture
def source(monkeypatch):
    metadata = {
        "version": 1,
        "doi": acquisition.DOI,
        "license": {"name": "CC BY 4.0"},
        "files": [
            {
                "id": 1,
                "name": "corpus.txt",
                "download_url": DOWNLOAD_URL,
                "size": len(PAYLOAD),
                "computed_md5": hashlib.md5(PAYLOAD, usedforsecurity=False).hexdigest(),
            }
        ],
    }

    def fake_urlopen(url, *, timeout):
        if url == acquisition.API_URL:
            return io.BytesIO(json.dumps(metadata).encode())
        assert url == DOWNLOAD_URL
        return io.BytesIO(PAYLOAD)

    monkeypatch.setattr(acquisition, "urlopen", fake_urlopen)
    return metadata


def test_acquire_preserves_bytes_and_records_provenance(tmp_path, source):
    target = acquisition.acquire(tmp_path)
    assert (target / "corpus.txt").read_bytes() == PAYLOAD
    manifest = json.loads((target / "manifest.json").read_text())
    assert manifest["doi"] == acquisition.DOI
    assert manifest["files"][0]["sha256"] == hashlib.sha256(PAYLOAD).hexdigest()
    assert manifest["training_approved"] is False
    assert manifest["license_review_status"] == "pending"
    assert json.loads((target / "figshare_metadata.json").read_text()) == source


def test_existing_dataset_is_not_overwritten(tmp_path, source):
    target = acquisition.acquire(tmp_path)
    with pytest.raises(FileExistsError):
        acquisition.acquire(tmp_path)
    assert (target / "corpus.txt").read_bytes() == PAYLOAD


def test_integrity_failure_leaves_no_dataset(tmp_path, source):
    source["files"][0]["computed_md5"] = "0" * 32
    with pytest.raises(ValueError, match="integridad"):
        acquisition.acquire(tmp_path)
    assert not (tmp_path / acquisition.DATASET).exists()
    assert not list(tmp_path.iterdir())


def test_wrong_version_is_rejected(tmp_path, source):
    source["version"] = 2
    with pytest.raises(ValueError, match="versión"):
        acquisition.acquire(tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("name", ["../escape.txt", "manifest.json", "a/b.txt"])
def test_unsafe_filename_is_rejected(tmp_path, source, name):
    source["files"][0]["name"] = name
    with pytest.raises(ValueError, match="Nombre"):
        acquisition.acquire(tmp_path)
    assert not list(tmp_path.iterdir())


def test_empty_file_list_is_rejected(tmp_path, source):
    source["files"] = []
    with pytest.raises(ValueError, match="archivos"):
        acquisition.acquire(tmp_path)
    assert not list(tmp_path.iterdir())
