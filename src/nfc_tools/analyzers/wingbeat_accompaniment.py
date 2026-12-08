"""Experimental pulse-linked energy around spectral ridges; not a species ID."""

# Role: Provides spectral and rhythmic support checks for wingbeat candidate windows.
# Dependencies: NumPy computes features; wingbeat_frames supplies reusable frame
# calculations.
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .wingbeat_frames import FrameCache

ANALYSIS_RATE = 24000
# The interior band keeps stronger sounds near 2 kHz or 3.7 kHz from
# monopolizing the 1800–4000 Hz ridge tracker and hiding mid-band wing pulses.
SEARCH_BANDS = ((700, 2200), (1800, 4000), (2200, 3500), (3500, 6500), (6000, 9500))
# Fixed 24 kHz / 1024-point geometry, shared by frame and window calculations.
_FREQUENCY = np.fft.rfftfreq(1024, 1 / ANALYSIS_RATE)
_BINS = np.arange(len(_FREQUENCY))[None, :]
_MIDDLE_BAND = (_FREQUENCY >= 6500) & (_FREQUENCY < 8000)
_UPPER_BAND = (_FREQUENCY >= 8000) & (_FREQUENCY < 9500)
_LOWER_BAND = (_FREQUENCY >= 3500) & (_FREQUENCY < 6500)
_SEARCH_INDICES = tuple(np.flatnonzero((_FREQUENCY >= lower) & (_FREQUENCY < upper))
                        for lower, upper in SEARCH_BANDS)
for _array in (_FREQUENCY, _BINS, _MIDDLE_BAND, _UPPER_BAND, _LOWER_BAND, *_SEARCH_INDICES):
    _array.flags.writeable = False

MIN_LOW_BAND_FRACTION = .005
MIN_RIDGE_PROMINENCE = 16.0
MIN_PULSE_EXCESS_FLATNESS = .30
MIN_LOCAL_RIDGE_PROMINENCE = 5.0
MIN_DOMINANT_RIDGE_SHARE = .01
MAX_CALL_LOW_BAND_FRACTION = .0005
MAX_STRONG_SWEEP_LOW_BAND_FRACTION = .001


@dataclass(frozen=True)
class AccompanimentFeatures:
    lower_hz: int
    upper_hz: int
    periodicity: float
    repeat_periodicity: float
    modulation: float
    noise_coherence: float
    noise_contrast: float
    noise_ratio: float
    ridge_share: float
    residual_bins: float
    pulse_count: int
    peak_envelope: float
    noise_center_hz: float
    low_band_fraction: float
    ridge_prominence: float
    pulse_excess_flatness: float
    pulse_lobe_width_hz: float = 0.
    pulse_lobe_effective_width_hz: float = 0.
    upper_pulse_dominance: float = 0.
    upper_pulse_coherence: float = 0.
    upper_pulse_contrast: float = 0.
    lower_pulse_coherence: float = 0.
    pulse_centroid_range_hz: float = 0.
    pulse_width_ratio: float = 1.
    fixed_lobe_envelope: bool = False


def _motion_power(samples: np.ndarray) -> np.ndarray:
    frames = np.lib.stride_tricks.sliding_window_view(samples, 512)[::120]
    return np.abs(np.fft.rfft(frames * np.hanning(512), axis=1)) ** 2


def _pulse_frequency_motion(power: np.ndarray, center_hz: float) -> tuple[float, float]:
    """Compare short-frame pulse spectra with their time-averaged breadth.

    A moving narrow sound can look broad after time averaging. Measure the
    10–90% centroid excursion and median instantaneous/aggregate effective
    bandwidth in the loudest quarter of background-subtracted 21 ms frames.
    This is a call-like structure check, not a robin species classifier.
    """
    frequency = np.fft.rfftfreq(512, 1 / ANALYSIS_RATE)
    region = ((frequency >= max(700, center_hz - 1200))
              & (frequency <= min(9500, center_hz + 1200)))
    local = power[:, region]
    excess = np.maximum(0, local - np.percentile(local, 20, axis=0))
    energy = excess.sum(axis=1)
    if not np.any(energy > 0):
        return 0., 1.
    on = energy >= np.percentile(energy, 75)
    centroid = (excess / (energy[:, None] + 1e-20)) @ frequency[region]
    width = energy ** 2 / (np.sum(excess * excess, axis=1) + 1e-20)
    average = excess[on].mean(axis=0)
    aggregate_width = average.sum() ** 2 / (np.dot(average, average) + 1e-20)
    excursion = np.percentile(centroid[on], 90) - np.percentile(centroid[on], 10)
    return float(excursion), float(np.median(width[on]) / (aggregate_width + 1e-20))


def swept_call_interference(item: AccompanimentFeatures) -> bool:
    """Veto a moving, spectrally concentrated pulse only with negligible bass.

    The bass guard protects field wingbeats with changing spectral shape.
    Stable whistles and stable localized noise remain eligible without bass.
    Thresholds were developed on user-labeled robin clips and field controls;
    they do not reject all calls or identify the source of mixed recordings.
    """
    # A larger sweep can remain call-like with a little more bass. Keep the
    # original guard for smaller excursions: widening it alone loses a known
    # field wingbeat. Neither branch assumes a quiet passage onset or ending.
    return (item.pulse_width_ratio <= .80 and (
        (item.low_band_fraction < MAX_CALL_LOW_BAND_FRACTION
         and item.pulse_centroid_range_hz >= 700)
        or (item.low_band_fraction < MAX_STRONG_SWEEP_LOW_BAND_FRACTION
            and item.pulse_centroid_range_hz >= 1000)
    ))


def _pulse_lobe_widths(excess: np.ndarray, center: int) -> tuple[float, float]:
    """Measure a bounded broad pulse spectrum near the tracked maximum.

    A nine-bin average tolerates fine spectral texture. Quarter-height edges
    must both lie inside the usable 300–10000 Hz spectrum: a high-pass noise
    plateau is not a localized lobe. Inverse participation width, measured on
    unsmoothed power inside those edges, prevents a few thin tones from gaining
    apparent bandwidth through smoothing. Both widths are invariant to gain.
    """
    spacing = ANALYSIS_RATE / 1024
    lower = int(np.ceil(300 / spacing))
    upper = int(np.floor(10000 / spacing))
    smoothed = np.convolve(excess, np.ones(9) / 9, mode="same")
    start, stop = max(lower, center - 8), min(upper + 1, center + 9)
    if start >= stop:
        return 0., 0.
    peak = start + int(np.argmax(smoothed[start:stop]))
    if smoothed[peak] <= 0:
        return 0., 0.
    left = right = peak
    threshold = .25 * smoothed[peak]
    while left > lower and smoothed[left - 1] >= threshold:
        left -= 1
    while right < upper and smoothed[right + 1] >= threshold:
        right += 1
    if left == lower or right == upper:
        return 0., 0.
    lobe = excess[left:right + 1]
    effective = float(lobe.sum() ** 2 / (np.dot(lobe, lobe) + 1e-20))
    return (right - left + 1) * spacing, effective * spacing


def low_band_fractions(power: np.ndarray, frequency: np.ndarray) -> np.ndarray:
    """150–600 Hz energy relative to 150–3000 Hz, independently per frame."""
    low = power[:, (frequency >= 150) & (frequency < 600)].sum(axis=1)
    total = power[:, (frequency >= 150) & (frequency <= 3000)].sum(axis=1)
    return low / (total + 1e-20)


def _smooth(values: np.ndarray, size: int) -> np.ndarray:
    return np.convolve(np.pad(values, size // 2, mode="symmetric"), np.ones(size) / size, mode="valid")


def _correlation(left: np.ndarray, right: np.ndarray) -> float:
    left, right = left - left.mean(), right - right.mean()
    denominator = np.linalg.norm(left) * np.linalg.norm(right)
    return float(np.dot(left, right) / denominator) if denominator else 0.0


def distinct_pulses(envelope: np.ndarray, threshold: float, period: int) -> int:
    """Count separated pulse peaks, not multiple crossings within one event."""
    # First collapse each continuous above-threshold region to one peak.
    # Counting all local maxima would turn a single noisy swell into a train.
    above = np.r_[False, envelope > threshold, False]
    starts = np.flatnonzero(above[1:] & ~above[:-1])
    ends = np.flatnonzero(~above[1:] & above[:-1])
    candidates = np.array([
        start + int(np.argmax(envelope[start:end]))
        for start, end in zip(starts, ends)
    ], dtype=int)
    selected = []
    for peak in candidates[np.argsort(envelope[candidates])[::-1]]:
        if all(abs(int(peak) - other) >= .6 * period for other in selected):
            selected.append(int(peak))
    return len(selected)


def accompaniment_frames(frames):
    """Frame-local spectra, masks, and unsmoothed band measurements."""
    power = np.abs(np.fft.rfft(frames * np.hanning(1024), axis=1)) ** 2
    spectral_neighborhoods = np.lib.stride_tricks.sliding_window_view(
        np.pad(power, ((0, 0), (10, 10)), mode="edge"), 21, axis=1,
    )
    local_median = np.median(spectral_neighborhoods, axis=-1)
    peaks = (power > 8 * local_median) & (power > power.max(axis=1, keepdims=True) * .001)
    masked = np.lib.stride_tricks.sliding_window_view(
        np.pad(peaks, ((0, 0), (6, 6)), mode="edge"), 13, axis=1,
    ).any(axis=-1)
    # All these measurements depend on one frame, so overlapping windows can
    # reuse them. Smoothing and window statistics must remain outside the cache.
    ridges = []
    tones = []
    for indices in _SEARCH_INDICES:
        ridge = np.argmax(power[:, indices], axis=1) + indices[0]
        ridges.append(ridge)
        envelope_bins = np.abs(_BINS - ridge[:, None]) <= 2
        tones.append(np.sqrt((power * envelope_bins).sum(axis=1)))
    return (power, local_median, masked, low_band_fractions(power, _FREQUENCY),
            power.max(axis=1), np.sqrt(power[:, _UPPER_BAND].sum(axis=1)),
            np.sqrt(power[:, _LOWER_BAND].sum(axis=1)),
            np.stack(ridges, axis=1), np.stack(tones, axis=1))


def accompaniment_features(
    samples: np.ndarray, *, frame_cache: FrameCache | None = None, offset: int = 0,
) -> list[AccompanimentFeatures]:
    """Measure 24 kHz mono PCM; exclude strong ridges, harmonics and guard bins.

    A spectral maximum is searched independently in five overlapping bands.
    The two upper bands also measure a fixed region extending 750 Hz either
    side of the median maximum, eligible only for localized-lobe support.
    Residual energy is measured 211–1055 Hz either side of the window-median
    ridge location. These frequency regions stay fixed through pulses and gaps,
    excluding all peaks >8x their local spectral median plus six guard bins.
    This is a leakage precaution, not proof that the residual is aerodynamic.
    """
    if len(samples) < ANALYSIS_RATE or not np.isfinite(samples).all():
        return []
    if frame_cache is None:
        frames = np.lib.stride_tricks.sliding_window_view(samples, 1024)[::240]
        measured = accompaniment_frames(frames)
    else:
        measured = frame_cache.get(samples, offset)
    (power, local_median, masked, low_fraction, peak_power, upper_amplitude,
     lower_amplitude, ridges, tones) = measured
    frequency, bins = _FREQUENCY, _BINS
    middle_band, upper_band = _MIDDLE_BAND, _UPPER_BAND
    # Smoothing is window-local, including its symmetric edge padding.
    upper_envelope = _smooth(upper_amplitude, 3)
    lower_envelope = _smooth(lower_amplitude, 3)
    upper_centered = upper_envelope - _smooth(upper_envelope, 51)
    lower_centered = lower_envelope - _smooth(lower_envelope, 51)
    results = []
    motion_power = None
    shared_bands = {}
    # A moving five-bin maximum can change with the fine texture inside a
    # broad noise pulse. Also measure a fixed 1.5 kHz region for upper-band
    # lobes; this alternative must pass the stricter localized-lobe screen.
    searches = [(i, lower, upper, False) for i, (lower, upper) in enumerate(SEARCH_BANDS)]
    searches += [(i, lower, upper, True) for i, (lower, upper) in enumerate(SEARCH_BANDS) if lower >= 3500]
    for band_index, lower, upper, fixed_lobe in searches:
        # The two envelope choices use the same ridge and residual noise.
        # Retain only upper-band data needed again by the fixed-lobe route.
        if fixed_lobe:
            ridge, noise_center, region, residual, noise, noise_centered = shared_bands.pop((lower, upper))
        else:
            ridge = ridges[:, band_index]
            noise_center = int(np.median(ridge))
            # Hold the residual region fixed through pulses and gaps: moving
            # it with a fading ridge can make stationary noise look pulsed.
            residual_distance = np.abs(bins - noise_center)
            region = ((residual_distance >= 9) & (residual_distance <= 45)
                      & (frequency[None, :] >= 300) & (frequency[None, :] <= 10000))
            residual = region & ~masked
            above = residual & (bins > noise_center)
            below = residual & ~above
            lower_power = (power * below).sum(axis=1) / np.maximum(1, below.sum(axis=1))
            upper_power = (power * above).sum(axis=1) / np.maximum(1, above.sum(axis=1))
            noise = _smooth(np.sqrt((lower_power + upper_power) / 2), 3)
            noise_centered = noise - _smooth(noise, 51)
            if lower >= 3500:
                shared_bands[lower, upper] = ridge, noise_center, region, residual, noise, noise_centered
        if fixed_lobe:
            envelope_bins = np.abs(bins - noise_center) <= 32
            tone = _smooth(np.sqrt((power * envelope_bins).sum(axis=1)), 3)
        else:
            tone = _smooth(tones[:, band_index], 3)
        centered = tone - _smooth(tone, 51)
        # Only candidate lags and their immediate neighbors are inspected.
        # The second-period correlation is calculated separately below.
        correlations = [0.0] + [
            _correlation(centered[:-lag], centered[lag:])
            for lag in range(1, min(51, len(centered) // 4) + 1)
        ]
        lags = [lag for lag in range(5, min(51, len(centered) // 4))
                if correlations[lag] > correlations[lag - 1]
                and correlations[lag] >= correlations[lag + 1]]
        best = max(lags, key=lambda lag: correlations[lag], default=None)
        if best is None:
            continue
        on = centered >= np.percentile(centered, 75)
        off = centered <= np.percentile(centered, 25)
        pulse_excess = np.maximum(0, power[on].mean(axis=0) - power[off].mean(axis=0))
        lobe_width, lobe_effective_width = _pulse_lobe_widths(pulse_excess, noise_center)
        upper_dominance = float(pulse_excess[upper_band].sum()
                                / (pulse_excess[middle_band].sum() + 1e-20))
        upper_contrast = float((upper_envelope[on].mean() - upper_envelope[off].mean())
                               / (upper_envelope[on].mean() + 1e-20))
        # Measure the spectrum that actually increases during pulses. Flatness
        # of the raw background can hide narrow call fragments. Keep masked
        # bins as zero contributions so changing masks cannot erase spectral
        # gaps and make a patchy residual appear uniformly broadband.
        residual_power = power * residual
        # Ignore frequencies effectively absent from the recording (for example
        # below a high-pass cutoff). Use the quiet-frame median as a relative
        # floor; strong call peaks must not define the usable bandwidth.
        background = power[off].mean(axis=0)
        usable = region[0] & (background >= 1e-3 * np.median(background[region[0]]))
        excess = np.maximum(0, residual_power[on].mean(axis=0)
                            - residual_power[off].mean(axis=0))[usable]
        excess_mean = float(excess.mean()) if excess.size >= 20 else 0.
        # Relative flooring makes this texture measure invariant to gain.
        excess_flatness = (float(np.exp(np.log(np.maximum(excess / excess_mean, 1e-6)).mean()))
                           if excess_mean > 0 else 0.)
        contrast = (noise[on].mean() - noise[off].mean()) / (noise[on].mean() + 1e-20)
        low, high = np.percentile(tone, [10, 90])
        count = distinct_pulses(tone, low + .6 * (high - low), best)
        item = AccompanimentFeatures(
            lower, upper, correlations[best],
            _correlation(centered[:-2 * best], centered[2 * best:]),
            float((high - low) / (high + 1e-20)),
            _correlation(centered, noise_centered), float(contrast),
            float(np.median(noise) / (np.median(tone) + 1e-20)),
            float(np.median(power[np.arange(len(power)), ridge][on]
                            / (peak_power[on] + 1e-20))),
            float(np.median(residual.sum(axis=1))), count, float(tone.max()),
            float(frequency[noise_center]),
            float(np.median(low_fraction[on])),
            float(np.median((power[np.arange(len(power)), ridge]
                             / (local_median[np.arange(len(power)), ridge] + 1e-20))[on])),
            excess_flatness,
            lobe_width, lobe_effective_width,
            upper_dominance, _correlation(centered, upper_centered),
            upper_contrast, _correlation(centered, lower_centered),
            fixed_lobe_envelope=fixed_lobe,
        )
        # Only inspect possible acceptances. Share the short-frame transform
        # across bands; default motion values cannot themselves veto a band.
        if (item.low_band_fraction < MAX_STRONG_SWEEP_LOW_BAND_FRACTION
                and screen_accompaniment([item], allow_near_miss=True) is not None):
            if motion_power is None:
                motion_power = _motion_power(samples)
            excursion, ratio = _pulse_frequency_motion(motion_power, item.noise_center_hz)
            item = replace(item, pulse_centroid_range_hz=excursion, pulse_width_ratio=ratio)
        results.append(item)
    return results


def accompaniment_rhythm_passes(item: AccompanimentFeatures, *, allow_near_miss: bool = False) -> bool:
    """A weaker first repeat needs stronger second-repeat and synchrony evidence."""
    return (item.periodicity >= .60 and item.repeat_periodicity >= .35) or (
        allow_near_miss and item.periodicity >= .55
        and item.repeat_periodicity >= .40 and item.noise_coherence >= .70
    )


def pulse_spectrum_supported(item: AccompanimentFeatures) -> bool:
    """Allow moderately uneven pulse excess only with stronger ridge evidence."""
    return item.pulse_excess_flatness >= MIN_PULSE_EXCESS_FLATNESS or (
        item.pulse_excess_flatness >= .20 and item.ridge_prominence >= 16.
        and item.repeat_periodicity >= .50 and item.noise_coherence >= .50
    )


def supported_irregular_rhythm(item: AccompanimentFeatures) -> bool:
    """Recover less regular upper-band mechanical pulses with broad support.

    Developed on marked Mallard/Common Merganser passages. Strong distributed
    pulse excess, accompanying noise, bass and lower-band synchrony compensate
    for weaker autocorrelation. Retain the upper-interference veto. These are
    provisional screening cutoffs, not probabilities or evidence of flight.
    """
    return (item.lower_hz >= 3500
            and item.periodicity >= .45 and item.repeat_periodicity >= .25
            and item.pulse_excess_flatness >= .70
            and item.noise_coherence >= .65 and item.noise_contrast >= .30
            and item.noise_ratio >= .10
            and item.low_band_fraction >= MIN_LOW_BAND_FRACTION
            and item.ridge_prominence >= MIN_LOCAL_RIDGE_PROMINENCE
            and item.lower_pulse_coherence >= .30
            and item.pulse_lobe_effective_width_hz >= 300
            and not upper_pulse_interference(item))


def accompaniment_spectral_support(item: AccompanimentFeatures) -> bool:
    """Require pulse-linked broad excess and a meaningful spectral maximum.

    Unrelated bass cannot justify an arbitrary maximum in faint upper-band
    noise. Require either a locally prominent ridge or a maximum at least 1%
    of the strongest spectral bin, as well as the existing bass/whistle gate.
    Moderate excess flatness is accepted only with a prominent ridge, stronger
    second repeat and synchronized noise. These are development-set screens,
    not a bat or vocalization classifier.
    Fixed-lobe envelopes cannot use this route: they must meet the stricter
    localized pulse requirements instead.
    """
    return (not item.fixed_lobe_envelope
            and pulse_spectrum_supported(item)
            and (item.ridge_prominence >= MIN_LOCAL_RIDGE_PROMINENCE
                 or item.ridge_share >= MIN_DOMINANT_RIDGE_SHARE)
            and (item.low_band_fraction >= MIN_LOW_BAND_FRACTION
                 or item.ridge_prominence >= MIN_RIDGE_PROMINENCE))


def upper_pulse_interference(item: AccompanimentFeatures) -> bool:
    """Identify a weaker lobe tracking a dominant high-frequency pulse train.

    Developed from a user-labeled insect clip, not a species identification.
    Restrict rejection to a 6.5–8 kHz companion lobe: a dominant high whistle
    alone is insufficient. Unrelated bass cannot count as lower pulse support.
    The original spectral route and independently accepted bands remain valid.
    """
    return (6500 <= item.noise_center_hz < 8000
            and item.upper_pulse_dominance >= 3.
            and item.upper_pulse_coherence >= .90
            and item.upper_pulse_contrast >= .70
            and item.lower_pulse_coherence < .30)


def localized_pulse_support(item: AccompanimentFeatures) -> bool:
    """Recover upper-band noise-like wings without requiring bass or a whistle.

    Keep this alternative stricter in time: six pulses, a second repeat of .5,
    and strongly synchronized surrounding energy. A bounded 500–3000 Hz lobe
    with at least 400 Hz effective width replaces the flatness/bass predicates,
    not the rhythm or accompaniment checks. These are provisional cutoffs.
    """
    return (item.lower_hz >= 3500
            and item.periodicity >= .60 and item.repeat_periodicity >= .50
            and item.pulse_count >= 6
            and item.noise_coherence >= .80 and item.noise_contrast >= .25
            and item.ridge_share >= .01
            and 500 <= item.pulse_lobe_width_hz <= 3000
            and item.pulse_lobe_effective_width_hz >= 400
            and not upper_pulse_interference(item))


def screen_accompaniment(
    features: list[AccompanimentFeatures], *, allow_near_miss: bool = False,
) -> float | None:
    """Require pulse-linked excess around a supported ridge or localized lobe.

    High-pass noise bursts have maxima too; synchrony with their neighboring
    noise alone is insufficient evidence of a tonal wing sound. A ridge at
    least 16x its local median preserves the tonal route without bass support.
    Localized upper-band lobes instead require stronger temporal support and
    measured bandwidth. A separately guarded rhythm alternative admits less
    regular upper-band pulses with stronger distributed-noise and cross-band
    evidence. These cutoffs are
    not a general rain/insect classifier.
    """
    scores = [item.periodicity for item in features
              if item.peak_envelope >= 1e-4 and item.pulse_count >= 4
              and not swept_call_interference(item)
              and (accompaniment_rhythm_passes(item, allow_near_miss=allow_near_miss)
                   or supported_irregular_rhythm(item))
              and item.modulation >= .25 and item.noise_coherence >= .40
              and item.noise_contrast >= .15 and item.noise_ratio >= .005 and item.ridge_share >= .001
              and item.residual_bins >= 20
              and (accompaniment_spectral_support(item) or localized_pulse_support(item))]
    return max(scores, default=None)
