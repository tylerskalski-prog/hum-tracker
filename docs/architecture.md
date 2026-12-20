# Architecture

Hum tracker is one HTML file, `index.html`, with inline CSS and one inline script. There is no build step, no framework and no external library. (v2 has none; v3 adds Three.js for the 3D view, see the end of this document.) Everything below refers to identifiers in that script, as of v2.

## Module map

| Area | Identifiers | Role |
|---|---|---|
| Settings | `DEF`, `SET`, `bindSet`, `saveSet`, `cSound` | Defaults; values stored in localStorage key `humSet`; migration to `v: 2` caps the GPS gate at 10 m; speed of sound from temperature |
| State | `S` | All runtime state: audio, rings, spectrum, candidates, trackers, fixes, log, observations, rumble, A/B, pause bookkeeping, map view |
| Clock | `clock()` | Audio-sample clock `nSamp / fs` once audio runs, else `performance.now() / 1000` |
| FFT | `makeFFT(N)`, `fft` (N = 32 768), `fftN(N)` cache, `zfft` (2048) | In-place iterative radix-2 complex FFT on Float64Arrays, with precomputed bit reversal and twiddles |
| Filters | `lpCoef(fc, fs, Q)` | RBJ biquad low-pass coefficients `[b0, b1, b2, a1, a2]`, run in transposed direct form II |
| Fine tracker | `class Tracker`: `push`, `estimate`, `retune`, `setStep` | Per-tone complex demodulator, 6th-order 3 Hz low-pass, decimation to about 25 Hz, 16 s baseband ring, 2 s Blackman-Harris zoom FFT |
| Audio capture | `startAudio`, `onAudio`, `rebuild` | `getUserMedia` with processing off; an AudioWorklet built from an inline Blob posts 2048-sample blocks; falls back to a ScriptProcessor (4096). Feeds the coarse ring, the trackers and the 60 s raw ring |
| Coarse spectrum | `coarse`, `snrAt` | Hann FFT of the last 32 768 samples; dB spectrum and ±10 Hz median floor; peak candidates; rumble band levels |
| Motion | `lonlatToXY`, `onFix`, `motionAt`, `onOrient` | GPS to local metres; stale-fix rejection; speed and heading at a time t; compass |
| Localization | `resetGrid(s)`, `addObs`, `bestOf` | χ² grid per tone; best cell, K inflation, uncertainty box, heading spread, validity |
| Main loop | `tick`, `onResume` | Runs every 0.5 s of audio: pause detection, coarse spectrum, motion, tracker estimates, gating, calibration, rumble history, A/B, logging, redraw |
| Rendering | `draw`, `fitView`, `drawSpec`, `shiftRGB` | Canvas map (grid, agreement heatmap, rays, track, dots, rumble points, position, best pin, north arrow, scale) and canvas spectrum (40–620 Hz) |
| Tone UI | `addTone`, `QUICK`, `renderTones`, `ui`, `compassWord` | Tone cards, quick-add presets, header chips, status banner, session summary, debug object |
| Rumble UI | `rumUI`, `mark`, `TOB`, `pavg` | Meter, third-octave bars, A/B values and verdict, map-mode toggle |
| Listen | `CL`, `decimate`, `clipPeaks`, `setClip`, `fillWhat`, `render`, `fade`, `ensureOut`, play and WAV handlers | Clip from the mic ring or a decoded file; band extraction and SSB shift by FFT; playback; 16-bit WAV export |
| Session control | `start`, `stop`, `startCal`, visibility handler | Permissions, watchers, wake lock, calibration, resume |
| Export | `csv`, CSV and JSON handlers | File download and clipboard |
| Boot | last lines | `?tones=` presets, first render |

## Data flow

```mermaid
flowchart LR
  mic["Microphone<br/>getUserMedia"] --> cap["AudioWorklet 'cap'<br/>(ScriptProcessor fallback)"]
  cap -->|2048-sample blocks| onAudio["onAudio"]
  onAudio --> ring["Coarse ring<br/>65 536 samples"]
  onAudio --> trk["Tracker.push<br/>per tone"]
  onAudio --> raw["Raw ring<br/>60 s"]
  onAudio -->|every fs/2 samples| tick["tick"]
  tick --> coarse["coarse<br/>32k Hann FFT"]
  coarse --> cands["Steady peaks"]
  coarse --> rum["Rumble meter<br/>30–130 Hz + 1/3 oct"]
  tick --> est["Tracker.estimate<br/>2 s zoom FFT"]
  gps["watchPosition"] --> onFix["onFix<br/>stale-fix filter"] --> fixes[("fixes")]
  orient["deviceorientation"] --> compass["compass"]
  fixes --> motion["motionAt(t_c)"]
  compass --> motion
  tick --> motion
  est --> gate{"gates: ref, v, acc, SNR"}
  motion --> gate
  gate -->|pass| addObs["addObs<br/>χ² grid"] --> best["bestOf"]
  rum --> ab["A/B marks"]
  rum --> rumPts[("rumble points")]
  tick --> log[("log rows")]
  best --> ui["draw / ui"]
  cands --> ui
  rumPts --> ui
  raw --> listen["Listen: setClip → decimate → clipPeaks → render"]
  file["Open a recording<br/>decodeAudioData"] --> listen
  listen --> play["Play / Save WAV"]
  log --> csv["Export CSV"]
  log --> json["Copy JSON"]
```

## Clocks and timing

| Clock | Definition | Used for |
|---|---|---|
| Audio clock | `clock() = nSamp / fs`, advancing only when audio blocks arrive | Every timestamp in the app: ticks, fixes, readings, log rows |
| Wall clock | `performance.now()` and `Date` | Pause detection (gaps between ticks over 2.5 s) and the CSV `time` column (ISO 8601, UTC) |
| GPS fix time | `position.timestamp` | Stale-fix rejection only |

- **Tick:** every fs/2 samples (0.5 s of audio).
- **Reading time:** each tracker estimate covers the last 2 s of baseband, delayed about 0.2 s by the 3 Hz low-pass (`TDELAY`). Its time is t_c = now − 1.0 − 0.2 s, and motion is looked up at t_c, so pitch and motion line up.
- **Fix time:** fixes are stamped with the audio clock when the browser delivers them. Delivery latency isn't corrected.
- **Segments:** `S.seg` increments on each resume. Fixes carry their segment, and `motionAt` only uses the current one, because the audio clock barely moves during a pause and fixes from either side would otherwise appear simultaneous.
- **Log row timing:** in each row, `lat` and `lon` are the latest fix at tick time, while `x_m`, `y_m`, `speed_ms` and `heading_deg` come from `motionAt(t_c)`, 1.2 s earlier. Use `x_m`/`y_m` with the tone columns.

## Data formats

### CSV (Export CSV)

One row per tick (0.5 s), written in this exact column order:

```
t_s, time, lat, lon, x_m, y_m, gps_acc_m, speed_ms, heading_deg, compass_deg,
rumble_30_130_db, b25_db, b31.5_db, b40_db, b50_db, b63_db, b80_db, b100_db, b125_db, b160_db, b200_db,
then for each tracked tone i = 0, 1, …:
t{i}_f_hz, t{i}_ref_hz, t{i}_shift_pct, t{i}_closing_ms, t{i}_level_db, t{i}_snr_db
```

| Column | Unit and meaning |
|---|---|
| `t_s` | Audio clock, s |
| `time` | Wall clock, ISO 8601 UTC |
| `lat`, `lon` | Latest fix, degrees |
| `x_m`, `y_m` | Position at t_c, metres east and north of the first fix |
| `gps_acc_m` | Mean reported accuracy of the fixes used, m |
| `speed_ms`, `heading_deg` | Speed and course at t_c; heading is blank below 0.05 m/s |
| `compass_deg` | Latest compass heading, if any |
| `rumble_30_130_db`, `bNN_db` | Mean-square band levels, dB re full scale |
| `t{i}_f_hz`, `t{i}_ref_hz` | Estimated and reference frequency |
| `t{i}_shift_pct` | 100·(f − ref)/ref |
| `t{i}_closing_ms` | c·shift/100, m/s, positive means approaching |
| `t{i}_level_db` | Tone peak amplitude, dBFS |
| `t{i}_snr_db` | Height above the coarse noise floor, dB |

The tone columns follow the order of tracked tones at export. Cells are blank when there is no value. The log keeps the last 20 000 rows, about 2.8 h.

### JSON (Copy JSON)

```json
{
  "settings": {"temp": 5, "min": 0.35, "acc": 10, "sig": 0.15, "R": 80, "fb": 0, "comp": false, "v": 2},
  "origin": {"lat": 0, "lon": 0},
  "tones": [{"f": 148.41, "ref": 148.41}],
  "fixes": [{"t": 0, "seg": 0, "ts": 0, "x": 0, "y": 0, "acc": 5, "speed": null, "heading": null, "lat": 0, "lon": 0}],
  "obs": [{"t": 0, "x": 0, "y": 0, "hx": 0, "hy": 1, "v": 1.0, "tone": 0, "shiftPct": 0.1, "vr": 0.33}],
  "rumble": {"A": -63.1, "B": -70.4, "points": [{"x": 0, "y": 0, "L": -64.2}]},
  "log": [{"t": 0, "wall": "…", "lat": 0, "lon": 0, "x": 0, "y": 0, "acc": 5, "speed": 0, "heading": "", "compass": "",
           "rum": -64.2, "bands": [-80.1], "tones": [{"f": 148.41, "ref": 148.41, "shift": 0, "vr": 0, "level": -80, "snr": 20}]}]
}
```

`log` holds the last 4000 rows (about 33 min). `hx`, `hy` is the heading unit vector (east, north). The values above are illustrations, not real data.

### Debug contract

URL parameters:

- `?tones=f1,f2,…` adds trackers with those frequencies as references (20 < f < 2000 Hz).
- `?debug=1` publishes `window.__hum` on every UI update:

```
{ started, audioTime, sampleRate, rum: {L, bands[10]}, A, B, seg, pauses,
  clip: {fs, n, gainDb, label} | null, clipPeaks: [{f, ex}],
  tones: [{f0ref, f, shiftPct, levelDb, snrDb}], obs: [...],
  best: {"0": {x, y, n, spreadDeg, unc, ok} | null, ...},
  pos: {x, y, acc, speed, heading} | null, cands: [f, ...] }
```

The test harness in `tests/` relies on `audioTime`, `tones`, `obs`, `best`, `pos` and `rum`.

## Performance budget

Rough operation counts, not profiled on a phone (**not verified**):

| Work | Rate | Cost |
|---|---|---|
| Tracker push | Every sample, per tone | About 40 flops: 6 biquad sections over I/Q plus the rotation. 5 tones at 48 kHz ≈ 10 Mflop/s |
| Coarse FFT | 2 per s | 32 768 points: ≈ 245 k butterflies ≈ 2.5 Mflop each, plus about 850 small median sorts |
| Zoom FFT | 2 per s per tone | 2048 points, negligible |
| Grid update | Per observation per tone | 25 921 cells × ~15 flops ≈ 0.4 Mflop |
| `bestOf` | Several times per tick per tone (map, UI, debug) | 2 passes over 25 921 cells each |
| Listen render | On demand | FFTs of 2¹⁷ and 2²⁰ points (30 s at about 3 kHz, then 8×) |

Memory:

| Buffer | Size |
|---|---|
| Coarse ring | 65 536 × 4 B |
| Raw ring | 60 s × fs × 4 B = 11.5 MB at 48 kHz |
| Grid per tone | 161² × 8 B ≈ 207 kB |
| Opened file (up to 180 s) | ≈ 35 MB at 48 kHz |
| Listen working set | ≈ 30 MB at peak: 2²⁰-point real and imaginary Float64 arrays plus FFT tables |

## Platform constraints

- **Secure context.** `getUserMedia` and Geolocation need https; `localhost` also counts. `start()` refuses to run otherwise.
- **Permissions.** Microphone and location are asked for on Start. On iOS, `DeviceOrientationEvent.requestPermission()` is called from the Start tap so the compass works.
- **Screen wake lock.** Requested on Start and again on every return to the page. Support depends on the browser version (**not verified** per device).
- **Background suspension.** The mic stops when the page is hidden or the screen locks. This is handled as a pause (see the [design paper](design.md), section 8). The app can't record in the background.
- **Audio processing.** The constraints turn off echo cancellation, noise suppression and automatic gain control. Whether each browser fully honours them is **not verified**.
- **iPhone playback while recording.** With the mic active, Safari may route playback to the earpiece at low volume. The UI advises pressing Stop before playing. This is **not verified** on every iOS version.
- **Sample rate.** Any rate works. Trackers are rebuilt for the actual rate after audio starts. Listen output runs at 8·fs/round(fs/3000): 24 kHz from 48 kHz, 23.52 kHz from 44.1 kHz.
- **File decoding.** It uses the browser's `decodeAudioData`, so the formats depend on the browser. AAC in `.m4a` and `.mov` decoded in Chrome (see the [validation report](validation.md), v2 checks). Safari is expected to work but is **not verified**.

## Error handling

| Condition | Behaviour |
|---|---|
| Not https | Toast; Start refused |
| Mic blocked or missing | Toast with the browser's message; stays stopped |
| Location blocked | Toast; tones and rumble still work, with no map or Doppler readings |
| Location timeouts | Ignored silently |
| AudioWorklet unavailable | Falls back to a ScriptProcessor |
| Calibrate with no tones | Toast; refused |
| Calibration fails | Toast "Couldn't calibrate…", reference unchanged |
| Page resumed | New segment, buffers reset, toast; counted in the session summary |
| Listen errors | Bad frequency, too little audio after the start time, or a file that won't decode: a specific toast or message |
| localStorage unavailable | Settings work for the session only |
| Clipboard blocked | Toast suggesting Export CSV |

## Extension points

- **New band in the rumble meter.** Add the centre frequency to `TOB`. Bars, CSV columns and the JSON follow automatically. For a new headline band, change the `ms(30, 130)` call in `coarse()` and the labels.
- **New per-tone quantity.** Compute it in `tick()`, add it to the `row.tones` object and to the CSV header in `csv()`, and show it in `renderTones()` and `ui()`.
- **Different estimator.** Replace `Tracker.estimate()`. Keep its return shape `{f, df, level}` and update `TDELAY` if the filter delay changes.
- **New map layer.** Add drawing to `draw()` between the existing layers. World coordinates go through `X()` and `Y()`.
- **New Listen source.** Add an option in `fillWhat()` and a branch in `render()` setting `lo`, `hi`, `tw` and `shift`.
- **Quick-add presets.** Edit the `QUICK` array of `[frequency, label]` pairs.

## 3D view and scene files (v3)

### Modules

| Module | Key names | Role |
|---|---|---|
| Scene state | `SC` {scene, img, al, pairs, picking} | Loaded scene, decoded map picture, alignment {th, dE, dN, n}, alignment pairs this session |
| Frames | `frameO()`, `anchorOff()`, `s2a(p)`, `a2s(x, y)` | Session origin (or the scene anchor before the first fix); scene frame ↔ app frame |
| Loading | `loadScene(obj, save)`, `scInfo()` | Validates `type: "hum-scene"`, decodes the image, restores the alignment for that scene name, updates the status text |
| Alignment | `gpsNow()`, `pickAt(x, y)` | Averages GPS over the last 6 s (accuracy ≤ 15 m), pairs it with the tapped point, solves (θ, d) |
| 2D underlay | in `draw()` | Draws the picture with a 2D affine `setTransform` from three corners, plus building outlines, labels and marks |
| 3D | `V3`, `toggle3D()`, `init3D()`, `buildStatic3D()`, `buildDyn3D()`, `frame3D()`, `update3D()`, `render3D()` | Lazy Three.js view, static and dynamic groups, labels, on-demand rendering |

### Data flow additions

```mermaid
flowchart LR
  F[Scene file JSON] -->|Import| L[loadScene]
  L --> LS[(localStorage humScene)]
  L --> SC[SC.scene + image]
  TAP[Tap on map] --> PK[pickAt]
  GPS[GPS fixes] --> GN[gpsNow] --> PK
  PK --> AL[(localStorage humAlign)]
  PK --> SC
  SC --> D2[2D draw underlay]
  SC --> ST[buildStatic3D]
  TICK[tick 0.5 s] --> DY[buildDyn3D] --> R3[render3D]
  ST --> R3
```

### Storage keys

| Key | Content |
|---|---|
| `humSet` | Settings (unchanged from v2) |
| `humScene` | The imported scene JSON, including the base64 picture (a few hundred KB) |
| `humAlign` | `{th, dE, dN, n, name}`. Ignored if `name` doesn't match the loaded scene |

### Debug additions (`?debug=1`)

`window.__hum.scene` = {loaded, name, aligned, th, dE, dN, picking}; `window.__hum.v3` = {on, ready, staticObjs, dynObjs}; `window.__hum.project(x, y)` returns the screen position of an app-frame point in the current view; `window.__hum.sceneToApp([x, y])` converts scene-frame points to the app frame.

### Cost

The static build happens once per scene or alignment change. The dynamic build per tick: up to a few thousand line vertices plus the agreement surface (81 × 81 vertices at the default 80 m radius). Rendering happens only on ticks and camera moves. The picture texture is uploaded once.

