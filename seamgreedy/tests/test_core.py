import math

import pytest

import seamgreedy

def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


IMG = [[float((r * 6 + c) % 9) for c in range(6)] for r in range(6)]


def _s():
    return seamgreedy.SeamGreedy()

CASES = [
    ('energy_list', lambda: isinstance(_s().energy(IMG), list)),
    ('energy_shape', lambda: (_s().energy(IMG), len(_s().energy(IMG)))[1] == 6),
    ('seam_len', lambda: (_s().seam(IMG), len(_s().seam(IMG)))[1] == 6),
    ('seam_adjacent', lambda: (_s().seam(IMG), all(abs(a - b) <= 1 for a, b in zip(_s().seam(IMG), _s().seam(IMG)[1:])))[1]),
    ('seam_in_range', lambda: (_s().seam(IMG), all(0 <= c < 6 for c in _s().seam(IMG)))[1]),
    ('seam_is_min', lambda: (_s().energy(IMG), sum(_s().energy(IMG)[r][_s().seam(IMG)[r]] for r in range(6)) <= sum(_s().energy(IMG)[r][0] for r in range(6)) + 1e-9)[1]),
    ('remove_width', lambda: (_s().remove(IMG), len(_s().remove(IMG)[0]))[1] == 5),
    ('remove_height', lambda: (_s().remove(IMG), len(_s().remove(IMG)))[1] == 6),
    ('width_helper', lambda: (_s().width(IMG) == 6)),
    ('single_column', lambda: (_s().seam([[1.0], [2.0]]), _s().seam([[1.0], [2.0]]))[1] == []),
    ('empty_image', lambda: (_s().width(IMG), _raises(lambda: _s().energy([])))[1]),
    ('ragged', lambda: (_s().width(IMG), _raises(lambda: _s().energy([[1.0, 2.0], [3.0]])))[1]),
    ('nan_pixel', lambda: (_s().width(IMG), _raises(lambda: _s().energy([[float('nan')]])))[1]),
    ('deterministic', lambda: (_s().seam(IMG) == _s().seam(IMG))),
    ('perf_4m', lambda: _under(lambda: _s().seam([[float((r * 2000 + c) % 97) for c in range(2000)] for r in range(2000)]), 0.4)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
