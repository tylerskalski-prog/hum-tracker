# Developer manual

How to run, change, test and release Hum tracker.

## Repository layout

```
index.html              the whole app: markup, CSS, JavaScript
README.md               project summary, live link, short usage
docs/                   this documentation set
tests/                  headless-Chrome replay harness and synthetic test generator
  make_synth_wav.py
  replay_walk.py
  routes/*.json         example routes in local metres (neutral origin)
  out/                  generated WAVs and results (git-ignored)
.gitignore              ignores *.wav, tests/out/, *.scene.json
```

Recordings, exported sessions and scene files hold locations. They never go in the repository.

## Running locally

```bash
python3 -m http.server 8000
# then open http://localhost:8000/
```

`localhost` counts as a secure context, so the microphone and location work in a desktop browser. A desktop has no GPS: the browser either estimates a position from the network or reports none. Chrome DevTools → Sensors can set a fake position.

Useful URL parameters:

- `?tones=148.41,239.96` adds tracked tones with these exact references.
- `?debug=1` exposes `window.__hum` (see [architecture](architecture.md#debug-contract)).

### Testing on a phone

Phones need https, and a plain `http://<laptop-ip>:8000` won't get mic or GPS access. Options:

- **Push to the repository.** GitHub Pages republishes in about a minute.
- **Use an https tunnel** to your laptop (any tunnelling service). Check what it logs before using it.
- **Debug remotely:** Safari → Develop menu with the iPhone on USB, or Chrome `chrome://inspect` with Android USB debugging.

## Code conventions

- **One file.** No build step, no bundler, no framework, no dependencies (v2). Open it, edit it, reload.
- **Plain modern JavaScript** inside one `{ … }` block, so nothing leaks globally (except `window.__hum` in debug mode).
- **Compact style.** Short names, one-line helpers, CSS on element and id selectors. Keep new code in the same style and section order (settings → state → FFT → tracker → audio → coarse → motion → grids → tick → colors → map → spectrum → tones UI → start/stop → rumble UI → Listen → export → boot).
- **Section banners** `// ---------- name ----------` mark the areas listed in the [module map](architecture.md#module-map).
- **Units in names or comments.** Frequencies in Hz, levels in dB, distances in metres, times in seconds of audio clock.
- **Never block the audio path.** `onAudio` runs for every 2048-sample block. Heavy work belongs in `tick()` (every 0.5 s) or on a user action.
- **Text from files or data is text.** Use `textContent` for anything that came from outside the code, such as file names.

## Common changes

### Add a band to the rumble meter

1. Add its centre frequency to `TOB`. The bars, CSV columns (`bNN_db`) and JSON follow automatically.
2. Check the bar scale in `rumUI()` (−105 to −50 dB maps to 0–100 %).

### Change the headline rumble band

Edit `ms(30,130)` in `coarse()`, plus the labels in the HTML ("Rumble meter, 30–130 Hz"), the map banner text and the CSV header `rumble_30_130_db`. Renaming that column breaks existing analysis scripts, so note it in the release.

### Add a per-tone feature

1. Compute it in `tick()` inside the tracker loop.
2. Add it to the `row.tones` object, and to the header and row code in `csv()`.
3. Add a cell to the card in `renderTones()` and update it in `ui()`.
4. If tests need it, expose it in the `window.__hum` object.

### Change the tracker

`Tracker.estimate()` must return `{f, df, level}`, or `null` when there's not enough data. If you change the low-pass, update `TDELAY` to its group delay so readings stay aligned with motion. Validate with the synthetic step test (expect 0.000 % then +0.300 %) and a recorded-walk replay before shipping.

### Add a quick-add preset

Edit `QUICK`: `[frequency_Hz, 'label']`. The frequency becomes the reference.

## Testing

All tests run the real page in headless Chrome. See [tests/README.md](../tests/README.md) for commands.

### Method

1. **Fake microphone.** Chrome flags `--use-fake-ui-for-media-stream --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<file.wav>` make `getUserMedia` return the WAV, looped. Use 16-bit PCM mono. Chrome may resample (it ran the AudioContext at 44.1 kHz in testing), so code must not assume 48 kHz.
2. **Simulated GPS.** Playwright's `context.set_geolocation()` is stepped every 0.25 s to the route position for the app's current `__hum.audioTime`, so motion stays in sync with the audio even if the page runs slow. These fixes have no speed or heading, so they test the position-regression path.
3. **Synthetic tones.** `make_synth_wav.py` writes steady tones with a phase-continuous +0.300 % step. Expect 0 % before the step, +0.300 % after, and about 2 s to settle (the 2 s window).
4. **Recorded walks.** Convert a phone recording to WAV, write its route in local metres, and replay. Compare the app's `final.obs` shifts with an offline analysis using the same method (2 s Blackman-Harris zoom FFT every 0.5 s). Compare its `final.best` with an independent estimate.
5. **Rumble meter scale check.** White noise at known RMS gives a predictable band level: L = L_RMS + 10·log10(B / (fs/2)) for bandwidth B. The synthetic WAV's −50 dBFS noise should read about −73.8 dB in 30–130 Hz.

### What to check by hand on a phone before a release

- Permissions prompts, including motion on iPhone.
- The screen stays on, and the pause notice appears after locking and unlocking.
- Playback after Stop on iPhone, and that a WAV saves.
- Opening a voice memo and a phone video in Listen.
- A short outdoor walk in two directions gives a stable pin.

## Deployment

GitHub Pages serves the repository root from the `main` branch (Settings → Pages → Deploy from a branch → `main`, `/ (root)`).

1. Commit to `main` and push.
2. Pages rebuilds in about 1–2 minutes. Check the Actions tab for the "pages build and deployment" run.
3. Hard-reload the page on the phone. Home-screen shortcuts can cache the old version; reopen them or reload.

## Release checklist

- [ ] The synthetic step test passes (|shift| ≤ 0.005 % before, +0.300 % ± 0.005 % after).
- [ ] At least one recorded-walk replay matches the offline analysis (median |Δ| ≤ 0.05 %).
- [ ] No page errors in the replay logs. The favicon 404 is expected.
- [ ] The on-phone checks above.
- [ ] CSV columns unchanged, or changes noted in the release notes.
- [ ] Settings migration bumped (`DEF.v`) if defaults changed meaning.
- [ ] Docs updated: the user manual for UI changes, architecture for formats, the validation report for new results.
- [ ] Nothing personal in the commit: no WAVs, exports, scene files, coordinates or addresses.

## Known issues

- **CSV tone columns** follow the current order of tracked tones. Removing a tone mid-session misaligns earlier rows. Export before removing tones.
- **Readings after a pause:** each pause costs about 3 s (the tracker warm-up), and calibration or A/B measurements in progress are cancelled.
- **Quick-add labels** in `QUICK` are deployment-specific presets. Edit them for your own tones.
- **iPhone playback while recording** may go to the earpiece; the UI tells the user to press Stop first (not verified on all iOS versions).
- **Listen** processes 30 s at a time; above about 1 kHz, anti-alias rejection drops to about 36 dB.
- **Absolute levels** depend on the phone's microphone and processing, so compare levels within one phone only.
