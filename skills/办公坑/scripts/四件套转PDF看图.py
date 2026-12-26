#!/usr/bin/env python3
"""把 docx/xlsx/pptx/pdf 转成 PDF 再逐页出图，用于交付前看图验收。
用法: python3 四件套转PDF看图.py 文件 [输出目录]
依赖: libreoffice(soffice) + pdftoppm(poppler)。
"""
import sys, os, subprocess, subprocess
def find(name):
    for p in os.environ.get("PATH","").split(os.pathsep):
        f=os.path.join(p,name)
        if os.path.exists(f): return f
    return None
def main():
    if len(sys.argv)<2: print(__doc__); return 2
    src=os.path.abspath(sys.argv[1])
    out=os.path.abspath(sys.argv[2]) if len(sys.argv)>2 else os.path.join(os.path.dirname(src),"_看图")
    os.makedirs(out,exist_ok=True)
    ext=os.path.splitext(src)[1].lower()
    soffice=find("soffice") or find("libreoffice")
    if ext!=".pdf":
        if not soffice: print("✗ 缺 libreoffice：装完再来（apt install libreoffice）"); return 3
        r=subprocess.run([soffice,"--headless","--convert-to","pdf","--outdir",out,src],capture_output=True,text=True)
        pdf=os.path.join(out,os.path.splitext(os.path.basename(src))[0]+".pdf")
        if not os.path.exists(pdf): print("✗ 转换失败\n"+r.stderr[-800:]); return 4
    else:
        pdf=src
    ppm=find("pdftoppm")
    if not ppm: print("✗ 缺 pdftoppm：无法出图（apt install poppler-utils）"); return 5
    subprocess.run([ppm,"-r","110","-png",pdf,os.path.join(out,"p")],check=False)
    pages=sorted([f for f in os.listdir(out) if f.startswith("p") and f.endswith(".png")])
    print(f"✓ PDF={pdf}\n✓ 出图 {len(pages)} 页 → {out}")
    print("下一步：一张张看，查溢出/重叠/断列；一份不合格就是不合格。")
    return 0
if __name__=="__main__": sys.exit(main())
