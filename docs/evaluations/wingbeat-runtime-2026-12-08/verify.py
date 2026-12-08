"""Compare the changed accompaniment module with its pre-optimization revision.

Run from the repository root. Decodes local fixtures once, checks every window's
features on gain/alignment variants, then times alternating streaming runs.
"""
from dataclasses import asdict
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter
import types

import numpy as np

from nfc_tools.analyzers import wingbeats as w
from nfc_tools.analyzers import wingbeat_accompaniment as current
from nfc_tools.ffmpeg_locator import ensure_ffmpeg

BASELINE = 'a57e35a6407765f1c2223708197ce2cf57d38dfe'
ROOT = Path(__file__).resolve().parents[3]


def baseline_module(revision=BASELINE):
    source = subprocess.check_output([
        'git', 'show', f'{revision}:src/nfc_tools/analyzers/wingbeat_accompaniment.py',
    ], cwd=ROOT)
    name = 'nfc_tools.analyzers._runtime_baseline'
    module = types.ModuleType(name)
    module.__package__ = 'nfc_tools.analyzers'
    sys.modules[name] = module
    exec(compile(source, f'{revision}/wingbeat_accompaniment.py', 'exec'), module.__dict__)
    frames_source = subprocess.check_output([
        'git', 'show', f'{revision}:src/nfc_tools/analyzers/wingbeat_frames.py',
    ], cwd=ROOT)
    frames = types.ModuleType('nfc_tools.analyzers._runtime_baseline_frames')
    exec(compile(frames_source, f'{revision}/wingbeat_frames.py', 'exec'), frames.__dict__)
    module.FrameCache = frames.FrameCache
    return module


def detect(module, samples):
    original = w.accompaniment_features, w.accompaniment_frames, w.FrameCache
    try:
        w.accompaniment_features = module.accompaniment_features
        w.accompaniment_frames = module.accompaniment_frames
        w.FrameCache = module.FrameCache
        return [asdict(item) for item in w.detect_stream(io.BytesIO(samples.tobytes()), 24000)]
    finally:
        w.accompaniment_features, w.accompaniment_frames, w.FrameCache = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--baseline', default=BASELINE)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    baseline = baseline_module(args.baseline)
    inputs = []
    for path in sorted((ROOT / 'tests/fixtures').glob('*.wav')):
        pcm = subprocess.check_output([
            ensure_ffmpeg(), '-v', 'error', '-nostdin', '-i', str(path),
            '-ac', '1', '-ar', '24000', '-f', 'f32le', '-',
        ])
        inputs.append((path.name, np.frombuffer(pcm, dtype='<f4'), hashlib.sha256(path.read_bytes()).hexdigest()))
    t = np.arange(24000 * 3) / 24000
    noise = np.random.default_rng(53).normal(0, .04, len(t))
    pulses = .03 + np.maximum(0, np.sin(2 * np.pi * 7 * t)) ** 4
    for name, samples in [('noise', noise), ('pulses', noise * pulses),
                          ('ridge', (noise + .2 * np.sin(2 * np.pi * 5432.1 * t)) * pulses),
                          ('silence', np.zeros_like(t))]:
        inputs.append((name, samples.astype('<f4'), None))
    report = dict(baseline=args.baseline, python=platform.python_version(),
                  numpy=np.__version__, platform=platform.platform(), repeats=args.repeats, recordings=[])
    for name, samples, digest in inputs:
        windows = 0
        variants = 0
        for gain in (.1, 1., 3.):
            for padding in (0., .07, .19, .25):
                variant = np.concatenate((np.zeros(round(padding * 24000), dtype='<f4'), samples * gain))
                cache = current.FrameCache(1024, 240, current.accompaniment_frames)
                for offset, chunk, _ in w.analysis_windows(io.BytesIO(variant.tobytes()), 24000):
                    before = [asdict(item) for item in baseline.accompaniment_features(chunk)]
                    after = [asdict(item) for item in current.accompaniment_features(chunk)]
                    cached = [asdict(item) for item in current.accompaniment_features(
                        chunk, frame_cache=cache, offset=round(offset * 24000))]
                    assert before == after == cached, (name, gain, padding, windows)
                    windows += 1
                assert detect(baseline, variant) == detect(current, variant), (name, gain, padding)
                variants += 1
        timings = {'baseline': [], 'optimized': []}
        expected = detect(baseline, samples)
        detect(current, samples)  # Warm both paths before alternating measurements.
        for repeat in range(args.repeats):
            order = [('baseline', baseline), ('optimized', current)]
            for label, module in order[::1 if repeat % 2 == 0 else -1]:
                start = perf_counter()
                actual = detect(module, samples)
                timings[label].append(perf_counter() - start)
                assert actual == expected, name
        before, after = (median(timings[key]) for key in ('baseline', 'optimized'))
        row = dict(recording=name, sha256=digest, audio_seconds=len(samples) / 24000,
                   variants=variants, windows=windows, exact_features=True, exact_cached_features=True, exact_candidates=True,
                   baseline_seconds=before, optimized_seconds=after,
                   reduction_percent=100 * (1 - after / before), timings=timings, candidates=expected)
        report['recordings'].append(row)
        print(f'{name}: {before:.4f}s -> {after:.4f}s ({row["reduction_percent"]:.1f}% less time); {windows} windows exact', flush=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
