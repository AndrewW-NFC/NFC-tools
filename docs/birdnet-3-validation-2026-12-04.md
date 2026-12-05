# Official BirdNET 3.0 integration validation — December 4, 2026

I validated NFC Tools 0.8.4 on an Apple Silicon Mac in the normal app profile,
following explicit authorization to perform this upgrade during the project hold.
This establishes software compatibility on the checked paths, not field accuracy.
The January 10 field-baseline review remains separate work.

## Software and preservation

- Official Analyzer 3.0.0 release commit:
  `1c29d8df2ebb6d9a803f08e12977722c9d573fd2`; library `birdnet==1.6.0`.
- Fresh managed Python 3.11 installation in `analyzers/birdnet3-release` succeeded.
  Source URL and both installed package versions passed the provenance check.
- First inference downloaded new models into `birdnet-models-3.0.0`.
  Previous `birdnet3`, `birdnet-models`, and BirdNET 2.4 assets were retained.
- The exact previous source, commit `ccaf45b8565d922a58a5a839e842fcadff2575b1`,
  is preserved at `v0.8.3-preserved-2026-12-04` with a GitHub release.
  A separately installed local preview app imports its own packaged code and
  successfully locates its original preview runtime.
- The main `nfc` command reports 0.8.4. Updating its installed metadata exposed a
  pre-existing dangling `nfc-tools-dev` launcher symlink; its target was recorded
  in the backup and the normal package launcher restored during installation.
- Configuration SHA-256 matches the pre-upgrade backup. No microphone recording
  or scheduled recording was started for these checks.

## Automated and application checks

- Full Python suite: **1,286 passed, 3 skipped, 6 expected failures**.
- Browser JavaScript tests: **48 passed**; script syntax checks passed.
- Ruff reference/unused-import checks, dependency-name checks, four release-version
  checks, and wheel build passed.
- Dashboard, Settings, Schedule, and Import Recordings returned HTTP 200 through
  the app's test client using the normal profile. These checks do not exercise
  every interactive browser action or physical microphone behavior.
- Regression tests cover old-version refusal, separate environment/cache paths,
  exact installation provenance, result parsing, clip export, sensitivity rules,
  taxonomy, import recovery, and simulated recording lifecycle behavior.
- Initial Windows CI exposed line-ending conversion of the new audit JSON,
  causing its checksum reproduction test to fail. Git attributes now preserve
  LF bytes for every versioned BirdNET taxonomy audit, as for the crosswalk files.
- The [taxonomy audit](evaluations/birdnet-ebird-taxonomy-2026-12-04/README.md)
  verifies all 11,725 final labels, preserves preview-only names, and leaves
  11 final bird names for review. Crosswalk regeneration is reproducible.

## Real-audio checks

All audio was copied into new output folders; no existing analysis was rewritten.
Tests used latitude 50, longitude 10. This test location was applied only to the
in-memory test configuration, not the user's saved settings.

| Input | Settings | Outcome | Elapsed |
| --- | --- | --- | --- |
| Mute Swan wings fixture | Seasonal week 43, confidence 0.5 | Success; zero retained detections | 103.95 s, including first model downloads |
| Mute Swan background fixture | Year-round, confidence 0.5 | Success; zero retained detections | 1.57 s |
| Robin strong-sweep fixture | Year-round, confidence 0.1, both sensitivity groups enabled | Success; zero retained detections | 1.71 s |
| Official release's `birdnet_analyzer/example/soundscape.wav` | Year-round, confidence 0.1, both sensitivity groups enabled | Full session success; two review clips and eBird export files | 4.93 s |

The positive run exercised real inference, CSV/Raven parsing, clip creation,
export generation, and checkpointing. Both same-process and separate-process
resume preserved analyzer output hashes and modification times. No eBird checklist
was uploaded. Detections were not manually confirmed; these results do not
measure recall, precision, or calibrated confidence. Timings are one-off checks,
not a controlled comparison with the preview or BirdNET 2.4.

Local audio, output files, install logs, and machine-readable evidence are under
`~/Desktop/nfc-tools-release-check-2026-12-04/`. Source/configuration backup is in
`~/Library/Application Support/nfc-tools/backups/pre-birdnet-release-2026-12-04/`.

## Output filename compatibility check

A separate two-file directory test used the actual release CLI with copies of
the official soundscape, without mocking inference. With default output options,
it wrote one `BirdNET_SelectionTable.txt`. With `--split_tables`, it wrote
`first.BirdNET.selection.table.txt` and `second.BirdNET.selection.table.txt`,
with no combined table. NFC Tools already passes `--split_tables`, and its
regression test asserts that flag. Evidence is in `output-filenames/` under
the local validation folder. Per-file naming remains supported; the default
changed. No additional adapter change was needed for this issue.

## Remaining validation

Representative manually reviewed nights, confidence calibration, overnight
recording with the intended microphone, processing throughput, review workload,
and fresh real-analyzer installations on Windows/Linux remain untested by this
upgrade. Automated cross-platform application tests do not install the analyzer
or replace these field checks. The featured release and preserved fallback are
both experimental NFC Tools versions; the official status of BirdNET does not
establish NFC Tools' field performance.
