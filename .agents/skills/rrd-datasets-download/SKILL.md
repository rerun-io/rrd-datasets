---
name: rrd-datasets-download
description:
  "Copy converted Rerun recordings (.rrd) of the rrd-datasets examples from
  the public bucket at https://public.rrd.store to a local folder or to the
  user's own bucket with rclone. Use when the user wants converted LIBERO or
  MolmoAct2 recordings: the whole dataset, a part chosen by suite, task or
  layer, or the sample set."
---

# RRD Datasets: Download Recordings

This skill copies converted recordings from the public bucket at `https://public.rrd.store` to a local folder or to the user's own bucket.
It asks the user what to copy and where, then runs the commands in `references/rclone.md`.
People without a coding agent follow that file by hand, so read it first.

Run every command from the repository root.
Copy nothing before the user confirms the size and time in step 3.

## 1. Ask what to copy

Ask which dataset, LIBERO or MolmoAct2, and which scope: the sample set, a part such as a suite, a task or some layers, or the whole dataset.
For the sample set into `rrds/<folder>/`, suggest `pixi run -e <environment> download-rrd-samples` instead, which needs no rclone.

For a part, download the manifest and look up the values the request names, such as the distinct `task` values.
The column tables are at the end of `references/rclone.md`.
Values differ in small ways, for example MolmoAct2 has both `Spell out Ai2` and `spell out AI2`.
When a request matches several values or none, show the candidates and let the user choose.

## 2. Ask where to copy it

- A local folder: suggest `rrds/<folder>/`, where the example's View and Local Catalog steps read the files.
  Keep the `base` layer in any layer selection, since the register task finds episodes by it.
- A bucket: run `pixi exec rclone listremotes` to show the user's rclone remotes, then ask for the bucket and prefix, such as `my-s3:my-bucket/molmoact2`.
  When the user has no remote, point them to `pixi exec rclone config` and https://rclone.org/docs/ to set one up themselves.
  The bucket must already exist, since the copy does not create it.
  Never ask for keys, and never read the rclone config file.

## 3. Report the size and time

Write the file list, then report the number of episodes and files, the total size, and the rough time from the table in `references/rclone.md`.
When the user does not know their throughput, offer to copy the sample set first and read the average speed from rclone's summary.
Wait for the user's go.

## 4. Copy

The command in `references/rclone.md` is written for an S3-compatible bucket or a local folder.
For another kind of bucket, add the matching flags for that provider, which `pixi exec rclone help flags <backend>` lists.
For example, a GCS bucket with no rclone remote works as `:gcs:<bucket>/<prefix>` with `--gcs-env-auth --gcs-no-check-bucket --gcs-bucket-policy-only`, after the user runs `gcloud auth application-default login`.

Run a copy that ends within a few minutes yourself.
For a longer copy, give the user the command to run in their own terminal, inside `tmux` or `screen`, with `--log-file rrd-copy.log`.

After a local copy into `rrds/<folder>/`, point the user to the README's View and Local Catalog steps.
For another local folder, the register task needs the folder's absolute path in `--rrd-dir`.
