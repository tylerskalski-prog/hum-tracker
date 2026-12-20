#!/usr/bin/env python3
"""End-to-end replay test for Hum tracker in headless Chrome.

Feeds a WAV file to the app as a fake microphone and moves a simulated GPS
position along a route, in step with the app's own audio clock
(window.__hum.audioTime). Logs the app's state every 2 s and saves the
final readings, source estimates and console errors to a JSON file.

Route file (JSON), positions in local metres (x east, y north):
    {
      "origin": {"lat": 0.0, "lon": 0.0},
      "accuracy_m": 5,
      "points": [{"t": 0, "x": 0, "y": 0}, {"t": 6, "x": 0, "y": 0}, {"t": 20, "x": 0, "y": -14}]
    }
Position is linearly interpolated between points and held after the last.
The origin can be anywhere; lat 0, lon 0 is a neutral choice for tests.

Requirements: Python 3, numpy, playwright (pip install playwright) and a
Chrome or Chromium binary (pass it with --chrome if it isn't found).

Examples:
    # stationary synthetic check (see make_synth_wav.py)
    python3 tests/replay_walk.py --wav tests/out/synth.wav --route tests/routes/stationary.json \
        --tones 148.41,239.96 --duration 42
    # walk replay with an expected source position, in route metres
    python3 tests/replay_walk.py --wav walk.wav --route tests/routes/example_l_walk.json \
        --tones 240 --duration 80 --expect 240:-15,-35
"""
import argparse
import asyncio
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from playwright.async_api import async_playwright


def load_route(path):
    r = json.load(open(path))
    pts = sorted(r['points'], key=lambda p: p['t'])
    T = np.array([p['t'] for p in pts], float)
    X = np.array([p['x'] for p in pts], float)
    Y = np.array([p['y'] for p in pts], float)
    o = r.get('origin', {'lat': 0.0, 'lon': 0.0})
    acc = float(r.get('accuracy_m', 5))

    def at(t):
        return float(np.interp(t, T, X)), float(np.interp(t, T, Y))

    def latlon(x, y):
        # inverse of the app's own conversion (equirectangular around the first fix)
        return (o['lat'] + y / 110540.0, o['lon'] + x / (111320.0 * math.cos(math.radians(o['lat']))))

    return at, latlon, acc, pts[0]


async def run(a):
    at, latlon, acc, p0 = load_route(a.route)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '--directory', a.app_dir],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    errors, log = [], []
    try:
        async with async_playwright() as p:
            args = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
                    f'--use-file-for-fake-audio-capture={os.path.abspath(a.wav)}',
                    '--autoplay-policy=no-user-gesture-required']
            b = await p.chromium.launch(executable_path=a.chrome or None, args=args)
            la, lo = latlon(p0['x'], p0['y'])
            ctx = await b.new_context(viewport={'width': 400, 'height': 860}, permissions=['microphone', 'geolocation'],
                                      geolocation={'latitude': la, 'longitude': lo, 'accuracy': acc})
            pg = await ctx.new_page()
            pg.on('console', lambda m: errors.append(f'console.{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
            pg.on('pageerror', lambda e: errors.append(f'PAGEERROR: {e}'))
            q = f'?debug=1' + (f'&tones={a.tones}' if a.tones else '')
            await pg.goto(f'http://localhost:{a.port}/index.html{q}')
            await pg.wait_for_timeout(1000)
            await pg.click('#start')
            t_click = time.time()
            last = -1
            while True:
                wall = time.time() - t_click
                st = await pg.evaluate('''() => { const h = window.__hum; if (!h) return null;
                    return {audioTime: h.audioTime, sampleRate: h.sampleRate, tones: h.tones, nobs: (h.obs||[]).length,
                            best: h.best, pos: h.pos, rum: h.rum, seg: h.seg, pauses: h.pauses} }''')
                t_audio = st['audioTime'] if st and isinstance(st.get('audioTime'), (int, float)) and st['audioTime'] > 0 else wall
                x, y = at(t_audio)
                la, lo = latlon(x, y)
                await ctx.set_geolocation({'latitude': la, 'longitude': lo, 'accuracy': acc})
                if wall - last >= 2:
                    last = wall
                    log.append({'wall': round(wall, 2), 'audioTime': t_audio, 'state': st})
                    tones = [(round(z.get('f') or 0, 3), round(z.get('shiftPct') or 0, 3), round(z.get('snrDb') or 0, 1))
                             for z in (st or {}).get('tones', [])]
                    rum = st and st.get('rum') and round(st['rum']['L'], 1)
                    print(f'audio {t_audio:5.1f} s  tones (f, shift %, SNR dB) {tones}  readings {st and st["nobs"]}  rumble {rum} dB',
                          flush=True)
                if wall >= a.duration:
                    break
                await asyncio.sleep(0.25)
            if a.screenshot:
                await pg.screenshot(path=a.screenshot, full_page=True)
            final = await pg.evaluate('() => window.__hum ? {obs: __hum.obs, best: __hum.best, tones: __hum.tones, '
                                      'sampleRate: __hum.sampleRate, rum: __hum.rum, seg: __hum.seg, pauses: __hum.pauses} : null')
            await b.close()
    finally:
        srv.terminate()

    # The app's origin is the first GPS fix, so shift route coordinates by the first route point.
    report = {'log': log, 'final': final, 'errors': errors}
    if a.expect and final and final.get('best'):
        tones = [float(v) for v in a.tones.split(',')] if a.tones else []
        for spec in a.expect:
            f, xy = spec.split(':')
            ex, ey = (float(v) for v in xy.split(','))
            ex, ey = ex - p0['x'], ey - p0['y']
            idx = min(range(len(tones)), key=lambda i: abs(tones[i] - float(f))) if tones else 0
            bst = final['best'].get(str(idx)) or final['best'].get(idx)
            if bst:
                err = math.hypot(bst['x'] - ex, bst['y'] - ey)
                print(f'tone {f} Hz: estimate ({bst["x"]:.1f}, {bst["y"]:.1f}) m vs expected ({ex:.1f}, {ey:.1f}) m '
                      f'in app coordinates -> error {err:.1f} m, n={bst["n"]}, spread={bst["spreadDeg"]:.0f} deg, ok={bst["ok"]}')
                report.setdefault('expect', []).append({'tone': f, 'estimate': bst, 'expected': [ex, ey], 'error_m': err})
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(report, open(a.out, 'w'))
    print(f'sample rate {final and final.get("sampleRate")} Hz; errors: {errors[:10]}; saved {a.out}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--wav', required=True, help='audio fed to the fake microphone (16-bit PCM WAV)')
    ap.add_argument('--route', required=True, help='route JSON file (see above)')
    ap.add_argument('--tones', default='', help='comma-separated reference frequencies passed as ?tones=')
    ap.add_argument('--duration', type=float, default=60, help='seconds to run after pressing Start (default %(default)s)')
    ap.add_argument('--expect', action='append', help='expected source as FREQ:X,Y in route metres; repeatable')
    ap.add_argument('--app-dir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'),
                    help='folder containing index.html (default: repo root)')
    ap.add_argument('--port', type=int, default=8780, help='local HTTP port (default %(default)s)')
    ap.add_argument('--chrome', default=None, help='path to a Chrome/Chromium binary (default: Playwright\'s)')
    ap.add_argument('--out', default='tests/out/run.json', help='result JSON (default %(default)s)')
    ap.add_argument('--screenshot', default=None, help='optional full-page screenshot path at the end')
    asyncio.run(run(ap.parse_args()))


if __name__ == '__main__':
    main()
