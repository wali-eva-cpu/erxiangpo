"""L1 看图题：自造小学几何图 + 32×32 小视觉前端。

纯 numpy，无 Transformer：把 32×32 灰度图展平，接 1024→64(ReLU)→6 的 MLP，
权重存 int8（约 66 KB），训练用反传。图形由几何隐式方程程序化渲染，
随机位置/大小/旋转/噪声；另渲染「遮图」测试集（随机盖掉 22%~30% 面积）看掉多少。
"""
import base64
import json

import numpy as np

SHAPES = ["圆", "正方形", "长方形", "三角形", "椭圆", "五角星"]
SIZE = 32
IN_DIM = SIZE * SIZE
HIDDEN = 64


def _inside(shape, x, y):
    """x,y 为归一化局部坐标（-1..1）。"""
    if shape == "圆":
        return x * x + y * y <= 1.0
    if shape == "正方形":
        return (np.abs(x) <= 0.78) & (np.abs(y) <= 0.78)
    if shape == "长方形":
        return (np.abs(x) <= 0.98) & (np.abs(y) <= 0.46)
    if shape == "三角形":
        return (y >= -0.92) & (y <= 0.78) & (np.abs(x) <= 0.92 * (y + 0.92) / 1.70)
    if shape == "椭圆":
        return (x / 1.0) ** 2 + (y / 0.56) ** 2 <= 1.0
    if shape == "五角星":
        ang = np.arctan2(y, x)
        r = np.sqrt(x * x + y * y)
        bound = 0.38 + 0.62 * np.maximum(0.0, np.cos(5 * (ang - np.pi / 2))) ** 0.9
        return r <= bound
    raise ValueError(shape)


def render(shape, rng, occlude=False, noise=0.06, ss=2):
    """渲染一张 32×32 的图（2× 超采样抗锯齿）。"""
    n = SIZE * ss
    g = (np.arange(n) + 0.5) / n * 2 - 1
    xx, yy = np.meshgrid(g, g)
    ang = rng.uniform(0, 2 * np.pi)
    cx, cy = rng.uniform(-0.16, 0.16, 2)
    s = rng.uniform(0.58, 0.92)
    dx, dy = (xx - cx) / s, (yy - cy) / s
    c, sn = np.cos(ang), np.sin(ang)
    lx = dx * c + dy * sn
    ly = -dx * sn + dy * c
    mask = _inside(shape, lx, ly).astype(np.float64)
    img = mask.reshape(SIZE, ss, SIZE, ss).mean(axis=(1, 3))
    img = (img * 0.85 + 0.1) * np.ones((SIZE, SIZE))
    if occlude:
        w = int(SIZE * rng.uniform(0.45, 0.58))
        h = int(SIZE * rng.uniform(0.45, 0.58))
        ox = int(rng.integers(0, SIZE - w + 1))
        oy = int(rng.integers(0, SIZE - h + 1))
        img[oy:oy + h, ox:ox + w] = 0.5  # 灰色块遮住
    img = img + rng.normal(0, noise, img.shape)
    return np.clip(img, 0, 1).astype(np.float32)


def make_dataset(n_per_class, seed, occlude=False):
    rng = np.random.default_rng(seed)
    X, y = [], []
    for ci, sh in enumerate(SHAPES):
        for _ in range(n_per_class):
            X.append(render(sh, rng, occlude=occlude).ravel())
            y.append(ci)
    X = np.stack(X)
    y = np.array(y, dtype=np.int64)
    idx = rng.permutation(len(y))
    return X[idx], y[idx]


def init_mlp(seed):
    rng = np.random.default_rng(seed)
    W1 = (rng.normal(0, np.sqrt(2.0 / IN_DIM), (IN_DIM, HIDDEN))).astype(np.float32)
    b1 = np.zeros(HIDDEN, dtype=np.float32)
    W2 = (rng.normal(0, np.sqrt(2.0 / HIDDEN), (HIDDEN, len(SHAPES)))).astype(np.float32)
    b2 = np.zeros(len(SHAPES), dtype=np.float32)
    return {"W1": W1, "b1": b1, "W2": W2, "b2": b2}


def forward(model, X):
    z1 = X @ model["W1"] + model["b1"]
    h = np.maximum(z1, 0)
    logits = h @ model["W2"] + model["b2"]
    return h, logits


def softmax(logits):
    z = logits - logits.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def train(X, y, epochs=24, batch=64, lr=0.08, seed=7):
    rng = np.random.default_rng(seed)
    model = init_mlp(seed)
    params = ["W1", "b1", "W2", "b2"]
    m = {k: np.zeros_like(v) for k, v in model.items()}
    v = {k: np.zeros_like(v) for k, v in model.items()}
    step = 0
    n = len(y)
    for ep in range(epochs):
        idx = rng.permutation(n)
        for s in range(0, n, batch):
            ii = idx[s:s + batch]
            xb, yb = X[ii], y[ii]
            h, logits = forward(model, xb)
            p = softmax(logits)
            p[np.arange(len(yb)), yb] -= 1.0
            p /= len(yb)
            grads = {
                "W2": h.T @ p,
                "b2": p.sum(axis=0),
            }
            dh = p @ model["W2"].T
            dh[h <= 0] = 0
            grads["W1"] = xb.T @ dh
            grads["b1"] = dh.sum(axis=0)
            step += 1
            for k in params:
                g = grads[k] + 1e-4 * model[k]
                m[k] = 0.9 * m[k] + 0.1 * g
                v[k] = 0.999 * v[k] + 0.001 * (g * g)
                mh = m[k] / (1 - 0.9 ** step)
                vh = v[k] / (1 - 0.999 ** step)
                model[k] -= lr * mh / (np.sqrt(vh) + 1e-8)
    return model


def evaluate(model, X, y, abstain=0.40):
    _, logits = forward(model, X)
    p = softmax(logits)
    pred = p.argmax(axis=1)
    conf = p.max(axis=1)
    ok_mask = conf >= abstain
    acc = float((pred == y).mean())
    covered = float(ok_mask.mean())
    acc_cov = float((pred[ok_mask] == y[ok_mask]).mean()) if ok_mask.any() else 0.0
    return {"准确率": round(acc, 4), "拒答率": round(1 - covered, 4), "答了且对": round(acc_cov, 4)}


def quantize(model):
    """权重 int8 量化（对称，逐层一个 scale），偏置留 float。"""
    out = {}
    for k in ("W1", "W2"):
        W = model[k]
        scale = float(np.max(np.abs(W)) / 127.0)
        q = np.clip(np.round(W / scale), -127, 127).astype(np.int8)
        out[k + "_q"] = base64.b64encode(q.tobytes()).decode()
        out[k + "_scale"] = scale
        out[k + "_shape"] = list(W.shape)
    out["b1"] = [round(float(x), 4) for x in model["b1"]]
    out["b2"] = [round(float(x), 4) for x in model["b2"]]
    return out


def dequantize(cap):
    model = {}
    for k in ("W1", "W2"):
        q = np.frombuffer(base64.b64decode(cap[k + "_q"]), dtype=np.int8)
        model[k] = (q.astype(np.float32) * cap[k + "_scale"]).reshape(cap[k + "_shape"])
    model["b1"] = np.array(cap["b1"], dtype=np.float32)
    model["b2"] = np.array(cap["b2"], dtype=np.float32)
    return model


def predict(cap, img, abstain=0.40):
    """img: 32×32 float 0..1。返回 (图形名 or None, 置信度)。"""
    model = dequantize(cap)
    x = np.asarray(img, dtype=np.float32).reshape(1, -1)
    _, logits = forward(model, x)
    p = softmax(logits)[0]
    ci = int(p.argmax())
    conf = float(p[ci])
    if conf < abstain:
        return None, conf
    return SHAPES[ci], conf