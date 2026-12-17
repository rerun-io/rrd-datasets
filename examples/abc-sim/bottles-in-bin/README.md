# ABC-Sim — Bottles in Bin

[Sim Bottles](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1) is a dataset of the [ABC-Sim](https://github.com/amazon-far/abc/tree/main/abc_sim) task in which a two-armed robot picks up two to six plastic bottles and puts them in a bin.
This example shares the dataset already converted to Rerun recordings (`.rrd`) and includes no conversion code.

With `rerun_curation`, we can explore a dataset and select whole episodes or specific time intervals (spans) for training.
For example, we can deduplicate similar movements across episodes, select a diverse set of grasps, or exclude a long pause from an otherwise successful pickup.
We can combine model scores with our own rules, compare the resulting selections alongside the original videos, and train directly from the selected spans.

In our upcoming article _Curating robot training data with Rerun_, we use this dataset to see whether curating the demonstrations helps a policy put more bottles in the bin.
We try several approaches, from selecting diverse episodes with [FAKTUAL](https://arxiv.org/abs/2603.11634) to selecting spans within episodes with [WARP-RM](https://arxiv.org/abs/2606.28320) and [SCIZOR](https://arxiv.org/abs/2505.22626).
We also use a coding agent to write rules based on what we see in the recordings, then try those rules on their own and in combination with WARP-RM.
We fine-tune a policy on each selection and compare it with the full-data baseline on the same 100 scenes.

## Dataset

- **Source**: [uynitsuj/sim-bottles-mjwarp-v1](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1) on Hugging Face. The [WARP-RM authors](https://github.com/uynitsuj/WARP-RM) re-rendered the [ABC](https://github.com/amazon-far/abc) demonstrations in MuJoCo-Warp.
- **License**: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), see the [source dataset](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1#provenance-and-intended-use). Converted artifacts are derived from the dataset, so redistributing them is governed by the same terms.
- **Subset used**: the 2,338 training episodes, converted from LeRobot v3 to RRD.
- **Access**: public, not gated.

## Converted Recordings

The converted recordings of the whole Sim Bottles training set are hosted on a public bucket.
They are built from source revision [`897b8667`](https://huggingface.co/datasets/uynitsuj/sim-bottles-mjwarp-v1/tree/897b86679272a47897cc5ecca78c2205586a29d5), dated 2026-07-14.
Each episode has a recording ID shared by its layers and a `frame_index` timeline at 30 Hz.

| Layer            | Episodes | Contents                                                                                                                                    |
| ---------------- | -------: | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `base`           |    2,338 | Overhead and two wrist cameras, robot state, and actions                                                                                    |
| `sim_state`      |    2,336 | Simulator positions, per-bottle placement, and the number of bottles in the bin                                                             |
| `warp_rm_scores` |    2,338 | Progress and its rate of change, estimated from the overhead camera by [WARP-RM](https://huggingface.co/uynitsuj/warp-rm-sim-bottles-sss15) |

The original dataset lacks full simulator state for episodes 2264 and 2344, so these episodes have no `sim_state` layer.
Because the WARP-RM scores are saved, you can try other thresholds for selecting spans without running the model again.

To download the sample set, the three episodes from the article (23.7 MB), listed in [`rrd_samples.txt`](rrd_samples.txt), run the following from the repository root.
It downloads the samples into `rrds/abc-sim/bottles-in-bin/` and needs [rclone installed](https://rclone.org/install/):

```bash
rclone copy :http:abc-sim/bottles-in-bin rrds/abc-sim/bottles-in-bin \
  --http-url https://public.rrd.store --files-from examples/abc-sim/bottles-in-bin/rrd_samples.txt \
  --no-traverse --size-only --transfers 32 --progress
```

Files that already match in size are skipped, so running the command again resumes an interrupted download.

To download other episodes, or to copy the whole dataset into your own bucket, ask your coding agent to use the [`rrd-datasets-download`](../../../.agents/skills/rrd-datasets-download/SKILL.md) skill.
Without a coding agent, follow its [rclone steps](../../../.agents/skills/rrd-datasets-download/references/rclone.md).

## Local Runs

### 1. View

Open all three layers of episode 1707 together in the Rerun Viewer.
Watch the right arm make a second attempt at grasping the white bottle while the left arm picks up another bottle.

```bash
pixi run -e abc-sim rerun rrds/abc-sim/bottles-in-bin/*/001707-*.rrd
```

Replace `001707` with `000172` to inspect the first pickup.
Replace it with `000274` to see the robot keep moving after all six bottles are in the bin, then jump to frame 1,254 and compare the cameras with `/sim/staircase/n_in_bin`.

### 2. Local Catalog

Register the downloaded episodes to a [catalog server](https://rerun.io/docs/concepts/how-does-rerun-work#catalog-server), then browse, sort, filter, and query them as one dataset.

Start a local server:

```bash
pixi run -e abc-sim rerun server   # start an in-memory catalog server (leave running)
```

In another shell, register the downloaded episodes under the dataset name the article uses:

```bash
pixi run -e abc-sim register   # register all episodes as the `abc-sim-bottles-in-bin` dataset
```

Run it again after downloading more episodes: it adds the new ones and skips the ones already registered.

Browse them in the Rerun Viewer:

```bash
pixi run -e abc-sim rerun rerun+http://127.0.0.1:51234
```
