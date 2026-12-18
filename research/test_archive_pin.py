"""Test the private file helper without network access."""

import archive_pin
import pytest


def test_pin_rejects_bad_download_and_preserves_existing_bytes(tmp_path, monkeypatch):
    import io

    want = archive_pin.digest(b"expected")
    target = tmp_path / "archive.rda"
    monkeypatch.setattr(archive_pin, "urlopen", lambda *a, **k: io.BytesIO(b"wrong"))
    with pytest.raises(ValueError, match="Missing"):
        archive_pin.pinned(target, "example", want)
    with pytest.raises(ValueError, match="Unexpected download"):
        archive_pin.pinned(target, "example", want, download=True)
    assert not target.exists()
    archive_pin.save(target, b"expected")
    assert archive_pin.pinned(target, "example", want, download=True) == target
    with pytest.raises(ValueError, match="differs"):
        archive_pin.save(target, b"change")
    assert target.read_bytes() == b"expected"


def test_download_limit_rejects_trailing_bytes_even_if_prefix_matches(tmp_path, monkeypatch):
    import io

    target = tmp_path / "archive.gz"
    monkeypatch.setattr(archive_pin, "urlopen", lambda *a, **k: io.BytesIO(b"abc"))
    with pytest.raises(ValueError, match="positive"):
        archive_pin.pinned(target, "example", "", limit=-1, download=True)
    with pytest.raises(ValueError, match="exceeds"):
        archive_pin.pinned(target, "example", archive_pin.digest(b"ab"), limit=2, download=True)
    assert not target.exists()
    archive_pin.pinned(target, "example", archive_pin.digest(b"abc"), limit=3, download=True)
    assert target.read_bytes() == b"abc"
