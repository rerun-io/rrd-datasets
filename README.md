# RRD Datasets

<p align="center">
  <img src="assets/rerun-wordmark-animation.gif" alt="Rerun wordmark" width="500">
</p>

Physical AI teams win by iterating quickly on data composition and modeling while scaling data and compute.

Open datasets are an important part of that process, but they often arrive in different formats and schemas.
Using them effectively can require substantial dataset-specific work before they are ready to feed into training pipelines.

This repository provides examples for converting open-source datasets into the [Rerun file format (`.rrd`)](https://rerun.io/docs/concepts/logging-and-ingestion/rrd-format), making them easier to inspect, combine, and use in training workflows.
Converted datasets are shared via public buckets, with more to come.

Already using `.rrd`? You're in the right place.

New to Rerun? Start with [What is Rerun?](https://rerun.io/docs/overview/what-is-rerun), [How does Rerun work?](https://rerun.io/docs/concepts/how-does-rerun-work), and [A new data layer for robot learning](https://rerun.io/blog/data-layer-for-robot-learning).

## Quickstart

Dependencies are managed with [Pixi](https://pixi.sh). Install it:

    curl -fsSL https://pixi.sh/install.sh | sh

Clone the repository:

    git clone https://github.com/rerun-io/rrd-datasets.git
    cd rrd-datasets

For a quick demo, run an ABC-130k dataset example end to end — download sample episodes, convert them, and open the results in the Rerun Viewer:

    pixi run -e abc demo

Note that the dataset is gated on Hugging Face — accept its terms and authenticate first, see [examples/abc-130k](examples/abc-130k#dataset).

This downloads about 900 MB into `data/`.

Run `pixi task list` to see all available tasks.

### Agent Skills

This repository has two agent skills of its own, in [`.agents/skills/`](.agents/skills):

- [`rrd-datasets-download`](.agents/skills/rrd-datasets-download/SKILL.md) copies converted recordings from `public.rrd.store` to a local folder or to your own bucket.
- [`rrd-datasets-add-example`](.agents/skills/rrd-datasets-add-example/SKILL.md) adds a new dataset example that follows this repository's conventions.

If your agent does not load skills from `.agents/skills/` by itself, point it at the skill's `SKILL.md`.

The examples were built with [Rerun's agent skills](https://github.com/rerun-io/rerun/tree/main/skills), which `rrd-datasets-add-example` also uses.
The set is listed in [`skills-lock.json`](skills-lock.json); install it with:

```bash
npx skills experimental_install
```

## Datasets

Currently supported datasets, with their converted recordings on the public bucket at `public.rrd.store`:

| Dataset                                                     | Domain                        | Input    | Converted recordings                                                   |
| ----------------------------------------------------------- | ----------------------------- | -------- | ---------------------------------------------------------------------- |
| [ABC-130k](examples/abc-130k)                               | Bi-manual arm                 | MCAP     | [link](examples/abc-130k/README.md#converted-recordings)               |
| [HIW-500](examples/hiw-500)                                 | Humanoid                      | MCAP     | [link](examples/hiw-500/README.md#converted-recordings)                |
| [LIBERO](examples/libero)                                   | (Sim) single arm manipulation | HDF5     | [link](examples/libero/README.md#converted-recordings)                 |
| [MolmoAct2-BimanualYAM](examples/molmoact2)                 | Bi-manual arm                 | LeRobot3 | [link](examples/molmoact2/README.md#converted-recordings)              |
| [ABC-Sim — Bottles in Bin](examples/abc-sim/bottles-in-bin) | (Sim) bi-manual manipulation  | LeRobot3 | [link](examples/abc-sim/bottles-in-bin/README.md#converted-recordings) |
| _More to come_                                              |                               |          |                                                                        |

## Repository structure

The repository is organized around self-contained dataset examples, with shared utilities kept alongside them.

    examples/       one directory per dataset — the conversion code
    packages/       shared utilities used by the examples
    blueprints/     each dataset's generated default viewer layout (gitignored)
    data/           created locally by the tasks  (gitignored)
    rrds/           downloads and converted recordings (gitignored)

The [ABC-Sim bottles example](examples/abc-sim/bottles-in-bin) starts with converted recordings and uses the `abc` environment.
Each conversion example is a small Python package:

    examples/<dataset>/
        README.md       source, license, mapping to Rerun, how to run
        <dataset>/      the conversion code: download.py, convert.py, blueprint.py, catalog.py, …
        tests/

It registers its pixi tasks in `pixi.toml` and generates its default blueprint under `blueprints/<dataset>/`.

## How it works

Each conversion example follows the same pipeline.
If you only need the data, skip the conversion: download the converted recordings and start at the Viewer.

    📥 Download a sample of the source dataset
          ↓
    🔄 Convert it to .rrd and generate a blueprint
          ↓
    👀 Inspect the recordings in the Rerun Viewer   ← 📦 or start here with the converted recordings
          ↓
    🗄️ Serve the recordings and register them to a catalog
          ↓
    🔎 Query the catalog for your curation/training

Each stage is a pixi task of the same name, run in the dataset's environment. For example:

```sh
pixi run -e abc download
pixi run -e abc convert
pixi run -e <env> <stage>      # blueprint, register, …
```

To start from the converted recordings, download a sample set with the rclone command in the example's README, such as [LIBERO](examples/libero/README.md#converted-recordings).
For a whole dataset or any part of it, ask your coding agent to use the `rrd-datasets-download` skill.

The examples intentionally favor readable conversion code over abstraction.

## License

Code in this repository is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.

Individual datasets retain their original licenses.
See each dataset's README for source and licensing information.
