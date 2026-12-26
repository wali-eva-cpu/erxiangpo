#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_闭环.py — 二向箔核心的自动化测试（只用标准库 unittest）

用法：python3 -m unittest discover -s tests -v
每条测试都在临时副本里跑，不脏正本。
"""
import os, shutil, subprocess, sys, tempfile, unittest

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _copy():
    d = tempfile.mkdtemp(prefix="erxiang_")
    dst = os.path.join(d, "二向箔")
    os.makedirs(dst)
    for name in ("core", "演示", "定时", "二向箔.py", "README.md"):
        s = os.path.join(SRC, name)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(dst, name))
        else:
            shutil.copy2(s, os.path.join(dst, name))
    os.makedirs(os.path.join(dst, "skills"), exist_ok=True)
    return dst


def run(root, *args):
    r = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class 闭环测试(unittest.TestCase):
    def setUp(self):
        self.root = _copy()

    def tearDown(self):
        shutil.rmtree(os.path.dirname(self.root), ignore_errors=True)

    def test_记忆写入与混合检索(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        self.assertEqual(run(self.root, mem, "记", "原话", "瓦力喜欢二向箔")[0], 0)
        self.assertEqual(run(self.root, mem, "记", "事实", "二向箔是闭环系统")[0], 0)
        rc, out = run(self.root, mem, "搜", "闭环")
        self.assertEqual(rc, 0)
        self.assertIn("二向箔是闭环系统", out)

    def test_记忆摘要收口(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        run(self.root, mem, "记", "原话", "第一句")
        rc, out = run(self.root, mem, "摘要")
        self.assertEqual(rc, 0)
        self.assertIn("已收口", out)

    def test_回滚改坏再还原(self):
        back = os.path.join(self.root, "core", "回滚", "回滚.py")
        self.assertEqual(run(self.root, back, "快照", "测试")[0], 0)
        with open(os.path.join(self.root, "README.md"), "a", encoding="utf-8") as f:
            f.write("\n垃圾行\n")
        rc, out = run(self.root, back, "验")
        self.assertIn("改过 1", out)
        self.assertEqual(run(self.root, back, "回")[0], 0)
        rc, out = run(self.root, back, "验")
        self.assertIn("改过 0", out)
        self.assertIn("丢了 0", out)

    def test_技能体检(self):
        lint = os.path.join(self.root, "core", "体检", "skill_lint.py")
        sk = os.path.join(self.root, "tmp_skill")
        os.makedirs(sk)
        open(os.path.join(sk, "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: 测试\ndescription: 用于测试的假技能，触发词测试。\n---\n\n正文\n")
        rc, out = run(self.root, lint, sk, "--brief")
        self.assertIn("全过", out)

    def test_守夜一行过(self):
        night = os.path.join(self.root, "core", "守夜", "守夜.py")
        rc, out = run(self.root, night)
        self.assertEqual(rc, 0)
        self.assertIn("全过", out)

    def test_一键跑一圈(self):
        rc, out = run(self.root, os.path.join(self.root, "二向箔.py"), "1")
        self.assertEqual(rc, 0)
        self.assertIn("五步全过", out)


if __name__ == "__main__":
    unittest.main()
