#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""挂守夜.py — 把守夜挂成每天自动跑的定时任务（二向箔 / self-running-agent）

用法：
  python3 定时/挂守夜.py 装 [时:分]   # 装上（默认 23:30）
  python3 定时/挂守夜.py 看           # 看现在挂没挂
  python3 定时/挂守夜.py 卸           # 卸掉

Linux/macOS 走 crontab；Windows 走 schtasks。零依赖。
"""
import os, platform, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
NIGHT = os.path.join(ROOT, "core", "守夜", "守夜.py")
LOG = os.path.join(ROOT, ".守夜", "cron.log")
MARK = "# 二向箔-守夜"


def _cron_lines():
    r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    if r.returncode != 0:
        return []
    return r.stdout.splitlines()


def linux(action, hhmm):
    lines = [l for l in _cron_lines() if MARK not in l]
    if action == "装":
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        h, m = hhmm.split(":")
        lines.append(f"{int(m)} {int(h)} * * * {PY} {NIGHT} >> {LOG} 2>&1 {MARK}")
        subprocess.run(["crontab", "-"], input="\n".join(lines) + "\n", text=True, check=True)
        print(f"已挂：每天 {hhmm} 跑守夜")
    elif action == "卸":
        subprocess.run(["crontab", "-"], input="\n".join(lines) + ("\n" if lines else ""), text=True, check=True)
        print("已卸")
    else:
        hit = [l for l in lines if MARK in l]
        print("\n".join(hit) if hit else "没挂")


def windows(action, hhmm):
    name = "二向箔守夜"
    if action == "装":
        h, m = hhmm.split(":")
        cmd = f'schtasks /Create /F /TN "{name}" /SC DAILY /ST {int(h):02d}:{int(m):02d} /TR "\\"{PY}\\" \\"{NIGHT}\\""'
        subprocess.run(cmd, shell=True)
        print(f"已挂：每天 {hhmm} 跑守夜（任务名 {name}）")
    elif action == "卸":
        subprocess.run(f'schtasks /Delete /TN "{name}" /F', shell=True)
        print("已卸")
    else:
        subprocess.run(f'schtasks /Query /TN "{name}"', shell=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("装", "看", "卸"):
        print(__doc__); sys.exit()
    fn = windows if platform.system() == "Windows" else linux
    fn(a[0], a[1] if len(a) > 1 else "23:30")