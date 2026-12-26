#!/usr/bin/env python3
"""仅本地参考MP4探测及音画无损合流；不下载、不全片解码、不覆盖文件。"""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ValueError(result.stderr.strip()[-2000:] or '媒体命令失败')
    return result.stdout


def tool(name):
    path = shutil.which(name)
    if not path:
        raise ValueError('缺少依赖：' + name)
    return path


def probe(value, expected=None, require_video=True):
    path = Path(value).expanduser().resolve(strict=True)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError('输入不是非空本地文件')
    data = json.loads(run([tool('ffprobe'), '-v', 'error', '-protocol_whitelist', 'file,pipe',
                           '-show_streams', '-show_format', '-of', 'json', str(path)]))
    if 'mp4' not in data.get('format', {}).get('format_name', '').split(','):
        raise ValueError('输入不是MP4/M4A容器')
    seconds = float(data.get('format', {}).get('duration', 0))
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('媒体时长无效')
    if expected is not None and (not math.isfinite(expected) or expected <= 0 or abs(seconds - expected) > 2):
        raise ValueError('页面时长无效或与文件时长不符（容差2秒）')
    streams = data.get('streams', [])
    video = next((s for s in streams if s.get('codec_type') == 'video'), None)
    audio = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    if require_video and (not video or int(video.get('width', 0)) <= 0 or int(video.get('height', 0)) <= 0):
        raise ValueError('缺少有效画面轨道')
    if video and audio and video.get('duration') is not None and audio.get('duration') is not None:
        vdur, adur = float(video['duration']), float(audio['duration'])
        if not all(math.isfinite(x) and x > 0 for x in (vdur, adur)) or abs(vdur - adur) > 1:
            raise ValueError('音画轨道时长无效或相差超过1秒')
    return {'path': str(path), 'bytes': path.stat().st_size, 'duration_seconds': seconds,
            'width': video.get('width') if video else None, 'height': video.get('height') if video else None,
            'has_audio': bool(audio), 'video': video, 'audio': audio}


def mux(video, audio, output, expected=None):
    v, a = probe(video, expected), probe(audio, require_video=False)
    if not a['has_audio'] or abs(v['duration_seconds'] - a['duration_seconds']) > 1:
        raise ValueError('缺少音轨或两个输入时长不匹配')
    target = Path(output).expanduser().absolute()
    if target.suffix.lower() != '.mp4' or not target.parent.is_dir() or os.path.lexists(target):
        raise ValueError('需使用不存在的MP4输出路径，且父目录必须存在')
    fd, name = tempfile.mkstemp(prefix='.remix-mux-', suffix='.mp4', dir=target.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        args = [tool('ffmpeg'), '-nostdin', '-v', 'error', '-y',
                '-protocol_whitelist', 'file,pipe', '-i', v['path'],
                '-protocol_whitelist', 'file,pipe', '-i', a['path'],
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy']
        if v['video'].get('codec_name') == 'hevc':
            args += ['-tag:v', 'hvc1']
        run(args + ['-movflags', '+faststart', str(temporary)])
        report = probe(temporary, expected)
        if not report['has_audio']:
            raise ValueError('合流输出缺少音轨')
        os.link(temporary, target)
        report['path'] = str(target.resolve())
        return report
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('probe', help='仅检查元数据；有音轨/无音轨如实返回')
    p.add_argument('--file', required=True)
    m = sub.add_parser('mux', help='仅对已确认同源的音画无损合流')
    m.add_argument('--video', required=True)
    m.add_argument('--audio', required=True)
    m.add_argument('--output', required=True)
    for command in (p, m):
        command.add_argument('--expected-duration', type=float)
    args = parser.parse_args()
    try:
        result = probe(args.file, args.expected_duration) if args.command == 'probe' else mux(args.video, args.audio, args.output, args.expected_duration)
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        raise SystemExit(1)
