"""
Register the downloaded ABC-Sim Bottles in Bin recordings in a Rerun catalog as one dataset.

Each episode is one segment, and its `.rrd` files attach as the layers named in `LAYERS`.

Run:  pixi run -e abc-sim rerun server    # start the catalog, leave it running
      pixi run -e abc-sim register        # register every downloaded episode
"""

from __future__ import annotations

import argparse
from pathlib import Path

from rerun.catalog import CatalogClient, OnDuplicateSegmentLayer

DEFAULT_CATALOG_URL = "rerun+http://127.0.0.1:51234"
DATASET_NAME = "abc-sim-bottles-in-bin"
# Relative to the repository root, where pixi runs the task.
RRD_DIR = Path("rrds/abc-sim/bottles-in-bin")
LAYERS = ("base", "sim_state", "warp_rm_scores")


def main() -> None:
    """Register every downloaded episode, keeping the layers already in the dataset."""
    parser = argparse.ArgumentParser(description="Register ABC-Sim Bottles in Bin RRDs in a Rerun catalog.")
    parser.add_argument(
        "--rrd-dir", type=Path, default=RRD_DIR, help="Root of the per-layer folders (`<layer>/*.rrd`)."
    )
    parser.add_argument("--catalog-url", default=DEFAULT_CATALOG_URL, help="Catalog gRPC URL (`rerun server`).")
    parser.add_argument("--dataset-name", default=DATASET_NAME, help="Dataset to create or update.")
    args = parser.parse_args()

    rrd_dir = args.rrd_dir.resolve()
    uris_by_layer = {layer: sorted(path.as_uri() for path in (rrd_dir / layer).glob("*.rrd")) for layer in LAYERS}
    if not any(uris_by_layer.values()):
        raise FileNotFoundError(f"No *.rrd files under {rrd_dir} (download the sample first, see the README)")

    dataset = CatalogClient(args.catalog_url).create_dataset(args.dataset_name, exist_ok=True)
    for layer, uris in uris_by_layer.items():
        if not uris:
            print(f"  layer '{layer}': no files, skipping")
            continue
        # SKIP keeps the layers already registered, so a run after downloading more episodes adds only the new ones.
        dataset.register(uris, layer_name=layer, on_duplicate=OnDuplicateSegmentLayer.SKIP).wait()
        print(f"  layer '{layer}': {len(uris)} file(s)")
    print(f"Dataset '{dataset.name}' on {args.catalog_url} has {len(dataset.segment_ids())} segment(s)")


if __name__ == "__main__":
    main()
