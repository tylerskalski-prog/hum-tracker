# Tests

End-to-end tests that run the real app in headless Chrome, with a WAV file as the microphone and a simulated GPS position moving along a route. Nothing here needs a phone.

| File | What it does |
|---|---|
| `make_synth_wav.py` | Writes a synthetic WAV: steady tones (default 148.41 and 239.96 Hz) in white noise, with a phase-continuous +0.300 % frequency step at 20 s |
| `replay_walk.py` | Serves the app locally, feeds a WAV as the mic, steps `set_geolocation` along a route in step with the app's audio clock, logs `window.__hum` every 2 s and saves a JSON report |
| `routes/stationary.json` | One point: the phone never moves |
| `routes/example_l_walk.json` | Stand 6 s, walk 14 m south, stand 4 s, walk 35 m west at 0.85 m/s, then 26 m south |

Generated audio and results go in `tests/out/`, which is ignored by git along with every `*.wav`. Don't commit recordings.

## Requirements

- Python 3 with `numpy` and `playwright` (`pip install numpy playwright`)
- A Chrome or Chromium binary. Playwright's own (`python -m playwright install chromium`) works, or pass `--chrome /path/to/chrome`.

## Stationary synthetic check

```bash
python3 tests/make_synth_wav.py --out tests/out/synth.wav
python3 tests/replay_walk.py --wav tests/out/synth.wav --route tests/routes/stationary.json \
    --tones 148.41,239.96 --duration 42
```

Expected: both tones read 0.000 % (within ±0.005 %) before 20 s and +0.300 % from about 22 s on. The step takes about 2 s to settle, because each reading uses a 2 s window. With no movement there are no Doppler readings (`readings 0`). Chrome's fake microphone loops the file, so the shift drops back to 0 when it restarts at about 40 s.

The noise also checks the rumble meter. White noise at −50 dBFS RMS spread over 0–24 kHz puts −50 − 10·log10(24000/100) = −73.8 dB in the 100 Hz-wide 30–130 Hz band, and the meter should read about that.

## Walk replay

```bash
python3 tests/replay_walk.py --wav my_walk.wav --route my_route.json --tones 240 \
    --duration 80 --expect 240:-15,-35 --screenshot tests/out/end.png
```

- **The WAV:** 16-bit PCM mono. Convert a phone recording with `ffmpeg -i in.m4a -ac 1 -ar 48000 -c:a pcm_s16le out.wav`.
- **The route:** must match what you did in the recording, second by second. Write it in local metres (x east, y north) from any map. The `origin` can stay at lat 0, lon 0: the app works in metres from its first fix, so the absolute location doesn't matter.
- **`--expect FREQ:X,Y`:** gives the true source position in route metres. The script converts it to the app's frame (origin = first route point) and prints the distance error of the app's estimate.
- **`--tones`:** sets the reference pitches through `?tones=`, so no calibration step is needed. Use the tone's stationary frequency, measured from a still part of the recording.

## Comparing with an offline analysis

`tests/out/run.json` holds every Doppler reading the app made (`final.obs`: time, position, heading, speed, `shiftPct`, `vr`). To check the pitch measurement on its own, compute the same quantity offline from the WAV: a 2 s Blackman-Harris FFT per 0.5 s step, zero-padded, with parabolic peak interpolation around the tone, then (f − f_ref)/f_ref. Compare by time. The app stamps each reading at the centre of its 2 s window minus a 0.2 s filter delay, so readings line up with offline windows centred at the same time, and no extra offset was needed in testing. A median |app − offline| of a few hundredths of a percent is normal; see `docs/validation.md`.

## Notes

- The harness uses port 8780 by default (`--port`) and serves the repo root (`--app-dir`).
- `set_geolocation` gives no speed or heading, so replays exercise the app's position-regression path, not the "phone speed" path real phones use.
- The 404 in the console log is the missing favicon and can be ignored.
