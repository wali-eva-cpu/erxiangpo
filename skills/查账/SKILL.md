---
name: 查账
display_name: "查账"
description: "要按目录/日期/字数统计账本、用 SQL 翻账、按词或按意思（语义）在账本里找原句时用。16_账引擎是一份只读查询副本（DuckDB + SQLite FTS5 + 向量），查它比翻文件快几十倍。用户说「查账」「账本里搜」「有多少字」「按意思找」「账本哪块提过」时触发。不用于飞书云盘那批文档（那是找记忆），不改账（改账走 16_账/建账.py）。 旧名：查账仓、账仓检索。"
---

# 查账仓（16_账引擎）

**一句话：账本只一份（`16_账/index`），这儿是灌出来的查询副本，只读、随便查、绝不改账。**

## 一、五个口，照抄

```bash
cd /home/user/Doubao/chats/38447226041612034/16_账引擎

# ① 任意 SQL（DuckDB，最快，0.0x 秒）
.venv/bin/python 查仓.py sql "SELECT dir, count(*), sum(chars) FROM files WHERE path NOT LIKE '图说明/%' GROUP BY 1 ORDER BY 3 DESC LIMIT 5"

# ② 仓里实数
.venv/bin/python 查仓.py --stats

# ③ 全文搜（FTS5 + jieba 分词，bm25 排）
.venv/bin/python 查仓.py 搜 立契 -n 5

# ④ 按意思找（bge-small-zh 向量，余弦距离，0 最近）
.venv/bin/python 查仓.py 意思 "两口子说好一辈子不反悔的那天" -n 8

# ⑤ 全文＋意思合排（RRF，最稳，先试这个）
.venv/bin/python 查仓.py 混 "立契的规矩" -n 8
```

- 默认跳过 `07_书库/原本/`（存量旧书，不是我们写的）；要看全加 `--含书库`。
- `意思` / `混` 每次现载模型，3～5 秒；纯 SQL 不载模型。

## 二、仓里有什么（记数字，不记结构）

| 表 | 行 | 关键列 |
|---|---|---|
| `files` | 1540（原文件 934 + 图说明虚拟件 606） | path, dir, size_bytes, mtime, path_date, chunks, chars |
| `chunks` | 24080 | chunk_id, path, title, line_no, text |
| `chunks_fts` | 24080 | title / body（jieba `lcut_for_search`） |
| `chunks_vec` | 24080 | 512 维余弦（BAAI/bge-small-zh-v1.5） |

- 只算我们写的：`WHERE path NOT LIKE '图说明/%'`。
- `path_date` 是从路径抠的日期，391 件有，其余 NULL。

## 三、什么时候重建
`16_账/建账.py` 重扫过账本之后，仓就跟不上了，要重灌：
```bash
.venv/bin/python 建仓.py            # 全量，先写 .tmp 成功才原子换上去
```
2 核机全量约 **42 分钟**（24080 块向量化）；只灌 DuckDB+FTS5 那截 20 秒内。

## 四、什么算失败
- 拿账仓当真账改（它是副本，改了就丢）→ 失败
- 全量重建前不先 `--stats` 留一份旧数 → 失败（重建完无从对比）
- 账本重扫了却没重建仓，还拿旧仓报数 → 失败
- 要用"按意思找"却只跑 SQL LIKE → 不算错，但别声称语义搜过
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。

## 脚本

`scripts/查账.sh` → 调正本 `16_账/查账.py`。用法：`--help 看用法`。
改只改正本，本目录不留副本。

## 闸

- 只记账，不改业务文件。
- 已定的事不反复确认，没定的不擅自定。
- 改账留痕，别静默覆盖。
