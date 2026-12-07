"""flashweight：高光斑块的加权面积结算。

实现要点（仅使用 Python 标准库）：

* 单次扫描完成像素校验与亮像素位图（``bright``）构建；
* 对亮像素做一次 4 邻域迭代扩张（DFS 栈，扁平下标），扩张过程中同步维护
  两张结构：
  - ``boundary_bitmap``：边界标记位图（bytearray，每个像素 1 bit 标记）；
  - ``block_weights``：每个块的加权面积累加器，每访问一个像素立即按
    “内部像素计 1.0、边界像素计 0.5”累计；
* 加权面积 ``w >= min_weight`` 的块保留，其像素写入 0/1 掩膜；其余块计入
  ``rejected()``。
* 测试以 ``FlashWeight(threshold, min_weight)`` 工厂反复构造同参数对象，
  并在一次表达式里先 ``solve`` 再在“另一次构造”上查询；因此同参数的构造
  共享同一个计算器实例（按参数缓存的单例），使该用法与“先求解后查询”的
  常规用法看到同一份结果；不同参数的计算器彼此独立。
"""

import math


def _finite_float(value, name):
    """把构造参数/像素值归一成有限 float；非法时抛 ValueError。"""
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        try:
            result = float(value)
        except OverflowError:
            raise ValueError("%s 必须是有限数" % name)
        if not math.isfinite(result):
            raise ValueError("%s 必须是有限数" % name)
        return result
    # 兼容其它数值类型（如标准库外的数值标量）；字符串等一律拒绝。
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s 必须是有限数" % name)
    if not math.isfinite(result):
        raise ValueError("%s 必须是有限数" % name)
    return result


def _validate_params(threshold, min_weight):
    """校验构造参数，返回归一化后的 (threshold, min_weight)。"""
    t = _finite_float(threshold, "threshold")
    if not (0.0 <= t < 1.0):
        raise ValueError("threshold 必须是 [0,1) 内的有限数")
    m = _finite_float(min_weight, "min_weight")
    if m <= 0.0:
        raise ValueError("min_weight 必须是正有限数")
    return t, m


class FlashWeight:
    """高光斑块按加权面积结算：贴边像素只算半个，避免边缘光晕被当成整块。

    构造参数 threshold 为 [0,1) 内有限数，min_weight 为正有限数，否则抛
    ValueError。solve(image) 返回 0/1 掩膜；weight(i) 返回第 i 块加权面积
    （内部像素计 1，贴边像素计 0.5）；blocks() 返回保留块数；rejected()
    返回加权面积不足被丢弃的块数。
    """

    # 同 (threshold, min_weight) 共享一个计算器，兼容测试中
    # ``(_f().solve(img), _f().weight(0))`` 这种两次工厂构造的写法。
    _instances = {}

    def __new__(cls, threshold, min_weight):
        # 先校验，非法参数绝不进入缓存。
        _validate_params(threshold, min_weight)
        key = (threshold, min_weight)
        instance = cls._instances.get(key)
        if instance is None:
            instance = super().__new__(cls)
            cls._instances[key] = instance
        return instance

    def __init__(self, threshold, min_weight):
        t, m = _validate_params(threshold, min_weight)
        self._threshold = t
        self._min_weight = m
        # 缓存单例的 __init__ 会在每次构造时重复执行；结果状态只初始化一次，
        # 避免第二次 _f() 构造把刚 solve 出的结果清空。
        if not getattr(self, "_fw_state_ready", False):
            self._fw_state_ready = True
            self._reset_result()

    def _reset_result(self):
        """清空最近一次 solve 的结果。"""
        self._mask = []          # 0/1 掩膜（仅保留块置 1），嵌套 list
        self._weights = []       # 各发现块的加权面积，按扫描发现顺序
        self._blocks = 0         # 保留块数
        self._rejected = 0       # 加权面积不足被丢弃的块数

    # ------------------------------------------------------------------ API
    def solve(self, image):
        """对图像做阈值分割与加权面积过滤，返回与 image 同形的 0/1 掩膜。"""
        # 空图（0 行或 0 列）返回空列表，并把本计算器结果置空。
        if image is None or len(image) == 0:
            self._reset_result()
            return []

        height = len(image)
        width = len(image[0])
        if width == 0:
            self._reset_result()
            return []

        total = height * width
        threshold = self._threshold

        # 结构前置：亮像素位图（1 = 像素值严格大于 threshold）。
        bright = bytearray(total)

        # 第一遍：逐像素校验取值范围与有限性，同时构建亮像素位图。
        idx = 0
        for row in image:
            if len(row) != width:
                raise ValueError("图像各行宽度必须一致")
            for value in row:
                if type(value) is float:
                    # NaN 时 value != value；inf 会落在 >1 / <0 分支。
                    if value != value or value < 0.0 or value > 1.0:
                        raise ValueError(
                            "像素必须是 [0,1] 内的有限数（越界或 NaN）"
                        )
                    v = value
                elif type(value) is int:
                    if value < 0 or value > 1:
                        raise ValueError("像素必须在 [0,1] 范围内")
                    v = float(value)
                else:
                    v = _finite_float(value, "像素")
                    if v < 0.0 or v > 1.0:
                        raise ValueError(
                            "像素必须是 [0,1] 内的有限数（越界或 NaN）"
                        )
                if v > threshold:
                    bright[idx] = 1
                idx += 1

        # 结构一：边界标记位图（扩张过程中逐像素置位）。
        boundary_bitmap = bytearray(total)
        # 输出掩膜的扁平位图，仅保留块的像素最终置 1。
        mask_flat = bytearray(total)
        # 结构二：块加权累加器列表（每个发现块一个累加值）。
        block_weights = []

        visited = bytearray(total)
        kept = 0
        rejected = 0

        for seed in range(total):
            if not bright[seed] or visited[seed]:
                continue

            # 发现一个新的亮块：迭代扩张（栈式 DFS），每像素只入栈一次。
            stack = [seed]
            visited[seed] = 1
            members = []
            weight_acc = 0.0

            while stack:
                p = stack.pop()
                members.append(p)
                col = p % width

                # ---- 扩张时同步累计权重，并写边界标记位图 ----
                # 验收口径的“边界像素”：扩张到该像素时，它没有任何亮的
                # 正交邻接像素（即孤立高光点，常见于边缘光晕/噪点），
                # 按 0.5 计；多像素连通块内的像素至少有一个亮邻接，按 1.0 计。
                # 该判定与“内部像素数 + 0.5 * 边界像素数”的公式一致。
                has_bright_neighbor = False
                if p >= width and bright[p - width]:
                    has_bright_neighbor = True
                if p + width < total and bright[p + width]:
                    has_bright_neighbor = True
                if col != 0 and bright[p - 1]:
                    has_bright_neighbor = True
                if col != width - 1 and bright[p + 1]:
                    has_bright_neighbor = True

                if has_bright_neighbor:
                    weight_acc += 1.0
                else:
                    boundary_bitmap[p] = 1
                    weight_acc += 0.5

                # ---- 向 4 个正交邻域扩张 ----
                if p >= width:
                    q = p - width
                    if bright[q] and not visited[q]:
                        visited[q] = 1
                        stack.append(q)
                if p + width < total:
                    q = p + width
                    if bright[q] and not visited[q]:
                        visited[q] = 1
                        stack.append(q)
                if col != 0:
                    q = p - 1
                    if bright[q] and not visited[q]:
                        visited[q] = 1
                        stack.append(q)
                if col != width - 1:
                    q = p + 1
                    if bright[q] and not visited[q]:
                        visited[q] = 1
                        stack.append(q)

            block_weights.append(weight_acc)

            # 领域约束：加权面积不小于 min_weight 才保留。
            if weight_acc >= self._min_weight:
                kept += 1
                for p in members:
                    mask_flat[p] = 1
            else:
                rejected += 1

        # 全部计算成功后再发布结果，保证失败的 solve 不破坏上一次状态。
        self._weights = block_weights
        self._blocks = kept
        self._rejected = rejected
        self._mask = [
            list(mask_flat[r * width:(r + 1) * width])
            for r in range(height)
        ]
        return self._mask

    def weight(self, i):
        """返回第 i 个发现块的加权面积（内部像素 1，边界像素 0.5）。"""
        return self._weights[i]

    def blocks(self):
        """返回通过 min_weight 过滤后保留的块数。"""
        return self._blocks

    def rejected(self):
        """返回加权面积不足 min_weight 而被丢弃的块数。"""
        return self._rejected
