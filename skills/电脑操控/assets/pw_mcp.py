"""Playwright MCP 顺序执行器：一次进程内跑完多步，ref 才有效。

用法（Windows，Python 3）：
  python pw_mcp.py "navigate=https://example.com" "snapshot" "click=e13|Learn more" "snapshot"

步骤：navigate=<url> / snapshot[=<depth>] / click=<target>|<描述> / type=<target>|<文字> / url
依赖：npx 可用；@playwright/mcp 自动拉取。
隔离目录默认在 <workspace>/playwright-mcp-home，可用环境变量 PW_MCP_HOME 覆盖。
"""
import json, os, re, subprocess, sys, time

DEFAULT_HOME = r"C:\Users\Administrator\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\playwright-mcp-home"
HOME = os.environ.get("PW_MCP_HOME", DEFAULT_HOME)
PROFILE = os.path.join(HOME, "profile")
OUTPUT = os.path.join(HOME, "output")


def main(steps):
    cmd = (
        f'npx -y @playwright/mcp@latest --headless --user-data-dir "{PROFILE}" '
        f'--output-dir "{OUTPUT}" --timeout-action 5000 --timeout-navigation 30000'
    )
    p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                         errors="replace", bufsize=1)
    seq = [0]

    def send(method, params=None):
        seq[0] += 1
        msg = {"jsonrpc": "2.0", "id": seq[0], "method": method, "params": params or {}}
        p.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        p.stdin.flush()
        want = seq[0]
        end = time.time() + 90
        while time.time() < end:
            line = p.stdout.readline()
            if not line:
                time.sleep(0.05)
                continue
            try:
                m = json.loads(line)
            except Exception:
                continue
            if m.get("id") == want:
                if "error" in m:
                    raise RuntimeError(json.dumps(m["error"], ensure_ascii=False))
                return m.get("result", {})
        raise TimeoutError(f"no response: {method}")

    def call(tool, args=None):
        r = send("tools/call", {"name": tool, "arguments": args or {}})
        return "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")

    try:
        send("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                            "clientInfo": {"name": "pw_mcp", "version": "1.0"}})
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n")
        p.stdin.flush()

        for raw in steps:
            name, _, val = raw.partition("=")
            if name == "navigate":
                out = call("browser_navigate", {"url": val})
            elif name == "snapshot":
                args = {"depth": int(val)} if val else {}
                out = call("browser_snapshot", args)
            elif name == "click":
                target, _, desc = val.partition("|")
                out = call("browser_click", {"element": desc or target, "target": target})
            elif name == "type":
                target, _, text = val.partition("|")
                out = call("browser_type", {"element": target, "target": target, "text": text})
            elif name == "url":
                out = call("browser_snapshot", {"depth": 0})
                m = re.search(r"Page URL: (\S+)", out)
                print("URL:", m.group(1) if m else out[:300])
                continue
            else:
                raise SystemExit(f"未知步骤: {raw}")
            print(f"--- {raw} ---")
            print(out[:4000])
    finally:
        try:
            p.stdin.close()
        except Exception:
            pass
        p.terminate()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])