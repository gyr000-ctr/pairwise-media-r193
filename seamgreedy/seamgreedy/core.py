"""删一条最低能量竖缝就够了：要求给出能量图、缝路径，以及删后图像。构造参数 无；energy(image) 返回梯度能量矩阵。seam(image) 返回最低能量竖缝的列号列表（按行）；remove(image) 返回删掉该缝后的图像；width(image) 返回宽度。边界：图为空、行宽不等、像素 NaN、单列图像、像素越界，都要给出确定行为；全部抛 ValueError（单列返回空缝）。硬性能：四百万像素求一次缝总耗时不超过 400 毫秒；朴素做法枚举全部路径，必然超时。结构性要求：必须维护「能量矩阵 + 逐行回溯指针」，一次动态规划加一次回溯。领域约束：seam 必须是相邻行列号差不超过 1 的连通路径，且其能量和为该图所有连通路径中的最小值。"""


class SeamGreedy:
    """删一条最低能量竖缝就够了：要求给出能量图、缝路径，以及删后图像。构造参数 无；energy(image) 返回梯度能量矩阵。seam(image) 返回最低能量竖缝的列号列表（按行）；remove(image) 返回删掉该缝后的图像；width(image) 返回宽度。边界：图为空、行宽不等、像素 NaN、单列图像、像素越界，都要给出确定行为；全部抛 ValueError（单列返回空缝）。硬性能：四百万像素求一次缝总耗时不超过 400 毫秒；朴素做法枚举全部路径，必然超时。结构性要求：必须维护「能量矩阵 + 逐行回溯指针」，一次动态规划加一次回溯。领域约束：seam 必须是相邻行列号差不超过 1 的连通路径，且其能量和为该图所有连通路径中的最小值。"""

    def energy(self, image):
        """能量图"""
        raise NotImplementedError

    def seam(self, image):
        """最低能量缝"""
        raise NotImplementedError

    def remove(self, image):
        """删缝"""
        raise NotImplementedError

    def width(self, image):
        """宽度"""
        raise NotImplementedError
