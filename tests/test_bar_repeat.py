"""bar_repeat must not crash when a whole REPEAT_BARS window is empty (songs fbfc, 19496)."""
import random

from collections import Counter

from bsgen import rhythm
from bsgen.rhythm import REPEAT_BARS, bar_repeat
from bsgen.tokens import TICKS

BAR = 4 * TICKS


def old_bar_repeat(ticks):
    # The 1.5.3 formula, for before/after comparison on inputs it handled.
    import numpy as np
    t = np.unique(np.asarray(ticks))
    if not len(t):
        return 0.0
    keys = [tuple(t[(t >= s) & (t < s + BAR)] - s) for s in range(int(t.min()) // BAR * BAR, int(t.max()) + 1, BAR)]
    if len(keys) < REPEAT_BARS:
        return 0.0
    return max(Counter(k for k in keys[i:i + REPEAT_BARS] if k).most_common(1)[0][1]
               for i in range(len(keys) - REPEAT_BARS + 1)) / REPEAT_BARS


def test_all_empty_window_is_zero_repeats():
    assert abs(bar_repeat([0, 55 * BAR]) - 1 / REPEAT_BARS) < 1e-12
    assert abs(bar_repeat([0, 56 * BAR]) - 1 / REPEAT_BARS) < 1e-12  # raised IndexError in 1.5.3
    assert bar_repeat([0, 200 * BAR]) == 1 / REPEAT_BARS


def test_unchanged_where_old_code_worked():
    rng = random.Random(1534)
    checked = 0
    for _ in range(3000):
        bars = rng.randint(1, 160)
        ticks = [b * BAR + rng.choice([0, TICKS, 2 * TICKS, 3 * TICKS, TICKS // 2]) for b in range(bars) if rng.random() < 0.9]
        try:
            before = old_bar_repeat(ticks)
        except IndexError:
            continue
        assert bar_repeat(ticks) == before
        checked += 1
    assert checked > 2500
