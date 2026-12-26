---
name: 守门员
description: 智巢小胶囊守门员：先本地判会不会（快排/迪杰斯特拉/认6类几何图），会就本地秒答，不会就拒答并给理由。用户说「守门员」「智巢」「小胶囊」「这个我会不会」或问快排/最短路怎么写、几何图形是什么时用。
---

# 守门员

本地零成本小胶囊：先让它判“会不会”，会就本地答，不会再转大模型。

## 命令（在本技能目录下）
- 文本：`python 智巢L7胶囊/main.py ask "用Python写快速排序"`
- 拒答：`python 智巢L7胶囊/main.py ask "红黑树插入平衡算法"`
- 自测：`python 智巢L7胶囊/main.py 自测`
- 看图：`python 智巢L7胶囊/main.py 看图 智巢L7胶囊/测试/L1_单图_圆.png`（需要 Pillow）
- 代码接入：`from zhichao.gate import ask`，返回 `answered`/`answer`/`reason`

## 平台
- Windows 本地用 `python`；云主机用 `python3`。命令都在本技能目录下跑。
- 看图要 Pillow（两台机都装好了）。

## 闸
- 只答已固化的 2 个算法（quicksort、dijkstra）+ 1 个看图技能（6 类几何图，32×32 灰度）。
- 其它一律拒答，不许编；不认真实照片。

## 验收
- `main.py 自测` 输出：路由自测 10/10，沙盒单测 49/49。
