# Copy recordings with rclone

These steps copy converted recordings from the public bucket at `https://public.rrd.store` to a local folder or to your own bucket.
Run the commands from the repository root.
The rclone commands need [rclone installed](https://rclone.org/install/).

The commands copy LIBERO.
For another dataset, write its folder name where they say `libero`, and use its pixi environment:

| Dataset   | Folder      | Pixi environment | License files                |
| --------- | ----------- | ---------------- | ---------------------------- |
| HIW-500   | `hiw-500`   | `hiw`            | `LICENSE`, `LICENSE-UNITREE` |
| LIBERO    | `libero`    | `libero`         | `LICENSE`, `NOTICE`          |
| MolmoAct2 | `molmoact2` | `molmo`          | `LICENSE`, `LICENSE-YAM`     |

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
A script that covers every dataset would need its own filter syntax for different columns and kinds of filters (equality, ranges, text).
Edit the `wanted` line to pick files, and the script prints their count and size:

```bash
mkdir -p rrds/libero
curl -fo rrds/libero/manifest.parquet https://public.rrd.store/libero/manifest.parquet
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

Other `wanted` lines:

```python
# Every file, for the whole dataset.
wanted = pc.is_valid(manifest["path"])
# Only the base and urdf layers. Keep `base` for a local copy: the register task finds episodes by it.
wanted = pc.is_in(manifest["layer"], value_set=pa.array(["base", "urdf"]))
# Only the base layer of libero_10.
wanted = pc.and_(pc.equal(manifest["suite"], "libero_10"), pc.equal(manifest["layer"], "base"))
# One MolmoAct2 task.
wanted = pc.equal(manifest["task"], "spell out CVPR")
```

The manifest lists only the recordings and the blueprint, so add the README and the dataset's license files from the table above.
For the whole dataset, add `manifest.parquet` as well:

```bash
printf 'README.md\nLICENSE\nNOTICE\n' >> rrds/files.txt
echo manifest.parquet >> rrds/files.txt  # whole dataset only
```

## 3. Estimate the time

rclone passes every byte through the machine it runs on, so a copy into a bucket downloads and uploads each file there.
The time is about the total size divided by that machine's throughput:

| Machine that runs rclone    | Throughput | Whole HIW-500 (12.2 TB) | Whole LIBERO (47.2 GB) | Whole MolmoAct2 (2.42 TB) |
| --------------------------- | ---------- | ----------------------- | ---------------------- | ------------------------- |
| Home connection, 100 Mbit/s | 10 MB/s    | 14 days                 | 80 minutes             | 3 days                    |
| Office connection, 1 Gbit/s | 100 MB/s   | 34 hours                | 8 minutes              | 7 hours                   |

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

Every manifest has one row per recording file, with these columns:

| Column         | Content                                                                        |
| -------------- | ------------------------------------------------------------------------------ |
| `path`         | File path in the dataset folder, such as `base/episode_00800.rrd`              |
| `bytes`        | File size                                                                      |
| `layer`        | The file's layer, null for the assets and the blueprint                        |
| `recording_id` | Episode id, such as `episode_00800` or `libero_goal/turn_on_the_stove__demo_0` |
| `sample`       | Whether the file is in the example's `rrd_samples.txt`                         |

The HIW-500 layers are `base`, `derived_archetypes`, `urdf`, `odom`, `cameras`, `ir` and `properties`.
Some episodes lack the source data of `derived_archetypes`, `cameras` or `ir`, and have no file in that layer.
Each episode has these properties:

| Column         | Content                                              |
| -------------- | ---------------------------------------------------- |
| `task`         | Task, such as `sweep floor`                          |
| `scene`        | Scene id from the episode's `info.json`, such as `7` |
| `duration_sec` | Episode length in seconds                            |

The LIBERO layers are `base`, `properties`, `urdf` and `cameras`, and each demo has these properties:

| Column        | Content                                                                                    |
| ------------- | ------------------------------------------------------------------------------------------ |
| `suite`       | `libero_10`, `libero_90`, `libero_goal`, `libero_object` or `libero_spatial`               |
| `task`        | Task file name, such as `KITCHEN_SCENE3_turn_on_the_stove`                                 |
| `scene`       | Scene prefix of the task file name, such as `KITCHEN_SCENE3`, empty when the name has none |
| `language`    | Task instruction, such as `turn on the stove`                                              |
| `env_name`    | Simulation environment, such as `Libero_Kitchen_Tabletop_Manipulation`                     |
| `num_samples` | Number of time steps in the demo                                                           |

The MolmoAct2 layers are `base`, `urdf`, `cameras` and `stats`, and each episode has these properties:

| Column          | Content                                    |
| --------------- | ------------------------------------------ |
| `episode_index` | Episode index in the source dataset        |
| `task`          | Task instruction, such as `spell out CVPR` |
| `length`        | Number of frames, at 30 fps                |
