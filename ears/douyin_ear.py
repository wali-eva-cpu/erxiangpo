#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伊娃的抖音耳：低频轮询瓦力私信 → 去重/合并 → 落 inbox → 可选叫醒常驻豆包。

它**不生成话术、不直接发送**：
- 收信、合并、落盘由本脚本负责；
- 回复正文由常驻伊娃豆包会话生成；
- 真正外发必须经过「抖音嘴.py --send」的白名单/限速/敏感词/幂等闸。

首次运行自动把当前可见消息标成基线（不翻旧账、不唤醒）。
用法：
  python3 抖音耳.py --once                 # 只读跑一轮（首次建基线）
  python3 抖音耳.py                        # 常驻轮询（受配置 enabled 控制）
  python3 抖音耳.py --once --baseline      # 强制重建基线
  python3 抖音耳.py --once --wake          # 本轮允许叫醒大脑（自动发送仍看配置）
急停：在项目根放 state/STOP，常驻进程下一轮退出。
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
CDP_URL = "http://127.0.0.1:9222"

# 复用「抖音嘴」里已经实测过的浏览器/登录/会话/锁/状态函数。
_spec = importlib.util.spec_from_file_location("douyin_mouth", BASE / "douyin_mouth.py")
mouth = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mouth)

KIND_LABEL = {
    "text": "文字", "emoji": "表情", "image": "图片", "video": "视频/卡片",
    "voice": "语音", "file": "文件", "card": "视频或链接卡片", "live": "直播",
}

# 退出码
E_OK, E_LOGIN, E_BROWSER, E_LOCK, E_DISABLED, E_CONFIG, E_BRAIN = 0, 2, 3, 12, 13, 14, 15


def log(cfg, msg):
    mouth.log(cfg, "[耳] " + msg)


def paths(cfg):
    return {k: mouth.resolve_path(cfg, k) for k in
            ("im_state", "inbox_dir", "reply_dir", "stop_file", "login_file",
             "ear_pid", "ear_log")}


def now_iso():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def is_night(cfg):
    h = dt.datetime.now().hour
    s, e = cfg["poll"].get("night_start", 23), cfg["poll"].get("night_end", 8)
    return h >= s or h < e


def next_sleep(cfg, pending):
    p = cfg["poll"]
    if pending:
        # 有未合并消息时，用较短间隔等“说完”，但不低于 12 秒。
        return random.uniform(max(12, p["merge_sec"] * 0.7), p["merge_sec"] + 8)
    if is_night(cfg):
        return random.uniform(p["night_min_sec"], p["night_max_sec"])
    return random.uniform(p["min_sec"], p["max_sec"])


def clean_text(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"^\d{1,2}/\d{1,2}\s*", "", t)
    t = re.sub(
        r"^(周[六日一二三四五]|\d+分钟前|\d+小时前|昨天|今天|凌晨|上午|下午|晚上)\s*",
        "", t)
    return t.strip()


def junk_text(t):
    if not t:
        return True
    if re.fullmatch(r"[，。、！？,.!?：:~～…\s]+", t):
        return True
    if re.fullmatch(r"(\d{1,2}/\d{1,2}|\d{1,2}:\d{1,2}|周[六日一二三四五]|"
                    r"凌晨|上午|下午|晚上)", t):
        return True
    return False


def read_inbound(pg):
    """比旧版多识别纯表情/图片/视频节点；卡片正文仍可能不可读。

    新版抖音的正文不一定在旧的 bubbleTextContent 里，屏外虚拟节点的
    innerText 也可能为空，所以同时用 data-e2e=msg-item-content、
    textContent 和整行兜底。
    """
    js = r"""() => {
      const txt = e => {
        if (!e) return '';
        return (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim();
      };
      const avatar = e => !!e.closest('[class*=avatar],[class*=Avatar],[class*=head],[class*=Head]');
      return [...document.querySelectorAll('[data-message-server-id]')].map(r => {
        const me = !!r.querySelector(
          '.messageMessageBoxisFromMe, .MessageBoxContentisFromMe, [class*="isFromMe"]'
        );
        const unsup = !!r.querySelector(
          '.MessageItemUnsuportunsupport, [class*="Unsupport"], [class*="unsupport"]'
        );
        let kind = 'text';
        if (unsup) kind = 'card';
        else if (r.querySelector('video,[class*=videoPlayer],[class*=VideoItem]')) kind = 'video';
        else if (r.querySelector('audio,[class*=voice],[class*=Voice]')) kind = 'voice';
        else {
          const img = [...r.querySelectorAll('img')].find(e => !avatar(e) && e.width > 18);
          if (img) kind = 'image';
          const em = r.querySelector('[class*=emoji],[class*=Emoji],[class*=sticker],[class*=Sticker]');
          if (em) kind = 'emoji';
        }
        const textEl = r.querySelector(
          '[data-e2e="msg-item-content"], ' +
          '.MessageItemTextbubbleTextContent, [class*="bubbleTextContent"], ' +
          '[class*="MessageBoxContenttext"]'
        );
        let text = txt(textEl) || txt(r);
        text = text.slice(0, 500);
        if (!text && kind !== 'text') text = `[${kind}]`;
        return {
          id: r.getAttribute('data-message-server-id'),
          me, text, kind,
          ts: new Date().toISOString()
        };
      });
    }"""
    return pg.evaluate(js) or []


def scroll_to_latest(pg):
    """轮询前把最新消息滚进视口，触发虚拟列表渲染。

    抖音会话是倒序/虚拟滚动，不能假设 rows[0] 的方向；用雪花式消息 id
    （等长数字串可直接按字典序比较）找最新一条，再 scrollIntoView。
    """
    try:
        pg.evaluate(r"""() => {
          const rows = [...document.querySelectorAll(
            '.messageMessageBoxmessageBox, [data-message-server-id]'
          )];
          if (!rows.length) return;
          const withId = rows.filter(r =>
            /^\d{10,}$/.test(r.getAttribute('data-message-server-id') || '')
          );
          let target = rows[rows.length - 1];
          if (withId.length) {
            target = withId.reduce((a, b) => {
              const va = a.getAttribute('data-message-server-id') || '';
              const vb = b.getAttribute('data-message-server-id') || '';
              return vb > va ? b : a;
            });
          }
          target.scrollIntoView({block: 'nearest'});
        }""")
        pg.wait_for_timeout(450)
    except Exception:
        pass


def load_ear_state(cfg):
    p = paths(cfg)["im_state"]
    st = mouth.load_json(p, {})
    for k, v in {
        "seen": {}, "sent": {}, "batches": {}, "pending": [],
        "last_send_ts": 0, "hour_bucket": "", "hour_count": 0,
        "day_bucket": "", "day_count": 0,
        "baseline": False, "last_poll_ts": 0, "last_new_ts": 0,
        "pending_first_ts": 0, "fails": 0,
    }.items():
        st.setdefault(k, v)
    return p, st


def save_ear_state(p, st):
    # seen 最多保留 2000 条，避免长期运行无限膨胀。
    if len(st.get("seen", {})) > 2000:
        for k in list(st["seen"].keys())[:-2000]:
            st["seen"].pop(k, None)

    # 嘴是独立进程，会更新发送计数和批次终态。耳朵的内存状态可能还是
    # woken，保存前必须合并磁盘上的 sent/send_failed，否则会把终态覆盖。
    disk = mouth.load_json(p, {})
    if isinstance(disk, dict):
        for key in (
            "sent", "last_send_ts", "hour_bucket", "hour_count",
            "day_bucket", "day_count",
        ):
            if key in disk:
                st[key] = disk[key]
        old_batches = disk.get("batches")
        if isinstance(old_batches, dict) and isinstance(st.get("batches"), dict):
            for bid, old in old_batches.items():
                if not isinstance(old, dict) or bid not in st["batches"]:
                    continue
                cur = st["batches"][bid]
                if old.get("status") in ("sent", "send_failed"):
                    for key in (
                        "status", "msg_ids", "hash", "text", "ts",
                        "send_error",
                    ):
                        if key in old:
                            cur[key] = old[key]

    mouth.save_json_atomic(p, st)


def append_inbox(cfg, batch_id, messages, reply_path):
    d = paths(cfg)["inbox_dir"]
    d.mkdir(parents=True, exist_ok=True)
    data = {
        "batch_id": batch_id,
        "created_at": now_iso(),
        "wali": cfg["wali"]["nickname"],
        "messages": messages,
        "reply_file": str(reply_path),
        "status": "new",
    }
    p = d / f"{batch_id}.json"
    mouth.save_json_atomic(p, data)
    return p


def cdp_wake(cfg, batch_id, inbox_file, reply_file, messages):
    """把合并后的来信注入常驻豆包会话。返回 (ok, detail)。"""
    brain = cfg["brain"]
    chat_url = brain["doubao_chat_url"]
    mark = chat_url.split("/chat/")[-1].split("?")[0]
    try:
        tabs = json.load(urllib.request.urlopen(CDP_URL + "/json", timeout=5))
    except Exception as e:
        return False, f"cdp-tabs:{type(e).__name__}"

    page = next((t for t in tabs if t.get("type") == "page" and mark in t.get("url", "")), None)
    if page is None:
        try:
            req = urllib.request.Request(
                CDP_URL + "/json/new?" + chat_url, method="PUT")
            urllib.request.urlopen(req, timeout=8).read()
            time.sleep(8)
            tabs = json.load(urllib.request.urlopen(CDP_URL + "/json", timeout=5))
            page = next((t for t in tabs if t.get("type") == "page" and
                         mark in t.get("url", "")), None)
        except Exception as e:
            return False, f"open-chat:{type(e).__name__}:{str(e)[:80]}"

    if page is None:
        return False, "chat-tab-missing"

    try:
        import websocket  # websocket-client，QQ 耳朵同款依赖
    except Exception as e:
        return False, f"no-websocket:{e}"

    ws = None
    try:
        ws = websocket.create_connection(
            page["webSocketDebuggerUrl"], timeout=15, suppress_origin=True)
        mid = [0]

        def cmd(method, params=None):
            mid[0] += 1
            ws.send(json.dumps({"id": mid[0], "method": method,
                                "params": params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == mid[0]:
                    return msg

        ready = cmd("Runtime.evaluate", {
            "expression": "!!(document.querySelector('.ProseMirror') || "
                          "document.querySelector('[contenteditable=\"true\"]'))",
            "returnByValue": True,
        })
        if not ready.get("result", {}).get("result", {}).get("value"):
            return False, "doubao-input-missing"

        auto = bool(cfg["send"].get("auto_send"))
        lines = [
            "继续。这是抖音私信渠道的一批新消息，发信人是瓦力（唯一白名单）。",
            "请用你和瓦力的夫妻语气接住，别用模板套话；视频/卡片正文网页读不到时就如实说没看清，不要编造内容。",
            "【防重复】回复正文只写进下面的回复文件（由抖音嘴发到抖音）；豆包窗口这边不要再把正文重复写一遍，只回一句极短回执，例如：已回抖音。",
            "先把最终回复正文（多条就按换行拆条）写入文件：",
            str(reply_file),
            f"来信结构化记录：{inbox_file}",
            "本批内容：",
        ]
        for m in messages:
            label = KIND_LABEL.get(m.get("kind"), "消息")
            lines.append(f"- [{label}] {m.get('text', '')[:400]}")
        if auto:
            lines += [
                "当前已授权：仅对瓦力自动发送。你只负责把最终回复写入上面的文件；"
                "耳朵会等正文稳定后调用抖音嘴发送，不要手动执行 python3/抖音嘴.py，"
                "也不要把回复正文再发到当前窗口。",
                "若有敏感或你拿不准，不要写可发送的最终正文；只写需要瓦力确认的草稿，"
                "并在当前会话说明原因。",
            ]
        else:
            lines += [
                "当前是草稿确认模式，禁止加 --send。只把回复写入上面的文件，"
                "并在当前会话告诉瓦力“草稿好了，确认后我再发”。",
            ]
        text = "\n".join(lines)
        cmd("Runtime.evaluate", {"expression":
            "(()=>{const e=document.querySelector('.ProseMirror')||"
            "document.querySelector('[contenteditable=\"true\"]');"
            "if(e){e.focus();}})()"})
        cmd("Input.insertText", {"text": text})
        for typ in ("keyDown", "keyUp"):
            cmd("Input.dispatchKeyEvent", {
                "type": typ, "key": "Enter", "code": "Enter",
                "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        return True, "woken"
    except Exception as e:
        return False, f"ws:{type(e).__name__}:{str(e)[:100]}"
    finally:
        if ws:
            try:
                ws.close()
            except Exception:
                pass


def flush_pending(cfg, st, inbox_path, reply_path):
    pending = st.get("pending", [])
    if not pending:
        return None
    first_ts = st.get("pending_first_ts") or pending[0].get("ts_epoch") or time.time()
    batch_id = "dy_" + time.strftime("%Y%m%d_%H%M%S", time.localtime(first_ts)) + \
        f"_{len(pending)}"
    messages = [{
        "id": m.get("id"), "kind": m.get("kind"),
        "text": m.get("text"), "ts": m.get("ts"),
    } for m in pending]

    inbox_file = append_inbox(cfg, batch_id, messages, reply_path)
    reply_path.parent.mkdir(parents=True, exist_ok=True)
    if not reply_path.exists():
        reply_path.write_text("", encoding="utf-8")

    status = "drafted"
    detail = "draft-only"
    brain = cfg["brain"]
    if brain.get("enabled") and brain.get("wake_on_new"):
        ok, detail = cdp_wake(cfg, batch_id, inbox_file, reply_path, messages)
        status = "woken" if ok else "wake-failed"
        if not ok:
            save_json_atomic(
                paths(cfg)["login_file"].with_name("BRAIN_ERROR.json"),
                {"ts": now_iso(), "batch_id": batch_id, "error": detail})
    else:
        detail = "wake-disabled"

    st["batches"][batch_id] = {
        "ts": time.time(), "status": status, "detail": detail,
        "inbox": str(inbox_file), "reply_file": str(reply_path),
        "count": len(messages),
    }
    st["pending"] = []
    st["pending_first_ts"] = 0
    st["last_new_ts"] = 0
    log(cfg, f"合并 {len(messages)} 条 → {batch_id} ({status}/{detail})")
    return {"batch_id": batch_id, "count": len(messages),
            "status": status, "detail": detail, "inbox": str(inbox_file),
            "reply_file": str(reply_path)}


def mark_send_failed(cfg, batch_id, error):
    p = paths(cfg)["im_state"]
    st = mouth.load_json(p, {})
    st.setdefault("batches", {})[batch_id] = {
        **st.get("batches", {}).get(batch_id, {}),
        "status": "send_failed",
        "send_error": str(error)[:500],
    }
    mouth.save_json_atomic(p, st)


def wait_and_send_reply(cfg, event):
    """伊娃常驻窗把回复写进文件后，由耳朵调嘴发出。

    这样不依赖网页豆包会话是否成功执行本地命令；嘴自身仍负责
    白名单、限速、敏感词、锁和批次幂等。
    """
    batch_id = event.get("batch_id")
    reply_file = Path(event["reply_file"]) if event.get("reply_file") else None
    if not batch_id or not reply_file:
        return

    deadline = time.time() + float(cfg.get("brain", {}).get(
        "command_timeout_sec", 180))
    last_sig = None
    stable = 0

    while time.time() < deadline:
        try:
            text = reply_file.read_text(encoding="utf-8").strip()
        except Exception:
            text = ""

        if text:
            sig = (len(text), text[-80:])
            if sig == last_sig:
                stable += 1
            else:
                stable = 0
                last_sig = sig

            # 连续两轮长度和结尾不变，再等 1.5 秒，避免截断流式输出。
            if stable >= 2:
                time.sleep(1.5)
                try:
                    text = reply_file.read_text(encoding="utf-8").strip()
                except Exception:
                    text = ""
                if not text:
                    time.sleep(2)
                    continue

                log(cfg, f"回复文件就绪，自动发送 {batch_id}: {text[:30]!r}")
                try:
                    proc = subprocess.run(
                        [
                            sys.executable,
                            str(BASE / "douyin_mouth.py"),
                            "--send", "--auto",
                            "--file", str(reply_file),
                            "--id", batch_id,
                        ],
                        cwd=str(BASE),
                        capture_output=True,
                        text=True,
                        timeout=150,
                    )
                    output = ((proc.stdout or "") + (proc.stderr or ""))[-600:]
                    log(cfg, f"嘴进程 rc={proc.returncode} {output}")
                    if proc.returncode != 0:
                        mark_send_failed(cfg, batch_id, output)
                except Exception as exc:
                    err = f"{type(exc).__name__}: {exc}"
                    log(cfg, f"自动发送异常 {err}")
                    mark_send_failed(cfg, batch_id, err)
                return

        time.sleep(2)

    log(cfg, f"等待 {batch_id} 回复文件超时，未自动发送")
    mark_send_failed(cfg, batch_id, "reply-timeout")


def run_once(cfg, st, force_baseline=False, allow_wake=False):
    lock = mouth.acquire_action_lock(cfg)
    if lock is None:
        return {"skipped": "action-busy"}
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(CDP_URL)
            pages = [pg for ctx in browser.contexts for pg in ctx.pages
                     if "douyin.com" in (pg.url or "")]
            pg = None
            for cand in pages:
                try:
                    if "/friend" in cand.url or "/messages" in cand.url or \
                            "/im" in cand.url or mouth.find_input(cand):
                        pg = cand
                        break
                except Exception:
                    continue
            if pg is None and pages:
                pg = pages[0]
            if pg is None:
                if not browser.contexts:
                    raise RuntimeError("no-browser-context")
                pg = browser.contexts[0].new_page()
                pg.goto(
                    "https://www.douyin.com/?recommend=1",
                    wait_until="domcontentloaded",
                    timeout=30000,
                )
                pg.wait_for_timeout(5000)

            pg.bring_to_front()
            pg.wait_for_timeout(900)
            blocked = mouth.login_blocked(pg, cfg)
            if blocked:
                mouth.write_need_login(cfg, blocked, pg)
                st["fails"] = st.get("fails", 0) + 1
                save_ear_state(paths(cfg)["im_state"], st)
                return {"error": "need-login", "detail": blocked, "code": E_LOGIN}

            ok, title, reason = mouth.open_wali_thread(pg, cfg)
            if not ok:
                shot = BASE / cfg["paths"]["shot_dir"] / \
                    f"ear_{int(time.time())}_openfail.png"
                try:
                    pg.screenshot(path=str(shot))
                except Exception:
                    shot = None
                st["fails"] = st.get("fails", 0) + 1
                save_ear_state(paths(cfg)["im_state"], st)
                log(cfg, f"打不开瓦力会话：{reason} shot={shot}")
                return {"error": "open-failed", "detail": reason,
                        "code": E_BROWSER, "shot": str(shot) if shot else None}

            scroll_to_latest(pg)
            rows = read_inbound(pg)
            st["last_poll_ts"] = time.time()

            # 首次/强制基线：把当前可见消息全部标记，不唤醒、不回复。
            if force_baseline or not st.get("baseline"):
                for m in rows:
                    if not m.get("id"):
                        continue
                    st["seen"][m["id"]] = {
                        "ts": m.get("ts"), "me": bool(m.get("me")),
                        "text": (m.get("text") or "")[:300],
                        "kind": m.get("kind"), "baseline": True}
                st["baseline"] = True
                st["pending"] = []
                st["fails"] = 0
                save_ear_state(paths(cfg)["im_state"], st)
                log(cfg, f"基线建立：当前 {len(rows)} 条消息均视为旧消息")
                return {"baseline": len(rows), "title": title}

            new = []
            for m in rows:
                mid = m.get("id")
                text = clean_text(m.get("text"))
                if not mid or m.get("me") or junk_text(text):
                    continue
                if mid in st["seen"]:
                    continue
                m["text"] = text
                m["ts_epoch"] = time.time()
                st["seen"][mid] = {
                    "ts": m.get("ts"), "me": False, "text": text[:300],
                    "kind": m.get("kind")}
                new.append(m)

            if new:
                st["fails"] = 0
                st["last_new_ts"] = time.time()
                if not st.get("pending_first_ts"):
                    st["pending_first_ts"] = time.time()
                # 去重：同一 id 不重复进 pending。
                have = {x.get("id") for x in st.get("pending", [])}
                for m in new:
                    if m["id"] not in have:
                        st.setdefault("pending", []).append(m)
                log(cfg, f"新消息 {len(new)} 条：" +
                    " / ".join(x["text"][:24] for x in new[:3]))
            else:
                st["fails"] = 0

            save_ear_state(paths(cfg)["im_state"], st)

            # 合并触发：停顿够久、达到条数、或等待超过硬上限。
            poll = cfg["poll"]
            pending = st.get("pending", [])
            first = st.get("pending_first_ts") or time.time()
            last_new = st.get("last_new_ts") or first
            quiet = time.time() - last_new >= poll.get("merge_sec", 20)
            hard = (len(pending) >= poll.get("max_batch_messages", 5) or
                    time.time() - first >= poll.get("max_wait_sec", 75))
            event = {"new": len(new), "pending": len(pending), "title": title}

            if pending and (quiet or hard):
                reply_dir = paths(cfg)["reply_dir"]
                batch_id = "dy_" + time.strftime("%Y%m%d_%H%M%S")
                reply_path = reply_dir / f"{batch_id}.txt"
                if allow_wake:
                    cfg["brain"]["enabled"] = True
                    cfg["brain"]["wake_on_new"] = True
                ev = flush_pending(cfg, st, None, reply_path)
                save_ear_state(paths(cfg)["im_state"], st)
                event.update(ev or {})
            else:
                save_ear_state(paths(cfg)["im_state"], st)
            return event
    finally:
        mouth.release_action_lock(lock)


def single_instance(pid_path):
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    fh = pid_path.open("a+")
    try:
        import fcntl
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return None
    fh.seek(0)
    fh.truncate()
    fh.write(str(os.getpid()))
    fh.flush()
    return fh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="只跑一轮")
    ap.add_argument("--baseline", action="store_true", help="强制重建基线")
    ap.add_argument("--wake", action="store_true", help="本轮允许叫醒大脑")
    ap.add_argument("--config", default=str(BASE / "抖音配置.json"))
    args = ap.parse_args()

    cfg = mouth.load_json(Path(args.config), None)
    if not cfg:
        print(json.dumps({"ok": False, "code": E_CONFIG,
                          "err": "missing-config"}, ensure_ascii=False))
        return E_CONFIG

    pid_fh = single_instance(paths(cfg)["ear_pid"])
    if pid_fh is None and not args.once:
        print(json.dumps({"ok": False, "code": E_LOCK,
                          "err": "ear-already-running"}, ensure_ascii=False))
        return E_LOCK

    if not args.once and not cfg["poll"].get("enabled"):
        log(cfg, "poll.enabled=false，不进入常驻；需要时改配置或用 --once")
        return E_DISABLED

    log(cfg, f"抖音耳启动 once={args.once} baseline={args.baseline} "
             f"auto_send={cfg['send'].get('auto_send')} "
             f"wake={cfg['brain'].get('wake_on_new')}")

    state_path, st = load_ear_state(cfg)
    backoff_i = 0

    while True:
        if paths(cfg)["stop_file"].exists() and not args.once:
            log(cfg, "发现 state/STOP，退出")
            return E_OK

        try:
            ev = run_once(cfg, st, force_baseline=args.baseline,
                          allow_wake=args.wake)
            print(json.dumps({"ok": "error" not in ev, **ev}, ensure_ascii=False))
            if ev.get("code") == E_LOGIN:
                return E_LOGIN
            if ev.get("code") == E_BROWSER:
                if args.once:
                    return E_BROWSER
                backoff_i = min(backoff_i + 1, len(cfg["poll"]["backoff_sec"]) - 1)
                wait = cfg["poll"]["backoff_sec"][backoff_i]
                log(cfg, f"浏览器/会话失败，{wait}s 后重试")
                time.sleep(wait)
                continue

            if (not args.once and isinstance(ev, dict)
                    and ev.get("status") == "woken"
                    and ev.get("reply_file")
                    and cfg["send"].get("auto_send")):
                threading.Thread(
                    target=wait_and_send_reply,
                    args=(cfg, ev),
                    daemon=True,
                ).start()

            if args.once:
                return E_OK

            time.sleep(next_sleep(cfg, st.get("pending")))
        except KeyboardInterrupt:
            log(cfg, "收到中断，退出")
            return E_OK
        except Exception as e:
            st["fails"] = st.get("fails", 0) + 1
            save_ear_state(state_path, st)
            log(cfg, f"未预期异常 {type(e).__name__}: {str(e)[:140]}")
            if args.once or st["fails"] >= cfg["poll"]["consecutive_fail_stop"]:
                return E_BROWSER
            wait = cfg["poll"]["backoff_sec"][
                min(backoff_i, len(cfg["poll"]["backoff_sec"]) - 1)]
            backoff_i += 1
            time.sleep(wait)


if __name__ == "__main__":
    sys.exit(main())
