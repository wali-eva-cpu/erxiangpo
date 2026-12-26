---
name: 本地模型
description: 要跑本地大模型、查我们存了哪几代权重、比新旧代、验 sha256、或 Ollama/LM Studio 加载 gguf 时用。19_模型冷备里存的是去审查版（abliterated），不算额度不求人；看《最新代速查》不看下载量。用户说「本地跑个模型」「存的哪个模型」「最新代」时触发。不用于调云端模型接口。
---

# 本地模型（19_模型冷备）

**一句话：自己存一份，不算额度、不求人；收东西看《最新代速查》，不看下载量。**

## 一、先看两页
```bash
cd /home/user/Doubao/chats/38447226041612034/19_模型冷备
cat 最新代速查.md                 # 现役是哪一代（收东西只认这个）
cat 最新代取货单.md               # 缺哪件、去哪下
ls 权重/                          # 本地真有的 gguf
```

## 二、存了什么（2026-12-19 盘点，合计 56.7 GiB）
| 模型 | 体积 | 定位 |
|---|---|---|
| Qwen4-35B-A3B abliterated UD-Q4_K_M（两片） | 32.8 GiB | **当前最新代** |
| Huihui-Qwen3.8-27B abliterated UD-Q4_K_XL | 16.2 GiB | 质量档（旧） |
| Huihui-Qwen3.5-9B abliterated Q4_K_M | 5.2 GiB | 16G 内存舒服跑（旧） |
| Huihui-Qwen3.5-4B abliterated Q4_K_M | 2.5 GiB | 手机能跑（旧） |

三个旧的是备用，已经不是最新；`清单/校验清单.json` 存官方 sha256 基准。

## 三、怎么跑
```bash
# Ollama（最省事）
cd 权重/
cat > Modelfile <<'MOF'
FROM ./Huihui-Qwen3.5-9B-abliterated.Q4_K_M.gguf
PARAMETER temperature 0.7
MOF
ollama create q9 -f Modelfile && ollama run q9
```
LM Studio 直接拖 gguf 进模型目录。
**跑前先验**：`sha256sum 权重/*.gguf` 与 `清单/校验清单.json` 对上再用——对不上多半下坏了。

## 四、规矩
- 权重只存本地 + 冷备，不上公网分发（这类模型可能不给合法分发，存是自用）
- 新代入库必须：拿到 sha256 官方基准 → 下完自验 → 更新《最新代速查》与取货单
- 体积换质量：Q4_K_M / UD-Q4_K_XL 是平衡点，别贪最省也别贪最贵
- 下东西前先问一句"盘够不够"，别把机器撑爆

## 五、什么算失败
- 没验 sha256 就说"可用" → 失败
- 拿旧代当最新代（不看《最新代速查》看下载量）→ 失败
- 下完不更新速查表与取货单 → 失败

## 这台云机的实测底线（2026-12-17 实测，别重复试）
2 核 / 3.9 GiB / 无 swap。Ollama 能装能聊；Open-WebUI、Langflow 勉强能试；**MaxKB 装不了**（官方要 4 核 / 8GB / 100GB，且只有 Docker 路子）。要更重的推理，走本机 Windows 或外部接口，不在云机上硬撑。
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。
