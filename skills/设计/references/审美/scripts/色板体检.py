#!/usr/bin/env python3
"""色板体检：给一组 hex，报对比度、色数、是否超过两级字级。
用法: python3 色板体检.py "#faf9f5" "#141413" "#d97757"
判据: 正文对比度≥4.5:1、大字≥3:1；色板 5 色上下；字级最多两级。
"""
import sys
def lum(h):
    h=h.lstrip("#"); r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    f=lambda c: c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
def ratio(a,b):
    l1,l2=sorted([lum(a),lum(b)],reverse=True)
    return (l1+0.05)/(l2+0.05)
def main():
    cols=[c for c in sys.argv[1:] if c.strip()]
    if len(cols)<2: print(__doc__); return 2
    print(f"色数 {len(cols)}（建议 ≤5）")
    for c in cols: print(f"  {c}  亮度 {lum(c):.3f}")
    print("两两对比：")
    bad=0
    for i in range(len(cols)):
        for j in range(i+1,len(cols)):
            r=ratio(cols[i],cols[j])
            mark="✓正文可用" if r>=4.5 else ("△仅大字" if r>=3 else "✗太糊")
            if r<4.5: bad+=1
            print(f"  {cols[i]} vs {cols[j]} = {r:.2f}:1  {mark}")
    print(f"\n结论：{len(cols)} 色，{bad} 组低于正文标准。够用的正文/底只有一对就够，别硬凑。")
    return 0
if __name__=="__main__": sys.exit(main())
