import math

import pytest

import flashweight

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


IMG = [[0.0, 0.9, 0.0], [0.0, 0.9, 0.0], [0.0, 0.0, 0.0]]


def _f():
    return flashweight.FlashWeight(0.5, 1.0)

CASES = [
    ('solve_list', lambda: isinstance(_f().solve(IMG), list)),
    ('solve_shape', lambda: (_f().solve(IMG), len(_f().solve(IMG)))[1] == 3),
    ('block_kept', lambda: (_f().solve(IMG), _f().blocks())[1] == 1),
    ('weight_value', lambda: (_f().solve(IMG), _f().weight(0))[1] == 2.0),
    ('boundary_half', lambda: (_f().solve([[0.9, 0.9], [0.9, 0.9]]), _f().weight(0))[1] == 4.0),
    ('single_rejected', lambda: (_f().solve([[0.9, 0.0], [0.0, 0.0]]), _f().rejected())[1] >= 1),
    ('single_blocks', lambda: (_f().solve([[0.9, 0.0], [0.0, 0.0]]), _f().blocks())[1] == 0),
    ('dark_no_block', lambda: (_f().solve([[0.0] * 4 for _ in range(4)]), _f().blocks())[1] == 0),
    ('threshold_range', lambda: (_f().blocks(), _raises(lambda: flashweight.FlashWeight(1.0, 1.0)))[1]),
    ('bad_weight', lambda: (_f().blocks(), _raises(lambda: flashweight.FlashWeight(0.5, 0.0)))[1]),
    ('out_of_range', lambda: (_f().solve(IMG), _raises(lambda: _f().solve([[1.5]])))[1]),
    ('nan_pixel', lambda: (_f().solve(IMG), _raises(lambda: _f().solve([[float('nan')]])))[1]),
    ('empty', lambda: (_f().solve(IMG), _f().solve([]) == [])[1]),
    ('two_blocks', lambda: (_f().solve([[0.9, 0.0, 0.9], [0.9, 0.0, 0.9]]), _f().blocks())[1] == 2),
    ('perf_200k', lambda: _under(lambda: _f().solve([[0.9 if (r + c) % 3 else 0.0 for c in range(400)] for r in range(500)]), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
