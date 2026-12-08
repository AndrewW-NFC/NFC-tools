# Additional wingbeat frame reuse — December 8, 2026

This follow-up reduces runtime beyond the first December 8 optimization. It
preserves the same detection rules, features, scores, and analysis windows.

## Changes

The accompaniment frame transform now caches low-band energy fractions, maximum
spectral power, upper/lower band amplitudes, ridge locations, and unsmoothed
moving-ridge amplitudes alongside its original spectra, spectral medians, and
masks. Each depends only on one frame. Overlapping windows reuse these values
instead of recomputing ridge searches and multiplying whole spectra by moving
masks. Fixed frequency geometry and band indices are shared read-only.

Smoothing (including symmetric edge padding), detrending, window medians, pulse selection,
and fixed-lobe envelopes still run separately for each window. Window-dependent
measurements are not reused across windows. Acceptance rules and arithmetic
used to calculate the feature values are unchanged.

The generic frame cache no longer copies retained frames immediately before
concatenation copies them again. It takes a view until concatenation releases
the preceding frames. When there are no new frames, including shrinking EOF
windows, it still copies to release the old backing arrays. No in-place mutation
is introduced. A regression test retains previously returned views and checks
that they are unchanged, and that the cache owns its retained arrays after shifts.

At the maximum production window length, the six additional arrays retain
21,952 bytes (about 21.4 KiB). The cache still retains at most 196 accompaniment
frames; this does not accumulate with recording duration. Array headers and
transient transform/concatenation allocations are additional.

## Validation method

The shared [verifier](../wingbeat-runtime-2026-12-08/verify.py) now loads the
baseline frame cache and accompaniment frame transform as well as its feature
extractor. This avoids mixing old and new frame-tuple formats. The baseline for
this report is `bb86141dc30f9e02b98ce02a1924d73129d6576a`, the already optimized
version from the first pass. Historical timing results remain unchanged.

The six repository audio fixtures and four deterministic synthetic inputs are
each checked at gains 0.1, 1, and 3 with leading silence of 0, 0.07, 0.19, and
0.25 seconds. For every scheduled window, all baseline features must exactly
match both uncached and cached updated features. Merged intervals and scores
must match for every variant and timed run. The comparison preserves the
existing misses and false positives; it does not relabel recordings.

Timings use five alternating runs after warming each path, on identical decoded
24 kHz mono float PCM. They measure streaming screening plus candidate conversion,
excluding decoding, input reads, clip exports, and feature-comparison work.
No full project test suite runs concurrently with these timings.

## Results

All 120 gain/alignment variants and 2,874 scheduled windows matched exactly.
Both cached and uncached feature values match the baseline; all merged intervals
and scores match in the variant checks and timed runs.

| Input | Audio seconds | Previous pass (s) | This pass (s) | Less time |
| --- | ---: | ---: | ---: | ---: |
| abrupt-wingbeat.wav | 2.00 | 0.0830 | 0.0729 | 12.2% |
| mute-swan-background.wav | 3.00 | 0.1473 | 0.1281 | 13.1% |
| mute-swan-wings.wav | 2.50 | 0.1133 | 0.0996 | 12.0% |
| reported-wing-miss-purfin.wav | 3.00 | 0.1501 | 0.1318 | 12.2% |
| reported-wing-miss.wav | 3.00 | 0.1468 | 0.1286 | 12.4% |
| robin-strong-sweep.wav | 3.00 | 0.1481 | 0.1295 | 12.5% |
| noise | 3.00 | 0.1486 | 0.1324 | 10.9% |
| pulses | 3.00 | 0.1024 | 0.0931 | 9.2% |
| ridge | 3.00 | 0.1040 | 0.0931 | 10.5% |
| silence | 3.00 | 0.0746 | 0.0561 | 24.7% |

The six recorded fixtures used a further 12.0–13.1% less screening time. Across
all ten inputs, the sum of per-input median times fell by 12.6%. This is a
local summary, not an overnight estimate. See [raw results](results.json) for
individual timings, input hashes, candidates, and environment versions.

## Reproduction

From the repository root, with the baseline revision in local Git history:

```sh
.venv/bin/python docs/evaluations/wingbeat-runtime-2026-12-08/verify.py --baseline bb86141dc30f9e02b98ce02a1924d73129d6576a --output /tmp/wingbeat-cache-runtime.json
.venv/bin/python -m pytest -q tests/test_wingbeat*.py
```

The original verifier default still selects the pre-first-pass revision. Its
`--baseline` argument supports comparisons against the intermediate version.

## Software checks

The full Python suite passed 1,287 tests, with three skips and six known
expected failures. The focused wingbeat suite passed 655 tests with the same
six expected failures.
All 48 browser tests passed. Python reference checks, package compilation,
browser syntax, version/dependency consistency, and diff whitespace checks passed.
The wheel built successfully, and both packaged detector modules match the source.
The verifier's original default baseline also passes a pulsed-ridge compatibility
check with the expanded frame format.

## Limits

The external T7 recordings are unavailable. These short local tests establish
regression equivalence and runtime measurements, not a full-night speedup or
field-identification performance. The known six alignment-sensitive expected
failures remain. No acceptance thresholds, frequency resolution, window spacing,
or runtime dependencies change. No early rejection that would omit diagnostic
feature measurements was introduced.
