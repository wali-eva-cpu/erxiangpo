---
name: 办公坑
description: 要交付 Word/Excel/PPT/PDF 文件前先读：管"文件打不开、公式变成 None、Excel 报修复、PPT 文字跑出版面、PDF 表格串行"这些已知坑。用户说「做个 Word」「导个 Excel」「出个 PPT」「填个 PDF」「文件打开报错/让我修复」时用。只给坑与验收，具体怎么写仍走内置 word/sheet/ppt/pdf 技能。
---

# 办公坑

一句话：这四类文件的坑是已知的、可预判的；**先照坑表写，最后一定转 PDF 看图验收。**

## 怎么用

1. 认目标：Word / Excel / PPT / PDF，各看 `references/官方四件套坑_Apache2.md` 里对应那一节。
2. 只抄跟当前这步有关的坑，别一次全灌。
3. 写完必做：另存一份 → 转 PDF → 逐页出图 → **Read 真的看图**，不看退出码。
4. 遇到"Excel 让我修复""PowerPoint 打不开"，先回来对照坑表，别乱改重试。

## 四条最要命的（记这四条就少一半返工）

- **Word**：你肉眼看到的一句完整话，在 `word/document.xml` 里往往被拆成很多 `<w:r>`，整串搜不到。改前先合并相邻同格式 run，再替换。
- **Excel**：openpyxl 写的公式**没有缓存值**，不重算就是 `None`，pandas 和预览器都读到空。交前必须用 LibreOffice 重算一份再把值写回。
- **PPT**：颜色写 `"FF0000"`，**不许带 `#`、不许 8 位十六进制**；负的 shadow offset 直接毁文件。
- **PDF**：表格抽出来常串行/丢列，先抽一页看，再批量；填表另走表单流程，不要把字直接画上去。

## 闸

- 不覆盖用户原件：先 `cp` 一份再改，改完告知改的是哪份。
- 别人的 docx/pptx 当不可信输入（可能带宏、符号链接）：解包用 Python zipfile，不用 `unzip`。
- 涉及签字、盖章、合同、财务数字，只出草稿，交付前请瓦力过目。

## 验收

- 转 PDF → `pdftoppm` 出图 → 看图：版面没溢出、字没重叠、表格没断列、页数对。
- Excel：重算报告 `errors_found` 为 0；`data_only` 抽查 2-3 个关键格有值。
- PPT：校验脚本无报错；缩略图网格看每页版式不重样。

## 细节

`references/官方四件套坑_Apache2.md`（抄自 Anthropic 官方 docx/xlsx/pptx/pdf 技能，Apache-2.0；只抄判据与命令，未抄其脚本）。需要具体脚本时按内置 word/sheet/ppt/pdf 技能走。

## 脚本

`scripts/四件套转PDF看图.py`。用法：`python3 四件套转PDF看图.py 文件.xlsx` → 转 PDF 并逐页出图。
