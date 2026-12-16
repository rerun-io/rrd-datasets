# Copy recordings with rclone

These steps copy converted recordings from the public bucket at `https://public.rrd.store` to a local folder or to your own bucket.
Run the commands from the repository root.

The commands below copy LIBERO.
For another dataset, replace `libero` in paths with the dataset's folder name, and in `pixi run -e libero` with its pixi environment.
Both are in the dataset's section under [Datasets](#datasets).

## 1. Set up rclone

[Install rclone](https://rclone.org/install/), then add the public bucket as a remote named `rrd-store`.
It needs no credentials:

```bash
rclone config create rrd-store s3 provider=Other endpoint=https://public.rrd.store
```

`datasets` is the bucket name, and each dataset has a folder in it.
To look around, list a folder:

```bash
rclone lsf rrd-store:datasets/libero
```

## 2. Pick a destination

- A local folder, such as `rrds/libero`, where the example's View and Local Catalog steps read the files.
- Your own bucket, through an rclone remote you set up with `rclone config` (see the [rclone docs](https://rclone.org/docs/)).
  Write it as `<remote>:<bucket>/<prefix>`, such as `my-s3:my-bucket/libero`.

## 3. Pick what to copy

| To copy           | Source                              | Filters                                                                |
| ----------------- | ----------------------------------- | ---------------------------------------------------------------------- |
| The sample set    | `rrd-store:datasets/samples/libero` | None                                                                   |
| The whole dataset | `rrd-store:datasets/libero`         | None                                                                   |
| Some layers       | `rrd-store:datasets/libero`         | `--include "/{*,assets/**,blueprints/**}" --include "/{base,urdf}/**"` |
| A suite or task   | `rrd-store:datasets/libero`         | `--include "/{*,assets/**,blueprints/**}" --include "/*/libero_10/**"` |
| Anything else     | `rrd-store:datasets/libero`         | A [file list from the manifest](#choose-files-by-episode-properties)   |

The first `--include` matches the files that belong to every episode: the assets, the blueprint, and the README, license files and manifest at the top of the folder.
Keep it in every filtered copy.

The sections under [Datasets](#datasets) have patterns for the file names, where those name the task.
In a pattern, `*` stands for any part of one folder or file name, and `**` for everything below a folder.
The first folder in a pattern is the layer, so `/*/` matches every layer.
Keep the `base` layer for a local copy: the register task finds episodes by it.

### Choose files by episode properties

File names do not say everything about an episode, such as how long it is.
The dataset's manifest does: it lists every recording file with its size and episode properties (see [Manifest columns](#manifest-columns)).
The script below writes the files to copy to `rrds/files.txt`.
It is an example to adapt: edit the `wanted` line to pick files, and the script prints their count and size.

```bash
mkdir -p rrds/libero
rclone copy rrd-store:datasets/libero/manifest.parquet rrds/libero
pixi run -e libero python - > rrds/files.txt <<'EOF'
import sys

import pyarrow.compute as pc
import pyarrow.parquet as pq

manifest = pq.read_table("rrds/libero/manifest.parquet")
wanted = pc.less(manifest["num_samples"], 100)
# The assets and the blueprint, which every episode needs. `or_kleene` keeps them, though `wanted` is null there.
shared = pc.is_null(manifest["layer"])
selected = manifest.filter(pc.or_kleene(wanted, shared))
print("\n".join(selected["path"].to_pylist()))
print(f"{selected.num_rows} files, {pc.sum(selected['bytes']).as_py() / 1e9:.1f} GB", file=sys.stderr)
EOF
```

The manifest does not list the README and the license files, so add them.
Each dataset's license files are in its section under [Datasets](#datasets):

```bash
printf 'README.md\nLICENSE\nNOTICE\n' >> rrds/files.txt
```

Then use `--files-from rrds/files.txt --no-traverse` as the filters.
`--no-traverse` makes rclone look up only the files in the list.

## 4. Check the size and time

`rclone size` takes the same source and filters as the copy, and prints the number of files and their total size:

```bash
rclone size rrd-store:datasets/libero --include "/{*,assets/**,blueprints/**}" --include "/*/libero_10/**"
```

For a file list, the script already printed both.

rclone passes every byte through the machine it runs on, so a copy into a bucket downloads and uploads each file there.
The time is about the total size divided by that machine's throughput.
For example, at 100 MB/s, the speed of a 1 Gbit/s connection, each TB takes about 3 hours.
To measure your throughput, copy the sample set first and read the average speed in rclone's summary.
Measure on a cloud machine too: it is not always faster than an office connection.

Downloads from `public.rrd.store` are free.
The destination's provider may bill storage and one write request per file, and a cloud machine may bill the upload as outbound traffic.

## 5. Copy

```bash
rclone copy <source> <destination> <filters> \
  --size-only --s3-no-check-bucket --transfers 32 --progress
```

- `--size-only`: files already at the destination with the same size are skipped.
  Running the command again resumes an interrupted copy, and transfers nothing once the copy is complete.
- `--s3-no-check-bucket`: stops rclone from trying to create the destination bucket.
  Without the flag, the copy fails when your key has no permission to create buckets, or when the bucket is in an S3 account-regional namespace.
  Create the bucket before you copy.
  Destinations other than S3-compatible buckets ignore the flag.

For a long copy, run it inside `tmux` or `screen`, and add `--log-file rrd-copy.log`.

The files keep their paths under the source folder.
In `rrds/libero/`, the example's View and Local Catalog steps work on them unchanged.

## Manifest columns

Every manifest has one row per recording file, with these file columns:

| Column         | Content                                                                        |
| -------------- | ------------------------------------------------------------------------------ |
| `path`         | File path in the dataset folder, such as `base/episode_00800.rrd`              |
| `bytes`        | File size                                                                      |
| `layer`        | The file's layer, null for the assets and the blueprint                        |
| `recording_id` | Episode id, such as `episode_00800` or `libero_goal/turn_on_the_stove__demo_0` |
| `sample`       | Whether the file is in the sample set                                          |

After these columns, each manifest has the episode's properties, the same on every row of one episode.
They let you pick episodes, such as the episodes of one task, before you download anything.
Each dataset's section below lists its properties.

## Datasets

### ABC-130k

The recordings are in the `abc-130k` folder of the bucket, 59.3 TB in total.
The pixi environment is `abc`, and the license files are `LICENSE` and `LICENSE-YAM`.
A whole copy takes days (see step 4).
You can copy everything at once, or split it into several copies, for example one layer folder per copy.

For a local copy, use `rrds/abc-130k-r2` as the destination, since the downloadable `.rrd` files differ from what the example writes to `rrds/abc-130k`.
The example's View and Local Catalog steps do not apply to these recordings.
View them with the command under Converted Recordings in `examples/abc-130k/README.md`.

The layers are `base`, `annotation`, `joints`, `urdf` and `video_gop10_640x480`.
Only the episodes with subtask labels have an `annotation` file.
`video_gop10_640x480` is optional: it holds the three cameras re-encoded for viewing, at 640×480 with a keyframe every 10 frames.
It takes 36.4 TB of the 59.3 TB, and the dataset is complete without it, since the base layer keeps the source video.

Example filters:

```bash
# Every layer except the optional video layer.
--exclude "/video_gop10_640x480/**"
# One task.
--include "/{*,assets/**,blueprints/**}" --include "/*/fold_and_stack_the_t_shirts__*"
# One task, without the optional video layer.
--include "/{*,assets/**,blueprints/**}" --include "/{base,annotation,joints,urdf}/fold_and_stack_the_t_shirts__*"
```

The manifest has these properties for each episode:

| Column           | Content                                                    |
| ---------------- | ---------------------------------------------------------- |
| `task`           | Task, such as `fold_and_stack_the_t_shirts`                |
| `split`          | `train` or `val`                                           |
| `station`        | Recording station: `OAK`, `RealSense`, `ZED-X` or `decxin` |
| `duration_sec`   | Episode length in seconds                                  |
| `has_annotation` | Whether the episode has subtask labels                     |

Example `wanted` line:

```python
# One recording station.
wanted = pc.equal(manifest["station"], "ZED-X")
```

### HIW-500

The recordings are in the `hiw-500` folder of the bucket, 12.2 TB in total.
The pixi environment is `hiw`, and the license files are `LICENSE` and `LICENSE-UNITREE`.

The layers are `base`, `derived_archetypes`, `urdf`, `odom`, `cameras`, `ir` and `properties`.
Some episodes have no `derived_archetypes`, `cameras` or `ir` file, because the source episode lacks that data.
File names write the task with capitals and hyphens, so `sweep floor` is `Sweep-Floor`.

Example filter:

```bash
# One task.
--include "/{*,assets/**,blueprints/**}" --include "/*/Sweep-Floor__*"
```

The manifest has these properties for each episode:

| Column         | Content                                              |
| -------------- | ---------------------------------------------------- |
| `task`         | Task, such as `sweep floor`                          |
| `scene`        | Scene id from the episode's `info.json`, such as `7` |
| `duration_sec` | Episode length in seconds                            |

Example `wanted` line:

```python
# Episodes shorter than a minute.
wanted = pc.less(manifest["duration_sec"], 60)
```

### LIBERO

The recordings are in the `libero` folder of the bucket, 47.2 GB in total.
The pixi environment is `libero`, and the license files are `LICENSE` and `NOTICE`.

The layers are `base`, `properties`, `urdf` and `cameras`.
Each layer has one folder per suite.

Example filters:

```bash
# One suite.
--include "/{*,assets/**,blueprints/**}" --include "/*/libero_10/**"
# One task.
--include "/{*,assets/**,blueprints/**}" --include "/*/*/KITCHEN_SCENE3_turn_on_the_stove__*"
```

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
# One scene.
wanted = pc.equal(manifest["scene"], "KITCHEN_SCENE3")
```

### MolmoAct2

The recordings are in the `molmoact2` folder of the bucket, 2.42 TB in total.
The pixi environment is `molmo`, and the license files are `LICENSE` and `LICENSE-YAM`.

The layers are `base`, `urdf`, `cameras` and `stats`.
The file names have only the episode index, so choose tasks with the manifest.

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
