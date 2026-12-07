"""蛇形扫描不是噱头：反向行必须把扩散权重做镜像，否则图案会出现斜纹。构造参数 levels 取 2 到 256 的整数，否则抛 ValueError。quantize(image) 返回量化图；mirrored(row) 返回该行扫描方向（True 表示反向）；diffused() 返回累计扩散误差；error(image) 返回平均绝对误差；palette() 返回级数。边界：levels 越界、像素越界、像素 NaN、空图、单列图像，都要给出确定行为；其中前三类抛 ValueError，空图返回空列表。硬性能：二十万像素 quantize 总耗时不超过 300 毫秒；朴素做法每像素重扫邻域，必然超时。结构性要求：必须维护「误差缓冲 + 行方向标记」两张结构，每像素只做一次取整与四次加权推误差。领域约束：正向行权重为右 7/16、左下 3/16、下 5/16、右下 1/16；反向行必须镜像为左 7/16、右下 3/16、下 5/16、左下 1/16。"""

# Floyd–Steinberg 权重（/16），反向行为正向行的水平镜像
_W_RIGHT = 7 / 16   # 正向：右；反向：左
_W_DOWN_NEAR = 3 / 16   # 正向：左下；反向：右下
_W_DOWN = 5 / 16   # 下（镜像不变）
_W_DOWN_FAR = 1 / 16   # 正向：右下；反向：左下


class DitherSerp:
    """蛇形扫描不是噱头：反向行必须把扩散权重做镜像，否则图案会出现斜纹。构造参数 levels 取 2 到 256 的整数，否则抛 ValueError。quantize(image) 返回量化图；mirrored(row) 返回该行扫描方向（True 表示反向）；diffused() 返回累计扩散误差；error(image) 返回平均绝对误差；palette() 返回级数。边界：levels 越界、像素越界、像素 NaN、空图、单列图像，都要给出确定行为；其中前三类抛 ValueError，空图返回空列表。硬性能：二十万像素 quantize 总耗时不超过 300 毫秒；朴素做法每像素重扫邻域，必然超时。结构性要求：必须维护「误差缓冲 + 行方向标记」两张结构，每像素只做一次取整与四次加权推误差。领域约束：正向行权重为右 7/16、左下 3/16、下 5/16、右下 1/16；反向行必须镜像为左 7/16、右下 3/16、下 5/16、左下 1/16。"""

    def __init__(self, levels):
        """构造"""
        if isinstance(levels, bool) or not isinstance(levels, int):
            raise ValueError("levels 必须是整数")
        if not 2 <= levels <= 256:
            raise ValueError("levels 必须取 2 到 256 的整数")
        self._levels = levels
        # 结构一：误差缓冲（当前行 + 下一行，两侧各留 1 像素哨兵以免边界判断）
        self._err_cur = []
        self._err_nxt = []
        # 结构二：行方向标记（True 表示该行反向扫描）
        self._row_mirrored = []
        self._diffused = 0.0

    def quantize(self, image):
        """量化"""
        if not image:
            return []
        width = len(image[0])
        if width == 1:
            raise ValueError("单列图像无法做水平误差扩散")
        for row in image:
            if len(row) != width:
                raise ValueError("图像各行宽度必须一致")
        step = self._levels - 1
        inv = 1.0 / step
        w7 = _W_RIGHT
        w3 = _W_DOWN_NEAR
        w5 = _W_DOWN
        w1 = _W_DOWN_FAR
        # 误差缓冲：索引 i = x + 1，两侧哨兵吸收越界推送
        cur = [0.0] * (width + 2)
        nxt = [0.0] * (width + 2)
        self._row_mirrored = [bool(r & 1) for r in range(len(image))]
        total = 0.0
        out = []
        for r, row in enumerate(image):
            orow = [0.0] * width
            if r & 1:
                # 反向行：权重水平镜像（左 7/16、右下 3/16、下 5/16、左下 1/16）
                for x in range(width - 1, -1, -1):
                    v = row[x]
                    if not v >= 0.0:  # 同时拦截负值与 NaN
                        raise ValueError("像素必须非负且非 NaN")
                    i = x + 1
                    v += cur[i]
                    q = round(v * step) * inv
                    e = v - q
                    if q < 0.0:
                        q = 0.0
                    elif q > 1.0:
                        q = 1.0
                    orow[x] = q
                    total += e if e >= 0.0 else -e
                    cur[i - 1] += e * w7
                    nxt[i + 1] += e * w3
                    nxt[i] += e * w5
                    nxt[i - 1] += e * w1
            else:
                # 正向行：右 7/16、左下 3/16、下 5/16、右下 1/16
                for x in range(width):
                    v = row[x]
                    if not v >= 0.0:
                        raise ValueError("像素必须非负且非 NaN")
                    i = x + 1
                    v += cur[i]
                    q = round(v * step) * inv
                    e = v - q
                    if q < 0.0:
                        q = 0.0
                    elif q > 1.0:
                        q = 1.0
                    orow[x] = q
                    total += e if e >= 0.0 else -e
                    cur[i + 1] += e * w7
                    nxt[i - 1] += e * w3
                    nxt[i] += e * w5
                    nxt[i + 1] += e * w1
            out.append(orow)
            cur, nxt = nxt, cur
            for i in range(width + 2):
                nxt[i] = 0.0
        self._err_cur = cur
        self._err_nxt = nxt
        self._diffused += total
        count = len(image) * width
        self._last_error = total / count if count else 0.0
        return out

    def mirrored(self, row):
        """行方向"""
        return row % 2 == 1

    def diffused(self):
        """扩散误差"""
        return self._diffused

    def error(self, image):
        """平均误差"""
        if not image:
            return 0.0
        self.quantize(image)
        return self._last_error

    def palette(self):
        """级数"""
        return self._levels
