# 高精度曲面建模 · v0.3.1

[English](surfaces.en.md) · [图文教程](tutorial.md) · [曲面器皿](../examples/surfaces.json) · [基本操作](../README.md#任务格式)

项目是 `{"name":"任务名","interval":0.35,"steps":[{"label":"步骤名","ops":[…]}]}`。步骤末尾存不可变检查点，按部件分组，避免每个螺丝都保存整个工程。对象名全局唯一，支持中文、字母、数字、空格、点、中点、连字符和下划线，最多 32 字符、60 个 UTF-8 字节。坐标单位米，角度为度。始终使用 3 个数表示空间点。颜色为六位 sRGB 十六进制字符串，不带井号。

## 从三视图生成高精度曲面

对齐正、侧、背视图的地面和高度锚点。按高度采样中心、宽度、前后深度。用轮廓及曲率控制截面间距。非对称壳面从参数函数求二维点阵，单独生成眼眶、拼缝、连接件及厚度。优先使用真实截面及路径，按零件分别下达动作。不要用低精度球体替代复杂表面。可根据参考计算数千个零件，不要在计划中放 Python、文件路径或网络地址。

在空目录中用 Python 运行下面的代码，即可生成一份独立的 `panel.json`。在插件中选择 **载入 JSON 任务**，打开这个文件。可以修改公式调整尺寸和形状，下次生成时换一个文件名。每个截面点数相同，列顺序一致。不要在闭合截面末尾重复首点。

```python
import json
from math import sin, cos, pi
rows = []
for j in range(65):
    z = j / 64
    r = .15 + .027 * sin(pi*z)
    angles = [(i/128-.5) * 1.8 for i in range(129)]
    rows.append([[r*sin(a), -.83*r*cos(a), .24*z] for a in angles])
ops = [
    dict(op="view", at=[.18,-.63,.26], target=[0,0,.12]),
    dict(op="grid", name="壳面", at=[0,0,0], color="CDD3DB", rows=rows, duration=6),
    dict(op="wall", name="壳面", thickness=.002, duration=1.5),
    dict(op="bevel", name="壳面", width=.00032, segments=4, duration=1.8),
]
plan = dict(name="弧形面板", interval=.35, steps=[dict(label="外壳", ops=ops)])
with open("panel.json", "x", encoding="utf-8") as file:
    json.dump(plan, file, ensure_ascii=False)
```

## 可用指令

- 除 view、preview 外，每个指令需要 name。新几何体都需要 at 和 color。rot 为可选 XYZ 欧拉角。时间参数 duration 为 0.12 至 15 秒。大件建议 3 至 8 秒，配件应有足够时间看清。interval 为存档间隔，0.25 至 60 秒。
- group 仅需 name、at。group 和以下五种曲面操作可带 collection、parent 和 rot。parent 必须指向前面创建的 group，坐标为父级局部坐标。
- grid 接收 rows 三维截面点阵，可选 cyclic 环绕、cap 封口、flip 翻面、smooth 平滑和 subdivisions 截面间细分。默认不环绕，封口须环绕。
- loft 使用 sections，每行是 [中心X,中心Y,Z,X半径,Y半径]。lathe 使用 profile，每行 [Z,半径]。两者默认环绕封口，半径为正，可选 cap、flip、segments 圆周点数 3 至 8192、subdivisions 1 至 64。曲面按行递增，行间可用保形三次插值。
- tube 使用 path 三维控制点和 radius。可选 bezier、cyclic 和 resolution 0 至 12。曲线保留可编辑控制点。
- mesh 使用 vertices 三维点和 faces 从零开始的面索引数组，按面片生成，适用于不规则拓扑。按实际施工顺序排序面，优先用 grid 做有规律的壳体。grid 或 mesh 可带逐顶点 uv。
- wall 指定 thickness，可选 offset 和 even。bevel 指定 width，可选 segments 1 至 12、angle、clamp、weighted。
- box、cylinder、sphere、torus 指定 size 三维尺寸。stretch 用 size 和可选 anchor。extrude 需要 face、distance，可选 taper。inset 需要 face、factor。平端面挤出及内插只适用于 box 或 cylinder，圆柱仅 ±Z。face 和 anchor 使用 "+X"、"-Z" 等。move 用 at，rotate 用 rot。
- material 需要 finish（metal、plastic、glass）和 color，允许 roughness、metallic、specular、transmission、ior、coat、coat_roughness、emission 和 glow。targets 可列出同材质其他零件。节点在前台逐步生成。tune 修改已有节点材质。assign 通过 source 引用已上材质的对象。可选 texture 为 {width,height,rgb}，rgb 是由下到上的原始 sRGB8 三通道字节的 Base64。grain 为 {scale,depth,strength,low,high} 的细微噪波和凹凸。
- view 使用 at、target。focus 使用已有几何对象名和可选 direction、distance。设置合适局部视角再开始一组细节。最后拉远，保留全景。
- preview 用 mode 指定 solid 或 rendered，可选 strength。模型成形后再用 rendered 检查场景灯光和高光。light、relight 用 at、target、power、width，可选 color。新灯光可选 shape 和 height。camera 用 at、target、lens，可选 ortho 正交宽度。最后创建的相机为活动相机。
- JSON 上限 128 MiB，单片网格上限 100 万采样点。提交失败应先检查出错字段并修复。不要改成其他执行渠道。
