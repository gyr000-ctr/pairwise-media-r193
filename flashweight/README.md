# flashweight

## 题面（可直接粘贴）

高光斑块按加权面积结算：贴边像素只算半个，避免边缘光晕被当成整块。构造参数 threshold 为 [0,1) 内有限数，min_weight 为正有限数，否则抛 ValueError。solve(image) 返回 0/1 掩膜；weight(i) 返回第 i 块加权面积（内部像素计 1，贴边像素计 0.5）；blocks() 返回保留块数；rejected() 返回加权面积不足被丢弃的块数。边界：threshold 越界、min_weight 非正、像素越界、像素 NaN、空图，都要给出确定行为；其中前四类抛 ValueError，空图返回空列表。硬性能：二十万像素 solve 一次总耗时不超过 300 毫秒；朴素做法对每个亮像素重扫全图，必然超时。结构性要求：必须维护「边界标记位图 + 块加权累加器」两张结构，扩张时同步累计权重。领域约束：块的加权面积必须等于内部像素数加 0.5 乘边界像素数，且只有加权面积不小于 min_weight 的块才保留。 工作目录为仓库内的 flashweight/。 验收：cd flashweight && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd flashweight && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
