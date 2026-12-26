# 常驻听令 · 安装与细节

## 装依赖（Windows）
```
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple sherpa-onnx sounddevice numpy
```
Python：`C:\Users\Administrator\AppData\Local\Programs\Python\Python313\python.exe`

## 模型（阿里达摩院 Paraformer 中文，离线）
- 国内镜像：`https://hf-mirror.com/csukuangfj/sherpa-onnx-paraformer-zh-small-2024-03-09/resolve/main/`
- 文件：`model.int8.onnx`（约 78MB）、`tokens.txt`
- 存放：`C:\Users\Administrator\Doubao\asr\model\paraformer_small\`
- 下不全用 `curl.exe -sL -C - -o <文件> <URL>` 续传；下完核对字节数和 Content-Length 一致。
- GitHub 直连很慢，别走 GitHub。

## 麦克风
- 在 `sounddevice.query_devices()` 里挑输入设备。这台机上能听清的是 index 8「麦克风 (L7) DirectSound」；
  index 1 同名的 MME 也行但更闷；别的（ToDesk Virtual Audio、蓝牙耳机免提）打不开或没声。
- 换机器先量 3 秒底噪：中位数 ×2.6～4 当门槛（当前环境下取 0.03）。

## 断句参数（listen.py 顶部直接改）
- blocksize 1600 = 0.1 秒一块；`th = max(0.03, 底噪中位数×4)`
- 连续有声 ≥5 块（0.5 秒）才算一句；静音累计 ≥0.9 秒断句，送去识别
- 超时仍在说 → 把缓冲区也识别一次（tail）

## 回声过滤
- 回复会被（手机/电脑）朗读出来再被麦克风录进去 → 假“命令”。
- 做法：每回一句，把这句话追加到 `C:\Users\Administrator\Doubao\asr\said.txt`；listen.py 里相似度 ≥0.6 就当回声丢掉。

## 已知问题
- 静音时偶尔会蹦一句胡话（环境音）→ 门槛别调太低，<0.03 容易出。
- 房间里别人说话/视频声也会被当话认出来；听岔了就回一句确认。
- 云主机没有麦克风，只在本机跑。
- 模型是 14M 小号的升级版（paraformer-zh-small，非流式，说完后 0.5～1 秒出字）；要更好可以换 paraformer-zh（约 240MB）或讯飞。

## 常用命令
```
python <技能目录>\scripts\listen.py 30
```
输出：`HEARD::内容` 或 `SILENT peak=0.0123`（peak 是这一轮最大音量，用来排查麦克风有没有声）。
