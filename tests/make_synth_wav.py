#!/usr/bin/env python3
"""Generate a synthetic test WAV for Hum tracker.

Steady tones at the given frequencies, plus white noise. At --step-at seconds
every tone's frequency jumps by --step-pct percent, phase-continuously, which
imitates the Doppler shift of suddenly walking toward the source at

    v = c * step_pct / 100   (0.300 % at c = 334.3 m/s is about 1.0 m/s).

The app should read a shift of about 0 % before the step and +step_pct after it.

Example:
    python3 tests/make_synth_wav.py --out tests/out/synth.wav
"""
import argparse
import os
import wave

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='tests/out/synth.wav', help='output WAV path (default %(default)s)')
    ap.add_argument('--fs', type=int, default=48000, help='sample rate, Hz (default %(default)s)')
    ap.add_argument('--dur', type=float, default=40.0, help='length, s (default %(default)s)')
    ap.add_argument('--tones', default='148.41,239.96', help='comma-separated tone frequencies, Hz (default %(default)s)')
    ap.add_argument('--step-at', type=float, default=20.0, help='time of the frequency step, s (default %(default)s)')
    ap.add_argument('--step-pct', type=float, default=0.300, help='frequency step, percent (default %(default)s)')
    ap.add_argument('--tone-db', type=float, default=-30.0, help='peak level of each tone, dBFS (default %(default)s)')
    ap.add_argument('--noise-db', type=float, default=-50.0, help='RMS level of the white noise, dBFS (default %(default)s)')
    ap.add_argument('--seed', type=int, default=1, help='noise seed (default %(default)s)')
    a = ap.parse_args()

    n = int(round(a.dur * a.fs))
    t = np.arange(n) / a.fs
    rng = np.random.default_rng(a.seed)
    x = rng.standard_normal(n) * 10 ** (a.noise_db / 20)
    amp = 10 ** (a.tone_db / 20)
    factor = np.where(t < a.step_at, 1.0, 1.0 + a.step_pct / 100)
    for f in [float(v) for v in a.tones.split(',') if v.strip()]:
        # integrate the instantaneous frequency so the phase stays continuous at the step
        phase = 2 * np.pi * np.cumsum(f * factor) / a.fs
        x += amp * np.cos(phase)
    peak = np.max(np.abs(x))
    if peak >= 1:
        x *= 0.95 / peak
        print(f'warning: scaled down by {20*np.log10(0.95/peak):.1f} dB to avoid clipping')

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with wave.open(a.out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(a.fs)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    print(f'wrote {a.out}: {a.dur:.1f} s at {a.fs} Hz, tones {a.tones} Hz, '
          f'step {a.step_pct:+.3f} % at {a.step_at:.1f} s, tone {a.tone_db} dBFS, noise {a.noise_db} dBFS RMS')


if __name__ == '__main__':
    main()
