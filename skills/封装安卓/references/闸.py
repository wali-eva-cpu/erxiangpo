#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闸.py —— 出包 / 上传前必过的一关。

用法：python3 闸.py <a.apk> [b.apk ...]   |   python3 闸.py --dir dist
规则：1) 体积 < 50KB → 不是 APK   2) 缺 classes.dex   3) 缺 AndroidManifest.xml
退出码 0 = 全过，1 = 有坏包。
"""
import sys, os, zipfile

MIN_BYTES = 50 * 1024
NEED = ("AndroidManifest.xml", "classes.dex")


def check(p):
    if not os.path.isfile(p):
        return False, "文件不存在"
    size = os.path.getsize(p)
    if size < MIN_BYTES:
        return False, f"只有 {size} 字节，不是 APK"
    try:
        with zipfile.ZipFile(p) as z:
            names = set(z.namelist())
    except Exception as e:
        return False, f"不是 zip：{e}"
    for n in NEED:
        if n not in names:
            return False, f"缺 {n}"
    return True, f"{size // 1024}KB ok"


def main():
    args = sys.argv[1:]
    if not args:
        print("用法：闸.py <a.apk> ... 或 闸.py --dir dist"); return 1
    files = []
    if args[0] == "--dir":
        d = args[1] if len(args) > 1 else "dist"
        files = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".apk")]
    else:
        files = args
    bad = 0
    for p in files:
        ok, why = check(p)
        print(("PASS " if ok else "FAIL ") + p + "  " + why)
        if not ok:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())