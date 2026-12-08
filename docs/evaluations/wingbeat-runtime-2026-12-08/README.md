# Wingbeat runtime reuse — December 8, 2026

This change removes redundant accompaniment calculations without changing any
acceptance rule, window schedule, frequency resolution, score, or interval merge.
The user lifted the project hold on December 8; `AGENTS.md` records that change.

## Implementation

- Limit autocorrelation calculation to the range needed by the rhythm-peak
  search, including both neighbors of each possible peak. The selected second-period
  correlation is still computed separately with the same arithmetic.
- Share the ridge, fixed residual region, masks, noise envelope, and detrended
  noise between the moving-ridge and fixed-lobe routes for each upper band.
  Retain at most two entries, local to one window; release each on reuse.
- Compute the maximum spectral power per frame once per window rather than
  again for each qualifying route.

The profile of the six concatenated local audio fixtures recorded about 98,000
calls to `_correlation`; accompaniment feature extraction accounted for most of
the screening time. This motivated removing unused calculations rather than
changing the audio or scanning fewer windows. The existing FFT cache remains.

## Comparison method

`verify.py` loads the previous accompaniment module from Git revision
`a57e35a6407765f1c2223708197ce2cf57d38dfe`. It compares every accompaniment feature
against the updated module, and substitutes each version's feature extractor
into the otherwise unchanged streaming detector to compare merged intervals and
scores. Frame transforms and acceptance functions are unchanged by this update.

The inputs are six repository WAV fixtures and four deterministic synthetic
signals (noise, broadband pulses, pulsed ridge, and silence). Each input is
checked at gains 0.1, 1, and 3, crossed with leading silence of 0, 0.07, 0.19,
and 0.25 seconds. No clipping is introduced. These are correlated variants,
not independent field recordings. Both implementations use identical decoded
24 kHz mono float PCM. Window-feature comparison uses uncached extraction;
streaming comparison and timings use the production frame cache.

Timing uses five alternating runs per implementation after warming both paths.
It includes streaming screening and candidate conversion, excluding FFmpeg,
file reads, feature comparisons, and clip/output writing. The report records
individual timings, medians, recording hashes, and Python/NumPy/platform versions.

## Results

All 120 gain/alignment variants and 2874 window-feature comparisons matched exactly.
Merged detection intervals and scores matched in every comparison and timed run.

| Input | Audio seconds | Before (s) | After (s) | Less time |
| --- | ---: | ---: | ---: | ---: |
| abrupt-wingbeat.wav | 2.00 | 0.0970 | 0.0837 | 13.7% |
| mute-swan-background.wav | 3.00 | 0.1764 | 0.1525 | 13.5% |
| mute-swan-wings.wav | 2.50 | 0.1331 | 0.1132 | 15.0% |
| reported-wing-miss-purfin.wav | 3.00 | 0.1781 | 0.1525 | 14.4% |
| reported-wing-miss.wav | 3.00 | 0.1767 | 0.1514 | 14.3% |
| robin-strong-sweep.wav | 3.00 | 0.1761 | 0.1508 | 14.3% |
| noise | 3.00 | 0.1771 | 0.1502 | 15.2% |
| pulses | 3.00 | 0.1191 | 0.1048 | 12.0% |
| ridge | 3.00 | 0.1172 | 0.1029 | 12.2% |
| silence | 3.00 | 0.1035 | 0.0768 | 25.7% |

The six recorded fixtures used 13.5–15.0% less screening time. Across all ten
inputs, the sum of per-input median times fell by 14.8%. This is a local
summary, not a weighted estimate for an overnight recording. See [raw results](results.json).

## Reproduction

From the repository root, with the baseline revision in local Git history:

```sh
.venv/bin/python docs/evaluations/wingbeat-runtime-2026-12-08/verify.py --output /tmp/wingbeat-runtime.json
.venv/bin/python -m pytest -q tests/test_wingbeat*.py
```

The verifier reads only repository fixtures and does not need the external T7
drive. It restores the production function after each comparison. Synthetic
signals use seed 53 and three seconds at 24 kHz.

## Software checks

The full Python suite passed 1,286 tests, with three skips and six known
expected failures. The focused wingbeat suite passed 654 tests with the same
six expected failures.
All 48 browser tests passed, as did Python reference checks, compilation,
browser syntax checks, version/dependency consistency, and diff whitespace checks.
An isolated wheel build succeeded; its packaged detector source matches the
working source. The initial non-isolated build lacked the local Hatchling build
backend; the normal isolated build supplied it without changing runtime dependencies.

## Limits

The T7 field archive was unavailable. These measurements establish local
regression equivalence and short-input runtime improvements, not a full-night
speedup or new identification accuracy. Existing false positives and misses,
including six expected-failure alignment tests, remain. Broader recorded-audio
comparisons can follow when the drive is available. No new runtime dependency
or user setting is introduced.
