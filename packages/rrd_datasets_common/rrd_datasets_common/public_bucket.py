"""
Download converted sample recordings from the public bucket at https://public.rrd.store.

Each example lists its sample files in `rrd_samples.txt`, one path per line, relative to the dataset's bucket folder.
The files keep that path under `rrds/<dataset>/`, where the convert tasks write them, and replace any file there.

    pixi run -e libero download-rrd-samples
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx

from rrd_datasets_common.paths import dataset_rrd_dir

PUBLIC_BUCKET_URL = "https://public.rrd.store"
PARALLEL_DOWNLOADS = 8


def read_sample_list(path: Path) -> list[str]:
    """The file paths in a sample list, skipping blank lines and `#` comments as rclone's `--files-from` does."""
    lines = (line.strip() for line in path.read_text().splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def download_file(client: httpx.Client, url: str, dest: Path) -> None:
    """Download `url` to `dest`, replacing any file there."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    # httpx raises when the body ends before its Content-Length, so only complete files replace `dest`.
    partial = dest.with_name(dest.name + ".part")
    with client.stream("GET", url) as response, partial.open("wb") as out:
        response.raise_for_status()
        for block in response.iter_bytes():
            out.write(block)
    partial.replace(dest)


def download_samples(dataset: str, sample_list: Path, rrd_dir: Path, base_url: str = PUBLIC_BUCKET_URL) -> None:
    """Download every file in `sample_list` from the dataset's bucket folder into `rrd_dir`."""
    paths = read_sample_list(sample_list)
    folder_url = f"{base_url}/{dataset}"
    print(f"Downloading {len(paths)} sample files of {dataset} into {rrd_dir}")
    with (
        httpx.Client(timeout=httpx.Timeout(60.0), follow_redirects=True) as client,
        ThreadPoolExecutor(PARALLEL_DOWNLOADS) as pool,
    ):
        jobs = [pool.submit(download_file, client, f"{folder_url}/{path}", rrd_dir / path) for path in paths]
        try:
            for done, job in enumerate(as_completed(jobs), start=1):
                job.result()
                print(f"\r  {done}/{len(jobs)} files", end="", flush=True)
        except BaseException:
            # Leaving the pool waits for every queued download, so a failure or Ctrl-C drops them first.
            pool.shutdown(cancel_futures=True)
            raise
    print()


def main() -> None:
    """Download one dataset's sample recordings."""
    parser = argparse.ArgumentParser(description=f"Download a dataset's sample recordings from {PUBLIC_BUCKET_URL}.")
    parser.add_argument("dataset", help="Dataset folder in the bucket, such as `libero`.")
    parser.add_argument("sample_list", type=Path, help="The example's `rrd_samples.txt`.")
    parser.add_argument("--rrd-dir", type=Path, help="Where to write the files (default: rrds/<dataset>).")
    args = parser.parse_args()
    download_samples(args.dataset, args.sample_list, args.rrd_dir or dataset_rrd_dir(args.dataset))


if __name__ == "__main__":
    main()
