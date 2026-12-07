# tonefit

## 题面（可直接粘贴）

曲线要保单调不能只靠节点：切线必须限幅，否则两个节点之间会回勾。构造参数 points 是升序 (x, y) 序列（x 严格递增、y 单调不减），否则抛 ValueError。eval(x) 返回插值；slopes() 返回各节点切线（限幅后）；monotone() 返回是否单调；knots() 返回节点数。边界：节点为空、x 不递增、y 非单调、x 越界、x 为 NaN，都要给出确定行为；其中前三类抛 ValueError，越界返回端点值。硬性能：二十万次 eval 总耗时不超过 200 毫秒；朴素做法每次重算切线，必然超时。结构性要求：必须维护「节点 + 限幅后切线」两张表，eval 只做一次段定位与三次多项式求值。领域约束：切线必须做过 Fritsch-Carlson 限幅（每个切线不超过相邻割线斜率的三倍上限），且曲线在节点处精确通过。 工作目录为仓库内的 tonefit/。 验收：cd tonefit && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd tonefit && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
