#!/usr/bin/env python3
"""查书：在书库总表里按关键词找书（书名/别名/主题），报路径与 token。
用法: python3 查书.py "关键词"
"""
import sys,os,re
BASE=os.environ.get("SHUKU", "/home/user/Doubao/chats/38447226041612034/07_书库")
def main():
    if len(sys.argv)<2: print(__doc__); return 2
    kw=sys.argv[1]
    tbl=os.path.join(BASE,"00_书库总表.md")
    if not os.path.exists(tbl): print(f"✗ 总表不在：{tbl}"); return 3
    lines=[l for l in open(tbl,encoding="utf-8",errors="ignore") if kw in l]
    print(f"命中 {len(lines)} 行（总表 {tbl}）")
    for l in lines[:20]: print("  "+l.rstrip()[:200])
    if not lines: print("总表里没有 → 再翻 99_封存，最后才联网。")
    return 0
if __name__=="__main__": sys.exit(main())
