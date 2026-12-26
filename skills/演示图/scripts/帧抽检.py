#!/usr/bin/env python3
"""帧抽检：从帧目录抽首/中/末三帧拼一张对照图；给 mp4 时用 ffprobe 报参数。
用法: python3 帧抽检.py frames/ 或 out.mp4 [输出.png]
"""
import sys, os, subprocess
def main():
    if len(sys.argv)<2: print(__doc__); return 2
    src=sys.argv[1]
    if src.lower().endswith((".mp4",".mov",".gif")):
        r=subprocess.run(["ffprobe","-v","error","-show_entries",
            "stream=width,height,r_frame_rate,codec_name:format=duration","-of","default=nw=1",src],
            capture_output=True,text=True)
        print(r.stdout.strip() or r.stderr[-500:]); return 0 if r.stdout else 1
    frames=sorted(f for f in os.listdir(src) if f.lower().endswith((".png",".jpg")))
    if len(frames)<3: print("✗ 帧不够 3 张"); return 3
    pick=[frames[0],frames[len(frames)//2],frames[-1]]
    out=sys.argv[2] if len(sys.argv)>2 else os.path.join(src,"抽检.png")
    try:
        from PIL import Image
    except ImportError:
        print("✗ 缺 pillow；三帧分别打开看：",", ".join(pick)); return 4
    ims=[Image.open(os.path.join(src,f)).convert("RGB") for f in pick]
    h=min(i.height for i in ims); ims=[i.resize((int(i.width*h/i.height),h)) for i in ims]
    W=sum(i.width for i in ims); canvas=Image.new("RGB",(W,h),(255,255,255))
    x=0
    for i in ims: canvas.paste(i,(x,0)); x+=i.width
    canvas.save(out); print(f"✓ 三帧拼图 {out}\n  首 {pick[0]} / 中 {pick[1]} / 末 {pick[2]}")
    return 0
if __name__=="__main__": sys.exit(main())
