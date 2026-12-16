# ABC-130k

[XDOF/ABC-130k](https://huggingface.co/datasets/XDOF/ABC-130k) is a large open-source bi-manual teleoperation dataset: 130k episodes across 197 tabletop manipulation tasks, recorded as MCAP.
This example converts each episode MCAP into a Rerun recording (`.rrd`).
The [default blueprint](#3-view) arranges a converted episode across three rows.
Below is the viewer displaying a sample episode.

https://github.com/user-attachments/assets/3bcafe00-1f66-47c5-97a1-9d20be273664

The top and wrist cameras run across the top row, the instruction and subtask timeline share the middle row, and the bottom row plots arm and gripper positions, velocities, and torques.

There are two ways to run it.
The [local version](#local-runs) downloads a small subset, converts it, and registers it to a catalog you can query.
The [Modal](https://modal.com/)-based [remote version](#remote-convert-example-on-modal) converts every episode and stores the results in an AWS S3 bucket.

## Dataset

- **Source**: [XDOF/ABC-130k](https://huggingface.co/datasets/XDOF/ABC-130k) on Hugging Face
- **License**: Apache-2.0. Converted artifacts are derived from the dataset, so redistributing them is governed by the same terms.
- **Subset used**: the local demo runs on five sample episodes (~900 MB) — the representative episodes from [observations.md](observations.md#example-episodes), spanning five tasks; the Modal job converts the full dataset.
- **Access**: gated — accept the terms on Hugging Face, then authenticate (`pixi run -e abc hf auth login`, or set `$HF_TOKEN`).

The conversion does not redistribute the source dataset: it downloads it at runtime from the original Hugging Face repo.

## Converted Recordings

The converted recordings of the whole ABC-130k dataset are public in two versions.
Both are built from source revision [`29136bc9`](https://huggingface.co/datasets/XDOF/ABC-130k/tree/29136bc9b9e38d320b00ffcddbbe4cd0e3278c58), dated 2026-07-02.

| Version | Where                                                                | Files                                                         | Size    | rerun-sdk |
| ------- | -------------------------------------------------------------------- | ------------------------------------------------------------- | ------- | --------- |
| Newer   | [`public.rrd.store`](https://public.rrd.store/)                      | Several layers per episode, with the source video as recorded | 59.3 TB | 0.37.0    |
| Older   | [Hugging Face bucket](https://huggingface.co/buckets/rerun/abc-130k) | One file per episode, with re-encoded video                   | 33.8 TB | 0.34.1    |

We provide two versions because the newer one is better for working with the data, while the older one matches the code in this example.

The newer version preserves all the raw data, has more properties to query, and puts the re-encoded video in a separate, optional layer.
It also adds a 3D view with the two arm models and camera views.
A later version of the converter, which is not in this repository, wrote it.

The older version was written by this example at the tag [`abc-release-0.34`](https://github.com/rerun-io/rrd-datasets/tree/abc-release-0.34/examples/abc-130k), so you can see how it was made and convert episodes the same way.
To download it, follow the README in the Hugging Face bucket.

The rest of this section is about the newer version.

To download the sample set, the five sample episodes (2.12 GB), listed in [`rrd_samples.txt`](rrd_samples.txt), run the following from the repository root.
It downloads the samples into `rrds/abc-130k-r2/` and needs [rclone installed](https://rclone.org/install/).
The folder is separate from `rrds/abc-130k/`, where this example writes its own conversions:

```bash
rclone copy :http:abc-130k rrds/abc-130k-r2 --http-url https://public.rrd.store --files-from examples/abc-130k/rrd_samples.txt --no-traverse --transfers 32 --progress
```

Files that already match are skipped, so running the command again resumes an interrupted download.

The [View](#3-view) and [Local Catalog](#4-local-catalog) steps below are written for this example's own output.
To view a downloaded sample, open all its layers with the bucket's blueprint and the two arm models:

```bash
pixi run -e abc rerun rrds/abc-130k-r2/*/<id>.rrd rrds/abc-130k-r2/blueprints/default.rbl \
  --asset rrds/abc-130k-r2/assets/urdf-model-left.rrd \
  --asset rrds/abc-130k-r2/assets/urdf-model-right.rrd
```

To download other samples, or to copy the whole dataset into your own bucket, ask your coding agent to use the [`rrd-datasets-download`](../../.agents/skills/rrd-datasets-download/SKILL.md) skill.
Without a coding agent, follow its [rclone steps](../../.agents/skills/rrd-datasets-download/references/rclone.md).

## Local Runs

File paths below are relative to the repository root.
The source data revision is pinned in this example.
Bump `HF_REVISION` in [`abc_130k/episode_index.py`](abc_130k/episode_index.py) to work with newer episodes.

### 1. Download

Download the sample episodes (~900 MB) into `data/ABC-130k/`:

```sh
pixi run -e abc download
```

To download different episodes, edit `SAMPLES` in [`abc_130k/download.py`](abc_130k/download.py).

### 2. Convert (MCAP → RRD)

Convert downloaded episode MCAP files into per-episode Rerun recordings under `rrds/abc-130k/base/`:

```bash
pixi run -e abc convert                            # every downloaded episode
pixi run -e abc convert <path to episode.mcap>     # just one
```

#### Notes on Video Transcode

The local `convert` task runs `abc_130k.convert --pass-through`, copying the source video through untouched.

To re-encode instead, run `pixi run -e abc python -m abc_130k.convert` directly.
It re-encodes the camera video to H.264 with a fixed config: keyframe interval (GOP) 60 for finer seeking (source's GOP is ~250), and 1920x1200 cameras downscaled to 640x400 (aspect-preserving).
The camera intrinsic parameters are updated accordingly.
`--crf` tunes quality (default 23).

> **Note:** the re-encode is CPU-heavy. It takes minutes per episode (versus seconds for a plain pass-through).
> This project does not use GPU acceleration.

### 3. View

View a result in the Rerun Viewer:

```bash
pixi run -e abc rerun rrds/abc-130k/base/*.rrd        # every episode
pixi run -e abc rerun rrds/abc-130k/base/<id>.rrd     # one episode
```

Generate the default blueprint, then view the result with it:

```sh
pixi run -e abc blueprint
pixi run -e abc rerun rrds/abc-130k/base/<episode>.rrd blueprints/abc-130k/default.rbl
```

> **Notes:** The blueprint produces the three-row layout described above.
> Two views sit behind tabs and are easy to miss: the top-camera slot has a second tab for the ZED stereo pair, and the instruction view has one for the subtask timeline.
> It also carries the per-joint legend labels (array entities would otherwise show bare indices) and splits `q`, `dq`, and `tau` into separate plots so each keeps its own value range.
> To modify the layout, edit `abc_130k/blueprint.py` and rerun the `blueprint` task.

### 4. Local Catalog

Register the converted episodes to a [catalog server](https://rerun.io/docs/concepts/how-does-rerun-work#catalog-server), then browse, sort, filter, and query the segments as one dataset.

Start a local server:

```sh
pixi run serve          # start an in-memory catalog server (leave running)
```

In another shell, register converted episodes and the default blueprint to a local catalog:

```sh
pixi run -e abc register               # register every converted episode under rrds/
pixi run -e abc register --recreate    # delete the existing dataset and rebuild it from scratch
```

Browse them in the Rerun Viewer:

```sh
pixi run -e abc rerun rerun+http://127.0.0.1:51234
```

See [`notebook/query_local_catalog.ipynb`](notebook/query_local_catalog.ipynb) for example catalog queries — episodes with subtask annotations, and subtask labels containing 'mistake'.

## Remote Convert Example on Modal

The steps above run locally with a small set of data.
To convert the full dataset off-box, the [Modal](https://modal.com/) job under `abc_130k/modal_jobs/` fans episodes out across workers: each worker downloads one episode, converts it, and uploads the `.rrd` to S3.

### 1. Prerequisite: S3 storage

Storage is plain S3 via [`boto3`](https://docs.aws.amazon.com/boto3/latest/), and AWS access uses [Modal's OIDC](https://modal.com/docs/guide/oidc-integration) identity exchanged for temporary credentials (no keys stored, no Modal Volumes to configure).
To point at your own infrastructure, set the env vars below:

| Env var        | What it is                                                              |
| -------------- | ----------------------------------------------------------------------- |
| `S3_BUCKET`    | Bucket the RRDs are written to                                          |
| `S3_REGION`    | Bucket region (workers run in the same region)                          |
| `AWS_ROLE_ARN` | IAM role that trusts Modal's OIDC issuer and can read/write that bucket |

The values committed in the repo are placeholders.

### 2. Prerequisite: Modal setup

- `pixi run -e abc modal setup` — authenticate the Modal CLI (one-time).
- Log in to Hugging Face locally (`pixi run -e abc hf auth login`, or set `$HF_TOKEN`).
  The token lists the gated dataset and reaches the workers as an ephemeral per-run secret, so nothing is stored on Modal to refresh.

### 3. Run Convert

Run `pixi run -e abc convert-on-modal --help` for the full flag reference.
Video is always transcoded with the fixed config; `--crf` tunes quality — see the [transcode note](#notes-on-video-transcode).

A few common invocations:

```bash
# One new episode (the default when no flags are given):
pixi run -e abc convert-on-modal

# The entire dataset (--limit 0 removes the cap):
pixi run -e abc convert-on-modal --limit 0

# Overwrite first 5 episodes of one task:
pixi run -e abc convert-on-modal --task-filter fold_and_stack_the_t_shirts --limit 5 --overwrite
```

> **Note:** transcoding is CPU-heavy, so a higher worker `cpu` allocation speeds it up (see `CPU_REQUEST` in [convert_episodes.py](abc_130k/modal_jobs/convert_episodes.py)).

> **Note:** episode discovery (`discover_episodes` in [episode_index.py](abc_130k/episode_index.py)) lists the full Hugging Face repo tree once, which takes minutes for a repo this size.
> The listing is cached in `examples/abc-130k/.cache/hf_files.json.gz` and reused until the dataset revision changes.
> Delete the file to force a re-listing.

### 4. Upload the blueprint

`pixi run -e abc blueprint` writes `blueprints/abc-130k/default.rbl`.
To upload it to your S3 bucket, run:

```bash
pixi run -e abc upload-blueprint
```

This uploads the file to `s3://<bucket>/abc-130k/blueprints/`.

## Observations

Surveying a subset of the episodes surfaced several useful details beyond the dataset card. See [observations.md](observations.md) for the full survey.

## Mapping to Rerun

The table below shows where each source topic lands in the recording.
`<side>` is `left` or `right`; camera topics keep their names (`/top-camera`, `/left-wrist-camera`, …).

| Source                    | Entity path                          | Archetype      |
| ------------------------- | ------------------------------------ | -------------- |
| `/instruction`            | `/instruction`                       | `TextDocument` |
| `/<side>-arm-state`       | `/<side>/arm/state/{q, dq, tau}`     | `Scalars`      |
| `/<side>-arm-action`      | `/<side>/arm/action/q`               | `Scalars`      |
| `/<side>-ee-state`        | `/<side>/gripper/state/{q, dq, tau}` | `Scalars`      |
| `/<side>-ee-action`       | `/<side>/gripper/action/q`           | `Scalars`      |
| `/*-camera`               | same path                            | `VideoStream`  |
| `/*-camera-info`          | same path                            | `Pinhole`      |
| `annotation.mcap` sidecar | `/task/subtask`                      | `StateChange`  |

Rerun APIs demonstrated in this example:

- [`McapReader`](https://ref.rerun.io/docs/python/stable/chunk/#rerun.chunk.McapReader) decodes the episode topics, including the custom protobuf messages, into chunk streams (`convert.py`).
- [`Lenses`](https://rerun.io/docs/concepts/query-and-transform/lenses) turn the raw messages into typed components: `Scalars` for the joint signals, `TextDocument` for the instruction, `StateChange` for the subtask labels (`convert.py`).
- The [blueprint](https://rerun.io/docs/concepts/visualization/blueprints) API composes the default layout, including the per-series legend overrides (`blueprint.py`).
- [`CatalogClient`](https://rerun.io/docs/concepts/query-and-transform/catalog-object-model) registers each episode as a dataset segment and installs the default blueprint (`catalog.py`).
