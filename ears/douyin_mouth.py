#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伊娃的抖音嘴：只给白名单「瓦力」发私信。

安全默认：
- 不带 --send 时只把正文落成草稿，不连接浏览器、不碰输入框。
- 真发必须显式 --send，且二选一声明身份：
  --manual  瓦力当场授权的单条（当前豆包会话/人工执行）
  --auto    常驻耳朵自动发送；还要求配置 send.auto_send=true
- 自动模式额外拦截钱、密码、验证码、删除/群发等敏感词，转人工。
- 白名单、40 秒会话间隔、每小时/每天上限、内容去重、登录/验证码停机。
- 发送后必须回读到我方新消息或输入框清空且正文出现；失败最多点一次发送按钮。

用法：
  python3 抖音嘴.py --text "你好"                 # 只出草稿
  python3 抖音嘴.py --send --manual --text "你好"  # 瓦力已确认后真发
  python3 抖音嘴.py --send --auto --file reply.txt --id batch_xxx
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
CDP_URL = "http://127.0.0.1:9222"
WALI_NAME = "瓦力"

# 退出码：方便耳朵/调度按原因决定是否重试
EXIT = {
    "ok": 0, "empty": 2, "no-page": 3, "no-input": 4, "send-failed": 5,
    "target-unknown": 6, "rate-limited": 7, "mode-required": 8,
    "auto-disabled": 9, "duplicate": 10, "need-login": 11, "lock-busy": 12,
    "sensitive": 13, "bad-config": 14,
}


def now_ts():
    return time.time()


def ts_str(ts=None):
    return dt.datetime.fromtimestamp(ts or time.time()).strftime("%Y-%m-%d %H:%M:%S")


def load_json(path: Path, default):
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception as e:
        print(json.dumps({"ok": False, "err": f"state-corrupt:{type(e).__name__}"},
                         ensure_ascii=False))
        return default


def save_json_atomic(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def log(cfg, msg):
    line = f"{ts_str()} {msg}"
    print(line, flush=True)
    p = BASE / cfg["paths"]["mouth_log"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def resolve_path(cfg, key):
    rel = cfg["paths"][key]
    return BASE / rel


def log_event(cfg, payload):
    """机器可读的嘴事件，和人类日志分开。"""
    p = resolve_path(cfg, "mouth_log").with_suffix(".jsonl")
    p.parent.mkdir(parents=True, exist_ok=True)
    payload["ts"] = ts_str()
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def acquire_action_lock(cfg):
    lock_path = resolve_path(cfg, "action_lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = lock_path.open("a+", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fh.close()
        return None
    fh.seek(0)
    fh.truncate()
    fh.write(str(os.getpid()))
    fh.flush()
    return fh


def release_action_lock(fh):
    if fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            fh.close()
        except Exception:
            pass


def message_state(cfg):
    p = resolve_path(cfg, "im_state")
    st = load_json(p, {})
    for k in ("seen", "sent", "batches"):
        st.setdefault(k, {})
    st.setdefault("last_send_ts", 0)
    st.setdefault("hour_bucket", "")
    st.setdefault("hour_count", 0)
    st.setdefault("day_bucket", "")
    st.setdefault("day_count", 0)
    return p, st


def save_message_state(p, st):
    save_json_atomic(p, st)


def rate_check(cfg, st, text):
    send = cfg["send"]
    t = now_ts()
    if t - float(st.get("last_send_ts", 0)) < send["min_gap_sec"]:
        wait = send["min_gap_sec"] - (t - float(st["last_send_ts"]))
        return False, f"gap:{wait:.0f}s"

    hour = dt.datetime.fromtimestamp(t).strftime("%Y%m%d%H")
    day = dt.datetime.fromtimestamp(t).strftime("%Y%m%d")
    if st.get("hour_bucket") != hour:
        st["hour_bucket"], st["hour_count"] = hour, 0
    if st.get("day_bucket") != day:
        st["day_bucket"], st["day_count"] = day, 0
    if st["hour_count"] >= send["max_per_hour"]:
        return False, "hour-limit"
    if st["day_count"] >= send["max_per_day"]:
        return False, "day-limit"

    h = hashlib.sha1(normalize(text).encode("utf-8")).hexdigest()[:16]
    if h in st["sent"] and t - st["sent"][h].get("ts", 0) < send["dedup_sec"]:
        return False, "duplicate-text"
    return True, h


def mark_sent(st, text, h, msg_ids, batch_id):
    t = now_ts()
    st["last_send_ts"] = t
    st["hour_count"] += 1
    st["day_count"] += 1
    st["sent"][h] = {"ts": t, "text": text[:200], "msg_ids": msg_ids}
    if batch_id:
        # 保留耳朵写入的 status/inbox/reply_file 等审计字段。
        old = st["batches"].get(batch_id, {}) if isinstance(st["batches"], dict) else {}
        st["batches"][batch_id] = {
            **old,
            "ts": t, "status": "sent", "hash": h, "msg_ids": msg_ids,
            "text": text[:500],
        }


def login_blocked(pg, cfg):
    try:
        url = pg.url or ""
    except Exception:
        url = ""
    if "login" in url or "passport" in url:
        return "login-url"
    try:
        modal = pg.query_selector(
            ".douyin_login_new_class, [class*='login-modal'], [class*='LoginModal']"
        )
        if modal and modal.is_visible():
            return "login-modal"
    except Exception:
        pass
    try:
        header_text = pg.evaluate(
            """() => {
              const h = document.querySelector('header') || document.body;
              return (h.innerText || '').replace(/\\s+/g, ' ').slice(0, 500);
            }"""
        ) or ""
    except Exception:
        header_text = ""
    hit = [k for k in cfg["risk"]["login_keywords"] if k in header_text]
    # 只有同时找不到输入框，才把“登录”文案当强信号，避免把正常提示误判成掉线。
    if hit and not find_input(pg):
        return "ui-keywords:" + ",".join(hit[:2])
    return None


def write_need_login(cfg, reason, pg):
    p = resolve_path(cfg, "login_file")
    shot = BASE / cfg["paths"]["shot_dir"] / f"NEED_LOGIN_{int(now_ts())}.png"
    shot.parent.mkdir(parents=True, exist_ok=True)
    try:
        pg.screenshot(path=str(shot))
    except Exception:
        shot = None
    save_json_atomic(p, {
        "ts": ts_str(), "reason": reason,
        "url": getattr(pg, "url", ""), "shot": str(shot) if shot else None
    })


def visible(el):
    try:
        return el.is_visible() and el.bounding_box() is not None
    except Exception:
        return False


def viewport(pg):
    """CDP 接管真实窗口时 page.viewport_size 可能为 None，用页面尺寸兜底。"""
    try:
        w, h = pg.evaluate("() => [window.innerWidth, window.innerHeight]")
        if w and h:
            return int(w), int(h)
    except Exception:
        pass
    try:
        vs = pg.viewport_size
        if vs and vs.get("width") and vs.get("height"):
            return int(vs["width"]), int(vs["height"])
    except Exception:
        pass
    return 1920, 1080


def find_input(pg):
    """找右侧私信抽屉的输入框。优先消息原生输入框，其次位置+placeholder。"""
    w, h = viewport(pg)
    selectors = [
        "[data-e2e='msg-input'] [contenteditable='true']",
        "[data-e2e='msg-input'] textarea",
        "textarea[placeholder*='消息']",
        "textarea[placeholder*='发送']",
        "[contenteditable='true'][data-placeholder*='消息']",
        "textarea",
        "[contenteditable='true']",
    ]
    best = None
    for sel in selectors:
        try:
            els = pg.query_selector_all(sel)
        except Exception:
            continue
        for el in els:
            if not visible(el):
                continue
            b = el.bounding_box()
            x, y, iw, ih = b["x"], b["y"], b["width"], b["height"]
            if iw < 120 or ih < 18 or y < h * 0.40:
                continue
            ph = (el.get_attribute("placeholder") or
                  el.get_attribute("data-placeholder") or "")
            if "搜索" in ph:
                continue
            is_msg_native = False
            try:
                is_msg_native = bool(el.evaluate(
                    "e => !!(e.closest(\"[data-e2e='msg-input']\") || "
                    "e.closest('[class*=messageInput]'))"
                ))
            except Exception:
                pass
            right_side = x > w * 0.52 and y > h * 0.42
            msg_placeholder = ("消息" in ph or "发送" in ph)
            if not (is_msg_native or right_side or msg_placeholder):
                continue
            score = (3 if is_msg_native else 0) + (2 if msg_placeholder else 0)
            score += x / max(w, 1) + iw / max(w, 1)
            if best is None or score > best[0]:
                best = (score, el)
        if best and best[0] >= 3:
            break
    return best[1] if best else None


def conversation_info(pg):
    """确认当前私信对象。

    返回 name/count/wali/ambiguous。新版没有稳定的会话标题 class，
    所以同时看：右侧聊天头部短文本、会话项、当前活跃项；
    顶部全局导航和“我的”资料页文字通过坐标/词表排除。
    """
    js = r"""() => {
      const clean = s => (s || '').replace(/\s+/g, ' ').trim();
      const W = innerWidth, H = innerHeight;
      const visible = e => {
        const r = e.getBoundingClientRect();
        return r.width > 20 && r.height > 10 &&
          r.right > 0 && r.bottom > 0 && r.left < W && r.top < H;
      };
      const timeLike = t =>
        /(\d{1,2}:\d{2}|\d{1,2}分钟前|\d{1,2}小时前|昨天|刚刚|\d{1,2}\/\d{1,2})/.test(t);
      const nameOf = e => {
        const line = clean(e.innerText || e.textContent);
        const first = line.split(' ').find(x => x && !timeLike(x));
        return first || '';
      };

      const items = [...document.querySelectorAll(
        '[data-e2e="conversation-item"], [class*="conversationItem"]'
      )].filter(visible);
      const waliItems = items.filter(e =>
        clean(e.innerText || e.textContent).includes('瓦力'));
      const active = items.find(e =>
        /active|selected|current/i.test(e.className || '') ||
        e.getAttribute('aria-selected') === 'true');

      let headerName = '';
      const input = [...document.querySelectorAll(
        'textarea,[contenteditable="true"]'
      )].find(e => {
        const r = e.getBoundingClientRect();
        return r.width > 100 && r.height > 18 && r.y > H * 0.4;
      });
      if (input) {
        const ib = input.getBoundingClientRect();
        let best = null;
        for (const e of document.querySelectorAll('body *')) {
          if (e.children.length > 3) continue;
          const r = e.getBoundingClientRect();
          if (r.width <= 0 || r.height <= 0) continue;
          if (r.x < W * 0.76 || r.y < 48 ||
              r.y > Math.min(H * 0.20, ib.top - 30)) continue;
          const t = clean(e.innerText || e.textContent);
          if (!t || t.length > 12 || t.includes('\n') || timeLike(t)) continue;
          if (/^(消息|通知|投稿|客户端|充钻石|搜索|关注|粉丝|喜欢|收藏|观看历史|稍后再看|我的)$/
              .test(t)) continue;
          if (!best || r.x < best.x) best = {t, x: r.x, y: r.y};
        }
        if (best) headerName = best.t;
      }

      const activeName = active ? nameOf(active) : '';
      const name = activeName || headerName ||
        (items.length === 1 ? nameOf(items[0]) : '');
      const wali =
        headerName.includes('瓦力') ||
        (active && clean(active.innerText).includes('瓦力')) ||
        (items.length === 1 && waliItems.length === 1);

      return {
        name: name.slice(0, 40),
        count: items.length,
        wali: !!wali,
        active_name: activeName,
        header_name: headerName,
        wali_items: waliItems.length
      };
    }"""
    try:
        return pg.evaluate(js) or {}
    except Exception:
        return {}


def conversation_title(pg):
    return (conversation_info(pg).get("name") or "")


def open_wali_thread(pg, cfg):
    """确保停在瓦力会话；返回 (ok, title, reason)。

    只点明确的消息入口和会话项；不按旧坐标盲猜会话行，避免新版页面把
    私信抽屉带到个人主页或其他会话。
    """
    w, h = viewport(pg)

    def judge():
        info = conversation_info(pg)
        title = info.get("name") or ""
        if not find_input(pg):
            return False, title, "no-input"
        if info.get("wali"):
            return True, title, "wali-confirmed"
        if title and WALI_NAME not in title:
            return False, title, "wrong-conversation:" + title[:30]
        count = int(info.get("count") or 0)
        if count == 1 and cfg["wali"].get("allow_single_conversation"):
            # 只有一个可见会话且名字没读全；输入框已就绪，允许降级放行。
            return True, title, "single-conversation-uncertain"
        if count > 1:
            return False, title, "ambiguous-conversation"
        return False, title, "unknown-conversation"

    if find_input(pg):
        return judge()

    # 新版抖音精选：右上角“消息”。旧版是 im-entry。
    clicked = False
    for sel in ("[data-e2e='im-entry']", "[data-e2e='message-entry']",
                "[class*='messageEntry']"):
        el = pg.query_selector(sel)
        if el and visible(el):
            try:
                el.click(timeout=5000)
                clicked = True
                break
            except Exception:
                continue
    if not clicked:
        # 只有在顶部消息按钮的实测区域才用坐标兜底。
        try:
            pg.mouse.click(w * 0.939, h * 0.040)
            clicked = True
        except Exception:
            pass
    pg.wait_for_timeout(2200)

    def click_wali_item():
        item = None
        try:
            for el in pg.query_selector_all(
                    "[data-e2e='conversation-item'], [class*='conversationItem']"):
                if visible(el) and WALI_NAME in (el.inner_text() or ""):
                    item = el
                    break
        except Exception:
            item = None
        if item is None and cfg["wali"].get("allow_single_conversation"):
            els = [el for el in pg.query_selector_all(
                "[data-e2e='conversation-item'], [class*='conversationItem']")
                if visible(el)]
            if len(els) == 1:
                item = els[0]
        if item is not None:
            try:
                item.click(timeout=5000, force=True)
                return True
            except Exception:
                return False
        return False

    click_wali_item()
    pg.wait_for_timeout(2600)

    for _ in range(2):
        if find_input(pg):
            break
        # 面板可能因页面状态关闭：再开一次消息，然后点会话。
        try:
            pg.mouse.click(w * 0.939, h * 0.040)
            pg.wait_for_timeout(1800)
        except Exception:
            pass
        click_wali_item()
        pg.wait_for_timeout(2200)

    ok, title, reason = judge()
    if not ok and reason == "no-input":
        # 最后一轮给新版虚拟列表多一点加载时间。
        pg.wait_for_timeout(1500)
        ok, title, reason = judge()
    if ok:
        reason = "opened:" + reason
    return ok, title, reason


def read_messages(pg):
    js = r"""() => {
      const txt = e => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
      return [...document.querySelectorAll('[data-message-server-id]')].map(r => {
        const me = !!r.querySelector(
          '.messageMessageBoxisFromMe, .MessageBoxContentisFromMe, [class*="isFromMe"]'
        );
        const unsup = !!r.querySelector('.MessageItemUnsuportunsupport, [class*="Unsupport"]');
        const textEl = r.querySelector(
          '[data-e2e="msg-item-content"], ' +
          '.MessageItemTextbubbleTextContent, [class*="bubbleTextContent"], ' +
          '[class*="MessageBoxContenttext"]'
        );
        const text = (
          txt(textEl) || txt(r) ||
          ((textEl && textEl.textContent) || (r && r.textContent) || '')
        ).replace(/\s+/g, ' ').trim().slice(0, 500);
        return {
          id: r.getAttribute('data-message-server-id'),
          me, text,
          kind: unsup ? 'unsupported' : 'text'
        };
      });
    }"""
    try:
        return pg.evaluate(js) or []
    except Exception:
        return []


def send_one(pg, text, cfg, shot_prefix):
    """发送单条；返回 (ok, msg_ids, error)。"""
    before = {m["id"] for m in read_messages(pg) if m.get("id")}
    ed = find_input(pg)
    if ed is None:
        shot = BASE / cfg["paths"]["shot_dir"] / f"{shot_prefix}_noinput.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(shot))
        return False, [], "no-input"

    try:
        ed.click(timeout=5000)
        pg.wait_for_timeout(350)
        pg.keyboard.press("Control+A")
        pg.keyboard.press("Delete")
        pg.wait_for_timeout(220)
        lo, hi = cfg["send"]["type_delay_ms"]
        pg.keyboard.type(text, delay=random.randint(lo, hi))
        pg.wait_for_timeout(random.uniform(450, 850))
    except Exception as e:
        return False, [], f"type-error:{type(e).__name__}"

    pg.keyboard.press("Enter")
    pg.wait_for_timeout(random.uniform(2200, 3100))

    after = read_messages(pg)
    new_self = [m for m in after if m.get("me") and m.get("id") not in before]
    norm_target = normalize(text)
    hit = any(norm_target and norm_target in normalize(m.get("text", ""))
              for m in new_self)

    if not hit:
        # 回车没发出去时，只允许点一次发送按钮。
        for sel in (".e2e-send-msg-btn",
                    "[data-e2e='msg-input'] .e2e-send-msg-btn",
                    ".messageMsgInputinputAction .e2e-send-msg-btn"):
            try:
                btn = pg.query_selector(sel)
                if btn and visible(btn):
                    btn.click(timeout=4000)
                    pg.wait_for_timeout(2600)
                    break
            except Exception:
                continue
        after = read_messages(pg)
        new_self = [m for m in after if m.get("me") and m.get("id") not in before]
        hit = any(norm_target in normalize(m.get("text", "")) for m in new_self)

    if not hit:
        # 兜底：输入框清空 + 正文出现，可能是消息 id 选择器没命中新版 DOM。
        try:
            body_norm = normalize(pg.inner_text("body", timeout=4000))
        except Exception:
            body_norm = ""
        remaining = ""
        ed2 = find_input(pg)
        if ed2 is not None:
            try:
                remaining = normalize(ed2.inner_text() or ed2.input_value() or "")
            except Exception:
                remaining = ""
        hit = bool(norm_target) and norm_target in body_norm and not remaining

    if not hit:
        shot = BASE / cfg["paths"]["shot_dir"] / f"{shot_prefix}_fail.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        try:
            pg.screenshot(path=str(shot))
        except Exception:
            shot = None
        return False, [m.get("id") for m in new_self if m.get("id")], \
            f"verify-failed shot={shot}"

    return True, [m.get("id") for m in new_self if m.get("id")], ""


def split_parts(text, split_lines):
    text = (text or "").strip()
    if not text:
        return []
    if not split_lines:
        return [text]
    return [ln.strip() for ln in text.splitlines() if ln.strip()] or [text]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text")
    ap.add_argument("--file")
    ap.add_argument("--config", default=str(BASE / "抖音配置.json"))
    ap.add_argument("--id", default="", help="批次/消息幂等键")
    ap.add_argument("--send", action="store_true", help="真正发送；默认只生成草稿")
    ap.add_argument("--manual", action="store_true", help="瓦力当场授权的人工发送")
    ap.add_argument("--auto", action="store_true", help="常驻耳朵自动发送")
    ap.add_argument("--one", action="store_true", help="多行不拆条")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfg = load_json(cfg_path, None)
    if not cfg:
        print(json.dumps({"ok": False, "code": EXIT["bad-config"],
                          "err": "missing-or-bad-config"}, ensure_ascii=False))
        return EXIT["bad-config"]

    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8")
        except Exception as e:
            print(json.dumps({"ok": False, "err": f"read-file:{e}"}, ensure_ascii=False))
            return EXIT["empty"]
    elif args.text is not None:
        text = args.text
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        text = ""

    if not text.strip():
        print(json.dumps({"ok": False, "code": EXIT["empty"], "err": "empty-text"},
                         ensure_ascii=False))
        return EXIT["empty"]

    # 草稿模式：不连浏览器。
    if not args.send:
        draft_dir = resolve_path(cfg, "draft_dir")
        draft_dir.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
        p = draft_dir / f"draft_{int(now_ts())}_{h}.txt"
        p.write_text(text, encoding="utf-8")
        print(json.dumps({"ok": True, "mode": "draft", "path": str(p),
                          "chars": len(text)}, ensure_ascii=False))
        return 0

    if not (args.manual or args.auto):
        print(json.dumps({"ok": False, "code": EXIT["mode-required"],
                          "err": "need --manual or --auto with --send"},
                         ensure_ascii=False))
        return EXIT["mode-required"]

    if args.auto and not cfg["send"].get("auto_send"):
        print(json.dumps({"ok": False, "code": EXIT["auto-disabled"],
                          "err": "auto_send=false; need 瓦力授权并改配置"},
                         ensure_ascii=False))
        return EXIT["auto-disabled"]

    if args.auto:
        hit = [w for w in cfg["brain"].get("sensitive_keywords", []) if w in text]
        if hit:
            print(json.dumps({"ok": False, "code": EXIT["sensitive"],
                              "err": "sensitive-needs-human", "words": hit[:5]},
                             ensure_ascii=False))
            return EXIT["sensitive"]

    lock = acquire_action_lock(cfg)
    if lock is None:
        print(json.dumps({"ok": False, "code": EXIT["lock-busy"],
                          "err": "another ear/mouth is operating"}, ensure_ascii=False))
        return EXIT["lock-busy"]

    state_path, st = message_state(cfg)
    sent_ids, failed = [], []
    exit_code = 0
    try:
        # 幂等：只有明确发送成功的批次才拦截。耳朵在唤醒前会先写
        # woken/drafted 状态，不能把“已生成回复但还没发”误判成重复发送。
        if args.id and args.id in st.get("batches", {}):
            old = st["batches"][args.id]
            if old.get("status") == "sent":
                print(json.dumps({"ok": True, "code": 0, "duplicate": True,
                                  "batch_id": args.id,
                                  "msg_ids": old.get("msg_ids", [])},
                                 ensure_ascii=False))
                return 0

        parts = split_parts(text, cfg["send"]["split_lines"] and not args.one)

        with sync_playwright() as p:
            try:
                browser = p.chromium.connect_over_cdp(CDP_URL)
            except Exception as e:
                log(cfg, f"CDP连接失败 {type(e).__name__}: {str(e)[:120]}")
                exit_code = EXIT["no-page"]
                return exit_code

            pages = [pg for ctx in browser.contexts for pg in ctx.pages
                     if "douyin.com" in (pg.url or "")]
            pg = None
            for cand in pages:
                try:
                    if "/friend" in cand.url or "/messages" in cand.url or \
                            "/im" in cand.url or find_input(cand):
                        pg = cand
                        break
                except Exception:
                    continue
            if pg is None and pages:
                pg = pages[0]
            if pg is None:
                print(json.dumps({"ok": False, "code": EXIT["no-page"],
                                  "err": "no-douyin-page"}, ensure_ascii=False))
                return EXIT["no-page"]

            pg.bring_to_front()
            pg.wait_for_timeout(900)

            blocked = login_blocked(pg, cfg)
            if blocked:
                write_need_login(cfg, blocked, pg)
                log(cfg, f"NEED_LOGIN {blocked}，未发送")
                exit_code = EXIT["need-login"]
                return exit_code

            ok_target, title, reason = open_wali_thread(pg, cfg)
            if not ok_target:
                if reason.startswith("wrong-conversation"):
                    print(json.dumps({"ok": False, "code": EXIT["target-unknown"],
                                      "title": title, "err": reason}, ensure_ascii=False))
                    exit_code = EXIT["target-unknown"]
                else:
                    shot = BASE / cfg["paths"]["shot_dir"] / \
                        f"mouth_{int(now_ts())}_openfail.png"
                    shot.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        pg.screenshot(path=str(shot))
                    except Exception:
                        shot = None
                    print(json.dumps({"ok": False, "code": EXIT["no-input"],
                                      "title": title, "err": reason,
                                      "shot": str(shot) if shot else None},
                                     ensure_ascii=False))
                    exit_code = EXIT["no-input"]
                return exit_code

            for idx, part in enumerate(parts):
                if idx > 0:
                    gap = random.uniform(*cfg["send"]["line_gap_sec"])
                    time.sleep(gap)

                ok_rate, rate_info = rate_check(cfg, st, part)
                if not ok_rate:
                    print(json.dumps({"ok": False, "code": EXIT["rate-limited"],
                                      "at": idx, "reason": rate_info,
                                      "sent": sent_ids}, ensure_ascii=False))
                    exit_code = EXIT["rate-limited"]
                    return exit_code

                shot_prefix = f"mouth_{int(now_ts())}_{idx}"
                ok_send, msg_ids, err = send_one(pg, part, cfg, shot_prefix)
                if not ok_send:
                    failed.append({"index": idx, "error": err, "text": part[:80]})
                    log(cfg, f"发送失败 idx={idx} {err}")
                    exit_code = EXIT["send-failed"]
                    break

                mark_sent(st, part, rate_info, msg_ids,
                          args.id if idx == 0 else f"{args.id}#{idx}")
                save_message_state(state_path, st)
                sent_ids.extend(msg_ids)
                log(cfg, f"已发 idx={idx} ids={msg_ids} text={part[:40]!r}")

            if not failed:
                log_event(cfg, {"event": "sent", "mode": args.manual and "manual" or "auto",
                                "batch_id": args.id, "count": len(sent_ids),
                                "title": title})
                print(json.dumps({"ok": True, "code": 0, "mode":
                                  "manual" if args.manual else "auto",
                                  "count": len(sent_ids), "msg_ids": sent_ids,
                                  "title": title}, ensure_ascii=False))
                return 0
            print(json.dumps({"ok": False, "code": exit_code,
                              "sent": sent_ids, "failed": failed}, ensure_ascii=False))
            return exit_code
    finally:
        release_action_lock(lock)


if __name__ == "__main__":
    sys.exit(main())
