import os, sys, time, queue, re, difflib
import numpy as np
import sounddevice as sd
import sherpa_onnx

BASE = r'C:\Users\Administrator\Doubao\asr'
MD = os.path.join(BASE, 'model', 'paraformer_small')
SR = 16000

def build():
    return sherpa_onnx.OfflineRecognizer.from_paraformer(
        paraformer=os.path.join(MD, 'model.int8.onnx'),
        tokens=os.path.join(MD, 'tokens.txt'),
        num_threads=2,
        sample_rate=SR,
        feature_dim=80,
        decoding_method='greedy_search',
        provider='cpu',
    )

def norm(s):
    return re.sub(r'[\s，。、：；！？,.:;!?\"\'“”（）()《》\-…—]', '', s)

def is_echo(text):
    sf = os.path.join(BASE, 'said.txt')
    try:
        said = [norm(l) for l in open(sf, encoding='utf-8').read().splitlines() if l.strip()]
    except Exception:
        said = []
    t = norm(text)
    if not t:
        return True
    for s in said:
        if not s:
            continue
        if t in s or s in t:
            return True
        if difflib.SequenceMatcher(None, t, s).ratio() >= 0.6:
            return True
    return False

def decode(rec, audio):
    s = rec.create_stream()
    s.accept_waveform(SR, audio.astype(np.float32))
    rec.decode_stream(s)
    return s.result.text.strip()

def main():
    timeout = float(sys.argv[1]) if len(sys.argv) > 1 else 25
    rec = build()
    q = queue.Queue()
    def cb(indata, frames, t, status):
        q.put(indata[:, 0].copy())

    deadline = time.time() + timeout
    spoken = False
    buf = []
    silence = 0.0
    noise = []
    voiced = 0
    peak = 0.0
    with sd.InputStream(samplerate=SR, channels=1, dtype='float32', blocksize=1600, device=8, callback=cb):
        while time.time() < deadline:
            try:
                chunk = q.get(timeout=0.25)
            except queue.Empty:
                continue
            rms = float(np.sqrt(np.mean(chunk ** 2)))
            if rms > peak: peak = rms
            if len(noise) < 12:
                noise.append(rms)
                th = 0.03
            else:
                th = max(0.03, float(np.median(noise)) * 4.0)
            if not spoken:
                if rms > th:
                    spoken = True
                    buf = [chunk]
                    silence = 0.0
                    voiced = 1
                continue
            buf.append(chunk)
            if rms < th:
                silence += 0.1
            else:
                silence = 0.0
                voiced += 1
            if silence >= 0.9:
                audio = np.concatenate(buf)
                text = decode(rec, audio) if voiced >= 5 else ''
                spoken = False
                buf = []
                silence = 0.0
                voiced = 0
                print('SEG voiced=%d dur=%.1f text=[%s] echo=%s' % (voiced, len(audio)/SR, text, is_echo(text) if text else '-'), flush=True)
                if text and not is_echo(text):
                    print('HEARD::' + text, flush=True)
                    return
    if spoken and len(buf) >= 5:
        audio = np.concatenate(buf)
        text = decode(rec, audio)
        if text and not is_echo(text):
            print('HEARD::' + text, flush=True)
            return
        print('SEG tail text=[%s]' % text, flush=True)
    print('SILENT peak=%.4f' % peak, flush=True)

if __name__ == '__main__':
    main()
