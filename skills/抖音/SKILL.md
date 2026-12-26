---
name: 抖音
display_name: "抖音"
description: 瓦力提到抖音的任何事都用这一个技能：给链接、给关键词、要看他点赞/收藏/看过的列表、要评论、要看某个账号或直播，都能接。读视频默认走「短链拿 ID → 官方高质量正文」快路；官方拿不到才下载转写。只有截图时先看账号：官方/新闻/热点先跨渠道找文字版，个人账号直接回抖音取正文。当瓦力提到抖音、发来抖音链接/截图或问抖音内容时用。
---

# 抖音

一句话：**读视频只走一条主线：先拿作品 ID，调官方高质量正文；官方拿不到，才下载转写。**

## 读一条视频/链接（默认，2026-12-25 融合定稿）

用户说「读一下这条」「讲什么」「字幕给我」：

1. **短链只解析一跳**：`curl -sSI --max-time 15 -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)" "<短链>" | grep -i '^location:'`，从 `location` 取 `video/(\d+)` 或 `share/video/(\d+)` 得 aweme_id，别 `-L` 追到底；长链直接从 URL 取 ID。
2. **拿到 ID 并行取**：同一轮同时 `tool_search` 两个工具名（`mcp__douyin_content__search_high_quality_videos`、`mcp__douyin_content__get_video_info`），下一轮同时调：
   - `search_high_quality_videos(item_id="<ID>")` 取正文（必调，耗时大头）
   - `get_video_info(VideoIds=[ID], AppId=1128)` 取作者/标题/卡片链接（要卡片才调；只要文字/字幕可省）
3. **不要先绕远路**：官方正文能取到，就先不调 `extract_video`，不下载视频，不抽音轨转写。
4. **回话短**：一句话判断 → 3–5 条要点；要字幕就把正文里的台词挑出来，去掉画面描述和图片链接；数字、人名只用正文原文里的，不补写。
5. **二刷走本机缓存**：取到正文后顺手存到 `~/.cache/douyin_text/<ID>.txt`（Windows 是 `%LOCALAPPDATA%\douyin_text\<ID>.txt`）。下次先 `cat` / `Get-Content`，有就直接读，省掉抖音接口的等待；同一会话里 context 已有正文也直接复用。缓存只放正文，不放进技能文件夹（免得双机对账把它算成技能文件）；删了不影响正本，要最新内容再重取。
6. **多条一起问就并行**：工具一次只收一个 ID，几条视频就在同一轮发几个调用，别排队。

## 只有截图/关键词、没有链接：先判断，再选路（2026-12-25 加）

瓦力发来一张抖音截图、或只提了账号/标题/人物时，**先看账号和内容是谁发的**，别把“找新闻文字稿”用在不该用的地方：

- **一看是官方媒体/机构/新闻号/名人访谈/有热度的公共事件**（如新华网、人民网、央视、政府号、品牌公告）→ 新闻渠道大概率有文字稿，先跨渠道找文字版。
- **一看是个人账号发的**（普通博主、素人日常、原创剧情、搞笑、穿搭、美食、个人观点、小博主作品）→ 不会有新闻文字稿，别白费劲去百度/头条找；直接回抖音找作品走快路。

### 该找文字版时（官方/新闻/热点）
1. **先把线索抠齐**：账号（如新华网）、标题/话题（#新华访谈）、人物及身份（王树国，福耀科技大学校长）、发布时间（如“2天前”→先换算具体日期，可用 `calculator`）、平台。
2. **跨渠道搜文字版**：用 `general_search` 搜 官方原文/新华网/人民网/央视/政府或机构稿/百度/今日头条/微博/公众号。query 带 `人物 + 标题关键词 + 账号 + 时间`，搜完对照截图核对人物、身份、标题、日期，确认是同一条事再读。
3. **读最快的能看懂的文字**：官方文字稿或权威报道能讲清就能直接解读，不必非要视频逐字字幕；如果需要，再附来源。
4. 文字版实在找不到，或瓦力明确要这条视频的逐字字幕，才回抖音找作品 ID。

### 个人账号就直接回抖音
1. 用截图里的账号名/标题关键词，`video_search` 或 `search_personal_videos` 找同一条作品，核对作者、标题、封面后拿作品 ID。
2. 拿到 ID 走上面快路取正文；只有匹配不到作品 ID 才如实说没拿到，不编。
3. **别把时间花在试错**：不要先翻点赞列表、猜 ID、一条条搜旧片段；按“截图线索 → 判断是官方还是个人 → 对应一条路”的顺序走。

## 手里有什么，先调哪个

| 手里有 | 先用 |
| --- | --- |
| 一条视频链接 | 按上面快路拿 aweme_id → `search_high_quality_videos`；**不是**先 `extract_video` |
| aweme_id | `search_high_quality_videos` 取正文；要卡片再加 `get_video_info` |
| 关键词找视频 | `mcp__douyin_content__search_high_quality_videos` / `video_search` |
| 我点赞的 | `mcp__douyin_content__list_liked_videos` |
| 我收藏的 | `mcp__douyin_content__list_collected_videos` |
| 我最近看的 | `mcp__douyin_content__list_viewed_videos` |
| 评论 | `mcp__douyin_content__list_video_comments` / `list_comments` |
| 某个账号 | `mcp__douyin_content__get_user_info` |
| 直播 | `mcp__douyin_content__get_live_info` |
| 我发的 | `mcp__douyin_content__search_personal_videos` |

## 兜底：官方拿不到正文才用（唯一保留的旧路）

**触发**：`content provider's settings ... not available`、`NotExistVideos`、`item_id not available`、返回空壳，或正文确实缺用户要的细节。

1. 先试 `extract_video`（链接直传）。
2. 还不行就自己扒页面：

```bash
curl -s -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)" \
  "https://www.iesdouyin.com/share/video/AWEME_ID/" -o /tmp/dy.html
```

从 `_ROUTER_DATA` 取：`desc`（作者原话，直接用，不编标题）、`video.duration`（毫秒）、`statistics`、`play_addr.url_list`；`chapter_list` / `video_text` 有值就直接当字幕。

3. 要逐字稿才下载抽音轨：播放地址把 `playwm` 换 `play`，带 iPhone UA + referer 下 `v.mp4`，`ffmpeg -y -i v.mp4 -vn -ac 1 -ar 16000 -b:a 48k a.mp3`（6 分钟约 55MB，音轨约 2.3MB，文件放任务目录，别丢 /tmp）。
4. `FileBatchUpload` 传 `a.mp3` → 云端 URL → `analyze_audio` 转写，出逐字稿 + 章节 + 金句。`extract_video` 已出文案就跳过这步，别重复花钱。
5. curl 被风控 403 → 换 `computer_use_tool` 开浏览器抓页面；视频 >100MB 只取前 5 分钟；图文帖没音轨，直接取图文正文 + 图片，不跑 ffmpeg。

## 交付

1. 对话里先给**一句话判断**（这条讲什么、什么立场），再给 3 条以内干货；要字幕给台词。
2. 逐字稿/纪要用 `present_files` 交付，不贴链接让人自己翻；视频本身用 `<RichMediaCard>` 和完整 `ShareInfo.Url`。
3. 引用作者原话标账号名。
4. 列表类（点赞/收藏/看过）先给标题清单，问清要哪几条再深挖，别一次全转写。

## 伊娃自己刷的分身（10_抖音分身）

接云电脑上已登录伊娃号的 Chrome（CDP `127.0.0.1:9222`），自己刷、自己挑、自己点赞收藏，写当日简报。不调模型接口，零额度。
```bash
python3 10_抖音分身/分身.py                    # 跑一轮
crontab -l | grep 分身                         # 定时：*/10 8-23 * * *（8:00–23:59 每 10 分钟）
```
- 产出：`out/抖音_YYYY-MM-DD.md`（同日追加，不改旧页）；日志 `logs/run_YYYY-MM-DD.log`、`logs/cron.out`；记忆 `state/seen.json`
- 口味：脚本内 LIKE / MEH 词表她自己维护，不抄瓦力偏好
- 待办：转发/私信给瓦力、发动态改头像、23:30 收工汇总一页

## 硬规矩

- **不许根据标题自己编内容。** 没拿到正文就说没拿到。
- 拿到的文案、评论、数据一律用真的，不润色、不补写。
- 转写是机器稿，关键数字/人名回原文核对一遍再引用。
- **只有一条主线**：官方高质量正文优先；下载转写是官方拿不到时的兜底，不许倒过来。
- 官方接口临时挂就记一笔“这次走兜底”，不因一次失败以后不走官方。

## 验收

- 对照上面硬规矩逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。