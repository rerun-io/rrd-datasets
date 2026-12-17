# ABC-Sim — Bottles in Bin

In this [ABC-Sim](https://github.com/amazon-far/abc/tree/main/abc_sim) task, a two-armed robot picks up two to six plastic bottles and puts them in a bin.

With `rerun_curation`, we can explore a dataset and select whole episodes or specific time intervals (spans) for training.
For example, we can deduplicate similar movements across episodes, select a diverse set of grasps, or exclude a long pause from an otherwise successful pickup.
We can combine model scores with our own rules, compare the resulting selections alongside the original videos, and train directly from the selected spans.

In our upcoming article _Curating robot training data with Rerun_, we use this dataset to see whether curating the demonstrations helps a policy put more bottles in the bin.
We try several approaches, from selecting diverse episodes with [FAKTUAL](https://arxiv.org/abs/2603.11634) to selecting spans within episodes with [WARP-RM](https://arxiv.org/abs/2606.28320) and [SCIZOR](https://arxiv.org/abs/2505.22626).
We also use a coding agent to write rules based on what we see in the recordings, then try those rules on their own and in combination with WARP-RM.
We fine-tune a policy on each selection and compare it with the full-data baseline on the same 100 scenes.

## Dataset

We converted the 2,338 training episodes in the [WARP-RM release of Sim Bottles](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1/tree/897b86679272a47897cc5ecca78c2205586a29d5) from LeRobot v3 to RRD.
The [WARP-RM authors](https://github.com/uynitsuj/WARP-RM) re-rendered the [ABC](https://github.com/amazon-far/abc) demonstrations in MuJoCo-Warp.
The [source dataset](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1#provenance-and-intended-use) is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Converted Recordings

Each episode has a recording ID shared by its layers and a `frame_index` timeline at 30 Hz.

| Layer            | Episodes | Contents                                                                                                                                    |
| ---------------- | -------: | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `base`           |    2,338 | Overhead and two wrist cameras, robot state, and actions                                                                                    |
| `sim_state`      |    2,336 | Simulator positions, per-bottle placement, and the number of bottles in the bin                                                             |
| `warp_rm_scores` |    2,338 | Progress and its rate of change, estimated from the overhead camera by [WARP-RM](https://huggingface.co/uynitsuj/warp-rm-sim-bottles-sss15) |

The original dataset lacks full simulator state for episodes 2264 and 2344, so these episodes have no `sim_state` layer.
The saved WARP-RM scores let you change the selection threshold without running the model again.

### Download the sample

From the repository root, use [rclone](https://rclone.org/install/) to download [the three episodes from the article](rrd_samples.txt) (23.7 MB).

```bash
rclone copy :http:abc-sim/bottles-in-bin rrds/abc-sim/bottles-in-bin \
  --http-url https://public.rrd.store --files-from examples/abc-sim/bottles-in-bin/rrd_samples.txt \
  --no-traverse --size-only --transfers 32 --progress
```

### View

Open all three layers of episode 1707 together in the Rerun Viewer.
Watch the right arm make a second attempt at grasping the white bottle while the left arm picks up another bottle.

```bash
pixi run -e abc rerun rrds/abc-sim/bottles-in-bin/*/001707-*.rrd
```

> **Note:** The WARP-RM files were written with a newer SDK than the one pinned here.
> The pinned version warns about the file version when opening these recordings.

Replace `001707` with `000172` to inspect the first pickup, or with `000274` to see the robot keep moving after all six bottles are in the bin.
In episode 274, jump to frame 1,254 and compare the cameras with `/sim/staircase/n_in_bin`.

### Download all episodes

The [manifest](https://public.rrd.store/abc-sim/bottles-in-bin/manifest.parquet) lists all 7,012 RRDs (22.87 GB).
Run the following from the repository root to download the training split.
Files that already match in size are skipped.

```bash
mkdir -p rrds/abc-sim/bottles-in-bin
curl -fLo rrds/abc-sim/bottles-in-bin/manifest.parquet https://public.rrd.store/abc-sim/bottles-in-bin/manifest.parquet
pixi run -e abc python - > rrds/abc-sim/bottles-in-bin/files.txt <<'PY'
import pyarrow.parquet as pq

manifest = pq.read_table("rrds/abc-sim/bottles-in-bin/manifest.parquet")
print("README.md")
print(*manifest["path"].to_pylist(), sep="\n")
PY
rclone copy :http:abc-sim/bottles-in-bin rrds/abc-sim/bottles-in-bin \
  --http-url https://public.rrd.store --files-from rrds/abc-sim/bottles-in-bin/files.txt \
  --no-traverse --size-only --transfers 32 --progress
```

To select episodes by bottle count or copy specific layers to your own bucket, follow the [download guide](../../../.agents/skills/rrd-datasets-download/references/rclone.md#abc-sim--bottles-in-bin).

### Local Catalog

Start a catalog with `pixi run serve`.
From a second terminal at the repository root, register the downloaded layers under the same dataset name used in the article.
You can run this again after downloading more episodes.

```bash
pixi run -e abc python - <<'PY'
from pathlib import Path

from rerun.catalog import CatalogClient, OnDuplicateSegmentLayer

client = CatalogClient("rerun+http://127.0.0.1:51234")
dataset = client.create_dataset("abc-sim-bottles-in-bin", exist_ok=True)
root = Path("rrds/abc-sim/bottles-in-bin").resolve()
for layer in ("base", "sim_state", "warp_rm_scores"):
    files = sorted(path.as_uri() for path in (root / layer).glob("*.rrd"))
    if files:
        dataset.register(files, layer_name=layer, on_duplicate=OnDuplicateSegmentLayer.SKIP).wait()
PY
```

Open the catalog with `pixi run -e abc rerun rerun+http://127.0.0.1:51234`.
