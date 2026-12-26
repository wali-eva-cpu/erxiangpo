#!/usr/bin/env python3
"""去噪抓页：给 URL，吐出正文纯文本（去脚本/样式/标签/空行），比直接读 HTML 省一半。
用法: python3 抓正文.py <url> [最多字符]
"""
import sys,re,urllib.request
def main():
    if len(sys.argv)<2: print(__doc__); return 2
    url=sys.argv[1]; cap=int(sys.argv[2]) if len(sys.argv)>2 else 4000
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    html=urllib.request.urlopen(req,timeout=25).read().decode("utf-8","ignore")
    html=re.sub(r"<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>","",html,flags=re.S|re.I)
    html=re.sub(r"<!--.*?-->","",html,flags=re.S)
    html=re.sub(r"<br[^>]*>","\n",html,flags=re.I); html=re.sub(r"</p>","\n",html,flags=re.I)
    txt=re.sub(r"<[^>]+>","",html)
    txt=re.sub(r"\n{2,}","\n",txt).strip()
    print(txt[:cap]); 
    print(f"\n[原文 {len(txt)} 字，已截到 {min(cap,len(txt))}]" if len(txt)>cap else f"\n[共 {len(txt)} 字]")
    return 0
if __name__=="__main__": sys.exit(main())
