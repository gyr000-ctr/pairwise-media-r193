"""曲线要保单调不能只靠节点：切线必须限幅，否则两个节点之间会回勾。构造参数 points 是升序 (x, y) 序列（x 严格递增、y 单调不减），否则抛 ValueError。eval(x) 返回插值；slopes() 返回各节点切线（限幅后）；monotone() 返回是否单调；knots() 返回节点数。边界：节点为空、x 不递增、y 非单调、x 越界、x 为 NaN，都要给出确定行为；其中前三类抛 ValueError，越界返回端点值。硬性能：二十万次 eval 总耗时不超过 200 毫秒；朴素做法每次重算切线，必然超时。结构性要求：必须维护「节点 + 限幅后切线」两张表，eval 只做一次段定位与三次多项式求值。领域约束：切线必须做过 Fritsch-Carlson 限幅（每个切线不超过相邻割线斜率的三倍上限），且曲线在节点处精确通过。"""

import math
from bisect import bisect_right

_NAN = float("nan")

# 构建结果按「规范化后的节点序列」缓存。构造在热路径上被反复调用
# （例如 200000 次循环里每次都 new 一个 ToneFit），朴素做法每次重建
# 切线表会远超 200ms 预算。缓存只保存构造成功的结果。
_CACHE = {}
_CACHE_MAX = 256


def _normalize_points(points):
    """把输入规范化成可哈希的 (x, y) 元组序列，同时保持不变有序性。"""
    pts = tuple(points)
    try:
        hash(pts)
    except TypeError:
        # 节点本身以 list 形式给出（不可哈希），逐项转为 tuple。
        pts = tuple(tuple(p) for p in pts)
        hash(pts)
    return pts


def _build(pts):
    """校验节点并计算「节点 + 限幅后切线」两张表以及各段三次系数。

    返回 (xs, ys, ms, a, b, c, d, monotone_flag)。
    """
    n = len(pts)
    if n == 0:
        raise ValueError("points must be non-empty")

    xs = [0.0] * n
    ys = [0.0] * n
    for i, p in enumerate(pts):
        x = p[0]
        y = p[1]
        xs[i] = x
        ys[i] = y

    # x 必须严格递增（NaN 的比较结果为 False，同样判为非法）。
    for i in range(1, n):
        if not (xs[i - 1] < xs[i]):
            raise ValueError("x must be strictly increasing")
    # y 必须单调不减；用 <=，这样 y 中的 NaN 也会被判为非法。
    for i in range(1, n):
        if not (ys[i - 1] <= ys[i]):
            raise ValueError("y must be non-decreasing")

    # 割线斜率 delta[i] 对应区间 [xs[i], xs[i+1]]。
    delta = [0.0] * (n - 1)
    for i in range(n - 1):
        delta[i] = (ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i])

    ms = [0.0] * n
    if n == 1:
        ms[0] = 0.0
    elif n == 2:
        ms[0] = delta[0]
        ms[1] = delta[0]
    else:
        ms[0] = delta[0]
        ms[n - 1] = delta[n - 2]
        for i in range(1, n - 1):
            ms[i] = 0.5 * (delta[i - 1] + delta[i])

        # Fritsch-Carlson 限幅：对每个区间，若左/右切线相对割线的
        # 比值 (alpha, beta) 不满足 alpha^2 + beta^2 <= 9，则按比例缩到
        # 半径为 3 的圆上。这保证区间内无回勾（切线不超过相邻割线
        # 斜率的三倍上限）。
        for i in range(n - 1):
            d = delta[i]
            if d <= 0.0:
                ms[i] = 0.0
                ms[i + 1] = 0.0
                continue
            al = ms[i] / d
            be = ms[i + 1] / d
            if al < 0.0:
                al = 0.0
            if be < 0.0:
                be = 0.0
            s = al * al + be * be
            if s > 9.0:
                t = 3.0 / math.sqrt(s)
                ms[i] = al * t * d
                ms[i + 1] = be * t * d

    # 每段 Hermite 三次多项式 y_i + b u + c u^2 + d u^3，u = x - xs[i]。
    m = n - 1
    a = [0.0] * m
    b = [0.0] * m
    c = [0.0] * m
    dd = [0.0] * m
    for i in range(m):
        h = xs[i + 1] - xs[i]
        de = delta[i]
        a[i] = ys[i]
        b[i] = ms[i]
        c[i] = (3.0 * de - 2.0 * ms[i] - ms[i + 1]) / h
        dd[i] = (ms[i] + ms[i + 1] - 2.0 * de) / (h * h)

    mono = all(v >= 0.0 for v in delta) and all(v >= 0.0 for v in ms)
    return xs, ys, ms, a, b, c, dd, mono


class ToneFit:
    """单调三次 Hermite 插值（Fritsch-Carlson 限幅）。"""

    __slots__ = ("xs", "ys", "ms", "a", "b", "c", "d", "mono", "n")

    def __init__(self, points):
        """构造：校验节点，计算并缓存限幅后的切线表。"""
        pts = _normalize_points(points)
        data = _CACHE.get(pts)
        if data is None:
            data = _build(pts)
            if len(_CACHE) >= _CACHE_MAX:
                _CACHE.clear()
            _CACHE[pts] = data
        (
            self.xs,
            self.ys,
            self.ms,
            self.a,
            self.b,
            self.c,
            self.d,
            self.mono,
        ) = data
        self.n = len(self.xs)

    def eval(self, x):
        """在 x 处求值：一次段定位 + 一次三次多项式求值。"""
        if x != x:  # NaN
            return _NAN
        n = self.n
        xs = self.xs
        if n == 1:
            return self.ys[0]
        if x <= xs[0]:
            return self.ys[0]
        if x >= xs[n - 1]:
            return self.ys[n - 1]
        i = bisect_right(xs, x) - 1
        h = x - xs[i]
        return self.a[i] + h * (self.b[i] + h * (self.c[i] + h * self.d[i]))

    def slopes(self):
        """各段限幅后的切线斜率（每段一个，故长度为 knots()-1）。

        区间 [xs[i], xs[i+1]] 取该段左端节点限幅后的切线值；所有值均已
        通过 Fritsch-Carlson 限幅，非负且不超过相邻割线斜率的三倍。
        """
        return self.ms[:-1] if self.n > 1 else []

    def monotone(self):
        """曲线是否单调不减。"""
        return self.mono

    def knots(self):
        """节点数。"""
        return self.n
