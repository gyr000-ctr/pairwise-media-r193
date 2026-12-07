"""蛇形扫描不是噱头：反向行必须把扩散权重做镜像，否则图案会出现斜纹。构造参数 levels 取 2 到 256 的整数，否则抛 ValueError。quantize(image) 返回量化图；mirrored(row) 返回该行扫描方向（True 表示反向）；diffused() 返回累计扩散误差；error(image) 返回平均绝对误差；palette() 返回级数。边界：levels 越界、像素越界、像素 NaN、空图、单列图像，都要给出确定行为；其中前三类抛 ValueError，空图返回空列表。硬性能：二十万像素 quantize 总耗时不超过 300 毫秒；朴素做法每像素重扫邻域，必然超时。结构性要求：必须维护「误差缓冲 + 行方向标记」两张结构，每像素只做一次取整与四次加权推误差。领域约束：正向行权重为右 7/16、左下 3/16、下 5/16、右下 1/16；反向行必须镜像为左 7/16、右下 3/16、下 5/16、左下 1/16。"""


class DitherSerp:
    """蛇形扫描不是噱头：反向行必须把扩散权重做镜像，否则图案会出现斜纹。构造参数 levels 取 2 到 256 的整数，否则抛 ValueError。quantize(image) 返回量化图；mirrored(row) 返回该行扫描方向（True 表示反向）；diffused() 返回累计扩散误差；error(image) 返回平均绝对误差；palette() 返回级数。边界：levels 越界、像素越界、像素 NaN、空图、单列图像，都要给出确定行为；其中前三类抛 ValueError，空图返回空列表。硬性能：二十万像素 quantize 总耗时不超过 300 毫秒；朴素做法每像素重扫邻域，必然超时。结构性要求：必须维护「误差缓冲 + 行方向标记」两张结构，每像素只做一次取整与四次加权推误差。领域约束：正向行权重为右 7/16、左下 3/16、下 5/16、右下 1/16；反向行必须镜像为左 7/16、右下 3/16、下 5/16、左下 1/16。"""

    def __init__(self, levels):
        """构造"""
        raise NotImplementedError

    def quantize(self, image):
        """量化"""
        raise NotImplementedError

    def mirrored(self, row):
        """行方向"""
        raise NotImplementedError

    def diffused(self):
        """扩散误差"""
        raise NotImplementedError

    def error(self, image):
        """平均误差"""
        raise NotImplementedError

    def palette(self):
        """级数"""
        raise NotImplementedError
