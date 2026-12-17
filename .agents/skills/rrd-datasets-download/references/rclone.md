# Copy recordings with rclone

These steps copy converted recordings from the public bucket at `https://public.rrd.store` to a local folder or to your own bucket.
Run the commands from the repository root.
The rclone commands need [rclone installed](https://rclone.org/install/).

The commands below copy LIBERO.
For another dataset, replace `libero` in paths with the dataset's folder name, and in `pixi run -e libero` with its pixi environment.
Both are in the dataset's section under [Datasets](#datasets).

## 1. Pick a destination

- A local folder, such as `rrds/libero`, where the example's View and Local Catalog steps read the files.
- Your own bucket, through an rclone remote you set up with `rclone config` (see the [rclone docs](https://rclone.org/docs/)).
  Write it as `<remote>:<bucket>/<prefix>`, such as `my-s3:my-bucket/libero`.

## 2. Write the file list

The bucket cannot be listed, so rclone copies the files named in `rrds/files.txt`.

For the sample set, copy the example's list, which also names the README and the license files:

```bash
mkdir -p rrds
cp examples/libero/rrd_samples.txt rrds/files.txt
```

For the whole dataset or a part of it, download the manifest, which lists every recording file with its size and episode properties (see [Manifest columns](#manifest-columns)).
The script below is an example to adapt for each request.
Edit the `wanted` line to pick files, and the script prints their count and size:

```bash
mkdir -p rrds/libero
curl -f -o rrds/libero/manifest.parquet https://public.rrd.store/libero/manifest.parquet
pixi run -e libero python - > rrds/files.txt <<'EOF'
import sys

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

manifest = pq.read_table("rrds/libero/manifest.parquet")
wanted = pc.equal(manifest["suite"], "libero_10")
# The assets and the blueprint, which every episode needs. `or_kleene` keeps them, though `wanted` is null there.
shared = pc.is_null(manifest["layer"])
selected = manifest.filter(pc.or_kleene(wanted, shared))
print("\n".join(selected["path"].to_pylist()))
print(f"{selected.num_rows} files, {pc.sum(selected['bytes']).as_py() / 1e9:.1f} GB", file=sys.stderr)
EOF
```

Other `wanted` lines that work for every dataset:

```python
# Every file, for the whole dataset.
wanted = pc.is_valid(manifest["path"])
# Only the base and urdf layers. Keep `base` for a local copy: the register task finds episodes by it.
wanted = pc.is_in(manifest["layer"], value_set=pa.array(["base", "urdf"]))
```

Each dataset's section under [Datasets](#datasets) has more.

The manifest does not list the README and the license files, so add them.
For ABC-Sim bottles, the README includes the attribution and license link, so add only `README.md` in place of the three LIBERO files below.
Each dataset's license files are in its section under [Datasets](#datasets).
For the whole dataset, add `manifest.parquet` as well:

```bash
printf 'README.md\nLICENSE\nNOTICE\n' >> rrds/files.txt
echo manifest.parquet >> rrds/files.txt  # whole dataset only
```

## 3. Estimate the time

rclone passes every byte through the machine it runs on, so a copy into a bucket downloads and uploads each file there.
The time is about the total size divided by that machine's throughput.
For example, at 100 MB/s, the speed of a 1 Gbit/s connection, each TB takes about 3 hours.
To measure your throughput, copy the sample set first and read the average speed in rclone's summary.
Measure on a cloud machine too: it is not always faster than an office connection.

Downloads from `public.rrd.store` are free.
The destination's provider may bill storage and one write request per file, and a cloud machine may bill the upload as outbound traffic.

## 4. Copy

```bash
rclone copy :http:libero <destination> --http-url https://public.rrd.store \
  --files-from rrds/files.txt --no-traverse --size-only --s3-no-check-bucket \
  --transfers 32 --progress
```

- `--no-traverse`: the bucket cannot be listed, and without this flag rclone tries to list it and fails with `directory not found`.
- `--s3-no-check-bucket`: stops rclone from trying to create the destination bucket.
  Without the flag, the copy fails when your key has no permission to create buckets, or when the bucket is in an S3 account-regional namespace.
  Create the bucket before you copy.
  Destinations other than S3-compatible buckets ignore the flag.
- `--size-only`: files already at the destination with the same size are skipped.
  Running the command again resumes an interrupted copy, and transfers nothing once the copy is complete.

For a long copy, run it inside `tmux` or `screen`, and add `--log-file rrd-copy.log`.

The files keep their bucket paths under the destination.
In `rrds/libero/`, the example's View and Local Catalog steps work on them unchanged.

## Manifest columns

Every manifest has one row per recording file, with these file columns:

| Column         | Content                                                                        |
| -------------- | ------------------------------------------------------------------------------ |
| `path`         | File path in the dataset folder, such as `base/episode_00800.rrd`              |
| `bytes`        | File size                                                                      |
| `layer`        | The file's layer, null for the assets and the blueprint                        |
| `recording_id` | Episode id, such as `episode_00800` or `libero_goal/turn_on_the_stove__demo_0` |
| `sample`       | Whether the file is in the example's `rrd_samples.txt`                         |

After these columns, each manifest has the episode's properties, the same on every row of one episode.
They let you pick episodes, such as the episodes of one task, before you download anything.
Each dataset's section below lists its properties.

## Datasets

### ABC-130k

The recordings are in the `abc-130k` folder of the bucket, 59.3 TB in total.
The pixi environment is `abc`, and the license files are `LICENSE` and `LICENSE-YAM`.
A whole copy takes days (see step 3).
You can copy everything at once, or split it into several copies, for example one layer folder per copy.

For a local copy, use `rrds/abc-130k-r2` as the destination, since the downloadable `.rrd` files differ from what the example writes to `rrds/abc-130k`.
The example's View and Local Catalog steps do not apply to these recordings.
View them with the command under Converted Recordings in `examples/abc-130k/README.md`.

The layers are `base`, `annotation`, `joints`, `urdf` and `video_gop10_640x480`.
Only the episodes with subtask labels have an `annotation` file.
`video_gop10_640x480` is optional: it holds the three cameras re-encoded for viewing, at 640×480 with a keyframe every 10 frames.
It takes 36.4 TB of the 59.3 TB, and the dataset is complete without it, since the base layer keeps the source video.

The manifest has these properties for each episode:

| Column           | Content                                                    |
| ---------------- | ---------------------------------------------------------- |
| `task`           | Task, such as `fold_and_stack_the_t_shirts`                |
| `split`          | `train` or `val`                                           |
| `station`        | Recording station: `OAK`, `RealSense`, `ZED-X` or `decxin` |
| `duration_sec`   | Episode length in seconds                                  |
| `has_annotation` | Whether the episode has subtask labels                     |

Example `wanted` lines:

```python
# One layer folder.
wanted = pc.equal(manifest["layer"], "base")
# Every layer except the optional video layer.
wanted = pc.not_equal(manifest["layer"], "video_gop10_640x480")
```

### HIW-500

The recordings are in the `hiw-500` folder of the bucket, 12.2 TB in total.
The pixi environment is `hiw`, and the license files are `LICENSE` and `LICENSE-UNITREE`.

The layers are `base`, `derived_archetypes`, `urdf`, `odom`, `cameras`, `ir` and `properties`.
Some episodes have no `derived_archetypes`, `cameras` or `ir` file, because the source episode lacks that data.

The manifest has these properties for each episode:

| Column         | Content                                              |
| -------------- | ---------------------------------------------------- |
| `task`         | Task, such as `sweep floor`                          |
| `scene`        | Scene id from the episode's `info.json`, such as `7` |
| `duration_sec` | Episode length in seconds                            |

Example `wanted` line:

```python
# One task.
wanted = pc.equal(manifest["task"], "sweep floor")
```

### LIBERO

The recordings are in the `libero` folder of the bucket, 47.2 GB in total.
The pixi environment is `libero`, and the license files are `LICENSE` and `NOTICE`.

The layers are `base`, `properties`, `urdf` and `cameras`.

The manifest has these properties for each demo:

| Column        | Content                                                                                    |
| ------------- | ------------------------------------------------------------------------------------------ |
| `suite`       | `libero_10`, `libero_90`, `libero_goal`, `libero_object` or `libero_spatial`               |
| `task`        | Task file name, such as `KITCHEN_SCENE3_turn_on_the_stove`                                 |
| `scene`       | Scene prefix of the task file name, such as `KITCHEN_SCENE3`, empty when the name has none |
| `language`    | Task instruction, such as `turn on the stove`                                              |
| `env_name`    | Simulation environment, such as `Libero_Kitchen_Tabletop_Manipulation`                     |
| `num_samples` | Number of time steps in the demo                                                           |

Example `wanted` line:

```python
# Only the base layer of libero_10.
wanted = pc.and_(pc.equal(manifest["suite"], "libero_10"), pc.equal(manifest["layer"], "base"))
```

### MolmoAct2

The recordings are in the `molmoact2` folder of the bucket, 2.42 TB in total.
The pixi environment is `molmo`, and the license files are `LICENSE` and `LICENSE-YAM`.

The layers are `base`, `urdf`, `cameras` and `stats`.

The manifest has these properties for each episode:

| Column          | Content                                    |
| --------------- | ------------------------------------------ |
| `episode_index` | Episode index in the source dataset        |
| `task`          | Task instruction, such as `spell out CVPR` |
| `length`        | Number of frames, at 30 fps                |

Example `wanted` line:

```python
# One task.
wanted = pc.equal(manifest["task"], "spell out CVPR")
```

### ABC-Sim — Bottles in Bin

The recordings are in `abc-sim/bottles-in-bin` (22.87 GB).
Use `rrds/abc-sim/bottles-in-bin` for local downloads.
Use the `abc` Pixi environment to read the manifest and view the recordings.
The bucket's `README.md` includes attribution and the license link.
Add only `README.md` alongside the recordings and, for a full copy, `manifest.parquet`.

The three layers are `base`, `sim_state`, and `warp_rm_scores`.
The original dataset lacks full simulator state for episodes 2264 and 2344, so these episodes have no `sim_state` layer.
The sample set contains episodes 172, 274, and 1707 (23.7 MB).

The manifest has these properties for each episode:

| Column                        | Content                                    |
| ----------------------------- | ------------------------------------------ |
| `episode_index`               | Episode index in the source release        |
| `split`                       | `train_sim`                                |
| `frame_count`                 | Number of frames in the episode            |
| `fps`                         | Frame rate in Hz (30)                      |
| `bottle_count`                | Number of bottles in the scene (2–6)       |
| `source_renderer`             | `mjwarp` or `mjgl`                         |
| `source_full_state_available` | Whether the episode has a `sim_state` file |

To copy every layer of the six-bottle episodes, use this filter.

```python
wanted = pc.equal(manifest["bottle_count"], 6)
```
