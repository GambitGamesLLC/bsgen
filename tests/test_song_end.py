"""A rhythm must not stop well before the music does (song 75ba)."""
import numpy as np

from bsgen import rhythm
from bsgen.rhythm import END_REDOS, end_gap, keep_to_end
from bsgen.tokens import TICKS

BEATS = np.arange(0, 400) * 0.5  # 120 BPM


def upto(beat):
    return np.arange(0, beat + 1) * TICKS


def gap(t):
    return end_gap(t, 300, BEATS, 0.0)


def never():
    raise AssertionError("must not redo")


def test_gap_in_seconds():
    assert abs(gap(upto(280)) - 10.0) < 1e-6
    assert gap([]) == float("inf")


def test_early_ending_is_dropped_without_a_redo():
    kept = keep_to_end([upto(270), upto(298)], gap, never)
    assert len(kept) == 1 and kept[0].max() == 298 * TICKS


def test_good_rhythms_are_unchanged():
    tries = [upto(299), upto(292)]
    kept = keep_to_end(tries, gap, never)
    assert len(kept) == 2 and all(a is b for a, b in zip(kept, tries))


def test_redo_when_all_stop_early():
    calls = []
    kept = keep_to_end([upto(200)], gap, lambda: calls.append(1) or [upto(297)])
    assert len(calls) == 1 and kept[0].max() == 297 * TICKS


def test_latest_ending_wins_after_all_redos():
    calls = []
    kept = keep_to_end([upto(200)], gap, lambda: calls.append(1) or [upto(200 + 10 * len(calls))])
    assert len(calls) == END_REDOS and kept[0].max() == (200 + 10 * END_REDOS) * TICKS
