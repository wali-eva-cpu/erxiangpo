# -*- coding: utf-8 -*-
"""伊娃·录音笔记生成器：把 内容.json 渲染成一份单文件网页笔记（抄微信输入法 AI 录音笔那套版式）。
用法： python3 生成.py 内容.json 输出.html
"""
import json, sys, html, pathlib

HERE = pathlib.Path(__file__).parent
CSS = (HERE / "note.css").read_text(encoding="utf-8")

def esc(s):
    return html.escape(str(s), quote=False)

def rich(s):
    """小语法：`code` → <span class="m">code</span>；**b** → <b>b</b>；其余转义。"""
    s = esc(s)
    out, i, in_code, in_b = [], 0, False, False
    while i < len(s):
        if s.startswith("`", i):
            out.append('</span>' if in_code else '<span class="m">'); in_code = not in_code; i += 1
        elif s.startswith("**", i):
            out.append('</b>' if in_b else '<b>'); in_b = not in_b; i += 2
        else:
            out.append(s[i]); i += 1
    return "".join(out)

def pill(p):
    if not p: return ""
    txt, kind = (p, "gray") if isinstance(p, str) else (p.get("text", ""), p.get("kind", "gray"))
    return f' <span class="pill pill-{kind}">{esc(txt)}</span>'

def block(b):
    t = b.get("type")
    if t == "lead":   return f'<p class="lead">{rich(b["text"])}</p>'
    if t == "p":      return f'<p>{rich(b["text"])}</p>'
    if t == "fine":   return f'<p class="fine">{rich(b["text"])}</p>'
    if t == "hint":   return f'<p class="hint">{esc(b["text"])}</p>'
    if t == "quote":  return f'<p class="quote">{rich(b["text"])}</p>'
    if t == "warn":   return f'<div class="note-warn">{rich(b["text"])}</div>'
    if t == "info":   return f'<div class="note-info">{rich(b["text"])}</div>'
    if t == "insight":return f'<div class="insight">{rich(b["text"])}</div>'
    if t == "decide": return f'<div class="decide"><span class="decide-tag">{esc(b.get("tag","拍板"))}</span><div>{rich(b["text"])}</div></div>'
    if t == "checks":
        rows = "".join(
            f'<div class="check"><span class="ck {"ok" if it.get("ok") else "bad"}">{"✓" if it.get("ok") else "✕"}</span>'
            f'<div><b>{esc(it["b"])}</b><span>{rich(it["t"])}</span></div></div>' for it in b["items"])
        return f'<div class="checks">{rows}</div>'
    if t == "lc":
        parts = []
        for i, it in enumerate(b["steps"]):
            if i: parts.append('<div class="lc-line"></div>')
            done = it.get("state", "todo") == "done"
            parts.append(f'<div class="lc-step {"done" if done else "todo"}"><span class="lc-dot">{"✓" if done else "✕"}</span>'
                         f'<b>{esc(it["b"])}</b><span class="lc-note">{esc(it.get("note",""))}</span></div>')
        return f'<div class="lc">{"".join(parts)}</div>'
    if t == "routes":
        rid = b.get("id", "routes")
        btns = "".join(
            f'<button class="route{" is-active" if it.get("active") else ""}" data-key="{esc(it["key"])}" type="button">'
            f'<span class="dot {it.get("dot","off")}"></span><span class="route-name">{esc(it["name"])}</span>'
            f'<span class="route-tag">{esc(it.get("tag",""))}</span></button>' for it in b["items"])
        active = next((it for it in b["items"] if it.get("active")), b["items"][0])
        det = "{" + ",".join(f'"{esc(it["key"])}":{json.dumps(it.get("detail",""))}' for it in b["items"]) + "}"
        js = ("<script>(function(){var det=" + det + f";var box=document.getElementById('{rid}Detail');"
              f"var btns=Array.prototype.slice.call(document.querySelectorAll('#{rid} .route'));"
              "function set(k){btns.forEach(function(x){x.classList.toggle('is-active',x.getAttribute('data-key')===k);});if(det[k])box.innerHTML=det[k];}"
              "btns.forEach(function(x){x.addEventListener('click',function(){set(x.getAttribute('data-key'));});});})();</script>")
        return (f'<div class="routes" id="{rid}">{btns}</div>'
                f'<div class="route-detail" id="{rid}Detail">{active.get("detail","")}</div>' + js)
    if t == "memgrid":
        cards = "".join(
            f'<div class="mem-card"><h4>{esc(c["h4"])}</h4>' +
            (f'<p class="mem-sub">{esc(c["sub"])}</p>' if c.get("sub") else
             '<div class="chips">' + "".join(f'<span class="chip">{esc(x)}</span>' for x in c.get("chips", [])) + '</div>') +
            '</div>' for c in b["cards"])
        return f'<div class="mem-grid" data-grid="">{cards}</div>'
    if t == "chips":
        it = "".join(f'<span class="chip{" acc" if (b.get("accentFirst") and i==0) else ""}">{esc(x)}</span>' for i, x in enumerate(b["items"]))
        lab = f'<span class="lab">{esc(b["label"])}</span>' if b.get("label") else ""
        return f'<div class="mem-feats">{lab}<div class="chips">{it}</div></div>'
    if t == "stat_chips":
        it = "".join(f'<span class="chip{" acc" if (b.get("accentFirst") and i==0) else ""}">{esc(x)}</span>' for i, x in enumerate(b["items"]))
        return f'<div class="stat-chips">{it}</div>'
    if t == "klist":
        it = "".join(f'<li><span class="knum">{i+1}</span><div><b>{esc(x["b"])}</b><span class="kdesc">{rich(x["d"])}</span></div></li>'
                     for i, x in enumerate(b["items"]))
        return f'<ol class="klist">{it}</ol>'
    if t == "plain":
        return '<ul class="plain">' + "".join(f'<li>{rich(x)}</li>' for x in b["items"]) + '</ul>'
    if t == "callflow":
        bits = []
        for i, s in enumerate(b["steps"]):
            if i: bits.append('<div class="cf-arrow">→</div>')
            bits.append(f'<div class="cf-step"><b>{esc(s["b"])}</b><span>{esc(s["span"])}</span></div>')
        return f'<div class="callflow">{"".join(bits)}</div>'
    if t == "chain":
        bits = []
        for i, s in enumerate(b["items"]):
            if i: bits.append('<span class="ar">→</span>')
            bits.append(f'<span class="chip">{esc(s)}</span>')
        return f'<div class="chain">{"".join(bits)}</div>'
    if t == "table":
        th = "".join(f'<th>{esc(x)}</th>' for x in b["header"])
        trs = "".join("<tr>" + "".join(f'<td>{rich(c)}</td>' for c in r) + "</tr>" for r in b["rows"])
        return f'<div class="scroll-x tblwrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'
    if t == "tl":
        it = "".join(f'<li class="{it.get("state","idle")}"><span class="tl-dot">{esc(it.get("dot","○"))}</span>'
                     f'<div><b>{esc(it["b"])}</b><p>{rich(it["p"])}</p></div></li>' for it in b["items"])
        return f'<ol class="tl">{it}</ol>'
    if t == "hg":
        bits = []
        for i, n in enumerate(b["nodes"]):
            if i: bits.append('<div class="hg-arrow">↓</div>')
            cls = "hg-node shell" if n.get("shell") else "hg-node"
            bits.append(f'<div class="{cls}"><b>{esc(n["b"])}</b><span>{esc(n.get("span",""))}</span></div>')
        return f'<div class="hg">{"".join(bits)}</div>'
    if t == "todo":
        it = "".join(f'<li><span class="pill pill-{x.get("kind","blue")}">{esc(x["pill"])}</span>'
                     f'<div><b>{esc(x["b"])}</b><span>{rich(x["t"])}</span></div></li>' for x in b["items"])
        return f'<ul class="todo-list">{it}</ul>'
    raise ValueError("未知组件类型: %r" % t)

def render(data):
    out = []
    out.append(f'<div class="kicker">{esc(data.get("kicker",""))}</div>')
    out.append(f'<h1>{esc(data["title"])}</h1>')
    out.append(f'<p class="tagline">{rich(data.get("tagline",""))}</p>')
    if data.get("stats"):
        out.append('<div class="stats" data-keep-columns="">' + "".join(
            f'<div class="stat"><b>{esc(s["b"])}</b><span>{esc(s["span"])}</span></div>' for s in data["stats"]) + '</div>')
    for part in data.get("parts", []):
        out.append('<section class="part"><div class="part-head">' +
                   (f'<span class="part-no">{esc(part["no"])}</span>' if part.get("no") else "") +
                   f'<h2>{esc(part["title"])}</h2></div>')
        if part.get("desc"):
            out.append(f'<p class="part-desc">{rich(part["desc"])}</p>')
        for mod in part.get("mods", []):
            out.append('<div class="mod"><div class="mod-head">' +
                       (f'<span class="mod-idx">{esc(mod["idx"])}</span>' if mod.get("idx") else "") +
                       f'<h3>{esc(mod["title"])}</h3>' + pill(mod.get("pill")) + '</div>')
            for b in mod.get("blocks", []):
                bt = b.get("type")
                if bt in ("lead", "quote", "decide", "checks", "lc", "routes", "memgrid", "chips", "stat_chips",
                          "klist", "plain", "callflow", "chain", "table", "tl", "hg", "todo"):
                    out.append(block(b))
                elif bt == "figure":
                    out.append('<figure>' + "".join(block(x) for x in b["blocks"]) +
                               (f'<figcaption>{rich(b["caption"])}</figcaption>' if b.get("caption") else "") + '</figure>')
                else:
                    out.append(block(b))
            if mod.get("caption"):
                out.append(f'<p class="fine">{rich(mod["caption"])}</p>')
            out.append('</div>')
        out.append('</section>')
    body = "\n".join(out)
    return f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(data["title"])}</title>
<style>{CSS}
.kicker,h1,.tagline{{text-align:center}}
.part-head{{display:block;border-top:1px solid var(--border);border-bottom:1px solid var(--border);padding:12px 2px 14px}}
.part-no{{display:block;text-align:left;margin:0 0 6px}}
.part-head h2{{text-align:center;font-size:1.55rem;letter-spacing:.08em;line-height:1.3;margin:0}}
</style></head><body><main class="wrap">
{body}
</main></body></html>'''

def draft_from_text(txt, name=""):
    """素稿：一段纯文字（转写/口述）→ 最简单的笔记结构。
    `# 标题` 或 `## 小标题` 起一节；`- ` 开头的行成清单；其余按空行分段。"""
    lines = [l.strip() for l in txt.splitlines()]
    title = name or "笔记"
    for l in lines:
        if l.startswith("# "):
            title = l[2:].strip(); break
    sections, sec = [], None
    def new_sec(t):
        s = {"title": t, "blocks": []}
        sections.append(s); return s
    for l in lines:
        if not l: continue
        if l.startswith("# ") or l.startswith("## "):
            t = l.lstrip("#").strip()
            sec = new_sec(t); continue
        if sec is None: sec = new_sec(title)
        bl = sec["blocks"]
        if l.startswith("- ") or l.startswith("• "):
            item = l[2:].strip()
            if bl and bl[-1]["type"] == "plain": bl[-1]["items"].append(item)
            else: bl.append({"type": "plain", "items": [item]})
        else:
            if bl and bl[-1]["type"] == "p": bl[-1]["text"] += " " + l
            else: bl.append({"type": "p", "text": l})
    if not sections: sections = [{"title": title, "blocks": []}]
    return {"kicker": "笔记", "title": title, "tagline": "",
            "parts": [{"title": s["title"], "mods": [{"title": "记下来的", "blocks": s["blocks"]}]} for s in sections]}

if __name__ == "__main__":
    src = pathlib.Path(sys.argv[1]); dst = pathlib.Path(sys.argv[2])
    raw = src.read_text(encoding="utf-8")
    if src.suffix.lower() in (".txt", ".md"):
        data = draft_from_text(raw, src.stem)
        print("素稿模式：自动按段排，想排好就照 assets/模板.json 写 内容.json")
    else:
        data = json.loads(raw)
    dst.write_text(render(data), encoding="utf-8")
    print("ok", dst, dst.stat().st_size)