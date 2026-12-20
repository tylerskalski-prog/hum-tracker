# Validation report

This report covers what has been tested, how it was tested, and what came out. Treat anything not listed here as tested as **not verified**.

Every test ran the real page in headless Chrome. A WAV file stood in for the microphone (`--use-fake-device-for-media-stream --use-file-for-fake-audio-capture`). Where position mattered, a simulated GPS position moved along a route, kept in step with the app's audio clock (`window.__hum.audioTime`). The method and the harness are described in the [developer manual](developer-manual.md) and [tests/README.md](../tests/README.md). In these tests Chrome ran the AudioContext at 44.1 kHz and resampled the 48 kHz WAVs.

**Scope.** Sections 1 and 2 report the maintainer's test runs on builds before v2. Their figures are the maintainer's, not re-derived here. Only the tests reported in this document validate the v2 features (motion changes, pause handling, rumble meter, Listen, rumble map). Section 4 lists what has been checked on v2 so far and what hasn't.

## Summary

| Test | Result |
|---|---|
| Stationary synthetic step (148.41 + 239.96 Hz, +0.300 % at 20 s) | ±0.001 % before the step, +0.299 % / +0.300 % after, settling in about 2 s |
| Recorded 81 s walk replay: pitch shift vs offline analysis | Median \|app − offline\| 0.011 % at 240 Hz (n = 95), 0.029 % at 148 Hz (n = 47), time lag 0 |
| Same replay: source position vs an offline multi-walk fit | Within 3.2 m for the stronger tone and 21 m for the weaker one, from a single walk |
| Stationary synthetic step, v2 build | Same as above (section 4) |
| Rumble meter scale on white noise, v2 build | Within 0.2 dB of the predicted level (section 4) |

## 1. Stationary synthetic test

**Input.** A synthetic WAV made by `tests/make_synth_wav.py` with its defaults:
- tones at 148.41 Hz and 239.96 Hz, each at −30 dBFS;
- white noise at −50 dBFS;
- a phase-continuous +0.300 % frequency step at 20 s.

The simulated phone did not move. The reference frequencies were passed in with `?tones=`.

**Result.** Before the step, both tones read 0.000 % within ±0.001 %. After it they read +0.299 % and +0.300 %. The change took about 2 s, which matches the 2 s estimation window.

**What it shows.** On clean tones the tracker's bias is around 0.001 %, about 0.003 m/s. Its response time matches the design.

## 2. Recorded walk replay

**Input.** An 81 s recording of a real walk near a steady source was replayed through the fake microphone. A simulated GPS track followed the walked route in local metres, in step with the audio. The reference frequencies were the stationary values measured offline.

**Pitch shift vs offline analysis.** The offline analysis applied the same measurement to the same audio.

| Tone | Readings compared | Median \|app − offline\| | Speed equivalent | Time lag |
|---|---|---|---|---|
| 240 Hz | 95 | 0.011 % | ≈ 0.04 m/s | 0 |
| 148 Hz | 47 | 0.029 % | ≈ 0.10 m/s | 0 |

The speed equivalents use c = 334.3 m/s (5 °C).

**Source position.** The reference point is an offline least-squares fit that combined several walks. It is not a surveyed location.

| Tone | App estimate vs reference |
|---|---|
| Stronger tone (240 Hz) | 3.2 m |
| Weaker tone (148 Hz) | 21 m |

The weaker tone gave fewer readings that passed the gates, and they were noisier, so its estimate rests on less data.

**Caveats.**
- The simulated GPS had no noise and reported no phone speed or heading. Real GPS error adds to the position error; see the error budget in the [design paper](design.md).
- One walk is a single trial. Repeatability across walks, phones and days is **not verified**.
- An early replay was run against a build that was still being edited and showed large errors. The numbers above come from re-running on the finished build.

## 3. Issues found during testing, and fixes

| Issue | How it showed up | Fix |
|---|---|---|
| First pitch estimator too noisy | The phase-difference (Kay) estimator used a 12 Hz band, which admits about 11 dB more noise than the 3 Hz path. On the recorded walk it read 0.2–0.7 % off | Replaced by the 3 Hz low-pass, 25 Hz decimation and 2 s zoom FFT |
| Tracker hopping to a stray line | When the wanted tone weakened, the 240 Hz tracker jumped to a spurious peak near 237.4 Hz | Each calibrated tone is locked to its reference. Estimates more than max(1.9 Hz, 0.8 % of the reference) away are discarded |
| Indoor GPS faked walking speed | In a real indoor session the phone reported 0.04 m/s, but position regression gave 1.55 m/s. With a tone tracked, this would have produced false readings | The phone's reported speed takes priority when enough fixes carry it, and fixes worse than 10 m are rejected |
| Stale cached position after a pause | After a pause the browser re-delivered an old fix, which looked like a 2.5 m jump | Fixes not newer than the last accepted one are dropped. Motion uses only fixes from the current segment |
| Calibrate with no tones reported success | "Calibrated" appeared when nothing was tracked | Calibrate is refused until a tone is tracked, and it reports how many tones it actually set ("Calibrated n of N") |
| Empty "GPS:" message | Location timeouts showed a message with no text | Timeouts are ignored |

## 4. v2 checks

**Maintainer checks on the v2 build.** All ran in headless Chrome with recorded phone audio used as the microphone, and the sample rate resampled to 44.1 kHz.

| Check | Input | Result |
|---|---|---|
| Rumble meter vs offline analysis | 20.7 s indoor recording with broadband low-frequency rumble | Live 30–130 Hz level −62.9 to −65.2 dB; offline (Welch, whole file) −63.6 dB |
| Third-octave bands | Same | 25–63 Hz bands within 1–2 dB of offline; 80–100 Hz bands 3–4 dB lower live (0.7 s window against whole-file average) |
| A/B on unchanged audio | Same file, looped | A −64.9 dB, B −62.4 dB: the verdict was "no real change". Natural 10 s variation is 2–3 dB, which is why the "no change" band is ±3 dB |
| Listen, rumble at true pitch | Last 30 s from the mic | 90 % of output power in 39–110 Hz; peak −3.1 dBFS |
| Listen, rumble raised | Same | 90 % of power in 369–440 Hz (+330 Hz shift) |
| Listen, tone at true pitch | 148.3 Hz line found in a 31.6 s phone video (walking) | Output peak at 148.22 Hz; 90 % of power in 147.9–148.9 Hz (Doppler wobble kept) |
| Listen, tone raised | Same | Output peak at 440.00 Hz; 90 % of power in 439.6–440.7 Hz |
| Opening recordings | AAC `.m4a` voice memo and `.mov` phone video | Both decoded in Chrome. The video's 148.31 Hz and 239.99 Hz lines were listed automatically |
| Recorded-walk replay on v2 motion code | 81 s walk, route stepped through simulated GPS (no reported speed, so the regression path) | Median \|app − offline\| shift 0.015 % at 240 Hz (n = 92) and 0.027 % at 148 Hz (n = 50). Source estimates within 2.7 m (240 Hz) and 12.8 m (148 Hz, a single walk) of the offline multi-walk fit |
| Calibrate guard | No tones tracked | "Track a tone first…" shown; nothing claimed |

**Harness self-check on the v2 build**, done while writing these docs with `tests/replay_walk.py`, the stationary route, and the default synthetic WAV:
- **Before the step:** the largest |shift| was 0.003 % over 16 readings.
- **After the step:** the mean was +0.300 % over 16 readings, ranging from +0.2997 % to +0.3003 %. Frequencies read 148.855 Hz and 240.68 Hz.
- **Settling:** the reading at 20.9 s showed +0.04 %, and the full +0.300 % was reached by 23.0 s, about 2 s.
- **Stationary behaviour:** there were no Doppler observations, which is correct for a phone that doesn't move.
- **Rumble meter scale:** the WAV's white noise, at −50 dBFS RMS spread over 0–24 kHz, predicts −50 − 10·log10(24 000 / 100) = −73.8 dB in the 30–130 Hz band. Over 20 readings the measured median was −73.6 dB (range −75.1 to −72.2 dB). That confirms the meter's scaling to within 0.2 dB.
- **Other:** the sample rate was 44 100 Hz. The only console error was a missing favicon (404).

**Not verified yet:**
- [x] Recorded-walk replay on the v2 motion code (position-regression path), see the table above
- [ ] Phone-reported speed and heading path, on a real phone outdoors
- [ ] Pause and resume on a real phone: the notice, the new segment, and no stale jump
- [ ] Rumble A/B with a real source switched on and off
- [ ] Rumble map on a walk
- [x] Listen: rendering and WAV export (tone moved to 440 Hz; rumble shifted +330 Hz), checked on the exported files. Audible playback on a phone is not verified
- [ ] Listen: opening phone voice memos and videos in **Safari** (Chrome verified: .m4a and .mov)
- [ ] Screen wake lock
- [ ] iOS earpiece/speaker audio routing during playback
- [ ] Whether phones honour the microphone constraints (echo cancellation, noise suppression and auto-gain off)

## 5. 3D view and scene files (v3)

All checks ran in headless Chrome (software WebGL) at phone sizes (390–400 px wide), with a real traced scene file. The scene file isn't in this repository. Simulated GPS fed 4 fixes per second with ±4 m reported accuracy and about 1 cm of jitter.

| Check | Method | Result |
|---|---|---|
| Import | Real scene file through the file picker | 13 buildings and 2 marks loaded; picture drawn under the 2D map and as the 3D ground |
| 3D load | Toggle 3D; the CDN URLs were served from local copies of three@0.128.0 | Engine loaded once; 20 static objects; no page errors |
| Two-point alignment, 3D taps | GPS = scene point rotated +10° and shifted 5 m east; real taps at two scene points 24.8 m apart | 9.999–10.000°, 5.000 m east, 0.000 m north; 0.011 m residual at both points |
| Two-point alignment, 2D taps | Same | 10.056°, 5.181 m east, −0.068 m north; 0.18–0.21 m residual. The difference is tap rounding to whole pixels, about 0.25 m per pixel at that zoom |
| One-point alignment | First tap only | Shift only, matching the expected (3.10, 1.76) m within 0.15 m |
| Reload | Reload the page after aligning | Scene and alignment restored, identical to 1e-9 |
| Reset / Remove | Buttons | Reset clears the alignment and its storage key. Remove clears the scene, the alignment and both storage keys |
| 2D ↔ 3D toggling | Three round trips | Correct canvas on top every time; taps reach the visible view |
| Align from far down the page | Scrolled to the Scene section, pressed Align | Map scrolled to just under the header; instruction shown on the map banner |
| Offline | CDN requests aborted | "Couldn't load the 3D engine…" message; 2D unaffected; a later press retries |
| Tone mode in 3D | Synthetic 239.96 Hz tone, Doppler-shifted for a scripted 20 × 15 m loop at 1 m/s around a known source | 138 readings, 0 pauses, best fit 0.7 m from the true source (1 m grid); surface, rays and best-fit pin drawn |

**Bugs found and fixed during these checks:**
- The `hidden` attribute didn't hide the map canvases, because author CSS set `display: block`. In 2D an invisible 3D canvas sat on top and took the taps, and the 3D picture stayed on screen after switching back to 2D. Fixed with a global `[hidden]{display:none!important}`.
- Pressing Align from the bottom of the page left the map off-screen, so the tap missed. The map is now scrolled to just below the sticky header, and the instruction appears on the map itself.
- 3D labels overlapped. They are now pushed apart on screen, the nearest first.

**Not verified yet:**
- [ ] Real phones: WebGL performance with the map texture, pinch and orbit gestures, and the iOS file picker for `.json`
- [ ] Alignment with real GPS outdoors. Expected rotation error is about atan(√2·σ/baseline): ±11° at 30 m with σ = 4 m
- [ ] Storage limits: the scene with its picture is about 340 KB, inside the usual 5 MB `localStorage` quota, but not tested on Safari private browsing
