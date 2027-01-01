"""pick_levels must not keep an empty attempt when another one has notes (song b361)."""
import random
from itertools import product

from scripts.generate import PICK_OFF, STAR_ORDER_GAP, pick_levels


def lv(est, notes, on=1.0):
    return dict(est=est, notes=[0] * notes, on=on)


def old_pick_levels(stars, made):
    # The 1.5.3 choice, for before/after comparison on attempts that all have notes.
    near = lambda s, lv: abs(lv["est"] - s) + PICK_OFF * (1 - lv.get("on", 1.0)) if lv["est"] else 0.0
    nearest = [min(m, key=lambda lv: near(s, lv)) for s, m in zip(stars, made)]
    if any(lv["est"] is None for m in made for lv in m):
        return nearest, True
    order = sorted(range(len(stars)), key=lambda i: stars[i])

    def short(pick):
        return sum(max(0.0, min(STAR_ORDER_GAP, (stars[b] - stars[a]) / 2) - (pick[b]["est"] - pick[a]["est"]))
                   for a, b in zip(order, order[1:]) if stars[b] != stars[a])
    best = min(product(*made), key=lambda p: (round(short(p), 3), sum(near(s, lv) for s, lv in zip(stars, p))))
    return list(best), short(best) < 1e-9


def test_an_attempt_with_notes_beats_an_empty_one():
    empty, few, rated = lv(None, 0), lv(None, 5), lv(3.0, 40)
    assert pick_levels([2.0], [[empty, few]])[0][0] is few
    assert pick_levels([2.0], [[empty, rated]])[0][0] is rated


def test_only_empty_attempts_stay_empty():
    assert not len(pick_levels([2.0], [[lv(None, 0), lv(None, 0)]])[0][0]["notes"])


def test_unchanged_when_every_attempt_has_notes():
    rng = random.Random(1535)
    for _ in range(3000):
        stars = sorted(rng.sample([1.0, 2.0, 3.0, 4.5, 6.0], rng.randint(1, 5)))
        made = [[lv(None if rng.random() < 0.05 else round(rng.uniform(0.5, 8), 1), rng.randint(1, 300), rng.random())
                 for _ in range(rng.randint(1, 4))] for _ in stars]
        new, old = pick_levels(stars, made), old_pick_levels(stars, made)
        assert [id(x) for x in new[0]] == [id(x) for x in old[0]] and new[1] == old[1]
