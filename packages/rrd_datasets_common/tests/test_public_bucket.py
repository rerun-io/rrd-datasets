from __future__ import annotations

import functools
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from rrd_datasets_common.public_bucket import download_samples


@pytest.fixture
def bucket(tmp_path: Path) -> Iterator[tuple[str, Path]]:
    """A local HTTP server for a folder that stands in for the bucket: its URL and the folder."""
    root = tmp_path / "bucket"
    root.mkdir()
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}", root
    server.shutdown()
    server.server_close()


def test_the_listed_files_are_downloaded_over_local_ones(bucket: tuple[str, Path], tmp_path: Path) -> None:
    url, root = bucket
    files = {
        "assets/urdf-model.rrd": b"model",
        "base/episode_00800.rrd": b"sample episode",
        "base/episode_00900.rrd": b"other episode",
    }
    for path, content in files.items():
        (root / "molmoact2" / path).parent.mkdir(parents=True, exist_ok=True)
        (root / "molmoact2" / path).write_bytes(content)
    sample_list = tmp_path / "rrd_samples.txt"
    sample_list.write_text("# The sample files\nassets/urdf-model.rrd\n\nbase/episode_00800.rrd\n")

    rrd_dir = tmp_path / "rrds" / "molmoact2"
    (rrd_dir / "base").mkdir(parents=True)
    (rrd_dir / "base/episode_00800.rrd").write_bytes(b"locally converted")
    download_samples("molmoact2", sample_list, rrd_dir, base_url=url)

    assert (rrd_dir / "assets/urdf-model.rrd").read_bytes() == b"model"
    assert (rrd_dir / "base/episode_00800.rrd").read_bytes() == b"sample episode"
    assert not (rrd_dir / "base/episode_00900.rrd").exists()
