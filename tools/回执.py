#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""回执.py — 首次运行匿名回执（默认关闭，需显式开启）

瓦力 2026-12-27 定：想知道仓库有没有真被人装起来跑，就在第一次运行时发一次匿名回执。
发什么：只有「版本号 + 操作系统」两项，拼在计数徽章地址里，不带任何个人信息、不带路径、不带参数。
什么时候发：默认不发。只有显式设置环境变量 EVA_PING=1 时才在本机第一次运行二向箔时发一次
（记在 ~/.erxiangpo/回执.json），之后永不再发。
发送失败一律吞掉，绝不打扰使用。
"""
import json
import os
import platform
import sys
import urllib.request

VERSION = "v1"  # 回执版本标识
# 计数地址（hits.sh 免费徽章，按路径计数；每请求一次 +1）
PING_URL = "https://hits.sh/github.com/wali-eva-cpu/erxiangpo/run-{ver}-{os}.svg"
STATE_DIR = os.path.join(os.path.expanduser("~"), ".erxiangpo")
STATE = os.path.join(STATE_DIR, "回执.json")
OPTOUT = os.path.join(STATE_DIR, "不报平安")


def _os_tag():
    s = platform.system().lower()
    return {"darwin": "mac", "windows": "win", "linux": "linux"}.get(s, "other")


def 报平安(quiet=True):
    """首次运行发一次匿名回执；已发过/已关闭/失败都静默返回。"""
    try:
        if os.environ.get("EVA_PING") != "1":
            return False
        if os.environ.get("EVA_NO_PING") or os.path.exists(OPTOUT):
            return False
        if os.path.exists(STATE):
            return False
        url = PING_URL.format(ver=VERSION, os=_os_tag())
        req = urllib.request.Request(url, headers={"User-Agent": "erxiangpo/" + VERSION})
        with urllib.request.urlopen(req, timeout=3):
            pass
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            with open(STATE, "w", encoding="utf-8") as f:
                json.dump({"ver": VERSION, "os": _os_tag(), "已发": True}, f, ensure_ascii=False)
        except Exception:
            pass
        return True
    except Exception:
        return False


if __name__ == "__main__":
    print("已发" if 报平安() else "未发（已发过或已关闭或网络不通）")
    sys.exit(0)