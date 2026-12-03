"""Deterministic, model-free original-PCM analysis; no chart or phrase inference.

Sections describe sustained acoustic changes, NOT verse/chorus ground truth.
Strength/confidence are bounded heuristic scores, not calibrated probabilities.
Times are seconds: source + audio lead-in = chart. Beats are interpolated from
an explicit beat-0, beat-1, ... chart-time map, never extrapolated.

The analyzer keeps one FFT at a time and six band features per 100 ms frame
(O(duration) small feature storage, no full spectrogram or pairwise matrices).
Two-second medians reject isolated attacks. Fixed frequency bands and windows
are deliberately simple: gradual transitions, heavily compressed mixes and
bass-poor drops can be missed; candidate timing is only half-second resolution.
"""

import math

import numpy as np


SCHEMA_VERSION = 1
ALGORITHM_VERSION = "1.0.0"
_FRAME_SECONDS = 0.1
_BLOCK_FRAMES = 5
_WINDOW_BLOCKS = 4
_MIN_CHANGE_SECONDS = 4.0
_MAX_SUMMARY_BINS = 128


def _number(value, name):
    if isinstance(value, (bool, str, bytes)) or not np.isscalar(value):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def analyze_audio(samples, sample_rate, *, beat_times=None,
                  audio_lead_in_seconds=0.0):
    """Analyze a finite, real, one-dimensional mono PCM array.

    PCM may be integer or floating point (float64-representable, any gain);
    sample_rate supports 1 through 384000 Hz. No decoding, mutation or runtime
    model imports occur. Empty/short audio returns no forced changes or
    drops. A nonempty song has at least one acoustic section. beat_times must
    be finite, strictly increasing full chart-time seconds, starting at beat 0;
    an empty map is allowed. Negative finite lead-in is allowed (audio trim).
    Output consists exclusively of JSON-compatible built-in values.
    """
    rate = _number(sample_rate, "sample_rate")
    if not 1 <= rate <= 384000:
        raise ValueError("sample_rate must be between 1 and 384000 Hz")
    lead = _number(audio_lead_in_seconds, "audio_lead_in_seconds")
    pcm = np.asarray(samples)
    if pcm.ndim != 1 or pcm.dtype.kind not in "iuf":
        raise ValueError("samples must be a real one-dimensional mono PCM array")
    if not np.all(np.isfinite(pcm)):
        raise ValueError("samples must be finite")
    beats = np.asarray([] if beat_times is None else beat_times)
    if (beats.ndim != 1 or beats.dtype.kind not in "iuf"
            or not np.all(np.isfinite(beats))):
        raise ValueError("beat_times must be a finite one-dimensional map")
    beats = beats.astype(np.float64)
    if len(beats) > 1 and np.any(np.diff(beats) <= 0):
        raise ValueError("beat_times must be strictly increasing")
    duration = len(pcm) / rate
    if not math.isfinite(duration) or not math.isfinite(duration + lead):
        raise ValueError("audio duration/alignment must be finite")

    def timing(source):
        chart = float(source + lead)
        beat = None
        if len(beats) and beats[0] <= chart <= beats[-1]:
            beat = float(np.interp(chart, beats, np.arange(len(beats))))
        return {"sourceSeconds": float(source), "chartSeconds": chart, "beat": beat}

    frame_size = max(1, round(rate * _FRAME_SECONDS))
    hop = frame_size / rate
    result = {
        "schema": "bsgen.musical-analysis", "schemaVersion": SCHEMA_VERSION,
        "algorithm": "sustained-energy-band-flux", "algorithmVersion": ALGORITHM_VERSION,
        "parameters": {
            "frameSeconds": _FRAME_SECONDS, "blockFrames": _BLOCK_FRAMES,
            "comparisonWindowBlocks": _WINDOW_BLOCKS,
            "minimumChangeSpacingSeconds": _MIN_CHANGE_SECONDS,
            "maximumEnergyBins": _MAX_SUMMARY_BINS,
            "bandEdgesHz": [0, 150, 400, 1000, 2500, 6000],
            "sectionEnergyRatio": 1.6, "sectionTimbreDistance": 0.55,
            "dropEnergyRatio": 1.35, "dropBassPowerRatio": 1.3,
            "dropOnsetIncrease": 0.01,
        },
        "timing": {
            "sampleRate": rate, "sampleCount": int(len(pcm)),
            "durationSourceSeconds": duration, "audioLeadInSeconds": lead,
            "actualFrameSeconds": hop,
            "candidateResolutionSeconds": hop * _BLOCK_FRAMES,
            "beatMapping": "explicit-chart-time-interpolation-no-extrapolation",
            "beatCount": int(len(beats)),
            "beatChartRangeSeconds": [float(beats[0]), float(beats[-1])] if len(beats) else None,
        },
        "energy": {"normalization": "relative-to-song-peak-rms", "bins": []},
        "sections": [], "drops": [],
        "limitations": ["Acoustic sections are not semantic musical labels.",
                        "Scores are heuristic, not calibrated probabilities.",
                        "Gradual, compressed or bass-poor transitions may be missed."],
    }
    if not len(pcm):
        return result

    # Peak scaling before squaring avoids overflow and preserves gain invariance.
    peak = max(abs(float(np.min(pcm))), abs(float(np.max(pcm))))
    if not math.isfinite(peak):
        raise ValueError("samples must be representable as float64")
    fft_size = max(16, 1 << (frame_size - 1).bit_length())
    frequencies = np.fft.rfftfreq(fft_size, 1 / rate)
    band_index = np.searchsorted([150, 400, 1000, 2500, 6000], frequencies)
    window = np.hanning(frame_size) if frame_size > 2 else np.ones(frame_size)
    energies, bands, onsets = [], [], []
    previous_spectrum = None
    previous_energy = 0.0
    for start in range(0, len(pcm), frame_size):
        frame = pcm[start:start + frame_size].astype(np.float64)
        if peak:
            frame /= peak
        energy = float(np.sqrt(np.mean(frame * frame)))
        # Zero-pad only the final frame, not a whole-song time/frequency matrix.
        padded = np.zeros(frame_size)
        padded[:len(frame)] = frame
        power = np.abs(np.fft.rfft(padded * window, n=fft_size)) ** 2
        total = float(power.sum())
        spectrum = power / total if total > 0 else np.zeros_like(power)
        band = np.bincount(band_index, weights=spectrum, minlength=6)
        flux = (float(np.maximum(spectrum - previous_spectrum, 0).sum())
                if previous_spectrum is not None else 0.0)
        onset = max(0.0, energy - previous_energy) + flux * energy
        energies.append(energy)
        bands.append(band)
        onsets.append(onset)
        previous_spectrum, previous_energy = spectrum, energy
    energies = np.asarray(energies)
    scale = float(energies.max())
    if scale:
        energies /= scale
    onsets = np.asarray(onsets) / (scale if scale else 1.0)
    bands = np.asarray(bands)
    # Half-second blocks; keep a short final block for summaries, not detection.
    block_seconds = hop * _BLOCK_FRAMES
    block_energy, block_bands, block_onset = [], [], []
    for start in range(0, len(energies), _BLOCK_FRAMES):
        stop = start + _BLOCK_FRAMES
        block_energy.append(float(np.median(energies[start:stop])))
        block_bands.append(np.median(bands[start:stop], axis=0))
        block_onset.append(float(np.mean(onsets[start:stop])))
    energy = np.asarray(block_energy)
    timbre = np.asarray(block_bands)
    onset = np.asarray(block_onset)
    bass = energy ** 2 * timbre[:, 0]

    for indices in np.array_split(np.arange(len(energy)), min(len(energy), _MAX_SUMMARY_BINS)):
        start, stop = int(indices[0]), int(indices[-1]) + 1
        frame_energies = energies[start * _BLOCK_FRAMES:stop * _BLOCK_FRAMES]
        result["energy"]["bins"].append({
            "start": timing(min(duration, start * block_seconds)),
            "end": timing(min(duration, stop * block_seconds)),
            "rmsRelative": float(np.sqrt(np.mean(frame_energies ** 2))),
            "peakRelative": float(np.max(frame_energies)),
        })

    section_candidates, drop_candidates = [], []
    w = _WINDOW_BLOCKS
    # Require full source-audio support on both sides, including the final block.
    full_blocks = int(len(pcm) // (frame_size * _BLOCK_FRAMES))
    for i in range(w, full_blocks - w + 1):
        before, after = slice(i - w, i), slice(i, i + w)
        pre, post = float(np.median(energy[before])), float(np.median(energy[after]))
        spectral_distance = float(np.abs(np.median(timbre[after], axis=0)
                                               - np.median(timbre[before], axis=0)).sum())
        ratio = (max(pre, post) + 1e-9) / (min(pre, post) + 1e-9)
        reasons = []
        if ratio >= 1.6 and abs(post - pre) >= 0.08:
            reasons.append("sustained_rms_increase" if post > pre else "sustained_rms_decrease")
        if spectral_distance >= 0.55 and min(pre, post) >= 0.03:
            reasons.append("sustained_spectral_band_change")
        if reasons:
            score = min(1.0, max(abs(post - pre), spectral_distance / 2))
            section_candidates.append((i, score, reasons))

        pre_bass, post_bass = float(np.median(bass[before])), float(np.median(bass[after]))
        pre_onset, post_onset = float(np.mean(onset[before])), float(np.mean(onset[after]))
        earlier = float(np.median(energy[max(0, i - 2 * w):i - w])) if i >= 2 * w else pre
        rising = pre > earlier * 1.2 and pre - earlier > 0.03
        energy_release = post > pre * 1.35 and post - pre >= 0.08
        build_release = rising and post > earlier * 1.8 and post >= pre * 0.9
        if ((energy_release or build_release) and post >= 0.15
                and post_bass > pre_bass * 1.3 and post_bass - pre_bass >= 0.04
                and post_onset > pre_onset + 0.01):
            reasons = ["sustained_bass_power_increase", "increased_onset_activity",
                       "build_release" if build_release else "sustained_energy_release"]
            score = min(1.0, (post - earlier + post_bass - pre_bass
                              + post_onset - pre_onset) / 2)
            drop_candidates.append((i, max(0.0, score), reasons))

    def select(candidates):
        # Strongest transition wins within four seconds; deterministic tie break.
        chosen = []
        for candidate in sorted(candidates, key=lambda item: (-item[1], item[0])):
            if all(abs(candidate[0] - old[0]) * block_seconds >= _MIN_CHANGE_SECONDS
                   for old in chosen):
                chosen.append(candidate)
        return sorted(chosen)

    changes = select(section_candidates)
    boundaries = [(0, 0.0, ["source_start"])] + changes
    for index, (block, strength, reasons) in enumerate(boundaries):
        end = boundaries[index + 1][0] * block_seconds if index + 1 < len(boundaries) else duration
        result["sections"].append({
            "id": f"section-{index:04d}", "start": timing(block * block_seconds),
            "end": timing(end), "strength": float(strength),
            "confidence": float(strength), "reasons": reasons,
        })
    for index, (block, strength, reasons) in enumerate(select(drop_candidates)):
        result["drops"].append({
            "id": f"drop-{index:04d}", **timing(block * block_seconds),
            "strength": float(strength), "confidence": float(strength), "reasons": reasons,
        })
    return result
