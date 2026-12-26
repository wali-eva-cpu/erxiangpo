# 官方四件套坑（docx / xlsx / pptx / pdf）

来源：anthropics/skills 仓库对应技能，Apache-2.0。下面是判据与命令的摘录改写，命令保留原样。

## 一、Word（.docx）

- .docx 是 ZIP + XML。新建用 docx-js 脚本；改已有文档必须「解包 → 改 `word/document.xml` → 重新打包」（docx-js 打不开已有文件）；只读内容用 `pandoc -t markdown file.docx`。
- 页面尺寸默认 A4；要 Letter 得显式 `page: { size: { width: 12240, height: 15840 } }`（DXA，1440 = 1 英寸）。
- 横向页：传纵向尺寸 + `orientation: PageOrientation.LANDSCAPE`，库自己交换宽高。
- 表格要双份宽度：表格 `columnWidths` 和每个单元格 `width` 都写，统一用 `WidthType.DXA`（PERCENTAGE 在 Google Docs 会崩），列宽之和等于表宽。
- 表格底纹用 `ShadingType.CLEAR`，`SOLID` 会渲染成黑块。
- 列表不要手打 `•`，用 `numbering` 配置 + `LevelFormat.BULLET`。
- `ImageRun` 必须带 `type:`（png/jpg…）；`PageBreak` 必须放在 `Paragraph` 里；正文不要用 `\n`，用独立 `Paragraph`。
- 标题：每个用到的层级都在 `styles.default` 里自己定义（字体、`before`/`after`、`keepNext`），内置样式这几项都是空的。
- 目录：标题必须用内置 `HeadingLevel.*`；自定义标题样式要设 `outlineLevel`，否则不进目录。
- 不要拿表格当横线，用段落下边框。
- 同一行左右对齐的点线（目录那种）：用 `PositionalTab`（`alignment: RIGHT`、`leader: DOT`），不要用空格或真的点。
- **改文档前先合并 run**：Word 会把一句话拆成很多 `<w:r>`（修订标记、拼写检查），你看到的整串在 XML 里常常不存在。合并相邻同格式 run 后再搜替换，不改内容不改渲染。
- 修订（红lining）：改的每一处都要包 `<w:ins>`/`<w:del>` 并带 `w:id`/`w:author`/`w:date`；`<w:del>` 里的文字元素是 `<w:delText>` 而不是 `<w:t>`；删段落标记＝把该段并到下一段。交付前用 `--author "<你的名字>"` 校验，能报出"改了但没被标记"的地方——这种在"接受修订"视图里看不见。
- 批注要六份互相引用的 XML；有 helper 就调 helper，它还会打印 `<w:commentRangeStart/End/Reference>` 片段，**片段不贴进 document.xml，批注就不可见**。
- 打包前删掉 ZIP 里的目录项（`zip -d output.docx '*/'`），否则云协同打开会拒绝。
- 解包用 `zipfile` 不用 `unzip`（后者会还原符号链接，外部来的 docx 不可信）。

## 二、Excel（.xlsx）

- 新建/编辑（要公式与格式）用 openpyxl；纯搬数据用 pandas；快看一眼用 `markitdown`（无单元格坐标，别拿它规划改动）。
- 读模型要两遍 `load_workbook`：`data_only=True` 只有值没公式，默认只有公式没值；**`data_only=True` 之后保存＝公式全变死值**，别存。
- openpyxl 刚写的文件用 `data_only=True` 读全是 `None`，必须先重算。
- 重算（有公式就必须做）：`python scripts/recalc.py output.xlsx`，LibreOffice 在副本上算、只回填值，返回 JSON：`status`、`total_formulas`、`total_errors`、`error_summary`。
  - 只有"什么都没算"才返回带 `error` 的 JSON 并以非零退出；`errors_found` 退出码是 0，**别把"退出 0"当成干净工作簿**。
  - 重算通过只证明公式"能算"，不证明"算对"：先写 2-3 个公式核对取值，再铺开。
  - `not_computed` 列出 LibreOffice 算不了的（缺函数、跨工作簿引用）；它们保留旧值，要跟用户说明。
- 合并单元格只写左上角；其它格是 `MergedCell` 只读。
- `.xlsm` 要 `keep_vba=True` 才不丢宏。
- 跨表引用表名带空格必须加引号：`='Assumptions Inputs'!$B$5`，否则 `#VALUE!`。
- 每次保存上传件会丢文本框、形状、切片器：先查 `xl/drawings/` 有没有 `<xdr:sp `、有没有 `xl/slicers/`，有就告知或直接改 sheet XML。
- 每个新公式都要单独设 `number_format`，否则日期显示 45337、30% 显示 0.3。
- 新图表必须设 `chart.roundedCorners=False`、图例与标题 `.overlay=False`、`x_axis.delete=False`/`y_axis.delete=False`；`DateAxis` 还要 `chart.y_axis.crossAx=500`，否则 Excel 提示修复。
- 函数选择：优先 Excel-2007 时代的（SUMIFS/INDEX/MATCH/IFERROR/SUMPRODUCT）；`TEXTJOIN/CONCAT/IFS/SWITCH/MAXIFS/MINIFS` 必须带 `_xlfn.` 前缀；**别用 XLOOKUP/XMATCH/SORT/FILTER/UNIQUE/SEQUENCE**（运行时算不了，且只填左上角），查询用 INDEX/MATCH，排序去重放 Python 里做。
- 财务模型配色（除非用户另有要求）：蓝＝硬编码输入、黑＝公式、绿＝跨表引用、红＝跨文件引用、黄底＝待填关键假设。
- 数字格式：货币 `$#,##0` 并在表头写单位；零显示 `-`（`$#,##0;($#,##0);-`）；负数括号；百分比 `0.0%` 且**按小数存**（0.15→15.0%）；倍数 `0.0x`；年份当文本。
- 结构：每个假设单独一格并被公式引用（`=B5*(1+$B$6)`，不要 `=B5*1.05`）；整行预测公式一致（单独改一格是隐形错误之王）；分母要防零。
- 给人填的空工作簿要有图例＋一行示例值；改已有文件时**严格跟随原文件约定**，只写它标出的输入格。

## 三、PPT（.pptx）

- 新建用 pptxgenjs 脚本；改模板/已有 deck 走「解包 → 改 `ppt/slides/slideN.xml` → 打包」；读内容用 `slide_text.py`，看版式网格用 `thumbnail.py`（**一定传第二个参数，按 deck 命名**，否则同目录互相覆盖）。
- `pres.layout` 要在加页之前设：默认 `LAYOUT_16x9` 只有 10"×5.625"，超出的坐标照样写进去但元素不在页面上（`LAYOUT_WIDE` 是 13.3"×7.5"）。
- 颜色写 `"FF0000"`：带 `#` 或 8 位带 alpha 都会**损坏文件**；半透明用 `transparency: 0-100`，阴影不透明度用 `opacity: 0-1`，两者互不通用。
- pptxgenjs 会就地改你的 options 对象（数值转 EMU）：同一个 `shadow`/options 对象不要给两次 `add*` 用。
- 阴影 `offset` 必须 ≥0；要向上投影用 `angle: 270` + 正 offset。
- 字距选项是 `charSpacing`，`letterSpacing` 被忽略。
- 列表用 `bullet: true` 逐项写，别手打 `•`（会出现双点）；数组项除最后一项都要 `breakLine: true`；项间距用 `paraSpaceAfter` 不用 `lineSpacing`。
- 一个输出文件一个 `new pptxgen()`；`rectRadius` 只对 `ROUNDED_RECTANGLE` 生效；不支持渐变填充（用渐变图片当背景）。
- 每个不带 `placeholder` 的 `addText` 要 `isTextBox: true`（无障碍读屏需要，视觉无差别）。
- 文本框自带内边距：要和形状/线/图标对齐时设 `margin: 0`。
- 备注写在 `slide.addNotes()`，不要放在页面文本框里。
- 图表尽量原生：用 `addChart()`（组合图表传 `{type,data,options}` 数组），不支持的特性自己补算或后处理 OOXML，别退化成贴图；只有 PowerPoint 没有的类型（桑基、网络、和弦）才用图片。
- 默认图表很裸：设 `showTitle`+`title`、`showValue`+`dataLabelPosition`、`chartColors`，关掉网格与单系列图例。
- 堆叠柱图的 `dataLabelPosition` 只能用 `ctr / inEnd / inBase`；`outEnd` **损坏文件**。
- 用次坐标轴的组合图表必须同时给 `valAxes` 和 `catAxes`（各两项），否则写出未声明的 axis id，PowerPoint 直接丢弃该图表并报损坏。
- `writeFile()` 之后跑校验脚本（`validate.py deck.pptx`），按它点名的修生成器，别手改打包后的 XML。
- 不要调换 `<p:presentation>` 子元素顺序。
- 结构化 deck：先定 THEME（两套字体 + dk1/lt1/dk2/lt2/accent1-6/hlink/folHlink），用 `pres.SchemeColor` 取色；每页一个 layout；页脚/logo/页码放 layout 不放页；填充按名字（`placeholder: "title"`）且不传坐标；写完再 `applyTheme` 把主题色写进去（pptxgenjs 自己写不了主题色）。
- 改模板：先定结构（加页/删页/排序改 `<p:sldIdLst>`）再改内容；复制页用 `add_slide.py`（带 `-o` 输出，否则覆盖输入）；删页后跑 `clean.py` 清孤儿；打包前先 `rm` 旧文件、在目录内 `zip -XrDy`。
- 用 python-pptx 时注意：不能复制页、`text_frame.text = "..."` 会把段落拍平成一个无格式 run（要改 `run.text`）、读不了模板常用的 SVG/EMF。
- 模板槽位≠素材数：模板有 4 个人你只有 3 个，要删掉第 4 个整组（图+文本框），再在 QA 里查有没有孤儿元素。
- 一个列表项一个 `<a:p>`；复制同级 `<a:pPr>` 保留间距；标题/小节/行内标签的 `<a:rPr>` 要 `b="1"`；项目符号从 layout 继承，只加 `<a:buChar>`/`<a:buAutoNum>`/`<a:buNone>` 覆盖；首尾有空格的文字要 `xml:space="preserve"`。

## 四、PDF

- 合并/拆分/旋转/加水印/加密：pypdf（`PdfWriter`/`PdfReader`）；抽文字与表格：pdfplumber（`extract_text()`/`extract_tables()`）；造 PDF：reportlab（canvas 或 Platypus）。
- **reportlab 不要用 Unicode 上下标字符**（₀₁₂、⁰¹² 会渲染成黑方块），用 `<sub>`/`<super>` 标记；canvas 画的文字手动调字号和位置。
- 命令行：`pdftotext -layout` 保版式抽字；`qpdf --empty --pages a.pdf b.pdf -- out.pdf` 合并；`qpdf in.pdf --pages . 1-5 -- p1-5.pdf` 拆页；`qpdf in.pdf out.pdf --rotate=+90:1` 旋转；`qpdf --password=xxx --decrypt in.pdf out.pdf` 解密。
- 扫描件 OCR：先 `pdf2image` 转图再 `pytesseract`，别直接抽字（抽出来是空的）。
- 抽图片：`pdfimages -j input.pdf prefix`。
- 填表单走表单流程（`FORMS.md`），不要直接把字画上去。
- 抽表格先抽一页核对列对齐，再批量；表格跨页要拼接去表头。
