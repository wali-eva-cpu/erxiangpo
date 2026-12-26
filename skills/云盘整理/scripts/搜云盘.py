#!/usr/bin/env python3
"""云盘索引极速检索：中文/英文 2-gram TF-IDF 向量 + 精确子串加权。"""
import json, math, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "assets", "cloud_index.json")

def grams(s):
    s = re.sub(r"\s+", " ", s.lower().strip())
    out = []
    for part in re.findall(r"[a-z0-9_.\-]+|[\u4e00-\u9fff]+", s):
        if re.match(r"[\u4e00-\u9fff]", part):
            if len(part) == 1: out.append(part)
            else: out += [part[i:i+2] for i in range(len(part)-1)]
        else:
            if part: out.append(part)
    return out

def tag_text(r):
    t = r.get("tags") or r.get("标签") or ""
    if isinstance(t, list):
        return " ".join(str(x) for x in t)
    return str(t)

class Search:
    def __init__(self, path=DATA):
        self.rows = json.load(open(path, encoding="utf-8"))
        self.texts = [r["path"] + " " + tag_text(r) for r in self.rows]
        self.tfs = [Counter(grams(t + " " + r["type"] + " " + r["token"])) for t, r in zip(self.texts, self.rows)]
        df = Counter()
        for tf in self.tfs: df.update(tf.keys())
        n = len(self.rows)
        self.idf = {k: math.log((n + 1) / (v + 1)) + 1 for k, v in df.items()}
        self.norms = [math.sqrt(sum((1 + math.log(c)) ** 2 * self.idf[g] ** 2 for g, c in tf.items())) or 1 for tf in self.tfs]
    def search(self, q, k=8):
        terms = [t.lower() for t in q.split() if t.strip()]
        qg = grams(q); qt = Counter(qg)
        if not qt: return []
        qn = math.sqrt(sum((1 + math.log(c)) ** 2 * self.idf.get(g, 0) ** 2 for g, c in qt.items())) or 1
        scored = []
        for i, tf in enumerate(self.tfs):
            score = 0.0
            for g, c in qt.items():
                if g in tf:
                    score += (1 + math.log(tf[g])) * (1 + math.log(c)) * self.idf.get(g, 0) ** 2
            score /= (self.norms[i] * qn)
            text = self.texts[i].lower()
            exact = sum(1 for t in terms if t and t in text)
            if exact: score += exact * 2.0
            if exact == len(terms) and len(terms) > 1: score += 2.0
            if score > 0: scored.append((score, i))
        scored.sort(reverse=True)
        return [(self.rows[i], sc) for sc, i in scored[:k]]

def main():
    if len(sys.argv) < 2:
        print("用法: python3 搜云盘.py <关键词>"); return
    q = " ".join(sys.argv[1:])
    for r, sc in Search().search(q):
        tg = tag_text(r)
        print(f"[{sc:.2f}] {r['path']}  ({r['type']})  {r['token']}" + (f"  标签:{tg}" if tg else ""))

if __name__ == "__main__":
    main()