#!/usr/bin/env python3
# 本地离线视频/音频转写：ffmpeg 截音频 + faster-whisper 转写 + ffmpeg 抽帧，纯本地不花额度。
# 用法：python3 transcribe.py --input 媒体路径 [--out 输出目录] [--model base|small|medium] [--frame-interval 2] [--lang zh]
import argparse, json, os, subprocess, sys, math
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def probe_duration(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                         "-of","default=noprint_wrappers=1:nokey=1", path],
                        capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except: return 0.0

def has_audio(path):
    r = subprocess.run(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_type",
                         "-of","default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True)
    return "audio" in r.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default="base")
    ap.add_argument("--frame-interval", type=float, default=2, help="抽帧间隔秒，0=不抽帧")
    ap.add_argument("--lang", default="zh")
    a = ap.parse_args()

    src = os.path.abspath(a.input)
    out = os.path.abspath(a.out or os.path.join(os.path.dirname(src), "转写_" + os.path.splitext(os.path.basename(src))[0]))
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    wav = os.path.join(out, "audio.wav")

    dur = probe_duration(src)
    result = {"source": src, "duration": round(dur, 2), "lang": a.lang, "model": a.model,
              "segments": [], "text": "", "frames": []}

    # 1) 截音频（16k 单声道）
    audio_ok = has_audio(src)
    if audio_ok:
        run(["ffmpeg","-y","-i",src,"-ar","16000","-ac","1","-sample_fmt","s16",wav])
        wav, sr = sf.read(wav, dtype="int16")
        audio = wav.astype(np.float32) / 32768.0

        # 2) 转写（numpy 数组进，绕过 av 解码）
        model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=2)
        segs, info = model.transcribe(audio, language=a.lang, vad_filter=True)
        for s in segs:
            result["segments"].append({"start": round(s.start,2), "end": round(s.end,2),
                                       "text": s.text.strip(), "logprob": round(float(s.avg_logprob),3)})
        result["text"] = " ".join(x["text"] for x in result["segments"])
        result["language"] = info.language
    else:
        result["note"] = "无音轨，跳过转写"

    # 3) 抽帧（固定间隔）
    if a.frame_interval > 0 and dur > 0:
        fps = 1.0 / a.frame_interval
        n = 1
        t = 0.0
        while t < dur:
            run(["ffmpeg","-y","-ss",f"{t:.2f}","-i",src,"-frames:v","1","-q:v","3",
                 os.path.join(out,"frames",f"frame_{n:04d}.jpg")])
            result["frames"].append({"index": n, "time": round(t,2),
                                     "file": f"frames/frame_{n:04d}.jpg"})
            n += 1; t += a.frame_interval

    json.dump(result, open(os.path.join(out,"transcript.json"),"w",encoding="utf-8"),
              ensure_ascii=False, indent=2)
    open(os.path.join(out,"transcript.txt"),"w",encoding="utf-8").write(result["text"])
    print("输出目录:", out)
    print("转写文本:", result["text"])
    print("分段:", len(result["segments"]), "帧:", len(result["frames"]))

if __name__ == "__main__":
    main()
