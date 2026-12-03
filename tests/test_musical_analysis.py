"""PCM behavior tests. Run with unittest; no torch/librosa/model imports needed."""

import json
import unittest

import numpy as np

from bsgen.musical_analysis import analyze_audio


RATE = 8000


def tone(seconds, frequency=700, amplitude=0.1):
    t = np.arange(round(seconds * RATE)) / RATE
    return amplitude * np.sin(2 * np.pi * frequency * t)


def build_and_drop():
    """Quiet bed, four-second rising build, eight-second bass/percussion body."""
    quiet = tone(6, amplitude=0.025)
    build = tone(4, amplitude=1) * np.linspace(0.025, 0.12, 4 * RATE)
    t = np.arange(8 * RATE) / RATE
    attack = np.exp(-(t % 0.5) / 0.07)
    body = (0.6 * (0.55 + 0.45 * attack) * np.sin(2 * np.pi * 80 * t)
            + 0.18 * attack * np.sin(2 * np.pi * 1800 * t))
    return np.concatenate([quiet, build, body])


class MusicalAnalysisTests(unittest.TestCase):
    def test_silence_and_steady_tones_have_no_changes_or_drops(self):
        for pcm in (np.zeros(12 * RATE), tone(12), tone(12, 80),
                    np.ones(12 * RATE) * 0.5):
            with self.subTest(kind=float(np.std(pcm))):
                result = analyze_audio(pcm, RATE)
                self.assertEqual(result["drops"], [])
                self.assertEqual(len(result["sections"]), 1)
                self.assertEqual(result["sections"][0]["reasons"], ["source_start"])

    def test_single_attack_is_not_a_sustained_change_or_drop(self):
        pcm = np.zeros(14 * RATE)
        pcm[7 * RATE] = 1
        result = analyze_audio(pcm, RATE)
        self.assertEqual(result["drops"], [])
        self.assertEqual(len(result["sections"]), 1)
        # An isolated loud burst on a steady bed must not become a drop either.
        pcm = tone(14, amplitude=0.02)
        pcm[7 * RATE:7 * RATE + RATE // 10] += tone(0.1, 80, 0.8)
        result = analyze_audio(pcm, RATE)
        self.assertEqual(result["drops"], [])
        self.assertEqual(len(result["sections"]), 1)

    def test_build_to_sustained_bass_percussion_has_drop(self):
        result = analyze_audio(build_and_drop(), RATE)
        near_release = [drop for drop in result["drops"]
                        if abs(drop["sourceSeconds"] - 10) <= 1.5]
        self.assertTrue(near_release, result["drops"])
        self.assertTrue(any("sustained_bass_power_increase" in drop["reasons"]
                            and "increased_onset_activity" in drop["reasons"]
                            for drop in near_release))
        self.assertTrue(any(abs(section["start"]["sourceSeconds"] - 10) <= 1.5
                            for section in result["sections"][1:]))

    def test_sustained_timbre_change_without_energy_jump(self):
        pcm = np.concatenate([tone(6, 220), tone(6, 1800), tone(6, 220)])
        result = analyze_audio(pcm, RATE)
        changes = result["sections"][1:]
        self.assertEqual(len(changes), 2, changes)
        for expected, section in zip((6, 12), changes):
            self.assertAlmostEqual(section["start"]["sourceSeconds"], expected, delta=1)
            self.assertIn("sustained_spectral_band_change", section["reasons"])
        self.assertEqual(result["drops"], [])

    def test_drop_requires_sustained_energy_and_bass_not_only_attacks(self):
        t = np.arange(16 * RATE) / RATE
        pcm = tone(16, 700, 0.1)
        # Repeated treble clicks are not a bass/energy release.
        for start in np.arange(8, 16, 0.5):
            offset = round(start * RATE)
            pcm[offset:offset + 80] += 0.3 * np.sin(2 * np.pi * 2500 * t[:80])
        self.assertEqual(analyze_audio(pcm, RATE)["drops"], [])

    def test_deterministic_json_finite_bounded_ordered_and_no_mutation(self):
        pcm = np.concatenate([build_and_drop(), tone(6, 220), build_and_drop()])
        original = pcm.copy()
        result = analyze_audio(pcm, RATE)
        serialized = json.dumps(result, sort_keys=True, allow_nan=False)
        self.assertEqual(serialized, json.dumps(analyze_audio(pcm, RATE), sort_keys=True,
                                               allow_nan=False))
        np.testing.assert_array_equal(original, pcm)
        self.assertEqual(json.loads(serialized), result)
        self.assertEqual(result["schemaVersion"], 1)
        self.assertIn("algorithmVersion", result)
        self.assertLessEqual(len(result["energy"]["bins"]), 128)
        duration = len(pcm) / RATE
        previous_end = 0.0
        for index, section in enumerate(result["sections"]):
            self.assertEqual(section["id"], f"section-{index:04d}")
            self.assertEqual(section["start"]["sourceSeconds"], previous_end)
            previous_end = section["end"]["sourceSeconds"]
            self.assertGreater(previous_end, section["start"]["sourceSeconds"])
            self.assertLessEqual(previous_end, duration)
        self.assertEqual(previous_end, duration)
        self.assertGreater(len(result["drops"]), 0)
        times = []
        for index, drop in enumerate(result["drops"]):
            self.assertEqual(drop["id"], f"drop-{index:04d}")
            times.append(drop["sourceSeconds"])
            self.assertGreaterEqual(drop["strength"], 0)
            self.assertLessEqual(drop["strength"], 1)
            self.assertGreaterEqual(drop["confidence"], 0)
            self.assertLessEqual(drop["confidence"], 1)
            self.assertTrue(drop["reasons"])
        self.assertEqual(times, sorted(set(times)))

    def test_gain_invariance(self):
        pcm = build_and_drop()
        normal = analyze_audio(pcm, RATE)
        quiet = analyze_audio(pcm * 0.00001, RATE)
        for collection in ("sections", "drops"):
            self.assertEqual(len(normal[collection]), len(quiet[collection]))
            for a, b in zip(normal[collection], quiet[collection]):
                self.assertEqual(a["reasons"], b["reasons"])
                self.assertAlmostEqual(a["strength"], b["strength"], places=10)
                self.assertEqual(a.get("start", a).get("sourceSeconds"),
                                 b.get("start", b).get("sourceSeconds"))

    def test_explicit_variable_tempo_chart_map_and_lead_in(self):
        result = analyze_audio(tone(8), RATE, beat_times=[1, 1.5, 2.5, 4, 6],
                               audio_lead_in_seconds=1)
        starts = {item["start"]["sourceSeconds"]: item["start"]
                  for item in result["energy"]["bins"]}
        self.assertEqual(starts[0], {"sourceSeconds": 0, "chartSeconds": 1, "beat": 0})
        self.assertEqual(starts[0.5]["beat"], 1)
        self.assertEqual(starts[1]["beat"], 1.5)
        self.assertEqual(starts[5]["beat"], 4)
        self.assertIsNone(starts[5.5]["beat"])
        self.assertEqual(result["sections"][0]["end"]["chartSeconds"], 9)
        self.assertIsNone(result["sections"][0]["end"]["beat"])
        trimmed = analyze_audio(tone(4), RATE, beat_times=[0, 1, 2],
                                audio_lead_in_seconds=-0.5)
        self.assertIsNone(trimmed["sections"][0]["start"]["beat"])
        singleton = analyze_audio(tone(1), RATE, beat_times=[0])
        self.assertEqual(singleton["sections"][0]["start"]["beat"], 0)
        self.assertIsNone(singleton["sections"][0]["end"]["beat"])

    def test_drop_timing_uses_original_source_and_chart_alignment(self):
        pcm = build_and_drop()
        plain = analyze_audio(pcm, RATE)
        aligned = analyze_audio(pcm, RATE, beat_times=[0, 3, 7, 12, 20],
                                audio_lead_in_seconds=2)
        self.assertEqual(len(plain["drops"]), len(aligned["drops"]))
        for a, b in zip(plain["drops"], aligned["drops"]):
            self.assertEqual(a["sourceSeconds"], b["sourceSeconds"])
            self.assertEqual(b["chartSeconds"], a["sourceSeconds"] + 2)
            self.assertAlmostEqual(b["beat"], float(np.interp(b["chartSeconds"],
                                                                          [0, 3, 7, 12, 20],
                                                                          range(5))))

    def test_empty_short_and_integer_pcm(self):
        empty = analyze_audio([], RATE)
        self.assertEqual(empty["sections"], [])
        self.assertEqual(empty["drops"], [])
        self.assertEqual(empty["energy"]["bins"], [])
        for pcm in ([0.1], tone(0.2), (tone(1) * 32767).astype(np.int16)):
            result = analyze_audio(pcm, RATE)
            self.assertEqual(len(result["sections"]), 1)
            self.assertEqual(result["drops"], [])
            json.dumps(result, allow_nan=False)
        # A non-round sample rate retains exact source duration, not frame count time.
        pcm = np.zeros(12345)
        result = analyze_audio(pcm, 11025)
        self.assertEqual(result["sections"][-1]["end"]["sourceSeconds"], 12345 / 11025)

    def test_invalid_pcm_rate_and_alignment(self):
        for pcm in ([[0, 1]], [np.nan], [np.inf], [1j], [True], ["0"]):
            with self.subTest(pcm=pcm), self.assertRaises(ValueError):
                analyze_audio(pcm, RATE)
        for rate in (0, -1, np.nan, np.inf, True, "8000", 1j, 1e100):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                analyze_audio([], rate)
        for lead in (np.nan, np.inf, True, "1", [1]):
            with self.subTest(lead=lead), self.assertRaises(ValueError):
                analyze_audio([], RATE, audio_lead_in_seconds=lead)
        for beats in ([1, 1], [1, 0], [np.nan], [np.inf], [[0, 1]], [True], ["1"]):
            with self.subTest(beats=beats), self.assertRaises(ValueError):
                analyze_audio([], RATE, beat_times=beats)


if __name__ == "__main__":
    unittest.main()
