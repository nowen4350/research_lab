"""Verify small, pinned study inputs and preserve prior private outputs."""

import hashlib
import os
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    """Publish complete bytes locally. Never replace a different file."""
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"{path.name} differs. Choose a fresh directory.")
        return
    with NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.link(tmp.name, path)


def pinned(path, source, expected, *, download=False):
    """Only fetch a missing input by explicit request. Verify before parsing or saving."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        if not download:
            raise ValueError(f"Missing {path.name}. Supply the pinned file or pass --download.")
        with urlopen(source, timeout=90) as response:
            data = response.read(8_000_000)
        if digest(data) != expected:
            raise ValueError(f"Unexpected download for {path.name}")
        save(path, data)
    if digest(path.read_bytes()) != expected:
        raise ValueError(f"Unexpected source digest for {path.name}")
    return path
