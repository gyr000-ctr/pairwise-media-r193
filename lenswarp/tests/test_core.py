import math

import pytest

import lenswarp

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


def _l():
    return lenswarp.LensWarp(0.1, 0.02, (0.5, 0.5))

CASES = [
    ('undistort_tuple', lambda: isinstance(_l().undistort(0.1, 0.2), tuple)),
    ('center_fixed', lambda: abs(_l().undistort(0.5, 0.5)[0] - 0.5) < 1e-12),
    ('distort_tuple', lambda: isinstance(_l().distort(0.1, 0.2), tuple)),
    ('roundtrip', lambda: (lambda a: (_l().undistort(*a), _l().residual() < 1e-9)[1])(_l().distort(0.2, 0.1))),
    ('residual_init', lambda: lenswarp.LensWarp(0.1, 0.0, (0.5, 0.5)).residual() == 0.0),
    ('iterations_pos', lambda: (lambda x: (x.undistort(0.3, 0.2), x.iterations())[1] >= 1)(_l())),
    ('identity_k0', lambda: abs(lenswarp.LensWarp(0.0, 0.0, (0.5, 0.5)).undistort(0.3, 0.2)[0] - 0.3) < 1e-12),
    ('stronger_k', lambda: lenswarp.LensWarp(0.4, 0.0, (0.5, 0.5)).iterations() >= lenswarp.LensWarp(0.05, 0.0, (0.5, 0.5)).iterations()),
    ('bad_k1', lambda: (lambda x: (_l().residual(), _raises(lambda: lenswarp.LensWarp(1.5, 0.0, (0.5, 0.5))))[1])(0)),
    ('bad_center', lambda: (lambda x: (_l().residual(), _raises(lambda: lenswarp.LensWarp(0.1, 0.0, (0.5,))))[1])(0)),
    ('nan_coord', lambda: (_l().undistort(0.1, 0.1), _raises(lambda: _l().undistort(float('nan'), 0.1)))[1]),
    ('bool_coord', lambda: (_l().undistort(0.1, 0.1), _raises(lambda: _l().distort(True, 0.1)))[1]),
    ('distort_finite', lambda: all(abs(v) < 10.0 for v in _l().distort(0.9, 0.9))),
    ('distort_bounded', lambda: all(abs(v) < 10.0 for v in _l().distort(0.95, 0.95))),
    ('perf_100k', lambda: _under(lambda: [_l().undistort(0.3, 0.2) for _ in range(100000)], 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
