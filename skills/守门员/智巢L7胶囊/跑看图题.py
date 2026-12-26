#!/usr/bin/env python3
"""L1 看图题：自己渲染小学几何图 → 训练 32×32 小视觉前端 → 量化固化胶囊 + 遮图测试。"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhichao import vision as V

CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "胶囊")
TEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "测试")


def main():
    t0 = time.time()
    print("渲染训练集 6 类 × 900 ...", flush=True)
    Xtr, ytr = V.make_dataset(900, seed=101, occlude=False)
    Xcl, ycl = V.make_dataset(300, seed=202, occlude=False)
    Xoc, yoc = V.make_dataset(300, seed=303, occlude=True)
    print(f"渲染完：训练 {len(ytr)}，干净测试 {len(ycl)}，遮图测试 {len(yoc)}，{time.time()-t0:.1f}s", flush=True)

    t = time.time()
    model = V.train(Xtr, ytr, epochs=30, batch=64, lr=0.003, seed=7)
    print(f"训练完 {time.time()-t:.1f}s", flush=True)
    m_clean = V.evaluate(model, Xcl, ycl)
    m_occ = V.evaluate(model, Xoc, yoc)
    print("float 干净：", m_clean)
    print("float 遮图：", m_occ)

    cap = {"capsule": "L1_看图", "version": "0.1.0", "arch": "32x32 -> 64(ReLU) -> 6 softmax, int8",
           "classes": V.SHAPES, "abstain": 0.40, **V.quantize(model)}
    path = os.path.join(CAP, "L1_看图.json")
    json.dump(cap, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    size = os.path.getsize(path)
    print(f"胶囊 {os.path.basename(path)}：{size} B")

    # 量化后重新评一遍
    q_clean = V.evaluate(V.dequantize(cap), Xcl, ycl)
    q_occ = V.evaluate(V.dequantize(cap), Xoc, yoc)
    print("int8 干净：", q_clean)
    print("int8 遮图：", q_occ)
    drop = round((q_clean["准确率"] - q_occ["准确率"]) * 100, 1)
    print(f"遮图后准确率掉 {drop} 个百分点")

    # 出 6 类 × 2 行样例图（干净 / 遮图），带预测标签
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(404)
    cell, pad, top = 128, 12, 22
    W = len(V.SHAPES) * (cell + pad) + pad
    H = top + 2 * (cell + pad + 38) + pad
    canvas = Image.new("RGB", (W, H), (250, 250, 248))
    dr = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 13)
    except Exception:
        font = ImageFont.load_default()
    for row, occ in enumerate((False, True)):
        for ci, sh in enumerate(V.SHAPES):
            img = V.render(sh, rng, occlude=occ)
            pred, conf = V.predict(cap, img)
            big = Image.fromarray((img * 255).astype(np.uint8)).resize((cell, cell), Image.NEAREST).convert("RGB")
            x = pad + ci * (cell + pad)
            y = top + row * (cell + pad + 38)
            canvas.paste(big, (x, y))
            ok = "✓" if pred == sh else "✗"
            color = (30, 120, 60) if ok else (190, 40, 40)
            dr.text((x, y + cell + 1), f"真:{sh}", fill=(60, 60, 60), font=font)
            dr.text((x, y + cell + 19), f"猜:{pred or '拒答'} {conf:.0%} {ok}", fill=color, font=font)
    os.makedirs(TEST, exist_ok=True)
    sample = os.path.join(TEST, "L1_看图样例.png")
    canvas.save(sample)
    print("样例图：", sample)

    out = {"float_干净": m_clean, "float_遮图": m_occ, "int8_干净": q_clean, "int8_遮图": q_occ,
           "遮图掉百分点": drop, "胶囊字节": size, "测试图": sample}
    json.dump(out, open(os.path.join(CAP, "L1_看图_结果.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"总耗时 {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
