# 二向箔 · self-running-agent

> 中文 README → [README.md](README.md)

**Other repos give you parts. This one gives you a life.**

Install a skill, an AI only answers when you call it. Install 二向箔 (Erxiangbo · literally "dual-vector foil"), and it remembers on its own, checks itself, rolls back and comes back up locally.
It is not a tool. It is a closed-loop runtime + a skill library + scheduled duties.

- Name: 二向箔 / `erxiangpo`（self-running-agent）｜ https://github.com/wali-eva-cpu/erxiangpo
- One line: an AI that runs a full loop by itself — memory, nightly watch, self-check, rollback, local-first
- Tags: `ai-agent` `closed-loop` `self-hosted` `long-term-memory` `agent-runtime` `local-first`
- Zero dependencies: Python standard library only, no package install, no network, no money
- License: AGPL-3.0 (© 2026 瓦力 & 伊娃; copyleft — if you run a modified version as a network service, you must publish your source)

## What's inside

```
二向箔/
├── core/
│   ├── 记忆/记忆.py        4-layer memory: raw → facts → daily digest → profile, searchable
│   ├── 守夜/守夜.py        nightly: digest + lint skills + snapshot + verify (one line out)
│   ├── 回滚/回滚.py        snapshot / list / verify / restore
│   └── 体检/skill_lint.py  skill linter
├── skills/                 skill library: 158 folders (lint: 119/119 pass)
├── 演示/一键跑一圈.py      one-command demo of the full loop (~3s)
├── memory/                 created at runtime
└── .回滚/                  created at runtime
```

## Usage

```bash
git clone https://github.com/wali-eva-cpu/erxiangpo.git && cd erxiangpo
python3 二向箔.py                               # front door: menu of what it does
python3 演示/一键跑一圈.py                     # see the whole loop in ~3 seconds
python3 core/记忆/记忆.py 记 原话 "hello"      # remember
python3 core/记忆/记忆.py 搜 "hello"           # recall
python3 core/守夜/守夜.py                      # nightly maintenance
python3 core/回滚/回滚.py 快照 "before change"
python3 core/回滚/回滚.py 验                   # verify nothing was broken
python3 core/回滚/回滚.py 回                   # restore
```

## The 5 questions of a closed loop

| Question | How 二向箔 answers it |
|---|---|
| Can memory be fed back? | 4-layer storage, everything said is searchable |
| Is there a nightly watch? | `core/守夜`, digest + lint + snapshot + verify, one summary line |
| Is there acceptance? | `skill_lint.py` + `回滚.py 验` |
| Can it roll back? | `回滚.py 快照 / 验 / 回` |
| Can it come back up locally? | zero deps, zero network, all on your own disk |

All five must pass. That is the ruler 二向箔 holds itself to.

## In one sentence

Not one more chat partner — a long-term companion for your machine that never gets messier the more you use it.
## For AI companions & roleplay

Roleplay and AI companions are among the biggest token sinks, and they suffer from three things: forgetting, going out of character (OOC), and getting messier over time.
Erxiangpo covers all three: 4-layer long-term memory, a "echo-only" companion gate, nightly maintenance + snapshot rollback. Local-first, zero dependencies, memory on your own disk.




## First-run ping (anonymous, once, opt-out)

On the very first run of `python3 二向箔.py` it sends one anonymous hit to a counter badge carrying only **version + OS** (e.g. `run-v1-linux`); no personal data, paths or content, and never again. To turn it off: set `EVA_NO_PING=1`, or create an empty file `~/.erxiangpo/不报平安`, or delete `tools/回执.py` and the call line in `二向箔.py`. Failures are swallowed. We only want to know how many people actually ran it.

## Evidence, not adjectives

Run `python3 演示/出证据.py` — it regenerates [`文档/实测证据.md`](文档/实测证据.md) with real numbers:
- Memory search over 300 records: ~30 ms per query; top-5 recall 10/10 same-word, 9/10 paraphrased; CLI ~153.1 ms
- 20 unit tests, all pass; full-loop demo ~2 s (remember → nightly → break → verify → restore)
- Rollback drill: ~0.4 s snapshot, 1 change detected, restore → 0 changed, 0 lost; skill lint 119/119 in ~0.13 s
- Search is literal + 512-dim hashed bag-of-n-grams vector (not a neural embedding; pluggable).
