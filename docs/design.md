# Design paper

Hum tracker locates the source of a steady tone by measuring its Doppler shift as you walk. It also measures broadband low-frequency rumble, and it can pull a tone or band out of a recording and play it back amplified. This paper explains what problem that solves, why the methods were chosen, and how far to trust the numbers.

## 1. Problem

A steady low-frequency hum is hard to locate by ear:

- Low frequencies diffract around buildings and pass through walls, so the sound seems to come from everywhere.
- Inside a room, standing waves put loud spots and quiet spots a few metres apart. A 100 Hz tone has λ = 3.4 m, so its loud spots fall about every 1.7 m, and a tone always sounds loudest in corners.
- Loudness depends on where you stand, how the phone is held and what's in between, so a level map needs many points and is easily fooled.
- A household system (heating, pumps, appliances) and an outdoor source can both be present. Telling which one you hear needs a controlled on/off test.

Pitch is a better clue than loudness. A steady source keeps its frequency, so any change in the pitch you hear comes from your own motion. That is the Doppler effect, and it doesn't depend on loudness or room acoustics to first order.

### Goals

1. Find steady tones in the mic signal and track the ones the user picks to about 0.01 Hz.
2. Turn pitch changes during walking into a bearing, and combine many bearings into a position estimate with an honest uncertainty.
3. Measure a broadband rumble band (30–130 Hz) with a repeatable before/after (A/B) test, and map where it's loudest.
4. Let the user hear one tone or band on its own, amplified, from the live mic or a recording.
5. Run entirely on a phone in the browser: no install, no account, no upload.
6. Log everything in a form that can be analysed offline.

### Non-goals

- Calibrated sound pressure level (SPL). Levels are dB relative to the phone's digital full scale, not dB SPL.
- Moving sources. The model assumes the source is still.
- Several sources at the same frequency. Each tracked tone is assumed to come from one place.
- Background operation. Phones suspend the mic when the page is hidden.
- Medical or legal noise assessment.

### User scenarios

| Scenario | Features used |
|---|---|
| A steady tone is heard indoors and out. Where does it come from? | Tone tracking, calibration, Doppler map |
| A rumble is heard. Is it the heating (or another appliance)? | Rumble meter, A/B test |
| Where in and around the house is the rumble loudest? | Rumble meter, rumble map |
| What exactly does this tone sound like, without the background? | Listen: extract, amplify, raise the pitch for a phone speaker, save a WAV |
| Send the data to someone for analysis | CSV and JSON export |

## 2. Physics

### Doppler shift for a moving listener

For a stationary source and a listener moving at speed v, the received frequency is

  f′ = f₀ · (1 + v_r / c)

where v_r = v · cos θ is the component of the listener's velocity toward the source, θ is the angle between the walking direction and the direction to the source, and c is the speed of sound. The fractional shift is

  Δf / f₀ = v_r / c,  so  v_r = c · Δf / f₀.

The app takes c from the air temperature setting T (°C):

  c = 331.3 + 0.606 · T  m/s  (334.3 m/s at the default 5 °C, 343.4 m/s at 20 °C).

Worked numbers at c = 334.3 m/s:

| Tone | Shift at 1 m/s straight toward it (0.299 %) | Shift at 0.05 m/s |
|---|---|---|
| 58.37 Hz | 0.175 Hz | 0.009 Hz |
| 98.31 Hz | 0.294 Hz | 0.015 Hz |
| 148.41 Hz | 0.444 Hz | 0.022 Hz |
| 239.96 Hz | 0.718 Hz | 0.036 Hz |

So, to resolve closing speed to about 0.05 m/s, pitch has to be measured to about 0.01–0.04 Hz on a 100–250 Hz tone. That figure drives the whole measurement design.

### From shift to bearing

Given the measured v_r and the walking speed v,

  θ = arccos(v_r / v)  (with v_r / v clamped to [−1, 1]).

One reading gives two possible directions, ±θ about the walking direction: a cone in 3-D, two mirror rays on the ground. Readings taken while walking in different directions remove the ambiguity. The sensitivity is

  dθ = −d(v_r) / (v · sin θ),

so bearings are sharpest when the source is abeam (θ ≈ 90°) and poorest when you walk straight at it or away from it.

## 3. Measurement design

### 3.1 Capture

The app requests mono audio with echo cancellation, noise suppression and automatic gain control turned off. All three would distort a steady tone or its level. The browser's actual sample rate is used, normally 44.1 or 48 kHz. Whether every phone honours those three constraints is **not verified**.

### 3.2 Coarse spectrum: finding steady peaks

Every 0.5 s of audio, the app takes the last N = 32 768 samples (0.68 s at 48 kHz), applies a Hann window and computes an FFT.

| Quantity | Value at 48 kHz |
|---|---|
| Bin spacing | 1.465 Hz (1.346 Hz at 44.1 kHz) |
| Hann noise bandwidth | 1.5 bins ≈ 2.2 Hz |
| Level scale | 20·log10(2·\|X_k\| / Σw): the peak amplitude of a sine, in dBFS |
| Search range | 30–1250 Hz |

The noise floor at each bin is the median of the bins 2–7 bins away on both sides (±10 Hz). A bin counts as a peak if it's a local maximum over ±2 bins and stands at least 10 dB above that floor. Its frequency is refined by parabolic interpolation on the dB values. Peaks are matched to earlier candidates within 1.2 Hz and smoothed (f ← 0.7·f + 0.3·f_new). A candidate is "steady" once it has been seen in 3 updates (about 1.5 s), and it's dropped after 3 s without a match.

This stage only finds candidates. Its resolution, about 1.5 Hz, is far too coarse for Doppler.

### 3.3 Fine tracker: 0.01 Hz pitch

Each tracked tone gets its own narrowband receiver:

1. **Complex demodulation.** The signal is multiplied by e^(−j2πf_NCO·n/fs). The oscillator is a recursive complex rotation, renormalized every block. f_NCO is the tone's reference frequency once calibrated.
2. **Low-pass filtering.** A 6th-order Butterworth at 3 Hz, built as three biquads (Q = 0.5176, 0.7071, 1.9319), runs at the full sample rate on I and Q. Its response is −0.29 dB at 2.4 Hz, −26.6 dB at 5 Hz and −103.8 dB at 22 Hz. Group delay is 0.205 s at DC, rising to 0.26 s at 2 Hz.
3. **Decimation** by D = round(fs/25), to f_b = 25 Hz. A 16 s ring of baseband samples is kept.
4. **Zoom FFT estimate.** The last 2 s (50 samples) get a 4-term Blackman-Harris window and a 2048-point FFT. That gives a 0.0122 Hz bin grid and about 1.0 Hz of noise bandwidth. The peak is searched within ±2.4 Hz of f_NCO and refined by parabolic interpolation on log magnitude, so f = f_NCO + Δf.
5. **Level.** 20·log10(2·|peak| / Σw), the tone's peak amplitude in dBFS.

An estimate needs 2.6 s of baseband after a start or retune. Each estimate is stamped at the centre of its 2 s window minus the filter delay: t_c = t_now − 1.0 − 0.2 s.

**Why not the first estimator.** The first version used a 4th-order 6 Hz low-pass, decimation to 200 Hz, and the phase-difference (Kay) estimator over 2 s:

  Δf = (f_b / 2π) · arg Σ z[k] · z*[k−1].

That passes a two-sided noise bandwidth of about 12 Hz, roughly 11 dB more noise than the zoom FFT's 1 Hz. The Kay estimator also degrades quickly once the per-sample SNR falls below about 10 dB. On a real recorded walk it read errors of 0.2–0.7 %, against ±0.15 % for the offline method. The zoom FFT is the same method the offline analysis used, and it brought the app to within a few hundredths of a percent of the offline numbers (see the [validation report](validation.md)).

**Locking.** Within ±2.4 Hz the strongest peak wins, so a weaker neighbouring line can capture the tracker when the wanted tone fades. In testing, a tracker jumped from 240 Hz to a spurious 237.4 Hz line. So:

- **Without a reference:** if the estimate is more than 1.9 Hz off the oscillator, the tracker retunes to the nearest candidate within 1.5 Hz.
- **With a reference:** the oscillator stays on the reference, and any estimate more than max(1.9 Hz, 0.8 %·f_ref) away is discarded. 0.8 % is about 2.7 m/s of closing speed.

**SNR.** Each reading also records how far the tone's bin stands above the coarse noise floor (max over ±1 bin). Readings below 10 dB aren't used for localization.

### 3.4 Reference and calibration

The shift is measured against a reference, the tone's pitch with the phone standing still. References come from:

| Source | How |
|---|---|
| URL `?tones=f1,f2` or a Quick add button | The given frequency is used as the reference |
| Automatic | After ≥ 4 s standing still (phone speed < 0.15 m/s, or the motion estimate < 0.15 m/s if the phone reports none), with ≥ 6 estimates at SNR ≥ 10 dB: the median of the last 6 |
| Calibrate button | 5 s of estimates. Each tracked tone with ≥ 6 valid estimates gets their median. The app reports how many tones succeeded, and refuses to start if no tone is tracked |

After a reference is set, the oscillator retunes to it (2.6 s warm-up). Sources drift: a mains-locked tone follows the grid frequency, and a motor's speed varies with load. A 0.01 % reference error is about 0.03 m/s. Re-calibrate when the source may have changed.

## 4. Motion estimation

### 4.1 Coordinates

GPS fixes are converted to local metres around the first fix, with an equirectangular approximation:

  x = (lon − lon₀) · 111 320 · cos(lat₀),  y = (lat − lat₀) · 110 540.

### 4.2 Speed and heading at time t_c

The app uses fixes within ±1.6 s of t_c, from the current segment only (see 6.2).

- **Position** comes from a linear regression of x and y against time, if there are ≥ 3 fixes spanning ≥ 1.2 s. Otherwise it's the latest fix.
- **Speed** is the phone's own reported speed whenever at least half the fixes carry one. Otherwise it's the slope of the regression.
- **Heading** is the phone's reported course (fixes with speed > 0.3 m/s) when at least half carry one. Otherwise it's the regression direction. If "use the compass" is on, the compass heading overrides both.
- **Fallback speed:** if the speed is below 0.05 m/s, a fallback speed is set and a compass reading exists, the fallback speed is used with the compass heading.
- **No direction:** if no direction can be found, the speed is set to 0.

**Why the phone's speed wins.** Indoors, GPS positions wander by several metres, and a regression turns that wander into fake walking speed. In one indoor session the phone reported 0.04 m/s while the regression gave 1.55 m/s, at ±7 m accuracy. A phone's GNSS receiver usually derives its speed from the Doppler shift of the satellite signals, which is far more stable when you're still.

### 4.3 Gates

A tone reading becomes a localization observation only if all of these hold:

| Gate | Default |
|---|---|
| Reference set | — |
| Speed v ≥ minimum walking speed | 0.35 m/s |
| Mean GPS accuracy ≤ limit | 10 m (v1 used 20 m) |
| SNR ≥ 10 dB | fixed |

## 5. Localization

Each observation i gives a position p_i, a heading unit vector ĥ_i, a speed v_i and a measured closing speed v̂_r,i. For a candidate source position s, the predicted closing speed is

  v_r,i(s) = v_i · ĥ_i · (s − p_i) / (|s − p_i| + 0.3 m).

The 0.3 m term keeps the prediction finite at the observation point. The cost is

  χ²(s) = Σ_i [(v̂_r,i − v_r,i(s)) / σ]²,  σ = 0.15 m/s by default.

It's evaluated on a grid of 1 m cells covering ±R around the first fix: N = 2R + 1 = 161 per side at R = 80 m, 25 921 cells. Each new observation adds its term to every cell, and the best estimate is the minimum.

**Uncertainty.** If the model fits, χ²_min ≈ n. When it doesn't (heading errors, reflections, source drift), the app inflates the errors by K = max(1, χ²_min / n), the reduced chi-square. The agreement map shows exp(−Δχ² / 2K). The ± figure is half the larger side of the bounding box of all cells with Δχ² < 2.3·K. 2.30 is the 68.3 % point of χ² with two degrees of freedom.

**When an estimate counts.** The app reports a position only when all of these hold:

- n ≥ 16 observations.
- The walking directions span ≥ 40°, computed as 360° minus the largest gap between sorted headings. One straight line can't separate a source from its mirror image.
- The minimum isn't on the edge of the grid. If it is, the source may be outside the search radius.

## 6. Rumble meter, A/B test and rumble map

### 6.1 Band level

The meter reuses the coarse FFT. The mean-square power in a band follows from Parseval's theorem with the Hann window corrected:

  ms = 2 · Σ_{k ∈ band} |X_k|² / (N · Σ w_n²),  L = 10·log10(ms)  dB re full scale.

For a sine of amplitude A this gives ms = A²/2, so a full-scale sine reads −3.0 dB. The headline band is 30–130 Hz. Ten third-octave bands at 25, 31.5, 40, 50, 63, 80, 100, 125, 160 and 200 Hz (edges f_c · 2^(±1/6)) show the shape. At 1.46 Hz bins the 25 Hz band holds only about 4 bins, so the lowest bars are coarse. Phone microphones also lose sensitivity below roughly 30 Hz, so the lowest bars read low (**not verified** per phone).

Readings come every 0.5 s, each over about 0.7 s of audio. The display shows the latest value, a 10 s power average L̄ = 10·log10(mean 10^(L/10)), and the 10 s range.

### 6.2 A/B test

Mark A and Mark B each power-average the readings over 10 s, about 20 values. The verdict comes from Δ = B − A:

| Δ | Verdict shown |
|---|---|
| ≤ −6 dB | What you changed is the source, or a big part of it |
| −6 to −3 dB | Possibly part of it; repeat to confirm |
| −3 to +3 dB | No real change; not the source |
| ≥ +3 dB | Rose after the change |

The ±3 dB band is several times the scatter of a 10 s average of a steady sound. One example rumble had a 2.0 dB standard deviation across 0.25 s readings, which puts a 20-reading average at roughly ±0.5 dB. That rests on one recording only; the thresholds haven't been tuned across environments. Two power sources that add incoherently and are equal give 3 dB, so switching off one of two equal contributors drops the level 3 dB. That's why −3 to −6 dB is reported as "possibly part".

### 6.3 Rumble map

When no tone is tracked, or the user switches the map to rumble, each 0.5 s reading with a usable position (accuracy within the gate) is plotted. Color runs from the session minimum to maximum, over at least a 6 dB span, and the loudest point is marked. No spatial smoothing is applied, so GPS error moves points by metres, and body shielding and phone orientation change levels by a few dB.

## 7. Listen: extract and amplify

The goal is to hear one tone or band alone, louder, even on a phone speaker that can't reproduce 30–150 Hz.

**Source audio.** Either the last 30 s from a 60 s ring of raw mic samples, or a file the user opens, decoded by the browser and mixed to mono, first 3 min. A 30 s segment is processed, starting at the chosen time.

**Pipeline** for "rumble", a tracked tone, a tone found in the clip, or a typed frequency:

1. **Decimate** to f_o ≈ 3 kHz: D = round(fs/3000), so f_o = 3000 Hz at 48 kHz or 2940 Hz at 44.1 kHz. The anti-alias filter is an 8th-order Butterworth (four biquads, Q = 0.5098, 0.6013, 0.9000, 2.5629) at 0.4·f_o ≈ 1.2 kHz. Rejection of what folds into the output band is −61 dB at 148 Hz, −53 dB at 440 Hz and −36 dB at 1 kHz. Results are best below about 1 kHz.
2. **Taper and transform.** A 20 ms linear taper at each end, then an FFT of size M = next power of two (M = 2¹⁷ for 30 s at 3 kHz, bin 0.023 Hz).
3. **Band selection.** A tone keeps f ± 2 Hz with raised-cosine edges 0.5 Hz wide. The rumble keeps 30–130 Hz with 5 Hz edges.
4. **Frequency shift and analytic signal.** Only positive-frequency bins are kept, doubled, and moved up by k_s = round(Δf/df) bins. For true pitch Δf = 0. For "raised", a tone moves to 440 Hz (Δf = 440 − f) and the rumble moves up 330 Hz (to 360–460 Hz). This is a single-sideband frequency shift, not a pitch scaling. Timing is unchanged, and a ±0.5 Hz Doppler wobble stays ±0.5 Hz. A narrow band keeps its character, but harmonic ratios aren't preserved.
5. **Inverse transform at 8× the rate.** The shifted spectrum is placed in an array of 8M bins and inverse-transformed. This produces the output at 8·f_o (24 kHz, or 23.52 kHz) with no separate interpolation, and keeps the sample rate within what every browser's audio buffers accept. The real part, divided by M, is the band signal at its true amplitude.
6. **Gain.** The signal is scaled so its peak is 0.7 (−3.1 dBFS), and the gain applied is reported in dB. Fades are 30 ms. The output can loop, play through a separate audio context, or save as a 16-bit mono WAV.

"Everything" skips the filtering: it normalizes the raw 30 s segment at its original rate.

The tones offered for a clip come from a Welch spectrum: 8192-point Hann segments at f_o with 50 % overlap, the same ±10 Hz median floor and 10 dB threshold, 25–1400 Hz, the top 8.

## 8. Pauses and stale positions

Phones suspend audio when the screen locks or another app comes forward. The app's clock counts audio samples, so it stops during a pause. A pause is detected when the wall-clock gap between 0.5 s ticks exceeds 2.5 s, or when the page was hidden for more than 1 s (debounced to once per 3 s). On resume, the app:

- starts a new segment, so motion estimates never mix fixes from before and after;
- clears each tracker's baseband buffer (2.6 s warm-up);
- cancels any calibration or A/B measurement in progress;
- resumes the audio context and the screen wake lock;
- shows a notice, and counts the pause in the session summary.

A resumed page can also re-deliver an old cached position. One session showed the very first fix arriving again, which looked like a 2.5 m jump. Fixes whose timestamp is not newer than the last accepted one are now dropped.

## 9. Error budget

These are typical magnitudes for one reading at about 1.2 m/s. Items marked "not verified" are general expectations, not measured on this app.

| Source | Typical size | Effect |
|---|---|---|
| Pitch estimate | 0.01–0.03 % median vs offline (validated) | 0.03–0.10 m/s in v_r |
| Reference error | 0.01 Hz at 148 Hz = 0.007 % | 0.02 m/s |
| Source drift (mains-locked tone) | Grid ±0.02 Hz → ±0.03 % at any harmonic (not verified) | Up to 0.1 m/s; re-calibrate |
| Phone speed | ±0.1–0.3 m/s (not verified) | Scales the predicted v_r, so θ errors grow near 0° and 180° |
| Heading | ±10–20° (not verified) | Rotates each ray by about the same amount |
| GPS position | ±3–10 m (gated at 10 m) | Shifts rays; dominates when the source is within about 20 m |
| Temperature setting | 10 °C error → 1.8 % in c | 1.8 % in v_r, negligible |
| Reflections and multipath | Not quantified | Image sources can bias bearings, especially near buildings |
| Filter delay vs shift | Group delay 0.205–0.26 s across ±2 Hz | ≤ 0.05 s timing error |

In replay testing on one recorded walk, the strong tone's estimate landed within 3.2 m of an independent offline fit, and a weak tone's within 21 m (see the [validation report](validation.md)). Treat ±10 m as realistic for a good walk.

## 10. Privacy

All processing happens in the page. The app makes no network requests after it loads. Settings are kept in the browser's localStorage. Audio, positions and results stay in memory, and leave the phone only when the user taps Export CSV, Copy JSON or Save WAV.

## 11. Alternatives considered

| Option | Why it wasn't chosen |
|---|---|
| A page hosted inside a chat or artifact sandbox | The sandbox blocks the microphone, location and motion sensors |
| Native app | Better background audio and sensor access, but needs installing, signing and store review. A page works on both phone platforms today |
| Level-only mapping | Needs dense sampling and is confounded by room modes, shielding and phone orientation. Kept only as the rumble map, for broadband sounds that have no pitch |
| Web Audio AnalyserNode | At most 32 768-point FFTs, with no control over windowing or demodulation. 0.01 Hz needs custom DSP |
| Phase-difference (Kay) estimator | Too noisy at the SNRs seen in practice (section 3.3) |
| Two synchronized phones (time difference of arrival) | Needs sample-accurate sync between devices; impractical on phones in a browser |
| Server-side processing | Privacy, connectivity and cost, for no gain in accuracy |

## 12. Known limitations

- One stationary source per tone, emitting a steady tone. If it switches off or changes speed during a walk, the readings are wrong until you re-calibrate.
- Mirror ambiguity until you've walked in at least two directions.
- GPS indoors and near buildings is poor. The accuracy gate removes the worst of it, not all.
- Levels are relative to the phone's full scale, not SPL, and differ between phones.
- The grid is centred on the first fix with a fixed radius. A distant source shows up as an edge warning, not a position.
- Pauses cost about 3 s of data each. The mic stops whenever the page is hidden.
- Listen processes 30 s at a time and gives its best results below about 1 kHz.
- CSV tone columns follow the order of tracked tones at export time. Removing a tone mid-session misaligns earlier rows.

## 13. 3D view and scene files (v3)

### 13.1 Why scene files instead of live map tiles

A walk drawn over real ground (the road, the houses) is much easier to read than one over a blank grid. Three ways to get that ground were weighed:

| Option | Houses | Account or key | Privacy | Chosen |
|---|---|---|---|---|
| Live OpenStreetMap download | Only where mappers have traced them (often missing on residential streets) | None | Sends the area to a third party | No |
| Google 3D maps in the page | Yes, where Google has coverage | Cloud project, billing, API key | Sends the area to Google | No (left as an option) |
| **Scene file** made once from a map picture | Yes: traced from the picture | None | Stays on the phone | **Yes** |

A scene file is made once, for example from a screenshot of a satellite map, and imported on the phone. Nothing is downloaded or uploaded during use.

### 13.2 Scene file format (version 1)

```json
{
  "type": "hum-scene", "version": 1, "name": "…",
  "anchor": {"lat": 0.0, "lon": 0.0},
  "image": {"data": "data:image/jpeg;base64,…", "w": 1179, "h": 1416,
            "tl": [x, y], "tr": [x, y], "bl": [x, y]},
  "roads":  [{"w": 6, "pts": [[x, y], …]}],
  "water":  [{"w": 5, "pts": [[x, y], …]}],
  "areas":  [{"kind": "green", "pts": [[x, y], …]}],
  "pools":  [{"pts": [[x, y], …]}],
  "buildings": [{"pts": [[x, y] ×4], "h": 5, "label": "…"}],
  "marks": [{"xy": [x, y], "label": "…", "kind": "source"}]
}
```

All coordinates are local metres from the anchor: x east, y north. The image is placed by three corners (top-left, top-right, bottom-left), so any rotation or scale of the source picture is absorbed in those corners. The fourth corner is tl + (tr − tl) + (bl − tl). Optional fields `metresPerPixel`, `mapUpBearingDeg` and `note` document how it was made.

### 13.3 Frames and the alignment transform

The app works in its own frame: origin at the first GPS fix of the session, equirectangular metres (§6). A scene point **p** (scene frame) maps to the app frame as

  **a** = R(θ)·**p** + **d** + **o**,  **o** = ((λ_anchor − λ_origin)·111 320·cos φ_origin, (φ_anchor − φ_origin)·110 540)

where (θ, **d**) is the on-phone alignment (zero by default) and **o** is the anchor's offset from the session origin. The alignment is stored per scene and survives sessions, because it is expressed relative to the anchor, not to the session origin.

**Two-point alignment.** Standing still outdoors, the user presses *Align: I'm here* and taps where they stand on the map. The app pairs the tapped scene point **p**ᵢ with the GPS position **g**ᵢ, averaged over fixes from the last 6 s with accuracy ≤ 15 m. With one pair, only **d** changes. With two pairs at least 8 m apart:

  θ = atan2(**g**₂ − **g**₁) − atan2(**p**₂ − **p**₁),  **d** = mean over the pairs of (**g**ᵢ − R(θ)·**p**ᵢ)

The rotation error is roughly atan(√2·σ_GPS / baseline): with σ = 4 m that is ±21° at a 15 m baseline and ±11° at 30 m, so spots 25 m or more apart are recommended.

### 13.4 Making a scene from a map picture

The first scene was made offline. A road centre line was traced on a satellite screenshot, then registered to georeferenced OpenStreetMap road centre lines (skeletonised from a rendered tile view at a known zoom and centre) by trimmed ICP with a similarity transform: rotation, uniform scale and translation, from a grid of starting guesses. The mean residual was 1.2 m.

**Lesson:** the registration showed that a scale guessed earlier from building sizes was 28 % too large (0.175 against a true 0.137 m per pixel), and that the screenshot was rotated 24° (map-up toward north-north-east). Never assume a screenshot's scale or orientation; register it. Distances in a Doppler fit scale with the map scale, so the earlier fit had been about 28 % too far out. It sat at the same spot on the picture, and its χ² improved at the true scale (401 vs 415 at 240 Hz), which is consistent with the corrected scale.

### 13.5 3D view

- Three.js r128 (UMD) and OrbitControls load from cdnjs and jsdelivr the first time 3D is opened. 2D needs no network.
- **Static group** (rebuilt when the scene or alignment changes): a ground plane; the map picture as a textured quad, tinted down for overlay contrast; buildings as `ExtrudeGeometry` from their footprints; pools; and source marks as pins. Without a picture, roads, water and green areas are drawn as ribbons and polygons.
- **Dynamic group** (rebuilt every tick, 0.5 s):
  - the GPS track;
  - in tone mode, a stalk per Doppler reading, coloured by shift with height from level, the last 260 readings' ray pairs, the agreement surface (grid decimated ×2, height = agreement × 10 m, cells under 3 % culled) and the best-fit pin;
  - in rumble mode, vertical bars of the 30–130 Hz level, plus the loudest point;
  - your position with a GPS-accuracy ring and heading.
- Rendering is on demand: on a tick or a camera change. Labels are HTML elements projected each render.
- Taps (a pointer moving less than 6 px) are ray-cast onto the ground plane for alignment.

### 13.6 Privacy

A scene file contains a location. It is imported from the phone's files, kept in `localStorage` (`humScene`, with the alignment in `humAlign`), never uploaded, and git-ignored in this repository (`*.scene.json`). *Remove scene* deletes both keys.

## 14. Future work

- Load a CSV or JSON session back in and re-run localization offline.
- Fuse the accelerometer, gyro and GPS (a Kalman filter) for speed and heading between fixes.
- Show the uncertainty as an ellipse instead of a box, and display the mirror solution.
- Check consistency across a tone's harmonics, and keep several references for slowly drifting sources.
- An on-phone scene builder: load a map picture, place it with two GPS points, and trace houses by tapping corners.
- Persist sessions on the device and merge several walks into one grid.
