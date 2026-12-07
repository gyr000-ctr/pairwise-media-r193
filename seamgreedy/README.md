# seamgreedy

## 题面（可直接粘贴）

删一条最低能量竖缝就够了：要求给出能量图、缝路径，以及删后图像。构造参数 无；energy(image) 返回梯度能量矩阵。seam(image) 返回最低能量竖缝的列号列表（按行）；remove(image) 返回删掉该缝后的图像；width(image) 返回宽度。边界：图为空、行宽不等、像素 NaN、单列图像、像素越界，都要给出确定行为；全部抛 ValueError（单列返回空缝）。硬性能：四百万像素求一次缝总耗时不超过 400 毫秒；朴素做法枚举全部路径，必然超时。结构性要求：必须维护「能量矩阵 + 逐行回溯指针」，一次动态规划加一次回溯。领域约束：seam 必须是相邻行列号差不超过 1 的连通路径，且其能量和为该图所有连通路径中的最小值。 工作目录为仓库内的 seamgreedy/。 验收：cd seamgreedy && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd seamgreedy && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
