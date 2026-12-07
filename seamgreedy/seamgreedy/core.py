"""删一条最低能量竖缝就够了：要求给出能量图、缝路径，以及删后图像。

纯 Python 标准库实现，维护题面要求的两张结构：

* 能量矩阵 ``energy``：逐像素 L1 梯度能量（水平梯度 + 垂直梯度，边界钳制）；
* 逐行回溯指针 ``pointers``：一次动态规划写入，最后一次回溯还原缝路径。

动态规划的累积能量只保留相邻两行（滚动复用两个缓冲），回溯指针按完整
(h, w) 布局存放在 ``bytearray`` 中，回溯时不重算任何最小值。

公开方法在入口做一次完整校验，内部核心函数不再重复校验，避免在 4M 像素
量级上为同一张图做多轮逐像素扫描。
"""

import math

# 指针编码：前驱相对当前列的偏移 + 1。
# 0 -> 左上(c-1)，1 -> 正上(c)，2 -> 右上(c+1)
_PARENT_LEFT = 0
_PARENT_UP = 1
_PARENT_RIGHT = 2


class SeamGreedy:
    """删一条最低能量竖缝就够了：要求给出能量图、缝路径，以及删后图像。"""

    # ------------------------------------------------------------------
    # 校验
    # ------------------------------------------------------------------
    @staticmethod
    def _validate(image):
        """校验图像并返回 (行数, 列数)；任何非法输入一律抛 ValueError。

        覆盖的确定行为：
        * 图为空（没有行，或首行不是序列/为空）-> ValueError；
        * 行宽不等、某行不是序列 -> ValueError；
        * 像素为 NaN/±inf（非有限值）-> ValueError；
        * 像素不是数值（字符串等，``isfinite`` 会抛 TypeError）-> 转成 ValueError；
        * bool 是 int 的子类，按有限数值接受。
        像素没有固定值域，任何有限的 int/float 都是合法像素。
        """
        if not isinstance(image, (list, tuple)):
            raise ValueError("image must be a list of rows")
        h = len(image)
        if h == 0:
            raise ValueError("image must not be empty")
        first = image[0]
        if not isinstance(first, (list, tuple)):
            raise ValueError("each row must be a sequence of pixels")
        w = len(first)
        if w == 0:
            raise ValueError("image rows must not be empty")
        isfinite = math.isfinite
        for r, row in enumerate(image):
            if not isinstance(row, (list, tuple)) or len(row) != w:
                raise ValueError("all rows must have equal width")
            for c, px in enumerate(row):
                try:
                    if not isfinite(px):
                        raise ValueError(
                            "pixel at (%d, %d) is not finite" % (r, c))
                except TypeError:
                    # 非数值类型（字符串、None 等）统一为 ValueError
                    raise ValueError(
                        "pixel at (%d, %d) is not numeric" % (r, c))
        return h, w

    # ------------------------------------------------------------------
    # 能量图
    # ------------------------------------------------------------------
    def energy(self, image):
        """返回与图像同形的 L1 梯度能量矩阵（list[list[float]]）。

        水平梯度取左右邻居之差（边界钳制为自身方向），垂直梯度取上下邻居
        之差，两者绝对值相加。
        """
        h, w = self._validate(image)
        return self._energy(image, h, w)

    @staticmethod
    def _energy(image, h, w):
        # 单列：没有水平邻居，水平梯度记 0，只保留垂直梯度
        if w == 1:
            return [
                [abs((image[r - 1][0] if r else image[0][0])
                     - (image[r + 1][0] if r + 1 < h else image[r][0]))]
                for r in range(h)
            ]
        out = []
        for r in range(h):
            row = image[r]
            up = image[r - 1] if r else row
            down = image[r + 1] if r + 1 < h else row
            er = [abs(row[0] - row[1]) + abs(up[0] - down[0])]
            er += [
                abs(a - b) + abs(u - d)
                for a, b, u, d in zip(
                    row[:-2], row[2:], up[1:w - 1], down[1:w - 1])
            ]
            er.append(
                abs(row[w - 2] - row[w - 1])
                + abs(up[w - 1] - down[w - 1]))
            out.append(er)
        return out

    # ------------------------------------------------------------------
    # 最低能量竖缝核心：一次 DP + 一次回溯（调用方负责已校验，w >= 2）
    # ------------------------------------------------------------------
    @staticmethod
    def _seam(image, h, w):
        energy = SeamGreedy._energy(image, h, w)

        # 逐行回溯指针：完整 (h, w) 布局
        pointers = bytearray(h * w)
        dp = energy[0][:]          # 第 0 行累积能量即自身能量
        ndp = [0.0] * w            # 复用的下一行缓冲

        for r in range(1, h):
            er = energy[r]
            base = r * w

            # 左边界：前驱为正上(0)/右上(1)，平局取列号小者
            if dp[1] < dp[0]:
                ndp[0] = dp[1] + er[0]
                pointers[base] = _PARENT_RIGHT
            else:
                ndp[0] = dp[0] + er[0]
                pointers[base] = _PARENT_UP

            # 内部：前驱左上(c-1)/正上(c)/右上(c+1)，平局取列号小者
            for c in range(1, w - 1):
                left = dp[c - 1]
                mid = dp[c]
                right = dp[c + 1]
                e = er[c]
                if left <= mid:
                    if right < left:
                        ndp[c] = right + e
                        pointers[base + c] = _PARENT_RIGHT
                    else:
                        ndp[c] = left + e
                        # 指针保持 _PARENT_LEFT(=0)
                else:
                    if right < mid:
                        ndp[c] = right + e
                        pointers[base + c] = _PARENT_RIGHT
                    else:
                        ndp[c] = mid + e
                        pointers[base + c] = _PARENT_UP

            # 右边界：前驱左上(w-2)/正上(w-1)
            if dp[w - 2] <= dp[w - 1]:
                ndp[w - 1] = dp[w - 2] + er[w - 1]
                pointers[base + w - 1] = _PARENT_LEFT
            else:
                ndp[w - 1] = dp[w - 1] + er[w - 1]
                pointers[base + w - 1] = _PARENT_UP

            dp, ndp = ndp, dp  # 滚动复用：旧 dp 缓冲下一轮整体覆写

        # 终点：末行累积能量最小列，平局取最小列号
        end = 0
        best = dp[0]
        for c in range(1, w):
            if dp[c] < best:
                best = dp[c]
                end = c

        # 一次回溯
        path = [0] * h
        path[h - 1] = end
        for r in range(h - 1, 0, -1):
            end = end + pointers[r * w + end] - 1
            path[r - 1] = end
        return path

    def seam(self, image):
        """返回最低能量竖缝的列号列表（按行从上到下）；单列返回空列表。"""
        h, w = self._validate(image)
        if w == 1:
            return []
        return self._seam(image, h, w)

    # ------------------------------------------------------------------
    # 删缝
    # ------------------------------------------------------------------
    def remove(self, image):
        """删掉最低能量竖缝，返回宽度减一的新图像（不修改输入）。"""
        h, w = self._validate(image)
        if w == 1:
            # 单列时缝为空：每行删掉唯一像素，返回 h 个空行
            return [[] for _ in range(h)]
        path = self._seam(image, h, w)
        return [
            [px for c, px in enumerate(row) if c != path[r]]
            for r, row in enumerate(image)
        ]

    # ------------------------------------------------------------------
    # 宽度
    # ------------------------------------------------------------------
    def width(self, image):
        """返回图像宽度（列数）。"""
        _, w = self._validate(image)
        return w
