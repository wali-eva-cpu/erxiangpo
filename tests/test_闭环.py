#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_闭环.py — 二向箔核心的自动化测试（只用标准库 unittest）

用法：python3 -m unittest discover -s tests -v
每条测试都在临时副本里跑，不脏正本。
"""
import json, os, shutil, subprocess, sys, tempfile, unittest

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _copy():
    d = tempfile.mkdtemp(prefix="erxiang_")
    dst = os.path.join(d, "二向箔")
    os.makedirs(dst)
    for name in ("core", "演示", "定时", "tools", "二向箔.py", "README.md", "二向箔_总纲.md", "install.sh"):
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
        with open(os.path.join(sk, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("---\nname: 测试\ndescription: 用于测试的假技能，触发词测试。\n---\n\n正文\n")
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


    def test_记忆列与画像(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        self.assertEqual(run(self.root, mem, "记", "画像", "说话香香软软")[0], 0)
        rc, out = run(self.root, mem, "列", "画像")
        self.assertEqual(rc, 0)
        self.assertIn("香香软软", out)

    def test_记忆检索相关优先(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        run(self.root, mem, "记", "事实", "猫喜欢吃鱼")
        run(self.root, mem, "记", "事实", "二向箔会自己守夜")
        rc, out = run(self.root, mem, "搜", "守夜")
        self.assertEqual(rc, 0)
        self.assertLess(out.find("二向箔会自己守夜"), out.find("猫喜欢吃鱼") if "猫喜欢吃鱼" in out else 10**9)

    def test_回滚列表与单文件回滚(self):
        back = os.path.join(self.root, "core", "回滚", "回滚.py")
        run(self.root, back, "快照", "初版")
        rc, out = run(self.root, back, "列")
        self.assertEqual(rc, 0)
        with open(os.path.join(self.root, "README.md"), "a", encoding="utf-8") as f:
            f.write("\n改坏\n")
        rc, out = run(self.root, back, "回", "", "README.md")
        self.assertEqual(rc, 0)
        rc, out = run(self.root, back, "验")
        self.assertIn("改过 0", out)

    def test_技能体检抓不合格(self):
        lint = os.path.join(self.root, "core", "体检", "skill_lint.py")
        sk = os.path.join(self.root, "bad_skill")
        os.makedirs(sk)
        with open(os.path.join(sk, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("没有 frontmatter 的正文\n")
        rc, out = run(self.root, lint, sk, "--brief")
        self.assertTrue(("缺" in out) or ("不过" in out) or rc != 0)

    def test_工具与演示脚本语法全过(self):
        import py_compile
        bad = []
        for d in ("core", "tools", "定时", "演示", "tests"):
            base = os.path.join(self.root, d)
            for dp, _, fns in os.walk(base):
                for fn in fns:
                    if fn.endswith(".py"):
                        try:
                            py_compile.compile(os.path.join(dp, fn), doraise=True)
                        except Exception as e:
                            bad.append(f"{fn}: {e}")
        try:
            py_compile.compile(os.path.join(self.root, "二向箔.py"), doraise=True)
        except Exception as e:
            bad.append(str(e))
        self.assertEqual(bad, [])

    def test_定时看(self):
        sch = os.path.join(self.root, "定时", "挂守夜.py")
        rc, out = run(self.root, sch, "看")
        self.assertEqual(rc, 0)


    def test_并发写记忆不丢不串(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        procs = []
        for w in range(8):
            code = ("import subprocess,sys\n"
                    "m=sys.argv[1]\n"
                    f"for i in range(25): subprocess.run([sys.executable, m, '记', '原话', f'并发写-{w}-{{i}}'], check=True, capture_output=True)\n")
            procs.append(subprocess.Popen([sys.executable, "-c", code, mem], cwd=self.root))
        for pr in procs:
            pr.wait(timeout=120)
        path = os.path.join(self.root, "memory", "l0_raw.jsonl")
        with open(path, encoding="utf-8") as f:
            lines = [json.loads(l)["text"] for l in f if l.strip()]
        self.assertEqual(len(lines), 200)
        self.assertEqual(len(set(lines)), 200)


    def test_记忆来源有效期与忘(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        run(self.root, mem, "记", "事实", "过期的事", "--源", "测试", "--有效", "2020-01-01")
        run(self.root, mem, "记", "事实", "长期的事", "--源", "对话")
        rc, out = run(self.root, mem, "搜", "过期")
        self.assertNotIn("过期的事", out)
        rc, out = run(self.root, mem, "搜", "长期")
        self.assertIn("长期的事", out)
        rc, out = run(self.root, mem, "列", "事实")
        self.assertIn("源:测试", out)
        rc, out = run(self.root, mem, "忘", "长期")
        self.assertIn("已忘掉", out)
        rc, out = run(self.root, mem, "搜", "长期")
        self.assertNotIn("长期的事", out)

    def test_账本与日预算(self):
        book = os.path.join(self.root, "core", "账本", "账本.py")
        self.assertEqual(run(self.root, book, "预算", "10")[0], 0)
        self.assertEqual(run(self.root, book, "记", "3", "早饭")[0], 0)
        rc, out = run(self.root, book, "看")
        self.assertEqual(rc, 0)
        self.assertIn("还剩 7", out)
        rc, out = run(self.root, book, "记", "8", "晚饭")
        self.assertEqual(rc, 2)
        self.assertIn("拦住", out)
        self.assertEqual(run(self.root, book, "记", "8", "晚饭", "--硬闯")[0], 0)
        rc, out = run(self.root, book, "看")
        self.assertEqual(rc, 2)
        self.assertIn("超了 1", out)

    def test_护栏审批与停机开关(self):
        guard = os.path.join(self.root, "core", "护栏", "护栏.py")
        rc, out = run(self.root, guard, "查", "发消息")
        self.assertEqual(rc, 1)
        self.assertIn("要审批", out)
        self.assertEqual(run(self.root, guard, "批", "发消息")[0], 0)
        self.assertEqual(run(self.root, guard, "查", "发消息")[0], 0)
        self.assertEqual(run(self.root, guard, "查", "读文件")[0], 0)
        stop = os.path.join(self.root, "core", "护栏", "停机开关.py")
        self.assertEqual(run(self.root, stop, "停", "测试")[0], 0)
        night = os.path.join(self.root, "core", "守夜", "守夜.py")
        rc, out = run(self.root, night)
        self.assertIn("已停机", out)
        self.assertEqual(run(self.root, stop, "开")[0], 0)
        rc, out = run(self.root, night)
        self.assertIn("全过", out)

    def test_八组件自查与回滚审(self):
        chk = os.path.join(self.root, "core", "体检", "八组件自查.py")
        rc, out = run(self.root, chk, "--brief")
        self.assertEqual(rc, 0)
        self.assertIn("✓8", out)
        back = os.path.join(self.root, "core", "回滚", "回滚.py")
        run(self.root, back, "快照", "审前")
        with open(os.path.join(self.root, "README.md"), "a", encoding="utf-8") as f:
            f.write("\n改一点\n")
        rc, out = run(self.root, back, "审")
        self.assertIn("改过 1", out)


    def test_引用出处答问(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        run(self.root, mem, "记", "事实", "二向箔每条回答都带出处", "--源", "测试笔记")
        rc, out = run(self.root, mem, "搜", "出处")
        self.assertEqual(rc, 0)
        self.assertIn("出处:l1_facts.jsonl:", out)
        rc, out = run(self.root, mem, "问", "出处")
        self.assertEqual(rc, 0)
        self.assertIn("[1]", out)
        self.assertIn("l1_facts.jsonl:", out)

    def test_块改diff与块回滚(self):
        mem = os.path.join(self.root, "core", "记忆", "记忆.py")
        back = os.path.join(self.root, "core", "回滚", "回滚.py")
        run(self.root, mem, "记", "事实", "旧内容：没有引用")
        run(self.root, mem, "改", "事实", "1", "新内容：带引用")
        rc, out = run(self.root, back, "块比", "事实", "1")
        self.assertEqual(rc, 0)
        self.assertIn("-旧内容：没有引用", out)
        self.assertIn("+新内容：带引用", out)
        rc, out = run(self.root, back, "块回", "事实", "1")
        self.assertEqual(rc, 0)
        rc, out = run(self.root, mem, "搜", "没有引用")
        self.assertIn("旧内容：没有引用", out)
        rc, out = run(self.root, mem, "搜", "带引用")
        self.assertNotIn("新内容：带引用", out)

    def test_账本花前拦截与分模型(self):
        book = os.path.join(self.root, "core", "账本", "账本.py")
        run(self.root, book, "预算", "10")
        rc, out = run(self.root, book, "记", "8", "早饭", "--模型", "deepseek")
        self.assertEqual(rc, 0)
        rc, out = run(self.root, book, "记", "5", "晚饭")
        self.assertEqual(rc, 2)
        self.assertIn("拦住", out)
        rc, out = run(self.root, book, "看")
        self.assertEqual(rc, 0)
        self.assertIn("还剩 2", out)
        rc, out = run(self.root, book, "够", "3")
        self.assertEqual(rc, 2)
        self.assertEqual(run(self.root, book, "记", "2", "补", "--模型", "kimi")[0], 0)
        rc, out = run(self.root, book, "分")
        self.assertIn("deepseek: 8", out)
        self.assertIn("kimi: 2", out)


    def test_回滚删除新增文件(self):
        back = os.path.join(self.root, "core", "回滚", "回滚.py")
        self.assertEqual(run(self.root, back, "快照", "初版")[0], 0)
        extra = os.path.join(self.root, "多出来的文件.txt")
        with open(extra, "w", encoding="utf-8") as f:
            f.write("后来加的\n")
        rc, out = run(self.root, back, "验")
        self.assertIn("新增 1", out)
        self.assertEqual(run(self.root, back, "回")[0], 0)
        self.assertFalse(os.path.exists(extra))
        rc, out = run(self.root, back, "验")
        self.assertIn("新增 0", out)

if __name__ == "__main__":
    unittest.main()
