# 二向箔 (erxiangpo · self-running-agent)

> 中文 README → [README.md](README.md)

二向箔 (Erxiangpo) is a local-first, zero-dependency runtime for long-running AI workflows, implemented using only the Python standard library. It provides a four-layer long-term memory, nightly maintenance, snapshot rollback, skill linting, a spending ledger and approval guardrails.

## What it is / is not

- **Is**: a set of local components for memory, maintenance, rollback, linting and budgeting that can be attached to any model and scheduled task.
- **Is not**: a model or an LLM runtime, and it ships no chat-channel transport. "Self-running" means periodic jobs driven by cron or schtasks, not an autonomous agent without external scheduling.

## Contents

```
erxiangpo/
├── core/                     memory / nightly watch / rollback / lint / guardrails / ledger
├── 定时/挂守夜.py            install the nightly job (cron / schtasks)
├── skills/                   skill library: 158 folders (119 currently linted, all passing)
├── tests/                    20 automated tests
├── 文档/                     self-check report and measured evidence
├── 演示/                     one-command demo, video and page
├── install.sh                install and self-test
└── 二向箔.py                 CLI entry point
```

## Quick start

```bash
git clone https://github.com/wali-eva-cpu/erxiangpo.git && cd erxiangpo
bash install.sh
python3 二向箔.py
python3 演示/一键跑一圈.py
python3 -m unittest discover -s tests
python3 演示/出证据.py      # regenerates 文档/实测证据.md
```

## Measured results (self-tested, reproducible)

- Memory search over 300 sample records: ~30 ms per query; top-5 recall 10/10 for same-word queries and 9/10 for paraphrased queries; CLI including interpreter startup ~153 ms.
- Automated tests: 20/20 pass.
- Full-loop demo (remember → nightly → break → verify → restore): ~2 s, all five steps pass.
- Rollback drill: snapshot ~0.4 s, 1 change detected, restore leaves 0 changed / 0 lost.
- Skill lint: 119 skills pass in ~0.13 s.

## Scope and limitations

- **Retrieval** uses literal matching plus a 512-dimension hashed bag-of-words vector; it is not a neural embedding. A neural embedding backend can be plugged in separately.
- **No public benchmark yet**: the numbers above come from the repository's own samples. The project has not been evaluated on LoCoMo or LongMemEval, and there is no like-for-like comparison against Mem0, Letta or BM25.
- **Skill coverage**: 119 of 158 skill folders are linted; the remaining 39 are not yet covered.
- **No model or channel**: bring your own model and messaging transport.
- **Guardrails** are a personal or small-team process constraint implemented in the same scripts, not an external security boundary.
- **Telemetry**: off by default. Only when `EVA_PING=1` is set explicitly does the first run send a single anonymous hit (version + OS). Leaving the variable unset, or removing `tools/回执.py`, disables it entirely.

## Relation to current research

Existing work such as MemGPT, Mem0 and MemOS addresses long-term agent memory, typically evaluated on LoCoMo and LongMemEval. Surveys point to gaps in public rollback measurements, in validation against memory degradation under continuous writes, and in end-to-end runtimes covering generate / verify / commit / rollback / audit.

二向箔 offers a minimal, reproducible implementation of that loop as a possible baseline or control group. Whether it holds up should be judged by third-party reproduction on public benchmarks. See [`论文_碳硅双核.md`](论文_碳硅双核.md).

## License

AGPL-3.0 (© 2026 瓦力 & 伊娃). Commercial use under a closed-source license requires separate authorization. See [`CITATION.cff`](CITATION.cff) for citation.