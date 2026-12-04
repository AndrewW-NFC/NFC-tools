# BirdNET 3 release upgrade

NFC Tools 0.8.4 uses official BirdNET Analyzer 3.0.0, pinned to release commit
`1c29d8df2ebb6d9a803f08e12977722c9d573fd2`, with `birdnet==1.6.0` and model 3.0.
The previous NFC Tools code used a development Analyzer commit and model preview
3.1 with `birdnet==1.4.0`. This is a new software/model identity, even though both
models are named 3.0.

The normal app retains its settings, port 8765, selected analyzers, schedules,
and output location. The development launcher remains isolated on port 8766.

## Installation and existing recordings

Update NFC Tools, then use **Settings → Install / repair** for BirdNET. The
installer creates `analyzers/birdnet3-release` under the app data directory and
uses `birdnet-models-3.0.0` for downloads. It preserves the preview's
`analyzers/birdnet3` and `birdnet-models`, and BirdNET 2.4's `analyzers/birdnet`.
Allow extra disk space and time for a separate runtime and model downloads.

Finish preview imports with the preserved app, or import recordings into a
fresh output folder with 0.8.4. The new app refuses to resume jobs or reuse results
from a different or unidentified BirdNET version. This also applies when new
recordings would be analyzed into a nightly folder containing older results:
choose a fresh recording/output location for new work after upgrading.
Old results remain available for review. Do not delete version metadata to bypass
the guard.

The confidence threshold and optional 0.25 finch/owl sensitivity thresholds are
retained, but require evaluation with manually reviewed night recordings.
Taxonomy changes may alter eBird matches; review unresolved names before upload.
See the [crosswalk documentation](reference/birdnet-ebird-crosswalk.md).
Wingbeat rules are unchanged by this release.

## Output filenames in Analyzer 3.0

Upstream now combines directory results by default into `BirdNET_SelectionTable.txt`.
The per-recording format is still supported with `--split_tables`. NFC Tools
explicitly passes that flag and invokes BirdNET once per recording, preserving
`<recording-stem>.BirdNET.selection.table.txt` in each recording's results folder.
A two-file test of the actual release confirmed both the default and split modes.
Do not rename a combined table to look like a single-recording table: its times
and rows can cover multiple input files. External scripts should request split
tables or deliberately handle the combined format.

## Returning to the previous preview version

The [preserved December 4 release](https://github.com/AndrewW-NFC/NFC-tools/releases/tag/v0.8.3-preserved-2026-12-04)
is the exact pre-upgrade source at commit `ccaf45b8565d922a58a5a839e842fcadff2575b1`,
including fixes after the original 0.8.3 release. It is a fallback, not a claim of
field-validated accuracy. Existing GitHub releases remain available.

Install this version separately on macOS or Linux:

```bash
git clone --branch v0.8.3-preserved-2026-12-04 --depth 1 https://github.com/AndrewW-NFC/NFC-tools.git nfc-tools-birdnet-preview
cd nfc-tools-birdnet-preview
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/nfc-tools
```

On Windows, use the same clone and `cd` commands, then:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install .
.\.venv\Scripts\nfc-tools.exe
```

Close the other app first: both versions use normal settings and port 8765.
Use separate output folders for new work, and the matching version to finish
existing work. Settings changes are shared; they are not rolled back automatically.

On the development Mac, the preserved source and runnable app are also installed
at `~/Desktop/nfc-tools-birdnet-preview`. Close the new app, then launch:

```bash
~/Desktop/nfc-tools-birdnet-preview/.venv/bin/nfc-tools
```

To return to 0.8.4, close the preview app and run `nfc-tools` normally.
The source archive and pre-upgrade `config.yaml` are backed up at
`~/Library/Application Support/nfc-tools/backups/pre-birdnet-release-2026-12-04/`.
Restoring that configuration would discard later settings changes; it is normally
unnecessary. The older `nfc-tools-previous/` source snapshot in this repository
still represents the separate BirdNET 2.4-era app, not the December 4 preview.

## Validation

See [December 4 release validation](birdnet-3-validation-2026-12-04.md) for actual
checks and limitations. The [November 6 report](birdnet-3-validation-2026-11-06.md)
records earlier preview checks; those results do not establish final-release
compatibility or identification accuracy. Full-night field validation remains
separate work, including detection quality, processing time, and review workload.

Upstream references:

- [Official 3.0.0 release](https://github.com/birdnet-team/BirdNET-Analyzer/releases/tag/v3.0.0)
- [Release migration details](https://birdnet-team.github.io/BirdNET-Analyzer/v3.0.0/breaking-changes.html)
