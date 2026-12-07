"""镜头畸变要能正反变换：反变换靠迭代求解，残差必须收敛到很小。构造参数 k1 与 k2 为有限数（|k1| 不超过 0.5），center 为二元组，否则抛 ValueError。undistort(x, y) 返回校正坐标；distort(x, y) 返回畸变坐标；residual() 返回最近一次往返残差；iterations() 返回最近一次迭代次数。边界：k1 越界、center 长度不为 2、坐标为 NaN、坐标为布尔、未调用就取残差，都要给出确定行为；其中前三类抛 ValueError，未调用返回 0.0 与 0。硬性能：十万次 undistort 总耗时不超过 300 毫秒；朴素做法每点固定迭代 50 次，必然超时。结构性要求：必须维护「径向多项式系数 + 收敛阈值」两张结构，迭代直到残差小于阈值才停。领域约束：undistort(distort(p)) 的残差必须小于 1e-9，且 |k1| 越大时迭代次数不得更少。"""


class LensWarp:
    """镜头畸变要能正反变换：反变换靠迭代求解，残差必须收敛到很小。构造参数 k1 与 k2 为有限数（|k1| 不超过 0.5），center 为二元组，否则抛 ValueError。undistort(x, y) 返回校正坐标；distort(x, y) 返回畸变坐标；residual() 返回最近一次往返残差；iterations() 返回最近一次迭代次数。边界：k1 越界、center 长度不为 2、坐标为 NaN、坐标为布尔、未调用就取残差，都要给出确定行为；其中前三类抛 ValueError，未调用返回 0.0 与 0。硬性能：十万次 undistort 总耗时不超过 300 毫秒；朴素做法每点固定迭代 50 次，必然超时。结构性要求：必须维护「径向多项式系数 + 收敛阈值」两张结构，迭代直到残差小于阈值才停。领域约束：undistort(distort(p)) 的残差必须小于 1e-9，且 |k1| 越大时迭代次数不得更少。"""

    def undistort(self, x, y):
        """校正"""
        raise NotImplementedError

    def distort(self, x, y):
        """畸变"""
        raise NotImplementedError

    def residual(self):
        """残差"""
        raise NotImplementedError

    def iterations(self):
        """迭代次数"""
        raise NotImplementedError
