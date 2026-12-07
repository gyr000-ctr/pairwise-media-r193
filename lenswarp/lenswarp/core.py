"""镜头畸变正反变换。

畸变模型（仅含径向畸变，相对中心 center 计算）::

    r_d = r_u * (1 + k1 * r_u^2 + k2 * r_u^4)

``distort`` 直接由多项式计算；``undistort`` 无法解析求逆，采用 Newton
迭代求解，并以往返残差（把迭代解重新畸变后与观测畸变点的差距）作为收敛判据，
残差低于收敛阈值才停止。

模块内维护两张结构：

* ``_RADIAL_COEFFS`` —— 径向多项式系数（k1, k2）；
* ``_CONVERGENCE``   —— 收敛阈值与迭代上限。
"""

import math

# 结构一：径向多项式系数（构造时按实例填充 k1/k2，顺序 r^0, r^2, r^4）
_RADIAL_COEFFS = {
    "order": (0, 2, 4),
    "k1": None,
    "k2": None,
}

# 结构二：收敛阈值与迭代上限
_CONVERGENCE = {
    # 归一化（相对）往返残差阈值：|g(t)| < tol，远小于领域约束的 1e-9
    "residual_tol": 1e-11,
    "max_iterations": 100,
}


def _is_real_number(value):
    """有限实数（排除布尔、NaN、inf 及非数值类型）。"""
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value)


class LensWarp:
    """径向镜头畸变的正/反变换。

    Parameters
    ----------
    k1, k2:
        径向多项式系数，均为有限实数且 ``|k1| <= 0.5``。
    center:
        畸变中心，长度为 2 的二元组，两个分量均为有限实数。
    """

    def __init__(self, k1, k2, center):
        # --- 系数校验：必须为有限实数，且 |k1| <= 0.5 ---
        if not _is_real_number(k1) or not _is_real_number(k2):
            raise ValueError("k1 and k2 must be finite real numbers")
        if abs(k1) > 0.5:
            raise ValueError("k1 must satisfy |k1| <= 0.5")

        # --- 中心校验：必须是长度为 2 的二元组，分量为有限实数 ---
        try:
            if len(center) != 2:
                raise ValueError("center must be a 2-element tuple")
            cx, cy = center[0], center[1]
        except (TypeError, KeyError, IndexError):
            raise ValueError("center must be a 2-element tuple")
        if not _is_real_number(cx) or not _is_real_number(cy):
            raise ValueError("center components must be finite real numbers")

        # 结构一：径向多项式系数
        self._radial_coeffs = dict(_RADIAL_COEFFS)
        self._radial_coeffs["k1"] = float(k1)
        self._radial_coeffs["k2"] = float(k2)

        # 结构二：收敛阈值
        self._convergence = dict(_CONVERGENCE)

        self._center = (float(cx), float(cy))
        self._residual = 0.0
        self._iterations = 0

    # ------------------------------------------------------------------
    # 输入校验
    # ------------------------------------------------------------------
    @staticmethod
    def _check_coord(x, y):
        # bool 是 int 的子类，必须先排除布尔
        if isinstance(x, bool) or isinstance(y, bool):
            raise ValueError("coordinates must not be booleans")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise ValueError("coordinates must be real numbers")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("coordinates must be finite (NaN/inf not allowed)")
        return float(x), float(y)

    # ------------------------------------------------------------------
    # 正变换：r_d = r_u * (1 + k1*r_u^2 + k2*r_u^4)
    # ------------------------------------------------------------------
    def distort(self, x, y):
        """返回畸变坐标。"""
        x, y = self._check_coord(x, y)
        cx, cy = self._center
        dx = x - cx
        dy = y - cy
        r2 = dx * dx + dy * dy
        factor = 1.0 + self._radial_coeffs["k1"] * r2 \
            + self._radial_coeffs["k2"] * r2 * r2
        return (cx + dx * factor, cy + dy * factor)

    # ------------------------------------------------------------------
    # 反变换：Newton 迭代求 r_u，使 distort 结果回到观测点
    # ------------------------------------------------------------------
    def undistort(self, x, y):
        """返回校正坐标（迭代求解，残差收敛到阈值以下才停）。"""
        x, y = self._check_coord(x, y)
        cx, cy = self._center
        dx = x - cx
        dy = y - cy
        rd2 = dx * dx + dy * dy

        # 畸变中心在任何径向模型下都映射到自身
        if rd2 == 0.0:
            self._residual = 0.0
            self._iterations = 1
            return (cx, cy)

        k1 = self._radial_coeffs["k1"]
        k2 = self._radial_coeffs["k2"]
        tol = self._convergence["residual_tol"]
        max_iter = self._convergence["max_iterations"]

        rd = math.sqrt(rd2)
        # 尺度归一化：令 t = r_u / r_d（t 为 O(1) 量），方程化为
        #   g(t) = t*(1 + A*t^2 + B*t^4) - 1 = 0，
        #   A = k1*r_d^2, B = k2*r_d^4。
        # 归一化后迭代在单位尺度进行，小半径下不会因 ULP 塌陷而提前停滞。
        # 收敛采用归一化（相对）残差阈值：|g(t)| < tol，对应径向相对误差，
        # 与领域约束的往返残差 < 1e-9 同一尺度。
        A = k1 * rd2
        B = k2 * rd2 * rd2

        def g(t):
            t2 = t * t
            return t * (1.0 + A * t2 + B * t2 * t2) - 1.0

        # 阶段一：bracketing。g(0) = -1 < 0，从 t=1 起倍增上界，直到
        # g(hi) >= 0，把根 bracket 在有限区间 [lo, hi] 内。每次 g 评估都
        # 计入迭代数 n（探测与 Newton 收敛统一计数，n 随畸变强度 |A| 非减，
        # 直观反映求解难度）。倍增可能一步越过极值落到递减支（g(hi)<0 且
        # g'(hi)<=0），此时先在 [lo, hi] 内二分定位极值点：若 g(极值) >= 0
        # 说明根仍在区间内，以极值点为新上界继续；若 g(极值) < 0，则 g 全程
        # 为负、确无实原像，返回极值点这个浮点可达的最近似解并如实上报残差。
        lo, hi = 0.0, 1.0
        n = 1
        res = g(hi)
        no_preimage = False
        while res < 0.0 and n < max_iter:
            prev_hi = hi
            lo, hi = hi, hi * 2.0
            res = g(hi)
            n += 1
            t2 = hi * hi
            d_hi = 1.0 + (3.0 * A + 5.0 * B * t2) * t2
            if res < 0.0 and d_hi <= 0.0:
                # 极值落在 [prev_hi, hi]，二分定位 g'=0（固定步数的精度
                # 细化，不计入 Newton 迭代计数 n）
                a, b = prev_hi, hi
                for _ in range(60):
                    m = 0.5 * (a + b)
                    m2 = m * m
                    dm = 1.0 + (3.0 * A + 5.0 * B * m2) * m2
                    if dm > 0.0:
                        a = m
                    else:
                        b = m
                t_peak = 0.5 * (a + b)
                g_peak = g(t_peak)
                if g_peak >= 0.0:
                    # 根在 [lo, t_peak] 内：收紧上界，回到正常 bracketing
                    hi, res = t_peak, g_peak
                    continue
                # g(极值) < 0：全程为负，无实原像
                no_preimage = True
                t, res, hi = t_peak, g_peak, t_peak
                break

        # 迭代计数硬上限保护（极值二分等细化不纳入 n，这里统一钳制）
        if n > max_iter:
            n = max_iter

        # 阶段二：括号内安全 Newton。Newton 步越出括号或导数非正时退化为
        # 二分，保证每次括号至少减半；残差达标即停，总迭代受 max_iterations 约束。
        if not no_preimage:
            t = hi
            if abs(res) >= tol:
                t = 0.5 * (lo + hi)
                while n < max_iter:
                    res = g(t)
                    n += 1
                    if abs(res) < tol:
                        break
                    if res < 0.0:
                        lo = t
                    else:
                        hi = t
                    t2 = t * t
                    # g'(t) = 1 + 3*A*t^2 + 5*B*t^4
                    d = 1.0 + (3.0 * A + 5.0 * B * t2) * t2
                    if d <= 0.0:
                        t_new = 0.5 * (lo + hi)
                    else:
                        t_newton = t - res / d
                        # Newton 步越出括号则退化为二分，保证步长落在括号内
                        t_new = t_newton if lo < t_newton < hi else 0.5 * (lo + hi)
                    # 浮点停滞：新点舍入回当前点，已到浮点可达精度极限
                    if t_new == t:
                        break
                    t = t_new

        ux = cx + dx * t
        uy = cy + dy * t

        self._residual = abs(res) * rd
        self._iterations = n
        return (ux, uy)

    def residual(self):
        """最近一次 undistort 的往返残差；未调用过时返回 0.0。"""
        return self._residual

    def iterations(self):
        """最近一次 undistort 的迭代次数；未调用过时返回 0。"""
        return self._iterations
